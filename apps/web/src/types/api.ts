export interface APIResponse<T> {
  code: number
  message: string
  data: T | null
}

export interface User {
  id: number
  email: string
  username: string
  credits: number
  is_active: boolean
  is_superuser: boolean
  invite_code?: string | null
  created_at: string
}

export interface Token {
  access_token: string
  token_type: string
}

export type TaskStatus = 'pending' | 'running' | 'succeeded' | 'failed'

export interface GenerationTask {
  task_id: string
  kind: string
  status: TaskStatus
  progress: number
  result: Record<string, unknown> | null
  error: string | null
  created_at: string
}

export interface GenerationPayload {
  kind: 'image' | 'video' | 'image3d' | 'agent' | 'world'
  prompt: string
  params?: Record<string, unknown>
  model?: string | null
}
