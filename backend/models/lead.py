from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin


class LeadSource(Base, TimestampMixin):
    __tablename__ = "lead_sources"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(String(500))

    leads: Mapped[list["Lead"]] = relationship(back_populates="source")


class Lead(Base, TimestampMixin):
    __tablename__ = "leads"
    __table_args__ = (
        UniqueConstraint("normalized_email", name="uq_leads_normalized_email"),
        CheckConstraint(
            "normalized_email IS NULL OR normalized_email = lower(normalized_email)",
            name="ck_leads_normalized_email",
        ),
        CheckConstraint(
            "email_validation_status IN ('valid', 'invalid', 'unverified')",
            name="ck_leads_email_validation_status",
        ),
        Index("ix_leads_company_country", "company_name", "country"),
        Index("ix_leads_validation_status", "email_validation_status"),
        Index("ix_leads_google_place_id", "google_place_id", unique=True),
        Index("ix_leads_identity_key", "identity_key", unique=True),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    company_name: Mapped[str] = mapped_column(String(255), nullable=False)
    contact_person: Mapped[str | None] = mapped_column(String(255))
    email: Mapped[str | None] = mapped_column(String(320))
    normalized_email: Mapped[str | None] = mapped_column(String(320), index=True)
    phone: Mapped[str | None] = mapped_column(String(50))
    website: Mapped[str | None] = mapped_column(String(500))
    address: Mapped[str | None] = mapped_column(String(500))
    country: Mapped[str] = mapped_column(String(100), nullable=False)
    state: Mapped[str | None] = mapped_column(String(100))
    city: Mapped[str | None] = mapped_column(String(100))
    buyer_type: Mapped[str] = mapped_column(String(50), nullable=False)
    business_category: Mapped[str | None] = mapped_column(String(100))
    source_id: Mapped[int | None] = mapped_column(ForeignKey("lead_sources.id", ondelete="SET NULL"))
    google_place_id: Mapped[str | None] = mapped_column(String(255))
    google_rating: Mapped[float | None] = mapped_column(Float)
    discovery_query: Mapped[str | None] = mapped_column(String(500))
    discovered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    identity_key: Mapped[str | None] = mapped_column(String(64))
    email_validation_status: Mapped[str] = mapped_column(
        String(30), default="unverified", nullable=False
    )
    lead_status: Mapped[str] = mapped_column(String(30), default="new", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    source: Mapped[LeadSource | None] = relationship(back_populates="leads")
    classification: Mapped["AIClassification | None"] = relationship(
        back_populates="lead", uselist=False, cascade="all, delete-orphan"
    )
    email_history: Mapped[list["EmailHistory"]] = relationship(
        back_populates="lead",
        passive_deletes=True,
    )
    email_drafts: Mapped[list["EmailDraft"]] = relationship(
        back_populates="lead",
        cascade="all, delete-orphan",
    )
    campaigns: Mapped[list["EmailCampaign"]] = relationship(
        secondary="campaign_leads",
        back_populates="leads",
    )
