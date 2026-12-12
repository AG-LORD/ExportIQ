import { AlertCircle, BarChart3, LoaderCircle } from 'lucide-react'
import { useEffect, useState } from 'react'
import { api } from '../api'
import type { DashboardStats } from '../types/reports'

const metricDefinitions: Array<{ key: keyof DashboardStats; label: string }> = [
  { key: 'total_leads', label: 'Total leads' },
  { key: 'business_buyers', label: 'Business buyers' },
  { key: 'individual_buyers', label: 'Individual buyers' },
  { key: 'valid_emails', label: 'Valid format and MX' },
  { key: 'invalid_or_unverified_emails', label: 'Invalid or unverified emails' },
  { key: 'total_emails_sent', label: 'Email attempts marked sent' },
  { key: 'failed_email_attempts', label: 'Failed email attempts' },
]

export function AnalyticsPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    api.dashboard.stats()
      .then((result) => {
        if (active) setStats(result)
      })
      .catch((requestError: unknown) => {
        if (active) setError(requestError instanceof Error ? requestError.message : 'Unable to load analytics')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  return (
    <div className="space-y-6">
      <header>
        <p className="text-xs font-bold uppercase tracking-[0.18em] text-indigo-600">Reporting</p>
        <h1 className="mt-2 text-2xl font-bold tracking-tight text-slate-950 sm:text-3xl">Analytics &amp; Reports</h1>
        <p className="mt-2 text-sm text-slate-500">Database-backed totals from the ExportIQ statistics API.</p>
      </header>

      {error && <div role="alert" className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700"><AlertCircle className="h-4 w-4" />{error}</div>}

      {loading ? (
        <div role="status" className="flex h-56 items-center justify-center rounded-2xl border border-slate-200 bg-white text-sm text-slate-500">
          <LoaderCircle className="mr-2 h-5 w-5 animate-spin text-indigo-600" />Loading actual statistics…
        </div>
      ) : (
        <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3" aria-label="Available backend statistics">
          {metricDefinitions.map(({ key, label }) => (
            <article key={key} className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm">
              <p className="text-sm font-medium text-slate-500">{label}</p>
              <p className="mt-3 text-3xl font-bold tracking-tight text-slate-900">
                {stats ? stats[key].toLocaleString() : <span className="text-base text-slate-400">Unavailable</span>}
              </p>
            </article>
          ))}
        </section>
      )}

      <section className="rounded-2xl border border-slate-200/80 bg-white p-6 shadow-sm">
        <div className="flex items-start gap-3">
          <div className="rounded-xl bg-indigo-50 p-2.5 text-indigo-600"><BarChart3 className="h-5 w-5" /></div>
          <div>
            <h2 className="font-semibold text-slate-900">Metrics not currently provided</h2>
            <p className="mt-1 text-sm text-slate-500">
              Country, source, business-category, campaign-level, and date-wise breakdowns are unavailable from the current backend statistics API. They are intentionally not shown as zero or replaced with demo charts.
            </p>
          </div>
        </div>
      </section>
    </div>
  )
}
