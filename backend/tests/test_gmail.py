from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from googleapiclient.errors import HttpError
from httplib2 import Response
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.core.encryption import encrypt_secret
from backend.models import Base, EmailCampaign, EmailDraft, GmailIntegration, Lead
from backend.services.email_sending import (
    SendConflictError,
    send_draft,
    send_drafts_bulk,
)
from backend.services.gmail import (
    GmailConnectionError,
    _database_expiry,
    _google_auth_expiry,
    create_authorization_url,
    exchange_authorization_code,
    get_credentials,
    gmail_status,
)


class MockSettings:
    gmail_client_id = "test-client"
    gmail_client_secret = "test-secret"
    gmail_redirect_uri = "http://localhost:8000/api/gmail/oauth/callback"
    gmail_token_encryption_key = Fernet.generate_key().decode()


def configure_gmail(monkeypatch) -> None:
    monkeypatch.setattr("backend.services.gmail.get_settings", lambda: MockSettings())
    monkeypatch.setattr("backend.core.encryption.get_settings", lambda: MockSettings())


def test_oauth_state_and_connection_status(db, monkeypatch) -> None:
    configure_gmail(monkeypatch)
    authorization_url, state = create_authorization_url(db)

    assert "gmail.send" in authorization_url
    assert "state=" in authorization_url
    assert gmail_status(db)["connected"] is False

    with __import__("pytest").raises(GmailConnectionError):
        exchange_authorization_code(db, code="code", state="x" * 32)

    class MockResponse:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {
                "access_token": "access-token",
                "refresh_token": "refresh-token",
                "expires_in": 3600,
            }

    monkeypatch.setattr(
        "backend.services.gmail.requests.post",
        lambda *args, **kwargs: MockResponse(),
    )
    monkeypatch.setattr(
        "backend.services.gmail._account_email",
        lambda credentials: "sender@example.com",
    )
    exchange_authorization_code(db, code="authorization-code", state=state)

    status = gmail_status(db)
    assert status["connected"] is True
    assert status["account_email"] == "sender@example.com"
    assert status["scopes"] == ["https://www.googleapis.com/auth/gmail.send"]


