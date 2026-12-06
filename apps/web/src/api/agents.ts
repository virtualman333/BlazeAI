import request from './request'
import type {
  AgentScene,
  AvailableAsset,
  LLMConfig,
  SceneCreatePayload,
} from '@/types/agent'

export interface AgentLLMModel {
  model: string
  label: string
  upstream: string | null
  description: string | null
}

export interface AgentPlanStep {
  kind: 'image' | 'video' | 'image3d' | 'world'
  title: string
  prompt: string
  use_previous: boolean
  model?: string | null
  params?: Record<string, unknown>
}

export interface AgentPlan {
  summary: string
  steps: AgentPlanStep[]
  used_llm: boolean
  note: string
}

export interface AgentRunStep extends AgentPlanStep {
  id: number
  index: number
  status: string
  progress: number
  task_id: string | null
  result: { urls?: string[]; model?: string }
  error: string | null
  cost_credits: number
}

export interface AgentRun {
  id: string
  goal: string
  llm_model: string | null
  summary: string
  status: string
  progress: number
  message: string
  error: string | null
  cost_credits: number
  created_at: string
  steps: AgentRunStep[]
}

export const agentsApi = {
  createScene: (payload: SceneCreatePayload) =>
    request.post<AgentScene>('/agents/scenes', payload),
  listScenes: () => request.get<AgentScene[]>('/agents/scenes'),
  getScene: (id: string) => request.get<AgentScene>(`/agents/scenes/${id}`),
  deleteScene: (id: string) => request.delete<{ deleted: boolean }>(`/agents/scenes/${id}`),
  assets: () => request.get<AvailableAsset[]>('/agents/assets'),
  llmConfigs: () => request.get<LLMConfig[]>('/agents/llm-configs'),
  upsertLLMConfig: (payload: {
    name: string
    base_url: string
    api_key?: string | null
    model: string
    enabled: boolean
  }) => request.post<LLMConfig>('/agents/llm-configs', payload),
  // ---- 多能力 Agent（目标 → 步骤 → 产出）----
  llmModels: () => request.get<AgentLLMModel[]>('/agents/llm-models'),
  plan: (payload: { goal: string; llm_model?: string | null; capabilities?: string[] }) =>
    request.post<AgentPlan>('/agents/plan', payload),
  createRun: (payload: {
    goal: string
    llm_model?: string | null
    summary?: string
    steps?: AgentPlanStep[]
  }) => request.post<AgentRun>('/agents/runs', payload),
  listRuns: () => request.get<AgentRun[]>('/agents/runs'),
  getRun: (id: string) => request.get<AgentRun>(`/agents/runs/${id}`),
  streamUrl: (sceneId: string) => {
    const token = localStorage.getItem('blazeai_token') ?? ''
    const query = token ? `?token=${encodeURIComponent(token)}` : ''
    return `${import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1'}/agents/scenes/${sceneId}/stream${query}`
  },
}
