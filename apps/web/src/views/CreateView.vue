<template>
  <div class="flex flex-col gap-4">
    <!-- 顶部：模式切换 + 积分 -->
    <div class="flex items-center justify-between">
      <div>
        <h1 class="text-[22px] font-semibold tracking-tight text-gray-900">创作中心</h1>
        <p class="mt-1 text-[13px] text-gray-500">左侧填写参数提交，右侧队列实时显示进度与结果</p>
      </div>
      <div class="flex items-center gap-3">
        <div class="flex p-1 rounded-xl bg-white border border-gray-200/80 shadow-panel">
          <RouterLink
            to="/chat"
            class="h-8 px-3 rounded-lg text-[12.5px] text-gray-500 hover:text-gray-900 hover:bg-gray-50 transition-colors inline-flex items-center"
          >
            对话式
          </RouterLink>
          <span class="h-8 px-3 rounded-lg bg-gray-900 text-white text-[12.5px] inline-flex items-center shadow-sm">任务式</span>
        </div>
        <div class="h-9 flex items-center gap-1.5 px-3 rounded-lg border border-gray-200/80 bg-white shadow-panel">
          <span class="text-[11px] text-gray-500">积分</span>
          <span class="text-[12.5px] font-mono font-medium text-gray-900 tabular-nums">{{ balance }}</span>
        </div>
      </div>
    </div>

    <div class="grid grid-cols-1 lg:grid-cols-[minmax(340px,400px)_1fr] gap-5 items-start">
      <!-- 左：任务表单 -->
      <div class="surface p-5 sticky top-4">
        <!-- 创作类型 -->
        <div class="mb-5">
          <label class="block text-[11.5px] font-medium text-gray-500 mb-2">创作类型</label>
          <div class="grid grid-cols-2 gap-2">
            <button
              v-for="k in ['image', 'video'] as const"
              :key="k"
              class="h-9 rounded-lg text-[12.5px] font-medium border transition-colors"
              :class="kind === k
                ? 'bg-gray-900 text-white border-gray-900'
                : 'bg-white text-gray-600 border-gray-200 hover:border-gray-400'"
              @click="switchKind(k)"
            >
              {{ k === 'image' ? '图片生成' : '视频生成' }}
            </button>
          </div>
        </div>

        <!-- 模型选择 -->
        <div class="mb-5">
          <div class="flex items-center justify-between mb-2">
            <label class="text-[11.5px] font-medium text-gray-500">生成模型</label>
            <span class="text-[10.5px] text-gray-400">{{ filteredModels.length }} 个可选</span>
          </div>
          <div class="space-y-1.5 max-h-52 overflow-y-auto pr-1">
            <button
              v-for="m in filteredModels"
              :key="m.id"
              :disabled="!m.available"
              class="w-full text-left px-3 py-2 rounded-lg border transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              :class="selectedModel === m.id
                ? 'border-gray-900 bg-gray-50 ring-1 ring-gray-900'
                : 'border-gray-200 hover:border-gray-400'"
              @click="selectModel(m.id)"
            >
              <div class="flex items-center justify-between gap-2">
                <span class="text-[12.5px] font-medium text-gray-800 truncate">{{ m.label }}</span>
                <span class="flex items-center gap-1.5 shrink-0">
                  <span v-if="m.credits !== null" class="text-[10px] px-1.5 py-0.5 rounded bg-amber-50 text-amber-700">
                    {{ m.credits }} 积分
                  </span>
                  <span class="text-[10px] px-1.5 py-0.5 rounded bg-gray-100 text-gray-500">{{ m.provider }}</span>
                </span>
              </div>
              <p class="mt-0.5 text-[11px] text-gray-400 truncate">
                {{ m.available ? m.description : '上游未启用或未配置，暂不可用' }}
              </p>
            </button>
            <div v-if="!filteredModels.length" class="text-[11.5px] text-gray-400 py-3">
              暂无可用模型，请联系管理员在「管理端 · 模型库」上架
            </div>
          </div>
        </div>

        <!-- 动态表单 -->
        <div class="mb-4 pt-4 border-t border-gray-100">
          <ModelForm :spec="spec" v-model="formValues">
            <template #after-field="{ field }">
              <div
                v-if="field.key === 'prompt'"
                class="mt-1.5 flex items-center justify-between text-[11px] text-gray-400"
              >
                <span class="tabular-nums">{{ (formValues.prompt as string || '').length }} / 10000</span>
                <button class="hover:text-gray-700 transition-colors" @click="clearPrompt">清空</button>
              </div>
            </template>
          </ModelForm>
        </div>

        <!-- 参数摘要 + 提交 -->
        <div class="flex items-center justify-between gap-3">
          <span class="text-[11px] text-gray-500 truncate">{{ paramSummary || '按模型默认参数生成' }}</span>
          <span v-if="runningCount" class="text-[10.5px] text-gray-400 shrink-0">{{ runningCount }} 个进行中</span>
        </div>
        <button
          :disabled="loading || !models.length"
          class="mt-3 w-full h-11 rounded-lg bg-gray-900 text-white text-[13px] font-medium hover:bg-gray-800 disabled:opacity-40 disabled:cursor-not-allowed transition-colors flex items-center justify-center gap-2"
          @click="handleSubmit"
        >
          <svg v-if="loading" class="w-4 h-4 animate-spin" viewBox="0 0 24 24" fill="none">
            <circle cx="12" cy="12" r="8" stroke="currentColor" stroke-width="2.4" stroke-opacity="0.25" />
            <path d="M12 4a8 8 0 0 1 8 8" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" />
          </svg>
          {{ loading ? '提交中…' : '加入队列' }}
        </button>
        <p v-if="error" class="mt-3 text-[11.5px] text-red-600">{{ error }}</p>

        <!-- 提示词指南 -->
        <details class="mt-4 pt-4 border-t border-gray-100">
          <summary class="text-[11.5px] font-medium text-gray-500 cursor-pointer select-none">提示词指南</summary>
          <p class="mt-2 text-[11.5px] leading-relaxed text-gray-400">
            主体与构图 → 风格与媒介 → 光线与色彩 → 细节与质感。不想出现的内容写进负面提示词；先写清主体与风格，再补细节，避免堆砌。
          </p>
        </details>
      </div>

      <!-- 右：任务队列 -->
      <section class="surface overflow-hidden min-w-0">
        <header class="px-4 h-12 flex items-center gap-3 border-b border-gray-100">
          <h2 class="text-[13px] font-medium text-gray-900">任务队列</h2>
          <span class="text-[11px] text-gray-400">{{ tasks.length }} 个任务</span>
          <div class="ml-auto flex items-center gap-1 p-1 rounded-lg bg-gray-50 border border-gray-200/70">
            <button
              v-for="f in filters"
              :key="f.key"
              class="h-7 px-2.5 rounded-md text-[11.5px] transition-colors inline-flex items-center gap-1"
              :class="queueFilter === f.key ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-500 hover:text-gray-900'"
              @click="queueFilter = f.key"
            >
              {{ f.label }}
              <span class="text-[10px] tabular-nums" :class="queueFilter === f.key ? 'text-gray-500' : 'text-gray-400'">
                {{ f.count }}
              </span>
            </button>
          </div>
        </header>

        <div v-if="queue.length" class="divide-y divide-gray-100">
          <div
            v-for="task in queue"
            :key="task.task_id"
            class="px-4 py-3 flex items-center gap-3 hover:bg-gray-50/70 transition-colors"
            :class="isRunning(task) ? 'bg-sky-50/30' : ''"
          >
            <!-- 缩略图 / 进度 -->
            <button
              class="relative w-14 h-14 rounded-lg overflow-hidden bg-gray-100 border border-gray-200/70 shrink-0 grid place-items-center"
              :class="assetOf(task) ? 'cursor-zoom-in' : 'cursor-default'"
              :title="assetOf(task) ? '查看大图' : ''"
              @click="assetOf(task) && (preview = task)"
            >
              <img
                v-if="assetOf(task) && isImage(assetOf(task)!) && !isBroken(assetOf(task)!)"
                :src="assetOf(task)!.url"
                :alt="assetOf(task)!.name"
                class="w-full h-full object-cover"
                loading="lazy"
                @error="markBroken(assetOf(task)!)"
              />
              <video
                v-else-if="assetOf(task) && isVideo(assetOf(task)!) && !isBroken(assetOf(task)!)"
                :src="assetOf(task)!.url"
                muted
                playsinline
                class="w-full h-full object-cover"
                @error="markBroken(assetOf(task)!)"
              />
              <span v-else-if="isRunning(task)" class="text-[11px] font-mono text-gray-500 tabular-nums">
                {{ task.progress }}%
              </span>
              <svg v-else-if="task.status === 'failed'" viewBox="0 0 24 24" class="w-5 h-5 text-red-400" fill="none">
                <circle cx="12" cy="12" r="8" stroke="currentColor" stroke-width="1.5" />
                <path d="M12 8v5M12 16h.01" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" />
              </svg>
              <span v-else class="text-[10px] text-gray-400">
                {{ isBroken(assetOf(task)!) ? '无法预览' : '等待' }}
              </span>
            </button>

            <!-- 主体信息 -->
            <div class="min-w-0 flex-1">
              <p
                class="text-[12.5px] truncate"
                :class="hasPrompt(task) ? 'text-gray-800' : 'text-gray-400 italic'"
                :title="promptOf(task)"
              >
                {{ promptOf(task) }}
              </p>
              <div class="mt-1 flex items-center gap-1.5 text-[10.5px] text-gray-400">
                <span>{{ kindText(task.kind) }}</span>
                <span v-if="modelOf(task)">· {{ modelOf(task) }}</span>
                <span>· {{ fromNow(task.created_at) }}</span>
                <span class="font-mono text-gray-300">{{ task.task_id.slice(0, 8) }}</span>
              </div>
              <div v-if="isRunning(task)" class="mt-2 h-1 rounded-full bg-gray-100 overflow-hidden">
                <div class="h-full bg-gray-900 transition-all" :style="{ width: `${task.progress}%` }" />
              </div>
              <p
                v-else-if="task.status === 'failed' && task.error"
                class="mt-1 text-[10.5px] text-red-500 truncate"
                :title="task.error"
              >
                {{ task.error }}
              </p>
            </div>

            <!-- 状态与操作 -->
            <div class="flex items-center gap-2 shrink-0">
              <span class="text-[10.5px] px-2 py-0.5 rounded-full" :class="statusTone(task.status)">
                {{ statusText(task.status) }}
              </span>
              <button
                class="h-7 px-2 rounded-md border border-gray-200 text-[11px] text-gray-600 hover:bg-white hover:border-gray-300 transition-colors"
                title="把这条任务的提示词填回左侧表单"
                @click="reuse(task)"
              >
                同款
              </button>
            </div>
          </div>
        </div>

        <div v-else class="py-16 px-6 text-center">
          <span class="mx-auto w-11 h-11 rounded-xl bg-gray-50 border border-gray-200/70 grid place-items-center text-gray-400">
            <svg viewBox="0 0 24 24" class="w-5 h-5" fill="none">
              <path d="M4 7h16M4 12h16M4 17h10" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />
            </svg>
          </span>
          <p class="mt-3 text-[13px] font-medium text-gray-700">
            {{ queueFilter === 'all' ? '队列是空的' : '这个筛选下没有任务' }}
          </p>
          <p class="mt-1 text-[11.5px] text-gray-400">
            {{ queueFilter === 'all' ? '在左侧选择模型并填写提示词，提交后会出现在这里并实时显示进度' : '切回「全部」可以看到其它任务' }}
          </p>
        </div>
      </section>
    </div>

    <!-- 大图预览 -->
    <div
      v-if="preview && assetOf(preview)"
      class="fixed inset-0 z-50 bg-black/70 backdrop-blur-[2px] flex items-center justify-center p-6"
      @click.self="preview = null"
    >
      <div class="relative w-[min(920px,92vw)] max-h-[88vh] flex flex-col rounded-2xl bg-white overflow-hidden shadow-lift animate-rise">
        <div class="px-4 h-11 flex items-center justify-between gap-3 border-b border-gray-100">
          <span class="text-[12.5px] text-gray-700 truncate">{{ promptOf(preview) }}</span>
          <div class="flex items-center gap-2 shrink-0">
            <a
              :href="assetOf(preview)!.url"
              target="_blank"
              rel="noopener"
              class="h-7 px-2.5 rounded-md border border-gray-200 text-[11px] text-gray-600 hover:bg-gray-50 inline-flex items-center"
            >
              打开原文件
            </a>
            <button
              class="w-7 h-7 rounded-md text-gray-400 hover:text-gray-900 hover:bg-gray-100 grid place-items-center"
              @click="preview = null"
            >
              <svg viewBox="0 0 24 24" class="w-4 h-4" fill="none">
                <path d="m6 6 12 12M18 6 6 18" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" />
              </svg>
            </button>
          </div>
        </div>
        <div class="bg-gray-950 grid place-items-center overflow-auto min-h-[360px]">
          <img
            v-if="isImage(assetOf(preview)!)"
            :src="assetOf(preview)!.url"
            :alt="assetOf(preview)!.name"
            class="max-h-[72vh] w-auto object-contain"
            @error="markBroken(assetOf(preview)!)"
          />
          <video
            v-else-if="isVideo(assetOf(preview)!)"
            :src="assetOf(preview)!.url"
            controls
            autoplay
            class="max-h-[72vh] w-auto"
            @error="markBroken(assetOf(preview)!)"
          />
          <div v-else class="text-center px-6 py-16">
            <p class="text-[13px] text-gray-300">这个文件无法在浏览器里预览</p>
            <a
              :href="assetOf(preview)!.url"
              target="_blank"
              rel="noopener"
              class="mt-3 inline-flex h-8 px-3 items-center rounded-lg bg-white/10 text-[12px] text-white hover:bg-white/15"
            >
              打开原文件
            </a>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import ModelForm from '@/components/ModelForm.vue'
