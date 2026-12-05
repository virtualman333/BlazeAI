export interface WorldPose {
  position: [number, number, number]
  quaternion: [number, number, number, number]
  fov: number
}

export interface WorldView {
  id: string
  label: string
  kind: 'input' | 'generated'
  pose: WorldPose
  image_url: string | null
  enabled: boolean
  points: number
}

export interface WorldKeyframe {
  id: string
  label: string
  pose: WorldPose
  status: 'pending' | 'rendered'
  view_id?: string | null
}

export interface WorldProject {
  id: number
  name: string
  prompt: string
  status: string
  scene_id: string
  scene_url: string | null
  preview_url: string | null
  mesh_url: string | null
  revision: number
  quality: string
  views: WorldView[]
  keyframes: WorldKeyframe[]
  credits_spent: number
  created_at: string
  updated_at: string
}

export interface WorldProjectSummary {
  id: number
  name: string
  prompt: string
  preview_url: string | null
  revision: number
  quality: string
  view_count: number
  credits_spent: number
  updated_at: string
}

export interface WorldAction {
  project: WorldProject
  credits: number
  added_views: number
  asset_url: string | null
}

export interface WorldPricingItem {
  key: string
  label: string
  credits: number
  note: string
}

export interface WorldPricing {
  items: WorldPricingItem[]
  credits: number
}

/** 内置示例模型：atlasWeb 真实重建资产，免费，点开直接进入完整链路。 */
export interface WorldDemo {
  key: string
  name: string
  prompt: string
  quality: string
  tags: string[]
  preview_url: string | null
  format: string
  source: string
  points: number
  view_count: number
  free: boolean
}
