import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import type { DashboardOverview } from '../types/dashboard'
import { DashboardCharts } from './DashboardCharts'

const emptyOverview: DashboardOverview = {
  stats: {
    total_leads: 0,
    total_campaigns: 0,
    business_buyers: 0,
    individual_buyers: 0,
    valid_emails: 0,
    invalid_or_unverified_emails: 0,
    unclassified_leads: 0,
    total_emails_sent: 0,
    failed_email_attempts: 0,
  },
  leads_by_country: [],
  leads_by_source: [],
  leads_by_buyer_type: [],
  lead_acquisition_trend: [],
  email_attempts_by_status: [],
  recent_activities: [],
}

afterEach(cleanup)

describe('DashboardCharts empty states', () => {
  it('does not render charts for unavailable data on a new installation', () => {
    render(<DashboardCharts overview={emptyOverview} />)

    expect(screen.getAllByText('No lead records yet.')).toHaveLength(4)
    expect(screen.getByText('No email attempts recorded yet.')).toBeTruthy()
  })
})
