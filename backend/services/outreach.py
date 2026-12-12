from __future__ import annotations

from datetime import datetime, timezone
from typing import Protocol

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from ..models import EmailCampaign, EmailDraft, EmailHistory, Lead
from ..schemas.outreach import (
    CampaignCreate,
    CampaignUpdate,
    DraftBulkResult,
    DraftUpdate,
    OutreachEmailResult,
)
from .gemini import GeminiClassificationError


class OutreachProvider(Protocol):
    def generate_outreach_email(
        self,
        lead: Lead,
        *,
        product_name: str,
        product_description: str,
        target_market: str | None,
        tone: str,
        additional_instructions: str | None,
    ) -> OutreachEmailResult: ...


class OutreachNotFoundError(LookupError):
    pass


class OutreachConflictError(ValueError):
    pass


def _get_leads(db: Session, lead_ids: list[int]) -> list[Lead]:
    leads = db.scalars(
        select(Lead)
        .where(Lead.id.in_(lead_ids))
        .options(selectinload(Lead.classification))
    ).all()
    found = {lead.id for lead in leads}
    missing = [lead_id for lead_id in lead_ids if lead_id not in found]
    if missing:
        raise OutreachConflictError(f"Lead(s) not found: {', '.join(map(str, missing))}")
    return list(leads)


def create_campaign(db: Session, payload: CampaignCreate) -> EmailCampaign:
    leads = _get_leads(db, payload.lead_ids)
    campaign = EmailCampaign(
        name=payload.name,
        subject="",
        body="",
        status="Draft",
        product_name=payload.product_name,
        product_description=payload.product_description,
        target_market=payload.target_market,
        tone=payload.tone,
        additional_instructions=payload.additional_instructions,
        leads=leads,
    )
    db.add(campaign)
    db.commit()
    db.refresh(campaign)
    return campaign


def get_campaign(db: Session, campaign_id: int) -> EmailCampaign:
    campaign = db.scalar(
        select(EmailCampaign)
        .where(EmailCampaign.id == campaign_id)
        .options(selectinload(EmailCampaign.leads))
    )
    if campaign is None:
        raise OutreachNotFoundError("Campaign not found")
    return campaign


