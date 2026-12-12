import { AlertCircle, Clock3, LoaderCircle, Mail, Search } from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'
import { api } from '../api'
import type { Campaign, EmailHistoryItem } from '../types/outreach'

const pageSize = 100
const statuses = ['Pending', 'Sent', 'Failed', 'Delivery status unknown'] as const

export function EmailHistoryPage() {
  const [records, setRecords] = useState<EmailHistoryItem[]>([])
  const [campaigns, setCampaigns] = useState<Campaign[]>([])
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('')
  const [page, setPage] = useState(1)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    const timer = window.setTimeout(() => {
      setLoading(true)
      setError('')
      api.campaigns
        .history({
          history_search: search.trim() || undefined,
          history_status: status || undefined,
          page,
          page_size: pageSize,
        })
        .then((items) => {
          if (active) setRecords(items)
        })
        .catch((requestError: unknown) => {
          if (!active) return
          setError(requestError instanceof Error ? requestError.message : 'Unable to load email history')
        })
        .finally(() => {
          if (active) setLoading(false)
        })
    }, 250)

    return () => {
      active = false
      window.clearTimeout(timer)
    }
  }, [page, search, status])

  useEffect(() => {
    let active = true
    api.campaigns.list({ page: 1, page_size: 100 })
      .then((response) => {
        if (active) setCampaigns(response.items)
      })
      .catch(() => {
        if (active) setCampaigns([])
      })
    return () => {
      active = false
    }
  }, [])

  const campaignNames = useMemo(
    () => new Map(campaigns.map((campaign) => [campaign.id, campaign.name])),
    [campaigns],
  )
  const hasNextPage = records.length === pageSize

  function changeSearch(value: string) {
    setPage(1)
    setSearch(value)
  }

  function changeStatus(value: string) {
    setPage(1)
    setStatus(value)
  }

  return (
    <div className="space-y-6">
      <header>
        <p className="text-xs font-bold uppercase tracking-[0.18em] text-indigo-600">Outreach</p>
        <h1 className="mt-2 text-2xl font-bold tracking-tight text-slate-950 sm:text-3xl">Email History</h1>
        <p className="mt-2 text-sm text-slate-500">Actual email attempts recorded by the backend.</p>
      </header>

      <section className="flex flex-col gap-3 rounded-2xl border border-slate-200/80 bg-white p-4 shadow-sm sm:flex-row">
        <label className="relative min-w-0 flex-1">
          <Search className="absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="search"
            value={search}
            onChange={(event) => changeSearch(event.target.value)}
            placeholder="Search recipient, company, or subject"
            aria-label="Search email history"
            className="w-full rounded-xl border border-slate-200 bg-white py-2.5 pl-10 pr-4 text-sm outline-none focus:border-indigo-300 focus:ring-4 focus:ring-indigo-50"
          />
        </label>
        <select
          value={status}
          onChange={(event) => changeStatus(event.target.value)}
          aria-label="Filter by email status"
          className="rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-600"
        >
          <option value="">All statuses</option>
          {statuses.map((item) => <option key={item} value={item}>{item}</option>)}
        </select>
      </section>

      <section className="overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-sm">
        {loading ? (
          <div className="flex h-64 items-center justify-center text-sm text-slate-500" role="status">
            <LoaderCircle className="mr-2 h-5 w-5 animate-spin text-indigo-600" />Loading email history…
          </div>
        ) : error ? (
          <div className="flex min-h-64 items-center justify-center gap-2 px-6 text-sm text-rose-700" role="alert">
            <AlertCircle className="h-5 w-5 shrink-0" />{error}
          </div>
        ) : records.length === 0 ? (
          <div className="flex h-64 flex-col items-center justify-center text-center">
            <Mail className="h-8 w-8 text-slate-300" />
            <p className="mt-3 font-semibold text-slate-700">No email history found</p>
            <p className="mt-1 text-sm text-slate-500">Records will appear here after an email attempt is recorded.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[980px] text-left">
              <thead className="border-b border-slate-100 bg-slate-50 text-[11px] uppercase tracking-wider text-slate-400">
                <tr>
                  <th className="px-5 py-3 font-semibold">Recipient</th>
                  <th className="px-3 py-3 font-semibold">Subject</th>
                  <th className="px-3 py-3 font-semibold">Campaign</th>
                  <th className="px-3 py-3 font-semibold">Status</th>
                  <th className="px-3 py-3 font-semibold">Timestamp</th>
                  <th className="px-5 py-3 font-semibold">Error details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-sm">
                {records.map((record) => (
                  <tr key={record.id} className="align-top">
                    <td className="px-5 py-4">
                      <p className="font-semibold text-slate-800">{record.company_name}</p>
                      <p className="mt-1 text-xs text-slate-500">{record.recipient_email}</p>
                      {record.lead_id === null && (
                        <p className="mt-1 text-xs text-slate-400">Historical record retained; lead deleted</p>
                      )}
                    </td>
                    <td className="max-w-xs px-3 py-4 text-slate-700">{record.subject}</td>
                    <td className="px-3 py-4 text-slate-600">
                      {record.campaign_id == null
                        ? '—'
                        : campaignNames.get(record.campaign_id) ?? `Campaign #${record.campaign_id}`}
                    </td>
                    <td className="px-3 py-4">
                      <span className={`inline-flex rounded-full px-2.5 py-1 text-xs font-semibold ${
                        record.status === 'Sent'
                          ? 'bg-emerald-50 text-emerald-700'
                          : record.status === 'Pending'
                            ? 'bg-amber-50 text-amber-700'
                            : 'bg-rose-50 text-rose-700'
                      }`}>{record.status}</span>
                    </td>
                    <td className="whitespace-nowrap px-3 py-4 text-slate-600">
                      <span className="inline-flex items-center gap-1.5">
                        <Clock3 className="h-3.5 w-3.5 text-slate-400" />
                        {new Date(record.sent_at ?? record.created_at).toLocaleString()}
                      </span>
                    </td>
                    <td className="max-w-sm px-5 py-4 text-xs text-rose-700">{record.error_detail || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <div className="flex items-center justify-between text-sm text-slate-500">
        <span>Page {page}{records.length === pageSize ? ' · up to 100 records per page' : ''}</span>
        <div className="flex gap-2">
          <button type="button" disabled={page === 1 || loading} onClick={() => setPage((value) => value - 1)} className="rounded-lg border border-slate-200 px-3 py-2 disabled:opacity-40">Previous</button>
          <button type="button" disabled={!hasNextPage || loading} onClick={() => setPage((value) => value + 1)} className="rounded-lg border border-slate-200 px-3 py-2 disabled:opacity-40">Next</button>
        </div>
      </div>
    </div>
  )
}
