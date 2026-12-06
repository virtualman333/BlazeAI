<template>
  <div class="flex flex-col gap-4">
    <div class="flex items-end justify-between gap-4">
      <div>
        <h1 class="text-[22px] font-semibold tracking-tight text-gray-900">Agents 模式</h1>
        <p class="mt-1 text-[13px] text-gray-500">
          给一个目标，Agent 拆解步骤并依次生成图片 / 视频 / 3D 模型 / 可漫游场景
        </p>
      </div>
      <RouterLink
        to="/agent/scenes"
        class="h-9 px-3 inline-flex items-center gap-1.5 rounded-lg border border-gray-200/80 bg-white text-[12px] text-gray-600 hover:bg-gray-50 shrink-0"
      >
        3D 场景编排
      </RouterLink>
    </div>

    <div class="grid grid-cols-1 lg:grid-cols-[minmax(360px,440px)_1fr] gap-5 items-start">
      <!-- 左：目标与计划 -->
      <div class="surface p-5 sticky top-4 flex flex-col gap-5">
        <div>
          <label class="block text-[11.5px] font-medium text-gray-500 mb-2">创作目标</label>
          <textarea
            v-model="goal"
            rows="4"
            placeholder="例如：做一段赛博朋克风格的雨夜城市短片，先出关键帧再让镜头推进"
            class="w-full rounded-lg border border-gray-200 px-3 py-2.5 text-[13px] leading-relaxed text-gray-900 placeholder:text-gray-400 outline-none focus:border-gray-900 focus:ring-4 focus:ring-gray-900/[0.06] resize-none"
          />
          <div class="mt-2 flex flex-wrap gap-1.5">
            <button
              v-for="example in examples"
              :key="example"
              class="text-[11px] px-2 py-1 rounded-full border border-gray-200 text-gray-500 hover:border-gray-400 hover:text-gray-700"
              @click="goal = example"
            >
              {{ example }}
            </button>
          </div>
        </div>

        <div>
          <div class="flex items-center justify-between mb-2">
            <label class="text-[11.5px] font-medium text-gray-500">驱动 LLM</label>
            <span class="text-[10.5px] text-gray-400">负责拆解目标与写提示词</span>
          </div>
          <select
            v-model="llmModel"
            class="w-full h-10 rounded-lg border border-gray-200 px-2.5 text-[12.5px] bg-white outline-none focus:border-gray-900"
          >
            <option :value="null">不用 LLM（按规则拆解）</option>
            <option v-for="m in llmModels" :key="m.model" :value="m.model">
              {{ m.label }}（{{ m.upstream || '平台' }}）
            </option>
          </select>
          <p v-if="!llmModels.length" class="mt-1.5 text-[10.5px] text-amber-600">
            模型库里还没有已上架的文本模型，Agent 会按规则拆解
          </p>
        </div>

        <div>
          <label class="block text-[11.5px] font-medium text-gray-500 mb-2">允许的能力</label>
          <div class="flex flex-wrap gap-1.5">
            <button
              v-for="cap in capabilityOptions"
              :key="cap.key"
              class="h-8 px-2.5 rounded-lg border text-[12px]"
              :class="capabilities.includes(cap.key)
                ? 'border-gray-900 bg-gray-900 text-white'
                : 'border-gray-200 text-gray-600 hover:border-gray-400'"
              @click="toggleCapability(cap.key)"
            >
              {{ cap.label }}
            </button>
          </div>
        </div>

        <div class="flex items-center gap-2">
          <button
            class="flex-1 h-10 rounded-lg border border-gray-200 text-[12.5px] font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-40"
            :disabled="planning || !goal.trim()"
            @click="makePlan"
          >
            {{ planning ? '拆解中…' : plan.length ? '重新拆解' : '生成计划' }}
          </button>
          <button
            class="flex-1 h-10 rounded-lg bg-gray-900 text-white text-[12.5px] font-medium hover:bg-gray-800 disabled:opacity-40"
            :disabled="starting || !goal.trim()"
            @click="startRun"
          >
            {{ starting ? '提交中…' : plan.length ? '按计划执行' : '直接执行' }}
          </button>
        </div>

        <p v-if="planNote" class="text-[11px] text-amber-600">{{ planNote }}</p>
        <p v-if="error" class="text-[11.5px] text-red-600">{{ error }}</p>

        <div v-if="plan.length" class="pt-4 border-t border-gray-100">
          <div class="flex items-center justify-between mb-2">
            <span class="text-[11.5px] font-medium text-gray-500">执行计划</span>
            <span class="text-[10.5px] text-gray-400">{{ plan.length }} 步 · 可改提示词</span>
          </div>
          <div class="space-y-2">
            <div v-for="(step, i) in plan" :key="i" class="rounded-lg border border-gray-200 p-2.5">
              <div class="flex items-center gap-2">
                <span class="w-5 h-5 rounded-full bg-gray-100 text-gray-500 text-[10px] grid place-items-center shrink-0">
                  {{ i + 1 }}
                </span>
                <select v-model="step.kind" class="h-7 rounded-md border border-gray-200 px-1.5 text-[11.5px] bg-white">
                  <option v-for="cap in capabilityOptions" :key="cap.key" :value="cap.key">{{ cap.label }}</option>
                </select>
                <input
                  v-model="step.title"
                  class="flex-1 min-w-0 h-7 rounded-md border border-gray-200 px-2 text-[11.5px]"
                  placeholder="这一步做什么"
                />
                <button
                  class="w-6 h-6 rounded-md text-gray-400 hover:text-red-600 hover:bg-red-50"
                  title="删掉这一步"
                  @click="plan.splice(i, 1)"
                >
                  ×
                </button>
              </div>
              <textarea
                v-model="step.prompt"
                rows="2"
                class="mt-2 w-full rounded-md border border-gray-200 px-2 py-1.5 text-[11.5px] leading-relaxed resize-none"
              />
              <label v-if="i > 0" class="mt-1.5 inline-flex items-center gap-1.5 text-[10.5px] text-gray-500 cursor-pointer">
                <input v-model="step.use_previous" type="checkbox" class="rounded border-gray-300" />
                把上一步的产物作为参考图输入
              </label>
            </div>
          </div>
        </div>
      </div>

      <!-- 右：运行时间线与历史 -->
      <div class="min-w-0 flex flex-col gap-4">
        <section v-if="run" class="surface overflow-hidden">
          <header class="px-4 py-3 border-b border-gray-100">
            <div class="flex items-center gap-2">
              <span class="text-[13px] font-medium text-gray-900">当前运行</span>
              <span class="text-[10.5px] px-2 py-0.5 rounded-full" :class="statusTone(run.status)">
                {{ statusText(run.status) }}
              </span>
              <span class="ml-auto text-[11px] text-gray-400">
                {{ run.llm_model ? `LLM：${run.llm_model}` : '规则拆解' }} · {{ run.cost_credits }} 积分
              </span>
            </div>
            <p class="mt-1.5 text-[12px] text-gray-600">{{ run.goal }}</p>
            <div class="mt-2.5 h-1.5 rounded-full bg-gray-100 overflow-hidden">
              <div class="h-full bg-gray-900 transition-all" :style="{ width: `${run.progress}%` }" />
            </div>
            <p class="mt-1.5 text-[11px] text-gray-400">{{ run.message }}</p>
          </header>

          <div class="divide-y divide-gray-100">
            <div v-for="step in run.steps" :key="step.id" class="px-4 py-3 flex gap-3">
              <div class="flex flex-col items-center shrink-0">
                <span class="w-6 h-6 rounded-full grid place-items-center text-[10.5px]" :class="stepDot(step.status)">
                  {{ step.index + 1 }}
                </span>
                <span v-if="step.index < run.steps.length - 1" class="w-px flex-1 bg-gray-100 mt-1" />
              </div>
              <div class="min-w-0 flex-1">
                <div class="flex items-center gap-2">
                  <span class="text-[12.5px] font-medium text-gray-900">{{ step.title || kindText(step.kind) }}</span>
                  <span class="text-[10px] px-1.5 py-0.5 rounded bg-gray-100 text-gray-500">{{ kindText(step.kind) }}</span>
                  <span class="ml-auto text-[10.5px]" :class="stepStatusTone(step.status)">{{ stepStatusText(step.status) }}</span>
                </div>
                <p class="mt-1 text-[11.5px] text-gray-500 line-clamp-2" :title="step.prompt">{{ step.prompt }}</p>
                <div v-if="step.status === 'running'" class="mt-2 h-1 rounded-full bg-gray-100 overflow-hidden">
                  <div class="h-full bg-gray-900 transition-all" :style="{ width: `${step.progress}%` }" />
                </div>
                <p v-if="step.error" class="mt-1.5 text-[11px] text-red-600">{{ step.error }}</p>
                <div v-if="step.result?.urls?.length" class="mt-2 flex flex-wrap gap-2">
                  <button
                    v-for="url in step.result.urls"
                    :key="url"
                    class="w-20 h-20 rounded-lg overflow-hidden border border-gray-200/70 bg-gray-100"
                    @click="preview = url"
                  >
                    <img v-if="!isVideoUrl(url)" :src="url" class="w-full h-full object-cover" loading="lazy" />
                    <video v-else :src="url" muted class="w-full h-full object-cover" />
                  </button>
                </div>
              </div>
            </div>
          </div>
        </section>

        <section v-else class="surface py-16 px-6 text-center">
          <span class="mx-auto w-11 h-11 rounded-xl bg-gray-50 border border-gray-200/70 grid place-items-center text-gray-400">
            <svg viewBox="0 0 24 24" class="w-5 h-5" fill="none">
              <path d="M12 3.5v3M12 17.5v3M3.5 12h3M17.5 12h3" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" />
              <circle cx="12" cy="12" r="4.2" stroke="currentColor" stroke-width="1.6" />
            </svg>
          </span>
          <p class="mt-3 text-[13px] font-medium text-gray-700">还没有运行</p>
          <p class="mt-1 text-[11.5px] text-gray-400">在左侧写下目标，可以先拆解成计划再执行</p>
        </section>

        <section v-if="history.length" class="surface overflow-hidden">
          <header class="px-4 h-11 flex items-center justify-between border-b border-gray-100">
            <span class="text-[12.5px] font-medium text-gray-900">历史运行</span>
            <span class="text-[11px] text-gray-400">{{ history.length }} 条</span>
          </header>
          <div class="divide-y divide-gray-100">
            <button
              v-for="item in history"
              :key="item.id"
              class="w-full text-left px-4 py-2.5 hover:bg-gray-50/70 flex items-center gap-3"
              @click="openRun(item.id)"
            >
              <span class="text-[10.5px] px-2 py-0.5 rounded-full shrink-0" :class="statusTone(item.status)">
                {{ statusText(item.status) }}
              </span>
              <span class="text-[12px] text-gray-700 truncate flex-1">{{ item.goal }}</span>
              <span class="text-[10.5px] text-gray-400 shrink-0">{{ item.steps.length }} 步</span>
            </button>
          </div>
        </section>
      </div>
    </div>

    <div
      v-if="preview"
      class="fixed inset-0 z-50 bg-black/70 backdrop-blur-[2px] grid place-items-center p-6"
      @click.self="preview = null"
    >
      <div class="w-[min(920px,92vw)] max-h-[88vh] rounded-2xl bg-white overflow-hidden shadow-lift flex flex-col animate-rise">
        <div class="px-4 h-11 flex items-center justify-end gap-2 border-b border-gray-100">
          <a :href="preview" target="_blank" rel="noopener" class="h-7 px-2.5 rounded-md border border-gray-200 text-[11px] text-gray-600 hover:bg-gray-50 inline-flex items-center">
            打开原文件
          </a>
          <button class="w-7 h-7 rounded-md text-gray-400 hover:text-gray-900 hover:bg-gray-100" @click="preview = null">×</button>
        </div>
        <div class="bg-gray-950 grid place-items-center overflow-auto min-h-[320px]">
          <img v-if="!isVideoUrl(preview)" :src="preview" class="max-h-[72vh] w-auto object-contain" />
          <video v-else :src="preview" controls autoplay class="max-h-[72vh] w-auto" />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { agentsApi, type AgentLLMModel, type AgentPlanStep, type AgentRun } from '@/api/agents'

