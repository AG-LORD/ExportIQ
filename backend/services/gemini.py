from __future__ import annotations

import logging
from typing import Protocol

from google import genai
from google.genai import errors, types
from pydantic import ValidationError

from ..core.config import get_settings
from ..models import Lead
from ..schemas.classification import ClassificationResult
from ..schemas.outreach import OutreachEmailResult

logger = logging.getLogger(__name__)


class ClassificationProvider(Protocol):
    def classify(self, lead: Lead, product_context: str) -> ClassificationResult: ...


class GeminiClassificationError(RuntimeError):
    pass


class GeminiConfigurationError(GeminiClassificationError):
    pass


class GeminiClassificationService:
    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        client: object | None = None,
    ) -> None:
        settings = get_settings()
        self.api_key = api_key or settings.gemini_api_key
        self.model = model or settings.gemini_model
        self._client = client

    def _get_client(self) -> object:
        if self._client is None:
            if not self.api_key:
                raise GeminiConfigurationError(
                    "Gemini API key is not configured. Set GEMINI_API_KEY."
                )
            self._client = genai.Client(api_key=self.api_key)
        return self._client

    def classify(self, lead: Lead, product_context: str) -> ClassificationResult:
        details = {
            "company_name": lead.company_name,
            "contact_person": lead.contact_person,
            "website": lead.website,
            "address": lead.address,
            "country": lead.country,
            "state": lead.state,
            "city": lead.city,
            "buyer_type_hint": lead.buyer_type,
            "business_category_hint": lead.business_category,
            "discovery_query": lead.discovery_query,
            "google_rating": lead.google_rating,
            "product_context": product_context,
        }
        prompt = (
            "Classify this potential export buyer using only the supplied evidence. "
            "Do not invent missing facts or infer a person is a business from a name alone. "
            "If evidence is insufficient, use Individual buyer only when the evidence clearly "
            "identifies a person, otherwise use Business buyer with Other and Unknown relevance "
            "only when the available evidence is genuinely insufficient. "
            "For individual buyers, business_category must be 'Not applicable'. "
            "Return only structured JSON.\n\n"
            f"Evidence: {details}"
        )

        client = self._get_client()
        try:
            response = client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=ClassificationResult,
                    temperature=0,
                ),
            )
        except errors.APIError as exc:
            if getattr(exc, "code", None) == 429:
                raise GeminiClassificationError(
                    "Gemini rate limit exceeded. Try again later."
                ) from exc
            logger.exception("Gemini classification request failed")
            raise GeminiClassificationError("Gemini classification request failed.") from exc
        except Exception as exc:
            logger.exception("Unexpected Gemini classification failure")
            raise GeminiClassificationError("Gemini classification request failed.") from exc

        try:
            if response.parsed is not None:
                return ClassificationResult.model_validate(response.parsed)
            return ClassificationResult.model_validate_json(response.text)
        except (ValidationError, ValueError, TypeError) as exc:
            raise GeminiClassificationError(
                "Gemini returned an invalid classification response."
            ) from exc

    def generate_outreach_email(
        self,
        lead: Lead,
        *,
        product_name: str,
        product_description: str,
        target_market: str | None,
        tone: str,
        additional_instructions: str | None,
    ) -> OutreachEmailResult:
        if not product_name.strip() or not product_description.strip():
            raise GeminiClassificationError(
                "Product name and description are required."
            )
        evidence = {
            "company_name": lead.company_name,
            "contact_person": lead.contact_person,
            "buyer_category": lead.classification.business_category
            if lead.classification
            else lead.business_category,
            "product_relevance": lead.classification.product_relevance
            if lead.classification
            else "Unknown",
            "country": lead.country,
            "state": lead.state,
            "city": lead.city,
            "website": lead.website,
            "product_name": product_name,
            "product_description": product_description,
            "target_market": target_market,
            "tone": tone,
            "additional_instructions": additional_instructions,
        }
        prompt = (
            "Write a concise B2B export outreach email using only the supplied evidence. "
            "Never invent certifications, prices, specifications, export experience, "
            "company claims, or contact details. If a detail is missing, omit it rather "
            "than guessing. Do not use spam-like urgency or deceptive claims. Include "
            "a greeting, introduction, relevant value proposition, clear call to action, "
            "and professional closing. Return only structured JSON.\n\n"
            f"Evidence: {evidence}"
        )
        client = self._get_client()
        try:
            response = client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=OutreachEmailResult,
                    temperature=0.3,
                ),
            )
        except errors.APIError as exc:
            if getattr(exc, "code", None) == 429:
                raise GeminiClassificationError(
                    "Gemini rate limit exceeded. Try again later."
                ) from exc
            logger.exception("Gemini outreach request failed")
            raise GeminiClassificationError("Gemini outreach request failed.") from exc
        except Exception as exc:
            logger.exception("Unexpected Gemini outreach failure")
            raise GeminiClassificationError("Gemini outreach request failed.") from exc
        try:
            if response.parsed is not None:
                return OutreachEmailResult.model_validate(response.parsed)
            return OutreachEmailResult.model_validate_json(response.text)
        except (ValidationError, ValueError, TypeError) as exc:
            raise GeminiClassificationError(
                "Gemini returned an invalid outreach response."
            ) from exc
