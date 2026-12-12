import {
  AlertCircle,
  Archive,
  Clock3,
  CheckCircle2,
  ChevronRight,
  FileText,
  LoaderCircle,
  Link2,
  Mail,
  Plus,
  RefreshCw,
  Send,
  Sparkles,
  Trash2,
  Unlink,
  X,
} from 'lucide-react'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { api } from '../api'
import type {
  Campaign,
  CampaignStatus,
  CampaignTone,
  DraftStatus,
  EmailDraft,
  EmailHistoryItem,
  GmailConnectionStatus,
  SendPreview,
} from '../types/outreach'
import type { Lead } from '../types/lead'

const campaignStatuses: CampaignStatus[] = ['Draft', 'Ready for Review', 'Approved', 'Archived']
const tones: CampaignTone[] = ['Professional', 'Friendly', 'Formal']

const statusStyles: Record<CampaignStatus, string> = {
  Draft: 'bg-slate-100 text-slate-600',
  'Ready for Review': 'bg-amber-50 text-amber-700',
  Approved: 'bg-emerald-50 text-emerald-700',
  Archived: 'bg-slate-100 text-slate-500',
}

const draftStyles: Record<DraftStatus, string> = {
  draft: 'bg-amber-50 text-amber-700',
  approved: 'bg-emerald-50 text-emerald-700',
}

interface CampaignForm {
  name: string
  product_name: string
  product_description: string
  target_market: string
  tone: CampaignTone
  additional_instructions: string
  lead_ids: number[]
}

const initialForm: CampaignForm = {
  name: '',
  product_name: '',
  product_description: '',
  target_market: '',
  tone: 'Professional',
  additional_instructions: '',
  lead_ids: [],
}