const goal = ref('')
const llmModel = ref<string | null>(null)
const llmModels = ref<AgentLLMModel[]>([])
const capabilities = ref<string[]>(['image', 'video', 'image3d', 'world'])
const plan = ref<AgentPlanStep[]>([])
const planNote = ref('')
const planning = ref(false)
const starting = ref(false)
const error = ref('')
const run = ref<AgentRun | null>(null)
const history = ref<AgentRun[]>([])
const preview = ref<string | null>(null)
let pollTimer: ReturnType<typeof setInterval> | null = null

const capabilityOptions = [
  { key: 'image', label: '图片' },
  { key: 'video', label: '视频' },
  { key: 'image3d', label: '3D 模型' },
  { key: 'world', label: '可漫游场景' },
]
const examples = [
  '做一段赛博朋克雨夜城市短片',
  '把这只猫做成 3D 手办',
  '生成一个可以走进去的日式庭院',
]

function detailOf(e: unknown, fallback: string) {
  return (e as { response?: { data?: { detail?: string } } })?.response?.data?.detail || fallback
}

function toggleCapability(key: string) {
  const index = capabilities.value.indexOf(key)
  if (index >= 0) {
    if (capabilities.value.length > 1) capabilities.value.splice(index, 1)
  } else {
    capabilities.value.push(key)
  }
}

