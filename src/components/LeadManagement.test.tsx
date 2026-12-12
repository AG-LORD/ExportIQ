import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { LeadManagement } from './LeadManagement'

const mockApi = vi.hoisted(() => ({
  leads: {
    list: vi.fn(),
    sources: vi.fn(),
    exportUrl: vi.fn(),
    validateEmail: vi.fn(),
    bulkStatus: vi.fn(),
    bulkDelete: vi.fn(),
    update: vi.fn(),
  },
}))

vi.mock('../api', () => ({ api: mockApi }))

const lead = {
  id: 1,
  company_name: 'MX Example Buyer',
  contact_person: null,
  email: 'buyer@example.com',
  normalized_email: 'buyer@example.com',
  phone: null,
  website: null,
  address: null,
  country: 'United States',
  state: null,
  city: null,
  buyer_type: 'Business',
  business_category: null,
  source: null,
  email_validation_status: 'valid' as const,
  lead_status: 'new' as const,
  is_active: true,
  google_place_id: null,
  google_rating: null,
  discovery_query: null,
  discovered_at: null,
  identity_key: null,
  classification: null,
  created_at: '2026-12-12T00:00:00Z',
  updated_at: '2026-12-12T00:00:00Z',
}

beforeEach(() => {
  vi.clearAllMocks()
  mockApi.leads.list.mockResolvedValue({
    items: [lead],
    total: 1,
    page: 1,
    page_size: 20,
  })
  mockApi.leads.sources.mockResolvedValue([])
  mockApi.leads.exportUrl.mockReturnValue('/leads/export')
})

afterEach(cleanup)

describe('Lead Management email validation status', () => {
  it('labels syntax and MX checks accurately and disclaims mailbox verification', async () => {
    render(<LeadManagement />)

    expect(
      await screen.findByRole('button', { name: 'Valid format and MX' }),
    ).toBeTruthy()
    expect(
      screen.getByText(
        'Email checks confirm syntax and domain MX records only; mailbox existence and deliverability are not verified.',
      ),
    ).toBeTruthy()
  })
})
