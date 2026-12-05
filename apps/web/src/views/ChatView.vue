<template>
  <div class="flex flex-col h-[calc(100vh-8rem)]">
    <!-- 顶部：模式切换 + 模型选择 + 积分 -->
    <div class="flex items-center justify-between pb-4 border-b border-gray-200">
      <div>
        <h1 class="text-xl font-semibold text-gray-900">对话创作</h1>
        <p class="mt-1 text-sm text-gray-500">像聊天一样描述需求，结果以消息卡片呈现</p>
      </div>
      <div class="flex items-center gap-3">
        <span class="px-3 py-1.5 text-sm rounded-md bg-gray-900 text-white">对话式</span>
        <RouterLink
          to="/create"
          class="px-3 py-1.5 text-sm rounded-md border border-gray-200 text-gray-600 hover:bg-gray-50"
        >
          任务式
        </RouterLink>
        <select
          v-model="selectedModel"
          class="text-sm border border-gray-200 rounded-md px-2.5 py-1.5 bg-white max-w-[220px]"
        >
          <option v-for="m in chatModels" :key="m.id" :value="m.id">
            {{ m.label }}{{ m.credits !== null ? ` · ${m.credits} 积分` : '' }}
          </option>
        </select>
        <div class="text-sm text-gray-600 border-l pl-3">
          积分 <span class="font-semibold text-gray-900">{{ balance }}</span>
        </div>
      </div>
    </div>

    <!-- 消息流 -->
    <div ref="scrollContainer" class="flex-1 overflow-y-auto py-6 space-y-6">
      <div v-if="!tasks.length" class="h-full flex flex-col items-center justify-center text-center">
        <div class="text-4xl mb-3">✦</div>
        <h2 class="text-lg font-medium text-gray-700">开始创作</h2>
        <p class="mt-2 text-sm text-gray-400">描述你想要的图片或视频，例如「赛博朋克风格的城市夜景」</p>
      </div>

      <div v-for="task in tasks" :key="task.task_id" class="space-y-4">
        <!-- 用户消息 -->
        <div class="flex justify-end">
          <div class="max-w-[75%] bg-gray-900 text-white rounded-2xl rounded-tr-sm px-4 py-3">
            <p class="text-sm whitespace-pre-wrap">{{ promptOf(task) }}</p>
            <p class="mt-1 text-[10px] text-gray-400 text-right">{{ task.kind }} · {{ selectedModel }}</p>
          </div>
        </div>

        <!-- 助手消息：任务卡片 -->
        <div class="flex justify-start">
          <div class="max-w-[85%] bg-white border border-gray-200 rounded-2xl rounded-tl-sm px-4 py-3">
            <div class="flex items-center gap-2 mb-3">
              <span class="text-xs font-medium text-gray-700">BlazeAI</span>
              <span
                class="text-[10px] px-2 py-0.5 rounded-full"
                :class="statusClass(task.status)"
              >{{ statusText(task.status) }}</span>
            </div>

            <!-- 进行中：进度条 -->
            <div v-if="isRunning(task)" class="w-72 max-w-full">
              <div class="h-1.5 bg-gray-100 rounded-full overflow-hidden">
                <div class="h-full bg-gray-900 transition-all" :style="{ width: `${task.progress}%` }" />
              </div>
              <p class="mt-2 text-xs text-gray-400">{{ task.progress }}% · 模型生成中，请稍候</p>
            </div>

            <!-- 失败 -->
            <p v-else-if="task.status === 'failed'" class="text-sm text-red-600">{{ task.error || '生成失败' }}</p>

            <!-- 成功：结果 -->
            <div v-else-if="assetOf(task)">
              <img
                v-if="isImage(assetOf(task)!)"
                :src="assetOf(task)!.url"
                :alt="assetOf(task)!.name"
                class="rounded-lg max-h-80 max-w-full object-contain"
              />
              <video
                v-else-if="isVideo(assetOf(task)!)"
                :src="assetOf(task)!.url"
                controls
                class="rounded-lg max-h-80 max-w-full"
              />
              <div class="mt-3 flex items-center gap-2">
                <a
                  :href="assetOf(task)!.url"
                  target="_blank"
                  class="text-xs px-3 py-1.5 rounded-md border border-gray-200 text-gray-600 hover:bg-gray-50"
                >打开原图</a>
                <button
                  class="text-xs px-3 py-1.5 rounded-md border border-gray-200 text-gray-600 hover:bg-gray-50"
                  @click="reuse(task)"
                >一键同款</button>
              </div>
            </div>
            <p v-else class="text-sm text-gray-400">任务已提交，等待处理...</p>
          </div>
        </div>
      </div>
    </div>

    <!-- 输入区 -->
    <div class="pt-4 border-t border-gray-200">
      <div class="flex items-end gap-3 bg-white border border-gray-200 rounded-xl p-3 focus-within:border-gray-400">
        <textarea
          v-model="prompt"
          rows="2"
          placeholder="描述你想生成的内容..."
          class="flex-1 resize-none outline-none text-sm text-gray-700 bg-transparent"
          @keydown.enter.exact.prevent="handleSubmit"
        />
        <button
          :disabled="loading || !prompt.trim()"
          class="px-5 py-2.5 rounded-lg bg-gray-900 text-white text-sm hover:bg-gray-800 disabled:opacity-40 disabled:cursor-not-allowed"
          @click="handleSubmit"
        >
          {{ loading ? '提交中' : '发送' }}
        </button>
      </div>
      <p class="mt-2 text-xs text-gray-400 text-center">
        Enter 发送 · Shift+Enter 换行 · 支持图片与视频生成
      </p>
      <p v-if="error" class="mt-1 text-xs text-red-600 text-center">{{ error }}</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import { useGeneration } from '@/composables/useGeneration'
