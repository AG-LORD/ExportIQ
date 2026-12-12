import asyncio
import csv
import io

import pytest
from fastapi.testclient import TestClient

from backend.schemas.discovery import DiscoverySearchRequest
from backend.services.discovery import GooglePlacesClient
from backend.routes.leads import _csv_safe


def discovery_payload() -> dict:
    return {
        "place_id": "places/ChIJtest",
        "name": "Houston Singing Bowl House",
        "address": "100 Main Street, Houston, TX",
        "phone": "+1 713-555-0100",
        "website": "https://example.com",
        "rating": 4.7,
        "category": "Home goods store",
        "country": "United States",
        "state": "Texas",
        "city": "Houston",
        "query": "Singing Bowls in Houston, Texas, United States",
    }


def test_google_places_client_maps_official_response(monkeypatch) -> None:
    class FakeResponse:
        status_code = 200

        def json(self) -> dict:
            return {
                "places": [
                    {
                        "id": "places/ChIJtest",
                        "displayName": {"text": "Houston Singing Bowl House"},
                        "formattedAddress": "100 Main Street, Houston, TX",
                        "nationalPhoneNumber": "+1 713-555-0100",
                        "websiteUri": "https://example.com",
                        "rating": 4.7,
                        "primaryType": "home_goods_store",
                        "primaryTypeDisplayName": {"text": "Home goods store"},
                    }
                ],
                "nextPageToken": "next-token",
            }

    class FakeAsyncClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args) -> None:
            return None

        async def post(self, *args, **kwargs):
            assert kwargs["headers"]["X-Goog-Api-Key"] == "test-key"
            assert "places.id" in kwargs["headers"]["X-Goog-FieldMask"]
            assert kwargs["json"]["textQuery"] == (
                "Singing Bowls in Houston, Texas, United States"
            )
            return FakeResponse()

    monkeypatch.setattr("backend.services.discovery.httpx.AsyncClient", FakeAsyncClient)
    client = GooglePlacesClient(api_key="test-key")
    result = asyncio.run(
        client.search(
            DiscoverySearchRequest(
                keyword="Singing Bowls",
                country="United States",
                state="Texas",
                city="Houston",
            )
        )
    )

    assert result.items[0].place_id == "places/ChIJtest"
    assert result.items[0].rating == 4.7
    assert result.next_page_token == "next-token"


def test_save_and_duplicate_discovery_lead(client: TestClient) -> None:
    first = client.post("/api/discovery/leads", json=discovery_payload())
    duplicate = client.post("/api/discovery/leads", json=discovery_payload())

    assert first.status_code == 200
    assert first.json()["status"] == "created"
    assert duplicate.status_code == 200
    assert duplicate.json()["status"] == "duplicate"

    leads = client.get("/api/leads")
    assert leads.json()["total"] == 1
    assert leads.json()["items"][0]["google_place_id"] == "places/ChIJtest"


def test_bulk_save_reports_duplicates(client: TestClient) -> None:
    client.post("/api/discovery/leads", json=discovery_payload())

    response = client.post(
        "/api/discovery/leads/bulk",
        json={"items": [discovery_payload(), discovery_payload()]},
    )

    assert response.status_code == 200
    assert response.json()["created"] == 0
    assert response.json()["duplicates"] == 2
    assert {item["place_id"] for item in response.json()["items"]} == {
        "places/ChIJtest"
    }


def test_csv_import_prevents_duplicates(client: TestClient) -> None:
    csv_content = (
        "company_name,email,phone,website,address,country,state,city,buyer_type,"
        "business_category,source\n"
        "Northstar Imports,buyer@example.com,+1 713-555-0101,"
        "https://northstar.example,1 Market St,United States,Texas,Houston,"
        "Business,Importer,CSV Import\n"
        "Northstar Imports,buyer@example.com,+1 713-555-0101,"
        "https://northstar.example,1 Market St,United States,Texas,Houston,"
        "Business,Importer,CSV Import\n"
    )

    response = client.post(
        "/api/discovery/import-csv",
        files={"file": ("buyers.csv", csv_content, "text/csv")},
    )

    assert response.status_code == 200
    assert response.json()["created"] == 1
    assert response.json()["duplicates"] == 1
    assert response.json()["failed"] == 0


def test_csv_import_maps_buyer_type_alias_to_business_category(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/discovery/import-csv",
        files={
            "file": (
                "buyer-type.csv",
                "company_name,country,buyer_type\n"
                "Wholesale Buyer,United States,Wholesaler\n",
                "text/csv",
            )
        },
    )

    assert response.status_code == 200
    lead = client.get("/api/leads").json()["items"][0]
    assert lead["buyer_type"] == "Business"
    assert lead["business_category"] == "Wholesaler"


def test_csv_import_rejects_oversized_upload(client: TestClient) -> None:
    content = b"company_name,country\n" + b"x" * (5 * 1024 * 1024)

    response = client.post(
        "/api/discovery/import-csv",
        files={"file": ("oversized.csv", content, "text/csv")},
    )

    assert response.status_code == 413
    assert client.get("/api/leads").json()["total"] == 0


