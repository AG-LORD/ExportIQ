import type { LucideIcon } from 'lucide-react'

export type DashboardActivityType =
  | 'lead_created'
  | 'campaign_created'
  | 'email_sent'
  | 'email_failed'
  | 'email_pending'
  | 'email_unknown'

export interface DashboardActivity {
  id: string
  type: DashboardActivityType
  title: string
  detail: string
  occurred_at: string
}

export interface DashboardChartItem {
  name: string
  value: number
}

export interface LeadAcquisitionPoint {
  date: string
  leads: number
}

export interface DashboardOverviewStats {
  total_leads: number
  total_campaigns: number
  business_buyers: number
  individual_buyers: number
  valid_emails: number
  invalid_or_unverified_emails: number
  unclassified_leads: number
  total_emails_sent: number
  failed_email_attempts: number
}

export interface DashboardOverview {
  stats: DashboardOverviewStats
  leads_by_country: DashboardChartItem[]
  leads_by_source: DashboardChartItem[]
  leads_by_buyer_type: DashboardChartItem[]
  lead_acquisition_trend: LeadAcquisitionPoint[]
  email_attempts_by_status: DashboardChartItem[]
  recent_activities: DashboardActivity[]
}

export interface DashboardMetric {
  label: string
  value: number
  icon: LucideIcon
  accent: 'indigo' | 'emerald' | 'amber' | 'rose' | 'sky'
}
