import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { DashboardOverview } from '../types/dashboard'
import { OverviewPage } from './OverviewPage'

const mockApi = vi.hoisted(() => ({
  dashboard: {
    overview: vi.fn(),
  },
}))

vi.mock('../api', () => ({ api: mockApi }))
vi.mock('./DashboardCharts', () => ({
  DashboardCharts: ({ overview }: { overview: DashboardOverview }) => (
    <div data-testid="dashboard-charts">{overview.leads_by_country.length} country groups</div>
  ),
}))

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

const populatedOverview: DashboardOverview = {
  ...emptyOverview,
  stats: {
    ...emptyOverview.stats,
    total_leads: 4,
    total_campaigns: 2,
    business_buyers: 2,
    individual_buyers: 1,
    unclassified_leads: 3,
    total_emails_sent: 3,
    failed_email_attempts: 1,
  },
  leads_by_country: [{ name: 'United States', value: 4 }],
  recent_activities: [
    {
      id: 'lead-1',
      type: 'lead_created',
      title: 'Lead added',
      detail: 'Actual Buyer · United States',
      occurred_at: '2026-12-12T10:00:00Z',
    },
  ],
}

beforeEach(() => {
  vi.clearAllMocks()
  mockApi.dashboard.overview.mockResolvedValue(populatedOverview)
})

afterEach(cleanup)

describe('OverviewPage database data', () => {
  it('displays backend metrics and recorded activity', async () => {
    render(<OverviewPage onNavigate={vi.fn()} />)

    expect(await screen.findByText('Total leads')).toBeTruthy()
    expect(screen.getByText('4')).toBeTruthy()
    expect(screen.getByText('Total campaigns')).toBeTruthy()
    expect(screen.getByText('Emails sent')).toBeTruthy()
    expect(screen.getByText('Actual Buyer · United States')).toBeTruthy()
    expect(screen.queryByText('Demo data')).toBeNull()
    expect(mockApi.dashboard.overview).toHaveBeenCalledOnce()
  })

  it('shows zero values and an activity empty state for a new installation', async () => {
    mockApi.dashboard.overview.mockResolvedValue(emptyOverview)
    render(<OverviewPage onNavigate={vi.fn()} />)

    expect(await screen.findByText('No activity recorded yet.')).toBeTruthy()
    expect(screen.getByText('Total leads')).toBeTruthy()
    expect(screen.getByText('0 country groups')).toBeTruthy()
  })

  it('shows API errors and retries without showing stale metrics', async () => {
    mockApi.dashboard.overview
      .mockRejectedValueOnce(new Error('Dashboard service unavailable'))
      .mockResolvedValueOnce(emptyOverview)
    render(<OverviewPage onNavigate={vi.fn()} />)

    const alert = await screen.findByRole('alert')
    expect(alert.textContent).toContain('Dashboard service unavailable')
    fireEvent.click(screen.getByRole('button', { name: 'Try again' }))

    await waitFor(() => expect(mockApi.dashboard.overview).toHaveBeenCalledTimes(2))
    expect(await screen.findByText('No activity recorded yet.')).toBeTruthy()
  })

  it('provides a loading state while the dashboard request is pending', () => {
    mockApi.dashboard.overview.mockReturnValue(new Promise(() => {}))
    render(<OverviewPage onNavigate={vi.fn()} />)

    expect(screen.getByRole('status').textContent).toContain('Loading dashboard data')
  })
})