function kindText(kind: string) {
  return { image: '图片', video: '视频', image3d: '3D 模型', world: '可漫游场景' }[kind] ?? kind
}

function statusText(status: string) {
  return {
    pending: '排队中', running: '执行中', succeeded: '已完成',
    partial: '部分完成', failed: '失败',
  }[status] ?? status
}

function statusTone(status: string) {
  if (status === 'succeeded') return 'bg-emerald-50 text-emerald-600'
  if (status === 'failed') return 'bg-red-50 text-red-600'
  if (status === 'partial') return 'bg-amber-50 text-amber-700'
  if (status === 'running') return 'bg-sky-50 text-sky-600'
  return 'bg-gray-100 text-gray-500'
}

function stepStatusText(status: string) {
  return { pending: '等待', running: '生成中', succeeded: '完成', failed: '失败' }[status] ?? status
}

function stepStatusTone(status: string) {
  if (status === 'succeeded') return 'text-emerald-600'
  if (status === 'failed') return 'text-red-600'
  if (status === 'running') return 'text-sky-600'
  return 'text-gray-400'
}

function stepDot(status: string) {
  if (status === 'succeeded') return 'bg-emerald-50 text-emerald-600'
  if (status === 'failed') return 'bg-red-50 text-red-600'
  if (status === 'running') return 'bg-sky-50 text-sky-600'
  return 'bg-gray-100 text-gray-500'
}

