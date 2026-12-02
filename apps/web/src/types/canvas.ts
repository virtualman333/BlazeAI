export interface CanvasSummary {
  id: number
  name: string
  thumbnail: string | null
  updated_at: string
}

export interface CanvasOut extends CanvasSummary {
  graph: { cells: unknown[] }
  created_at: string
}

export interface CanvasSave {
  name: string
  graph: { cells: unknown[] }
  thumbnail?: string | null
}

export type NodeKind = 'prompt' | 'generate' | 'result'

export interface PromptNodeData {
  label: string
  prompt: string
}

export interface GenerateNodeData {
  label: string
  kind: 'image' | 'video'
  taskId?: string
  status?: string
  progress?: number
}

export interface ResultNodeData {
  label: string
  url?: string
}
