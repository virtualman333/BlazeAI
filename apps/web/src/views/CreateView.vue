<template>
  <div>
    <div class="flex items-center justify-between">
      <div>
        <h1 class="text-2xl font-semibold text-gray-900">生图 / 视频</h1>
        <p class="mt-2 text-gray-600">提交生成任务，实时查看进度与结果</p>
      </div>
      <div class="text-sm text-gray-600">当前积分：<span class="font-semibold text-gray-900">{{ balance }}</span></div>
    </div>

    <div class="mt-8 grid grid-cols-1 lg:grid-cols-2 gap-6">
      <div class="bg-white border border-gray-200 rounded-lg p-6">
        <label class="block text-sm text-gray-700 mb-2">提示词</label>
        <textarea v-model="prompt" rows="5" class="w-full border border-gray-300 rounded-md px-3 py-2" placeholder="描述你想生成的内容..." />
        <div class="mt-4 flex items-center gap-4">
          <select v-model="kind" class="border border-gray-300 rounded-md px-3 py-2 text-sm">
            <option value="image">生图</option>
            <option value="video">生视频</option>
          </select>
          <button :disabled="loading" class="bg-gray-900 text-white rounded-md px-6 py-2 text-sm hover:bg-gray-800 disabled:opacity-50" @click="submit">
            {{ loading ? '提交中...' : '提交生成' }}
          </button>
        </div>
        <p v-if="message" class="mt-4 text-sm text-gray-600">{{ message }}</p>
      </div>

      <div class="bg-white border border-gray-200 rounded-lg p-6">
        <h2 class="text-sm font-medium text-gray-700 mb-4">最近任务</h2>
        <div v-if="!tasks.length" class="text-sm text-gray-400">暂无任务</div>
        <div v-for="task in tasks" :key="task.task_id" class="border-b border-gray-100 py-3 last:border-0">
          <div class="flex items-center justify-between text-sm">
            <span class="text-gray-700">{{ task.kind }} · {{ task.status }}</span>
            <span class="text-gray-400">{{ task.progress }}%</span>
          </div>
          <div class="mt-2 h-1.5 bg-gray-100 rounded-full overflow-hidden">
            <div class="h-full bg-gray-900 transition-all" :style="{ width: `${task.progress}%` }"></div>
          </div>
          <p class="mt-1 text-xs text-gray-400 truncate">{{ task.task_id }}</p>
        </div>
      </div>
    </div>

    <div v-if="assets.length" class="mt-6">
      <h2 class="text-sm font-medium text-gray-700 mb-4">生成结果</h2>
      <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div v-for="asset in assets" :key="asset.id" class="border border-gray-200 rounded-lg overflow-hidden">
          <img v-if="asset.mime_type?.startsWith('image/')" :src="asset.url" :alt="asset.name" class="w-full h-40 object-cover" />
          <div v-else class="w-full h-40 bg-gray-100 flex items-center justify-center text-gray-400 text-sm">文件</div>
          <div class="p-2 text-xs text-gray-600 truncate">{{ asset.name }}</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { generationApi } from '@/api/generation'
import { authApi } from '@/api/auth'
import { assetApi } from '@/api/assets'
import type { GenerationPayload, GenerationTask } from '@/types/api'
import type { AssetOut } from '@/types/asset'

const prompt = ref('')
const kind = ref<GenerationPayload['kind']>('image')
const message = ref('')
const loading = ref(false)
const balance = ref(0)
const tasks = ref<GenerationTask[]>([])
const assets = ref<AssetOut[]>([])

async function refresh() {
  try {
    const [user, taskList, assetList] = await Promise.all([
      authApi.me(),
      generationApi.list(),
      assetApi.list(),
    ])
    balance.value = user.credits
    tasks.value = taskList
    assets.value = assetList
  } catch {
    // 未登录时忽略
  }
}

async function submit() {
  if (!prompt.value) return
  loading.value = true
  message.value = '提交中...'
  try {
    const res = await generationApi.create({ kind: kind.value, prompt: prompt.value })
    message.value = `任务已提交：${res.task_id}`
    await refresh()
    streamTask(res.task_id)
  } catch {
    message.value = '提交失败，请检查余额与登录状态'
  } finally {
    loading.value = false
  }
}

function streamTask(taskId: string) {
  const es = new EventSource(generationApi.streamUrl(taskId))
  es.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data)
      const task = tasks.value.find((t) => t.task_id === taskId)
      if (task) {
        task.status = data.status
        task.progress = Number(data.progress)
      }
      if (data.status === 'succeeded' || data.status === 'failed') {
        es.close()
        refresh()
      }
    } catch {
      es.close()
    }
  }
  es.onerror = () => es.close()
}

onMounted(refresh)
</script>