@pytest.mark.parametrize(
    "value",
    [
        "=1+1",
        "+1+1",
        "-1+1",
        "@SUM(1,1)",
        "\t=1+1",
        " \r\n=1+1",
        "\x00@SUM(1,1)",
        "\ufeff=1+1",
    ],
)
def test_csv_export_sanitizes_formula_values_after_whitespace_and_controls(
    value: str,
) -> None:
    assert _csv_safe(value) == f"'{value}"


def test_csv_export_applies_formula_sanitization_to_string_fields(
    client: TestClient,
) -> None:
    created = client.post(
        "/api/leads",
        json={
            "company_name": "Spreadsheet Test Buyer",
            "country": "United States",
            "buyer_type": "Business",
            "phone": "\t=1+1",
        },
    )
    assert created.status_code == 201

    response = client.get("/api/leads/export")

    assert response.status_code == 200
    exported = next(csv.DictReader(io.StringIO(response.text)))
    assert exported["phone"] == "'\t=1+1"


def test_email_validation_updates_status(client: TestClient, monkeypatch) -> None:
    lead = client.post(
        "/api/leads",
        json={
            "company_name": "Validation Buyer",
            "email": "buyer@example.com",
            "country": "United States",
            "buyer_type": "Business",
        },
    ).json()

    async def fake_validation(email: str | None):
        from backend.schemas.lead import EmailValidationResult

        return EmailValidationResult(
            email=email,
            status="valid",
            syntax_valid=True,
            domain_has_mx=True,
            message="Validated",
        )

    monkeypatch.setattr("backend.routes.leads.validate_email_address", fake_validation)
    response = client.post(f"/api/leads/{lead['id']}/validate-email")

    assert response.status_code == 200
    assert response.json()["status"] == "valid"
    assert client.get(f"/api/leads/{lead['id']}").json()["email_validation_status"] == "valid"


def test_email_change_resets_previous_validation(client: TestClient, monkeypatch) -> None:
    lead = client.post(
        "/api/leads",
        json={
            "company_name": "Validation Buyer",
            "email": "buyer@example.com",
            "country": "United States",
            "buyer_type": "Business",
        },
    ).json()

    async def successful_validation(email: str | None):
        from backend.schemas.lead import EmailValidationResult

        return EmailValidationResult(
            email=email,
            status="valid",
            syntax_valid=True,
            domain_has_mx=True,
            message="Syntax is valid and the domain publishes MX records.",
        )

    monkeypatch.setattr(
        "backend.routes.leads.validate_email_address",
        successful_validation,
    )
    validation = client.post(f"/api/leads/{lead['id']}/validate-email")
    assert validation.status_code == 200
    assert client.get(f"/api/leads/{lead['id']}").json()["email_validation_status"] == "valid"

    updated = client.put(
        f"/api/leads/{lead['id']}",
        json={"email": "new-buyer@example.com"},
    )

    assert updated.status_code == 200
    assert updated.json()["email"] == "new-buyer@example.com"
    assert updated.json()["email_validation_status"] == "unverified"


def test_mx_unavailable_leaves_status_unverified(client: TestClient, monkeypatch) -> None:
    lead = client.post(
        "/api/leads",
        json={
            "company_name": "Unavailable MX Buyer",
            "email": "buyer@example.com",
            "country": "United States",
            "buyer_type": "Business",
        },
    ).json()
    monkeypatch.setattr(
        "backend.services.email_validation._check_mx",
        lambda domain: None,
    )

    response = client.post(f"/api/leads/{lead['id']}/validate-email")

    assert response.status_code == 200
    assert response.json()["status"] == "unverified"
    assert response.json()["domain_has_mx"] is None
    assert "MX verification was unavailable" in response.json()["message"]
    assert (
        client.get(f"/api/leads/{lead['id']}").json()["email_validation_status"]
        == "unverified"
    )


def test_validation_exception_leaves_status_unverified(
    client: TestClient,
    monkeypatch,
) -> None:
    lead = client.post(
        "/api/leads",
        json={
            "company_name": "Validation Failure Buyer",
            "email": "buyer@example.com",
            "country": "United States",
            "buyer_type": "Business",
        },
    ).json()

    async def unavailable_validation(email: str | None):
        raise RuntimeError("DNS validation unavailable")

    monkeypatch.setattr(
        "backend.routes.leads.validate_email_address",
        unavailable_validation,
    )
    with pytest.raises(RuntimeError, match="DNS validation unavailable"):
        client.post(f"/api/leads/{lead['id']}/validate-email")

    assert (
        client.get(f"/api/leads/{lead['id']}").json()["email_validation_status"]
        == "unverified"
    )


def test_email_validation_rejects_syntax_without_dns() -> None:
    from backend.services.email_validation import validate_email_address

    result = asyncio.run(validate_email_address("not-an-email"))

    assert result.status == "invalid"
    assert result.syntax_valid is False
    assert result.domain_has_mx is None
