from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy import Table, Column
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin


campaign_leads = Table(
    "campaign_leads",
    Base.metadata,
    Column("campaign_id", ForeignKey("email_campaigns.id", ondelete="CASCADE"), primary_key=True),
    Column("lead_id", ForeignKey("leads.id", ondelete="CASCADE"), primary_key=True),
)


class EmailCampaign(Base, TimestampMixin):
    __tablename__ = "email_campaigns"
    __table_args__ = (
        CheckConstraint(
            "status IN ('Draft', 'Ready for Review', 'Approved', 'Archived')",
            name="ck_email_campaigns_status",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    subject: Mapped[str] = mapped_column(String(500), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    catalogue_path: Mapped[str | None] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(30), default="Draft", nullable=False)
    product_name: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    product_description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    target_market: Mapped[str | None] = mapped_column(String(255))
    tone: Mapped[str] = mapped_column(String(30), default="Professional", nullable=False)
    additional_instructions: Mapped[str | None] = mapped_column(Text)

    email_history: Mapped[list["EmailHistory"]] = relationship(back_populates="campaign")
    drafts: Mapped[list["EmailDraft"]] = relationship(
        back_populates="campaign",
        cascade="all, delete-orphan",
    )
    leads: Mapped[list["Lead"]] = relationship(
        secondary=campaign_leads,
        back_populates="campaigns",
    )


class EmailDraft(Base, TimestampMixin):
    __tablename__ = "email_drafts"
    __table_args__ = (
        UniqueConstraint("campaign_id", "lead_id", name="uq_email_drafts_campaign_lead"),
        CheckConstraint(
            "status IN ('draft', 'approved')",
            name="ck_email_drafts_status",
        ),
        Index("ix_email_drafts_status", "status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    campaign_id: Mapped[int] = mapped_column(
        ForeignKey("email_campaigns.id", ondelete="CASCADE"), nullable=False
    )
    lead_id: Mapped[int] = mapped_column(
        ForeignKey("leads.id", ondelete="CASCADE"), nullable=False
    )
    subject: Mapped[str] = mapped_column(String(500), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="draft", nullable=False)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    model_name: Mapped[str | None] = mapped_column(String(100))
    generation_instructions: Mapped[str | None] = mapped_column(Text)

    campaign: Mapped[EmailCampaign] = relationship(back_populates="drafts")
    lead: Mapped["Lead"] = relationship(back_populates="email_drafts")


class EmailHistory(Base, TimestampMixin):
    __tablename__ = "email_history"
    __table_args__ = (
        UniqueConstraint(
            "lead_id",
            "campaign_id",
            "recipient_email",
            name="uq_email_history_outreach",
        ),
        UniqueConstraint("draft_id", name="uq_email_history_draft"),
        CheckConstraint(
            "status IN ('Pending', 'Sent', 'Failed', 'Delivery status unknown')",
            name="ck_email_history_status",
        ),
        Index("ix_email_history_status", "status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    lead_id: Mapped[int | None] = mapped_column(
        ForeignKey("leads.id", ondelete="SET NULL"), nullable=True
    )
    campaign_id: Mapped[int | None] = mapped_column(
        ForeignKey("email_campaigns.id", ondelete="SET NULL")
    )
    draft_id: Mapped[int | None] = mapped_column(
        ForeignKey("email_drafts.id", ondelete="SET NULL")
    )
    recipient_email: Mapped[str] = mapped_column(String(320), nullable=False)
    company_name: Mapped[str] = mapped_column(String(255), nullable=False)
    subject: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    error_detail: Mapped[str | None] = mapped_column(Text)
    is_follow_up: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    sent_at: Mapped[datetime | None]
    gmail_message_id: Mapped[str | None] = mapped_column(String(255))

    lead: Mapped["Lead | None"] = relationship(back_populates="email_history")
    campaign: Mapped[EmailCampaign | None] = relationship(back_populates="email_history")
    draft: Mapped[EmailDraft | None] = relationship()
