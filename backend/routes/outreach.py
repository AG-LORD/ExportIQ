from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..schemas.outreach import (
    CampaignCreate,
    CampaignListResponse,
    CampaignResponse,
    CampaignUpdate,
    DraftBulkGenerateRequest,
    DraftBulkResult,
    DraftGenerateRequest,
    DraftListResponse,
    DraftResponse,
    DraftUpdate,
)
from ..schemas.gmail import (
    EmailHistoryResponse,
    SendBulkRequest,
    SendBulkResult,
    SendPreview,
    SendResult,
)
from ..services.gmail import (
    GmailConnectionError,
    get_credentials,
)
from ..services.email_sending import (
    SendConflictError,
    get_send_preview,
    list_email_history,
    send_draft,
    send_drafts_bulk,
)
from ..services.gemini import GeminiClassificationError, GeminiClassificationService
from ..services.outreach import (
    OutreachConflictError,
    OutreachNotFoundError,
    create_campaign,
    delete_campaign,
    generate_draft,
    generate_drafts_bulk,
    get_campaign,
    get_draft,
    list_campaigns,
    list_drafts,
    set_draft_approval,
    update_campaign,
    update_draft,
)

router = APIRouter(prefix="/campaigns", tags=["campaigns"])


def _provider() -> GeminiClassificationService:
    return GeminiClassificationService()


