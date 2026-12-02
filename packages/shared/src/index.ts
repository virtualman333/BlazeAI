export type TaskKind = 'image' | 'video' | 'image3d' | 'agent' | 'world'

export type TaskStatus = 'pending' | 'running' | 'succeeded' | 'failed'

export interface APIResponse<T> {
  code: number
  message: string
  data: T | null
}

export interface GenerationTaskDTO {
  task_id: string
  kind: TaskKind
  status: TaskStatus
  progress: number
  result: Record<string, unknown> | null
  error: string | null
  created_at: string
}
