from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class DashboardStats(BaseModel):
    total_leads: int
    business_buyers: int
    individual_buyers: int
    valid_emails: int
    invalid_or_unverified_emails: int
    total_emails_sent: int
    failed_email_attempts: int


class DashboardOverviewStats(DashboardStats):
    total_campaigns: int
    unclassified_leads: int


class DashboardChartItem(BaseModel):
    name: str
    value: int


class LeadAcquisitionPoint(BaseModel):
    date: str
    leads: int


class DashboardActivity(BaseModel):
    id: str
    type: Literal[
        "lead_created",
        "campaign_created",
        "email_sent",
        "email_failed",
        "email_pending",
        "email_unknown",
    ]
    title: str
    detail: str
    occurred_at: datetime


class DashboardOverview(BaseModel):
    stats: DashboardOverviewStats
    leads_by_country: list[DashboardChartItem]
    leads_by_source: list[DashboardChartItem]
    leads_by_buyer_type: list[DashboardChartItem]
    lead_acquisition_trend: list[LeadAcquisitionPoint]
    email_attempts_by_status: list[DashboardChartItem]
    recent_activities: list[DashboardActivity]
