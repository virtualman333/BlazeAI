<template>
  <div>
    <div class="flex items-center gap-2 mb-4">
      <select v-model="statusFilter" class="border border-gray-200 rounded-md px-2.5 py-1.5 text-sm bg-white">
        <option value="">全部状态</option>
        <option value="succeeded">成功</option>
        <option value="failed">失败</option>
      </select>
      <button class="px-3 py-1.5 text-sm rounded-md border border-gray-200 text-gray-600 hover:bg-gray-50" @click="load">
        刷新
      </button>
      <span class="ml-auto text-xs text-gray-400">最近 {{ calls.length }} 条</span>
    </div>

    <p v-if="error" class="mb-3 text-sm text-red-600">{{ error }}</p>

    <div class="bg-white border border-gray-200/80 rounded-xl shadow-panel overflow-hidden">
      <div class="overflow-x-auto">
        <table class="w-full text-sm">
          <thead>
            <tr class="text-left text-xs text-gray-400 border-b border-gray-100 bg-gray-50/60">
              <th class="px-4 py-2.5 font-normal">时间</th>
              <th class="px-4 py-2.5 font-normal">任务</th>
              <th class="px-4 py-2.5 font-normal">上游</th>
              <th class="px-4 py-2.5 font-normal">模型</th>
              <th class="px-4 py-2.5 font-normal">能力</th>
              <th class="px-4 py-2.5 font-normal">状态</th>
              <th class="px-4 py-2.5 font-normal">耗时</th>
              <th class="px-4 py-2.5 font-normal">积分</th>
              <th class="px-4 py-2.5 font-normal">错误</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(c, i) in filtered" :key="i" class="border-b border-gray-50 hover:bg-gray-50/50">
              <td class="px-4 py-2.5 text-gray-500 whitespace-nowrap">{{ formatTime(c.created_at) }}</td>
              <td class="px-4 py-2.5 text-xs text-gray-400">{{ c.task_id.slice(0, 8) }}</td>
              <td class="px-4 py-2.5 text-gray-700">{{ c.provider }}</td>
              <td class="px-4 py-2.5 text-gray-700">{{ c.model || '-' }}</td>
              <td class="px-4 py-2.5 text-gray-500">{{ c.capability }}</td>
              <td class="px-4 py-2.5">
                <span
                  class="text-xs px-1.5 py-0.5 rounded"
                  :class="c.status === 'succeeded' ? 'bg-green-50 text-green-600' : 'bg-red-50 text-red-600'"
                >
                  {{ c.status === 'succeeded' ? '成功' : '失败' }}
                </span>
              </td>
              <td class="px-4 py-2.5 text-gray-500">{{ c.latency_ms }} ms</td>
              <td class="px-4 py-2.5 text-gray-500">{{ c.cost_credits }}</td>
              <td class="px-4 py-2.5 text-xs text-red-500 max-w-xs truncate" :title="c.error ?? ''">{{ c.error || '-' }}</td>
            </tr>
            <tr v-if="!filtered.length">
              <td colspan="9" class="px-4 py-12 text-center text-gray-400">暂无调用记录</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { adminApi, type GatewayCall } from '@/api/admin'

const calls = ref<GatewayCall[]>([])
const statusFilter = ref('')
const error = ref('')

const filtered = computed(() =>
  statusFilter.value ? calls.value.filter((c) => c.status === statusFilter.value) : calls.value,
)

function formatTime(value: string) {
  return new Date(value).toLocaleString('zh-CN', { hour12: false })
}

async function load() {
  error.value = ''
  try {
    calls.value = await adminApi.calls()
  } catch (e) {
    error.value = e instanceof Error ? e.message : '加载失败'
  }
}

onMounted(load)
</script>
