from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models import AIClassification, Lead
from ..schemas.classification import (
    ClassificationBulkRequest,
    ClassificationBulkResult,
    ClassificationListResponse,
    ClassificationResponse,
)
from ..services.classification import (
    ClassificationNotFoundError,
    classify_lead,
    classify_leads_bulk,
    get_classification,
)
from ..services.gemini import (
    GeminiClassificationError,
    GeminiClassificationService,
    GeminiConfigurationError,
)
from ..services.leads import LeadNotFoundError, get_lead

router = APIRouter(prefix="/classifications", tags=["classification"])


def _provider() -> GeminiClassificationService:
    return GeminiClassificationService()


@router.get("", response_model=ClassificationListResponse)
def list_classifications(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    buyer_type: str | None = Query(
        default=None,
        pattern="^(Business buyer|Individual buyer)$",
    ),
    business_category: str | None = Query(default=None, max_length=100),
    product_relevance: str | None = Query(
        default=None,
        pattern="^(High|Medium|Low|Unknown)$",
    ),
    db: Session = Depends(get_db),
) -> ClassificationListResponse:
    statement = select(AIClassification)
    count_statement = select(func.count()).select_from(AIClassification)
    if buyer_type:
        statement = statement.where(AIClassification.buyer_type == buyer_type)
        count_statement = count_statement.where(AIClassification.buyer_type == buyer_type)
    if business_category:
        statement = statement.where(
            AIClassification.business_category == business_category
        )
        count_statement = count_statement.where(
            AIClassification.business_category == business_category
        )
    if product_relevance:
        statement = statement.where(
            AIClassification.product_relevance == product_relevance
        )
        count_statement = count_statement.where(
            AIClassification.product_relevance == product_relevance
        )
    total = db.scalar(count_statement) or 0
    items = db.scalars(
        statement.order_by(AIClassification.updated_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return ClassificationListResponse(
        items=[ClassificationResponse.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post(
    "/leads/{lead_id}",
    response_model=ClassificationResponse,
    status_code=status.HTTP_201_CREATED,
)
def classify_one(
    lead_id: int,
    force_reclassify: bool = False,
    db: Session = Depends(get_db),
) -> ClassificationResponse:
    try:
        lead = get_lead(db, lead_id)
        classification, _ = classify_lead(
            db,
            lead,
            _provider(),
            force_reclassify=force_reclassify,
        )
        return ClassificationResponse.model_validate(classification)
    except LeadNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except GeminiConfigurationError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except GeminiClassificationError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.post("/bulk", response_model=ClassificationBulkResult)
def classify_bulk(
    payload: ClassificationBulkRequest,
    db: Session = Depends(get_db),
) -> ClassificationBulkResult:
    return classify_leads_bulk(
        db,
        payload.lead_ids,
        _provider(),
        force_reclassify=payload.force_reclassify,
    )


@router.get("/leads/{lead_id}", response_model=ClassificationResponse)
def read_classification(
    lead_id: int,
    db: Session = Depends(get_db),
) -> ClassificationResponse:
    try:
        return ClassificationResponse.model_validate(get_classification(db, lead_id))
    except ClassificationNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
