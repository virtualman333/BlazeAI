<template>
  <div class="flex flex-col gap-6">
    <div class="flex items-end justify-between gap-4">
      <div>
        <h1 class="text-[22px] font-semibold tracking-tight text-gray-900">用量日志</h1>
        <p class="mt-1 text-[13px] text-gray-500">API 调用的 token、耗时与扣费明细，用于排障与成本核对</p>
      </div>
      <div class="flex items-center gap-1 p-1 rounded-lg bg-white border border-gray-200/80">
        <button
          v-for="d in [7, 30]"
          :key="d"
          class="h-7 px-2.5 rounded-md text-[11.5px] transition-colors"
          :class="days === d ? 'bg-gray-900 text-white' : 'text-gray-500 hover:text-gray-900'"
          @click="changeDays(d)"
        >
          近 {{ d }} 天
        </button>
      </div>
    </div>

    <!-- 汇总 -->
    <div class="grid grid-cols-2 lg:grid-cols-4 gap-3">
      <div v-for="t in tiles" :key="t.label" class="surface px-4 py-3.5">
        <div class="text-[11px] text-gray-500">{{ t.label }}</div>
        <div class="mt-1.5 flex items-baseline gap-1">
          <span class="text-[20px] font-semibold tracking-tight text-gray-900 tabular-nums">{{ t.value }}</span>
          <span class="text-[10.5px] text-gray-400">{{ t.unit }}</span>
        </div>
      </div>
    </div>

    <!-- 模型分布 -->
    <div v-if="summary.by_model.length" class="surface p-5">
      <div class="flex items-center justify-between">
        <h2 class="text-[13px] font-medium text-gray-900">模型分布</h2>
        <span class="text-[11px] text-gray-400">按调用次数</span>
      </div>
      <div class="mt-4 space-y-3">
        <div v-for="m in summary.by_model" :key="m.model">
          <div class="flex items-center justify-between text-[11.5px]">
            <span class="font-mono text-gray-700">{{ m.model }}</span>
            <span class="text-gray-500 tabular-nums">
              {{ m.requests }} 次 · {{ formatNum(m.tokens) }} tokens · {{ m.cost_credits }} 积分
            </span>
          </div>
          <div class="mt-1.5 h-1.5 rounded-full bg-gray-100 overflow-hidden">
            <div class="h-full rounded-full bg-gradient-to-r from-gray-900 to-gray-600" :style="{ width: barWidth(m.requests) }" />
          </div>
        </div>
      </div>
    </div>

    <!-- 明细 -->
    <div class="surface overflow-hidden">
      <div class="px-5 py-3 border-b border-gray-100 flex flex-wrap items-center gap-2">
        <select v-model="statusFilter" class="h-8 rounded-md border border-gray-200 bg-white px-2 text-[11.5px] text-gray-700" @change="reload">
          <option value="">全部状态</option>
          <option value="success">成功</option>
          <option value="failed">失败</option>
        </select>
        <input v-model="modelFilter" class="h-8 w-[168px] rounded-md border border-gray-200 bg-white px-2 text-[11.5px] text-gray-700 placeholder:text-gray-400" placeholder="按模型筛选" @keyup.enter="reload" />
        <button class="h-8 px-2.5 rounded-md border border-gray-200 text-[11.5px] text-gray-600 hover:bg-gray-50" @click="reload">查询</button>
        <span class="ml-auto text-[11px] text-gray-400">共 {{ total }} 条</span>
      </div>

      <div class="overflow-x-auto">
        <table class="w-full text-[12px]">
          <thead>
            <tr class="text-left text-[11px] text-gray-400 border-b border-gray-100 bg-gray-50/60">
              <th class="px-4 py-2.5 font-normal">时间</th>
              <th class="px-4 py-2.5 font-normal">模型</th>
              <th class="px-4 py-2.5 font-normal">状态</th>
              <th class="px-4 py-2.5 font-normal">输入</th>
              <th class="px-4 py-2.5 font-normal">输出</th>
              <th class="px-4 py-2.5 font-normal">耗时</th>
              <th class="px-4 py-2.5 font-normal">积分</th>
              <th class="px-4 py-2.5 font-normal">上游</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in logs" :key="row.id" class="border-b border-gray-50 hover:bg-gray-50/50">
              <td class="px-4 py-2.5 text-gray-500 whitespace-nowrap">{{ formatTime(row.created_at) }}</td>
              <td class="px-4 py-2.5 font-mono text-[11px] text-gray-700">{{ row.model }}</td>
              <td class="px-4 py-2.5">
                <span class="text-[10.5px] px-1.5 py-0.5 rounded" :class="row.status_code < 400 ? 'bg-emerald-50 text-emerald-600' : 'bg-red-50 text-red-600'">
                  {{ row.status_code || '-' }}
                </span>
              </td>
              <td class="px-4 py-2.5 text-gray-600 tabular-nums">{{ row.input_tokens }}</td>
              <td class="px-4 py-2.5 text-gray-600 tabular-nums">{{ row.output_tokens }}</td>
              <td class="px-4 py-2.5 text-gray-500 tabular-nums">{{ row.latency_ms }} ms</td>
              <td class="px-4 py-2.5 text-gray-800 tabular-nums">{{ row.cost_credits }}</td>
              <td class="px-4 py-2.5 text-[11px] max-w-[200px]">
                <div class="flex items-center gap-1.5">
                  <span class="text-gray-500 truncate">{{ row.upstream || '-' }}</span>
                  <span
                    v-if="row.error"
                    class="w-1.5 h-1.5 rounded-full bg-red-500 shrink-0"
                    :title="row.error"
                  />
                </div>
              </td>
            </tr>
            <tr v-if="!logs.length">
              <td colspan="8" class="px-4 py-12 text-center text-[12px] text-gray-400">
                暂无调用记录，创建密钥后调用一次就会出现
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <div v-if="total > pageSize" class="px-5 py-3 border-t border-gray-100 flex items-center justify-between text-[11.5px] text-gray-500">
        <span>第 {{ page }} / {{ Math.ceil(total / pageSize) }} 页</span>
        <div class="flex gap-2">
          <button class="h-7 px-2.5 rounded-md border border-gray-200 disabled:opacity-40" :disabled="page <= 1" @click="go(page - 1)">上一页</button>
          <button class="h-7 px-2.5 rounded-md border border-gray-200 disabled:opacity-40" :disabled="page >= Math.ceil(total / pageSize)" @click="go(page + 1)">下一页</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { usageApi } from '@/api/platform'
