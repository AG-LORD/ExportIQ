import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { BuyerDiscovery } from './BuyerDiscovery'

const mockApi = vi.hoisted(() => ({
  discovery: {
    search: vi.fn(),
    saveLead: vi.fn(),
    saveBulk: vi.fn(),
    importCsv: vi.fn(),
  },
}))

vi.mock('../api', () => ({ api: mockApi }))

const businesses = [
  {
    place_id: 'place-created',
    name: 'Created Buyer',
    source: 'Google Places',
  },
  {
    place_id: 'place-duplicate',
    name: 'Existing Buyer',
    source: 'Google Places',
  },
  {
    place_id: 'place-failed',
    name: 'Failed Buyer',
    source: 'Google Places',
  },
]

beforeEach(() => {
  vi.clearAllMocks()
  mockApi.discovery.search.mockResolvedValue({
    items: businesses,
    query: 'singing bowls in Houston',
  })
  mockApi.discovery.saveBulk.mockResolvedValue({
    created: 1,
    duplicates: 1,
    failed: 1,
    items: [
      {
        place_id: 'place-created',
        status: 'created',
        message: 'Lead saved',
        lead: { id: 1 },
      },
      {
        place_id: 'place-duplicate',
        status: 'duplicate',
        message: 'Lead already exists',
        lead: { id: 2 },
      },
      {
        place_id: 'place-failed',
        status: 'failed',
        message: 'Unable to save lead',
      },
    ],
  })
})

afterEach(cleanup)

describe('Buyer discovery bulk save', () => {
  it('marks created and duplicate rows saved while keeping failures retryable', async () => {
    render(<BuyerDiscovery />)
    fireEvent.click(screen.getByRole('button', { name: 'Search' }))

    for (const business of businesses) {
      await screen.findByText(business.name)
      fireEvent.click(screen.getByRole('checkbox', { name: `Select ${business.name}` }))
    }

    fireEvent.click(screen.getByRole('button', { name: 'Save selected (3)' }))

    expect(await screen.findByText('1 created, 1 duplicates, 1 failed')).toBeTruthy()
    const createdRow = screen.getByText('Created Buyer').closest('tr')
    const duplicateRow = screen.getByText('Existing Buyer').closest('tr')
    const failedRow = screen.getByText('Failed Buyer').closest('tr')
    expect(createdRow && within(createdRow).getByRole('button', { name: 'Saved' })).toBeTruthy()
    expect(duplicateRow && within(duplicateRow).getByRole('button', { name: 'Saved' })).toBeTruthy()
    expect(failedRow && within(failedRow).getByRole('button', { name: 'Save lead' })).toBeTruthy()
    expect(
      (screen.getByRole('checkbox', { name: 'Select Failed Buyer' }) as HTMLInputElement).checked,
    ).toBe(true)
    await waitFor(() => {
      expect(screen.getByRole('button', { name: 'Save selected (1)' })).toBeTruthy()
    })
  })
})
