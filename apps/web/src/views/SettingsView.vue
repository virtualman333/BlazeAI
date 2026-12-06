<template>
  <div class="flex flex-col gap-5 max-w-3xl">
    <div>
      <h1 class="text-[22px] font-semibold tracking-tight text-gray-900">账号设置</h1>
      <p class="mt-1 text-[13px] text-gray-500">查看邀请码、管理登录密码</p>
    </div>

    <section class="surface p-5">
      <h2 class="text-[13px] font-medium text-gray-900">账号信息</h2>
      <div class="mt-4 grid grid-cols-2 gap-4 text-[12.5px]">
        <div>
          <p class="text-[11px] text-gray-400">用户名</p>
          <p class="mt-1 text-gray-800">{{ user?.username || '—' }}</p>
        </div>
        <div>
          <p class="text-[11px] text-gray-400">邮箱</p>
          <p class="mt-1 text-gray-800">{{ user?.email || '—' }}</p>
        </div>
        <div>
          <p class="text-[11px] text-gray-400">当前积分</p>
          <p class="mt-1 font-mono font-medium text-gray-900 tabular-nums">{{ user?.credits ?? 0 }}</p>
        </div>
        <div>
          <p class="text-[11px] text-gray-400">账号类型</p>
          <p class="mt-1 text-gray-800">{{ user?.is_superuser ? '管理员' : '创作者' }}</p>
        </div>
      </div>

      <div class="mt-5 pt-4 border-t border-gray-100">
        <p class="text-[11px] text-gray-400">我的邀请码</p>
        <div class="mt-2 flex items-center gap-2">
          <code class="h-9 px-3 inline-flex items-center rounded-lg bg-gray-50 border border-gray-200 text-[13px] font-mono tracking-[0.15em] text-gray-800">
            {{ user?.invite_code || '—' }}
          </code>
          <button
            class="h-9 px-3 rounded-lg border border-gray-200 text-[12px] text-gray-600 hover:border-gray-900 hover:text-gray-900"
            @click="copyInvite"
          >
            {{ copied ? '已复制' : '复制邀请码' }}
          </button>
        </div>
        <p class="mt-2 text-[11px] text-gray-400">好友注册时填写此邀请码，其首次充值会按比例返积分给你。</p>
      </div>
    </section>

    <section class="surface p-5">
      <h2 class="text-[13px] font-medium text-gray-900">修改密码</h2>
      <form class="mt-4 flex flex-col gap-3 max-w-sm" @submit.prevent="submit">
        <label class="block">
          <span class="block text-[11px] text-gray-500 mb-1.5">当前密码</span>
          <input v-model="oldPwd" type="password" autocomplete="current-password"
            class="w-full h-10 rounded-lg border border-gray-200 px-3 text-[12.5px] outline-none focus:border-gray-900" />
        </label>
        <label class="block">
          <span class="block text-[11px] text-gray-500 mb-1.5">新密码（至少 8 位）</span>
          <input v-model="newPwd" type="password" autocomplete="new-password"
            class="w-full h-10 rounded-lg border border-gray-200 px-3 text-[12.5px] outline-none focus:border-gray-900" />
        </label>
        <label class="block">
          <span class="block text-[11px] text-gray-500 mb-1.5">确认新密码</span>
          <input v-model="confirmPwd" type="password" autocomplete="new-password"
            class="w-full h-10 rounded-lg border border-gray-200 px-3 text-[12.5px] outline-none focus:border-gray-900" />
        </label>
        <p v-if="error" class="text-[11.5px] text-red-600">{{ error }}</p>
        <p v-if="done" class="text-[11.5px] text-emerald-600">密码已更新，下次登录请使用新密码。</p>
        <button type="submit" :disabled="busy || !oldPwd || !newPwd"
          class="h-10 mt-1 rounded-lg bg-gray-900 text-white text-[12.5px] font-medium hover:bg-gray-800 disabled:opacity-40">
          {{ busy ? '提交中…' : '更新密码' }}
        </button>
      </form>
    </section>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { authApi } from '@/api/auth'
import { useUserStore } from '@/stores/user'

const store = useUserStore()
const user = store.user
const oldPwd = ref('')
const newPwd = ref('')
const confirmPwd = ref('')
const busy = ref(false)
const error = ref('')
const done = ref(false)
const copied = ref(false)

async function copyInvite() {
  const code = user?.invite_code
  if (!code) return
  try {
    await navigator.clipboard.writeText(code)
    copied.value = true
    setTimeout(() => { copied.value = false }, 2000)
  } catch {
    error.value = '复制失败，请手动选择邀请码'
  }
}

async function submit() {
  error.value = ''
  done.value = false
  if (newPwd.value !== confirmPwd.value) {
    error.value = '两次输入的新密码不一致'
    return
  }
  if (newPwd.value.length < 8) {
    error.value = '新密码至少 8 位'
    return
  }
  busy.value = true
  try {
    await authApi.changePassword({ old_password: oldPwd.value, new_password: newPwd.value })
    done.value = true
    oldPwd.value = ''
    newPwd.value = ''
    confirmPwd.value = ''
  } catch (e) {
    error.value = e instanceof Error ? e.message : '更新失败'
  } finally {
    busy.value = false
  }
}

onMounted(() => { void store.fetchMe() })
</script>
