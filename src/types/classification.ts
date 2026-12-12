export type BuyerType = 'Business buyer' | 'Individual buyer'
export type BusinessCategory =
  | 'Importer'
  | 'Wholesaler'
  | 'Retailer'
  | 'Distributor'
  | 'Wellness store'
  | 'Home decor store'
  | 'Other'
  | 'Not applicable'
export type ProductRelevance = 'High' | 'Medium' | 'Low' | 'Unknown'

export interface Classification {
  id: number
  lead_id: number
  buyer_type: BuyerType
  business_category: BusinessCategory
  product_relevance: ProductRelevance
  confidence_score: number
  explanation: string
  model_name?: string
  created_at: string
  updated_at: string
}

export interface ClassificationListResponse {
  items: Classification[]
  total: number
  page: number
  page_size: number
}

export interface ClassificationBulkResult {
  classified: number
  reused: number
  failed: number
  items: Array<{
    lead_id: number
    status: 'classified' | 'reused' | 'failed'
    message?: string
    classification?: Classification
  }>
}
