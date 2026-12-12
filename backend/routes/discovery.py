from __future__ import annotations

import csv
import io

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import ValidationError
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..schemas.discovery import (
    CsvImportResult,
    CsvLeadCreate,
    DiscoveryBulkCreate,
    DiscoveryBulkResult,
    DiscoveryLeadCreate,
    DiscoverySaveResult,
    DiscoverySearchRequest,
    DiscoverySearchResponse,
)
from ..schemas.lead import LeadCreate, LeadResponse
from ..services.discovery import (
    DiscoveryServiceError,
    GooglePlacesClient,
    build_identity_key,
    find_existing_discovery_lead,
    get_or_create_source,
    save_discovered_lead,
)
from ..services.leads import LeadConflictError, create_lead

router = APIRouter(prefix="/discovery", tags=["discovery"])
_MAX_CSV_BYTES = 5 * 1024 * 1024


@router.post("/search", response_model=DiscoverySearchResponse)
async def search_businesses(
    request: DiscoverySearchRequest,
) -> DiscoverySearchResponse:
    try:
        return await GooglePlacesClient().search(request)
    except DiscoveryServiceError as exc:
        status_code = (
            status.HTTP_429_TOO_MANY_REQUESTS
            if "quota" in str(exc).lower()
            else status.HTTP_502_BAD_GATEWAY
        )
        if "not configured" in str(exc).lower():
            status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc


def _save_one(db: Session, payload: DiscoveryLeadCreate) -> DiscoverySaveResult:
    lead, result_status = save_discovered_lead(db, payload)
    return DiscoverySaveResult(
        lead=LeadResponse.model_validate(lead),
        place_id=payload.place_id,
        status=result_status,
        message="Lead saved" if result_status == "created" else "Lead already exists",
    )


@router.post("/leads", response_model=DiscoverySaveResult)
def save_lead(
    payload: DiscoveryLeadCreate,
    db: Session = Depends(get_db),
) -> DiscoverySaveResult:
    try:
        return _save_one(db, payload)
    except LeadConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/leads/bulk", response_model=DiscoveryBulkResult)
def save_leads_bulk(
    payload: DiscoveryBulkCreate,
    db: Session = Depends(get_db),
) -> DiscoveryBulkResult:
    results: list[DiscoverySaveResult] = []
    created = duplicates = failed = 0
    for item in payload.items:
        try:
            result = _save_one(db, item)
            if result.status == "created":
                created += 1
            else:
                duplicates += 1
            results.append(result)
        except LeadConflictError as exc:
            failed += 1
            results.append(
                DiscoverySaveResult(
                    place_id=item.place_id,
                    status="failed",
                    message=str(exc),
                )
            )
    return DiscoveryBulkResult(
        created=created,
        duplicates=duplicates,
        failed=failed,
        items=results,
    )


@router.post("/import-csv", response_model=CsvImportResult)
async def import_csv(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> CsvImportResult:
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="A CSV file is required")
    content = await file.read(_MAX_CSV_BYTES + 1)
    if len(content) > _MAX_CSV_BYTES:
        raise HTTPException(status_code=413, detail="CSV file exceeds the 5 MB limit")
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="CSV must be UTF-8 encoded") from exc

    reader = csv.DictReader(io.StringIO(text))
    required_headers = {"company_name", "country"}
    if reader.fieldnames is None or not required_headers.issubset(set(reader.fieldnames)):
        raise HTTPException(
            status_code=400,
            detail="CSV headers must include company_name and country",
        )

    created = duplicates = failed = 0
    errors: list[str] = []
    for row_number, row in enumerate(reader, start=2):
        if row_number > 501:
            errors.append("CSV exceeds the 500-row import limit")
            break
        try:
            payload = CsvLeadCreate.model_validate(
                {key.strip(): (value.strip() if value else None) for key, value in row.items()}
            )
            source = get_or_create_source(db, payload.source)
            normalized_email = str(payload.email).lower() if payload.email else None
            identity_key = build_identity_key(
                company_name=payload.company_name,
                address=payload.address,
                website=str(payload.website) if payload.website else None,
                country=payload.country,
                state=payload.state,
                city=payload.city,
            )
            existing = find_existing_discovery_lead(
                db,
                normalized_email=normalized_email,
                google_place_id=None,
                identity_key=identity_key,
                company_name=payload.company_name,
                country=payload.country,
                state=payload.state,
                city=payload.city,
                address=payload.address,
            )
            if existing:
                duplicates += 1
                continue
            create_lead(
                db,
                LeadCreate(
                    company_name=payload.company_name,
                    contact_person=payload.contact_person,
                    email=payload.email,
                    phone=payload.phone,
                    website=str(payload.website) if payload.website else None,
                    address=payload.address,
                    country=payload.country,
                    state=payload.state,
                    city=payload.city,
                    buyer_type=payload.buyer_type,
                    business_category=payload.business_category,
                    source_id=source.id,
                    identity_key=identity_key,
                ),
            )
            created += 1
        except (ValidationError, LeadConflictError) as exc:
            failed += 1
            errors.append(f"Row {row_number}: {exc}")
    return CsvImportResult(
        created=created,
        duplicates=duplicates,
        failed=failed,
        errors=errors[:20],
    )
