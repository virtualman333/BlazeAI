<template>
  <div class="min-h-screen flex items-center justify-center bg-gray-50">
    <form class="w-full max-w-sm bg-white border border-gray-200 rounded-lg p-8" @submit.prevent="onLogin">
      <h1 class="text-xl font-semibold text-gray-900 mb-6">登录 BlazeAI</h1>
      <label class="block text-sm text-gray-700 mb-1">邮箱</label>
      <input v-model="email" type="email" required class="w-full border border-gray-300 rounded-md px-3 py-2 mb-4" />
      <label class="block text-sm text-gray-700 mb-1">密码</label>
      <input v-model="password" type="password" required minlength="8" class="w-full border border-gray-300 rounded-md px-3 py-2 mb-6" />
      <p v-if="error" class="text-sm text-red-600 mb-4">{{ error }}</p>
      <button type="submit" :disabled="loading" class="w-full bg-gray-900 text-white rounded-md py-2 hover:bg-gray-800 disabled:opacity-50">
        {{ loading ? '登录中...' : '登录' }}
      </button>
    </form>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const userStore = useUserStore()
const email = ref('')
const password = ref('')
const loading = ref(false)
const error = ref('')

async function onLogin() {
  loading.value = true
  error.value = ''
  try {
    await userStore.login(email.value, password.value)
    router.push('/')
  } catch {
    error.value = '登录失败，请检查邮箱和密码'
  } finally {
    loading.value = false
  }
}
</script>
