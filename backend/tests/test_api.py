from datetime import date, datetime, timezone

from fastapi.testclient import TestClient

from backend.models import AIClassification, EmailCampaign, EmailHistory, Lead, LeadSource


def create_lead(client: TestClient, email: str = "Buyer@Example.com") -> dict:
    response = client.post(
        "/api/leads",
        json={
            "company_name": "Northstar Imports",
            "contact_person": "Jamie Smith",
            "email": email,
            "country": "United States",
            "state": "Texas",
            "city": "Houston",
            "buyer_type": "Business",
            "business_category": "Importer",
        },
    )
    assert response.status_code == 201
    return response.json()


def test_health_endpoint(client: TestClient) -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "database": "connected"}


def test_lead_crud_and_normalized_email(client: TestClient) -> None:
    lead = create_lead(client)
    lead_id = lead["id"]

    assert lead["email"] == "buyer@example.com"
    assert lead["normalized_email"] == "buyer@example.com"

    response = client.get(f"/api/leads/{lead_id}")
    assert response.status_code == 200
    assert response.json()["company_name"] == "Northstar Imports"

    response = client.put(
        f"/api/leads/{lead_id}",
        json={"contact_person": "Taylor Smith", "city": "Dallas"},
    )
    assert response.status_code == 200
    assert response.json()["contact_person"] == "Taylor Smith"
    assert response.json()["city"] == "Dallas"

    response = client.delete(f"/api/leads/{lead_id}")
    assert response.status_code == 204
    assert client.get(f"/api/leads/{lead_id}").status_code == 404


def test_client_cannot_set_validation_status_or_inflate_analytics(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/leads",
        json={
            "company_name": "Unverified Buyer",
            "email": "buyer@example.com",
            "country": "United States",
            "buyer_type": "Business",
            "email_validation_status": "valid",
        },
    )

    assert response.status_code == 422

    lead = create_lead(client)
    assert lead["email_validation_status"] == "unverified"

    stats = client.get("/api/dashboard/stats")
    assert stats.status_code == 200
    assert stats.json()["valid_emails"] == 0
    assert stats.json()["invalid_or_unverified_emails"] == 1


def test_client_cannot_set_validation_status_on_update(client: TestClient) -> None:
    lead = create_lead(client)

    response = client.put(
        f"/api/leads/{lead['id']}",
        json={"email_validation_status": "valid"},
    )

    assert response.status_code == 422
    assert client.get(f"/api/leads/{lead['id']}").json()["email_validation_status"] == "unverified"


