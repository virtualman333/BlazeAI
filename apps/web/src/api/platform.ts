import request from './request'
import type {
  AdminUsage,
  ApiKeyCreated,
  ApiKeyItem,
  ApiKeyPayload,
  BalanceRunway,
  BillingSummary,
  CallLogPage,
  CardItem,
  CardPage,
  InviteInfo,
  Plan,
  RechargeOrder,
  Ticket,
  TicketPage,
  UsageSummary,
} from '@/types/platform'

export const keysApi = {
  list: () => request.get<ApiKeyItem[]>('/keys'),
  create: (payload: ApiKeyPayload) => request.post<ApiKeyCreated>('/keys', payload),
  update: (id: number, payload: Partial<ApiKeyPayload> & { is_active?: boolean }) =>
    request.patch<ApiKeyItem>(`/keys/${id}`, payload),
  rotate: (id: number) => request.post<ApiKeyCreated>(`/keys/${id}/rotate`),
  remove: (id: number) => request.delete<{ id: number }>(`/keys/${id}`),
}

export const usageApi = {
  logs: (params: { page?: number; page_size?: number; model?: string; status?: string }) =>
    request.get<CallLogPage>('/usage/logs', { params }),
  summary: (days = 7) => request.get<UsageSummary>('/usage/summary', { params: { days } }),
  runway: (days = 7) => request.get<BalanceRunway>('/usage/runway', { params: { days } }),
}

export const walletApi = {
  balance: () => request.get<{ credits: number; username: string }>('/billing/balance'),
  summary: () => request.get<BillingSummary>('/billing/summary'),
  plans: () => request.get<Plan[]>('/billing/plans'),
  orders: () => request.get<RechargeOrder[]>('/billing/orders'),
  createOrder: (planId: number) => request.post<RechargeOrder>('/billing/orders', { plan_id: planId }),
  pay: (orderNo: string) => request.post<RechargeOrder>(`/billing/orders/${orderNo}/pay`),
  checkout: (orderNo: string) =>
    request.post<{
      provider: string
      order_no: string
      checkout_url: string
      qr_text: string | null
      credits: number
      amount_cents: number
    }>(`/billing/orders/${orderNo}/checkout`),
  redeem: (code: string) =>
    request.post<{ credits: number; balance: number }>('/billing/cards/redeem', { code }),
}

export const ticketApi = {
  categories: () => request.get<{ code: string; name: string }[]>('/tickets/categories'),
  list: (page = 1, pageSize = 20) =>
    request.get<TicketPage>('/tickets', { params: { page, page_size: pageSize } }),
  create: (payload: {
    title: string
    content: string
    category: string
    priority: string
    attachments?: string[]
  }) => request.post<Ticket>('/tickets', payload),
  detail: (id: number) => request.get<Ticket>(`/tickets/${id}`),
  reply: (id: number, content: string, attachments: string[] = []) =>
    request.post<Ticket>(`/tickets/${id}/replies`, { content, attachments }),
  upload: (file: File) => {
    const form = new FormData()
    form.append('file', file)
    return request.post<{ url: string }>('/tickets/attachments', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
}

export const inviteApi = {
  get: () => request.get<InviteInfo>('/invite'),
}

export const adminOpsApi = {
  cards: (params: { page?: number; page_size?: number; status?: string; batch_no?: string; keyword?: string }) =>
    request.get<CardPage>('/admin/cards', { params }),
  generateCards: (payload: { credits: number; count: number; batch_no?: string; remark?: string }) =>
    request.post<{ batch_no: string; count: number; codes: string[] }>('/admin/cards', payload),
  disableCard: (id: number) => request.delete<{ id: number }>(`/admin/cards/${id}`),
  plans: () => request.get<Plan[]>('/admin/plans'),
  createPlan: (payload: Omit<Plan, 'id'>) => request.post<Plan>('/admin/plans', payload),
  updatePlan: (id: number, payload: Omit<Plan, 'id'>) => request.patch<Plan>(`/admin/plans/${id}`, payload),
  deletePlan: (id: number) => request.delete<{ id: number }>(`/admin/plans/${id}`),
  tickets: (params: { page?: number; page_size?: number; status?: string; keyword?: string }) =>
    request.get<TicketPage>('/admin/tickets', { params }),
  ticket: (id: number) => request.get<Ticket>(`/admin/tickets/${id}`),
  patchTicket: (id: number, payload: { status?: string; priority?: string }) =>
    request.patch<Ticket>(`/admin/tickets/${id}`, payload),
  replyTicket: (id: number, content: string) =>
    request.post<Ticket>(`/admin/tickets/${id}/replies`, { content }),
  apiKeys: (params: { page?: number; page_size?: number; keyword?: string }) =>
    request.get<{ items: ApiKeyItem[]; total: number; page: number; page_size: number }>(
      '/admin/api-keys',
      { params },
    ),
  usage: (days = 7) => request.get<AdminUsage>('/admin/usage', { params: { days } }),
}

export type { CardItem }
