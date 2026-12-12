export interface DashboardStats {
  total_leads: number
  business_buyers: number
  individual_buyers: number
  valid_emails: number
  invalid_or_unverified_emails: number
  total_emails_sent: number
  failed_email_attempts: number
}

export interface BackendHealth {
  status: string
  database: string
}
