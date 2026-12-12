import {
  AlertCircle,
  ArrowDown,
  ArrowUp,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Download,
  Edit3,
  ExternalLink,
  LoaderCircle,
  MailCheck,
  MoreHorizontal,
  Search,
  Trash2,
  UserRound,
  X,
} from 'lucide-react'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { api } from '../api'
import type {
  BuyerType,
  EmailValidationStatus,
  Lead,
  LeadFilters,
  LeadSource,
  LeadStatus,
} from '../types/lead'

const initialFilters: LeadFilters = {
  search: '',
  country: '',
  city: '',
  buyer_type: '',
  business_category: '',
  source_id: '',
  validation_status: '',
  lead_status: '',
  classification_status: '',
  classification_category: '',
  classification_relevance: '',
}

const statusLabels: Record<LeadStatus, string> = {
  new: 'New',
  qualified: 'Qualified',
  contacted: 'Contacted',
  interested: 'Interested',
  not_interested: 'Not interested',
}

const statusStyles: Record<LeadStatus, string> = {
  new: 'bg-sky-50 text-sky-700',
  qualified: 'bg-indigo-50 text-indigo-700',
  contacted: 'bg-amber-50 text-amber-700',
  interested: 'bg-emerald-50 text-emerald-700',
  not_interested: 'bg-slate-100 text-slate-600',
}

const validationStyles = {
  valid: 'bg-emerald-50 text-emerald-700',
  invalid: 'bg-rose-50 text-rose-700',
  unverified: 'bg-amber-50 text-amber-700',
}

const validationLabels: Record<EmailValidationStatus, string> = {
  valid: 'Valid format and MX',
  invalid: 'Invalid format or no MX',
  unverified: 'Unverified',
}

type SortKey =
  | 'company_name'
  | 'country'
  | 'city'
  | 'buyer_type'
  | 'email_validation_status'
  | 'lead_status'
  | 'created_at'

interface LeadEditorProps {
  lead: Lead
  sources: LeadSource[]
  onClose: () => void
  onSaved: (lead: Lead) => void
}

