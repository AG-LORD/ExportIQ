import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import App from './App'
import { navigation } from './navigation'

vi.mock('./components/OverviewPage', () => ({
  OverviewPage: () => <h1>Overview page content</h1>,
}))
vi.mock('./components/BuyerDiscovery', () => ({
  BuyerDiscovery: () => <h1>Buyer Discovery page content</h1>,
}))
vi.mock('./components/LeadManagement', () => ({
  LeadManagement: () => <h1>Lead Management page content</h1>,
}))
vi.mock('./components/AIClassification', () => ({
  AIClassification: () => <h1>AI Classification page content</h1>,
}))
vi.mock('./components/EmailOutreach', () => ({
  EmailOutreach: () => <h1>Email Campaigns page content</h1>,
}))
vi.mock('./components/EmailHistoryPage', () => ({
  EmailHistoryPage: () => <h1>Email History page content</h1>,
}))
vi.mock('./components/AnalyticsPage', () => ({
  AnalyticsPage: () => <h1>Analytics &amp; Reports page content</h1>,
}))
vi.mock('./components/SettingsPage', () => ({
  SettingsPage: () => <h1>Settings page content</h1>,
}))

afterEach(cleanup)

describe('sidebar navigation', () => {
  it.each([
    ['overview', 'Overview page content'],
    ['discovery', 'Buyer Discovery page content'],
    ['leads', 'Lead Management page content'],
    ['classification', 'AI Classification page content'],
    ['campaigns', 'Email Campaigns page content'],
    ['history', 'Email History page content'],
    ['analytics', 'Analytics & Reports page content'],
    ['settings', 'Settings page content'],
  ] as const)('renders the %s page', (pageId, heading) => {
    render(<App />)
    if (pageId !== 'overview') {
      const item = navigation.find(({ id }) => id === pageId)
      if (!item) throw new Error(`Missing navigation entry: ${pageId}`)
      fireEvent.click(screen.getByRole('button', { name: item.label }))
    }
    expect(screen.getByRole('heading', { name: heading })).toBeTruthy()
  })
})