function isVideoUrl(url: string) {
  return /\.(mp4|webm|mov)(\?|$)/i.test(url)
}

async function makePlan() {
  planning.value = true
  error.value = ''
  planNote.value = ''
  try {
    const result = await agentsApi.plan({
      goal: goal.value,
      llm_model: llmModel.value,
      capabilities: capabilities.value,
    })
    plan.value = result.steps
    planNote.value = result.note || ''
  } catch (e) {
    error.value = detailOf(e, '拆解失败，请稍后重试')
  } finally {
    planning.value = false
  }
}

async function startRun() {
  starting.value = true
  error.value = ''
  try {
    const created = await agentsApi.createRun({
      goal: goal.value,
      llm_model: llmModel.value,
      steps: plan.value,
      summary: plan.value.length ? '用户确认的计划' : '',
    })
    run.value = created
    await loadHistory()
    startPolling()
  } catch (e) {
    error.value = detailOf(e, '提交失败，请检查余额与模型是否可用')
  } finally {
    starting.value = false
  }
}

async function loadHistory() {
  try {
    history.value = await agentsApi.listRuns()
  } catch {
    /* 忽略 */
  }
}

async function refreshRun(id: string) {
  try {
    const latest = await agentsApi.getRun(id)
    run.value = latest
    if (!['pending', 'running'].includes(latest.status)) {
      stopPolling()
      await loadHistory()
    }
  } catch {
    /* 忽略 */
  }
}

function stopPolling() {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

function startPolling() {
  stopPolling()
  pollTimer = setInterval(() => {
    if (run.value) void refreshRun(run.value.id)
  }, 2000)
}

async function openRun(id: string) {
  await refreshRun(id)
  if (['pending', 'running'].includes(run.value?.status ?? '')) startPolling()
}

onMounted(async () => {
  try {
    llmModels.value = await agentsApi.llmModels()
  } catch {
    /* 忽略：没有 LLM 也能按规则拆解 */
  }
  await loadHistory()
  if (history.value.length) await openRun(history.value[0].id)
})

onBeforeUnmount(stopPolling)
</script>
