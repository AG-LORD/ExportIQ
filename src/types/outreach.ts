export type CampaignStatus = 'Draft' | 'Ready for Review' | 'Approved' | 'Archived'
export type CampaignTone = 'Professional' | 'Friendly' | 'Formal'
export type DraftStatus = 'draft' | 'approved'

export interface OutreachLead {
  id: number
  company_name: string
  contact_person?: string
  email?: string
  country: string
  state?: string
  city?: string
  business_category?: string
}

export interface Campaign {
  id: number
  name: string
  subject: string
  body: string
  status: CampaignStatus
  product_name: string
  product_description: string
  target_market?: string
  tone: CampaignTone
  additional_instructions?: string
  leads: OutreachLead[]
  created_at: string
  updated_at: string
}

export interface CampaignListResponse {
  items: Campaign[]
  total: number
  page: number
  page_size: number
}

export interface EmailDraft {
  id: number
  campaign_id: number
  lead_id: number
  subject: string
  body: string
  status: DraftStatus
  approved_at?: string
  model_name?: string
  generation_instructions?: string
  lead: OutreachLead
  created_at: string
  updated_at: string
}

export interface DraftListResponse {
  items: EmailDraft[]
  total: number
  page: number
  page_size: number
}

export interface DraftBulkResult {
  generated: number
  reused: number
  failed: number
  items: Array<{
    lead_id: number
    status: 'generated' | 'reused' | 'failed'
    message?: string
  }>
}

export interface GmailConnectionStatus {
  connected: boolean
  account_email?: string
  scopes: string[]
  access_token_expiry?: string
}

export interface SendPreview {
  draft_id: number
  campaign_id: number
  recipient_email: string
  subject: string
  body: string
}

export interface SendResult {
  id: number
  draft_id?: number
  recipient_email: string
  subject: string
  status: 'Pending' | 'Sent' | 'Failed' | 'Delivery status unknown'
  gmail_message_id?: string
  error_detail?: string
  sent_at?: string
}

export interface SendBulkResult {
  sent: number
  failed: number
  skipped: number
  delivery_unknown: number
  items: Array<{
    draft_id: number
    status: string
    gmail_message_id?: string
    error_detail?: string
  }>
}

export interface EmailHistoryItem {
  id: number
  lead_id: number | null
  campaign_id: number | null
  draft_id: number | null
  recipient_email: string
  company_name: string
  subject: string
  status: 'Pending' | 'Sent' | 'Failed' | 'Delivery status unknown'
  gmail_message_id: string | null
  error_detail: string | null
  sent_at: string | null
  created_at: string
}
