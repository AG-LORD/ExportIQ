from fastapi import APIRouter, Depends
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models import EmailHistory, Lead
from ..schemas.dashboard import DashboardOverview, DashboardStats
from ..services.dashboard import get_dashboard_overview

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/overview", response_model=DashboardOverview)
def dashboard_overview(db: Session = Depends(get_db)) -> DashboardOverview:
    return get_dashboard_overview(db)


@router.get("/stats", response_model=DashboardStats)
def dashboard_stats(db: Session = Depends(get_db)) -> DashboardStats:
    lead_counts = db.execute(
        select(
            func.count(Lead.id),
            func.count(case((func.lower(Lead.buyer_type) == "business", 1))),
            func.count(case((func.lower(Lead.buyer_type) == "individual", 1))),
            func.count(case((Lead.email_validation_status == "valid", 1))),
            func.count(
                case((Lead.email_validation_status.in_(["invalid", "unverified"]), 1))
            ),
        )
    ).one()
    email_counts = db.execute(
        select(
            func.count(case((EmailHistory.status == "Sent", 1))),
            func.count(case((EmailHistory.status == "Failed", 1))),
        )
    ).one()
    return DashboardStats(
        total_leads=lead_counts[0],
        business_buyers=lead_counts[1],
        individual_buyers=lead_counts[2],
        valid_emails=lead_counts[3],
        invalid_or_unverified_emails=lead_counts[4],
        total_emails_sent=email_counts[0],
        failed_email_attempts=email_counts[1],
    )
