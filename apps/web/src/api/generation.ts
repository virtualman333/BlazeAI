import request from './request'
import type { GenerationPayload, GenerationTask } from '@/types/api'

export const generationApi = {
  list: () => request.get<GenerationTask[]>('/generation'),
  create: (payload: GenerationPayload) =>
    request.post<GenerationTask>('/generation', payload),
  get: (taskId: string) =>
    request.get<GenerationTask>(`/generation/${taskId}`),
  streamUrl: (taskId: string) =>
    `${import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1'}/generation/${taskId}/stream`,
}
