from fastapi.testclient import TestClient

from backend.core.config import Settings
from backend.schemas.classification import ClassificationResult
from backend.services.gemini import GeminiClassificationService


class MockClassificationProvider:
    def __init__(self) -> None:
        self.calls = 0
        self.model = "mock-gemini"

    def classify(self, lead, product_context: str) -> ClassificationResult:
        self.calls += 1
        return ClassificationResult(
            buyer_type="Business buyer",
            business_category="Wellness store",
            product_relevance="High",
            confidence_score=0.91,
            explanation="The company name and category indicate a wellness retailer.",
        )


def create_lead(client: TestClient, company_name: str = "Wellness Market") -> dict:
    response = client.post(
        "/api/leads",
        json={
            "company_name": company_name,
            "website": "https://example.com",
            "country": "United States",
            "state": "Texas",
            "city": "Houston",
            "buyer_type": "Business",
            "business_category": "Wellness store",
        },
    )
    assert response.status_code == 201
    return response.json()


def test_classify_lead_persists_structured_result(
    client: TestClient,
    monkeypatch,
) -> None:
    lead = create_lead(client)
    provider = MockClassificationProvider()
    monkeypatch.setattr(
        "backend.routes.classification._provider",
        lambda: provider,
    )

    response = client.post(f"/api/classifications/leads/{lead['id']}")

    assert response.status_code == 201
    assert response.json()["buyer_type"] == "Business buyer"
    assert response.json()["business_category"] == "Wellness store"
    assert response.json()["confidence_score"] == 0.91
    assert response.json()["model_name"] == "mock-gemini"
    assert provider.calls == 1


def test_relevant_lead_edits_invalidate_classification_but_phone_edits_do_not(
    client: TestClient,
    monkeypatch,
) -> None:
    lead = create_lead(client)
    provider = MockClassificationProvider()
    monkeypatch.setattr("backend.routes.classification._provider", lambda: provider)
    classified = client.post(f"/api/classifications/leads/{lead['id']}")
    assert classified.status_code == 201

    unrelated_edit = client.put(
        f"/api/leads/{lead['id']}",
        json={"phone": "+1 713-555-0101"},
    )
    assert unrelated_edit.status_code == 200
    assert unrelated_edit.json()["classification"]["id"] == classified.json()["id"]

    relevant_edit = client.put(
        f"/api/leads/{lead['id']}",
        json={"country": "Canada"},
    )
    assert relevant_edit.status_code == 200
    assert relevant_edit.json()["classification"] is None
    assert provider.calls == 1


def test_existing_classification_is_reused_until_reclassification(
    client: TestClient,
    monkeypatch,
) -> None:
    lead = create_lead(client)
    provider = MockClassificationProvider()
    monkeypatch.setattr(
        "backend.routes.classification._provider",
        lambda: provider,
    )

    first = client.post(f"/api/classifications/leads/{lead['id']}")
    reused = client.post(f"/api/classifications/leads/{lead['id']}")
    reclassified = client.post(
        f"/api/classifications/leads/{lead['id']}?force_reclassify=true"
    )

    assert first.status_code == 201
    assert reused.json()["id"] == first.json()["id"]
    assert reclassified.json()["id"] == first.json()["id"]
    assert provider.calls == 2


def test_bulk_classification_reports_reused_and_missing_leads(
    client: TestClient,
    monkeypatch,
) -> None:
    first = create_lead(client, "First Wellness Store")
    second = create_lead(client, "Second Wellness Store")
    provider = MockClassificationProvider()
    monkeypatch.setattr(
        "backend.routes.classification._provider",
        lambda: provider,
    )
    client.post(f"/api/classifications/leads/{first['id']}")

    response = client.post(
        "/api/classifications/bulk",
        json={"lead_ids": [first["id"], second["id"], 999999]},
    )

    assert response.status_code == 200
    assert response.json()["classified"] == 1
    assert response.json()["reused"] == 1
    assert response.json()["failed"] == 1


