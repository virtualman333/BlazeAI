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
}