import { useGeneration } from '@/composables/useGeneration'
import { defaultValues, getModelSpec } from '@/config/models'
import type { GenerationTask, TaskStatus } from '@/types/api'
import type { AssetOut } from '@/types/asset'

const { models, balance, tasks, assets, loading, error, refresh, submit, trackExistingTasks } = useGeneration()

const kind = ref<'image' | 'video'>('image')
const selectedModel = ref('')
const formValues = ref<Record<string, string | number | boolean>>({})
const queueFilter = ref<'all' | 'running' | 'succeeded' | 'failed'>('all')
const preview = ref<GenerationTask | null>(null)
/** 加载失败的资产 id：裂图比占位更糟，失败就显示占位并保留「打开原文件」。 */
const brokenAssets = ref<Set<number>>(new Set())

/** 本次会话提交的提示词与模型：任务本身不带这两个字段，资产里也未必有。 */
const sessionMeta = ref<Record<string, { prompt: string; model: string }>>({})

const filteredModels = computed(() => models.value.filter((m) => m.kind === kind.value))

const currentOption = computed(() => filteredModels.value.find((m) => m.id === selectedModel.value))

const spec = computed(() =>
  getModelSpec(
    selectedModel.value || 'stub-v1',
    kind.value,
    currentOption.value?.formSchema,
    currentOption.value?.label,
    currentOption.value?.description,
  ),
)

