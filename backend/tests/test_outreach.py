from datetime import datetime, timezone

from fastapi.testclient import TestClient

from backend.models import EmailHistory
from backend.schemas.outreach import OutreachEmailResult


class MockOutreachProvider:
    def __init__(self) -> None:
        self.calls = 0
        self.model = "mock-gemini"

    def generate_outreach_email(
        self,
        lead,
        *,
        product_name: str,
        product_description: str,
        target_market: str | None,
        tone: str,
        additional_instructions: str | None,
    ) -> OutreachEmailResult:
        self.calls += 1
        return OutreachEmailResult(
            subject=f"Wholesale partnership with {lead.company_name}",
            body=(
                f"Dear {lead.contact_person or lead.company_name},\n\n"
                f"We would like to introduce {product_name}, {product_description} "
                f"for businesses in {target_market or lead.country}.\n\n"
                "Would you be available for a brief conversation about a potential "
                "partnership?\n\nBest regards,\nExport Sales Team"
            ),
        )


def create_lead(client: TestClient, *, company_name: str = "Houston Wellness Market") -> dict:
    response = client.post(
        "/api/leads",
        json={
            "company_name": company_name,
            "country": "United States",
            "state": "Texas",
            "city": "Houston",
            "buyer_type": "Business",
            "business_category": "Wellness store",
        },
    )
    assert response.status_code == 201
    return response.json()


def create_campaign(
    client: TestClient,
    lead_ids: list[int],
    *,
    product_name: str = "Handcrafted Singing Bowls",
    product_description: str = "Handcrafted bowls for wellness and home decor businesses.",
) -> dict:
    response = client.post(
        "/api/campaigns",
        json={
            "name": "US Wellness Outreach",
            "product_name": product_name,
            "product_description": product_description,
            "target_market": "United States",
            "tone": "Professional",
            "additional_instructions": "Keep the email concise.",
            "lead_ids": lead_ids,
        },
    )
    assert response.status_code == 201
    return response.json()


