export type FieldType = 'textarea' | 'text' | 'select' | 'number' | 'slider' | 'switch'

export interface SelectOption {
  label: string
  value: string | number
}

export interface FormField {
  key: string
  label: string
  type: FieldType
  required?: boolean
  placeholder?: string
  help?: string
  options?: SelectOption[]
  min?: number
  max?: number
  step?: number
  default?: string | number | boolean
}

export interface ModelSpec {
  id: string
  label: string
  provider: string
  kind: string
  description: string
  fields: FormField[]
}

/** 后端 /models 返回项：模型库（source=catalog）或网关回退（source=registry）。 */
export interface ModelInfo {
  provider: string
  model: string
  capabilities: string[]
  kind?: string
  label?: string
  description?: string
  credits_per_call?: number | null
  tags?: string[]
  form_schema?: FormField[]
  cover_url?: string | null
  available?: boolean
  source?: 'catalog' | 'registry'
}

/** 前端展示用的模型选项。 */
export interface ModelOption {
  id: string
  label: string
  provider: string
  kind: string
  description: string
  credits: number | null
  tags: string[]
  available: boolean
  source: 'catalog' | 'registry'
  formSchema?: FormField[]
}

/** 管理端模型库条目。 */
export interface CatalogModel {
  id: number
  model_key: string
  display_name: string
  provider_type: string
  upstream_name: string | null
  kind: string
  capabilities: string[]
  credits_per_call: number
  description: string | null
  cover_url: string | null
  tags: string[]
  form_schema: FormField[]
  published: boolean
  sort_order: number
  created_at: string
  updated_at: string
}

export interface DiscoveredModel {
  provider: string
  model: string
  capabilities: string[]
  enabled: boolean
  in_catalog: boolean
  catalog_id: number | null
}
