import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { EmailHistoryItem } from '../types/outreach'
import { EmailHistoryPage } from './EmailHistoryPage'

const mockApi = vi.hoisted(() => ({
  campaigns: {
    history: vi.fn(),
    list: vi.fn(),
  },
}))

vi.mock('../api', () => ({ api: mockApi }))

const retainedRecord: EmailHistoryItem = {
  id: 17,
  lead_id: null,
  campaign_id: 9,
  draft_id: null,
  recipient_email: 'buyer@example.com',
  company_name: 'Archived Wellness Buyer',
  subject: 'Historical partnership inquiry',
  status: 'Sent',
  gmail_message_id: 'message-17',
  error_detail: null,
  sent_at: '2026-12-12T10:30:00Z',
  created_at: '2026-12-12T10:30:00Z',
}

beforeEach(() => {
  vi.clearAllMocks()
  mockApi.campaigns.history.mockResolvedValue([retainedRecord])
  mockApi.campaigns.list.mockResolvedValue({
    items: [],
    total: 0,
    page: 1,
    page_size: 100,
  })
})

afterEach(cleanup)

describe('Email History retained records', () => {
  it('displays historical email details when the active lead has been deleted', async () => {
    render(<EmailHistoryPage />)

    expect(await screen.findByText('Archived Wellness Buyer')).toBeTruthy()
    expect(screen.getByText('buyer@example.com')).toBeTruthy()
    expect(screen.getByText('Historical partnership inquiry')).toBeTruthy()
    expect(screen.getByText('Historical record retained; lead deleted')).toBeTruthy()
  })
})
