import request from './request'
import type { Token, User } from '@/types/api'

export const authApi = {
  register: (data: { email: string; username: string; password: string; invite_code?: string }) =>
    request.post<User>('/auth/register', data),
  login: (data: { email: string; password: string }) =>
    request.post<Token>('/auth/login', data),
  me: () => request.get<User>('/auth/me'),
}