@router.get("/email-history", response_model=list[EmailHistoryResponse])
def read_email_history(
    campaign_id: int | None = Query(default=None, gt=0),
    history_search: str | None = Query(default=None, max_length=255),
    history_status: str | None = Query(
        default=None,
        pattern="^(Pending|Sent|Failed|Delivery status unknown)$",
    ),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[EmailHistoryResponse]:
    items, _ = list_email_history(
        db,
        campaign_id=campaign_id,
        status=history_status,
        search=history_search,
        page=page,
        page_size=page_size,
    )
    return [EmailHistoryResponse.model_validate(item) for item in items]


@router.get("", response_model=CampaignListResponse)
def read_campaigns(
    campaign_status: str | None = Query(
        default=None,
        pattern="^(Draft|Ready for Review|Approved|Archived)$",
    ),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> CampaignListResponse:
    items, total = list_campaigns(
        db,
        status=campaign_status,
        page=page,
        page_size=page_size,
    )
    return CampaignListResponse(
        items=[CampaignResponse.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=CampaignResponse, status_code=status.HTTP_201_CREATED)
def add_campaign(
    payload: CampaignCreate,
    db: Session = Depends(get_db),
) -> CampaignResponse:
    try:
        return CampaignResponse.model_validate(create_campaign(db, payload))
    except OutreachConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.get("/{campaign_id}", response_model=CampaignResponse)
def read_campaign(
    campaign_id: int,
    db: Session = Depends(get_db),
) -> CampaignResponse:
    try:
        return CampaignResponse.model_validate(get_campaign(db, campaign_id))
    except OutreachNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.put("/{campaign_id}", response_model=CampaignResponse)
def edit_campaign(
    campaign_id: int,
    payload: CampaignUpdate,
    db: Session = Depends(get_db),
) -> CampaignResponse:
    try:
        return CampaignResponse.model_validate(update_campaign(db, campaign_id, payload))
    except OutreachNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except OutreachConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.delete("/{campaign_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_campaign(
    campaign_id: int,
    db: Session = Depends(get_db),
) -> None:
    try:
        delete_campaign(db, campaign_id)
    except OutreachNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except OutreachConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.get("/{campaign_id}/drafts", response_model=DraftListResponse)
def read_drafts(
    campaign_id: int,
    draft_status: str | None = Query(default=None, pattern="^(draft|approved)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> DraftListResponse:
    try:
        get_campaign(db, campaign_id)
    except OutreachNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    items, total = list_drafts(
        db,
        campaign_id=campaign_id,
        status=draft_status,
        page=page,
        page_size=page_size,
    )
    return DraftListResponse(
        items=[DraftResponse.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{campaign_id}/drafts/{draft_id}/preview", response_model=SendPreview)
def preview_draft(
    campaign_id: int,
    draft_id: int,
    db: Session = Depends(get_db),
) -> SendPreview:
    try:
        return get_send_preview(db, draft_id, campaign_id)
    except OutreachNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except SendConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/{campaign_id}/drafts/{draft_id}/send", response_model=SendResult)
def send_one_draft(
    campaign_id: int,
    draft_id: int,
    db: Session = Depends(get_db),
) -> SendResult:
    try:
        return send_draft(db, draft_id=draft_id, campaign_id=campaign_id)
    except OutreachNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except SendConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except GmailConnectionError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


@router.post("/{campaign_id}/drafts/send/bulk", response_model=SendBulkResult)
def send_bulk_drafts(
    campaign_id: int,
    payload: SendBulkRequest,
    db: Session = Depends(get_db),
) -> SendBulkResult:
    from ..services.gmail import GoogleGmailProvider

    try:
        credentials = get_credentials(db)
    except GmailConnectionError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    return send_drafts_bulk(
        db,
        draft_ids=payload.draft_ids,
        campaign_id=campaign_id,
        provider_factory=lambda: GoogleGmailProvider(credentials),
    )


@router.post("/{campaign_id}/drafts", response_model=DraftResponse)
def generate_one_draft(
    campaign_id: int,
    payload: DraftGenerateRequest,
    db: Session = Depends(get_db),
) -> DraftResponse:
    try:
        draft, _ = generate_draft(
            db,
            campaign_id=campaign_id,
            lead_id=payload.lead_id,
            provider=_provider(),
            regenerate=payload.regenerate,
        )
        return DraftResponse.model_validate(draft)
    except OutreachNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except OutreachConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except GeminiClassificationError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.post("/{campaign_id}/drafts/bulk", response_model=DraftBulkResult)
def generate_bulk_drafts(
    campaign_id: int,
    payload: DraftBulkGenerateRequest,
    db: Session = Depends(get_db),
) -> DraftBulkResult:
    try:
        get_campaign(db, campaign_id)
    except OutreachNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return generate_drafts_bulk(
        db,
        campaign_id=campaign_id,
        lead_ids=payload.lead_ids,
        provider=_provider(),
        regenerate=payload.regenerate,
    )


@router.get("/drafts/{draft_id}", response_model=DraftResponse)
def read_draft(
    draft_id: int,
    db: Session = Depends(get_db),
) -> DraftResponse:
    try:
        return DraftResponse.model_validate(get_draft(db, draft_id))
    except OutreachNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.put("/drafts/{draft_id}", response_model=DraftResponse)
def edit_draft(
    draft_id: int,
    payload: DraftUpdate,
    db: Session = Depends(get_db),
) -> DraftResponse:
    try:
        return DraftResponse.model_validate(update_draft(db, draft_id, payload))
    except OutreachNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/drafts/{draft_id}/regenerate", response_model=DraftResponse)
def regenerate_draft(
    draft_id: int,
    db: Session = Depends(get_db),
) -> DraftResponse:
    try:
        draft = get_draft(db, draft_id)
        regenerated, _ = generate_draft(
            db,
            campaign_id=draft.campaign_id,
            lead_id=draft.lead_id,
            provider=_provider(),
            regenerate=True,
        )
        return DraftResponse.model_validate(regenerated)
    except OutreachNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except (OutreachConflictError, GeminiClassificationError) as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.post("/drafts/{draft_id}/approve", response_model=DraftResponse)
def approve_draft(
    draft_id: int,
    db: Session = Depends(get_db),
) -> DraftResponse:
    try:
        return DraftResponse.model_validate(set_draft_approval(db, draft_id, True))
    except OutreachNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/drafts/{draft_id}/revoke", response_model=DraftResponse)
def revoke_draft(
    draft_id: int,
    db: Session = Depends(get_db),
) -> DraftResponse:
    try:
        return DraftResponse.model_validate(set_draft_approval(db, draft_id, False))
    except OutreachNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