function LeadEditor({ lead, sources, onClose, onSaved }: LeadEditorProps) {
  const [form, setForm] = useState({
    company_name: lead.company_name,
    contact_person: lead.contact_person ?? '',
    email: lead.email ?? '',
    phone: lead.phone ?? '',
    website: lead.website ?? '',
    address: lead.address ?? '',
    country: lead.country,
    state: lead.state ?? '',
    city: lead.city ?? '',
    buyer_type: lead.buyer_type,
    business_category: lead.business_category ?? '',
    source_id: lead.source?.id,
    lead_status: lead.lead_status,
  })
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault()
    setSaving(true)
    setError('')
    try {
      const updated = await api.leads.update(lead.id, {
        ...form,
        contact_person: form.contact_person || undefined,
        email: form.email || undefined,
        phone: form.phone || undefined,
        website: form.website || undefined,
        address: form.address || undefined,
        state: form.state || undefined,
        city: form.city || undefined,
        business_category: form.business_category || undefined,
      })
      onSaved(updated)
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Unable to update lead')
    } finally {
      setSaving(false)
    }
  }

  const inputClass =
    'mt-1.5 w-full rounded-xl border border-slate-200 px-3 py-2.5 text-sm outline-none focus:border-indigo-300 focus:ring-4 focus:ring-indigo-50'

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-slate-950/40 backdrop-blur-sm">
      <button className="absolute inset-0" type="button" aria-label="Close editor" onClick={onClose} />
      <aside className="relative h-full w-full max-w-xl overflow-y-auto bg-white shadow-2xl">
        <div className="sticky top-0 z-10 flex items-center justify-between border-b border-slate-100 bg-white px-6 py-5">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">Edit lead</h2>
            <p className="mt-1 text-xs text-slate-400">Update buyer details and pipeline status.</p>
          </div>
          <button type="button" onClick={onClose} className="rounded-lg p-2 text-slate-400 hover:bg-slate-100">
            <X className="h-5 w-5" />
          </button>
        </div>
        <form onSubmit={handleSubmit} className="space-y-5 p-6">
          {error && (
            <div className="flex gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">
              <AlertCircle className="h-4 w-4 shrink-0" />
              {error}
            </div>
          )}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <label className="text-xs font-semibold text-slate-600 sm:col-span-2">
              Company name
              <input required value={form.company_name} onChange={(event) => setForm({ ...form, company_name: event.target.value })} className={inputClass} />
            </label>
            <label className="text-xs font-semibold text-slate-600">
              Contact person
              <input value={form.contact_person} onChange={(event) => setForm({ ...form, contact_person: event.target.value })} className={inputClass} />
            </label>
            <label className="text-xs font-semibold text-slate-600">
              Email
              <input type="email" value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })} className={inputClass} />
            </label>
            <label className="text-xs font-semibold text-slate-600">
              Phone
              <input value={form.phone} onChange={(event) => setForm({ ...form, phone: event.target.value })} className={inputClass} />
            </label>
            <label className="text-xs font-semibold text-slate-600">
              Website
              <input type="url" value={form.website} onChange={(event) => setForm({ ...form, website: event.target.value })} className={inputClass} />
            </label>
            <label className="text-xs font-semibold text-slate-600 sm:col-span-2">
              Address
              <input value={form.address} onChange={(event) => setForm({ ...form, address: event.target.value })} className={inputClass} />
            </label>
            <label className="text-xs font-semibold text-slate-600">
              Country
              <input required value={form.country} onChange={(event) => setForm({ ...form, country: event.target.value })} className={inputClass} />
            </label>
            <label className="text-xs font-semibold text-slate-600">
              State
              <input value={form.state} onChange={(event) => setForm({ ...form, state: event.target.value })} className={inputClass} />
            </label>
            <label className="text-xs font-semibold text-slate-600">
              City
              <input value={form.city} onChange={(event) => setForm({ ...form, city: event.target.value })} className={inputClass} />
            </label>
            <label className="text-xs font-semibold text-slate-600">
              Buyer type
              <select required value={form.buyer_type} onChange={(event) => setForm({ ...form, buyer_type: event.target.value as BuyerType })} className={inputClass}>
                <option value="Business">Business</option>
                <option value="Individual">Individual</option>
              </select>
            </label>
            <label className="text-xs font-semibold text-slate-600">
              Business category
              <input value={form.business_category} onChange={(event) => setForm({ ...form, business_category: event.target.value })} className={inputClass} />
            </label>
            <label className="text-xs font-semibold text-slate-600">
              Lead source
              <select value={form.source_id ?? ''} onChange={(event) => setForm({ ...form, source_id: event.target.value ? Number(event.target.value) : undefined })} className={inputClass}>
                <option value="">No source</option>
                {sources.map((source) => <option key={source.id} value={source.id}>{source.name}</option>)}
              </select>
            </label>
            <label className="text-xs font-semibold text-slate-600">
              Lead status
              <select value={form.lead_status} onChange={(event) => setForm({ ...form, lead_status: event.target.value as LeadStatus })} className={inputClass}>
                {Object.entries(statusLabels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
              </select>
            </label>
          </div>
          <div className="flex justify-end gap-3 border-t border-slate-100 pt-5">
            <button type="button" onClick={onClose} className="rounded-xl border border-slate-200 px-4 py-2.5 text-sm font-semibold text-slate-600 hover:bg-slate-50">Cancel</button>
            <button type="submit" disabled={saving} className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60">
              {saving && <LoaderCircle className="h-4 w-4 animate-spin" />}
              Save changes
            </button>
          </div>
        </form>
      </aside>
    </div>
  )
}

