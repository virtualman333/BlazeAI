<template>
  <div class="flex flex-col gap-4">
    <!-- 顶部：模式切换 + 积分 -->
    <div class="flex items-center justify-between">
      <div>
        <h1 class="text-[22px] font-semibold tracking-tight text-gray-900">创作中心</h1>
        <p class="mt-1 text-[13px] text-gray-500">选择模型，填写参数，实时查看生成结果</p>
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
      <div class="bg-white border border-gray-200 rounded-xl p-5 sticky top-4">
        <!-- 创作类型 -->
        <div class="mb-5">
          <label class="block text-xs font-medium text-gray-500 mb-2">创作类型</label>
          <div class="grid grid-cols-2 gap-2">
            <button
              v-for="k in ['image', 'video'] as const"
              :key="k"
              class="py-2 rounded-lg text-sm font-medium border transition-colors"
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
          <label class="block text-xs font-medium text-gray-500 mb-2">生成模型</label>
          <div class="space-y-2 max-h-48 overflow-y-auto pr-1">
            <button
              v-for="m in filteredModels"
              :key="m.id"
              :disabled="!m.available"
              class="w-full text-left px-3 py-2.5 rounded-lg border transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              :class="selectedModel === m.id
                ? 'border-gray-900 bg-gray-50 ring-1 ring-gray-900'
                : 'border-gray-200 hover:border-gray-400'"
              @click="selectModel(m.id)"
            >
              <div class="flex items-center justify-between gap-2">
                <span class="text-sm font-medium text-gray-800 truncate">{{ m.label }}</span>
                <span class="flex items-center gap-1.5 shrink-0">
                  <span v-if="m.credits !== null" class="text-[10px] px-1.5 py-0.5 rounded bg-amber-50 text-amber-700">
                    {{ m.credits }} 积分
                  </span>
                  <span class="text-[10px] px-1.5 py-0.5 rounded bg-gray-100 text-gray-500">{{ m.provider }}</span>
                </span>
              </div>
              <p class="mt-0.5 text-xs text-gray-400 truncate">
                {{ m.available ? m.description : '上游未启用或未配置，暂不可用' }}
              </p>
            </button>
            <div v-if="!filteredModels.length" class="text-xs text-gray-400 py-3">
              暂无可用模型，请联系管理员在「管理端 · 模型库」上架
            </div>
          </div>
        </div>

        <!-- 动态表单 -->
        <div class="mb-5 pt-4 border-t border-gray-100">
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

        <!-- 参数摘要 + 生成按钮 -->
        <div v-if="paramSummary" class="mb-3 text-[11px] text-gray-500">
          {{ paramSummary }}
        </div>
        <button
          :disabled="loading || !models.length"
          class="w-full py-3 rounded-lg bg-gray-900 text-white text-sm font-medium hover:bg-gray-800 disabled:opacity-40 disabled:cursor-not-allowed"
          @click="handleSubmit"
        >
          {{ loading ? '提交中...' : '开始生成' }}
        </button>
        <p v-if="error" class="mt-3 text-xs text-red-600">{{ error }}</p>

        <!-- 提示词指南 -->
        <details class="mt-5 pt-4 border-t border-gray-100">
          <summary class="text-xs font-medium text-gray-500 cursor-pointer select-none">提示词指南</summary>
          <p class="mt-2 text-xs leading-relaxed text-gray-400">
            主体与构图 → 风格与媒介 → 光线与色彩 → 细节与质感。不想出现的内容写进负面提示词；先写清主体与风格，再补细节，避免堆砌。
          </p>
        </details>
      </div>

      <!-- 右：任务结果 -->
      <div class="min-w-0">
        <div class="flex items-center gap-3 mb-4">
          <div class="flex p-1 rounded-xl bg-white border border-gray-200/80 shadow-panel w-max">
            <button
              v-for="t in ['results', 'history'] as const"
              :key="t"
              class="h-8 px-3.5 rounded-lg text-[12.5px] transition-colors"
              :class="resultTab === t ? 'bg-gray-900 text-white shadow-sm' : 'text-gray-500 hover:text-gray-900 hover:bg-gray-50'"
              @click="resultTab = t"
            >
              {{ t === 'results' ? '生成结果' : '历史任务' }}
            </button>
          </div>
          <span class="ml-auto text-[11.5px] text-gray-400">{{ tasks.length }} 个任务</span>
        </div>

        <!-- 历史任务列表 -->
        <div v-if="resultTab === 'history'" class="space-y-2">
          <div
            v-for="task in tasks"
            :key="task.task_id"
            class="bg-white border border-gray-200/80 rounded-xl shadow-panel p-4"
          >
            <div class="flex items-center justify-between text-sm">
              <span class="text-gray-700">{{ task.kind === 'video' ? '视频' : '图片' }} · {{ statusText(task.status) }}</span>
              <span class="text-gray-400">{{ task.progress }}%</span>
            </div>
            <div class="mt-2 h-1.5 bg-gray-100 rounded-full overflow-hidden">
              <div class="h-full bg-gray-900 transition-all" :style="{ width: `${task.progress}%` }" />
            </div>
            <p class="mt-2 text-xs text-gray-400 truncate">{{ task.task_id }}</p>
          </div>
          <div v-if="!tasks.length" class="text-sm text-gray-400 py-8 text-center">暂无任务</div>
        </div>

        <!-- 结果瀑布流 -->
        <div v-else>
          <div class="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-4 gap-3">
            <div
              v-for="task in tasks"
              :key="task.task_id"
              class="bg-white border border-gray-200/80 rounded-xl shadow-panel overflow-hidden group"
            >
              <div class="relative aspect-square bg-gray-100 flex items-center justify-center overflow-hidden">
                <img
                  v-if="assetOf(task) && isImage(assetOf(task)!)"
                  :src="assetOf(task)!.url"
                  :alt="assetOf(task)!.name"
                  class="w-full h-full object-cover"
                />
                <video
                  v-else-if="assetOf(task) && isVideo(assetOf(task)!)"
                  :src="assetOf(task)!.url"
                  controls
                  class="w-full h-full object-cover"
                />
                <div v-else-if="isRunning(task)" class="text-center px-3">
                  <div class="text-2xl font-light text-gray-300">{{ task.progress }}%</div>
                  <p class="mt-1 text-xs text-gray-400">{{ statusText(task.status) }}</p>
                  <div class="mt-2 h-1 bg-gray-200 rounded-full overflow-hidden w-24 mx-auto">
                    <div class="h-full bg-gray-900 transition-all" :style="{ width: `${task.progress}%` }" />
                  </div>
                </div>
                <div v-else class="text-xs text-gray-400 px-3 text-center">
                  {{ task.error || '等待生成' }}
                </div>
                <button
                  v-if="assetOf(task)"
                  class="absolute inset-x-0 bottom-0 py-2 bg-gray-900/80 text-white text-xs opacity-0 group-hover:opacity-100 transition-opacity"
                  @click="reuse(task)"
                >
                  一键同款
                </button>
              </div>
              <div class="p-2.5">
                <p class="text-xs text-gray-600 truncate">{{ promptOf(task) }}</p>
                <p class="mt-1 text-[10px] text-gray-400">{{ kindText(task.kind) }} · {{ statusText(task.status) }}</p>
              </div>
            </div>
          </div>
          <div
            v-if="!tasks.length"
            class="min-h-[420px] rounded-xl border border-dashed border-gray-200 bg-white/60 flex flex-col items-center justify-center text-center px-8"
          >
            <span class="w-11 h-11 rounded-xl bg-gray-100 grid place-items-center text-gray-400">
              <svg viewBox="0 0 24 24" class="w-5 h-5" fill="none">
                <rect x="3.5" y="5" width="17" height="14" rx="2.5" stroke="currentColor" stroke-width="1.4" />
                <circle cx="9" cy="10" r="1.6" stroke="currentColor" stroke-width="1.4" />
                <path d="m5 17 4.2-4.2a1.6 1.6 0 0 1 2.2 0L20 20" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" />
              </svg>
            </span>
            <div class="mt-3 text-[13px] font-medium text-gray-700">还没有生成结果</div>
            <div class="mt-1 text-[11.5px] text-gray-400">在左侧选择模型并填写提示词，结果会出现在这里</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import ModelForm from '@/components/ModelForm.vue'
