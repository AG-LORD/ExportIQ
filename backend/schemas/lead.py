from datetime import datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)

from .classification import ClassificationResponse

EmailValidationStatus = Literal["unverified", "valid", "invalid"]
LeadBuyerType = Literal["Business", "Individual"]

_BUSINESS_CATEGORIES = {
    "importer": "Importer",
    "wholesaler": "Wholesaler",
    "wholesale": "Wholesaler",
    "retailer": "Retailer",
    "retail": "Retailer",
    "distributor": "Distributor",
    "wellness store": "Wellness store",
    "home decor store": "Home decor store",
    "other": "Other",
    "not applicable": "Not applicable",
}


def normalize_buyer_fields(value: object) -> object:
    if not isinstance(value, dict):
        return value

    fields = dict(value)
    category = fields.get("business_category")
    if isinstance(category, str):
        normalized_category = " ".join(category.split())
        fields["business_category"] = _BUSINESS_CATEGORIES.get(
            normalized_category.casefold(),
            normalized_category,
        )

    if "buyer_type" not in fields:
        return fields
    raw_buyer_type = fields["buyer_type"]
    if not isinstance(raw_buyer_type, str):
        raise ValueError("Buyer type must be Business or Individual.")

    normalized_type = " ".join(raw_buyer_type.split()).casefold()
    if normalized_type in {"business", "business buyer"}:
        fields["buyer_type"] = "Business"
    elif normalized_type in {
        "individual",
        "individual buyer",
        "person",
        "consumer",
    }:
        fields["buyer_type"] = "Individual"
    elif normalized_type in _BUSINESS_CATEGORIES:
        fields["buyer_type"] = "Business"
        if not isinstance(category, str) or not category.strip():
            fields["business_category"] = _BUSINESS_CATEGORIES[normalized_type]
    else:
        raise ValueError(
            "Buyer type must be Business or Individual; use business_category "
            "for importer, wholesaler, retailer, or similar labels."
        )
    return fields


def normalize_email(value: str | None) -> str | None:
    return value.strip().lower() if value else None


class LeadRequestBase(BaseModel):
    @model_validator(mode="before")
    @classmethod
    def normalize_buyer_classification(cls, value: object) -> object:
        return normalize_buyer_fields(value)

    @model_validator(mode="before")
    @classmethod
    def reject_client_validation_status(cls, value: object) -> object:
        if isinstance(value, dict) and "email_validation_status" in value:
            raise ValueError(
                "Email validation status is system-managed and cannot be set by clients."
            )
        return value


class LeadSourceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    created_at: datetime


class LeadSourceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str | None = Field(default=None, max_length=500)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        return " ".join(value.split())


class LeadBase(LeadRequestBase):
    company_name: str = Field(min_length=2, max_length=255)
    contact_person: str | None = Field(default=None, max_length=255)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=50)
    website: str | None = Field(default=None, max_length=500)
    address: str | None = Field(default=None, max_length=500)
    country: str = Field(min_length=2, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    city: str | None = Field(default=None, max_length=100)
    buyer_type: LeadBuyerType
    business_category: str | None = Field(default=None, max_length=100)
    source_id: int | None = Field(default=None, gt=0)
    lead_status: str = Field(
        default="new",
        pattern="^(new|qualified|contacted|interested|not_interested)$",
    )
    is_active: bool = True
    google_place_id: str | None = Field(default=None, max_length=255)
    google_rating: float | None = Field(default=None, ge=0, le=5)
    discovery_query: str | None = Field(default=None, max_length=500)
    discovered_at: datetime | None = None
    identity_key: str | None = Field(default=None, min_length=64, max_length=64)

    @field_validator(
        "company_name",
        "contact_person",
        "country",
        "state",
        "city",
        "buyer_type",
        "business_category",
        "address",
        "discovery_query",
        mode="before",
    )
    @classmethod
    def normalize_optional_text(cls, value: object) -> object:
        if isinstance(value, str):
            normalized = " ".join(value.split())
            return normalized or None
        return value

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email_value(cls, value: object) -> object:
        return normalize_email(value) if isinstance(value, str) else value


class LeadCreate(LeadBase):
    pass


class LeadUpdate(LeadRequestBase):
    company_name: str | None = Field(default=None, min_length=2, max_length=255)
    contact_person: str | None = Field(default=None, max_length=255)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=50)
    website: str | None = Field(default=None, max_length=500)
    address: str | None = Field(default=None, max_length=500)
    country: str | None = Field(default=None, min_length=2, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    city: str | None = Field(default=None, max_length=100)
    buyer_type: LeadBuyerType | None = None
    business_category: str | None = Field(default=None, max_length=100)
    source_id: int | None = Field(default=None, gt=0)
    lead_status: str | None = Field(
        default=None,
        pattern="^(new|qualified|contacted|interested|not_interested)$",
    )
    is_active: bool | None = None
    google_place_id: str | None = Field(default=None, max_length=255)
    google_rating: float | None = Field(default=None, ge=0, le=5)
    discovery_query: str | None = Field(default=None, max_length=500)
    discovered_at: datetime | None = None
    identity_key: str | None = Field(default=None, min_length=64, max_length=64)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email_value(cls, value: object) -> object:
        return normalize_email(value) if isinstance(value, str) else value


class LeadResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    company_name: str
    contact_person: str | None
    email: str | None
    normalized_email: str | None
    phone: str | None
    website: str | None
    address: str | None
    country: str
    state: str | None
    city: str | None
    buyer_type: str
    business_category: str | None
    source: LeadSourceResponse | None
    email_validation_status: EmailValidationStatus
    lead_status: str
    is_active: bool
    google_place_id: str | None
    google_rating: float | None
    discovery_query: str | None
    discovered_at: datetime | None
    identity_key: str | None
    classification: ClassificationResponse | None = None
    created_at: datetime
    updated_at: datetime


class LeadListResponse(BaseModel):
    items: list[LeadResponse]
    total: int
    page: int
    page_size: int


class LeadBulkUpdate(LeadRequestBase):
    lead_ids: list[int] = Field(min_length=1, max_length=100)
    lead_status: str = Field(
        pattern="^(new|qualified|contacted|interested|not_interested)$"
    )


class LeadBulkDelete(BaseModel):
    lead_ids: list[int] = Field(min_length=1, max_length=100)


class LeadBulkResult(BaseModel):
    updated: int = 0
    deleted: int = 0
    failed: int = 0


class EmailValidationResult(BaseModel):
    email: str | None
    status: EmailValidationStatus
    syntax_valid: bool
    domain_has_mx: bool | None
    message: str
