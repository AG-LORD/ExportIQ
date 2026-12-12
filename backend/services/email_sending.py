from __future__ import annotations

from datetime import datetime, timezone
from email_validator import EmailNotValidError, validate_email
from googleapiclient.errors import HttpError
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from ..models import EmailDraft, EmailHistory
from ..models.email import campaign_leads
from ..schemas.gmail import SendBulkResult, SendPreview, SendResult
from .gmail import GmailProvider, GmailServiceError, get_credentials, GoogleGmailProvider
from .outreach import OutreachNotFoundError


class SendConflictError(ValueError):
    pass


class SendProviderError(RuntimeError):
    pass


def get_send_preview(db: Session, draft_id: int, campaign_id: int) -> SendPreview:
    draft = _get_draft(db, draft_id, campaign_id)
    _validate_sendable_draft(db, draft)
    return SendPreview(
        draft_id=draft.id,
        campaign_id=draft.campaign_id,
        recipient_email=draft.lead.email,
        subject=draft.subject,
        body=draft.body,
    )


def _get_draft(db: Session, draft_id: int, campaign_id: int) -> EmailDraft:
    draft = db.scalar(
        select(EmailDraft)
        .where(
            EmailDraft.id == draft_id,
            EmailDraft.campaign_id == campaign_id,
        )
        .with_for_update()
        .options(selectinload(EmailDraft.lead))
    )
    if draft is None:
        raise OutreachNotFoundError("Draft not found")
    return draft


def _validate_sendable_draft(db: Session, draft: EmailDraft) -> None:
    if draft.status != "approved":
        raise SendConflictError("Only approved drafts can be sent.")
    associated_lead = db.scalar(
        select(campaign_leads.c.lead_id)
        .where(
            campaign_leads.c.campaign_id == draft.campaign_id,
            campaign_leads.c.lead_id == draft.lead_id,
        )
        .limit(1)
    )
    if associated_lead is None:
        raise SendConflictError("Lead is no longer associated with this campaign.")
    if not draft.subject.strip() or not draft.body.strip():
        raise SendConflictError("Draft subject and body must not be empty.")
    if not draft.lead.email:
        raise SendConflictError("Lead does not have a recipient email.")
    try:
        validate_email(draft.lead.email, check_deliverability=False)
    except EmailNotValidError as exc:
        raise SendConflictError("Recipient email is invalid.") from exc
    existing = db.scalar(
        select(EmailHistory.id)
        .where(EmailHistory.draft_id == draft.id)
        .limit(1)
    )
    if existing is not None:
        raise SendConflictError("This draft has already been sent or attempted.")


def send_draft(
    db: Session,
    *,
    draft_id: int,
    campaign_id: int,
    provider: GmailProvider | None = None,
) -> SendResult:
    draft = _get_draft(db, draft_id, campaign_id)
    _validate_sendable_draft(db, draft)
    if provider is None:
        provider = GoogleGmailProvider(get_credentials(db))

    history = EmailHistory(
        lead_id=draft.lead_id,
        campaign_id=draft.campaign_id,
        draft_id=draft.id,
        recipient_email=draft.lead.email,
        company_name=draft.lead.company_name,
        subject=draft.subject,
        status="Pending",
    )
    db.add(history)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise SendConflictError("This draft has already been sent or attempted.") from exc
    db.refresh(history)

    try:
        message_id = provider.send(
            recipient=draft.lead.email,
            subject=draft.subject,
            body=draft.body,
        )
    except HttpError as exc:
        try:
            status_code = int(exc.resp.status)
        except (TypeError, ValueError):
            status_code = None
        if (
            status_code is not None
            and 400 <= status_code < 500
            and status_code != 408
        ):
            history.status = "Failed"
            history.error_detail = (
                "Gmail rate limit exceeded."
                if status_code == 429
                else f"Gmail API rejected the request with HTTP {status_code}."
            )
        else:
            history.status = "Delivery status unknown"
            history.error_detail = (
                f"Gmail API returned HTTP {status_code}; delivery could not be confirmed."
                if status_code is not None
                else "Gmail API response did not include a usable status; delivery is unknown."
            )
        db.commit()
        db.refresh(history)
        return SendResult.model_validate(history)
    except Exception as exc:
        history.status = "Delivery status unknown"
        history.error_detail = (
            f"Gmail request raised {type(exc).__name__}; delivery is unknown. "
            "Do not retry this draft."
        )
        db.commit()
        db.refresh(history)
        return SendResult.model_validate(history)

    history.status = "Sent"
    history.gmail_message_id = message_id
    history.sent_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(history)
    return SendResult.model_validate(history)


def send_drafts_bulk(
    db: Session,
    *,
    draft_ids: list[int],
    campaign_id: int,
    provider_factory,
) -> SendBulkResult:
    sent = failed = delivery_unknown = skipped = 0
    items: list[dict[str, object]] = []
    for draft_id in draft_ids:
        try:
            result = send_draft(
                db,
                draft_id=draft_id,
                campaign_id=campaign_id,
                provider=provider_factory(),
            )
            if result.status == "Sent":
                sent += 1
            elif result.status == "Delivery status unknown":
                delivery_unknown += 1
            else:
                failed += 1
            items.append(
                {
                    "draft_id": draft_id,
                    "status": result.status,
                    "gmail_message_id": result.gmail_message_id,
                    "error_detail": result.error_detail,
                }
            )
        except (SendConflictError, OutreachNotFoundError, GmailServiceError) as exc:
            skipped += 1
            items.append(
                {
                    "draft_id": draft_id,
                    "status": "Skipped",
                    "error_detail": str(exc),
                }
            )
    return SendBulkResult(
        sent=sent,
        failed=failed,
        delivery_unknown=delivery_unknown,
        skipped=skipped,
        items=items,
    )


def list_email_history(
    db: Session,
    *,
    campaign_id: int | None,
    status: str | None,
    search: str | None = None,
    page: int,
    page_size: int,
) -> tuple[list[EmailHistory], int]:
    from sqlalchemy import func

    statement = select(EmailHistory)
    count_statement = select(func.count()).select_from(EmailHistory)
    if campaign_id is not None:
        statement = statement.where(EmailHistory.campaign_id == campaign_id)
        count_statement = count_statement.where(EmailHistory.campaign_id == campaign_id)
    if status:
        statement = statement.where(EmailHistory.status == status)
        count_statement = count_statement.where(EmailHistory.status == status)
    if search:
        search_pattern = f"%{search.strip()}%"
        search_filter = or_(
            EmailHistory.recipient_email.ilike(search_pattern),
            EmailHistory.company_name.ilike(search_pattern),
            EmailHistory.subject.ilike(search_pattern),
        )
        statement = statement.where(search_filter)
        count_statement = count_statement.where(search_filter)
    total = db.scalar(count_statement) or 0
    items = db.scalars(
        statement.order_by(EmailHistory.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return list(items), total