def list_campaigns(
    db: Session,
    *,
    status: str | None,
    page: int,
    page_size: int,
) -> tuple[list[EmailCampaign], int]:
    statement = select(EmailCampaign).options(selectinload(EmailCampaign.leads))
    count_statement = select(func.count()).select_from(EmailCampaign)
    if status:
        statement = statement.where(EmailCampaign.status == status)
        count_statement = count_statement.where(EmailCampaign.status == status)
    total = db.scalar(count_statement) or 0
    items = db.scalars(
        statement.order_by(EmailCampaign.updated_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return list(items), total


def update_campaign(
    db: Session,
    campaign_id: int,
    payload: CampaignUpdate,
) -> EmailCampaign:
    campaign = get_campaign(db, campaign_id)
    updates = payload.model_dump(exclude_unset=True)
    lead_ids = updates.pop("lead_ids", None)
    for field, value in updates.items():
        setattr(campaign, field, value)
    if lead_ids is not None:
        new_leads = _get_leads(db, lead_ids)
        removed_lead_ids = {lead.id for lead in campaign.leads} - {
            lead.id for lead in new_leads
        }
        if removed_lead_ids:
            drafts = db.scalars(
                select(EmailDraft)
                .where(
                    EmailDraft.campaign_id == campaign_id,
                    EmailDraft.lead_id.in_(removed_lead_ids),
                    EmailDraft.status == "approved",
                )
                .with_for_update()
            ).all()
            for draft in drafts:
                has_history = db.scalar(
                    select(EmailHistory.id)
                    .where(EmailHistory.draft_id == draft.id)
                    .limit(1)
                )
                if has_history is None:
                    draft.status = "draft"
                    draft.approved_at = None
        campaign.leads = new_leads
    db.commit()
    db.refresh(campaign)
    return campaign


def delete_campaign(db: Session, campaign_id: int) -> None:
    campaign = get_campaign(db, campaign_id)
    has_history = db.scalar(
        select(EmailHistory.id).where(EmailHistory.campaign_id == campaign_id).limit(1)
    )
    has_approved_draft = db.scalar(
        select(EmailDraft.id)
        .where(EmailDraft.campaign_id == campaign_id, EmailDraft.status == "approved")
        .limit(1)
    )
    if has_history or has_approved_draft:
        raise OutreachConflictError(
            "Campaign cannot be deleted because it contains approved drafts or send history."
        )
    db.delete(campaign)
    db.commit()


def get_draft(db: Session, draft_id: int) -> EmailDraft:
    draft = db.scalar(
        select(EmailDraft)
        .where(EmailDraft.id == draft_id)
        .options(selectinload(EmailDraft.lead))
    )
    if draft is None:
        raise OutreachNotFoundError("Draft not found")
    return draft


def list_drafts(
    db: Session,
    *,
    campaign_id: int | None,
    status: str | None,
    page: int,
    page_size: int,
) -> tuple[list[EmailDraft], int]:
    statement = select(EmailDraft).options(selectinload(EmailDraft.lead))
    count_statement = select(func.count()).select_from(EmailDraft)
    if campaign_id is not None:
        statement = statement.where(EmailDraft.campaign_id == campaign_id)
        count_statement = count_statement.where(EmailDraft.campaign_id == campaign_id)
    if status:
        statement = statement.where(EmailDraft.status == status)
        count_statement = count_statement.where(EmailDraft.status == status)
    total = db.scalar(count_statement) or 0
    items = db.scalars(
        statement.order_by(EmailDraft.updated_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return list(items), total


def generate_draft(
    db: Session,
    *,
    campaign_id: int,
    lead_id: int,
    provider: OutreachProvider,
    regenerate: bool = False,
) -> tuple[EmailDraft, bool]:
    campaign = get_campaign(db, campaign_id)
    lead = db.scalar(
        select(Lead)
        .where(Lead.id == lead_id)
        .options(selectinload(Lead.classification))
    )
    if lead is None:
        raise OutreachConflictError("Lead not found")
    if lead not in campaign.leads:
        raise OutreachConflictError("Lead is not associated with this campaign")

    existing = db.scalar(
        select(EmailDraft).where(
            EmailDraft.campaign_id == campaign_id,
            EmailDraft.lead_id == lead_id,
        )
    )
    if existing and not regenerate:
        return existing, False

    result = provider.generate_outreach_email(
        lead,
        product_name=campaign.product_name,
        product_description=campaign.product_description,
        target_market=campaign.target_market,
        tone=campaign.tone,
        additional_instructions=campaign.additional_instructions,
    )
    if existing:
        existing.subject = result.subject
        existing.body = result.body
        existing.status = "draft"
        existing.approved_at = None
        existing.model_name = getattr(provider, "model", None)
        draft = existing
    else:
        draft = EmailDraft(
            campaign_id=campaign_id,
            lead_id=lead_id,
            subject=result.subject,
            body=result.body,
            status="draft",
            model_name=getattr(provider, "model", None),
            generation_instructions=campaign.additional_instructions,
        )
        db.add(draft)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise OutreachConflictError("A draft already exists for this lead") from exc
    db.refresh(draft)
    return draft, True


def generate_drafts_bulk(
    db: Session,
    *,
    campaign_id: int,
    lead_ids: list[int],
    provider: OutreachProvider,
    regenerate: bool = False,
) -> DraftBulkResult:
    generated = reused = failed = 0
    items: list[dict[str, object]] = []
    for lead_id in lead_ids:
        try:
            draft, changed = generate_draft(
                db,
                campaign_id=campaign_id,
                lead_id=lead_id,
                provider=provider,
                regenerate=regenerate,
            )
            if changed:
                generated += 1
            else:
                reused += 1
            items.append({"lead_id": lead_id, "status": "generated" if changed else "reused"})
        except (OutreachConflictError, GeminiClassificationError) as exc:
            failed += 1
            items.append({"lead_id": lead_id, "status": "failed", "message": str(exc)})
    return DraftBulkResult(
        generated=generated,
        reused=reused,
        failed=failed,
        items=items,
    )


def update_draft(db: Session, draft_id: int, payload: DraftUpdate) -> EmailDraft:
    draft = get_draft(db, draft_id)
    draft.subject = payload.subject
    draft.body = payload.body
    draft.status = "draft"
    draft.approved_at = None
    db.commit()
    db.refresh(draft)
    return draft


def set_draft_approval(db: Session, draft_id: int, approved: bool) -> EmailDraft:
    draft = get_draft(db, draft_id)
    draft.status = "approved" if approved else "draft"
    draft.approved_at = datetime.now(timezone.utc) if approved else None
    db.commit()
    db.refresh(draft)
    return draft