def test_duplicate_email_is_rejected(client: TestClient) -> None:
    create_lead(client)

    response = client.post(
        "/api/leads",
        json={
            "company_name": "Another Company",
            "email": "buyer@example.COM",
            "country": "United States",
            "buyer_type": "Business",
        },
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "A lead with this email already exists"


def test_lead_validation_and_filtering(client: TestClient) -> None:
    create_lead(client)

    invalid = client.post(
        "/api/leads",
        json={
            "company_name": "X",
            "email": "not-an-email",
            "country": "United States",
            "buyer_type": "Business",
        },
    )
    assert invalid.status_code == 422

    response = client.get("/api/leads", params={"search": "Northstar", "country": "United States"})
    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["company_name"] == "Northstar Imports"


def test_dashboard_stats_are_database_derived(client: TestClient) -> None:
    create_lead(client)

    response = client.get("/api/dashboard/stats")

    assert response.status_code == 200
    assert response.json() == {
        "total_leads": 1,
        "business_buyers": 1,
        "individual_buyers": 0,
        "valid_emails": 0,
        "invalid_or_unverified_emails": 1,
        "total_emails_sent": 0,
        "failed_email_attempts": 0,
    }


def test_dashboard_email_stats_match_persisted_history_statuses(client: TestClient, db) -> None:
    sent_lead = create_lead(client)
    failed_lead = create_lead(client, email="failed@example.com")
    db.add_all(
        [
            EmailHistory(
                lead_id=sent_lead["id"],
                recipient_email=sent_lead["email"],
                company_name=sent_lead["company_name"],
                subject="Sent message",
                status="Sent",
            ),
            EmailHistory(
                lead_id=failed_lead["id"],
                recipient_email=failed_lead["email"],
                company_name=failed_lead["company_name"],
                subject="Failed message",
                status="Failed",
            ),
        ]
    )
    db.commit()

    response = client.get("/api/dashboard/stats")

    assert response.status_code == 200
    assert response.json()["total_emails_sent"] == 1
    assert response.json()["failed_email_attempts"] == 1


def test_dashboard_overview_returns_zero_metrics_and_no_fake_activity(
    client: TestClient,
) -> None:
    response = client.get("/api/dashboard/overview")

    assert response.status_code == 200
    overview = response.json()
    assert overview["stats"] == {
        "total_leads": 0,
        "business_buyers": 0,
        "individual_buyers": 0,
        "valid_emails": 0,
        "invalid_or_unverified_emails": 0,
        "total_emails_sent": 0,
        "failed_email_attempts": 0,
        "total_campaigns": 0,
        "unclassified_leads": 0,
    }
    assert overview["leads_by_country"] == []
    assert overview["leads_by_source"] == []
    assert overview["leads_by_buyer_type"] == []
    assert overview["email_attempts_by_status"] == []
    assert sum(point["leads"] for point in overview["lead_acquisition_trend"]) == 0
    assert overview["recent_activities"] == []


def test_dashboard_overview_aggregates_real_records_including_unlinked_history(
    client: TestClient,
    db,
) -> None:
    business_lead = create_lead(client)
    individual_response = client.post(
        "/api/leads",
        json={
            "company_name": "Individual Buyer",
            "email": "individual@example.com",
            "country": "Canada",
            "buyer_type": "Individual",
        },
    )
    assert individual_response.status_code == 201
    individual_lead = individual_response.json()

    source = LeadSource(name="Google Places")
    db.add(source)
    db.flush()
    db.get(Lead, business_lead["id"]).source_id = source.id

    campaign = EmailCampaign(
        name="Persisted Campaign",
        subject="Partnership inquiry",
        body="Campaign body",
        product_name="Singing Bowls",
        product_description="Handcrafted singing bowls.",
    )
    db.add(campaign)
    db.flush()
    db.add(
        AIClassification(
            lead_id=business_lead["id"],
            buyer_type="Business",
            business_category="Importer",
            product_relevance="high",
            confidence_score=0.95,
            explanation="Stored test classification",
        )
    )
    db.add_all(
        [
            EmailHistory(
                lead_id=None,
                campaign_id=campaign.id,
                recipient_email="archived@example.com",
                company_name="Deleted Buyer",
                subject="Sent historical message",
                status="Sent",
                sent_at=datetime.now(timezone.utc),
            ),
            EmailHistory(
                lead_id=individual_lead["id"],
                campaign_id=campaign.id,
                recipient_email="failed@example.com",
                company_name="Individual Buyer",
                subject="Failed historical message",
                status="Failed",
                error_detail="Gmail API returned HTTP 503.",
            ),
        ]
    )
    db.commit()

    response = client.get("/api/dashboard/overview")

    assert response.status_code == 200
    overview = response.json()
    assert overview["stats"] == {
        "total_leads": 2,
        "business_buyers": 1,
        "individual_buyers": 1,
        "valid_emails": 0,
        "invalid_or_unverified_emails": 2,
        "total_emails_sent": 1,
        "failed_email_attempts": 1,
        "total_campaigns": 1,
        "unclassified_leads": 1,
    }
    assert {item["name"]: item["value"] for item in overview["leads_by_country"]} == {
        "United States": 1,
        "Canada": 1,
    }
    assert {item["name"]: item["value"] for item in overview["leads_by_source"]} == {
        "Google Places": 1,
        "Not recorded": 1,
    }
    assert {item["name"]: item["value"] for item in overview["leads_by_buyer_type"]} == {
        "Business": 1,
        "Individual": 1,
    }
    assert {item["name"]: item["value"] for item in overview["email_attempts_by_status"]} == {
        "Sent": 1,
        "Failed": 1,
    }
    assert sum(point["leads"] for point in overview["lead_acquisition_trend"]) == 2
    assert {item["type"] for item in overview["recent_activities"]} >= {
        "lead_created",
        "campaign_created",
        "email_sent",
        "email_failed",
    }
    assert any(
        item["detail"] == "Deleted Buyer · archived@example.com"
        for item in overview["recent_activities"]
    )


def test_lead_filters_sorting_and_pagination(client: TestClient) -> None:
    create_lead(client)
    client.post(
        "/api/leads",
        json={
            "company_name": "Alpha Trading",
            "email": "alpha@example.com",
            "country": "Canada",
            "city": "Toronto",
            "buyer_type": "Wholesaler",
            "business_category": "Wholesale",
            "lead_status": "qualified",
        },
    )

    response = client.get(
        "/api/leads",
        params={
            "search": "alpha",
            "country": "Canada",
            "city": "Toronto",
            "buyer_type": "Business",
            "business_category": "Wholesaler",
            "lead_status": "qualified",
            "page": 1,
            "page_size": 10,
            "sort_by": "company_name",
            "sort_direction": "asc",
        },
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["company_name"] == "Alpha Trading"
    assert response.json()["items"][0]["buyer_type"] == "Business"
    assert response.json()["items"][0]["business_category"] == "Wholesaler"


def test_buyer_type_aliases_are_canonicalized_and_unknown_values_rejected(
    client: TestClient,
) -> None:
    created = client.post(
        "/api/leads",
        json={
            "company_name": "Retail Buyer",
            "country": "United States",
            "buyer_type": "retailer",
        },
    )

    assert created.status_code == 201
    assert created.json()["buyer_type"] == "Business"
    assert created.json()["business_category"] == "Retailer"

    updated = client.put(
        f"/api/leads/{created.json()['id']}",
        json={"buyer_type": "Individual"},
    )
    assert updated.status_code == 200
    assert updated.json()["buyer_type"] == "Individual"

    rejected = client.post(
        "/api/leads",
        json={
            "company_name": "Unknown Buyer Type",
            "country": "United States",
            "buyer_type": "Prospective Customer",
        },
    )
    assert rejected.status_code == 422


def test_dashboard_trend_uses_complete_utc_day_boundaries(
    client: TestClient,
    db,
    monkeypatch,
) -> None:
    from backend.services import dashboard

    fixed_today = date(2026, 12, 12)
    monkeypatch.setattr(dashboard, "_utc_today", lambda: fixed_today)
    db.add_all(
        [
            Lead(
                company_name="First Day Late Lead",
                country="United States",
                buyer_type="Business",
                created_at=datetime(2026, 12, 6, 23, 59, 59, tzinfo=timezone.utc),
            ),
            Lead(
                company_name="Next Day Boundary Lead",
                country="United States",
                buyer_type="Business",
                created_at=datetime(2026, 12, 7, 0, 0, 0, tzinfo=timezone.utc),
            ),
            Lead(
                company_name="Final Day Late Lead",
                country="United States",
                buyer_type="Business",
                created_at=datetime(2026, 12, 12, 23, 59, 59, tzinfo=timezone.utc),
            ),
            Lead(
                company_name="Outside Window Lead",
                country="United States",
                buyer_type="Business",
                created_at=datetime(2026, 12, 13, 0, 0, 0, tzinfo=timezone.utc),
            ),
        ]
    )
    db.commit()

    response = client.get("/api/dashboard/overview")

    assert response.status_code == 200
    trend = {
        point["date"]: point["leads"]
        for point in response.json()["lead_acquisition_trend"]
    }
    assert trend["2026-12-06"] == 1
    assert trend["2026-12-07"] == 1
    assert trend["2026-12-12"] == 1
    assert sum(trend.values()) == 3


def test_postgresql_dashboard_trend_extracts_date_in_utc() -> None:
    from types import SimpleNamespace

    from sqlalchemy import select
    from sqlalchemy.dialects import postgresql

    from backend.services.dashboard import _acquisition_day_column

    postgres_db = SimpleNamespace(
        get_bind=lambda: SimpleNamespace(
            dialect=SimpleNamespace(name="postgresql")
        )
    )
    compiled = select(_acquisition_day_column(postgres_db)).compile(
        dialect=postgresql.dialect()
    )

    assert "timezone" in str(compiled).casefold()
    assert "UTC" in compiled.params.values()


def test_lead_status_bulk_update_and_delete(client: TestClient) -> None:
    first = create_lead(client)
    second = client.post(
        "/api/leads",
        json={
            "company_name": "Second Buyer",
            "email": "second@example.com",
            "country": "United States",
            "buyer_type": "Business",
        },
    ).json()

    response = client.patch(
        "/api/leads/bulk/status",
        json={"lead_ids": [first["id"], second["id"]], "lead_status": "interested"},
    )
    assert response.status_code == 200
    assert response.json()["updated"] == 2

    response = client.request(
        "DELETE",
        "/api/leads/bulk",
        json={"lead_ids": [first["id"], second["id"]]},
    )
    assert response.status_code == 200
    assert response.json()["deleted"] == 2
    assert client.get("/api/leads").json()["total"] == 0


def test_bulk_update_cannot_set_email_validation_status(client: TestClient) -> None:
    lead = create_lead(client)

    response = client.patch(
        "/api/leads/bulk/status",
        json={
            "lead_ids": [lead["id"]],
            "lead_status": "qualified",
            "email_validation_status": "valid",
        },
    )

    assert response.status_code == 422
    current = client.get(f"/api/leads/{lead['id']}").json()
    assert current["lead_status"] == "new"
    assert current["email_validation_status"] == "unverified"


def test_csv_export_contains_real_database_records(client: TestClient) -> None:
    create_lead(client)

    response = client.get("/api/leads/export")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert "id,company_name,contact_person,email" in response.text
    assert "Northstar Imports,Jamie Smith,buyer@example.com" in response.text
