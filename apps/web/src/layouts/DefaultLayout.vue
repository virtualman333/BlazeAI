<template>
  <div class="min-h-screen flex bg-gray-50">
    <aside class="w-60 bg-white border-r border-gray-200 flex flex-col">
      <div class="h-16 flex items-center px-6 border-b border-gray-200">
        <span class="text-xl font-semibold text-gray-900">BlazeAI</span>
      </div>
      <nav class="flex-1 p-3 space-y-1">
        <RouterLink
          v-for="item in navItems"
          :key="item.path"
          :to="item.path"
          class="block px-3 py-2 rounded-md text-sm text-gray-700 hover:bg-gray-100"
          active-class="bg-gray-900 text-white hover:bg-gray-900"
        >
          {{ item.label }}
        </RouterLink>
        <RouterLink
          v-if="userStore.user?.is_superuser"
          to="/admin"
          class="block px-3 py-2 rounded-md text-sm text-gray-700 hover:bg-gray-100"
          :class="route.path.startsWith('/admin') ? 'bg-gray-900 text-white' : ''"
        >
          管理端
        </RouterLink>
      </nav>
      <div class="p-4 border-t border-gray-200 text-sm text-gray-500">
        <div v-if="userStore.user" class="flex items-center justify-between">
          <span>{{ userStore.user.username }}</span>
          <button class="text-gray-400 hover:text-gray-700" @click="userStore.logout()">退出</button>
        </div>
        <RouterLink v-else to="/login" class="hover:text-gray-900">登录</RouterLink>
      </div>
    </aside>
    <main class="flex-1 p-8 overflow-auto">
      <RouterView />
    </main>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue'
import { RouterLink, RouterView, useRoute } from 'vue-router'
import { useUserStore } from '@/stores/user'

const userStore = useUserStore()
const route = useRoute()

const navItems = [
  { path: '/', label: '概览' },
  { path: '/create', label: '创作中心' },
  { path: '/chat', label: '对话创作' },
  { path: '/canvas', label: '无限画布' },
  { path: '/model3d', label: 'AI 生 3D' },
  { path: '/agent', label: 'Agents 模式' },
  { path: '/world', label: '世界模型' },
]

onMounted(() => {
  if (userStore.token && !userStore.user) {
    void userStore.fetchMe()
  }
})
</script>
