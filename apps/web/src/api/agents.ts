import request from './request'
import type {
  AgentScene,
  AvailableAsset,
  LLMConfig,
  SceneCreatePayload,
} from '@/types/agent'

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
  streamUrl: (sceneId: string) => {
    const token = localStorage.getItem('blazeai_token') ?? ''
    const query = token ? `?token=${encodeURIComponent(token)}` : ''
    return `${import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1'}/agents/scenes/${sceneId}/stream${query}`
  },
}
