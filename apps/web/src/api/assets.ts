import request from './request'
import type { AssetOut } from '@/types/asset'

export interface AssetQuery {
  kind?: string
  scope?: 'mine' | 'public' | 'all'
  keyword?: string
  limit?: number
}

export const assetApi = {
  list: (params: AssetQuery = {}) => request.get<AssetOut[]>('/assets', { params }),
  update: (id: number, data: { name?: string; is_public?: boolean; tags?: string[] }) =>
    request.patch<AssetOut>(`/assets/${id}`, data),
  remove: (id: number) => request.delete<{ deleted: number }>(`/assets/${id}`),
  batch: (ids: number[], action: 'public' | 'private' | 'delete') =>
    request.post<{ affected: number }>('/assets/batch', { ids, action }),
}
