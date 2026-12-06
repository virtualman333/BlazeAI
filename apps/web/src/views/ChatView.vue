<template>
  <div class="flex flex-col h-[calc(100vh-8rem)]">
    <!-- 顶部：模式切换 + 模型选择 + 积分 -->
    <div class="flex items-end justify-between gap-4 pb-4 border-b border-gray-200/80">
      <div>
        <h1 class="text-[22px] font-semibold tracking-tight text-gray-900">对话创作</h1>
        <p class="mt-1 text-[13px] text-gray-500">像聊天一样描述需求，结果以消息卡片呈现</p>
      </div>
      <div class="flex items-center gap-2.5">
        <div class="flex p-1 rounded-xl bg-white border border-gray-200/80 shadow-panel">
          <span class="h-8 px-3 rounded-lg bg-gray-900 text-white text-[12.5px] inline-flex items-center shadow-sm">
            对话式
          </span>
          <RouterLink
            to="/create"
            class="h-8 px-3 rounded-lg text-[12.5px] text-gray-500 hover:text-gray-900 hover:bg-gray-50 transition-colors inline-flex items-center"
          >
            任务式
          </RouterLink>
        </div>
        <select
          v-model="selectedModel"
          class="h-9 appearance-none rounded-lg border border-gray-200/80 bg-white pl-3 pr-8 text-[12.5px] text-gray-700 shadow-panel max-w-[220px] outline-none transition-colors focus:border-gray-900"
          style="
            background-image: url('data:image/svg+xml;utf8,<svg xmlns=%22http://www.w3.org/2000/svg%22 width=%2216%22 height=%2216%22 viewBox=%220 0 24 24%22 fill=%22none%22 stroke=%22%239ca3af%22 stroke-width=%222%22 stroke-linecap=%22round%22 stroke-linejoin=%22round%22><path d=%22m6 9 6 6 6-6%22/></svg>');
            background-repeat: no-repeat;
            background-position: right 10px center;
          "
        >
          <option v-for="m in chatModels" :key="m.id" :value="m.id">
            {{ m.label }}{{ m.credits !== null ? ` · ${m.credits} 积分` : '' }}
          </option>
        </select>
        <div class="h-9 flex items-center gap-1.5 px-3 rounded-lg border border-gray-200/80 bg-white shadow-panel">
          <span class="text-[11px] text-gray-500">积分</span>
          <span class="text-[12.5px] font-mono font-medium text-gray-900 tabular-nums">{{ balance }}</span>
        </div>
      </div>
    </div>

    <!-- 消息流 -->
    <div ref="scrollContainer" class="flex-1 overflow-y-auto py-6">
      <div class="max-w-[880px] mx-auto h-full space-y-6">
        <div v-if="!tasks.length" class="h-full flex flex-col items-center justify-center text-center">
          <span class="w-12 h-12 rounded-2xl bg-white border border-gray-200/80 shadow-panel grid place-items-center text-gray-400">
            <svg viewBox="0 0 24 24" class="w-5 h-5" fill="none">
              <path
                d="m12 3.5 1.9 4.6L18.5 10l-4.6 1.9L12 16.5l-1.9-4.6L5.5 10l4.6-1.9L12 3.5Z"
                stroke="currentColor"
                stroke-width="1.4"
                stroke-linejoin="round"
              />
            </svg>
          </span>
          <h2 class="mt-4 text-[15px] font-medium text-gray-800">开始创作</h2>
          <p class="mt-1.5 text-[12.5px] text-gray-400">描述你想要的图片或视频，例如「赛博朋克风格的城市夜景」</p>
        </div>

        <div v-for="task in tasks" :key="task.task_id" class="space-y-4">
          <!-- 用户消息 -->
          <div class="flex justify-end">
            <div class="max-w-[75%] bg-gray-900 text-white rounded-2xl rounded-tr-md px-4 py-3 shadow-sm">
              <p class="text-[13px] leading-relaxed whitespace-pre-wrap">{{ promptOf(task) }}</p>
              <p class="mt-1.5 text-[10px] text-gray-400 text-right">{{ kindText(task.kind) }} · {{ selectedModel }}</p>
            </div>
          </div>

          <!-- 助手消息：任务卡片 -->
          <div class="flex justify-start">
            <div class="max-w-[85%] bg-white border border-gray-200/80 rounded-2xl rounded-tl-md px-4 py-3 shadow-panel">
            <div class="flex items-center gap-2 mb-3">
              <BrandLogo :size="16" />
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
            <p v-else class="text-[12.5px] text-gray-400">任务已提交，等待处理…</p>
          </div>
        </div>
        </div>
      </div>
    </div>

    <!-- 输入区 -->
    <div class="pt-4 border-t border-gray-200/80">
      <div class="max-w-[880px] mx-auto">
        <div
          class="flex items-end gap-3 bg-white border border-gray-200/80 rounded-xl p-2.5 shadow-panel transition-all focus-within:border-gray-300 focus-within:ring-4 focus-within:ring-gray-900/[0.04]"
        >
          <textarea
            v-model="prompt"
            rows="2"
            placeholder="描述你想生成的内容…"
            class="flex-1 resize-none outline-none text-[13px] leading-relaxed text-gray-800 bg-transparent px-1.5 py-1.5 max-h-32"
            @keydown.enter.exact.prevent="handleSubmit"
          />
          <button
            :disabled="loading || !prompt.trim()"
            class="h-9 px-4 rounded-lg bg-gray-900 text-white text-[12.5px] font-medium hover:bg-gray-800 disabled:opacity-40 disabled:cursor-not-allowed transition-colors shrink-0"
            @click="handleSubmit"
          >
            {{ loading ? '提交中' : '发送' }}
          </button>
        </div>
        <p class="mt-2 text-[10.5px] text-gray-400 text-center">
          Enter 发送 · Shift+Enter 换行 · 支持图片与视频生成
        </p>
        <p v-if="error" class="mt-1 text-[11px] text-red-600 text-center">{{ error }}</p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import { useGeneration } from '@/composables/useGeneration'
import BrandLogo from '@/components/BrandLogo.vue'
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

function kindText(kind: string) {
  return { image: '图片', video: '视频', image3d: '3D', world: '世界', agent: 'Agent' }[kind] ?? kind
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
