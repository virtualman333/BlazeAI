import request from './request'
import type { AssetOut, AssetPage } from '@/types/asset'
import type { User } from '@/types/api'
import type { CatalogModel, DiscoveredModel, FormField } from '@/types/model'

export interface UpstreamConfig {
  name: string
  provider_type: string
  base_url: string | null
  capabilities: string[]
  models: string[]
  priority: number
  enabled: boolean
}

export interface UpstreamPayload {
  name: string
  provider_type: string
  base_url?: string | null
  api_key?: string | null
  capabilities: string[]
  models: string[]
  priority: number
  enabled: boolean
}

export interface GatewayCall {
  task_id: string
  provider: string
  model: string | null
  capability: string
  status: string
  latency_ms: number
  cost_credits: number
  error: string | null
  created_at: string
}

export interface AdminStats {
  users: { total: number; active: number }
  tasks: { total: number; succeeded: number; failed: number; running: number }
  assets: { total: number; public: number; by_kind: Record<string, number> }
  catalog: { total: number; published: number }
  upstreams: { total: number; enabled: number }
  calls: {
    total: number
    failed: number
    success_rate: number | null
    avg_latency_ms: number
  }
  credits: { consumed: number }
}

export interface CatalogPayload {
  model_key: string
  display_name: string
  provider_type: string
  upstream_name?: string | null
  kind: string
  capabilities?: string[] | null
  credits_per_call: number
  description?: string | null
  cover_url?: string | null
  tags?: string[]
  form_schema?: FormField[]
  published?: boolean
  sort_order?: number
}

export interface AssetQuery {
  kind?: string
  scope?: 'all' | 'public' | 'private'
  user_id?: number
  keyword?: string
  page?: number
  page_size?: number
}

export const adminApi = {
  stats: () => request.get<AdminStats>('/admin/stats'),

  // 模型库
  catalog: (params: { kind?: string; published?: boolean; keyword?: string } = {}) =>
    request.get<CatalogModel[]>('/admin/catalog', { params }),
  discover: () => request.get<DiscoveredModel[]>('/admin/catalog/discover'),
  upsertCatalog: (payload: CatalogPayload) =>
    request.post<CatalogModel>('/admin/catalog', payload),
  importCatalog: (items: { provider: string; model: string; kind?: string }[]) =>
    request.post<CatalogModel[]>('/admin/catalog/import', { items }),
  patchCatalog: (id: number, payload: Partial<CatalogPayload>) =>
    request.patch<CatalogModel>(`/admin/catalog/${id}`, payload),
  publishCatalog: (id: number, published: boolean) =>
    request.post<CatalogModel>(`/admin/catalog/${id}/publish`, { published }),
  deleteCatalog: (id: number) => request.delete<{ deleted: number }>(`/admin/catalog/${id}`),

  // 资产库
  assets: (params: AssetQuery = {}) =>
    request.get<AssetPage>('/admin/assets', { params }),
  patchAsset: (id: number, payload: { name?: string; is_public?: boolean; tags?: string[] }) =>
    request.patch<AssetOut>(`/admin/assets/${id}`, payload),
  batchPublic: (ids: number[], isPublic: boolean) =>
    request.post<{ updated: number; is_public: boolean }>('/admin/assets/batch-public', {
      ids,
      is_public: isPublic,
    }),
  deleteAsset: (id: number) => request.delete<{ deleted: number }>(`/admin/assets/${id}`),

  // 上游
  upstreams: () => request.get<UpstreamConfig[]>('/admin/upstreams'),
  upsertUpstream: (payload: UpstreamPayload) =>
    request.post<UpstreamConfig>('/admin/upstreams', payload),
  deleteUpstream: (name: string) =>
    request.delete<{ deleted: string }>(`/admin/upstreams/${encodeURIComponent(name)}`),

  // 调用日志
  calls: () => request.get<GatewayCall[]>('/admin/calls'),

  // 用户
  users: (keyword?: string) =>
    request.get<User[]>('/admin/users', { params: keyword ? { keyword } : undefined }),
  patchUser: (id: number, payload: { is_active?: boolean; is_superuser?: boolean }) =>
    request.patch<User>(`/admin/users/${id}`, payload),
  adjustCredits: (id: number, amount: number, description?: string) =>
    request.post<User>(`/admin/users/${id}/credits`, { amount, description }),
}
