import csv
import io
import unicodedata

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy import update
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models import Lead, LeadSource
from ..schemas.lead import (
    EmailValidationResult,
    LeadBulkDelete,
    LeadBulkResult,
    LeadBulkUpdate,
    LeadCreate,
    LeadListResponse,
    LeadResponse,
    LeadUpdate,
)
from ..services.email_validation import validate_email_address
from ..services.leads import (
    LeadConflictError,
    LeadNotFoundError,
    create_lead,
    bulk_delete_leads,
    bulk_update_lead_status,
    delete_lead,
    get_lead,
    list_leads,
    update_lead,
)

router = APIRouter(prefix="/leads", tags=["leads"])


def _csv_safe(value: object) -> object:
    text = "" if value is None else str(value)
    prefix_index = 0
    while prefix_index < len(text):
        character = text[prefix_index]
        if (
            character == "\ufeff"
            or character.isspace()
            or unicodedata.category(character) == "Cc"
        ):
            prefix_index += 1
        else:
            break
    if prefix_index < len(text) and text[prefix_index] in "=+-@":
        return f"'{text}"
    return text


@router.get("", response_model=LeadListResponse)
def read_leads(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(default=None, max_length=255),
    country: str | None = Query(default=None, max_length=100),
    city: str | None = Query(default=None, max_length=100),
    buyer_type: str | None = Query(default=None, max_length=50),
    business_category: str | None = Query(default=None, max_length=100),
    source_id: int | None = Query(default=None, gt=0),
    validation_status: str | None = Query(
        default=None, pattern="^(unverified|valid|invalid)$"
    ),
    lead_status: str | None = Query(
        default=None,
        pattern="^(new|qualified|contacted|interested|not_interested)$",
    ),
    classification_status: str | None = Query(
        default=None,
        pattern="^(classified|unclassified)$",
    ),
    classification_category: str | None = Query(default=None, max_length=100),
    classification_relevance: str | None = Query(
        default=None,
        pattern="^(High|Medium|Low|Unknown)$",
    ),
    sort_by: str = Query(
        default="created_at",
        pattern="^(company_name|country|city|buyer_type|email_validation_status|lead_status|created_at|updated_at)$",
    ),
    sort_direction: str = Query(default="desc", pattern="^(asc|desc)$"),
    db: Session = Depends(get_db),
) -> LeadListResponse:
    items, total = list_leads(
        db,
        page=page,
        page_size=page_size,
        search=search,
        country=country,
        city=city,
        buyer_type=buyer_type,
        business_category=business_category,
        source_id=source_id,
        validation_status=validation_status,
        lead_status=lead_status,
        classification_status=classification_status,
        classification_category=classification_category,
        classification_relevance=classification_relevance,
        sort_by=sort_by,
        sort_direction=sort_direction,
    )
    return LeadListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/sources")
def read_sources(db: Session = Depends(get_db)) -> list[dict[str, int | str]]:
    sources = db.query(LeadSource).order_by(LeadSource.name).all()
    return [{"id": source.id, "name": source.name} for source in sources]


