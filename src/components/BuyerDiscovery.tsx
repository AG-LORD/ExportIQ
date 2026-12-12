import {
  AlertCircle,
  Building2,
  Check,
  ChevronLeft,
  ChevronRight,
  ExternalLink,
  FileUp,
  LoaderCircle,
  MapPin,
  Phone,
  Search,
  Sparkles,
  Star,
  Upload,
} from 'lucide-react'
import { useMemo, useState } from 'react'
import { api } from '../api'
import type {
  CsvImportResult,
  DiscoveredBusiness,
  DiscoveryLeadCreate,
  DiscoverySearchResponse,
} from '../types/discovery'

interface SearchForm {
  keyword: string
  country: string
  state: string
  city: string
  category: string
}

const initialForm: SearchForm = {
  keyword: 'Singing Bowls',
  country: 'United States',
  state: 'Texas',
  city: 'Houston',
  category: '',
}

function buildLead(
  business: DiscoveredBusiness,
  form: SearchForm,
  query: string,
): DiscoveryLeadCreate {
  return {
    place_id: business.place_id,
    name: business.name,
    address: business.address,
    phone: business.phone,
    website: business.website,
    rating: business.rating,
    category: business.category,
    country: form.country,
    state: form.state || undefined,
    city: form.city || undefined,
    query,
  }
}

