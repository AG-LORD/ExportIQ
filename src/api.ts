const API_BASE_URL = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000/api'
export { API_BASE_URL }

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, options)
  const contentType = response.headers.get('content-type') ?? ''
  const responseText = await response.text()
  let body: unknown = null

  if (responseText.trim()) {
    if (contentType.includes('json')) {
      try {
        body = JSON.parse(responseText)
      } catch {
        if (response.ok) {
          throw new Error(`Backend returned invalid JSON for ${path}`)
        }
      }
    } else if (response.ok) {
      throw new Error(`Backend returned a non-JSON response for ${path}`)
    }
  }

  if (!response.ok) {
    const detail =
      typeof body === 'object' && body !== null && 'detail' in body &&
      typeof body.detail === 'string'
        ? body.detail
        : `Request failed with status ${response.status}`
    throw new Error(detail)
  }

  if (!responseText.trim()) {
    if (response.status === 204 || response.status === 205) return null as T
    throw new Error(`Backend returned an empty response for ${path}`)
  }

  if (!contentType.includes('json')) {
    throw new Error(`Backend returned a non-JSON response for ${path}`)
  }

  return body as T
}

export const api = {
  health: () => request<{ status: string; database: string }>('/health'),
  dashboard: {
    overview: () => request<import('./types/dashboard').DashboardOverview>('/dashboard/overview'),
    stats: () => request<import('./types/reports').DashboardStats>('/dashboard/stats'),
  },
  leads: {
    list: (params: object) => {
      const query = new URLSearchParams()
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined && value !== '') query.set(key, String(value))
      })
      return request<import('./types/lead').LeadListResponse>(`/leads?${query.toString()}`)
    },
    get: (id: number) => request<import('./types/lead').Lead>(`/leads/${id}`),
    update: (id: number, payload: import('./types/lead').LeadUpdatePayload) =>
      request<import('./types/lead').Lead>(`/leads/${id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      }),
    delete: (id: number) =>
      request<null>(`/leads/${id}`, {
        method: 'DELETE',
      }),
    sources: () => request<import('./types/lead').LeadSource[]>('/leads/sources'),
    validateEmail: (id: number) =>
      request<import('./types/lead').EmailValidationResult>(`/leads/${id}/validate-email`, {
        method: 'POST',
      }),
    bulkStatus: (lead_ids: number[], lead_status: string) =>
      request<{ updated: number; deleted: number; failed: number }>('/leads/bulk/status', {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ lead_ids, lead_status }),
      }),
    bulkDelete: (lead_ids: number[]) =>
      request<{ updated: number; deleted: number; failed: number }>('/leads/bulk', {
        method: 'DELETE',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ lead_ids }),
      }),
    exportUrl: (params: object) => {
      const query = new URLSearchParams()
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined && value !== '') query.set(key, String(value))
      })
      return `${API_BASE_URL}/leads/export?${query.toString()}`
    },
  },
  classifications: {
    list: (params: Record<string, string | number | undefined>) => {
      const query = new URLSearchParams()
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined && value !== '') query.set(key, String(value))
      })
      return request<import('./types/classification').ClassificationListResponse>(
        `/classifications?${query.toString()}`,
      )
    },
    classifyLead: (leadId: number, forceReclassify = false) =>
      request<import('./types/classification').Classification>(
        `/classifications/leads/${leadId}?force_reclassify=${forceReclassify}`,
        { method: 'POST' },
      ),
    classifyBulk: (lead_ids: number[], force_reclassify = false) =>
      request<import('./types/classification').ClassificationBulkResult>('/classifications/bulk', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ lead_ids, force_reclassify }),
      }),
  },
  campaigns: {
    list: (params: object) => {
      const query = new URLSearchParams()
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined && value !== '') query.set(key, String(value))
      })
      return request<import('./types/outreach').CampaignListResponse>(
        `/campaigns?${query.toString()}`,
      )
    },
    get: (id: number) =>
      request<import('./types/outreach').Campaign>(`/campaigns/${id}`),
    create: (payload: {
      name: string
      product_name: string
      product_description: string
      target_market?: string
      tone: string
      additional_instructions?: string
      lead_ids: number[]
    }) =>
      request<import('./types/outreach').Campaign>('/campaigns', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      }),
    update: (id: number, payload: object) =>
      request<import('./types/outreach').Campaign>(`/campaigns/${id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      }),
    delete: (id: number) =>
      request<null>(`/campaigns/${id}`, { method: 'DELETE' }),
    drafts: (campaignId: number, params: object) => {
      const query = new URLSearchParams()
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined && value !== '') query.set(key, String(value))
      })
      return request<import('./types/outreach').DraftListResponse>(
        `/campaigns/${campaignId}/drafts?${query.toString()}`,
      )
    },
    generateDraft: (campaignId: number, leadId: number, regenerate = false) =>
      request<import('./types/outreach').EmailDraft>(`/campaigns/${campaignId}/drafts`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ lead_id: leadId, regenerate }),
      }),
    generateBulk: (campaignId: number, leadIds: number[], regenerate = false) =>
      request<import('./types/outreach').DraftBulkResult>(
        `/campaigns/${campaignId}/drafts/bulk`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ lead_ids: leadIds, regenerate }),
        },
      ),
    updateDraft: (draftId: number, subject: string, body: string) =>
      request<import('./types/outreach').EmailDraft>(`/campaigns/drafts/${draftId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ subject, body }),
      }),
    regenerateDraft: (draftId: number) =>
      request<import('./types/outreach').EmailDraft>(
        `/campaigns/drafts/${draftId}/regenerate`,
        { method: 'POST' },
      ),
    approveDraft: (draftId: number) =>
      request<import('./types/outreach').EmailDraft>(
        `/campaigns/drafts/${draftId}/approve`,
        { method: 'POST' },
      ),
    revokeDraft: (draftId: number) =>
      request<import('./types/outreach').EmailDraft>(
        `/campaigns/drafts/${draftId}/revoke`,
        { method: 'POST' },
      ),
    previewDraft: (campaignId: number, draftId: number) =>
      request<import('./types/outreach').SendPreview>(
        `/campaigns/${campaignId}/drafts/${draftId}/preview`,
      ),
    sendDraft: (campaignId: number, draftId: number) =>
      request<import('./types/outreach').SendResult>(
        `/campaigns/${campaignId}/drafts/${draftId}/send`,
        { method: 'POST' },
      ),
    sendBulk: (campaignId: number, draftIds: number[]) =>
      request<import('./types/outreach').SendBulkResult>(
        `/campaigns/${campaignId}/drafts/send/bulk`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ draft_ids: draftIds }),
        },
      ),
    history: (params: Record<string, string | number | undefined>) => {
      const query = new URLSearchParams()
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined && value !== '') query.set(key, String(value))
      })
      return request<import('./types/outreach').EmailHistoryItem[]>(
        `/campaigns/email-history?${query.toString()}`,
      )
    },
  },
  gmail: {
    status: () =>
      request<import('./types/outreach').GmailConnectionStatus>('/gmail/status'),
    startOAuth: () =>
      request<{ authorization_url: string }>('/gmail/oauth/start', { method: 'POST' }),
    disconnect: () =>
      request<{ connected: boolean }>('/gmail', { method: 'DELETE' }),
  },
  discovery: {
    search: (payload: {
      keyword: string
      country: string
      state?: string
      city?: string
      category?: string
      page_size: number
      page_token?: string
    }) =>
      request<import('./types/discovery').DiscoverySearchResponse>('/discovery/search', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      }),
    saveLead: (payload: import('./types/discovery').DiscoveryLeadCreate) =>
      request<import('./types/discovery').DiscoverySaveResult>('/discovery/leads', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      }),
    saveBulk: (items: import('./types/discovery').DiscoveryLeadCreate[]) =>
      request<import('./types/discovery').DiscoveryBulkResult>('/discovery/leads/bulk', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ items }),
      }),
    importCsv: (file: File) => {
      const formData = new FormData()
      formData.append('file', file)
      return request<import('./types/discovery').CsvImportResult>('/discovery/import-csv', {
        method: 'POST',
        body: formData,
      })
    },
  },
}