import type { CallLog, UsageSummary } from '@/types/platform'

const days = ref(7)
const summary = ref<UsageSummary>({
  days: 7, requests: 0, tokens: 0, cost_credits: 0, success_rate: 0, avg_latency_ms: 0, by_model: [],
})
const logs = ref<CallLog[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const statusFilter = ref('')
const modelFilter = ref('')

const tiles = computed(() => [
  { label: '请求数', value: String(summary.value.requests), unit: '次' },
  { label: 'Token 用量', value: formatNum(summary.value.tokens), unit: '' },
  { label: '成功率', value: summary.value.success_rate.toFixed(1), unit: '%' },
  { label: '平均耗时', value: String(summary.value.avg_latency_ms), unit: 'ms' },
])

function formatNum(value: number) {
  if (value >= 1_000_000) return (value / 1_000_000).toFixed(2) + 'M'
  if (value >= 1_000) return (value / 1_000).toFixed(1) + 'k'
  return String(value ?? 0)
}

function formatTime(value: string) {
  return new Date(value).toLocaleString('zh-CN', { hour12: false })
}

function barWidth(requests: number) {
  const max = Math.max(...summary.value.by_model.map((m) => m.requests), 1)
  return `${Math.max(4, (requests / max) * 100)}%`
}

async function loadSummary() {
  summary.value = await usageApi.summary(days.value)
}

async function loadLogs() {
  const res = await usageApi.logs({
    page: page.value,
    page_size: pageSize.value,
    model: modelFilter.value.trim(),
    status: statusFilter.value,
  })
  logs.value = res.items
  total.value = res.total
}

async function reload() {
  page.value = 1
  await loadLogs()
}

async function go(next: number) {
  page.value = next
  await loadLogs()
}

async function changeDays(d: number) {
  days.value = d
  await loadSummary()
}

onMounted(async () => {
  await Promise.all([loadSummary(), loadLogs()])
})
</script>