export function BuyerDiscovery() {
  const [form, setForm] = useState(initialForm)
  const [results, setResults] = useState<DiscoverySearchResponse | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [saved, setSaved] = useState<Set<string>>(new Set())
  const [saving, setSaving] = useState<Set<string>>(new Set())
  const [selected, setSelected] = useState<Set<string>>(new Set())
  const [minimumRating, setMinimumRating] = useState(0)
  const [pageTokens, setPageTokens] = useState<(string | undefined)[]>([undefined])
  const [pageIndex, setPageIndex] = useState(0)
  const [csvResult, setCsvResult] = useState<CsvImportResult | null>(null)
  const [csvLoading, setCsvLoading] = useState(false)

  const filteredResults = useMemo(
    () => results?.items.filter((item) => !minimumRating || (item.rating ?? 0) >= minimumRating) ?? [],
    [minimumRating, results],
  )

  async function runSearch(pageToken?: string) {
    setLoading(true)
    setError('')
    setNotice('')
    try {
      const response = await api.discovery.search({
        keyword: form.keyword,
        country: form.country,
        state: form.state || undefined,
        city: form.city || undefined,
        category: form.category || undefined,
        page_size: 20,
        page_token: pageToken,
      })
      setResults(response)
      setSelected(new Set())
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Search failed')
      setResults(null)
    } finally {
      setLoading(false)
    }
  }

  function handleSubmit(event: React.FormEvent) {
    event.preventDefault()
    setPageTokens([undefined])
    setPageIndex(0)
    void runSearch()
  }

  async function saveLead(business: DiscoveredBusiness) {
    if (!results) return
    setSaving((current) => new Set(current).add(business.place_id))
    setError('')
    try {
      const response = await api.discovery.saveLead(buildLead(business, form, results.query))
      if (response.status === 'created') {
        setSaved((current) => new Set(current).add(business.place_id))
      } else {
        setSaved((current) => new Set(current).add(business.place_id))
      }
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Unable to save lead')
    } finally {
      setSaving((current) => {
        const next = new Set(current)
        next.delete(business.place_id)
        return next
      })
    }
  }

  async function saveSelected() {
    if (!results) return
    const selectedBusinesses = results.items.filter((item) => selected.has(item.place_id))
    setLoading(true)
    setError('')
    try {
      const response = await api.discovery.saveBulk(
        selectedBusinesses.map((business) => buildLead(business, form, results.query)),
      )
      const savedPlaceIds = response.items
        .filter((item) => item.status === 'created' || item.status === 'duplicate')
        .map((item) => item.place_id)
        .filter((placeId): placeId is string => Boolean(placeId))
      const failedPlaceIds = response.items
        .filter((item) => item.status === 'failed')
        .map((item) => item.place_id)
        .filter((placeId): placeId is string => Boolean(placeId))
      setSaved((current) => {
        const next = new Set(current)
        savedPlaceIds.forEach((placeId) => next.add(placeId))
        return next
      })
      setSelected(new Set(failedPlaceIds))
      setNotice(`${response.created} created, ${response.duplicates} duplicates, ${response.failed} failed`)
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Bulk save failed')
    } finally {
      setLoading(false)
    }
  }

  function nextPage() {
    if (!results?.next_page_token) return
    const nextTokens = [...pageTokens]
    if (pageIndex + 1 === nextTokens.length) nextTokens.push(results.next_page_token)
    setPageTokens(nextTokens)
    setPageIndex(pageIndex + 1)
    void runSearch(results.next_page_token)
  }

  function previousPage() {
    if (pageIndex === 0) return
    const nextIndex = pageIndex - 1
    setPageIndex(nextIndex)
    void runSearch(pageTokens[nextIndex])
  }

  async function handleCsvUpload(event: React.ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]
    if (!file) return
    setCsvLoading(true)
    setCsvResult(null)
    setError('')
    try {
      setCsvResult(await api.discovery.importCsv(file))
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'CSV import failed')
    } finally {
      setCsvLoading(false)
      event.target.value = ''
    }
  }

  function toggleSelected(placeId: string) {
    setSelected((current) => {
      const next = new Set(current)
      if (next.has(placeId)) next.delete(placeId)
      else next.add(placeId)
      return next
    })
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <div className="mb-2 flex items-center gap-2">
            <span className="rounded-full bg-indigo-50 px-2.5 py-1 text-[10px] font-bold uppercase tracking-[0.16em] text-indigo-600">
              Buyer Discovery
            </span>
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-950 sm:text-3xl">Find international buyers</h1>
          <p className="mt-2 text-sm text-slate-500">Discover verified businesses with Google Places and add qualified leads.</p>
        </div>
        <label className="inline-flex cursor-pointer items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold text-slate-700 shadow-sm hover:bg-slate-50">
          {csvLoading ? <LoaderCircle className="h-4 w-4 animate-spin" /> : <FileUp className="h-4 w-4" />}
          Import CSV
          <input className="sr-only" type="file" accept=".csv,text/csv" onChange={handleCsvUpload} disabled={csvLoading} />
        </label>
      </div>

      <section className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm">
        <form className="grid gap-4 lg:grid-cols-[1.4fr_1fr_1fr_1fr_1fr_auto]" onSubmit={handleSubmit}>
          <label className="text-xs font-semibold text-slate-600">
            Product or keyword
            <div className="relative mt-2">
              <Sparkles className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input
                required
                value={form.keyword}
                onChange={(event) => setForm({ ...form, keyword: event.target.value })}
                className="w-full rounded-xl border border-slate-200 py-2.5 pl-9 pr-3 text-sm outline-none focus:border-indigo-300 focus:ring-4 focus:ring-indigo-50"
              />
            </div>
          </label>
          <label className="text-xs font-semibold text-slate-600">
            Country
            <input
              required
              value={form.country}
              onChange={(event) => setForm({ ...form, country: event.target.value })}
              className="mt-2 w-full rounded-xl border border-slate-200 px-3 py-2.5 text-sm outline-none focus:border-indigo-300 focus:ring-4 focus:ring-indigo-50"
            />
          </label>
          <label className="text-xs font-semibold text-slate-600">
            State
            <input
              value={form.state}
              onChange={(event) => setForm({ ...form, state: event.target.value })}
              className="mt-2 w-full rounded-xl border border-slate-200 px-3 py-2.5 text-sm outline-none focus:border-indigo-300 focus:ring-4 focus:ring-indigo-50"
            />
          </label>
          <label className="text-xs font-semibold text-slate-600">
            City
            <input
              value={form.city}
              onChange={(event) => setForm({ ...form, city: event.target.value })}
              className="mt-2 w-full rounded-xl border border-slate-200 px-3 py-2.5 text-sm outline-none focus:border-indigo-300 focus:ring-4 focus:ring-indigo-50"
            />
          </label>
          <label className="text-xs font-semibold text-slate-600">
            Category
            <input
              value={form.category}
              onChange={(event) => setForm({ ...form, category: event.target.value })}
              placeholder="Optional"
              className="mt-2 w-full rounded-xl border border-slate-200 px-3 py-2.5 text-sm outline-none placeholder:text-slate-400 focus:border-indigo-300 focus:ring-4 focus:ring-indigo-50"
            />
          </label>
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-indigo-600 px-5 py-3 text-sm font-semibold text-white shadow-lg shadow-indigo-200 hover:bg-indigo-700 disabled:opacity-60 lg:self-end"
          >
            {loading ? <LoaderCircle className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
            Search
          </button>
        </form>
      </section>

      {error && (
        <div className="flex items-start gap-3 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          {error}
        </div>
      )}

      {notice && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700">
          {notice}
        </div>
      )}

      {csvResult && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          <p className="font-semibold">CSV import completed</p>
          <p className="mt-1 text-xs">
            {csvResult.created} created, {csvResult.duplicates} duplicates, {csvResult.failed} failed.
          </p>
          {csvResult.errors.length > 0 && (
            <p className="mt-1 text-xs">{csvResult.errors.slice(0, 2).join(' ')}</p>
          )}
        </div>
      )}

      {results && (
        <section className="rounded-2xl border border-slate-200/80 bg-white shadow-sm">
          <div className="flex flex-col gap-3 border-b border-slate-100 p-5 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h2 className="text-base font-semibold text-slate-900">{filteredResults.length} businesses found</h2>
              <p className="mt-1 text-xs text-slate-400">{results.query}</p>
            </div>
            <div className="flex items-center gap-3">
              <label className="flex items-center gap-2 text-xs font-medium text-slate-500">
                Minimum rating
                <select
                  value={minimumRating}
                  onChange={(event) => setMinimumRating(Number(event.target.value))}
                  className="rounded-lg border border-slate-200 px-2 py-1.5 text-slate-700"
                >
                  <option value={0}>Any</option>
                  <option value={3}>3+</option>
                  <option value={4}>4+</option>
                  <option value={4.5}>4.5+</option>
                </select>
              </label>
              <button
                type="button"
                disabled={selected.size === 0 || loading}
                onClick={() => void saveSelected()}
                className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-3 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
              >
                <Upload className="h-3.5 w-3.5" />
                Save selected ({selected.size})
              </button>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full min-w-[960px] text-left">
              <thead className="bg-slate-50 text-[11px] uppercase tracking-wider text-slate-400">
                <tr>
                  <th className="px-5 py-3">
                    <input
                      type="checkbox"
                      aria-label="Select all visible businesses"
                      checked={filteredResults.length > 0 && filteredResults.every((item) => selected.has(item.place_id))}
                      onChange={(event) =>
                        setSelected((current) => {
                          const next = new Set(current)
                          filteredResults.forEach((item) =>
                            event.target.checked ? next.add(item.place_id) : next.delete(item.place_id),
                          )
                          return next
                        })
                      }
                    />
                  </th>
                  <th className="px-3 py-3 font-semibold">Business</th>
                  <th className="px-3 py-3 font-semibold">Location</th>
                  <th className="px-3 py-3 font-semibold">Contact</th>
                  <th className="px-3 py-3 font-semibold">Rating</th>
                  <th className="px-5 py-3 font-semibold">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filteredResults.map((business) => (
                  <tr key={business.place_id} className="hover:bg-slate-50/70">
                    <td className="px-5 py-4">
                      <input
                        type="checkbox"
                        checked={selected.has(business.place_id)}
                        onChange={() => toggleSelected(business.place_id)}
                        aria-label={`Select ${business.name}`}
                      />
                    </td>
                    <td className="px-3 py-4">
                      <div className="flex items-start gap-3">
                        <div className="rounded-lg bg-indigo-50 p-2 text-indigo-600">
                          <Building2 className="h-4 w-4" />
                        </div>
                        <div>
                          <p className="font-semibold text-slate-900">{business.name}</p>
                          <p className="mt-1 text-xs text-slate-400">{business.category ?? 'Business'}</p>
                        </div>
                      </div>
                    </td>
                    <td className="px-3 py-4">
                      <div className="flex max-w-[240px] items-start gap-2 text-xs text-slate-500">
                        <MapPin className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-400" />
                        {business.address ?? 'Address unavailable'}
                      </div>
                    </td>
                    <td className="px-3 py-4">
                      <div className="space-y-1 text-xs text-slate-500">
                        {business.phone && (
                          <div className="flex items-center gap-2">
                            <Phone className="h-3.5 w-3.5" />
                            {business.phone}
                          </div>
                        )}
                        {business.website && (
                          <a
                            href={business.website}
                            target="_blank"
                            rel="noreferrer"
                            className="flex items-center gap-2 text-indigo-600 hover:text-indigo-700"
                          >
                            Website <ExternalLink className="h-3 w-3" />
                          </a>
                        )}
                        {!business.phone && !business.website && <span>Not available</span>}
                      </div>
                    </td>
                    <td className="px-3 py-4">
                      {business.rating ? (
                        <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2 py-1 text-xs font-semibold text-amber-700">
                          <Star className="h-3 w-3 fill-current" /> {business.rating}
                        </span>
                      ) : (
                        <span className="text-xs text-slate-400">N/A</span>
                      )}
                    </td>
                    <td className="px-5 py-4">
                      <button
                        type="button"
                        disabled={saving.has(business.place_id) || saved.has(business.place_id)}
                        onClick={() => void saveLead(business)}
                        className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:cursor-default disabled:bg-emerald-50 disabled:text-emerald-700"
                      >
                        {saving.has(business.place_id) ? (
                          <LoaderCircle className="h-3.5 w-3.5 animate-spin" />
                        ) : saved.has(business.place_id) ? (
                          <Check className="h-3.5 w-3.5" />
                        ) : (
                          <Upload className="h-3.5 w-3.5" />
                        )}
                        {saved.has(business.place_id) ? 'Saved' : 'Save lead'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="flex items-center justify-between border-t border-slate-100 px-5 py-4">
            <a
              href="https://www.google.com/maps"
              target="_blank"
              rel="noreferrer"
              className="text-xs text-slate-400 hover:text-slate-600"
            >
              Powered by Google Places
            </a>
            <div className="flex gap-2">
              <button
                type="button"
                disabled={pageIndex === 0 || loading}
                onClick={previousPage}
                className="rounded-lg border border-slate-200 p-2 text-slate-500 disabled:opacity-40"
                aria-label="Previous page"
              >
                <ChevronLeft className="h-4 w-4" />
              </button>
              <button
                type="button"
                disabled={!results.next_page_token || loading}
                onClick={nextPage}
                className="rounded-lg border border-slate-200 p-2 text-slate-500 disabled:opacity-40"
                aria-label="Next page"
              >
                <ChevronRight className="h-4 w-4" />
              </button>
            </div>
          </div>
        </section>
      )}

      {!results && !loading && !error && (
        <section className="rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-16 text-center">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
            <Search className="h-6 w-6" />
          </div>
          <h2 className="mt-4 text-base font-semibold text-slate-900">Start your buyer search</h2>
          <p className="mx-auto mt-2 max-w-md text-sm text-slate-500">
            Enter a product and target market to discover relevant businesses. Results are retrieved live from Google Places.
          </p>
        </section>
      )}

      {loading && !results && (
        <section className="rounded-2xl border border-slate-200 bg-white px-6 py-16 text-center">
          <LoaderCircle className="mx-auto h-8 w-8 animate-spin text-indigo-600" />
          <p className="mt-3 text-sm font-medium text-slate-600">Searching Google Places...</p>
        </section>
      )}
    </div>
  )
}
