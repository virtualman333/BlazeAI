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
  kind: 'image' | 'video'
  description: string
  fields: FormField[]
}

export interface ModelInfo {
  provider: string
  model: string
  capabilities: string[]
}
