from sqlalchemy import CheckConstraint, ForeignKey, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin


class AIClassification(Base, TimestampMixin):
    __tablename__ = "ai_classifications"
    __table_args__ = (
        UniqueConstraint("lead_id", name="uq_ai_classifications_lead_id"),
        CheckConstraint("confidence_score >= 0 AND confidence_score <= 1", name="ck_classification_confidence"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    lead_id: Mapped[int] = mapped_column(
        ForeignKey("leads.id", ondelete="CASCADE"), nullable=False
    )
    buyer_type: Mapped[str] = mapped_column(String(50), nullable=False)
    business_category: Mapped[str] = mapped_column(String(100), nullable=False)
    product_relevance: Mapped[str] = mapped_column(String(30), nullable=False)
    confidence_score: Mapped[float] = mapped_column(Numeric(4, 3), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    model_name: Mapped[str | None] = mapped_column(String(100))

    lead: Mapped["Lead"] = relationship(back_populates="classification")
