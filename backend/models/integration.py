from datetime import datetime

from sqlalchemy import DateTime, LargeBinary, String
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, TimestampMixin


class GmailIntegration(Base, TimestampMixin):
    __tablename__ = "gmail_integrations"

    id: Mapped[int] = mapped_column(primary_key=True)
    account_email: Mapped[str | None] = mapped_column(String(320))
    encrypted_access_token: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    encrypted_refresh_token: Mapped[bytes | None] = mapped_column(LargeBinary)
    access_token_expiry: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    scopes: Mapped[str] = mapped_column(String(500), nullable=False)
    oauth_state_hash: Mapped[str | None] = mapped_column(String(64))
