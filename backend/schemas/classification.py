from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


BuyerType = Literal["Business buyer", "Individual buyer"]
BusinessCategory = Literal[
    "Importer",
    "Wholesaler",
    "Retailer",
    "Distributor",
    "Wellness store",
    "Home decor store",
    "Other",
    "Not applicable",
]
ProductRelevance = Literal["High", "Medium", "Low", "Unknown"]


class ClassificationResult(BaseModel):
    buyer_type: BuyerType
    business_category: BusinessCategory
    product_relevance: ProductRelevance
    confidence_score: float = Field(ge=0, le=1)
    explanation: str = Field(min_length=10, max_length=500)


class ClassificationResponse(ClassificationResult):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lead_id: int
    model_name: str | None
    created_at: datetime
    updated_at: datetime


class ClassificationListResponse(BaseModel):
    items: list[ClassificationResponse]
    total: int
    page: int
    page_size: int


class ClassificationBulkRequest(BaseModel):
    lead_ids: list[int] = Field(min_length=1, max_length=100)
    force_reclassify: bool = False


class ClassificationBulkResult(BaseModel):
    classified: int
    reused: int
    failed: int
    items: list[dict[str, object]]