@router.get("/export")
def export_leads(
    search: str | None = Query(default=None, max_length=255),
    country: str | None = Query(default=None, max_length=100),
    city: str | None = Query(default=None, max_length=100),
    buyer_type: str | None = Query(default=None, max_length=50),
    business_category: str | None = Query(default=None, max_length=100),
    source_id: int | None = Query(default=None, gt=0),
    validation_status: str | None = Query(
        default=None, pattern="^(unverified|valid|invalid)$"
    ),
    lead_status: str | None = Query(
        default=None,
        pattern="^(new|qualified|contacted|interested|not_interested)$",
    ),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    items, _ = list_leads(
        db,
        page=1,
        page_size=10000,
        search=search,
        country=country,
        city=city,
        buyer_type=buyer_type,
        business_category=business_category,
        source_id=source_id,
        validation_status=validation_status,
        lead_status=lead_status,
        classification_status=None,
        classification_category=None,
        classification_relevance=None,
        sort_by="company_name",
        sort_direction="asc",
    )
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "id",
            "company_name",
            "contact_person",
            "email",
            "phone",
            "website",
            "address",
            "country",
            "state",
            "city",
            "buyer_type",
            "business_category",
            "source",
            "email_validation_status",
            "lead_status",
            "google_place_id",
            "created_at",
        ]
    )
    for lead in items:
        writer.writerow(
            [
                _csv_safe(lead.id),
                _csv_safe(lead.company_name),
                _csv_safe(lead.contact_person),
                _csv_safe(lead.email),
                _csv_safe(lead.phone),
                _csv_safe(lead.website),
                _csv_safe(lead.address),
                _csv_safe(lead.country),
                _csv_safe(lead.state),
                _csv_safe(lead.city),
                _csv_safe(lead.buyer_type),
                _csv_safe(lead.business_category),
                _csv_safe(lead.source.name if lead.source else ""),
                _csv_safe(lead.email_validation_status),
                _csv_safe(lead.lead_status),
                _csv_safe(lead.google_place_id),
                _csv_safe(lead.created_at.isoformat()),
            ]
        )
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="exportiq-leads.csv"'},
    )


@router.patch("/bulk/status", response_model=LeadBulkResult)
def update_leads_status(
    payload: LeadBulkUpdate,
    db: Session = Depends(get_db),
) -> LeadBulkResult:
    updated = bulk_update_lead_status(db, payload.lead_ids, payload.lead_status)
    return LeadBulkResult(updated=updated, failed=len(payload.lead_ids) - updated)


@router.delete("/bulk", response_model=LeadBulkResult)
def delete_leads_bulk(
    payload: LeadBulkDelete,
    db: Session = Depends(get_db),
) -> LeadBulkResult:
    deleted = bulk_delete_leads(db, payload.lead_ids)
    return LeadBulkResult(deleted=deleted, failed=len(payload.lead_ids) - deleted)


@router.post("/{lead_id}/validate-email", response_model=EmailValidationResult)
async def validate_lead_email(
    lead_id: int,
    db: Session = Depends(get_db),
) -> EmailValidationResult:
    try:
        lead = get_lead(db, lead_id)
    except LeadNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    email_to_validate = lead.email
    email_match = (
        Lead.email.is_(None)
        if email_to_validate is None
        else Lead.email == email_to_validate
    )
    reset_result = db.execute(
        update(Lead)
        .where(Lead.id == lead_id, email_match)
        .values(email_validation_status="unverified")
    )
    if reset_result.rowcount != 1:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Lead email changed before validation started. Please try again.",
        )
    db.commit()

    result = await validate_email_address(email_to_validate)
    validation_result = db.execute(
        update(Lead)
        .where(Lead.id == lead_id, email_match)
        .values(email_validation_status=result.status)
    )
    if validation_result.rowcount != 1:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Lead email changed during validation. Please validate the current address.",
        )
    db.commit()
    return result


@router.post("", response_model=LeadResponse, status_code=status.HTTP_201_CREATED)
def add_lead(payload: LeadCreate, db: Session = Depends(get_db)) -> Lead:
    try:
        return create_lead(db, payload)
    except LeadConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.get("/{lead_id}", response_model=LeadResponse)
def read_lead(lead_id: int, db: Session = Depends(get_db)) -> Lead:
    try:
        return get_lead(db, lead_id)
    except LeadNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.put("/{lead_id}", response_model=LeadResponse)
def replace_lead(
    lead_id: int, payload: LeadUpdate, db: Session = Depends(get_db)
) -> Lead:
    try:
        return update_lead(db, lead_id, payload)
    except LeadNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except LeadConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.delete("/{lead_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_lead(lead_id: int, db: Session = Depends(get_db)) -> None:
    try:
        delete_lead(db, lead_id)
    except LeadNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