const paramSummary = computed(() => {
  const v = formValues.value
  const parts: string[] = []
  if (v.size) parts.push(String(v.size).length > 12 ? '4K' : String(v.size))
  if (v.aspect_ratio) parts.push(String(v.aspect_ratio))
  if (v.frames) parts.push(Number(v.frames) > 121 ? '10s' : '5s')
  return parts.join(' · ')
})

const runningCount = computed(() => tasks.value.filter(isRunning).length)

const counts = computed(() => ({
  all: tasks.value.length,
  running: runningCount.value,
  succeeded: tasks.value.filter((t) => t.status === 'succeeded').length,
  failed: tasks.value.filter((t) => t.status === 'failed').length,
}))

const filters = computed(() => [
  { key: 'all' as const, label: '全部', count: counts.value.all },
  { key: 'running' as const, label: '进行中', count: counts.value.running },
  { key: 'succeeded' as const, label: '已完成', count: counts.value.succeeded },
  { key: 'failed' as const, label: '失败', count: counts.value.failed },
])

const queue = computed(() => {
  const filtered = tasks.value.filter((t) => {
    if (queueFilter.value === 'all') return true
    if (queueFilter.value === 'running') return isRunning(t)
    return t.status === queueFilter.value
  })
  // 进行中的排前面，其余按时间倒序：刚提交的任务永远在最上面
  return [...filtered].sort((a, b) => {
    const ra = isRunning(a) ? 0 : 1
    const rb = isRunning(b) ? 0 : 1
    if (ra !== rb) return ra - rb
    return new Date(b.created_at).getTime() - new Date(a.created_at).getTime()
  })
})

