<template>
  <div class="flex flex-col gap-5">
    <div class="flex items-center justify-between">
      <div>
        <h1 class="text-xl font-semibold text-gray-900">管理端</h1>
        <p class="mt-1 text-sm text-gray-500">模型上架、资产库、上游配置与运营数据</p>
      </div>
      <RouterLink
        to="/create"
        class="px-3 py-1.5 text-sm rounded-md border border-gray-200 text-gray-600 hover:bg-gray-50"
      >
        返回创作
      </RouterLink>
    </div>

    <nav class="flex items-center gap-1 border-b border-gray-200">
      <RouterLink
        v-for="tab in tabs"
        :key="tab.path"
        :to="tab.path"
        class="px-3.5 py-2 text-sm -mb-px border-b-2 transition-colors"
        :class="isActive(tab.path)
          ? 'border-gray-900 text-gray-900 font-medium'
          : 'border-transparent text-gray-500 hover:text-gray-800'"
      >
        {{ tab.label }}
      </RouterLink>
    </nav>

    <RouterView />
  </div>
</template>

<script setup lang="ts">
import { RouterLink, RouterView, useRoute } from 'vue-router'

const route = useRoute()

const tabs = [
  { path: '/admin', label: '概览' },
  { path: '/admin/models', label: '模型库' },
  { path: '/admin/assets', label: '资产库' },
  { path: '/admin/upstreams', label: '上游配置' },
  { path: '/admin/users', label: '用户' },
  { path: '/admin/calls', label: '调用日志' },
]

function isActive(path: string) {
  if (path === '/admin') return route.path === '/admin'
  return route.path.startsWith(path)
}
</script>