import type { GenerationTask } from '@/types/api'
import type { AssetOut } from '@/types/asset'

const { models, balance, tasks, assets, loading, error, refresh, submit, trackExistingTasks } = useGeneration()

const scrollContainer = ref<HTMLElement | null>(null)
const prompt = ref('')
const selectedModel = ref('')

// 对话式仅承载图片 / 视频模型
const chatModels = computed(() =>
  models.value.filter((m) => (m.kind === 'image' || m.kind === 'video') && m.available),
)

const currentKind = computed(() => {
  const m = chatModels.value.find((x) => x.id === selectedModel.value)
  return (m?.kind ?? 'image') as 'image' | 'video'
})

function assetOf(task: GenerationTask): AssetOut | undefined {
  return assets.value.find((a) => a.task_id === task.task_id)
}

function isImage(asset: AssetOut) {
  return asset.mime_type?.startsWith('image/') ?? false
}

function isVideo(asset: AssetOut) {
  return asset.mime_type?.startsWith('video/') ?? false
}

function isRunning(task: GenerationTask) {
  return task.status === 'pending' || task.status === 'running'
}

function statusText(status: string) {
  return { pending: '排队中', running: '生成中', succeeded: '已完成', failed: '失败' }[status] ?? status
}

function statusClass(status: string) {
  return {
    pending: 'bg-gray-100 text-gray-500',
    running: 'bg-blue-50 text-blue-600',
    succeeded: 'bg-green-50 text-green-600',
    failed: 'bg-red-50 text-red-600',
  }[status] ?? 'bg-gray-100 text-gray-500'
}

function promptOf(task: GenerationTask) {
  const meta = assetOf(task)?.meta
  return meta?.prompt ? String(meta.prompt) : task.task_id
}

function reuse(task: GenerationTask) {
  const p = assetOf(task)?.meta?.prompt
  if (p) {
    prompt.value = String(p)
    nextTick(() => scrollContainer.value?.scrollTo({ top: 0, behavior: 'smooth' }))
  }
}

async function handleSubmit() {
  const text = prompt.value.trim()
  if (!text) return
  prompt.value = ''
  await submit({ kind: currentKind.value, prompt: text, model: selectedModel.value })
  await nextTick()
  scrollContainer.value?.scrollTo({ top: scrollContainer.value.scrollHeight, behavior: 'smooth' })
}

watch(models, () => {
  if (!selectedModel.value && chatModels.value.length) selectedModel.value = chatModels.value[0].id
}, { immediate: true })

watch(tasks, () => {
  void nextTick(() => scrollContainer.value?.scrollTo({ top: scrollContainer.value.scrollHeight, behavior: 'smooth' }))
})

onMounted(() => {
  void refresh().then(() => {
    if (!selectedModel.value && chatModels.value.length) selectedModel.value = chatModels.value[0].id
    trackExistingTasks()
  })
})
</script>
