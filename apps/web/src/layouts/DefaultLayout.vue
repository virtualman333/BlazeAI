<template>
  <!-- 沉浸式页面（3D 工作台）独占全屏，不渲染侧栏 -->
  <div v-if="immersive" class="h-screen w-screen overflow-hidden bg-ink-950">
    <RouterView />
  </div>

  <div v-else class="min-h-screen bg-[#f6f7f9] flex">
    <!-- 侧栏 -->
    <aside
      class="w-[236px] shrink-0 sticky top-0 h-screen bg-white/85 backdrop-blur-xl border-r border-gray-200/70 flex flex-col"
    >
      <RouterLink to="/" class="h-[68px] px-5 flex items-center gap-2.5 group">
        <span
          class="w-8 h-8 rounded-[10px] bg-gradient-to-br from-gray-900 via-gray-800 to-gray-600 text-white grid place-items-center shadow-sm group-hover:shadow-md transition-shadow"
        >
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
          <span class="text-[15px] font-semibold tracking-tight text-gray-900">BlazeAI</span>
          <span class="mt-1 text-[9px] font-medium tracking-[0.18em] text-gray-400">GEN STUDIO</span>
        </span>
      </RouterLink>

      <nav class="flex-1 px-3 pb-3 overflow-y-auto">
        <template v-for="group in navGroups" :key="group.title">
          <p class="px-3 pt-4 pb-1.5 text-[10px] font-medium uppercase tracking-[0.14em] text-gray-400">
            {{ group.title }}
          </p>
          <RouterLink
            v-for="item in group.items"
            :key="item.path"
            :to="item.path"
            class="relative flex items-center gap-2.5 px-3 py-[9px] mb-0.5 rounded-lg text-[13px] transition-colors"
            :class="
              isActive(item.path)
                ? 'bg-gray-900 text-white shadow-sm'
                : 'text-gray-600 hover:bg-gray-100/80 hover:text-gray-900'
            "
          >
            <svg viewBox="0 0 24 24" class="w-[17px] h-[17px] shrink-0" fill="none">
              <path
                :d="item.icon"
                stroke="currentColor"
                stroke-width="1.6"
                stroke-linecap="round"
                stroke-linejoin="round"
              />
            </svg>
            <span class="truncate">{{ item.label }}</span>
            <span
              v-if="item.tag"
              class="ml-auto text-[9px] px-1.5 py-[2px] rounded-full"
              :class="isActive(item.path) ? 'bg-white/15 text-white/80' : 'bg-gray-100 text-gray-500'"
            >
              {{ item.tag }}
            </span>
          </RouterLink>
        </template>

        <RouterLink
          v-if="userStore.user?.is_superuser"
          to="/admin"
          class="relative flex items-center gap-2.5 px-3 py-[9px] mt-1 rounded-lg text-[13px] transition-colors"
          :class="
            route.path.startsWith('/admin')
              ? 'bg-gray-900 text-white shadow-sm'
              : 'text-gray-600 hover:bg-gray-100/80 hover:text-gray-900'
          "
        >
          <svg viewBox="0 0 24 24" class="w-[17px] h-[17px] shrink-0" fill="none">
            <path
              d="M12 3.2 5.2 6v5.6c0 4.1 2.9 7.3 6.8 8.9 3.9-1.6 6.8-4.8 6.8-8.9V6L12 3.2Z"
              stroke="currentColor"
              stroke-width="1.6"
              stroke-linejoin="round"
            />
            <path d="m9.2 11.8 2 2 3.6-4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" />
          </svg>
          管理端
        </RouterLink>
      </nav>

      <div class="p-3 border-t border-gray-200/70">
        <div v-if="userStore.user" class="flex items-center gap-2.5 px-2 py-1.5 rounded-lg hover:bg-gray-100/70 transition-colors">
          <span
            class="w-7 h-7 rounded-full bg-gradient-to-br from-gray-800 to-gray-500 text-white text-[11px] font-medium grid place-items-center"
          >
            {{ (userStore.user.username || 'U').slice(0, 1).toUpperCase() }}
          </span>
          <div class="min-w-0 flex-1 leading-tight">
            <div class="text-[12px] font-medium text-gray-800 truncate">{{ userStore.user.username }}</div>
            <div class="text-[10px] text-gray-400">{{ userStore.user.is_superuser ? '管理员' : '创作者' }}</div>
          </div>
          <button
            class="w-7 h-7 grid place-items-center rounded-md text-gray-400 hover:text-gray-900 hover:bg-white transition-colors"
            title="退出登录"
            @click="userStore.logout()"
          >
            <svg viewBox="0 0 24 24" class="w-4 h-4" fill="none">
              <path
                d="M15 5.5H7.5A1.5 1.5 0 0 0 6 7v10a1.5 1.5 0 0 0 1.5 1.5H15M13 12h7m0 0-2.8-2.8M20 12l-2.8 2.8"
                stroke="currentColor"
                stroke-width="1.6"
                stroke-linecap="round"
                stroke-linejoin="round"
              />
            </svg>
          </button>
        </div>
        <RouterLink
          v-else
          to="/login"
          class="flex items-center justify-center gap-2 h-9 rounded-lg bg-gray-900 text-white text-[12px] font-medium hover:bg-gray-800 transition-colors"
        >
          登录 / 注册
        </RouterLink>
      </div>
    </aside>

    <main class="flex-1 min-w-0">
      <div class="mx-auto max-w-[1480px] px-8 py-7">
        <RouterView />
      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { RouterLink, RouterView, useRoute } from 'vue-router'