def test_expiry_normalization_preserves_instant_for_aware_and_naive_values() -> None:
    aware = datetime(2026, 12, 11, 18, 30, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    naive = datetime(2026, 12, 11, 13, 0)

    aware_for_google = _google_auth_expiry(aware)
    naive_for_google = _google_auth_expiry(naive)

    assert aware_for_google == datetime(2026, 12, 11, 13, 0)
    assert naive_for_google == naive
    assert _database_expiry(aware_for_google) == datetime(
        2026,
        12,
        11,
        13,
        0,
        tzinfo=timezone.utc,
    )


def test_account_email_retrieval_after_oauth_exchange(db, monkeypatch) -> None:
    configure_gmail(monkeypatch)
    _, state = create_authorization_url(db)

    class MockResponse:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {
                "access_token": "access-token",
                "refresh_token": "refresh-token",
                "expires_in": 3600,
            }

    class MockProfiles:
        def execute(self) -> dict:
            return {"emailAddress": "sender@example.com"}

    class MockUsers:
        def getProfile(self, *, userId: str) -> MockProfiles:
            assert userId == "me"
            return MockProfiles()

    class MockService:
        def users(self) -> MockUsers:
            return MockUsers()

    monkeypatch.setattr(
        "backend.services.gmail.requests.post",
        lambda *args, **kwargs: MockResponse(),
    )
    monkeypatch.setattr(
        "backend.services.gmail.build",
        lambda *args, **kwargs: MockService(),
    )

    integration = exchange_authorization_code(
        db,
        code="authorization-code",
        state=state,
    )

    assert integration.account_email == "sender@example.com"
    stored_expiry = integration.access_token_expiry
    assert stored_expiry.replace(tzinfo=timezone.utc) > datetime.now(timezone.utc)


@pytest.mark.parametrize(
    "stored_expiry",
    [
        datetime.now(timezone.utc) - timedelta(minutes=1),
        datetime(2020, 1, 1, 0, 0),
    ],
)
def test_expired_access_token_is_refreshed(db, monkeypatch, stored_expiry) -> None:
    configure_gmail(monkeypatch)
    integration = GmailIntegration(
        account_email="sender@example.com",
        encrypted_access_token=encrypt_secret("expired-token"),
        encrypted_refresh_token=encrypt_secret("refresh-token"),
        access_token_expiry=stored_expiry,
        scopes="https://www.googleapis.com/auth/gmail.send",
    )
    db.add(integration)
    db.commit()

    def refresh(credentials, request) -> None:
        credentials.token = "refreshed-token"
        credentials.expiry = datetime.now(timezone.utc) + timedelta(hours=1)

    monkeypatch.setattr("google.oauth2.credentials.Credentials.refresh", refresh)
    credentials = get_credentials(db)

    assert credentials.token == "refreshed-token"
    stored_expiry = integration.access_token_expiry
    if stored_expiry.tzinfo is None:
        stored_expiry = stored_expiry.replace(tzinfo=timezone.utc)
    assert stored_expiry > datetime.now(timezone.utc)


class MockGmailProvider:
    def __init__(
        self,
        *,
        message_id: str | None = "gmail-message-1",
        error: Exception | None = None,
    ) -> None:
        self.message_id = message_id
        self.error = error
        self.calls = 0

    def send(self, *, recipient: str, subject: str, body: str) -> str:
        self.calls += 1
        if self.error:
            raise self.error
        assert self.message_id is not None
        return self.message_id


def create_sendable_draft(client: TestClient, monkeypatch) -> tuple[dict, dict]:
    lead_response = client.post(
        "/api/leads",
        json={
            "company_name": "Houston Wellness Market",
            "email": "buyer@example.com",
            "country": "United States",
            "state": "Texas",
            "city": "Houston",
            "buyer_type": "Business",
            "business_category": "Wellness store",
        },
    )
    assert lead_response.status_code == 201
    lead = lead_response.json()
    campaign_response = client.post(
        "/api/campaigns",
        json={
            "name": "Gmail Test Campaign",
            "product_name": "Singing Bowls",
            "product_description": "Handcrafted bowls for wellness businesses.",
            "target_market": "United States",
            "tone": "Professional",
            "lead_ids": [lead["id"]],
        },
    )
    assert campaign_response.status_code == 201
    campaign = campaign_response.json()

    class Provider:
        model = "mock-gemini"

        def generate_outreach_email(self, lead, **kwargs):
            from backend.schemas.outreach import OutreachEmailResult

            return OutreachEmailResult(
                subject="Partnership inquiry",
                body=(
                    "Dear Houston Wellness Market,\n\n"
                    "We would like to discuss a potential partnership.\n\n"
                    "Best regards,\nExport Sales Team"
                ),
            )

    monkeypatch.setattr("backend.routes.outreach._provider", lambda: Provider())
    draft_response = client.post(
        f"/api/campaigns/{campaign['id']}/drafts",
        json={"lead_id": lead["id"]},
    )
    assert draft_response.status_code == 200
    return campaign, draft_response.json()


def test_send_approved_draft_and_persist_history(
    client: TestClient,
    db,
    monkeypatch,
) -> None:
    campaign, draft = create_sendable_draft(client, monkeypatch)
    client.post(f"/api/campaigns/drafts/{draft['id']}/approve")

    result = send_draft(
        db,
        draft_id=draft["id"],
        campaign_id=campaign["id"],
        provider=MockGmailProvider(message_id="gmail-message-1"),
    )

    assert result.status == "Sent"
    assert result.gmail_message_id == "gmail-message-1"
    assert result.sent_at is not None
    history = client.get(
        "/api/campaigns/email-history",
        params={"campaign_id": campaign["id"]},
    )
    assert history.status_code == 200
    assert history.json()[0]["draft_id"] == draft["id"]


def test_email_history_search_filters_actual_records(
    client: TestClient,
    db,
    monkeypatch,
) -> None:
    campaign, draft = create_sendable_draft(client, monkeypatch)
    client.post(f"/api/campaigns/drafts/{draft['id']}/approve")
    send_draft(
        db,
        draft_id=draft["id"],
        campaign_id=campaign["id"],
        provider=MockGmailProvider(),
    )

    by_recipient = client.get(
        "/api/campaigns/email-history",
        params={"history_search": "buyer@example.com"},
    )
    by_subject = client.get(
        "/api/campaigns/email-history",
        params={"history_search": "Partnership inquiry"},
    )
    no_match = client.get(
        "/api/campaigns/email-history",
        params={"history_search": "not-a-record"},
    )

    assert by_recipient.status_code == 200
    assert [item["recipient_email"] for item in by_recipient.json()] == ["buyer@example.com"]
    assert len(by_subject.json()) == 1
    assert no_match.json() == []


def test_unapproved_already_sent_and_invalid_recipient_are_blocked(
    client: TestClient,
    db,
    monkeypatch,
) -> None:
    _, draft = create_sendable_draft(client, monkeypatch)

    with __import__("pytest").raises(SendConflictError):
        send_draft(
            db,
            draft_id=draft["id"],
            campaign_id=draft["campaign_id"],
            provider=MockGmailProvider(),
        )

    client.post(f"/api/campaigns/drafts/{draft['id']}/approve")
    send_draft(
        db,
        draft_id=draft["id"],
        campaign_id=draft["campaign_id"],
        provider=MockGmailProvider(),
    )
    with __import__("pytest").raises(SendConflictError):
        send_draft(
            db,
            draft_id=draft["id"],
            campaign_id=draft["campaign_id"],
            provider=MockGmailProvider(),
        )

    lead_response = client.post(
        "/api/leads",
        json={
            "company_name": "Invalid Recipient",
            "email": "invalid@example",
            "country": "United States",
            "buyer_type": "Business",
        },
    )
    assert lead_response.status_code == 422


def test_send_endpoint_blocks_an_already_sent_draft(
    client: TestClient,
    db,
    monkeypatch,
) -> None:
    campaign, draft = create_sendable_draft(client, monkeypatch)
    client.post(f"/api/campaigns/drafts/{draft['id']}/approve")
    send_draft(
        db,
        draft_id=draft["id"],
        campaign_id=campaign["id"],
        provider=MockGmailProvider(),
    )

    response = client.post(
        f"/api/campaigns/{campaign['id']}/drafts/{draft['id']}/send"
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "This draft has already been sent or attempted."


def test_concurrent_send_requests_call_gmail_once(tmp_path) -> None:
    engine = create_engine(
        f"sqlite:///{tmp_path / 'concurrency.db'}",
        connect_args={"timeout": 30, "check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    with session_factory() as setup_db:
        lead = Lead(
            company_name="Concurrent Buyer",
            email="buyer@example.com",
            normalized_email="buyer@example.com",
            country="United States",
            buyer_type="Business",
        )
        campaign = EmailCampaign(
            name="Concurrent Campaign",
            subject="",
            body="",
            status="Draft",
            product_name="Singing Bowls",
            product_description="Handcrafted bowls for wellness businesses.",
            leads=[lead],
        )
        setup_db.add_all([lead, campaign])
        setup_db.flush()
        draft = EmailDraft(
            campaign_id=campaign.id,
            lead_id=lead.id,
            subject="Partnership inquiry",
            body=(
                "Dear Concurrent Buyer,\n\nWe would like to discuss a partnership.\n\n"
                "Best regards,\nExport Sales Team"
            ),
            status="approved",
        )
        setup_db.add(draft)
        setup_db.commit()
        campaign_id = campaign.id
        draft_id = draft.id

    provider = MockGmailProvider()

    def attempt_send():
        with session_factory() as thread_db:
            try:
                return send_draft(
                    thread_db,
                    draft_id=draft_id,
                    campaign_id=campaign_id,
                    provider=provider,
                )
            except SendConflictError:
                return None

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: attempt_send(), range(2)))

    assert sum(result is not None for result in results) == 1
    assert provider.calls == 1
    engine.dispose()


def test_gmail_failures_rate_limits_and_uncertain_status(
    client: TestClient,
    db,
    monkeypatch,
) -> None:
    _, draft = create_sendable_draft(client, monkeypatch)
    client.post(f"/api/campaigns/drafts/{draft['id']}/approve")
    rate_limit = HttpError(
        resp=Response({"status": "429"}),
        content=b'{"error":{"message":"rate limit"}}',
    )
    result = send_draft(
        db,
        draft_id=draft["id"],
        campaign_id=draft["campaign_id"],
        provider=MockGmailProvider(error=rate_limit),
    )
    assert result.status == "Failed"
    assert "rate limit" in (result.error_detail or "").lower()

    second = client.post(
        "/api/leads",
        json={
            "company_name": "Timeout Buyer",
            "email": "timeout@example.com",
            "country": "United States",
            "buyer_type": "Business",
        },
    ).json()
    campaign = client.post(
        "/api/campaigns",
        json={
            "name": "Timeout Campaign",
            "product_name": "Singing Bowls",
            "product_description": "Handcrafted bowls for wellness businesses.",
            "lead_ids": [second["id"]],
        },
    ).json()
    class Provider:
        model = "mock-gemini"

        def generate_outreach_email(self, lead, **kwargs):
            from backend.schemas.outreach import OutreachEmailResult

            return OutreachEmailResult(
                subject="Partnership inquiry",
                body=("Dear Timeout Buyer,\n\nWe would like to discuss a partnership.\n\n"
                      "Best regards,\nExport Sales Team"),
            )

    monkeypatch.setattr("backend.routes.outreach._provider", lambda: Provider())
    second_draft = client.post(
        f"/api/campaigns/{campaign['id']}/drafts",
        json={"lead_id": second["id"]},
    ).json()
    client.post(f"/api/campaigns/drafts/{second_draft['id']}/approve")
    result = send_draft(
        db,
        draft_id=second_draft["id"],
        campaign_id=campaign["id"],
        provider=MockGmailProvider(error=TimeoutError("network timeout")),
    )
    assert result.status == "Delivery status unknown"
    assert result.gmail_message_id is None
    with pytest.raises(SendConflictError):
        send_draft(
            db,
            draft_id=second_draft["id"],
            campaign_id=campaign["id"],
            provider=MockGmailProvider(),
        )


@pytest.mark.parametrize(
    ("http_status", "expected_status"),
    [
        (400, "Failed"),
        (429, "Failed"),
        (408, "Delivery status unknown"),
        (500, "Delivery status unknown"),
        (503, "Delivery status unknown"),
    ],
)
def test_gmail_http_outcomes_are_classified_without_retrying(
    client: TestClient,
    db,
    monkeypatch,
    http_status: int,
    expected_status: str,
) -> None:
    campaign, draft = create_sendable_draft(client, monkeypatch)
    client.post(f"/api/campaigns/drafts/{draft['id']}/approve")
    provider = MockGmailProvider(
        error=HttpError(
            resp=Response({"status": str(http_status)}),
            content=b'{"error":{"message":"mock provider response"}}',
        )
    )

    result = send_draft(
        db,
        draft_id=draft["id"],
        campaign_id=campaign["id"],
        provider=provider,
    )

    assert result.status == expected_status
    assert provider.calls == 1
    with pytest.raises(SendConflictError):
        send_draft(
            db,
            draft_id=draft["id"],
            campaign_id=campaign["id"],
            provider=MockGmailProvider(),
        )


def test_bulk_send_counts_uncertain_delivery_separately(
    client: TestClient,
    db,
    monkeypatch,
) -> None:
    campaign, first_draft = create_sendable_draft(client, monkeypatch)
    second_lead = client.post(
        "/api/leads",
        json={
            "company_name": "Second Bulk Buyer",
            "email": "second-bulk@example.com",
            "country": "United States",
            "buyer_type": "Business",
        },
    ).json()
    campaign_update = client.put(
        f"/api/campaigns/{campaign['id']}",
        json={"lead_ids": [first_draft["lead_id"], second_lead["id"]]},
    )
    assert campaign_update.status_code == 200

    class Provider:
        model = "mock-gemini"

        def generate_outreach_email(self, lead, **kwargs):
            from backend.schemas.outreach import OutreachEmailResult

            return OutreachEmailResult(
                subject="A partnership inquiry",
                body=(
                    "Dear buyer,\n\nWe would like to discuss a potential "
                    "partnership for our handcrafted singing bowls.\n\n"
                    "Best regards,\nExport Sales Team"
                ),
            )

    monkeypatch.setattr("backend.routes.outreach._provider", lambda: Provider())
    second_draft = client.post(
        f"/api/campaigns/{campaign['id']}/drafts",
        json={"lead_id": second_lead["id"]},
    ).json()
    client.post(f"/api/campaigns/drafts/{first_draft['id']}/approve")
    client.post(f"/api/campaigns/drafts/{second_draft['id']}/approve")
    providers = [
        MockGmailProvider(
            error=HttpError(
                resp=Response({"status": "500"}),
                content=b'{"error":{"message":"mock server failure"}}',
            )
        ),
        MockGmailProvider(
            error=HttpError(
                resp=Response({"status": "400"}),
                content=b'{"error":{"message":"mock request rejection"}}',
            )
        ),
    ]

    result = send_drafts_bulk(
        db,
        draft_ids=[first_draft["id"], second_draft["id"]],
        campaign_id=campaign["id"],
        provider_factory=lambda: providers.pop(0),
    )

    assert result.sent == 0
    assert result.failed == 1
    assert result.delivery_unknown == 1
    assert result.skipped == 0


def test_removing_campaign_lead_revokes_approval_and_send_checks_membership(
    client: TestClient,
    db,
    monkeypatch,
) -> None:
    campaign, draft = create_sendable_draft(client, monkeypatch)
    client.post(f"/api/campaigns/drafts/{draft['id']}/approve")

    response = client.put(
        f"/api/campaigns/{campaign['id']}",
        json={"lead_ids": []},
    )

    assert response.status_code == 200
    revoked = client.get(f"/api/campaigns/drafts/{draft['id']}").json()
    assert revoked["status"] == "draft"
    assert revoked["approved_at"] is None

    stored_draft = db.get(EmailDraft, draft["id"])
    assert stored_draft is not None
    stored_draft.status = "approved"
    db.commit()
    provider = MockGmailProvider()
    with pytest.raises(SendConflictError, match="no longer associated"):
        send_draft(
            db,
            draft_id=draft["id"],
            campaign_id=campaign["id"],
            provider=provider,
        )
    assert provider.calls == 0


def test_bulk_send_records_partial_success_and_skips_unapproved(
    client: TestClient,
    db,
    monkeypatch,
) -> None:
    _, approved_draft = create_sendable_draft(client, monkeypatch)
    client.post(f"/api/campaigns/drafts/{approved_draft['id']}/approve")

    second_lead = client.post(
        "/api/leads",
        json={
            "company_name": "Second Buyer",
            "email": "second@example.com",
            "country": "United States",
            "buyer_type": "Business",
        },
    ).json()
    second_campaign = client.post(
        "/api/campaigns",
        json={
            "name": "Second Campaign",
            "product_name": "Singing Bowls",
            "product_description": "Handcrafted bowls for wellness businesses.",
            "lead_ids": [second_lead["id"]],
        },
    ).json()

    class Provider:
        model = "mock-gemini"

        def generate_outreach_email(self, lead, **kwargs):
            from backend.schemas.outreach import OutreachEmailResult

            return OutreachEmailResult(
                subject="Partnership inquiry",
                body=("Dear Second Buyer,\n\nWe would like to discuss a partnership.\n\n"
                      "Best regards,\nExport Sales Team"),
            )

    monkeypatch.setattr("backend.routes.outreach._provider", lambda: Provider())
    unapproved_draft = client.post(
        f"/api/campaigns/{second_campaign['id']}/drafts",
        json={"lead_id": second_lead["id"]},
    ).json()

    result = send_drafts_bulk(
        db,
        draft_ids=[approved_draft["id"], unapproved_draft["id"]],
        campaign_id=approved_draft["campaign_id"],
        provider_factory=lambda: MockGmailProvider(),
    )

    assert result.sent == 1
    assert result.failed == 0
    assert result.delivery_unknown == 0
    assert result.skipped == 1
    assert result.items[1]["status"] == "Skipped"
