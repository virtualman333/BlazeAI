import request from './request'
import type { Token, User } from '@/types/api'

export const authApi = {
  register: (data: { email: string; username: string; password: string; invite_code?: string }) =>
    request.post<User>('/auth/register', data),
  login: (data: { email: string; password: string }) =>
    request.post<Token>('/auth/login', data),
  me: () => request.get<User>('/auth/me'),
  changePassword: (data: { old_password: string; new_password: string }) =>
    request.post<{ changed: boolean }>('/auth/change-password', data),
  sendCode: (data: { email: string; purpose?: string }) =>
    request.post<{ sent: boolean; dev_code: string | null; message: string }>(
      '/auth/send-code',
      data,
    ),
  resetPassword: (data: { email: string; email_code: string; new_password: string }) =>
    request.post<{ reset: boolean }>('/auth/reset-password', data),
}
