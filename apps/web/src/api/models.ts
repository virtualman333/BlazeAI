import request from './request'
import type { ModelInfo } from '@/types/model'

export const modelsApi = {
  list: () => request.get<ModelInfo[]>('/models'),
}
