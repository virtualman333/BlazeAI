export interface AssetOut {
  id: number
  user_id: number
  task_id: string
  kind: string
  name: string
  url: string
  mime_type: string | null
  meta: Record<string, unknown>
  is_public: boolean
  tags: string[]
  created_at: string
}

export interface AssetPage {
  items: AssetOut[]
  total: number
  page: number
  page_size: number
}
