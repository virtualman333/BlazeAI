<template>
  <div>
    <div v-if="error" class="mb-4 text-sm text-red-600">{{ error }}</div>

    <div class="grid grid-cols-2 lg:grid-cols-4 gap-4">
      <div
        v-for="card in cards"
        :key="card.label"
        class="bg-white border border-gray-200/80 rounded-xl shadow-panel p-5"
      >
        <div class="text-xs text-gray-500">{{ card.label }}</div>
        <div class="mt-2 text-2xl font-semibold text-gray-900">{{ card.value }}</div>
        <div class="mt-1 text-xs text-gray-400">{{ card.hint }}</div>
      </div>
    </div>

    <div class="mt-6 grid grid-cols-1 lg:grid-cols-3 gap-4">
      <div class="bg-white border border-gray-200/80 rounded-xl shadow-panel p-5">
        <h2 class="text-sm font-medium text-gray-800">任务状态</h2>
        <div class="mt-4 space-y-2.5 text-sm">
          <div v-for="row in taskRows" :key="row.label" class="flex items-center justify-between">
            <span class="text-gray-500">{{ row.label }}</span>
            <span class="font-medium text-gray-900">{{ row.value }}</span>
          </div>
        </div>
      </div>

      <div class="bg-white border border-gray-200/80 rounded-xl shadow-panel p-5">
        <h2 class="text-sm font-medium text-gray-800">资产分布</h2>
        <div class="mt-4 space-y-2.5 text-sm">
          <div v-for="row in assetRows" :key="row.label" class="flex items-center justify-between">
            <span class="text-gray-500">{{ row.label }}</span>
            <span class="font-medium text-gray-900">{{ row.value }}</span>
          </div>
          <div v-if="!assetRows.length" class="text-xs text-gray-400">暂无资产</div>
        </div>
      </div>

      <div class="bg-white border border-gray-200/80 rounded-xl shadow-panel p-5">
        <h2 class="text-sm font-medium text-gray-800">网关调用</h2>
        <div class="mt-4 space-y-2.5 text-sm">
          <div class="flex items-center justify-between">
            <span class="text-gray-500">总调用</span>
            <span class="font-medium text-gray-900">{{ stats?.calls?.total ?? '--' }}</span>
          </div>
          <div class="flex items-center justify-between">
            <span class="text-gray-500">成功率</span>
            <span class="font-medium text-gray-900">{{ successRate }}</span>
          </div>
          <div class="flex items-center justify-between">
            <span class="text-gray-500">平均耗时</span>
            <span class="font-medium text-gray-900">{{ stats?.calls?.avg_latency_ms ?? 0 }} ms</span>
          </div>
          <div class="flex items-center justify-between">
            <span class="text-gray-500">累计消耗积分</span>
            <span class="font-medium text-gray-900">{{ stats?.credits?.consumed ?? 0 }}</span>
          </div>
        </div>
      </div>
    </div>

    <div class="mt-6 bg-white border border-gray-200/80 rounded-xl shadow-panel p-5">
      <div class="flex items-center justify-between">
        <h2 class="text-sm font-medium text-gray-800">API 网关 · 近 7 天</h2>
        <RouterLink to="/admin/calls" class="text-xs text-gray-500 hover:text-gray-900">调用日志</RouterLink>
      </div>
      <div class="mt-4 grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div v-for="m in apiMetrics" :key="m.label">
          <div class="text-[11.5px] text-gray-500">{{ m.label }}</div>
          <div class="mt-1 flex items-baseline gap-1">
            <span class="text-[20px] leading-none font-semibold text-gray-900 tabular-nums">{{ m.value }}</span>
            <span class="text-[10.5px] text-gray-400">{{ m.unit }}</span>
          </div>
        </div>
      </div>
      <div class="mt-4 grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div>
          <div class="text-[11.5px] text-gray-500 mb-2">消耗 Top 用户</div>
          <div v-if="apiUsage?.top_users.length" class="space-y-1.5">
            <div v-for="u in apiUsage.top_users" :key="u.user_id" class="flex items-center gap-2 text-[12px]">
              <span class="text-gray-700 truncate w-[120px]">{{ u.username }}</span>
              <div class="flex-1 h-1.5 rounded-full bg-gray-100 overflow-hidden">
                <div class="h-full rounded-full bg-gray-900" :style="{ width: barWidth(u.cost_credits) }" />
              </div>
              <span class="text-gray-500 tabular-nums w-[64px] text-right">{{ u.cost_credits }} 积分</span>
            </div>
          </div>
          <div v-else class="text-[11.5px] text-gray-400">暂无 API 调用</div>
        </div>
        <div>
          <div class="text-[11.5px] text-gray-500 mb-2">最近错误</div>
          <div v-if="apiUsage?.recent_errors.length" class="space-y-1">
            <div v-for="e in apiUsage.recent_errors.slice(0, 5)" :key="e.id" class="flex items-center gap-2 text-[11.5px]">
              <span class="text-red-500 font-mono">{{ e.status_code }}</span>
              <span class="text-gray-700 truncate flex-1">{{ e.model || e.endpoint }}</span>
              <span class="text-gray-400 tabular-nums">{{ formatTime(e.created_at) }}</span>
            </div>
          </div>
          <div v-else class="text-[11.5px] text-gray-400">没有失败调用</div>
        </div>
      </div>
    </div>

    <div class="mt-6 bg-white border border-gray-200/80 rounded-xl shadow-panel p-5">
      <div class="flex items-center justify-between">
        <h2 class="text-sm font-medium text-gray-800">最近调用</h2>
        <RouterLink to="/admin/calls" class="text-xs text-gray-500 hover:text-gray-900">查看全部</RouterLink>
      </div>
      <div class="mt-3 overflow-x-auto">
        <table class="w-full text-sm">
          <thead>
            <tr class="text-left text-xs text-gray-400 border-b border-gray-100">
              <th class="py-2 font-normal">时间</th>
              <th class="py-2 font-normal">上游</th>
              <th class="py-2 font-normal">模型</th>
              <th class="py-2 font-normal">能力</th>
              <th class="py-2 font-normal">状态</th>
              <th class="py-2 font-normal">耗时</th>
              <th class="py-2 font-normal">积分</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="c in calls" :key="c.task_id + c.created_at" class="border-b border-gray-50">
              <td class="py-2 text-gray-500 whitespace-nowrap">{{ formatTime(c.created_at) }}</td>
              <td class="py-2 text-gray-700">{{ c.provider }}</td>
              <td class="py-2 text-gray-700">{{ c.model || '-' }}</td>
              <td class="py-2 text-gray-500">{{ c.capability }}</td>
              <td class="py-2">
                <span
                  class="text-xs px-1.5 py-0.5 rounded"
                  :class="c.status === 'succeeded' ? 'bg-green-50 text-green-600' : 'bg-red-50 text-red-600'"
                >
                  {{ c.status === 'succeeded' ? '成功' : '失败' }}
                </span>
              </td>
              <td class="py-2 text-gray-500">{{ c.latency_ms }} ms</td>
              <td class="py-2 text-gray-500">{{ c.cost_credits }}</td>
            </tr>
            <tr v-if="!calls.length">
              <td colspan="7" class="py-6 text-center text-gray-400">暂无调用记录</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { adminApi, type AdminStats, type GatewayCall } from '@/api/admin'
