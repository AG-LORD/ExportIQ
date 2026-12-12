from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


CampaignStatus = Literal["Draft", "Ready for Review", "Approved", "Archived"]
CampaignTone = Literal["Professional", "Friendly", "Formal"]
DraftStatus = Literal["draft", "approved"]


class CampaignCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    product_name: str = Field(min_length=2, max_length=255)
    product_description: str = Field(min_length=10, max_length=5000)
    target_market: str | None = Field(default=None, max_length=255)
    tone: CampaignTone = "Professional"
    additional_instructions: str | None = Field(default=None, max_length=2000)
    lead_ids: list[int] = Field(default_factory=list, max_length=100)


class CampaignUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=255)
    product_name: str | None = Field(default=None, min_length=2, max_length=255)
    product_description: str | None = Field(default=None, min_length=10, max_length=5000)
    target_market: str | None = Field(default=None, max_length=255)
    tone: CampaignTone | None = None
    additional_instructions: str | None = Field(default=None, max_length=2000)
    status: CampaignStatus | None = None
    lead_ids: list[int] | None = Field(default=None, max_length=100)


class CampaignLeadResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    company_name: str
    contact_person: str | None
    email: str | None
    country: str
    state: str | None
    city: str | None
    business_category: str | None


class CampaignResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    subject: str
    body: str
    status: str
    product_name: str
    product_description: str
    target_market: str | None
    tone: str
    additional_instructions: str | None
    leads: list[CampaignLeadResponse]
    created_at: datetime
    updated_at: datetime


class CampaignListResponse(BaseModel):
    items: list[CampaignResponse]
    total: int
    page: int
    page_size: int


class OutreachEmailResult(BaseModel):
    subject: str = Field(min_length=5, max_length=500)
    body: str = Field(min_length=50, max_length=10000)


class DraftGenerateRequest(BaseModel):
    lead_id: int = Field(gt=0)
    regenerate: bool = False


class DraftBulkGenerateRequest(BaseModel):
    lead_ids: list[int] = Field(min_length=1, max_length=100)
    regenerate: bool = False


class DraftUpdate(BaseModel):
    subject: str = Field(min_length=5, max_length=500)
    body: str = Field(min_length=50, max_length=10000)


class DraftResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    campaign_id: int
    lead_id: int
    subject: str
    body: str
    status: DraftStatus
    approved_at: datetime | None
    model_name: str | None
    generation_instructions: str | None
    lead: CampaignLeadResponse
    created_at: datetime
    updated_at: datetime


class DraftListResponse(BaseModel):
    items: list[DraftResponse]
    total: int
    page: int
    page_size: int


class DraftBulkResult(BaseModel):
    generated: int
    reused: int
    failed: int
    items: list[dict[str, object]]
