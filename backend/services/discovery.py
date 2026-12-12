from __future__ import annotations

import hashlib
import logging
from datetime import datetime, timezone
from urllib.parse import urlparse

import httpx
from sqlalchemy import and_, false, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..core.config import get_settings
from ..models import Lead, LeadSource
from ..schemas.discovery import (
    DiscoveryLeadCreate,
    DiscoverySearchRequest,
    DiscoverySearchResponse,
    DiscoveredBusiness,
)
from .leads import LeadConflictError

logger = logging.getLogger(__name__)


class DiscoveryServiceError(RuntimeError):
    pass


class GooglePlacesClient:
    endpoint = "https://places.googleapis.com/v1/places:searchText"
    field_mask = (
        "places.id,places.displayName,places.formattedAddress,"
        "places.nationalPhoneNumber,places.websiteUri,places.rating,"
        "places.primaryType,places.primaryTypeDisplayName"
    )

    def __init__(self, api_key: str | None = None, timeout_seconds: float | None = None) -> None:
        settings = get_settings()
        self.api_key = api_key or settings.google_places_api_key
        self.timeout_seconds = timeout_seconds or settings.google_places_timeout_seconds

    async def search(self, request: DiscoverySearchRequest) -> DiscoverySearchResponse:
        if not self.api_key:
            raise DiscoveryServiceError(
                "Google Places API key is not configured. Set GOOGLE_PLACES_API_KEY."
            )

        location_parts = [request.city, request.state, request.country]
        location = ", ".join(part for part in location_parts if part)
        query = f"{request.keyword} in {location}"
        if request.category:
            query = f"{request.category} {query}"

        payload: dict[str, object] = {
            "textQuery": query,
            "pageSize": request.page_size,
        }
        if request.page_token:
            payload["pageToken"] = request.page_token

        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                response = await client.post(
                    self.endpoint,
                    headers={
                        "X-Goog-Api-Key": self.api_key,
                        "X-Goog-FieldMask": self.field_mask,
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
        except httpx.TimeoutException as exc:
            raise DiscoveryServiceError("Google Places request timed out") from exc
        except httpx.RequestError as exc:
            logger.exception("Google Places request failed")
            raise DiscoveryServiceError("Unable to contact Google Places") from exc

        if response.status_code == 429:
            raise DiscoveryServiceError("Google Places quota exceeded. Try again later.")
        if response.status_code >= 400:
            logger.warning("Google Places returned HTTP %s", response.status_code)
            raise DiscoveryServiceError(
                f"Google Places returned an error ({response.status_code})."
            )

        try:
            data = response.json()
        except ValueError as exc:
            raise DiscoveryServiceError("Google Places returned an invalid response") from exc
        items = [
            DiscoveredBusiness(
                place_id=place["id"],
                name=place["displayName"]["text"],
                address=place.get("formattedAddress"),
                phone=place.get("nationalPhoneNumber"),
                website=place.get("websiteUri"),
                rating=place.get("rating"),
                category=(
                    place.get("primaryTypeDisplayName", {}).get("text")
                    or place.get("primaryType")
                    or (place.get("types") or [None])[0]
                ),
            )
            for place in data.get("places", [])
            if place.get("id") and place.get("displayName", {}).get("text")
        ]
        return DiscoverySearchResponse(
            items=items,
            next_page_token=data.get("nextPageToken"),
            query=query,
        )


def normalize_identity_value(value: str | None) -> str:
    return " ".join((value or "").lower().split())


def normalize_website(value: str | None) -> str | None:
    if not value:
        return None
    parsed = urlparse(value if "://" in value else f"https://{value}")
    host = (parsed.hostname or "").lower()
    return host.removeprefix("www.") or None


def build_identity_key(
    *,
    place_id: str | None = None,
    company_name: str,
    address: str | None = None,
    website: str | None = None,
    country: str,
    state: str | None = None,
    city: str | None = None,
) -> str:
    if place_id:
        identity = f"place:{normalize_identity_value(place_id)}"
    else:
        website_host = normalize_website(website)
        identity = "|".join(
            [
                normalize_identity_value(company_name),
                normalize_identity_value(address)
                or "|".join(
                    [
                        normalize_identity_value(city),
                        normalize_identity_value(state),
                        normalize_identity_value(country),
                    ]
                ),
                website_host or "",
            ]
        )
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()


def get_or_create_source(db: Session, name: str) -> LeadSource:
    source = db.scalar(select(LeadSource).where(LeadSource.name == name))
    if source:
        return source
    source = LeadSource(name=name, description=f"Leads discovered through {name}")
    db.add(source)
    db.flush()
    return source


def find_existing_discovery_lead(
    db: Session,
    *,
    normalized_email: str | None,
    google_place_id: str | None,
    identity_key: str,
    company_name: str,
    country: str,
    state: str | None,
    city: str | None,
    address: str | None,
) -> Lead | None:
    if normalized_email:
        lead = db.scalar(select(Lead).where(Lead.normalized_email == normalized_email))
        if lead:
            return lead
    if google_place_id:
        lead = db.scalar(select(Lead).where(Lead.google_place_id == google_place_id))
        if lead:
            return lead
    lead = db.scalar(select(Lead).where(Lead.identity_key == identity_key))
    if lead:
        return lead

    if address:
        location_match = func.lower(Lead.address) == normalize_identity_value(address)
    elif state or city:
        location_match = and_(
            func.lower(Lead.state) == normalize_identity_value(state),
            func.lower(Lead.city) == normalize_identity_value(city),
        )
    else:
        location_match = false()
    return db.scalar(
        select(Lead).where(
            and_(
                func.lower(Lead.company_name) == normalize_identity_value(company_name),
                func.lower(Lead.country) == normalize_identity_value(country),
                location_match,
            )
        )
    )


def save_discovered_lead(
    db: Session,
    payload: DiscoveryLeadCreate,
) -> tuple[Lead, str]:
    source = get_or_create_source(db, "Google Places")
    identity_key = build_identity_key(
        place_id=payload.place_id,
        company_name=payload.name,
        address=payload.address,
        website=str(payload.website) if payload.website else None,
        country=payload.country,
        state=payload.state,
        city=payload.city,
    )
    existing = find_existing_discovery_lead(
        db,
        normalized_email=None,
        google_place_id=payload.place_id,
        identity_key=identity_key,
        company_name=payload.name,
        country=payload.country,
        state=payload.state,
        city=payload.city,
        address=payload.address,
    )
    if existing:
        return existing, "duplicate"

    lead = Lead(
        company_name=payload.name,
        address=payload.address,
        phone=payload.phone,
        website=str(payload.website) if payload.website else None,
        country=payload.country,
        state=payload.state,
        city=payload.city,
        buyer_type="Business",
        business_category=payload.category,
        source_id=source.id,
        google_place_id=payload.place_id,
        google_rating=payload.rating,
        discovery_query=payload.query,
        discovered_at=datetime.now(timezone.utc),
        identity_key=identity_key,
    )
    db.add(lead)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise LeadConflictError("A matching lead already exists") from exc
    db.refresh(lead)
    return lead, "created"
