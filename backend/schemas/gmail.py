from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class GmailConnectionStatus(BaseModel):
    connected: bool
    account_email: str | None = None
    scopes: list[str] = []
    access_token_expiry: datetime | None = None


class GmailAuthorizationResponse(BaseModel):
    authorization_url: str


class GmailOAuthCallback(BaseModel):
    code: str = Field(min_length=1)
    state: str = Field(min_length=32)


class SendPreview(BaseModel):
    draft_id: int
    campaign_id: int
    recipient_email: str
    subject: str
    body: str


class SendResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    draft_id: int | None
    recipient_email: str
    subject: str
    status: str
    gmail_message_id: str | None
    error_detail: str | None
    sent_at: datetime | None


class SendBulkRequest(BaseModel):
    draft_ids: list[int] = Field(min_length=1, max_length=50)


class SendBulkResult(BaseModel):
    sent: int
    failed: int
    skipped: int
    delivery_unknown: int = 0
    items: list[dict[str, object]]


class EmailHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lead_id: int | None
    campaign_id: int | None
    draft_id: int | None
    recipient_email: str
    company_name: str
    subject: str
    status: str
    gmail_message_id: str | None
    error_detail: str | None
    sent_at: datetime | None
    created_at: datetime
