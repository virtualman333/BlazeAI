<template>
  <div class="min-h-screen flex bg-white">
    <!-- 左：品牌区 -->
    <div class="hidden lg:flex w-[46%] relative overflow-hidden bg-ink-900 text-white px-12 py-10 flex-col justify-between">
      <div
        class="pointer-events-none absolute inset-0 opacity-[0.5]"
        style="
          background-image: radial-gradient(circle at 1px 1px, rgba(255, 255, 255, 0.22) 1px, transparent 0);
          background-size: 22px 22px;
          mask-image: radial-gradient(ellipse at 30% 20%, #000 10%, transparent 70%);
          -webkit-mask-image: radial-gradient(ellipse at 30% 20%, #000 10%, transparent 70%);
        "
      />
      <div class="pointer-events-none absolute -left-24 top-1/3 w-[420px] h-[420px] rounded-full bg-cyan-500/15 blur-[110px]" />
      <div class="pointer-events-none absolute right-0 -bottom-24 w-[360px] h-[360px] rounded-full bg-violet-500/15 blur-[110px]" />

      <div class="relative flex items-center gap-2.5">
        <span class="w-8 h-8 rounded-[10px] bg-white/10 grid place-items-center">
          <svg viewBox="0 0 24 24" class="w-4 h-4" fill="none">
            <path
              d="M12 3.5c2.6 3.1 4.7 4.9 4.7 8.1a4.7 4.7 0 0 1-9.4 0c0-3.2 2.1-5 4.7-8.1Z"
              stroke="currentColor"
              stroke-width="1.6"
              stroke-linejoin="round"
            />
            <path d="M12 12.6c1 .9 1.4 1.7 1.4 2.6a1.4 1.4 0 0 1-2.8 0c0-.9.4-1.7 1.4-2.6Z" fill="currentColor" />
          </svg>
        </span>
        <span class="flex flex-col leading-none">
          <span class="text-[15px] font-semibold tracking-tight">BlazeAI</span>
          <span class="mt-1 text-[9px] font-medium tracking-[0.2em] text-white/40">GEN STUDIO</span>
        </span>
      </div>

      <div class="relative max-w-[420px]">
        <h2 class="text-[30px] leading-[1.3] font-semibold tracking-tight">
          把一句话，
          <span class="bg-gradient-to-r from-cyan-200 via-white to-violet-200 bg-clip-text text-transparent">
            变成可漫游的世界
          </span>
        </h2>
        <p class="mt-4 text-[12.5px] leading-relaxed text-gray-400">
          图片、视频、3D 与世界模型在同一条工作流里。多机位取景、高斯重建、GLB 导出，都在浏览器完成。
        </p>
      </div>

      <div class="relative flex flex-wrap gap-2">
        <span
          v-for="t in tags"
          :key="t"
          class="text-[10.5px] px-2.5 py-1 rounded-full border border-white/10 bg-white/[0.04] text-gray-400"
        >
          {{ t }}
        </span>
      </div>
    </div>

    <!-- 右：表单 -->
    <div class="flex-1 flex items-center justify-center px-6 py-10">
      <form class="w-full max-w-[352px]" @submit.prevent="onLogin">
        <div class="lg:hidden mb-8 flex items-center gap-2">
          <span class="w-8 h-8 rounded-[10px] bg-gray-900 text-white grid place-items-center">
            <svg viewBox="0 0 24 24" class="w-4 h-4" fill="none">
              <path
                d="M12 3.5c2.6 3.1 4.7 4.9 4.7 8.1a4.7 4.7 0 0 1-9.4 0c0-3.2 2.1-5 4.7-8.1Z"
                stroke="currentColor"
                stroke-width="1.6"
                stroke-linejoin="round"
              />
            </svg>
          </span>
          <span class="text-[15px] font-semibold text-gray-900">BlazeAI</span>
        </div>

        <h1 class="text-[22px] font-semibold tracking-tight text-gray-900">
          {{ mode === 'login' ? '登录' : '创建账号' }}
        </h1>
        <p class="mt-1.5 text-[12.5px] text-gray-500">
          {{ mode === 'login' ? '使用你的 BlazeAI 账号继续创作' : '注册后即可使用创作工作台与 API 网关' }}
        </p>

        <div class="mt-7 space-y-4">
          <div v-if="mode === 'register'">
            <label class="block mb-1.5 text-[11.5px] font-medium text-gray-600">用户名</label>
            <input
              v-model="username"
              type="text"
              required
              minlength="3"
              placeholder="3-64 位，登录后不可修改"
              class="w-full h-11 rounded-lg border border-gray-200 bg-white px-3.5 text-[13px] text-gray-900 placeholder:text-gray-400 outline-none transition-all focus:border-gray-900 focus:ring-4 focus:ring-gray-900/[0.06]"
            />
          </div>
          <div>
            <label class="block mb-1.5 text-[11.5px] font-medium text-gray-600">邮箱</label>
            <input
              v-model="email"
              type="email"
              required
              placeholder="you@example.com"
              class="w-full h-11 rounded-lg border border-gray-200 bg-white px-3.5 text-[13px] text-gray-900 placeholder:text-gray-400 outline-none transition-all focus:border-gray-900 focus:ring-4 focus:ring-gray-900/[0.06]"
            />
          </div>
          <div>
            <label class="block mb-1.5 text-[11.5px] font-medium text-gray-600">密码</label>
            <input
              v-model="password"
              type="password"
              required
              minlength="8"
              placeholder="至少 8 位"
              class="w-full h-11 rounded-lg border border-gray-200 bg-white px-3.5 text-[13px] text-gray-900 placeholder:text-gray-400 outline-none transition-all focus:border-gray-900 focus:ring-4 focus:ring-gray-900/[0.06]"
            />
          </div>
          <div v-if="mode === 'register'">
            <label class="block mb-1.5 text-[11.5px] font-medium text-gray-600">
              邀请码 <span class="font-normal text-gray-400">选填</span>
            </label>
            <input
              v-model="inviteCode"
              type="text"
              placeholder="填写后双方都能获得赠送积分"
              class="w-full h-11 rounded-lg border border-gray-200 bg-white px-3.5 text-[13px] text-gray-900 placeholder:text-gray-400 outline-none transition-all focus:border-gray-900 focus:ring-4 focus:ring-gray-900/[0.06]"
            />
          </div>
        </div>

        <p v-if="error" class="mt-3 text-[11.5px] text-red-600">{{ error }}</p>

        <button
          type="submit"
          :disabled="loading"
          class="mt-6 w-full h-11 rounded-lg bg-gray-900 text-white text-[13px] font-medium hover:bg-gray-800 disabled:opacity-50 transition-colors flex items-center justify-center gap-2"
        >
          <svg v-if="loading" class="w-4 h-4 animate-spin" viewBox="0 0 24 24" fill="none">
            <circle cx="12" cy="12" r="8" stroke="currentColor" stroke-width="2.4" stroke-opacity="0.25" />
            <path d="M12 4a8 8 0 0 1 8 8" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" />
          </svg>
          {{ loading ? '处理中…' : mode === 'login' ? '登录' : '注册并登录' }}
        </button>

        <p class="mt-6 text-center text-[11.5px] text-gray-400">
          {{ mode === 'login' ? '还没有账号？' : '已有账号？' }}
          <button type="button" class="ml-1 font-medium text-gray-900 hover:underline" @click="switchMode">
            {{ mode === 'login' ? '立即注册' : '去登录' }}
          </button>
        </p>
      </form>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { authApi } from '@/api/auth'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const userStore = useUserStore()
const email = ref('')
const username = ref('')
const password = ref('')
const inviteCode = ref('')
const mode = ref<'login' | 'register'>('login')
const loading = ref(false)
const error = ref('')

const tags = ['图片生成', '视频生成', 'AI 生 3D', '世界模型', 'API 网关']

function switchMode() {
  mode.value = mode.value === 'login' ? 'register' : 'login'
  error.value = ''
}

async function onLogin() {
  loading.value = true
  error.value = ''
  try {
    if (mode.value === 'register') {
      await authApi.register({
        email: email.value,
        username: username.value.trim(),
        password: password.value,
        invite_code: inviteCode.value.trim() || undefined,
      })
    }
    await userStore.login(email.value, password.value)
    router.push('/')
  } catch (e) {
    const detail = (e as { response?: { data?: { detail?: string } } })?.response?.data?.detail
    error.value = detail || (mode.value === 'register' ? '注册失败，请更换邮箱或用户名' : '登录失败，请检查邮箱和密码')
  } finally {
    loading.value = false
  }
}
</script>
