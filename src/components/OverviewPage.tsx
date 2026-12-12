import { lazy, Suspense, useEffect, useState } from 'react'
import {
  AlertCircle,
  Building2,
  CheckCircle2,
  LoaderCircle,
  Mail,
  Plus,
  Send,
  UserRound,
  Users,
} from 'lucide-react'
import { api } from '../api'
import type { DashboardMetric, DashboardOverview } from '../types/dashboard'
import { MetricCard } from './MetricCard'
import { RecentActivity } from './RecentActivity'

const DashboardCharts = lazy(() =>
  import('./DashboardCharts').then((module) => ({ default: module.DashboardCharts })),
)

export function OverviewPage({ onNavigate }: { onNavigate: (page: 'discovery') => void }) {
  const [overview, setOverview] = useState<DashboardOverview | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    let active = true
    api.dashboard.overview()
      .then((result) => {
        if (active) setOverview(result)
      })
      .catch((requestError: unknown) => {
        if (active) {
          setError(requestError instanceof Error ? requestError.message : 'Unable to load dashboard data')
        }
      })
      .finally(() => {
        if (active) setLoading(false)
      })

    return () => {
      active = false
    }
  }, [reloadKey])

  function refresh() {
    setOverview(null)
    setLoading(true)
    setError('')
    setReloadKey((current) => current + 1)
  }

  const metrics: DashboardMetric[] = overview
    ? [
        { label: 'Total leads', value: overview.stats.total_leads, icon: Users, accent: 'indigo' },
        { label: 'Total campaigns', value: overview.stats.total_campaigns, icon: Send, accent: 'sky' },
        { label: 'Business buyers', value: overview.stats.business_buyers, icon: Building2, accent: 'emerald' },
        { label: 'Individual buyers', value: overview.stats.individual_buyers, icon: UserRound, accent: 'sky' },
        { label: 'Unclassified leads', value: overview.stats.unclassified_leads, icon: AlertCircle, accent: 'amber' },
        { label: 'Valid format and MX', value: overview.stats.valid_emails, icon: CheckCircle2, accent: 'emerald' },
        { label: 'Invalid or unverified emails', value: overview.stats.invalid_or_unverified_emails, icon: Mail, accent: 'amber' },
        { label: 'Emails sent', value: overview.stats.total_emails_sent, icon: Send, accent: 'indigo' },
        { label: 'Failed attempts', value: overview.stats.failed_email_attempts, icon: AlertCircle, accent: 'rose' },
      ]
    : []

  return (
    <>
      <div className="mb-7 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-950 sm:text-3xl">Overview</h1>
          <p className="mt-2 text-sm text-slate-500">Live metrics from saved leads, campaigns, and email history.</p>
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={refresh}
            disabled={loading}
            className="rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold text-slate-600 hover:bg-slate-50 disabled:opacity-50"
          >
            Refresh
          </button>
          <button
            type="button"
            onClick={() => onNavigate('discovery')}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-indigo-600 px-4 py-3 text-sm font-semibold text-white shadow-lg shadow-indigo-200 transition hover:bg-indigo-700"
          >
            <Plus className="h-4 w-4" />
            Discover buyers
          </button>
        </div>
      </div>

      {loading ? (
        <div role="status" className="flex h-56 items-center justify-center rounded-2xl border border-slate-200 bg-white text-sm text-slate-500">
          <LoaderCircle className="mr-2 h-5 w-5 animate-spin text-indigo-600" />Loading dashboard data…
        </div>
      ) : error ? (
        <div role="alert" className="flex min-h-48 flex-col items-center justify-center gap-3 rounded-2xl border border-rose-200 bg-rose-50 p-6 text-center">
          <AlertCircle className="h-6 w-6 text-rose-600" />
          <p className="text-sm text-rose-700">{error}</p>
          <button
            type="button"
            onClick={refresh}
            className="rounded-lg border border-rose-200 bg-white px-3 py-2 text-sm font-semibold text-rose-700 hover:bg-rose-100"
          >
            Try again
          </button>
        </div>
      ) : overview ? (
        <>
          <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4" aria-label="Dashboard metrics">
            {metrics.map((metric) => (
              <MetricCard key={metric.label} metric={metric} />
            ))}
          </section>

          <div className="mt-5">
            <Suspense fallback={<div role="status" className="h-[620px] animate-pulse rounded-2xl border border-slate-200 bg-white" />}>
              <DashboardCharts overview={overview} />
            </Suspense>
          </div>

          <div className="mt-5">
            <RecentActivity activities={overview.recent_activities} />
          </div>
        </>
      ) : null}
    </>
  )
}