function DetailPanel({ lead, onClose, onEdit }: { lead: Lead; onClose: () => void; onEdit: () => void }) {
  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-slate-950/40 backdrop-blur-sm">
      <button className="absolute inset-0" type="button" aria-label="Close profile" onClick={onClose} />
      <aside className="relative h-full w-full max-w-lg overflow-y-auto bg-white shadow-2xl">
        <div className="border-b border-slate-100 p-6">
          <div className="flex items-start justify-between">
            <div className="flex items-center gap-3">
              <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600"><UserRound className="h-6 w-6" /></div>
              <div>
                <h2 className="text-lg font-semibold text-slate-900">{lead.company_name}</h2>
                <p className="mt-1 text-xs text-slate-400">{lead.business_category ?? 'Uncategorized buyer'}</p>
              </div>
            </div>
            <button type="button" onClick={onClose} className="rounded-lg p-2 text-slate-400 hover:bg-slate-100"><X className="h-5 w-5" /></button>
          </div>
          <div className="mt-5 flex gap-2">
            <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${statusStyles[lead.lead_status]}`}>{statusLabels[lead.lead_status]}</span>
            <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${validationStyles[lead.email_validation_status]}`}>{validationLabels[lead.email_validation_status]}</span>
          </div>
        </div>
        <div className="space-y-6 p-6">
          <section>
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400">Contact</h3>
            <dl className="mt-3 space-y-3 text-sm">
              {[['Contact person', lead.contact_person], ['Email', lead.email], ['Phone', lead.phone], ['Website', lead.website], ['Address', lead.address], ['Location', [lead.city, lead.state, lead.country].filter(Boolean).join(', ')]].map(([label, value]) => (
                <div key={label} className="flex gap-4">
                  <dt className="w-28 shrink-0 text-slate-400">{label}</dt>
                  <dd className="break-all text-slate-700">{value || 'Not available'}</dd>
                </div>
              ))}
            </dl>
          </section>
          <section>
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400">Discovery</h3>
            <dl className="mt-3 space-y-3 text-sm">
              <div className="flex gap-4"><dt className="w-28 shrink-0 text-slate-400">Source</dt><dd className="text-slate-700">{lead.source?.name ?? 'Not available'}</dd></div>
              <div className="flex gap-4"><dt className="w-28 shrink-0 text-slate-400">Place ID</dt><dd className="break-all text-slate-700">{lead.google_place_id ?? 'Not available'}</dd></div>
              <div className="flex gap-4"><dt className="w-28 shrink-0 text-slate-400">Added</dt><dd className="text-slate-700">{new Date(lead.created_at).toLocaleString()}</dd></div>
            </dl>
          </section>
          {lead.website && <a href={lead.website} target="_blank" rel="noreferrer" className="inline-flex items-center gap-2 text-sm font-semibold text-indigo-600">Visit website <ExternalLink className="h-4 w-4" /></a>}
          <button type="button" onClick={onEdit} className="flex w-full items-center justify-center gap-2 rounded-xl bg-indigo-600 px-4 py-3 text-sm font-semibold text-white hover:bg-indigo-700"><Edit3 className="h-4 w-4" />Edit lead</button>
        </div>
      </aside>
    </div>
  )
}

