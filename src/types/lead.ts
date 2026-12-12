export type LeadStatus = 'new' | 'qualified' | 'contacted' | 'interested' | 'not_interested'
export type EmailValidationStatus = 'unverified' | 'valid' | 'invalid'
export type BuyerType = 'Business' | 'Individual'

export interface LeadSource {
  id: number
  name: string
}

export interface Lead {
  id: number
  company_name: string
  contact_person?: string
  email?: string
  normalized_email?: string
  phone?: string
  website?: string
  address?: string
  country: string
  state?: string
  city?: string
  buyer_type: BuyerType
  business_category?: string
  source?: LeadSource & { description?: string; created_at: string }
  email_validation_status: EmailValidationStatus
  lead_status: LeadStatus
  is_active: boolean
  google_place_id?: string
  google_rating?: number
  discovery_query?: string
  discovered_at?: string
  identity_key?: string
  classification?: import('./classification').Classification
  created_at: string
  updated_at: string
}

export interface LeadUpdatePayload {
  company_name?: string
  contact_person?: string
  email?: string
  phone?: string
  website?: string
  address?: string
  country?: string
  state?: string
  city?: string
  buyer_type?: BuyerType
  business_category?: string
  source_id?: number
  lead_status?: LeadStatus
}

export interface LeadListResponse {
  items: Lead[]
  total: number
  page: number
  page_size: number
}

export interface LeadFilters {
  search: string
  country: string
  city: string
  buyer_type: string
  business_category: string
  source_id: string
  validation_status: string
  lead_status: string
  classification_status: string
  classification_category: string
  classification_relevance: string
}

export interface EmailValidationResult {
  email?: string
  status: EmailValidationStatus
  syntax_valid: boolean
  domain_has_mx?: boolean
  message: string
}
