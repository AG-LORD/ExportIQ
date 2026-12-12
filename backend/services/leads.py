from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from ..models import AIClassification, Lead, LeadSource
from ..schemas.lead import LeadCreate, LeadUpdate


class LeadConflictError(ValueError):
    pass


class LeadNotFoundError(LookupError):
    pass


_CLASSIFICATION_INPUT_FIELDS = frozenset(
    {
        "company_name",
        "contact_person",
        "website",
        "address",
        "country",
        "state",
        "city",
        "buyer_type",
        "business_category",
        "discovery_query",
        "google_rating",
    }
)


def _normalize_email(value: str | None) -> str | None:
    return value.strip().lower() if value else None


def _validate_source(db: Session, source_id: int | None) -> None:
    if source_id is not None and db.get(LeadSource, source_id) is None:
        raise LeadConflictError("Lead source does not exist")


def _ensure_unique_email(db: Session, normalized_email: str | None, lead_id: int | None = None) -> None:
    if normalized_email is None:
        return
    statement = select(Lead.id).where(Lead.normalized_email == normalized_email)
    if lead_id is not None:
        statement = statement.where(Lead.id != lead_id)
    if db.scalar(statement.limit(1)) is not None:
        raise LeadConflictError("A lead with this email already exists")


def _ensure_unique_identity(db: Session, identity_key: str | None, lead_id: int | None = None) -> None:
    if identity_key is None:
        return
    statement = select(Lead.id).where(Lead.identity_key == identity_key)
    if lead_id is not None:
        statement = statement.where(Lead.id != lead_id)
    if db.scalar(statement.limit(1)) is not None:
        raise LeadConflictError("A matching lead already exists")


def create_lead(db: Session, payload: LeadCreate) -> Lead:
    normalized_email = _normalize_email(payload.email)
    _validate_source(db, payload.source_id)
    _ensure_unique_email(db, normalized_email)
    _ensure_unique_identity(db, payload.identity_key)
    lead = Lead(
        **payload.model_dump(exclude={"email"}),
        email=str(payload.email) if payload.email else None,
        normalized_email=normalized_email,
        email_validation_status="unverified",
    )
    db.add(lead)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise LeadConflictError("A lead with this email already exists") from exc
    db.refresh(lead)
    return lead


def get_lead(db: Session, lead_id: int) -> Lead:
    lead = db.get(Lead, lead_id)
    if lead is None:
        raise LeadNotFoundError("Lead not found")
    return lead