import { useGeneration } from '@/composables/useGeneration'
import { defaultValues, getModelSpec } from '@/config/models'
import type { GenerationTask } from '@/types/api'
import type { AssetOut } from '@/types/asset'

const { models, balance, tasks, assets, loading, error, refresh, submit, trackExistingTasks } = useGeneration()

const kind = ref<'image' | 'video'>('image')
const selectedModel = ref('')
const formValues = ref<Record<string, string | number | boolean>>({})
const resultTab = ref<'results' | 'history'>('results')

const filteredModels = computed(() =>
  models.value.filter((m) => m.kind === kind.value),
)

const currentOption = computed(() =>
  filteredModels.value.find((m) => m.id === selectedModel.value),
)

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
  const result = await submit({ kind: kind.value, prompt: String(prompt ?? ''), model: selectedModel.value, params })
  if (result) resultTab.value = 'results'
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

function isRunning(task: GenerationTask) {
  return task.status === 'pending' || task.status === 'running'
}

function statusText(status: string) {
  return { pending: '排队中', running: '生成中', succeeded: '已完成', failed: '失败' }[status] ?? status
}

function kindText(kind: string) {
  return { image: '图片', video: '视频', image3d: '3D', world: '世界', agent: 'Agent' }[kind] ?? kind
}

function promptOf(task: GenerationTask) {
  const meta = assetOf(task)?.meta
  return meta?.prompt ? String(meta.prompt) : task.task_id
}

function reuse(task: GenerationTask) {
  const asset = assetOf(task)
  const prompt = asset?.meta?.prompt
  if (prompt) formValues.value = { ...formValues.value, prompt: String(prompt) }
}

// 模型列表加载后默认选中第一个图片模型
watch(models, () => {
  if (!selectedModel.value) switchKind(kind.value)
}, { immediate: true })

onMounted(() => {
  void refresh().then(() => {
    if (!selectedModel.value) switchKind(kind.value)
    trackExistingTasks()
  })
})
</script>
