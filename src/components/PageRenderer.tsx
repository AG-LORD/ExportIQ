import type { ComponentType } from 'react'
import { AIClassification } from './AIClassification'
import { BuyerDiscovery } from './BuyerDiscovery'
import { AnalyticsPage } from './AnalyticsPage'
import { EmailHistoryPage } from './EmailHistoryPage'
import { EmailOutreach } from './EmailOutreach'
import { LeadManagement } from './LeadManagement'
import { OverviewPage } from './OverviewPage'
import { SettingsPage } from './SettingsPage'
import type { PageId } from '../navigation'

const pageComponents = {
  discovery: BuyerDiscovery,
  leads: LeadManagement,
  classification: AIClassification,
  campaigns: EmailOutreach,
  history: EmailHistoryPage,
  analytics: AnalyticsPage,
  settings: SettingsPage,
} satisfies Record<Exclude<PageId, 'overview'>, ComponentType>

export function PageRenderer({
  page,
  onNavigate,
}: {
  page: PageId
  onNavigate: (page: PageId) => void
}) {
  if (page === 'overview') return <OverviewPage onNavigate={onNavigate} />
  const Page = pageComponents[page]
  return <Page />
}
