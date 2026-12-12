from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import Date, case, cast, func, select
from sqlalchemy.orm import Session

from ..models import AIClassification, EmailCampaign, EmailHistory, Lead, LeadSource
from ..schemas.dashboard import (
    DashboardActivity,
    DashboardChartItem,
    DashboardOverview,
    DashboardOverviewStats,
    LeadAcquisitionPoint,
)

_activity_limit = 8
_country_limit = 7


def _utc_datetime(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _date_value(value: object) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value))


def _utc_today() -> date:
    return datetime.now(timezone.utc).date()


def _acquisition_day_column(db: Session):
    if db.get_bind().dialect.name == "postgresql":
        return cast(func.timezone("UTC", Lead.created_at), Date)
    return func.date(Lead.created_at)


def get_dashboard_overview(db: Session) -> DashboardOverview:
    lead_counts = db.execute(
        select(
            func.count(Lead.id),
            func.count(case((func.lower(Lead.buyer_type) == "business", 1))),
            func.count(case((func.lower(Lead.buyer_type) == "individual", 1))),
            func.count(case((Lead.email_validation_status == "valid", 1))),
            func.count(
                case((Lead.email_validation_status.in_(["invalid", "unverified"]), 1))
            ),
            func.count(case((AIClassification.id.is_(None), 1))),
        )
        .select_from(Lead)
        .outerjoin(AIClassification, AIClassification.lead_id == Lead.id)
    ).one()
    campaign_count = db.scalar(select(func.count(EmailCampaign.id))) or 0
    email_status_rows = db.execute(
        select(EmailHistory.status, func.count(EmailHistory.id))
        .group_by(EmailHistory.status)
        .order_by(func.count(EmailHistory.id).desc(), EmailHistory.status.asc())
    ).all()
    email_status_counts = dict(email_status_rows)

    stats = DashboardOverviewStats(
        total_leads=lead_counts[0],
        business_buyers=lead_counts[1],
        individual_buyers=lead_counts[2],
        valid_emails=lead_counts[3],
        invalid_or_unverified_emails=lead_counts[4],
        total_emails_sent=email_status_counts.get("Sent", 0),
        failed_email_attempts=email_status_counts.get("Failed", 0),
        total_campaigns=campaign_count,
        unclassified_leads=lead_counts[5],
    )

    country_rows = db.execute(
        select(Lead.country, func.count(Lead.id).label("count"))
        .group_by(Lead.country)
        .order_by(func.count(Lead.id).desc(), Lead.country.asc())
    ).all()
    country_items = [
        DashboardChartItem(name=country, value=count)
        for country, count in country_rows[:_country_limit]
    ]
    if len(country_rows) > _country_limit:
        country_items.append(
            DashboardChartItem(
                name="Other countries",
                value=sum(count for _country, count in country_rows[_country_limit:]),
            )
        )

    source_name = func.coalesce(LeadSource.name, "Not recorded")
    source_rows = db.execute(
        select(source_name, func.count(Lead.id))
        .select_from(Lead)
        .outerjoin(LeadSource, Lead.source_id == LeadSource.id)
        .group_by(source_name)
        .order_by(func.count(Lead.id).desc(), source_name.asc())
    ).all()
    buyer_type_rows = db.execute(
        select(Lead.buyer_type, func.count(Lead.id))
        .group_by(Lead.buyer_type)
        .order_by(func.count(Lead.id).desc(), Lead.buyer_type.asc())
    ).all()
    today = _utc_today()
    first_day = today - timedelta(days=6)
    window_start = datetime.combine(first_day, time.min, tzinfo=timezone.utc)
    window_end = datetime.combine(
        today + timedelta(days=1),
        time.min,
        tzinfo=timezone.utc,
    )
    acquisition_day = _acquisition_day_column(db)
    acquisition_rows = db.execute(
        select(acquisition_day, func.count(Lead.id))
        .where(
            Lead.created_at >= window_start,
            Lead.created_at < window_end,
        )
        .group_by(acquisition_day)
    ).all()
    daily_counts = {
        _date_value(day).isoformat(): count
        for day, count in acquisition_rows
    }
    lead_acquisition_trend = [
        LeadAcquisitionPoint(
            date=(first_day + timedelta(days=offset)).isoformat(),
            leads=daily_counts.get((first_day + timedelta(days=offset)).isoformat(), 0),
        )
        for offset in range(7)
    ]

    activities: list[DashboardActivity] = []
    for lead_id, company_name, country, created_at in db.execute(
        select(Lead.id, Lead.company_name, Lead.country, Lead.created_at)
        .order_by(Lead.created_at.desc(), Lead.id.desc())
        .limit(_activity_limit)
    ):
        activities.append(
            DashboardActivity(
                id=f"lead-{lead_id}",
                type="lead_created",
                title="Lead added",
                detail=f"{company_name} · {country}",
                occurred_at=_utc_datetime(created_at),
            )
        )

    for campaign_id, name, created_at in db.execute(
        select(EmailCampaign.id, EmailCampaign.name, EmailCampaign.created_at)
        .order_by(EmailCampaign.created_at.desc(), EmailCampaign.id.desc())
        .limit(_activity_limit)
    ):
        activities.append(
            DashboardActivity(
                id=f"campaign-{campaign_id}",
                type="campaign_created",
                title="Campaign created",
                detail=name,
                occurred_at=_utc_datetime(created_at),
            )
        )

    email_activity_types = {
        "Sent": ("email_sent", "Email sent"),
        "Failed": ("email_failed", "Email failed"),
        "Pending": ("email_pending", "Email attempt pending"),
        "Delivery status unknown": (
            "email_unknown",
            "Email delivery status unknown",
        ),
    }
    for (
        history_id,
        company_name,
        recipient_email,
        status,
        sent_at,
        created_at,
    ) in db.execute(
        select(
            EmailHistory.id,
            EmailHistory.company_name,
            EmailHistory.recipient_email,
            EmailHistory.status,
            EmailHistory.sent_at,
            EmailHistory.created_at,
        )
        .order_by(EmailHistory.created_at.desc(), EmailHistory.id.desc())
        .limit(_activity_limit)
    ):
        activity_type, title = email_activity_types[status]
        occurred_at = sent_at if status == "Sent" and sent_at is not None else created_at
        activities.append(
            DashboardActivity(
                id=f"email-{history_id}",
                type=activity_type,
                title=title,
                detail=f"{company_name} · {recipient_email}",
                occurred_at=_utc_datetime(occurred_at),
            )
        )

    activities.sort(key=lambda activity: activity.occurred_at, reverse=True)

    return DashboardOverview(
        stats=stats,
        leads_by_country=country_items,
        leads_by_source=[
            DashboardChartItem(name=name, value=count) for name, count in source_rows
        ],
        leads_by_buyer_type=[
            DashboardChartItem(name=name, value=count) for name, count in buyer_type_rows
        ],
        lead_acquisition_trend=lead_acquisition_trend,
        email_attempts_by_status=[
            DashboardChartItem(name=name, value=count) for name, count in email_status_rows
        ],
        recent_activities=activities[:_activity_limit],
    )