def list_leads(
    db: Session,
    *,
    page: int,
    page_size: int,
    search: str | None,
    country: str | None,
    city: str | None,
    buyer_type: str | None,
    business_category: str | None,
    source_id: int | None,
    validation_status: str | None,
    lead_status: str | None,
    classification_status: str | None,
    classification_category: str | None,
    classification_relevance: str | None,
    sort_by: str,
    sort_direction: str,
) -> tuple[list[Lead], int]:
    statement = select(Lead).options(selectinload(Lead.classification))
    count_statement = select(func.count()).select_from(Lead)
    if search:
        pattern = f"%{search.strip()}%"
        search_filter = (
            Lead.company_name.ilike(pattern)
            | Lead.contact_person.ilike(pattern)
            | Lead.email.ilike(pattern)
            | Lead.phone.ilike(pattern)
            | Lead.address.ilike(pattern)
            | Lead.state.ilike(pattern)
            | Lead.city.ilike(pattern)
            | Lead.country.ilike(pattern)
        )
        statement = statement.where(search_filter)
        count_statement = count_statement.where(search_filter)
    if country:
        statement = statement.where(Lead.country.ilike(country.strip()))
        count_statement = count_statement.where(Lead.country.ilike(country.strip()))
    if city:
        statement = statement.where(Lead.city.ilike(city.strip()))
        count_statement = count_statement.where(Lead.city.ilike(city.strip()))
    if buyer_type:
        statement = statement.where(Lead.buyer_type.ilike(buyer_type.strip()))
        count_statement = count_statement.where(Lead.buyer_type.ilike(buyer_type.strip()))
    if business_category:
        statement = statement.where(Lead.business_category.ilike(business_category.strip()))
        count_statement = count_statement.where(
            Lead.business_category.ilike(business_category.strip())
        )
    if source_id is not None:
        statement = statement.where(Lead.source_id == source_id)
        count_statement = count_statement.where(Lead.source_id == source_id)
    if validation_status:
        statement = statement.where(Lead.email_validation_status == validation_status)
        count_statement = count_statement.where(
            Lead.email_validation_status == validation_status
        )
    if lead_status:
        statement = statement.where(Lead.lead_status == lead_status)
        count_statement = count_statement.where(Lead.lead_status == lead_status)
    if classification_status:
        if classification_status == "classified":
            statement = statement.where(Lead.classification.has())
            count_statement = count_statement.where(Lead.classification.has())
        elif classification_status == "unclassified":
            statement = statement.where(~Lead.classification.has())
            count_statement = count_statement.where(~Lead.classification.has())
    if classification_category:
        statement = statement.where(
            Lead.classification.has(
                AIClassification.business_category == classification_category
            )
        )
        count_statement = count_statement.where(
            Lead.classification.has(
                AIClassification.business_category == classification_category
            )
        )
    if classification_relevance:
        statement = statement.where(
            Lead.classification.has(
                AIClassification.product_relevance == classification_relevance
            )
        )
        count_statement = count_statement.where(
            Lead.classification.has(
                AIClassification.product_relevance == classification_relevance
            )
        )

    total = db.scalar(count_statement) or 0
    sortable_columns = {
        "company_name": Lead.company_name,
        "country": Lead.country,
        "city": Lead.city,
        "buyer_type": Lead.buyer_type,
        "email_validation_status": Lead.email_validation_status,
        "lead_status": Lead.lead_status,
        "created_at": Lead.created_at,
        "updated_at": Lead.updated_at,
    }
    sort_column = sortable_columns[sort_by]
    order_by = sort_column.desc() if sort_direction == "desc" else sort_column.asc()
    items = db.scalars(
        statement.order_by(order_by, Lead.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return list(items), total


def update_lead(db: Session, lead_id: int, payload: LeadUpdate) -> Lead:
    lead = get_lead(db, lead_id)
    updates = payload.model_dump(exclude_unset=True)
    classification_inputs_changed = any(
        field in updates and getattr(lead, field) != updates[field]
        for field in _CLASSIFICATION_INPUT_FIELDS
    )
    if "source_id" in updates:
        _validate_source(db, updates["source_id"])
    if "email" in updates:
        normalized_email = _normalize_email(updates["email"])
        _ensure_unique_email(db, normalized_email, lead_id)
        updates["normalized_email"] = normalized_email
        updates["email"] = updates["email"] if updates["email"] else None
        if normalized_email != _normalize_email(lead.email):
            updates["email_validation_status"] = "unverified"
    if "identity_key" in updates:
        _ensure_unique_identity(db, updates["identity_key"], lead_id)
    if classification_inputs_changed and lead.classification is not None:
        lead.classification = None
    for field, value in updates.items():
        setattr(lead, field, value)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise LeadConflictError("A lead with this email already exists") from exc
    db.refresh(lead)
    return lead


def delete_lead(db: Session, lead_id: int) -> None:
    lead = get_lead(db, lead_id)
    db.delete(lead)
    db.commit()


def bulk_update_lead_status(db: Session, lead_ids: list[int], lead_status: str) -> int:
    leads = db.scalars(select(Lead).where(Lead.id.in_(lead_ids))).all()
    for lead in leads:
        lead.lead_status = lead_status
    db.commit()
    return len(leads)


def bulk_delete_leads(db: Session, lead_ids: list[int]) -> int:
    leads = db.scalars(select(Lead).where(Lead.id.in_(lead_ids))).all()
    for lead in leads:
        db.delete(lead)
    db.commit()
    return len(leads)
