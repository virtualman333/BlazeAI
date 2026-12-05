import { request } from '@/api/request'
import type {
  WorldAction,
  WorldDemo,
  WorldPose,
  WorldPricing,
  WorldProject,
  WorldProjectSummary,
  WorldKeyframe,
  WorldView,
} from '@/types/world'

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1'

/** 后端返回的是相对 API 源的路径（/api/v1/static/...），按当前环境拼绝对地址。 */
export function assetUrl(path?: string | null): string {
  if (!path) return ''
  if (/^https?:\/\//.test(path)) return path
  return API_BASE.replace(/\/api\/v1\/?$/, '') + path
}

export const worldApi = {
  pricing: () => request.get<WorldPricing>('/world/pricing'),
  demos: () => request.get<WorldDemo[]>('/world/demos'),
  createDemo: (key: string) => request.post<WorldAction>(`/world/demos/${key}/projects`, {}),
  list: () => request.get<WorldProjectSummary[]>('/world/projects'),
  create: (payload: { prompt: string; name?: string; quality?: 'draft' | 'refined' }) =>
    request.post<WorldAction>('/world/projects', payload),
  get: (id: number) => request.get<WorldProject>(`/world/projects/${id}`),
  saveState: (id: number, payload: { views?: WorldView[]; keyframes?: WorldKeyframe[] }) =>
    request.patch<WorldProject>(`/world/projects/${id}`, payload),
  remove: (id: number) => request.delete<{ deleted: number }>(`/world/projects/${id}`),
  render: (id: number, target_cameras: WorldPose[]) =>
    request.post<WorldAction>(`/world/projects/${id}/render`, { target_cameras, return_depth: true }),
  splats: (id: number, quality: 'draft' | 'refined', frame_ids: string[] = []) =>
    request.post<WorldAction>(`/world/projects/${id}/splats`, { quality, frame_ids }),
  mesh: (id: number, target_faces = 500000) =>
    request.post<WorldAction>(`/world/projects/${id}/mesh`, { target_faces }),
}
