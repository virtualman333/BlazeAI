export interface SceneObject {
  id: string
  name: string
  description: string
  source: 'asset' | 'generated' | 'input_model'
  asset_id: number | null
  url: string | null
  position: number[]
  rotation: number[]
  scale: number[]
}

export interface SceneGraph {
  description: string
  environment: string
  objects: SceneObject[]
}

export interface AgentScene {
  id: string
  name: string
  prompt: string
  status: 'pending' | 'running' | 'succeeded' | 'failed'
  progress: number
  input_images: string[]
  input_models: string[]
  llm_config_id: number | null
  graph: SceneGraph
  error: string | null
  cost_credits: number
  created_at: string
  updated_at: string
}

export interface AvailableAsset {
  id: number
  name: string
  url: string
  mime_type: string | null
  meta: Record<string, unknown>
  is_public?: boolean
  tags?: string[]
}

export interface LLMConfig {
  id: number
  name: string
  base_url: string
  model: string
  enabled: boolean
  created_at: string
}

export interface SceneCreatePayload {
  prompt: string
  name?: string
  input_images: string[]
  input_models: string[]
  llm_config_id?: number | null
}
