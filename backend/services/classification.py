from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..models import AIClassification, Lead
from ..schemas.classification import (
    ClassificationBulkResult,
    ClassificationResponse,
    ClassificationResult,
)
from .gemini import ClassificationProvider, GeminiClassificationError


class ClassificationNotFoundError(LookupError):
    pass


def get_classification(db: Session, lead_id: int) -> AIClassification:
    classification = db.scalar(
        select(AIClassification).where(AIClassification.lead_id == lead_id)
    )
    if classification is None:
        raise ClassificationNotFoundError("Classification not found")
    return classification


def classify_lead(
    db: Session,
    lead: Lead,
    provider: ClassificationProvider,
    *,
    force_reclassify: bool = False,
    product_context: str = "Handcrafted Indian singing bowls for export",
) -> tuple[AIClassification, bool]:
    existing = db.scalar(
        select(AIClassification).where(AIClassification.lead_id == lead.id)
    )
    if existing and not force_reclassify:
        return existing, False

    result = provider.classify(lead, product_context)
    if not isinstance(result, ClassificationResult):
        raise GeminiClassificationError(
            "Gemini returned an invalid classification response."
        )
    if existing:
        existing.buyer_type = result.buyer_type
        existing.business_category = result.business_category
        existing.product_relevance = result.product_relevance
        existing.confidence_score = result.confidence_score
        existing.explanation = result.explanation
        existing.model_name = getattr(provider, "model", None)
        classification = existing
    else:
        classification = AIClassification(
            lead_id=lead.id,
            buyer_type=result.buyer_type,
            business_category=result.business_category,
            product_relevance=result.product_relevance,
            confidence_score=result.confidence_score,
            explanation=result.explanation,
            model_name=getattr(provider, "model", None),
        )
        db.add(classification)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise GeminiClassificationError("Unable to store classification") from exc
    db.refresh(classification)
    return classification, True


def classify_leads_bulk(
    db: Session,
    lead_ids: list[int],
    provider: ClassificationProvider,
    *,
    force_reclassify: bool = False,
) -> ClassificationBulkResult:
    classified = reused = failed = 0
    items: list[dict[str, object]] = []
    for lead_id in lead_ids:
        lead = db.get(Lead, lead_id)
        if lead is None:
            failed += 1
            items.append({"lead_id": lead_id, "status": "failed", "message": "Lead not found"})
            continue
        try:
            classification, changed = classify_lead(
                db,
                lead,
                provider,
                force_reclassify=force_reclassify,
            )
            if changed:
                classified += 1
            else:
                reused += 1
            items.append(
                {
                    "lead_id": lead_id,
                    "status": "classified" if changed else "reused",
                    "classification": ClassificationResponse.model_validate(classification).model_dump(),
                }
            )
        except GeminiClassificationError as exc:
            failed += 1
            items.append({"lead_id": lead_id, "status": "failed", "message": str(exc)})
    return ClassificationBulkResult(
        classified=classified,
        reused=reused,
        failed=failed,
        items=items,
    )
