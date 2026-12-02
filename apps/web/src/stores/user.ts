import { defineStore } from 'pinia'
import { ref } from 'vue'
import { authApi } from '@/api/auth'
import type { User } from '@/types/api'

export const useUserStore = defineStore('user', () => {
  const user = ref<User | null>(null)
  const token = ref<string | null>(localStorage.getItem('blazeai_token'))

  async function login(email: string, password: string) {
    const res = await authApi.login({ email, password })
    token.value = res.access_token
    localStorage.setItem('blazeai_token', res.access_token)
    await fetchMe()
  }

  async function fetchMe() {
    if (!token.value) return
    user.value = await authApi.me()
  }

  function logout() {
    user.value = null
    token.value = null
    localStorage.removeItem('blazeai_token')
  }

  return { user, token, login, fetchMe, logout }
})
