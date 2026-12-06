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

/** 无限画布节点身上携带的数据（随 graph.toJSON 一起持久化） */
export type CanvasNodeKind = 'prompt' | 'generate' | 'note'
export type CanvasGenKind = 'image' | 'video' | 'image3d' | 'world'
export type CanvasNodeStatus = 'idle' | 'pending' | 'running' | 'succeeded' | 'failed'

export interface CanvasNodeData {
  nodeKind: CanvasNodeKind
  label?: string
  prompt?: string
  note?: string
  kind?: CanvasGenKind
  status?: CanvasNodeStatus
  progress?: number
  taskId?: string
  urls?: string[]
}
