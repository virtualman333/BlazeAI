<template>
  <div>
    <div class="flex items-center gap-2 mb-4">
      <input
        v-model="keyword"
        placeholder="搜索邮箱 / 用户名"
        class="border border-gray-200 rounded-md px-3 py-1.5 text-sm w-64 focus:outline-none focus:ring-2 focus:ring-gray-900"
        @keyup.enter="load"
      />
      <button class="px-3 py-1.5 text-sm rounded-md border border-gray-200 text-gray-600 hover:bg-gray-50" @click="load">
        查询
      </button>
      <span class="ml-auto text-xs text-gray-400">共 {{ users.length }} 位用户</span>
    </div>

    <p v-if="error" class="mb-3 text-sm text-red-600">{{ error }}</p>
    <p v-if="notice" class="mb-3 text-sm text-green-600">{{ notice }}</p>

    <div class="bg-white border border-gray-200/80 rounded-xl shadow-panel overflow-hidden">
      <div class="overflow-x-auto">
        <table class="w-full text-sm">
          <thead>
            <tr class="text-left text-xs text-gray-400 border-b border-gray-100 bg-gray-50/60">
              <th class="px-4 py-2.5 font-normal">ID</th>
              <th class="px-4 py-2.5 font-normal">用户</th>
              <th class="px-4 py-2.5 font-normal">积分</th>
              <th class="px-4 py-2.5 font-normal">状态</th>
              <th class="px-4 py-2.5 font-normal">管理员</th>
              <th class="px-4 py-2.5 font-normal">注册时间</th>
              <th class="px-4 py-2.5 font-normal text-right">操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="u in users" :key="u.id" class="border-b border-gray-50 hover:bg-gray-50/50">
              <td class="px-4 py-3 text-gray-400">#{{ u.id }}</td>
              <td class="px-4 py-3">
                <div class="text-gray-900">{{ u.username }}</div>
                <div class="text-xs text-gray-400">{{ u.email }}</div>
              </td>
              <td class="px-4 py-3 font-medium text-gray-900">{{ u.credits }}</td>
              <td class="px-4 py-3">
                <button
                  class="relative inline-flex h-5 w-9 items-center rounded-full transition-colors disabled:opacity-40"
                  :class="u.is_active ? 'bg-gray-900' : 'bg-gray-200'"
                  :disabled="u.id === meId"
                  @click="toggleActive(u)"
                >
                  <span
                    class="inline-block h-4 w-4 transform rounded-full bg-white transition-transform"
                    :class="u.is_active ? 'translate-x-4' : 'translate-x-1'"
                  />
                </button>
              </td>
              <td class="px-4 py-3">
                <button
                  class="relative inline-flex h-5 w-9 items-center rounded-full transition-colors disabled:opacity-40"
                  :class="u.is_superuser ? 'bg-gray-900' : 'bg-gray-200'"
                  :disabled="u.id === meId"
                  @click="toggleAdmin(u)"
                >
                  <span
                    class="inline-block h-4 w-4 transform rounded-full bg-white transition-transform"
                    :class="u.is_superuser ? 'translate-x-4' : 'translate-x-1'"
                  />
                </button>
              </td>
              <td class="px-4 py-3 text-gray-500 whitespace-nowrap">{{ formatTime(u.created_at) }}</td>
              <td class="px-4 py-3 text-right">
                <button class="text-xs text-gray-600 hover:text-gray-900" @click="adjust(u)">调整积分</button>
              </td>
            </tr>
            <tr v-if="!users.length">
              <td colspan="7" class="px-4 py-12 text-center text-gray-400">暂无用户</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { adminApi } from '@/api/admin'
import { useUserStore } from '@/stores/user'
import type { User } from '@/types/api'

const userStore = useUserStore()
const users = ref<User[]>([])
const keyword = ref('')
const error = ref('')
const notice = ref('')

const meId = userStore.user?.id ?? 0

function formatTime(value: string) {
  return new Date(value).toLocaleString('zh-CN', { hour12: false })
}

async function load() {
  error.value = ''
  try {
    users.value = await adminApi.users(keyword.value || undefined)
  } catch (e) {
    error.value = e instanceof Error ? e.message : '加载失败'
  }
}

async function toggleActive(u: User) {
  error.value = ''
  try {
    const updated = await adminApi.patchUser(u.id, { is_active: !u.is_active })
    u.is_active = updated.is_active
    notice.value = `${u.username} 已${updated.is_active ? '启用' : '禁用'}`
  } catch (e) {
    error.value = e instanceof Error ? e.message : '操作失败'
  }
}

async function toggleAdmin(u: User) {
  error.value = ''
  try {
    const updated = await adminApi.patchUser(u.id, { is_superuser: !u.is_superuser })
    u.is_superuser = updated.is_superuser
    notice.value = `${u.username} 管理员权限已${updated.is_superuser ? '开启' : '关闭'}`
  } catch (e) {
    error.value = e instanceof Error ? e.message : '操作失败'
  }
}

async function adjust(u: User) {
  const raw = window.prompt(`调整 ${u.username} 的积分（正数增加，负数扣减），当前 ${u.credits}`, '100')
  if (raw === null) return
  const amount = Number(raw)
  if (!Number.isFinite(amount) || amount === 0) {
    error.value = '请输入非 0 数字'
    return
  }
  error.value = ''
  try {
    const updated = await adminApi.adjustCredits(u.id, amount, '管理员调整积分')
    u.credits = updated.credits
    notice.value = `${u.username} 积分已调整为 ${updated.credits}`
  } catch (e) {
    error.value = e instanceof Error ? e.message : '调整失败'
  }
}

onMounted(load)
</script>
