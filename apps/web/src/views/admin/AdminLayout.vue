<template>
  <div class="flex flex-col gap-5">
    <div class="flex items-end justify-between">
      <div>
        <h1 class="text-[22px] font-semibold tracking-tight text-gray-900">管理端</h1>
        <p class="mt-1 text-[13px] text-gray-500">模型上架、API 网关、计费运营与用户服务</p>
      </div>
      <RouterLink
        to="/create"
        class="h-9 px-3.5 inline-flex items-center rounded-lg border border-gray-200 text-[12.5px] text-gray-600 hover:bg-white hover:border-gray-300 transition-colors"
      >
        返回创作
      </RouterLink>
    </div>

    <nav class="flex items-center gap-1 p-1 rounded-xl bg-white border border-gray-200/80 shadow-panel w-max max-w-full overflow-x-auto">
      <RouterLink
        v-for="tab in tabs"
        :key="tab.path"
        :to="tab.path"
        class="h-8 px-3.5 inline-flex items-center rounded-lg text-[12.5px] whitespace-nowrap transition-colors"
        :class="isActive(tab.path)
          ? 'bg-gray-900 text-white shadow-sm'
          : 'text-gray-500 hover:text-gray-900 hover:bg-gray-50'"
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
  { path: '/admin/cards', label: '卡密' },
  { path: '/admin/plans', label: '充值套餐' },
  { path: '/admin/tickets', label: '工单' },
  { path: '/admin/users', label: '用户' },
  { path: '/admin/upstreams', label: '上游配置' },
  { path: '/admin/assets', label: '资产库' },
  { path: '/admin/calls', label: '调用日志' },
]

function isActive(path: string) {
  if (path === '/admin') return route.path === '/admin'
  return route.path.startsWith(path)
}
</script>