def test_classification_filters_and_lead_management_filter(
    client: TestClient,
    monkeypatch,
) -> None:
    lead = create_lead(client)
    monkeypatch.setattr(
        "backend.routes.classification._provider",
        lambda: MockClassificationProvider(),
    )
    client.post(f"/api/classifications/leads/{lead['id']}")

    classification_response = client.get(
        "/api/classifications",
        params={
            "buyer_type": "Business buyer",
            "business_category": "Wellness store",
            "product_relevance": "High",
        },
    )
    lead_response = client.get(
        "/api/leads",
        params={
            "classification_status": "classified",
            "classification_category": "Wellness store",
            "classification_relevance": "High",
        },
    )

    assert classification_response.status_code == 200
    assert classification_response.json()["total"] == 1
    assert lead_response.status_code == 200
    assert lead_response.json()["total"] == 1
    assert lead_response.json()["items"][0]["classification"]["confidence_score"] == 0.91


def test_invalid_gemini_response_is_not_persisted(
    client: TestClient,
    monkeypatch,
) -> None:
    lead = create_lead(client)

    class InvalidProvider:
        model = "mock-gemini"

        def classify(self, lead, product_context: str):
            return {"buyer_type": "Unknown"}

    monkeypatch.setattr(
        "backend.routes.classification._provider",
        lambda: InvalidProvider(),
    )

    response = client.post(f"/api/classifications/leads/{lead['id']}")

    assert response.status_code == 502
    assert client.get(f"/api/classifications/leads/{lead['id']}").status_code == 404


def test_gemini_service_validates_structured_sdk_response() -> None:
    expected = ClassificationResult(
        buyer_type="Individual buyer",
        business_category="Not applicable",
        product_relevance="Unknown",
        confidence_score=0.42,
        explanation="Only a personal name and location were provided.",
    )

    class MockModels:
        def generate_content(self, **kwargs):
            assert kwargs["model"] == "test-model"
            assert kwargs["config"].response_mime_type == "application/json"
            return type("Response", (), {"parsed": expected, "text": None})()

    client = type(
        "Client",
        (),
        {"models": MockModels()},
    )()
    service = GeminiClassificationService(
        api_key="test-key",
        model="test-model",
        client=client,
    )
    lead = type(
        "Lead",
        (),
        {
            "company_name": "Private Buyer",
            "contact_person": None,
            "website": None,
            "address": None,
            "country": "United States",
            "state": None,
            "city": None,
            "buyer_type": "Individual",
            "business_category": None,
            "discovery_query": None,
            "google_rating": None,
        },
    )()

    result = service.classify(lead, "Singing bowls")

    assert result == expected


def test_default_gemini_model_is_used_for_classification_and_outreach(
    monkeypatch,
) -> None:
    expected_model = "gemini-3.5-flash-lite"
    assert Settings(_env_file=None).gemini_model == expected_model

    class MockModels:
        def __init__(self) -> None:
            self.models_used: list[str] = []

        def generate_content(self, **kwargs):
            self.models_used.append(kwargs["model"])
            if kwargs["config"].response_schema is ClassificationResult:
                return type(
                    "Response",
                    (),
                    {
                        "parsed": ClassificationResult(
                            buyer_type="Business buyer",
                            business_category="Other",
                            product_relevance="Unknown",
                            confidence_score=0.5,
                            explanation="Insufficient evidence was provided for a stronger classification.",
                        ),
                        "text": None,
                    },
                )()
            return type(
                "Response",
                (),
                {
                    "parsed": {
                        "subject": "A product partnership inquiry",
                        "body": (
                            "Dear Buyer,\n\nWe would like to discuss a potential "
                            "product partnership.\n\nBest regards,\nExport Sales Team"
                        ),
                    },
                    "text": None,
                },
            )()

    models = MockModels()
    client = type("Client", (), {"models": models})()
    monkeypatch.setattr(
        "backend.services.gemini.get_settings",
        lambda: type(
            "Settings",
            (),
            {
                "gemini_api_key": "test-key",
                "gemini_model": expected_model,
            },
        )(),
    )
    service = GeminiClassificationService(client=client)
    lead = type(
        "Lead",
        (),
        {
            "company_name": "Buyer",
            "contact_person": None,
            "website": None,
            "address": None,
            "country": "United States",
            "state": None,
            "city": None,
            "buyer_type": "Business",
            "business_category": None,
            "discovery_query": None,
            "google_rating": None,
            "classification": None,
        },
    )()

    service.classify(lead, "Singing bowls")
    service.generate_outreach_email(
        lead,
        product_name="Singing Bowls",
        product_description="Handcrafted bowls for wellness businesses.",
        target_market="United States",
        tone="Professional",
        additional_instructions=None,
    )

    assert models.models_used == [expected_model, expected_model]
