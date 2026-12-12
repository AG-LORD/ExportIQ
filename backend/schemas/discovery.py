from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    HttpUrl,
    field_validator,
    model_validator,
)

from .lead import LeadBuyerType, LeadResponse, normalize_buyer_fields


class DiscoverySearchRequest(BaseModel):
    keyword: str = Field(min_length=2, max_length=200)
    country: str = Field(min_length=2, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    city: str | None = Field(default=None, max_length=100)
    category: str | None = Field(default=None, max_length=100)
    page_size: int = Field(default=20, ge=1, le=20)
    page_token: str | None = Field(default=None, max_length=1000)

    @field_validator("keyword", "country", "state", "city", "category")
    @classmethod
    def normalize_text(cls, value: str | None) -> str | None:
        return " ".join(value.split()) if value else value


class DiscoveredBusiness(BaseModel):
    place_id: str
    name: str
    address: str | None = None
    phone: str | None = None
    website: HttpUrl | None = None
    rating: float | None = Field(default=None, ge=0, le=5)
    category: str | None = None
    source: str = "Google Places"


class DiscoverySearchResponse(BaseModel):
    items: list[DiscoveredBusiness]
    next_page_token: str | None = None
    query: str


class DiscoveryLeadCreate(BaseModel):
    place_id: str = Field(min_length=1, max_length=255)
    name: str = Field(min_length=2, max_length=255)
    address: str | None = Field(default=None, max_length=500)
    phone: str | None = Field(default=None, max_length=50)
    website: HttpUrl | None = None
    rating: float | None = Field(default=None, ge=0, le=5)
    category: str | None = Field(default=None, max_length=100)
    country: str = Field(min_length=2, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    city: str | None = Field(default=None, max_length=100)
    query: str = Field(min_length=2, max_length=500)


class DiscoveryBulkCreate(BaseModel):
    items: list[DiscoveryLeadCreate] = Field(min_length=1, max_length=50)


class DiscoverySaveResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    lead: LeadResponse | None = None
    place_id: str | None = None
    status: str
    message: str


class DiscoveryBulkResult(BaseModel):
    created: int
    duplicates: int
    failed: int
    items: list[DiscoverySaveResult]


class CsvImportResult(BaseModel):
    created: int
    duplicates: int
    failed: int
    errors: list[str]


class CsvLeadCreate(BaseModel):
    company_name: str = Field(min_length=2, max_length=255)
    contact_person: str | None = Field(default=None, max_length=255)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=50)
    website: HttpUrl | None = None
    address: str | None = Field(default=None, max_length=500)
    country: str = Field(min_length=2, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    city: str | None = Field(default=None, max_length=100)
    buyer_type: LeadBuyerType = "Business"
    business_category: str | None = Field(default=None, max_length=100)
    source: str = Field(default="CSV Import", min_length=2, max_length=100)

    @model_validator(mode="before")
    @classmethod
    def normalize_buyer_classification(cls, value: object) -> object:
        return normalize_buyer_fields(value)