import { useUserStore } from '@/stores/user'

const userStore = useUserStore()
const route = useRoute()

const immersive = computed(() => route.matched.some((r) => r.meta.immersive))

const navGroups = [
  {
    title: '工作台',
    items: [
      { path: '/', label: '概览', icon: 'M4 10.5 12 4l8 6.5V20H4v-9.5Z M9.5 20v-6h5v6' },
      {
        path: '/create',
        label: '创作中心',
        icon: 'm12 4 1.7 4.1L18 9.8l-4.3 1.7L12 15.6l-1.7-4.1L6 9.8l4.3-1.7L12 4Z M18.5 15.5l.8 1.9 1.9.8-1.9.8-.8 1.9-.8-1.9-1.9-.8 1.9-.8.8-1.9Z',
      },
      {
        path: '/chat',
        label: '对话创作',
        icon: 'M20 12c0 4-3.6 7.2-8 7.2-1 0-2-.2-2.9-.5L4 20l1.4-3.7A6.9 6.9 0 0 1 4 12c0-4 3.6-7.2 8-7.2s8 3.2 8 7.2Z',
      },
    ],
  },
  {
    title: '平台服务',
    items: [
      {
        path: '/keys',
        label: 'API 密钥',
        icon: 'M14.5 4.5a5 5 0 0 0-4.3 7.6L4.8 17.5v2.7h2.7l.9-.9v-1.8h1.8l.9-.9v-1.8h1.8l2-2a5 5 0 1 0-.4-8.3Z M16.2 8.4h.02',
      },
      {
        path: '/billing',
        label: '充值与套餐',
        icon: 'M4.5 8.5A2 2 0 0 1 6.5 6.5h11a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2h-11a2 2 0 0 1-2-2v-7Z M4.5 11h15 M8 14.5h3',
      },
      {
        path: '/usage',
        label: '用量统计',
        icon: 'M5 19.5V11M9.7 19.5V5.5M14.4 19.5v-6M19 19.5V8',
      },
      {
        path: '/tickets',
        label: '工单',
        icon: 'M5.5 5.5h13a1.5 1.5 0 0 1 1.5 1.5v8.5a1.5 1.5 0 0 1-1.5 1.5H12l-3.6 3v-3H5.5A1.5 1.5 0 0 1 4 15.5V7a1.5 1.5 0 0 1 1.5-1.5Z M8.5 9.5h7M8.5 12.8h4',
      },
    ],
  },
  {
    title: '探索',
    items: [
      {
        path: '/canvas',
        label: '无限画布',
        icon: 'M4.5 6.5A2 2 0 0 1 6.5 4.5h11a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2h-11a2 2 0 0 1-2-2v-11Z M8 9h4M8 13h7M8 16.5h3',
      },
      {
        path: '/model3d',
        label: 'AI 生 3D',
        icon: 'm12 3.5 7.5 4.2v8.6L12 20.5l-7.5-4.2V7.7L12 3.5Z M4.5 7.7 12 12l7.5-4.3M12 12v8.5',
      },
      {
        path: '/agent',
        label: 'Agents 模式',
        icon: 'M7.5 8.5h9a2 2 0 0 1 2 2v6a2 2 0 0 1-2 2h-9a2 2 0 0 1-2-2v-6a2 2 0 0 1 2-2Z M9.5 8.5V5.8M14.5 8.5V5.8 M9.8 13.4h.02M14.2 13.4h.02',
      },
      {
        path: '/world',
        label: '世界模型',
        tag: 'NEW',
        icon: 'M12 3.2a8.8 8.8 0 1 0 0 17.6 8.8 8.8 0 0 0 0-17.6Z M3.4 12h17.2 M12 3.2c2.3 2.4 3.6 5.4 3.6 8.8S14.3 18.4 12 20.8c-2.3-2.4-3.6-5.4-3.6-8.8S9.7 5.6 12 3.2Z',
      },
    ],
  },
]

function isActive(path: string) {
  return path === '/' ? route.path === '/' : route.path.startsWith(path)
}

onMounted(() => {
  if (userStore.token && !userStore.user) {
    void userStore.fetchMe()
  }
})
</script>