export function EmailOutreach() {
  const [campaigns, setCampaigns] = useState<Campaign[]>([])
  const [selectedCampaign, setSelectedCampaign] = useState<Campaign | null>(null)
  const [drafts, setDrafts] = useState<EmailDraft[]>([])
  const [leads, setLeads] = useState<Lead[]>([])
  const [campaignStatus, setCampaignStatus] = useState('')
  const [draftStatus, setDraftStatus] = useState('')
  const [showCreate, setShowCreate] = useState(false)
  const [showLeadManager, setShowLeadManager] = useState(false)
  const [associationLeadIds, setAssociationLeadIds] = useState<Set<number>>(new Set())
  const [form, setForm] = useState(initialForm)
  const [editingDraft, setEditingDraft] = useState<EmailDraft | null>(null)
  const [draftSubject, setDraftSubject] = useState('')
  const [draftBody, setDraftBody] = useState('')
  const [selectedLeadIds, setSelectedLeadIds] = useState<Set<number>>(new Set())
  const [loading, setLoading] = useState(true)
  const [working, setWorking] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [gmailStatus, setGmailStatus] = useState<GmailConnectionStatus>({
    connected: false,
    scopes: [],
  })
  const [history, setHistory] = useState<EmailHistoryItem[]>([])
  const [sendPreview, setSendPreview] = useState<SendPreview | null>(null)
  const [bulkSendConfirm, setBulkSendConfirm] = useState(false)
  const [selectedSendIds, setSelectedSendIds] = useState<Set<number>>(new Set())
  const [sending, setSending] = useState(false)
  const selectedCampaignId = selectedCampaign?.id

  function selectCampaign(campaign: Campaign) {
    if (campaign.id !== selectedCampaign?.id) {
      setSelectedLeadIds(new Set())
      setSelectedSendIds(new Set())
    }
    setSelectedCampaign(campaign)
  }

  const loadDrafts = useCallback(async (campaignId: number) => {
    try {
      const response = await api.campaigns.drafts(campaignId, {
        draft_status: draftStatus || undefined,
        page: 1,
        page_size: 100,
      })
      setDrafts(response.items)
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Unable to load drafts')
    }
  }, [draftStatus])

  useEffect(() => {
    let active = true
    api.campaigns
      .list({
        campaign_status: campaignStatus || undefined,
        page: 1,
        page_size: 100,
      })
      .then((response) => {
        if (!active) return
        setCampaigns(response.items)
        setSelectedCampaign((current) =>
          current
            ? response.items.find((item) => item.id === current.id) ?? null
            : null,
        )
        setLoading(false)
      })
      .catch((requestError: unknown) => {
        if (!active) return
        setError(requestError instanceof Error ? requestError.message : 'Unable to load campaigns')
        setLoading(false)
      })
    return () => {
      active = false
    }
  }, [campaignStatus])

  useEffect(() => {
    if (!selectedCampaignId) return
    let active = true
    api.campaigns
      .drafts(selectedCampaignId, {
        draft_status: draftStatus || undefined,
        page: 1,
        page_size: 100,
      })
      .then((response) => {
        if (active) setDrafts(response.items)
      })
      .catch((requestError: unknown) => {
        if (active) {
          setError(requestError instanceof Error ? requestError.message : 'Unable to load drafts')
        }
      })
    return () => {
      active = false
    }
  }, [selectedCampaignId, draftStatus])

  useEffect(() => {
    api.leads.list({ page: 1, page_size: 100, sort_by: 'company_name', sort_direction: 'asc' })
      .then((response) => setLeads(response.items))
      .catch(() => setLeads([]))
  }, [])

  const loadHistory = useCallback(async () => {
    try {
      setHistory(
        await api.campaigns.history({
          campaign_id: selectedCampaignId,
          page: 1,
          page_size: 50,
        }),
      )
    } catch {
      setHistory([])
    }
  }, [selectedCampaignId])

  useEffect(() => {
    let active = true
    api.gmail
      .status()
      .then((response) => {
        if (active) setGmailStatus(response)
      })
      .catch(() => {
        if (active) setGmailStatus({ connected: false, scopes: [] })
      })
    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    let active = true
    api.campaigns
      .history({
        campaign_id: selectedCampaignId,
        page: 1,
        page_size: 50,
      })
      .then((response) => {
        if (active) setHistory(response)
      })
      .catch(() => {
        if (active) setHistory([])
      })
    return () => {
      active = false
    }
  }, [selectedCampaignId])

  const availableLeads = useMemo(
    () => leads.filter((lead) => lead.email),
    [leads],
  )
  const associationLeadOptions = useMemo(() => {
    const options = new Map<number, (typeof leads)[number] | Campaign['leads'][number]>()
    selectedCampaign?.leads.forEach((lead) => options.set(lead.id, lead))
    availableLeads.forEach((lead) => options.set(lead.id, lead))
    return [...options.values()]
  }, [availableLeads, selectedCampaign?.leads])

  function openLeadManager() {
    if (!selectedCampaign) return
    setAssociationLeadIds(new Set(selectedCampaign.leads.map((lead) => lead.id)))
    setShowLeadManager(true)
  }

  async function saveLeadAssociations() {
    if (!selectedCampaign) return
    setWorking(true)
    setError('')
    try {
      const updated = await api.campaigns.update(selectedCampaign.id, {
        lead_ids: [...associationLeadIds],
      })
      setSelectedCampaign(updated)
      setCampaigns((current) => current.map((item) => item.id === updated.id ? updated : item))
      setSelectedLeadIds(new Set())
      setShowLeadManager(false)
      await loadDrafts(updated.id)
      setNotice('Campaign lead associations updated')
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Unable to update campaign leads')
    } finally {
      setWorking(false)
    }
  }

  async function createCampaign(event: React.FormEvent) {
    event.preventDefault()
    setWorking(true)
    setError('')
    try {
      const campaign = await api.campaigns.create({
        ...form,
        target_market: form.target_market || undefined,
        additional_instructions: form.additional_instructions || undefined,
      })
      setCampaigns((current) => [campaign, ...current])
      selectCampaign(campaign)
      setForm(initialForm)
      setShowCreate(false)
      setNotice('Campaign created as a draft')
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Unable to create campaign')
    } finally {
      setWorking(false)
    }
  }

  async function updateCampaignStatus(status: CampaignStatus) {
    if (!selectedCampaign) return
    setWorking(true)
    setError('')
    try {
      const updated = await api.campaigns.update(selectedCampaign.id, { status })
      setSelectedCampaign(updated)
      setCampaigns((current) => current.map((item) => item.id === updated.id ? updated : item))
      setNotice(`Campaign moved to ${status}`)
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Unable to update campaign')
    } finally {
      setWorking(false)
    }
  }

  async function deleteCampaign() {
    if (
      !selectedCampaign ||
      !window.confirm(
        `Delete "${selectedCampaign.name}"? Unapproved drafts and campaign lead links will be removed; lead records are kept. Deletion is blocked when approved drafts or email history exist.`,
      )
    ) return
    setWorking(true)
    setError('')
    try {
      await api.campaigns.delete(selectedCampaign.id)
      setCampaigns((current) => current.filter((item) => item.id !== selectedCampaign.id))
      setSelectedCampaign(null)
      setDrafts([])
      setSelectedLeadIds(new Set())
      setSelectedSendIds(new Set())
      setNotice('Campaign deleted')
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Unable to delete campaign')
    } finally {
      setWorking(false)
    }
  }

  async function generateSelected() {
    if (!selectedCampaign || selectedLeadIds.size === 0) return
    setWorking(true)
    setError('')
    try {
      const result = await api.campaigns.generateBulk(
        selectedCampaign.id,
        [...selectedLeadIds],
        false,
      )
      setNotice(`${result.generated} generated, ${result.reused} reused, ${result.failed} failed`)
      await loadDrafts(selectedCampaign.id)
      setSelectedLeadIds(new Set())
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Bulk generation failed')
    } finally {
      setWorking(false)
    }
  }

  async function saveDraft() {
    if (!editingDraft) return
    setWorking(true)
    setError('')
    try {
      const updated = await api.campaigns.updateDraft(editingDraft.id, draftSubject, draftBody)
      setDrafts((current) => current.map((item) => item.id === updated.id ? updated : item))
      setEditingDraft(null)
      setNotice('Draft updated and approval revoked')
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Unable to update draft')
    } finally {
      setWorking(false)
    }
  }

  async function regenerateDraft(draft: EmailDraft) {
    setWorking(true)
    setError('')
    try {
      const updated = await api.campaigns.regenerateDraft(draft.id)
      setDrafts((current) => current.map((item) => item.id === updated.id ? updated : item))
      setNotice('Draft regenerated')
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Unable to regenerate draft')
    } finally {
      setWorking(false)
    }
  }

  async function setApproval(draft: EmailDraft, approved: boolean) {
    setWorking(true)
    setError('')
    try {
      const updated = approved
        ? await api.campaigns.approveDraft(draft.id)
        : await api.campaigns.revokeDraft(draft.id)
      setDrafts((current) => current.map((item) => item.id === updated.id ? updated : item))
      setNotice(approved ? 'Draft approved for review' : 'Draft approval revoked')
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Unable to update approval')
    } finally {
      setWorking(false)
    }
  }

    async function connectGmail() {
      setError('')
      try {
        const response = await api.gmail.startOAuth()
        window.location.assign(response.authorization_url)
      } catch (requestError) {
        setError(requestError instanceof Error ? requestError.message : 'Unable to start Gmail connection')
      }
    }

    async function disconnectGmail() {
      if (!window.confirm('Disconnect the connected Gmail account?')) return
      setWorking(true)
      setError('')
      try {
        await api.gmail.disconnect()
        setGmailStatus({ connected: false, scopes: [] })
        setNotice('Gmail account disconnected')
      } catch (requestError) {
        setError(requestError instanceof Error ? requestError.message : 'Unable to disconnect Gmail')
      } finally {
        setWorking(false)
      }
    }

    async function openSendPreview(draft: EmailDraft) {
      setError('')
      try {
        setSendPreview(await api.campaigns.previewDraft(draft.campaign_id, draft.id))
      } catch (requestError) {
        setError(requestError instanceof Error ? requestError.message : 'Unable to preview email')
      }
    }

    async function sendOne() {
      if (!sendPreview || sending) return
      setSending(true)
      setError('')
      try {
        const result = await api.campaigns.sendDraft(
          sendPreview.campaign_id,
          sendPreview.draft_id,
        )
        setNotice(
          result.status === 'Sent'
            ? `Email accepted by Gmail (${result.gmail_message_id ?? 'message ID unavailable'})`
            : `${result.status}: ${result.error_detail ?? 'No further detail available'}`,
        )
        setSendPreview(null)
        await loadHistory()
      } catch (requestError) {
        setError(requestError instanceof Error ? requestError.message : 'Unable to send email')
      } finally {
        setSending(false)
      }
    }

    async function sendSelected() {
      if (selectedSendIds.size === 0 || sending) return
      setSending(true)
      setError('')
      try {
        if (!selectedCampaign) return
        const result = await api.campaigns.sendBulk(
          selectedCampaign.id,
          [...selectedSendIds],
        )
        setNotice(
          `${result.sent} sent, ${result.failed} failed, ${result.delivery_unknown} delivery unknown, ${result.skipped} skipped`,
        )
        setBulkSendConfirm(false)
        setSelectedSendIds(new Set())
        await loadHistory()
      } catch (requestError) {
        setError(requestError instanceof Error ? requestError.message : 'Bulk send failed')
      } finally {
        setSending(false)
      }
    }

  function openEditor(draft: EmailDraft) {
    setEditingDraft(draft)
    setDraftSubject(draft.subject)
    setDraftBody(draft.body)
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <span className="rounded-full bg-indigo-50 px-2.5 py-1 text-[10px] font-bold uppercase tracking-[0.16em] text-indigo-600">
            Email Outreach
          </span>
          <h1 className="mt-2 text-2xl font-bold tracking-tight text-slate-950 sm:text-3xl">
            Campaigns & AI drafts
          </h1>
          <p className="mt-2 text-sm text-slate-500">
            Generate, review, edit, and approve personalized outreach. Sending is intentionally disabled.
          </p>
        </div>
        <button type="button" onClick={() => setShowCreate(true)} className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-3 text-sm font-semibold text-white shadow-lg shadow-indigo-200 hover:bg-indigo-700">
          <Plus className="h-4 w-4" /> New campaign
        </button>
      </div>

      {error && <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700"><AlertCircle className="h-4 w-4" />{error}</div>}
      {notice && <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700"><CheckCircle2 className="h-4 w-4" />{notice}<button type="button" onClick={() => setNotice('')} className="ml-auto"><X className="h-4 w-4" /></button></div>}

      <section className="flex flex-col gap-3 rounded-2xl border border-slate-200/80 bg-white p-4 shadow-sm sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-3">
          <div className={`rounded-xl p-2.5 ${gmailStatus.connected ? 'bg-emerald-50 text-emerald-600' : 'bg-slate-100 text-slate-500'}`}>
            <Mail className="h-5 w-5" />
          </div>
          <div>
            <p className="text-sm font-semibold text-slate-900">
              {gmailStatus.connected ? 'Gmail connected' : 'Gmail not connected'}
            </p>
            <p className="mt-0.5 text-xs text-slate-400">
              {gmailStatus.connected
                ? `${gmailStatus.account_email ?? 'Account'} · gmail.send permission`
                : 'Connect an account to enable explicit sending.'}
            </p>
          </div>
        </div>
        {gmailStatus.connected ? (
          <button type="button" disabled={working} onClick={() => void disconnectGmail()} className="inline-flex items-center gap-2 rounded-xl border border-slate-200 px-3 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50">
            <Unlink className="h-3.5 w-3.5" /> Disconnect
          </button>
        ) : (
          <button type="button" onClick={() => void connectGmail()} className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-3 py-2 text-xs font-semibold text-white hover:bg-indigo-700">
            <Link2 className="h-3.5 w-3.5" /> Connect Gmail
          </button>
        )}
      </section>

      <div className="grid gap-5 xl:grid-cols-[340px_minmax(0,1fr)]">
        <section className="rounded-2xl border border-slate-200/80 bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">Campaigns</h2>
            <select value={campaignStatus} onChange={(event) => setCampaignStatus(event.target.value)} className="rounded-lg border border-slate-200 px-2 py-1.5 text-xs text-slate-600">
              <option value="">All statuses</option>
              {campaignStatuses.map((item) => <option key={item} value={item}>{item}</option>)}
            </select>
          </div>
          {loading ? (
            <div className="flex h-48 items-center justify-center"><LoaderCircle className="h-6 w-6 animate-spin text-indigo-600" /></div>
          ) : campaigns.length === 0 ? (
            <div className="flex h-48 flex-col items-center justify-center text-center"><Mail className="h-7 w-7 text-slate-300" /><p className="mt-3 text-sm font-semibold text-slate-700">No campaigns yet</p></div>
          ) : (
            <div className="mt-4 space-y-2">
              {campaigns.map((campaign) => (
                <button key={campaign.id} type="button" onClick={() => selectCampaign(campaign)} className={`w-full rounded-xl border p-3 text-left transition ${selectedCampaign?.id === campaign.id ? 'border-indigo-200 bg-indigo-50' : 'border-slate-100 hover:bg-slate-50'}`}>
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <p className="text-sm font-semibold text-slate-900">{campaign.name}</p>
                      <p className="mt-1 text-xs text-slate-400">{campaign.product_name} · {campaign.leads.length} leads</p>
                    </div>
                    <ChevronRight className="h-4 w-4 text-slate-300" />
                  </div>
                  <span className={`mt-3 inline-flex rounded-full px-2 py-1 text-[10px] font-semibold ${statusStyles[campaign.status]}`}>{campaign.status}</span>
                </button>
              ))}
            </div>
          )}
        </section>

        <section className="rounded-2xl border border-slate-200/80 bg-white shadow-sm">
          {!selectedCampaign ? (
            <div className="flex h-[520px] flex-col items-center justify-center text-center">
              <FileText className="h-9 w-9 text-slate-300" />
              <p className="mt-4 font-semibold text-slate-700">Select a campaign</p>
              <p className="mt-1 text-sm text-slate-400">Review campaign details and email drafts.</p>
            </div>
          ) : (
            <>
              <div className="border-b border-slate-100 p-5">
                <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                  <div>
                    <div className="flex items-center gap-2">
                      <h2 className="text-lg font-semibold text-slate-900">{selectedCampaign.name}</h2>
                      <span className={`rounded-full px-2 py-1 text-[10px] font-semibold ${statusStyles[selectedCampaign.status]}`}>{selectedCampaign.status}</span>
                    </div>
                    <p className="mt-1 text-xs text-slate-400">{selectedCampaign.product_name} · {selectedCampaign.tone}</p>
                  </div>
                  <div className="flex gap-2">
                    <select value={selectedCampaign.status} onChange={(event) => void updateCampaignStatus(event.target.value as CampaignStatus)} className="rounded-lg border border-slate-200 px-2 py-2 text-xs text-slate-600">
                      {campaignStatuses.map((item) => <option key={item} value={item}>{item}</option>)}
                    </select>
                    <button type="button" disabled={working} onClick={() => void deleteCampaign()} className="rounded-lg border border-rose-200 p-2 text-rose-500 hover:bg-rose-50 disabled:opacity-50" aria-label="Delete campaign"><Trash2 className="h-4 w-4" /></button>
                  </div>
                </div>
                <p className="mt-4 text-sm leading-6 text-slate-600">{selectedCampaign.product_description}</p>
              </div>

              <div className="border-b border-slate-100 p-5">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <h3 className="text-sm font-semibold text-slate-900">Selected leads</h3>
                    <p className="mt-1 text-xs text-slate-400">{selectedCampaign.leads.length} associated lead(s)</p>
                  </div>
                  <div className="flex gap-2">
                    <button type="button" disabled={working} onClick={openLeadManager} className="rounded-xl border border-slate-200 px-3 py-2 text-xs font-semibold text-slate-600 disabled:opacity-50">
                      Manage leads
                    </button>
                    <button type="button" disabled={selectedLeadIds.size === 0 || working} onClick={() => void generateSelected()} className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-3 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-50">
                      <Sparkles className="h-3.5 w-3.5" /> Generate {selectedLeadIds.size || ''} draft(s)
                    </button>
                  </div>
                </div>
                <div className="mt-3 flex max-h-40 flex-wrap gap-2 overflow-y-auto">
                  {selectedCampaign.leads.map((lead) => (
                    <label key={lead.id} className={`flex cursor-pointer items-center gap-2 rounded-lg border px-3 py-2 text-xs ${selectedLeadIds.has(lead.id) ? 'border-indigo-200 bg-indigo-50 text-indigo-700' : 'border-slate-200 text-slate-600'}`}>
                      <input type="checkbox" checked={selectedLeadIds.has(lead.id)} onChange={() => setSelectedLeadIds((current) => {
                        const next = new Set(current)
                        if (next.has(lead.id)) next.delete(lead.id)
                        else next.add(lead.id)
                        return next
                      })} />
                      {lead.company_name}
                    </label>
                  ))}
                </div>
              </div>

              <div className="p-5">
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-semibold text-slate-900">Email drafts</h3>
                  <div className="flex gap-2">
                    <button
                      type="button"
                      disabled={selectedSendIds.size === 0 || !gmailStatus.connected || sending}
                      onClick={() => setBulkSendConfirm(true)}
                      className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-3 py-2 text-xs font-semibold text-white disabled:opacity-50"
                    >
                      <Send className="h-3.5 w-3.5" /> Send selected ({selectedSendIds.size})
                    </button>
                    <select value={draftStatus} onChange={(event) => setDraftStatus(event.target.value)} className="rounded-lg border border-slate-200 px-2 py-1.5 text-xs text-slate-600">
                    <option value="">All draft statuses</option>
                    <option value="draft">Draft</option>
                    <option value="approved">Approved</option>
                    </select>
                  </div>
                </div>
                {drafts.length === 0 ? (
                  <div className="flex h-48 flex-col items-center justify-center text-center"><Sparkles className="h-7 w-7 text-slate-300" /><p className="mt-3 text-sm font-semibold text-slate-700">No drafts generated</p><p className="mt-1 text-xs text-slate-400">Select leads above and generate AI drafts.</p></div>
                ) : (
                  <div className="mt-4 space-y-3">
                    {drafts.map((draft) => (
                      <article key={draft.id} className="rounded-xl border border-slate-200 p-4">
                        <div className="flex flex-wrap items-start justify-between gap-3">
                          <div>
                            <div className="flex items-center gap-2">
                              <p className="text-sm font-semibold text-slate-900">{draft.lead.company_name}</p>
                              <span className={`rounded-full px-2 py-1 text-[10px] font-semibold ${draftStyles[draft.status]}`}>{draft.status}</span>
                            </div>
                            <p className="mt-1 text-xs text-slate-400">{draft.subject}</p>
                          </div>
                          <div className="flex gap-1">
                            <button type="button" onClick={() => openEditor(draft)} className="rounded-lg border border-slate-200 px-2 py-1.5 text-xs font-semibold text-slate-600 hover:bg-slate-50">Edit</button>
                            <button type="button" disabled={working} onClick={() => void regenerateDraft(draft)} className="rounded-lg border border-slate-200 p-1.5 text-slate-500 hover:bg-slate-50" aria-label="Regenerate draft"><RefreshCw className="h-3.5 w-3.5" /></button>
                            {draft.status === 'approved' ? (
                              <>
                                <button type="button" disabled={working || !gmailStatus.connected || sending} onClick={() => void openSendPreview(draft)} className="inline-flex items-center gap-1 rounded-lg bg-indigo-600 px-2 py-1.5 text-xs font-semibold text-white disabled:opacity-50"><Send className="h-3 w-3" />Send</button>
                                <button type="button" disabled={working} onClick={() => void setApproval(draft, false)} className="rounded-lg border border-amber-200 px-2 py-1.5 text-xs font-semibold text-amber-700">Revoke</button>
                              </>
                            ) : (
                              <button type="button" disabled={working} onClick={() => void setApproval(draft, true)} className="rounded-lg bg-emerald-600 px-2 py-1.5 text-xs font-semibold text-white">Approve</button>
                            )}
                          </div>
                        </div>
                        {draft.status === 'approved' && (
                          <label className="mt-3 inline-flex items-center gap-2 text-xs text-slate-500">
                            <input
                              type="checkbox"
                              checked={selectedSendIds.has(draft.id)}
                              onChange={() => setSelectedSendIds((current) => {
                                const next = new Set(current)
                                if (next.has(draft.id)) next.delete(draft.id)
                                else next.add(draft.id)
                                return next
                              })}
                            />
                            Include in bulk send
                          </label>
                        )}
                        <p className="mt-3 line-clamp-3 whitespace-pre-wrap text-xs leading-5 text-slate-500">{draft.body}</p>
                      </article>
                    ))}
                  </div>
                )}
              </div>

              <div className="border-t border-slate-100 p-5">
                <div className="flex items-center gap-2">
                  <Clock3 className="h-4 w-4 text-slate-400" />
                  <h3 className="text-sm font-semibold text-slate-900">Email history</h3>
                </div>
                {history.length === 0 ? (
                  <p className="mt-3 text-xs text-slate-400">No send attempts recorded.</p>
                ) : (
                  <div className="mt-3 space-y-2">
                    {history.map((item) => (
                      <div key={item.id} className="flex items-center justify-between gap-3 rounded-xl border border-slate-100 p-3">
                        <div className="min-w-0">
                          <p className="truncate text-xs font-semibold text-slate-700">{item.recipient_email}</p>
                          <p className="mt-1 truncate text-xs text-slate-400">{item.subject}</p>
                        </div>
                        <span className={`shrink-0 rounded-full px-2 py-1 text-[10px] font-semibold ${
                          item.status === 'Sent'
                            ? 'bg-emerald-50 text-emerald-700'
                            : item.status === 'Failed'
                              ? 'bg-rose-50 text-rose-700'
                              : 'bg-amber-50 text-amber-700'
                        }`}>
                          {item.status}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </>
          )}
        </section>
      </div>

      {showLeadManager && selectedCampaign && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/40 p-4 backdrop-blur-sm">
          <section role="dialog" aria-modal="true" aria-labelledby="campaign-leads-title" className="w-full max-w-xl rounded-2xl bg-white shadow-2xl">
            <div className="border-b border-slate-100 px-6 py-5">
              <h2 id="campaign-leads-title" className="text-lg font-semibold text-slate-900">Manage campaign leads</h2>
              <p className="mt-1 text-xs text-slate-400">Choose leads to associate with {selectedCampaign.name}.</p>
            </div>
            <div className="max-h-80 space-y-2 overflow-y-auto p-6">
              {associationLeadOptions.map((lead) => (
                <label key={lead.id} className="flex items-center gap-3 rounded-xl border border-slate-100 px-3 py-2.5 text-sm text-slate-700">
                  <input
                    type="checkbox"
                    checked={associationLeadIds.has(lead.id)}
                    onChange={() => setAssociationLeadIds((current) => {
                      const next = new Set(current)
                      if (next.has(lead.id)) next.delete(lead.id)
                      else next.add(lead.id)
                      return next
                    })}
                  />
                  <span>{lead.company_name}{lead.email ? ` · ${lead.email}` : ''}</span>
                </label>
              ))}
              {associationLeadOptions.length === 0 && (
                <p className="text-sm text-slate-500">No leads with email addresses are available.</p>
              )}
            </div>
            <div className="flex justify-end gap-3 border-t border-slate-100 px-6 py-5">
              <button type="button" disabled={working} onClick={() => setShowLeadManager(false)} className="rounded-xl border border-slate-200 px-4 py-2.5 text-sm font-semibold text-slate-600 disabled:opacity-50">Cancel</button>
              <button type="button" disabled={working} onClick={() => void saveLeadAssociations()} className="rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-50">Save leads</button>
            </div>
          </section>
        </div>
      )}

      {showCreate && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/40 p-4 backdrop-blur-sm">
          <form onSubmit={createCampaign} className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl bg-white shadow-2xl">
            <div className="flex items-center justify-between border-b border-slate-100 px-6 py-5">
              <div><h2 className="text-lg font-semibold text-slate-900">Create outreach campaign</h2><p className="mt-1 text-xs text-slate-400">Provide only factual product information.</p></div>
              <button type="button" onClick={() => setShowCreate(false)} className="rounded-lg p-2 text-slate-400 hover:bg-slate-100"><X className="h-5 w-5" /></button>
            </div>
            <div className="grid gap-4 p-6 sm:grid-cols-2">
              <label className="text-xs font-semibold text-slate-600 sm:col-span-2">Campaign name<input required value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} className="mt-1.5 w-full rounded-xl border border-slate-200 px-3 py-2.5 text-sm outline-none" /></label>
              <label className="text-xs font-semibold text-slate-600">Product name<input required value={form.product_name} onChange={(event) => setForm({ ...form, product_name: event.target.value })} className="mt-1.5 w-full rounded-xl border border-slate-200 px-3 py-2.5 text-sm outline-none" /></label>
              <label className="text-xs font-semibold text-slate-600">Target market<input value={form.target_market} onChange={(event) => setForm({ ...form, target_market: event.target.value })} className="mt-1.5 w-full rounded-xl border border-slate-200 px-3 py-2.5 text-sm outline-none" /></label>
              <label className="text-xs font-semibold text-slate-600 sm:col-span-2">Product description<textarea required minLength={10} rows={4} value={form.product_description} onChange={(event) => setForm({ ...form, product_description: event.target.value })} className="mt-1.5 w-full rounded-xl border border-slate-200 px-3 py-2.5 text-sm outline-none" /></label>
              <label className="text-xs font-semibold text-slate-600">Tone<select value={form.tone} onChange={(event) => setForm({ ...form, tone: event.target.value as CampaignTone })} className="mt-1.5 w-full rounded-xl border border-slate-200 px-3 py-2.5 text-sm outline-none">{tones.map((tone) => <option key={tone}>{tone}</option>)}</select></label>
              <label className="text-xs font-semibold text-slate-600">Additional instructions<input value={form.additional_instructions} onChange={(event) => setForm({ ...form, additional_instructions: event.target.value })} className="mt-1.5 w-full rounded-xl border border-slate-200 px-3 py-2.5 text-sm outline-none" /></label>
              <fieldset className="sm:col-span-2">
                <legend className="text-xs font-semibold text-slate-600">Associate leads with email addresses</legend>
                <div className="mt-2 max-h-44 space-y-2 overflow-y-auto rounded-xl border border-slate-200 p-3">
                  {availableLeads.map((lead) => (
                    <label key={lead.id} className="flex items-center gap-2 text-xs text-slate-600">
                      <input type="checkbox" checked={form.lead_ids.includes(lead.id)} onChange={(event) => setForm({ ...form, lead_ids: event.target.checked ? [...form.lead_ids, lead.id] : form.lead_ids.filter((id) => id !== lead.id) })} />
                      {lead.company_name} · {lead.email}
                    </label>
                  ))}
                  {availableLeads.length === 0 && <p className="text-xs text-slate-400">No leads with email addresses are available.</p>}
                </div>
              </fieldset>
            </div>
            <div className="flex justify-end gap-3 border-t border-slate-100 px-6 py-5">
              <button type="button" onClick={() => setShowCreate(false)} className="rounded-xl border border-slate-200 px-4 py-2.5 text-sm font-semibold text-slate-600">Cancel</button>
              <button type="submit" disabled={working} className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-50">{working && <LoaderCircle className="h-4 w-4 animate-spin" />}Create campaign</button>
            </div>
          </form>
        </div>
      )}

      {editingDraft && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/40 p-4 backdrop-blur-sm">
          <div className="w-full max-w-3xl rounded-2xl bg-white shadow-2xl">
            <div className="flex items-center justify-between border-b border-slate-100 px-6 py-5">
              <div><h2 className="text-lg font-semibold text-slate-900">Edit email draft</h2><p className="mt-1 text-xs text-slate-400">Saving changes revokes approval.</p></div>
              <button type="button" onClick={() => setEditingDraft(null)} className="rounded-lg p-2 text-slate-400 hover:bg-slate-100"><X className="h-5 w-5" /></button>
            </div>
            <div className="space-y-4 p-6">
              <label className="text-xs font-semibold text-slate-600">Subject<input required value={draftSubject} onChange={(event) => setDraftSubject(event.target.value)} className="mt-1.5 w-full rounded-xl border border-slate-200 px-3 py-2.5 text-sm outline-none" /></label>
              <label className="text-xs font-semibold text-slate-600">Email body<textarea required rows={14} value={draftBody} onChange={(event) => setDraftBody(event.target.value)} className="mt-1.5 w-full rounded-xl border border-slate-200 px-3 py-2.5 text-sm outline-none" /></label>
            </div>
            <div className="flex justify-end gap-3 border-t border-slate-100 px-6 py-5">
              <button type="button" onClick={() => setEditingDraft(null)} className="rounded-xl border border-slate-200 px-4 py-2.5 text-sm font-semibold text-slate-600">Cancel</button>
              <button type="button" disabled={working} onClick={() => void saveDraft()} className="rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-50">Save draft</button>
            </div>
          </div>
        </div>
      )}

      {sendPreview && (
        <div className="fixed inset-0 z-[60] flex items-center justify-center bg-slate-950/40 p-4 backdrop-blur-sm">
          <div className="w-full max-w-2xl rounded-2xl bg-white shadow-2xl">
            <div className="flex items-center justify-between border-b border-slate-100 px-6 py-5">
              <div>
                <h2 className="text-lg font-semibold text-slate-900">Confirm email send</h2>
                <p className="mt-1 text-xs text-slate-400">Review the recipient and content before sending.</p>
              </div>
              <button type="button" onClick={() => setSendPreview(null)} className="rounded-lg p-2 text-slate-400 hover:bg-slate-100"><X className="h-5 w-5" /></button>
            </div>
            <div className="space-y-4 p-6">
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                <p className="text-xs text-slate-400">To</p>
                <p className="mt-1 text-sm font-semibold text-slate-800">{sendPreview.recipient_email}</p>
              </div>
              <div>
                <p className="text-xs text-slate-400">Subject</p>
                <p className="mt-1 text-sm font-semibold text-slate-800">{sendPreview.subject}</p>
              </div>
              <p className="max-h-72 overflow-y-auto whitespace-pre-wrap rounded-xl border border-slate-200 p-4 text-sm leading-6 text-slate-600">{sendPreview.body}</p>
              <p className="text-xs text-amber-700">Gmail acceptance is recorded as Sent; delivery to the recipient is not guaranteed or claimed.</p>
            </div>
            <div className="flex justify-end gap-3 border-t border-slate-100 px-6 py-5">
              <button type="button" disabled={sending} onClick={() => setSendPreview(null)} className="rounded-xl border border-slate-200 px-4 py-2.5 text-sm font-semibold text-slate-600">Cancel</button>
              <button type="button" disabled={sending} onClick={() => void sendOne()} className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-50">
                {sending ? <LoaderCircle className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
                Confirm and send
              </button>
            </div>
          </div>
        </div>
      )}

      {bulkSendConfirm && (
        <div className="fixed inset-0 z-[60] flex items-center justify-center bg-slate-950/40 p-4 backdrop-blur-sm">
          <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-2xl">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600"><Send className="h-5 w-5" /></div>
            <h2 className="mt-4 text-lg font-semibold text-slate-900">Send {selectedSendIds.size} approved email(s)?</h2>
            <p className="mt-2 text-sm text-slate-500">Each message will be sent individually. Already sent or invalid drafts will be skipped and recorded.</p>
            {sending && <p className="mt-4 flex items-center gap-2 text-sm font-medium text-indigo-600"><LoaderCircle className="h-4 w-4 animate-spin" />Sending selected messages...</p>}
            <div className="mt-6 flex justify-end gap-3">
              <button type="button" disabled={sending} onClick={() => setBulkSendConfirm(false)} className="rounded-xl border border-slate-200 px-4 py-2.5 text-sm font-semibold text-slate-600">Cancel</button>
              <button type="button" disabled={sending} onClick={() => void sendSelected()} className="rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-50">Confirm bulk send</button>
            </div>
          </div>
        </div>
      )}

      <div className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-3 text-xs text-slate-500">
        <Archive className="h-4 w-4 text-slate-400" />
        Approved drafts are saved for review only. Email sending is not available in this phase.
        <Send className="ml-auto h-4 w-4 text-slate-300" />
      </div>
    </div>
  )
}
