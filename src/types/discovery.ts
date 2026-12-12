export interface DiscoveredBusiness {
  place_id: string
  name: string
  address?: string
  phone?: string
  website?: string
  rating?: number
  category?: string
  source: string
}

export interface DiscoverySearchResponse {
  items: DiscoveredBusiness[]
  next_page_token?: string
  query: string
}

export interface DiscoveryLeadCreate {
  place_id: string
  name: string
  address?: string
  phone?: string
  website?: string
  rating?: number
  category?: string
  country: string
  state?: string
  city?: string
  query: string
}

export interface DiscoverySaveResult {
  lead?: {
    id: number
  }
  place_id?: string | null
  status: 'created' | 'duplicate' | 'failed'
  message: string
}

export interface DiscoveryBulkResult {
  created: number
  duplicates: number
  failed: number
  items: DiscoverySaveResult[]
}

export interface CsvImportResult {
  created: number
  duplicates: number
  failed: number
  errors: string[]
}
