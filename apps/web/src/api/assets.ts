import request from './request'
import type { AssetOut } from '@/types/asset'

export const assetApi = {
  list: () => request.get<AssetOut[]>('/assets'),
}