import { adminOpsApi } from '@/api/platform'
import type { AdminUsage } from '@/types/platform'

const stats = ref<AdminStats | null>(null)
const calls = ref<GatewayCall[]>([])
const apiUsage = ref<AdminUsage | null>(null)
const error = ref('')

const KIND_LABEL: Record<string, string> = {
  image: '图片',
  video: '视频',
  image3d: '3D 模型',
  agent: '文本',
  world: '世界',
}

const cards = computed(() => {
  const s = stats.value
  return [
    {
      label: '注册用户',
      value: s?.users.total ?? '--',
      hint: `启用 ${s?.users.active ?? 0}`,
    },
    {
      label: '生成任务',
      value: s?.tasks.total ?? '--',
      hint: `进行中 ${s?.tasks.running ?? 0}`,
    },
    {
      label: '模型库',
      value: s?.catalog.total ?? '--',
      hint: `已上架 ${s?.catalog.published ?? 0}`,
    },
    {
      label: '资产总量',
      value: s?.assets.total ?? '--',
      hint: `公共库 ${s?.assets.public ?? 0}`,
    },
  ]
})

const taskRows = computed(() => {
  const t = stats.value?.tasks
  return [
    { label: '已完成', value: t?.succeeded ?? 0 },
    { label: '失败', value: t?.failed ?? 0 },
    { label: '进行中', value: t?.running ?? 0 },
  ]
})

const assetRows = computed(() => {
  const byKind = stats.value?.assets?.by_kind ?? {}
  return Object.entries(byKind).map(([kind, count]) => ({
    label: KIND_LABEL[kind] ?? kind,
    value: count,
  }))
})

const successRate = computed(() => {
  const rate = stats.value?.calls?.success_rate
  return rate == null ? '--' : `${(rate * 100).toFixed(1)}%`
})

const apiMetrics = computed(() => {
  const u = apiUsage.value
  return [
    { label: '请求数', value: u?.requests ?? '--', unit: '次' },
    { label: '消耗 tokens', value: u ? u.tokens.toLocaleString('en-US') : '--', unit: '' },
    { label: '消耗积分', value: u?.cost_credits ?? '--', unit: '' },
    { label: '平均耗时', value: u?.avg_latency_ms ?? '--', unit: 'ms' },
  ]
})

const maxCost = computed(() => Math.max(1, ...(apiUsage.value?.top_users.map((u) => u.cost_credits) ?? [0])))

function barWidth(cost: number) {
  return `${Math.max(4, (cost / maxCost.value) * 100)}%`
}

function formatTime(value: string) {
  return new Date(value).toLocaleString('zh-CN', { hour12: false })
}

onMounted(async () => {
  try {
    const [s, c] = await Promise.all([adminApi.stats(), adminApi.calls()])
    stats.value = s
    calls.value = c.slice(0, 10)
  } catch (e) {
    error.value = e instanceof Error ? e.message : '加载失败'
  }
  try {
    apiUsage.value = await adminOpsApi.usage(7)
  } catch {
    /* 无 API 数据时忽略 */
  }
})
</script>
