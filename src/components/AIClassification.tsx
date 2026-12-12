import {
  AlertCircle,
  Bot,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  LoaderCircle,
  RefreshCw,
  Sparkles,
  UserRound,
} from 'lucide-react'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { api } from '../api'
import type {
  BusinessCategory,
  Classification,
  ProductRelevance,
} from '../types/classification'
import type { Lead } from '../types/lead'

const categories: BusinessCategory[] = [
  'Importer',
  'Wholesaler',
  'Retailer',
  'Distributor',
  'Wellness store',
  'Home decor store',
  'Other',
  'Not applicable',
]
const relevanceOptions: ProductRelevance[] = ['High', 'Medium', 'Low', 'Unknown']
const relevanceStyles: Record<ProductRelevance, string> = {
  High: 'bg-emerald-50 text-emerald-700',
  Medium: 'bg-amber-50 text-amber-700',
  Low: 'bg-orange-50 text-orange-700',
  Unknown: 'bg-slate-100 text-slate-600',
}

export function AIClassification() {
  const [leads, setLeads] = useState<Lead[]>([])
  const [classifications, setClassifications] = useState<Classification[]>([])
  const [page, setPage] = useState(1)
  const [total, setTotal] = useState(0)
  const [buyerType, setBuyerType] = useState('')
  const [category, setCategory] = useState('')
  const [relevance, setRelevance] = useState('')
  const [selected, setSelected] = useState<Set<number>>(new Set())
  const [loading, setLoading] = useState(true)
  const [processing, setProcessing] = useState<Set<number>>(new Set())
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const pageSize = 20

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const [leadResponse, classificationResponse] = await Promise.all([
        api.leads.list({
          page,
          page_size: pageSize,
          sort_by: 'updated_at',
          sort_direction: 'desc',
        }),
        api.classifications.list({
          page,
          page_size: pageSize,
          buyer_type: buyerType || undefined,
          business_category: category || undefined,
          product_relevance: relevance || undefined,
        }),
      ])
      setLeads(leadResponse.items)
      setClassifications(classificationResponse.items)
      setTotal(classificationResponse.total)
      setSelected(new Set())
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Unable to load classifications')
    } finally {
      setLoading(false)
    }
  }, [page, buyerType, category, relevance])

  useEffect(() => {
    void Promise.resolve().then(load)
  }, [load])

  const classificationByLead = useMemo(
    () => new Map(classifications.map((item) => [item.lead_id, item])),
    [classifications],
  )
  const displayedLeads = useMemo(
    () =>
      buyerType || category || relevance
        ? leads.filter((lead) => classificationByLead.has(lead.id))
        : leads,
    [buyerType, category, relevance, leads, classificationByLead],
  )

  async function classifyLead(leadId: number, force = false) {
    setProcessing((current) => new Set(current).add(leadId))
    setError('')
    try {
      const result = await api.classifications.classifyLead(leadId, force)
      setClassifications((current) => [
        result,
        ...current.filter((item) => item.lead_id !== leadId),
      ])
      setNotice(force ? 'Lead reclassified successfully' : 'Lead classified successfully')
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Classification failed')
    } finally {
      setProcessing((current) => {
        const next = new Set(current)
        next.delete(leadId)
        return next
      })
    }
  }

  async function classifySelected(force = false) {
    if (selected.size === 0) return
    setLoading(true)
    setError('')
    try {
      const result = await api.classifications.classifyBulk([...selected], force)
      setNotice(`${result.classified} classified, ${result.reused} reused, ${result.failed} failed`)
      await load()
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Bulk classification failed')
    } finally {
      setLoading(false)
    }
  }

  const totalPages = Math.max(1, Math.ceil(total / pageSize))

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <span className="rounded-full bg-indigo-50 px-2.5 py-1 text-[10px] font-bold uppercase tracking-[0.16em] text-indigo-600">
            AI Classification
          </span>
          <h1 className="mt-2 text-2xl font-bold tracking-tight text-slate-950 sm:text-3xl">
            Buyer intelligence
          </h1>
          <p className="mt-2 text-sm text-slate-500">
            Analyze lead evidence with Gemini and review confidence before outreach.
          </p>
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            disabled={selected.size === 0 || loading}
            onClick={() => void classifySelected(false)}
            className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-3 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            <Sparkles className="h-4 w-4" /> Classify selected
          </button>
          <button
            type="button"
            disabled={selected.size === 0 || loading}
            onClick={() => void classifySelected(true)}
            className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50"
          >
            <RefreshCw className="h-4 w-4" /> Reclassify
          </button>
        </div>
      </div>

      <section className="grid gap-3 rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm md:grid-cols-3">
        <select value={buyerType} onChange={(event) => { setBuyerType(event.target.value); setPage(1) }} className="rounded-xl border border-slate-200 px-3 py-2.5 text-sm text-slate-600">
          <option value="">All buyer types</option>
          <option value="Business buyer">Business buyer</option>
          <option value="Individual buyer">Individual buyer</option>
        </select>
        <select value={category} onChange={(event) => { setCategory(event.target.value); setPage(1) }} className="rounded-xl border border-slate-200 px-3 py-2.5 text-sm text-slate-600">
          <option value="">All categories</option>
          {categories.map((item) => <option key={item} value={item}>{item}</option>)}
        </select>
        <select value={relevance} onChange={(event) => { setRelevance(event.target.value); setPage(1) }} className="rounded-xl border border-slate-200 px-3 py-2.5 text-sm text-slate-600">
          <option value="">All relevance levels</option>
          {relevanceOptions.map((item) => <option key={item} value={item}>{item}</option>)}
        </select>
      </section>

      {error && <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700"><AlertCircle className="h-4 w-4" />{error}</div>}
      {notice && <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700"><CheckCircle2 className="h-4 w-4" />{notice}</div>}

      <section className="overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-sm">
        {loading ? (
          <div className="flex h-72 items-center justify-center text-sm text-slate-500">
            <LoaderCircle className="mr-2 h-5 w-5 animate-spin text-indigo-600" />Loading buyer intelligence...
          </div>
        ) : displayedLeads.length === 0 ? (
          <div className="flex h-72 flex-col items-center justify-center text-center">
            <Bot className="h-8 w-8 text-slate-300" />
            <p className="mt-3 font-semibold text-slate-700">No leads available</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[1100px] text-left">
              <thead className="border-b border-slate-100 bg-slate-50 text-[11px] uppercase tracking-wider text-slate-400">
                <tr>
                  <th className="px-5 py-3">
                    <input type="checkbox" checked={displayedLeads.length > 0 && displayedLeads.every((lead) => selected.has(lead.id))} onChange={(event) => setSelected(event.target.checked ? new Set(displayedLeads.map((lead) => lead.id)) : new Set())} />
                  </th>
                  <th className="px-3 py-3 font-semibold">Lead</th>
                  <th className="px-3 py-3 font-semibold">Buyer type</th>
                  <th className="px-3 py-3 font-semibold">Category</th>
                  <th className="px-3 py-3 font-semibold">Relevance</th>
                  <th className="px-3 py-3 font-semibold">Confidence</th>
                  <th className="px-3 py-3 font-semibold">Explanation</th>
                  <th className="px-5 py-3 font-semibold">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {displayedLeads.map((lead) => {
                  const classification = classificationByLead.get(lead.id)
                  return (
                    <tr key={lead.id} className="align-top hover:bg-slate-50/70">
                      <td className="px-5 py-4">
                        <input type="checkbox" checked={selected.has(lead.id)} onChange={() => setSelected((current) => {
                          const next = new Set(current)
                          if (next.has(lead.id)) next.delete(lead.id)
                          else next.add(lead.id)
                          return next
                        })} />
                      </td>
                      <td className="px-3 py-4">
                        <div className="flex gap-3">
                          <div className="rounded-lg bg-indigo-50 p-2 text-indigo-600"><UserRound className="h-4 w-4" /></div>
                          <div>
                            <p className="font-semibold text-slate-900">{lead.company_name}</p>
                            <p className="mt-1 text-xs text-slate-400">{lead.city ? `${lead.city}, ` : ''}{lead.country}</p>
                          </div>
                        </div>
                      </td>
                      <td className="px-3 py-4 text-sm text-slate-700">{classification?.buyer_type ?? 'Unclassified'}</td>
                      <td className="px-3 py-4 text-sm text-slate-700">{classification?.business_category ?? '—'}</td>
                      <td className="px-3 py-4">
                        {classification ? <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${relevanceStyles[classification.product_relevance]}`}>{classification.product_relevance}</span> : '—'}
                      </td>
                      <td className="px-3 py-4 text-sm font-semibold text-slate-700">{classification ? `${Math.round(classification.confidence_score * 100)}%` : '—'}</td>
                      <td className="max-w-[320px] px-3 py-4 text-xs leading-5 text-slate-500">{classification?.explanation ?? 'Classification has not been requested.'}</td>
                      <td className="px-5 py-4">
                        <button type="button" disabled={processing.has(lead.id)} onClick={() => void classifyLead(lead.id, Boolean(classification))} className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50">
                          {processing.has(lead.id) ? <LoaderCircle className="h-3.5 w-3.5 animate-spin" /> : classification ? <RefreshCw className="h-3.5 w-3.5" /> : <Sparkles className="h-3.5 w-3.5" />}
                          {classification ? 'Reclassify' : 'Classify'}
                        </button>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
        <div className="flex items-center justify-between border-t border-slate-100 px-5 py-4">
          <p className="text-xs text-slate-400">{total} classified lead(s)</p>
          <div className="flex items-center gap-2">
            <button type="button" disabled={page === 1 || loading} onClick={() => setPage((current) => current - 1)} className="rounded-lg border border-slate-200 p-2 text-slate-500 disabled:opacity-40"><ChevronLeft className="h-4 w-4" /></button>
            <span className="text-xs text-slate-500">Page {page} of {totalPages}</span>
            <button type="button" disabled={page >= totalPages || loading} onClick={() => setPage((current) => current + 1)} className="rounded-lg border border-slate-200 p-2 text-slate-500 disabled:opacity-40"><ChevronRight className="h-4 w-4" /></button>
          </div>
        </div>
      </section>
    </div>
  )
}