def test_campaign_crud_and_filtering(client: TestClient) -> None:
    lead = create_lead(client)
    campaign = create_campaign(client, [lead["id"]])

    assert campaign["status"] == "Draft"
    assert campaign["leads"][0]["company_name"] == "Houston Wellness Market"

    response = client.get("/api/campaigns", params={"campaign_status": "Draft"})
    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["leads"][0]["id"] == lead["id"]

    details = client.get(f"/api/campaigns/{campaign['id']}")
    assert details.status_code == 200
    assert [item["id"] for item in details.json()["leads"]] == [lead["id"]]

    response = client.put(
        f"/api/campaigns/{campaign['id']}",
        json={"status": "Ready for Review", "target_market": "Texas"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "Ready for Review"

    response = client.delete(f"/api/campaigns/{campaign['id']}")
    assert response.status_code == 204
    assert response.content == b""
    assert client.get(f"/api/campaigns/{campaign['id']}").status_code == 404


def test_campaign_with_no_associated_leads_reports_empty_association(
    client: TestClient,
) -> None:
    campaign = create_campaign(client, [])

    response = client.get(f"/api/campaigns/{campaign['id']}")

    assert response.status_code == 200
    assert response.json()["leads"] == []


def test_campaign_update_replaces_lead_associations(client: TestClient) -> None:
    first = create_lead(client, company_name="First Buyer")
    second = create_lead(client, company_name="Second Buyer")
    campaign = create_campaign(client, [])

    updated = client.put(
        f"/api/campaigns/{campaign['id']}",
        json={"lead_ids": [first["id"], second["id"]]},
    )
    assert updated.status_code == 200
    assert {lead["id"] for lead in updated.json()["leads"]} == {first["id"], second["id"]}

    removed = client.put(
        f"/api/campaigns/{campaign['id']}",
        json={"lead_ids": [second["id"]]},
    )
    assert removed.status_code == 200
    assert [lead["id"] for lead in removed.json()["leads"]] == [second["id"]]
    assert client.get(f"/api/leads/{first['id']}").status_code == 200


def test_missing_product_information_is_rejected(client: TestClient) -> None:
    response = client.post(
        "/api/campaigns",
        json={
            "name": "Incomplete Campaign",
            "product_name": "A",
            "product_description": "Too short",
            "lead_ids": [],
        },
    )

    assert response.status_code == 422


def test_missing_optional_lead_information_is_handled_cautiously(
    client: TestClient,
    monkeypatch,
) -> None:
    lead = create_lead(client, company_name="Minimal Buyer")
    campaign = create_campaign(client, [lead["id"]])

    class EvidenceAwareProvider:
        model = "mock-gemini"

        def generate_outreach_email(self, lead, **kwargs) -> OutreachEmailResult:
            assert lead.contact_person is None
            assert lead.classification is None
            assert lead.website is None
            return OutreachEmailResult(
                subject="A partnership inquiry for your business",
                body=(
                    "Dear Minimal Buyer,\n\n"
                    "We would like to introduce our handcrafted singing bowls "
                    "for potential wholesale discussion.\n\n"
                    "Would you be available to discuss whether this could fit your "
                    "business?\n\nBest regards,\nExport Sales Team"
                ),
            )

    monkeypatch.setattr(
        "backend.routes.outreach._provider",
        lambda: EvidenceAwareProvider(),
    )
    response = client.post(
        f"/api/campaigns/{campaign['id']}/drafts",
        json={"lead_id": lead["id"]},
    )

    assert response.status_code == 200
    assert "Dear Minimal Buyer" in response.json()["body"]


def test_draft_generation_persistence_edit_regeneration_and_approval(
    client: TestClient,
    monkeypatch,
) -> None:
    lead = create_lead(client)
    campaign = create_campaign(client, [lead["id"]])
    provider = MockOutreachProvider()
    monkeypatch.setattr("backend.routes.outreach._provider", lambda: provider)

    response = client.post(
        f"/api/campaigns/{campaign['id']}/drafts",
        json={"lead_id": lead["id"]},
    )
    assert response.status_code == 200
    draft = response.json()
    assert draft["status"] == "draft"
    assert draft["lead"]["company_name"] == "Houston Wellness Market"
    assert provider.calls == 1

    duplicate = client.post(
        f"/api/campaigns/{campaign['id']}/drafts",
        json={"lead_id": lead["id"]},
    )
    assert duplicate.json()["id"] == draft["id"]
    assert provider.calls == 1

    edited = client.put(
        f"/api/campaigns/drafts/{draft['id']}",
        json={
            "subject": "A reviewed partnership invitation",
            "body": (
                "Dear Houston Wellness Market,\n\n"
                "We would like to discuss a potential partnership. "
                "Please let us know if you would like additional product information.\n\n"
                "Best regards,\nExport Sales Team"
            ),
        },
    )
    assert edited.status_code == 200
    assert edited.json()["status"] == "draft"

    approved = client.post(f"/api/campaigns/drafts/{draft['id']}/approve")
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"
    assert approved.json()["approved_at"] is not None

    regenerated = client.post(f"/api/campaigns/drafts/{draft['id']}/regenerate")
    assert regenerated.status_code == 200
    assert regenerated.json()["status"] == "draft"
    assert regenerated.json()["approved_at"] is None
    assert provider.calls == 2

    persisted = client.get(f"/api/campaigns/drafts/{draft['id']}")
    assert persisted.json()["subject"] == regenerated.json()["subject"]


def test_bulk_generation_reports_partial_failures_and_duplicates(
    client: TestClient,
    monkeypatch,
) -> None:
    first = create_lead(client, company_name="First Wellness Store")
    second = create_lead(client, company_name="Second Wellness Store")
    campaign = create_campaign(client, [first["id"], second["id"]])
    monkeypatch.setattr(
        "backend.routes.outreach._provider",
        lambda: MockOutreachProvider(),
    )
    client.post(
        f"/api/campaigns/{campaign['id']}/drafts",
        json={"lead_id": first["id"]},
    )

    response = client.post(
        f"/api/campaigns/{campaign['id']}/drafts/bulk",
        json={"lead_ids": [first["id"], second["id"], 999999]},
    )

    assert response.status_code == 200
    assert response.json()["generated"] == 1
    assert response.json()["reused"] == 1
    assert response.json()["failed"] == 1


def test_approved_draft_prevents_campaign_deletion(
    client: TestClient,
    monkeypatch,
) -> None:
    lead = create_lead(client)
    campaign = create_campaign(client, [lead["id"]])
    monkeypatch.setattr(
        "backend.routes.outreach._provider",
        lambda: MockOutreachProvider(),
    )
    draft = client.post(
        f"/api/campaigns/{campaign['id']}/drafts",
        json={"lead_id": lead["id"]},
    ).json()
    client.post(f"/api/campaigns/drafts/{draft['id']}/approve")

    response = client.delete(f"/api/campaigns/{campaign['id']}")

    assert response.status_code == 409
    assert client.get(f"/api/campaigns/{campaign['id']}").status_code == 200
    retained_draft = client.get(f"/api/campaigns/drafts/{draft['id']}")
    assert retained_draft.status_code == 200
    assert retained_draft.json()["status"] == "approved"


def test_campaign_deletion_removes_unapproved_drafts_but_keeps_leads(
    client: TestClient,
    monkeypatch,
) -> None:
    lead = create_lead(client)
    campaign = create_campaign(client, [lead["id"]])
    monkeypatch.setattr(
        "backend.routes.outreach._provider",
        lambda: MockOutreachProvider(),
    )
    draft = client.post(
        f"/api/campaigns/{campaign['id']}/drafts",
        json={"lead_id": lead["id"]},
    ).json()

    response = client.delete(f"/api/campaigns/{campaign['id']}")

    assert response.status_code == 204
    assert client.get(f"/api/campaigns/{campaign['id']}").status_code == 404
    assert client.get(f"/api/campaigns/drafts/{draft['id']}").status_code == 404
    assert client.get(f"/api/leads/{lead['id']}").status_code == 200


def test_campaign_with_email_history_cannot_be_deleted(
    client: TestClient,
    db,
) -> None:
    lead = create_lead(client)
    campaign = create_campaign(client, [lead["id"]])
    db.add(
        EmailHistory(
            lead_id=lead["id"],
            campaign_id=campaign["id"],
            recipient_email="buyer@example.com",
            company_name=lead["company_name"],
            subject="Historical message",
            status="Sent",
        )
    )
    db.commit()

    response = client.delete(f"/api/campaigns/{campaign['id']}")

    assert response.status_code == 409
    assert client.get(f"/api/campaigns/{campaign['id']}").status_code == 200
    history = client.get(
        "/api/campaigns/email-history",
        params={"campaign_id": campaign["id"]},
    )
    assert history.status_code == 200
    assert len(history.json()) == 1


def test_deleting_lead_retains_email_history_and_campaign_data(
    client: TestClient,
    db,
) -> None:
    lead = create_lead(client, company_name="Historical Buyer")
    other_lead = create_lead(client, company_name="Active Buyer")
    campaign = create_campaign(client, [lead["id"], other_lead["id"]])
    sent_at = datetime(2026, 12, 12, 10, 30, tzinfo=timezone.utc)
    failed_at = datetime(2026, 12, 12, 11, 45, tzinfo=timezone.utc)
    db.add_all(
        [
            EmailHistory(
                lead_id=lead["id"],
                campaign_id=campaign["id"],
                recipient_email="sent@example.com",
                company_name=lead["company_name"],
                subject="Sent partnership inquiry",
                status="Sent",
                sent_at=sent_at,
            ),
            EmailHistory(
                lead_id=lead["id"],
                campaign_id=campaign["id"],
                recipient_email="failed@example.com",
                company_name=lead["company_name"],
                subject="Failed partnership inquiry",
                status="Failed",
                error_detail="Mailbox rejected the message",
                sent_at=failed_at,
            ),
        ]
    )
    db.commit()

    deleted = client.delete(f"/api/leads/{lead['id']}")

    assert deleted.status_code == 204
    assert client.get(f"/api/leads/{lead['id']}").status_code == 404
    history_response = client.get(
        "/api/campaigns/email-history",
        params={"campaign_id": campaign["id"]},
    )
    assert history_response.status_code == 200
    history = {
        record["recipient_email"]: record
        for record in history_response.json()
    }
    assert set(history) == {"sent@example.com", "failed@example.com"}
    assert history["sent@example.com"]["lead_id"] is None
    assert history["sent@example.com"]["company_name"] == "Historical Buyer"
    assert history["sent@example.com"]["subject"] == "Sent partnership inquiry"
    assert history["sent@example.com"]["campaign_id"] == campaign["id"]
    assert datetime.fromisoformat(
        history["sent@example.com"]["sent_at"]
    ).replace(tzinfo=timezone.utc) == sent_at
    assert history["failed@example.com"]["lead_id"] is None
    assert history["failed@example.com"]["subject"] == "Failed partnership inquiry"
    assert history["failed@example.com"]["error_detail"] == "Mailbox rejected the message"

    stats = client.get("/api/dashboard/stats")
    assert stats.status_code == 200
    assert stats.json()["total_emails_sent"] == 1
    assert stats.json()["failed_email_attempts"] == 1

    retained_campaign = client.get(f"/api/campaigns/{campaign['id']}")
    assert retained_campaign.status_code == 200
    assert [item["id"] for item in retained_campaign.json()["leads"]] == [other_lead["id"]]
    assert client.get(f"/api/leads/{other_lead['id']}").status_code == 200
    assert client.delete(f"/api/campaigns/{campaign['id']}").status_code == 409


def test_no_sending_route_is_exposed(client: TestClient) -> None:
    response = client.post("/api/campaigns/1/send")

    assert response.status_code == 404


def test_campaign_drafts_returns_empty_list_with_pagination(client: TestClient) -> None:
    lead = create_lead(client)
    campaign = create_campaign(client, [lead["id"]])

    response = client.get(
        f"/api/campaigns/{campaign['id']}/drafts",
        params={"page": 1, "page_size": 100},
    )

    assert response.status_code == 200
    assert response.json() == {
        "items": [],
        "total": 0,
        "page": 1,
        "page_size": 100,
    }


def test_campaign_drafts_returns_persisted_drafts(
    client: TestClient,
    monkeypatch,
) -> None:
    lead = create_lead(client)
    campaign = create_campaign(client, [lead["id"]])
    monkeypatch.setattr(
        "backend.routes.outreach._provider",
        lambda: MockOutreachProvider(),
    )
    generated = client.post(
        f"/api/campaigns/{campaign['id']}/drafts",
        json={"lead_id": lead["id"]},
    )
    assert generated.status_code == 200

    response = client.get(
        f"/api/campaigns/{campaign['id']}/drafts",
        params={"page": 1, "page_size": 100},
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["page"] == 1
    assert response.json()["page_size"] == 100
    assert response.json()["items"][0]["id"] == generated.json()["id"]
    assert response.json()["items"][0]["campaign_id"] == campaign["id"]
    assert response.json()["items"][0]["lead"]["company_name"] == lead["company_name"]


def test_campaign_drafts_returns_404_for_missing_campaign(client: TestClient) -> None:
    response = client.get(
        "/api/campaigns/999999/drafts",
        params={"page": 1, "page_size": 100},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Campaign not found"
