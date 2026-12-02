export interface AssetOut {
  id: number
  task_id: string
  kind: string
  name: string
  url: string
  mime_type: string | null
  meta: Record<string, unknown>
  created_at: string
}