function isRunning(task: GenerationTask) {
  return task.status === 'pending' || task.status === 'running'
}

function assetOf(task: GenerationTask): AssetOut | undefined {
  return assets.value.find((a) => a.task_id === task.task_id)
}

function isImage(asset: AssetOut) {
  return asset.mime_type?.startsWith('image/') ?? false
}

function isVideo(asset: AssetOut) {
  return asset.mime_type?.startsWith('video/') ?? false
}

function markBroken(asset: AssetOut) {
  if (brokenAssets.value.has(asset.id)) return
  const next = new Set(brokenAssets.value)
  next.add(asset.id)
  brokenAssets.value = next
}

function isBroken(asset: AssetOut) {
  return brokenAssets.value.has(asset.id)
}

function hasPrompt(task: GenerationTask) {
  return promptOf(task) !== '（提示词未记录）'
}

function promptOf(task: GenerationTask) {
  const local = sessionMeta.value[task.task_id]
  if (local?.prompt) return local.prompt
  const meta = assetOf(task)?.meta
  if (meta?.prompt) return String(meta.prompt)
  if (meta?.revised_prompt) return String(meta.revised_prompt)
  return '（提示词未记录）'
}

function modelOf(task: GenerationTask) {
  const local = sessionMeta.value[task.task_id]
  if (local?.model) return local.model
  const result = task.result as { model?: string } | null
  return result?.model ?? ''
}