export function LeadManagement() {
  const [filters, setFilters] = useState(initialFilters)
  const [page, setPage] = useState(1)
  const [pageSize] = useState(20)
  const [sortBy, setSortBy] = useState<SortKey>('created_at')
  const [sortDirection, setSortDirection] = useState<'asc' | 'desc'>('desc')
  const [leads, setLeads] = useState<Lead[]>([])
  const [total, setTotal] = useState(0)
  const [sources, setSources] = useState<LeadSource[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [selected, setSelected] = useState<Set<number>>(new Set())
  const [detailLead, setDetailLead] = useState<Lead | null>(null)
  const [editingLead, setEditingLead] = useState<Lead | null>(null)
  const [confirmDelete, setConfirmDelete] = useState<number[] | null>(null)
  const [validating, setValidating] = useState<Set<number>>(new Set())

  const loadLeads = useCallback(async () => {
    try {
      const response = await api.leads.list({
        ...filters,
        page,
        page_size: pageSize,
        sort_by: sortBy,
        sort_direction: sortDirection,
      })
      setLeads(response.items)
      setTotal(response.total)
      setSelected(new Set())
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Unable to load leads')
    } finally {
      setLoading(false)
    }
  }, [filters, page, pageSize, sortBy, sortDirection])

  useEffect(() => {
    let active = true
    api.leads
      .list({
        ...filters,
        page,
        page_size: pageSize,
        sort_by: sortBy,
        sort_direction: sortDirection,
      })
      .then((response) => {
        if (!active) return
        setLeads(response.items)
        setTotal(response.total)
        setSelected(new Set())
        setLoading(false)
      })
      .catch((requestError: unknown) => {
        if (!active) return
        setError(requestError instanceof Error ? requestError.message : 'Unable to load leads')
        setLoading(false)
      })
    return () => {
      active = false
    }
  }, [filters, page, pageSize, sortBy, sortDirection])

  useEffect(() => {
    api.leads.sources().then(setSources).catch(() => setSources([]))
  }, [])

  const options = useMemo(() => ({
    countries: [...new Set(leads.map((lead) => lead.country))].sort(),
    cities: [...new Set(leads.map((lead) => lead.city).filter((value): value is string => Boolean(value)))].sort(),
    buyerTypes: [...new Set(leads.map((lead) => lead.buyer_type))].sort(),
    categories: [...new Set(leads.map((lead) => lead.business_category).filter((value): value is string => Boolean(value)))].sort(),
  }), [leads])

  function updateFilter(key: keyof LeadFilters, value: string) {
    setLoading(true)
    setFilters((current) => ({ ...current, [key]: value }))
    setPage(1)
  }

  function toggleSort(key: SortKey) {
    setLoading(true)
    if (sortBy === key) setSortDirection((current) => current === 'asc' ? 'desc' : 'asc')
    else {
      setSortBy(key)
      setSortDirection('asc')
    }
  }

  function SortIcon({ column }: { column: SortKey }) {
    if (sortBy !== column) return <MoreHorizontal className="h-3.5 w-3.5 text-slate-300" />
    return sortDirection === 'asc' ? <ArrowUp className="h-3.5 w-3.5" /> : <ArrowDown className="h-3.5 w-3.5" />
  }

  async function validateEmail(lead: Lead) {
    setValidating((current) => new Set(current).add(lead.id))
    setError('')
    try {
      const result = await api.leads.validateEmail(lead.id)
      setLeads((current) => current.map((item) => item.id === lead.id ? { ...item, email_validation_status: result.status } : item))
      setNotice(result.message)
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Email validation failed')
    } finally {
      setValidating((current) => {
        const next = new Set(current)
        next.delete(lead.id)
        return next
      })
    }
  }

  async function bulkStatus(status: LeadStatus) {
    setLoading(true)
    try {
      const result = await api.leads.bulkStatus([...selected], status)
      setNotice(`${result.updated} lead(s) updated`)
      await loadLeads()
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Bulk update failed')
    }
  }

  async function deleteConfirmed() {
    if (!confirmDelete) return
    setLoading(true)
    try {
      const result = await api.leads.bulkDelete(confirmDelete)
      setNotice(`${result.deleted} lead(s) deleted`)
      setConfirmDelete(null)
      await loadLeads()
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Delete failed')
    }
  }

  function toggleSelected(id: number) {
    setSelected((current) => {
      const next = new Set(current)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  const totalPages = Math.max(1, Math.ceil(total / pageSize))
  const allVisibleSelected = leads.length > 0 && leads.every((lead) => selected.has(lead.id))

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <span className="rounded-full bg-indigo-50 px-2.5 py-1 text-[10px] font-bold uppercase tracking-[0.16em] text-indigo-600">Lead Management</span>
          <h1 className="mt-2 text-2xl font-bold tracking-tight text-slate-950 sm:text-3xl">Buyer leads</h1>
          <p className="mt-2 text-sm text-slate-500">Search, qualify, and manage your global buyer pipeline.</p>
          <p className="mt-1 text-xs text-slate-500">Email checks confirm syntax and domain MX records only; mailbox existence and deliverability are not verified.</p>
        </div>
        <a href={api.leads.exportUrl(filters)} className="inline-flex items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold text-slate-700 shadow-sm hover:bg-slate-50">
          <Download className="h-4 w-4" /> Export CSV
        </a>
      </div>

      <section className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm">
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
          <label className="relative xl:col-span-2">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input value={filters.search} onChange={(event) => updateFilter('search', event.target.value)} placeholder="Search company, email, phone or location" className="w-full rounded-xl border border-slate-200 py-2.5 pl-9 pr-3 text-sm outline-none focus:border-indigo-300 focus:ring-4 focus:ring-indigo-50" />
          </label>
          {([
            ['country', 'All countries', options.countries],
            ['city', 'All cities', options.cities],
            ['buyer_type', 'All buyer types', options.buyerTypes],
            ['business_category', 'All categories', options.categories],
          ] as const).map(([key, placeholder, values]) => (
            <select key={key} value={filters[key]} onChange={(event) => updateFilter(key, event.target.value)} className="rounded-xl border border-slate-200 px-3 py-2.5 text-sm text-slate-600 outline-none">
              <option value="">{placeholder}</option>
              {values.map((value) => <option key={value} value={value}>{value}</option>)}
            </select>
          ))}
          <select value={filters.source_id} onChange={(event) => updateFilter('source_id', event.target.value)} className="rounded-xl border border-slate-200 px-3 py-2.5 text-sm text-slate-600 outline-none">
            <option value="">All sources</option>
            {sources.map((source) => <option key={source.id} value={source.id}>{source.name}</option>)}
          </select>
          <select value={filters.validation_status} onChange={(event) => updateFilter('validation_status', event.target.value)} className="rounded-xl border border-slate-200 px-3 py-2.5 text-sm text-slate-600 outline-none">
            <option value="">All email states</option>
            <option value="valid">{validationLabels.valid}</option>
            <option value="invalid">{validationLabels.invalid}</option>
            <option value="unverified">{validationLabels.unverified}</option>
          </select>
          <select value={filters.lead_status} onChange={(event) => updateFilter('lead_status', event.target.value)} className="rounded-xl border border-slate-200 px-3 py-2.5 text-sm text-slate-600 outline-none">
            <option value="">All lead statuses</option>
            {Object.entries(statusLabels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
          <select value={filters.classification_status} onChange={(event) => updateFilter('classification_status', event.target.value)} className="rounded-xl border border-slate-200 px-3 py-2.5 text-sm text-slate-600 outline-none">
            <option value="">All classification states</option>
            <option value="classified">Classified</option>
            <option value="unclassified">Unclassified</option>
          </select>
          <select value={filters.classification_category} onChange={(event) => updateFilter('classification_category', event.target.value)} className="rounded-xl border border-slate-200 px-3 py-2.5 text-sm text-slate-600 outline-none">
            <option value="">All AI categories</option>
            {['Importer', 'Wholesaler', 'Retailer', 'Distributor', 'Wellness store', 'Home decor store', 'Other', 'Not applicable'].map((item) => <option key={item} value={item}>{item}</option>)}
          </select>
          <select value={filters.classification_relevance} onChange={(event) => updateFilter('classification_relevance', event.target.value)} className="rounded-xl border border-slate-200 px-3 py-2.5 text-sm text-slate-600 outline-none">
            <option value="">All AI relevance</option>
            {['High', 'Medium', 'Low', 'Unknown'].map((item) => <option key={item} value={item}>{item}</option>)}
          </select>
          <button type="button" onClick={() => { setLoading(true); setFilters(initialFilters); setPage(1) }} className="rounded-xl border border-slate-200 px-3 py-2.5 text-sm font-semibold text-slate-500 hover:bg-slate-50">Clear filters</button>
        </div>
      </section>

      {error && <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700"><AlertCircle className="h-4 w-4" />{error}</div>}
      {notice && <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700"><CheckCircle2 className="h-4 w-4" />{notice}<button type="button" onClick={() => setNotice('')} className="ml-auto"><X className="h-4 w-4" /></button></div>}

      {selected.size > 0 && (
        <div className="flex flex-wrap items-center gap-3 rounded-xl border border-indigo-200 bg-indigo-50 px-4 py-3">
          <span className="text-sm font-semibold text-indigo-700">{selected.size} selected</span>
          <select onChange={(event) => event.target.value && void bulkStatus(event.target.value as LeadStatus)} defaultValue="" className="rounded-lg border border-indigo-200 bg-white px-3 py-2 text-xs font-semibold text-indigo-700">
            <option value="" disabled>Set status</option>
            {Object.entries(statusLabels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
          <button type="button" onClick={() => setConfirmDelete([...selected])} className="inline-flex items-center gap-1.5 rounded-lg border border-rose-200 bg-white px-3 py-2 text-xs font-semibold text-rose-600"><Trash2 className="h-3.5 w-3.5" />Delete selected</button>
        </div>
      )}

      <section className="overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-sm">
        {loading ? (
          <div className="flex h-72 items-center justify-center text-sm text-slate-500"><LoaderCircle className="mr-2 h-5 w-5 animate-spin text-indigo-600" />Loading leads...</div>
        ) : leads.length === 0 ? (
          <div className="flex h-72 flex-col items-center justify-center text-center"><UserRound className="h-8 w-8 text-slate-300" /><p className="mt-3 font-semibold text-slate-700">No leads found</p><p className="mt-1 text-sm text-slate-400">Adjust your filters or discover new buyers.</p></div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[1080px] text-left">
              <thead className="border-b border-slate-100 bg-slate-50 text-[11px] uppercase tracking-wider text-slate-400">
                <tr>
                  <th className="px-5 py-3"><input type="checkbox" checked={allVisibleSelected} onChange={(event) => setSelected(event.target.checked ? new Set(leads.map((lead) => lead.id)) : new Set())} /></th>
                  {([
                    ['company_name', 'Company'],
                    ['country', 'Country'],
                    ['city', 'City'],
                    ['buyer_type', 'Buyer type'],
                    ['email_validation_status', 'Email'],
                    ['lead_status', 'Status'],
                    ['created_at', 'Added'],
                  ] as [SortKey, string][]).map(([key, label]) => (
                    <th key={key} className="px-3 py-3">
                      <button type="button" onClick={() => toggleSort(key)} className="inline-flex items-center gap-1 font-semibold">{label}<SortIcon column={key} /></button>
                    </th>
                  ))}
                  <th className="px-5 py-3 font-semibold">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {leads.map((lead) => (
                  <tr key={lead.id} className="hover:bg-slate-50/70">
                    <td className="px-5 py-4"><input type="checkbox" checked={selected.has(lead.id)} onChange={() => toggleSelected(lead.id)} /></td>
                    <td className="px-3 py-4">
                      <button type="button" onClick={() => setDetailLead(lead)} className="text-left">
                        <p className="font-semibold text-slate-900 hover:text-indigo-600">{lead.company_name}</p>
                        <p className="mt-1 max-w-[220px] truncate text-xs text-slate-400">{lead.email ?? 'No email'}</p>
                      </button>
                    </td>
                    <td className="px-3 py-4 text-sm text-slate-600">{lead.country}</td>
                    <td className="px-3 py-4 text-sm text-slate-600">{lead.city ?? '—'}</td>
                    <td className="px-3 py-4 text-sm text-slate-600">{lead.buyer_type}</td>
                    <td className="px-3 py-4">
                      <button type="button" onClick={() => void validateEmail(lead)} disabled={validating.has(lead.id)} className={`inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-xs font-semibold ${validationStyles[lead.email_validation_status]}`}>
                        {validating.has(lead.id) ? <LoaderCircle className="h-3 w-3 animate-spin" /> : <MailCheck className="h-3 w-3" />}
                        {validationLabels[lead.email_validation_status]}
                      </button>
                    </td>
                    <td className="px-3 py-4"><span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${statusStyles[lead.lead_status]}`}>{statusLabels[lead.lead_status]}</span></td>
                    <td className="px-3 py-4 text-xs text-slate-500">{new Date(lead.created_at).toLocaleDateString()}</td>
                    <td className="px-5 py-4">
                      <div className="flex gap-1">
                        <button type="button" onClick={() => setEditingLead(lead)} className="rounded-lg p-2 text-slate-400 hover:bg-indigo-50 hover:text-indigo-600" aria-label={`Edit ${lead.company_name}`}><Edit3 className="h-4 w-4" /></button>
                        <button type="button" onClick={() => setConfirmDelete([lead.id])} className="rounded-lg p-2 text-slate-400 hover:bg-rose-50 hover:text-rose-600" aria-label={`Delete ${lead.company_name}`}><Trash2 className="h-4 w-4" /></button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <div className="flex items-center justify-between border-t border-slate-100 px-5 py-4">
          <p className="text-xs text-slate-400">{total} lead(s) total</p>
          <div className="flex items-center gap-2">
            <button type="button" disabled={page === 1 || loading} onClick={() => { setLoading(true); setPage((current) => current - 1) }} className="rounded-lg border border-slate-200 p-2 text-slate-500 disabled:opacity-40"><ChevronLeft className="h-4 w-4" /></button>
            <span className="text-xs font-medium text-slate-500">Page {page} of {totalPages}</span>
            <button type="button" disabled={page >= totalPages || loading} onClick={() => { setLoading(true); setPage((current) => current + 1) }} className="rounded-lg border border-slate-200 p-2 text-slate-500 disabled:opacity-40"><ChevronRight className="h-4 w-4" /></button>
          </div>
        </div>
      </section>

      {detailLead && <DetailPanel lead={detailLead} onClose={() => setDetailLead(null)} onEdit={() => { setEditingLead(detailLead); setDetailLead(null) }} />}
      {editingLead && <LeadEditor lead={editingLead} sources={sources} onClose={() => setEditingLead(null)} onSaved={(updated) => { setLeads((current) => current.map((lead) => lead.id === updated.id ? updated : lead)); setEditingLead(null); setNotice('Lead updated successfully') }} />}
      {confirmDelete && (
        <div className="fixed inset-0 z-[60] flex items-center justify-center bg-slate-950/40 p-4 backdrop-blur-sm">
          <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-2xl">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-rose-50 text-rose-600"><Trash2 className="h-5 w-5" /></div>
            <h2 className="mt-4 text-lg font-semibold text-slate-900">Delete {confirmDelete.length} lead(s)?</h2>
            <p className="mt-2 text-sm text-slate-500">This action cannot be undone. The lead will be deleted, but historical email records will be retained and may no longer link to an active lead.</p>
            <div className="mt-6 flex justify-end gap-3">
              <button type="button" onClick={() => setConfirmDelete(null)} className="rounded-xl border border-slate-200 px-4 py-2.5 text-sm font-semibold text-slate-600">Cancel</button>
              <button type="button" onClick={() => void deleteConfirmed()} className="rounded-xl bg-rose-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-rose-700">Delete</button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
