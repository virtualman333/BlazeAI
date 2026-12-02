import request from './request'
import type { CanvasOut, CanvasSave, CanvasSummary } from '@/types/canvas'

export const canvasApi = {
  list: () => request.get<CanvasSummary[]>('/canvas'),
  get: (id: number) => request.get<CanvasOut>(`/canvas/${id}`),
  create: (data: CanvasSave) => request.post<CanvasOut>('/canvas', data),
  save: (id: number, data: CanvasSave) => request.put<CanvasOut>(`/canvas/${id}`, data),
  remove: (id: number) => request.delete<{ deleted: number }>(`/canvas/${id}`),
}