function statusText(status: string) {
  return { pending: '排队中', running: '生成中', succeeded: '已完成', failed: '失败' }[status] ?? status
}

const STATUS_TONE: Record<TaskStatus, string> = {
  pending: 'bg-gray-100 text-gray-500',
  running: 'bg-sky-50 text-sky-600',
  succeeded: 'bg-emerald-50 text-emerald-600',
  failed: 'bg-red-50 text-red-600',
}

function statusTone(status: TaskStatus) {
  return STATUS_TONE[status] ?? 'bg-gray-100 text-gray-500'
}

function kindText(kind: string) {
  return { image: '图片', video: '视频', image3d: '3D', world: '世界', agent: 'Agent' }[kind] ?? kind
}

function fromNow(value: string) {
  const time = new Date(value).getTime()
  if (Number.isNaN(time)) return ''
  const mins = Math.floor((Date.now() - time) / 60000)
  if (mins < 1) return '刚刚'
  if (mins < 60) return `${mins} 分钟前`
  const hours = Math.floor(mins / 60)
  if (hours < 24) return `${hours} 小时前`
  return `${Math.floor(hours / 24)} 天前`
}

function selectModel(id: string) {
  selectedModel.value = id
  formValues.value = defaultValues(spec.value)
}

function switchKind(k: 'image' | 'video') {
  kind.value = k
  const first = filteredModels.value.find((m) => m.available) ?? filteredModels.value[0]
  selectedModel.value = first?.id ?? ''
  formValues.value = defaultValues(spec.value)
}

function clearPrompt() {
  formValues.value = { ...formValues.value, prompt: '' }
}

async function handleSubmit() {
  const v = formValues.value
  const { prompt, image_urls, ...params } = v
  const promptText = String(prompt ?? '')
  const model = selectedModel.value
  const result = await submit({ kind: kind.value, prompt: promptText, model, params })
  if (result) {
    sessionMeta.value = { ...sessionMeta.value, [result.task_id]: { prompt: promptText, model } }
    // 新任务在队首，筛选停在「失败/已完成」上会看不到它
    if (queueFilter.value !== 'all' && queueFilter.value !== 'running') queueFilter.value = 'all'
  }
}

function reuse(task: GenerationTask) {
  const asset = assetOf(task)
  const prompt = sessionMeta.value[task.task_id]?.prompt ?? asset?.meta?.prompt
  if (prompt) formValues.value = { ...formValues.value, prompt: String(prompt) }
}

function onKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape') preview.value = null
}

watch(models, () => {
  if (!selectedModel.value) switchKind(kind.value)
}, { immediate: true })

onMounted(() => {
  window.addEventListener('keydown', onKeydown)
  void refresh().then(() => {
    if (!selectedModel.value) switchKind(kind.value)
    trackExistingTasks()
  })
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
})
</script>
