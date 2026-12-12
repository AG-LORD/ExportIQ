import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { Campaign } from '../types/outreach'
import { EmailOutreach } from './EmailOutreach'

const mockApi = vi.hoisted(() => ({
  campaigns: {
    list: vi.fn(),
    drafts: vi.fn(),
    history: vi.fn(),
    generateBulk: vi.fn(),
    update: vi.fn(),
    delete: vi.fn(),
  },
  leads: {
    list: vi.fn(),
  },
  gmail: {
    status: vi.fn(),
  },
}))

vi.mock('../api', () => ({ api: mockApi }))

const lead = {
  id: 8,
  company_name: 'QA Associated Buyer',
  email: 'buyer@example.test',
  country: 'United States',
}

const campaign: Campaign = {
  id: 42,
  name: 'QA Email Test',
  subject: '',
  body: '',
  status: 'Draft',
  product_name: 'Handcrafted singing bowls',
  product_description: 'Handcrafted bowls for wellness businesses.',
  tone: 'Professional',
  leads: [lead],
  created_at: '2026-12-12T00:00:00Z',
  updated_at: '2026-12-12T00:00:00Z',
}

beforeEach(() => {
  vi.clearAllMocks()
  mockApi.campaigns.list.mockResolvedValue({
    items: [campaign],
    total: 1,
    page: 1,
    page_size: 100,
  })
  mockApi.campaigns.drafts.mockResolvedValue({
    items: [],
    total: 0,
    page: 1,
    page_size: 100,
  })
  mockApi.campaigns.history.mockResolvedValue([])
  mockApi.campaigns.generateBulk.mockResolvedValue({
    generated: 1,
    reused: 0,
    failed: 0,
    items: [{ lead_id: lead.id, status: 'generated' }],
  })
  mockApi.campaigns.update.mockResolvedValue(campaign)
  mockApi.campaigns.delete.mockResolvedValue(null)
  mockApi.leads.list.mockResolvedValue({
    items: [],
    total: 0,
    page: 1,
    page_size: 100,
  })
  mockApi.gmail.status.mockResolvedValue({ connected: false, scopes: [] })
  vi.spyOn(window, 'confirm').mockReturnValue(true)
})

afterEach(cleanup)

async function selectCampaign() {
  fireEvent.click(await screen.findByRole('button', { name: /QA Email Test/ }))
}

describe('Email Campaigns page', () => {
  it('enables bulk draft generation for selected associated leads and generates drafts', async () => {
    render(<EmailOutreach />)
    await selectCampaign()

    const generateButton = await screen.findByRole('button', { name: /Generate/ })
    expect((generateButton as HTMLButtonElement).disabled).toBe(true)

    fireEvent.click(screen.getByRole('checkbox', { name: /QA Associated Buyer/ }))
    await waitFor(() => {
      expect((screen.getByRole('button', { name: /Generate/ }) as HTMLButtonElement).disabled).toBe(false)
    })
    fireEvent.click(generateButton)

    await waitFor(() => {
      expect(mockApi.campaigns.generateBulk).toHaveBeenCalledWith(42, [lead.id], false)
    })
    expect(await screen.findByText('1 generated, 0 reused, 0 failed')).toBeTruthy()
  })

  it('associates leads with an empty campaign before generating drafts', async () => {
    mockApi.campaigns.list.mockResolvedValue({
      items: [{ ...campaign, leads: [] }],
      total: 1,
      page: 1,
      page_size: 100,
    })
    mockApi.leads.list.mockResolvedValue({
      items: [lead],
      total: 1,
      page: 1,
      page_size: 100,
    })
    mockApi.campaigns.update.mockResolvedValue(campaign)

    render(<EmailOutreach />)
    await selectCampaign()
    fireEvent.click(screen.getByRole('button', { name: 'Manage leads' }))
    fireEvent.click(screen.getByRole('checkbox', { name: /QA Associated Buyer/ }))
    fireEvent.click(screen.getByRole('button', { name: 'Save leads' }))

    await waitFor(() => {
      expect(mockApi.campaigns.update).toHaveBeenCalledWith(42, { lead_ids: [lead.id] })
    })
    expect(await screen.findByText('1 associated lead(s)')).toBeTruthy()

    fireEvent.click(screen.getByRole('checkbox', { name: /QA Associated Buyer/ }))
    const generateButton = screen.getByRole('button', { name: /Generate/ })
    expect((generateButton as HTMLButtonElement).disabled).toBe(false)
    fireEvent.click(generateButton)
    await waitFor(() => {
      expect(mockApi.campaigns.generateBulk).toHaveBeenCalledWith(42, [lead.id], false)
    })
  })

  it('deletes a campaign after confirmation when the API returns 204', async () => {
    render(<EmailOutreach />)
    await selectCampaign()
    fireEvent.click(screen.getByRole('button', { name: 'Delete campaign' }))

    await waitFor(() => expect(mockApi.campaigns.delete).toHaveBeenCalledWith(campaign.id))
    expect(window.confirm).toHaveBeenCalledWith(expect.stringContaining('approved drafts'))
    expect(await screen.findByText('Campaign deleted')).toBeTruthy()
    expect(screen.queryByRole('button', { name: /QA Email Test/ })).toBeNull()
  })

  it('keeps the campaign visible and explains when approved drafts prevent deletion', async () => {
    mockApi.campaigns.delete.mockRejectedValue(
      new Error('Campaign cannot be deleted because it contains approved drafts or send history.'),
    )
    render(<EmailOutreach />)
    await selectCampaign()
    fireEvent.click(screen.getByRole('button', { name: 'Delete campaign' }))

    expect(
      await screen.findByText(
        'Campaign cannot be deleted because it contains approved drafts or send history.',
      ),
    ).toBeTruthy()
    expect(screen.getByRole('button', { name: /QA Email Test/ })).toBeTruthy()
  })
})
