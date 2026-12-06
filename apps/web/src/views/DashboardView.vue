<template>
  <div class="flex flex-col gap-6">
    <!-- 标题 -->
    <div class="flex items-end justify-between">
      <div>
        <h1 class="text-[22px] font-semibold tracking-tight text-gray-900">概览</h1>
        <p class="mt-1 text-[13px] text-gray-500">创作工作台 + OpenAI 兼容 API 网关 · 图片 / 视频 / 3D / 世界模型</p>
      </div>
      <RouterLink
        to="/create"
        class="h-9 px-4 inline-flex items-center gap-1.5 rounded-lg bg-gray-900 text-white text-[12.5px] font-medium hover:bg-gray-800 transition-colors"
      >
        开始创作
        <svg viewBox="0 0 24 24" class="w-3.5 h-3.5" fill="none">
          <path d="M5 12h13m0 0-5-5m5 5-5 5" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" />
        </svg>
      </RouterLink>
    </div>

    <!-- Hero -->
    <section class="theme-fixed relative overflow-hidden rounded-2xl bg-ink-900 px-8 py-8 text-white">
      <div
        class="pointer-events-none absolute inset-y-0 right-0 w-[560px] opacity-[0.55]"
        style="
          background-image: radial-gradient(circle at 1px 1px, rgba(255, 255, 255, 0.4) 1px, transparent 0);
          background-size: 18px 18px;
          mask-image: radial-gradient(ellipse at 68% 50%, #000 18%, transparent 76%);
          -webkit-mask-image: radial-gradient(ellipse at 68% 50%, #000 18%, transparent 76%);
        "
      />
      <div class="pointer-events-none absolute -right-24 -top-24 w-[380px] h-[380px] rounded-full bg-cyan-500/20 blur-[90px]" />
      <div class="pointer-events-none absolute right-24 -bottom-32 w-[300px] h-[300px] rounded-full bg-violet-500/20 blur-[100px]" />

      <div class="relative z-10 max-w-[540px]">
        <span
          class="inline-flex items-center gap-1.5 h-6 px-2.5 rounded-full border border-white/15 bg-white/[0.06] text-[10.5px] text-gray-300"
        >
          <span class="w-1.5 h-1.5 rounded-full bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.9)]" />
          World Model 已上线
        </span>
        <h2 class="mt-4 text-[27px] leading-[1.3] font-semibold tracking-tight">
          一句提示词，
          <span class="bg-gradient-to-r from-cyan-200 via-white to-violet-200 bg-clip-text text-transparent">
            生成可以走进去的世界
          </span>
        </h2>
        <p class="mt-2.5 text-[12.5px] leading-relaxed text-gray-400">
          多机位取景、高斯重建、GLB 导出，全链路在同一条工作流里完成。
        </p>
        <div class="mt-5 flex flex-wrap items-center gap-2">
          <RouterLink
            to="/world"
            class="h-9 px-4 inline-flex items-center gap-1.5 rounded-lg bg-white text-gray-900 text-[12.5px] font-medium hover:bg-gray-100 transition-colors"
          >
            进入 World Studio
            <svg viewBox="0 0 24 24" class="w-3.5 h-3.5" fill="none">
              <path d="M5 12h13m0 0-5-5m5 5-5 5" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
          </RouterLink>
          <RouterLink
            to="/create"
            class="h-9 px-4 inline-flex items-center rounded-lg border border-white/15 text-[12.5px] text-gray-200 hover:bg-white/[0.07] hover:border-white/25 transition-colors"
          >
            图片 / 视频生成
          </RouterLink>
        </div>
      </div>
    </section>

    <!-- 统计 -->
    <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
      <div v-for="s in stats" :key="s.label" class="surface p-5 flex items-start gap-4">
        <span class="w-9 h-9 rounded-xl grid place-items-center shrink-0" :class="s.tone">
          <svg viewBox="0 0 24 24" class="w-4 h-4" fill="none">
            <path :d="s.icon" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
          </svg>
        </span>
        <div class="min-w-0">
          <div class="text-[11.5px] text-gray-500">{{ s.label }}</div>
          <div class="mt-1 flex items-baseline gap-1">
            <span class="text-[24px] leading-none font-semibold tracking-tight text-gray-900 tabular-nums">
              {{ s.value }}
            </span>
            <span class="text-[11px] text-gray-400">{{ s.unit }}</span>
          </div>
          <div class="mt-1.5 text-[10.5px] text-gray-400">{{ s.hint }}</div>
        </div>
      </div>
    </div>

    <!-- 余额续航 -->
    <section
      v-if="runway"
      class="surface p-5 flex flex-col gap-4 lg:flex-row lg:items-center lg:gap-8"
      :class="runwayAlert ? 'ring-1 ring-amber-200/70 bg-amber-50/30' : ''"
    >
      <div class="flex items-start gap-3 min-w-0 lg:w-[240px]">
        <span
          class="w-9 h-9 rounded-xl grid place-items-center shrink-0"
          :class="runwayAlert ? 'bg-amber-100 text-amber-700' : 'bg-emerald-50 text-emerald-600'"
        >
          <svg viewBox="0 0 24 24" class="w-4 h-4" fill="none">
            <path d="M12 6v6l4 2" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" />
            <circle cx="12" cy="12" r="8" stroke="currentColor" stroke-width="1.6" />
          </svg>
        </span>
        <div class="min-w-0">
          <div class="flex items-center gap-1.5">
            <span class="text-[12.5px] font-medium text-gray-900">{{ runway.level_text }}</span>
            <span
              v-if="runwayAlert"
              class="text-[9.5px] px-1.5 py-[1px] rounded-full bg-amber-100 text-amber-700 border border-amber-200"
            >
              建议充值
            </span>
          </div>
          <p class="mt-1 text-[10.5px] leading-relaxed text-gray-500">{{ runway.advice }}</p>
        </div>
      </div>

      <div class="grid grid-cols-3 gap-4 flex-1">
        <div>
          <div class="text-[10.5px] text-gray-400">当前余额</div>
          <div class="mt-1 text-[18px] leading-none font-semibold text-gray-900 tabular-nums">
            {{ runway.balance.toLocaleString() }}
            <span class="text-[10px] font-normal text-gray-400">积分</span>
          </div>
        </div>
        <div>
          <div class="text-[10.5px] text-gray-400">日均消耗 · {{ runway.window_days }} 天</div>
          <div class="mt-1 text-[18px] leading-none font-semibold text-gray-900 tabular-nums">
            {{ Math.round(runway.avg_daily_cost).toLocaleString() }}
            <span class="text-[10px] font-normal text-gray-400">积分</span>
          </div>
        </div>
        <div>
          <div class="text-[10.5px] text-gray-400">预计可用</div>
          <div class="mt-1 text-[18px] leading-none font-semibold text-gray-900 tabular-nums">
            {{ runway.runway_days ?? '—' }}
            <span class="text-[10px] font-normal text-gray-400">{{ runway.runway_days ? '天' : '' }}</span>
          </div>
        </div>
      </div>

      <div class="flex items-center gap-2 lg:shrink-0">
        <RouterLink
          to="/billing"
          class="h-8 px-3 inline-flex items-center rounded-lg text-[11.5px] font-medium transition-colors"
          :class="runwayAlert ? 'bg-gray-900 text-white hover:bg-gray-800' : 'border border-gray-200 text-gray-600 hover:bg-gray-50'"
        >
          {{ runwayAlert ? '去充值' : '充值与套餐' }}
        </RouterLink>
        <RouterLink
          to="/usage"
          class="h-8 px-3 inline-flex items-center rounded-lg border border-gray-200 text-[11.5px] text-gray-600 hover:bg-gray-50 transition-colors"
        >
          用量明细
        </RouterLink>
      </div>
    </section>

    <!-- 快捷入口 -->
    <section>
      <h3 class="mb-3 text-[13px] font-medium text-gray-900">快捷入口</h3>
      <div class="grid grid-cols-2 lg:grid-cols-3 gap-3">
        <RouterLink
          v-for="e in entries"
          :key="e.to"
          :to="e.to"
          class="group surface p-4 hover:shadow-lift hover:-translate-y-px transition-all"
        >
          <div class="flex items-center justify-between">
            <span class="w-8 h-8 rounded-lg grid place-items-center" :class="e.tone">
              <svg viewBox="0 0 24 24" class="w-[17px] h-[17px]" fill="none">
                <path :d="e.icon" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
              </svg>
            </span>
            <span v-if="e.tag" class="text-[9px] px-1.5 py-[2px] rounded-full bg-cyan-50 text-cyan-700 border border-cyan-100">
              {{ e.tag }}
            </span>
          </div>
          <div class="mt-3 text-[12.5px] font-medium text-gray-900 flex items-center gap-1">
            {{ e.title }}
            <svg
              viewBox="0 0 24 24"
              class="w-3 h-3 text-gray-300 group-hover:text-gray-900 group-hover:translate-x-0.5 transition-all"
              fill="none"
            >
              <path d="M5 12h13m0 0-5-5m5 5-5 5" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
          </div>
          <div class="mt-1 text-[10.5px] leading-relaxed text-gray-500">{{ e.desc }}</div>
        </RouterLink>
      </div>
    </section>

    <!-- 最近任务 -->
    <section class="surface overflow-hidden">
      <div class="px-5 h-12 flex items-center justify-between border-b border-gray-100">
        <h3 class="text-[13px] font-medium text-gray-900">最近任务</h3>
        <RouterLink to="/create" class="text-[11px] text-gray-400 hover:text-gray-900 transition-colors">查看全部</RouterLink>
      </div>
      <div v-if="tasks.length" class="divide-y divide-gray-100">
        <div v-for="t in tasks" :key="t.task_id" class="px-5 py-3 flex items-center gap-3">
          <span
            class="w-6 h-6 rounded-md grid place-items-center text-[10px] font-medium shrink-0"
            :class="kindTone(t.kind)"
          >
            {{ kindMark(t.kind) }}
          </span>
          <div class="min-w-0 flex-1">
            <div class="text-[12px] text-gray-800 truncate">{{ kindLabel(t.kind) }}任务</div>
            <div class="text-[10.5px] text-gray-400">{{ t.task_id.slice(0, 12) }} · {{ fmtTime(t.created_at) }}</div>
          </div>
          <span class="text-[10.5px] px-2 py-0.5 rounded-full" :class="statusTone(t.status)">
            {{ statusLabel(t.status) }}
          </span>
        </div>
      </div>
      <div v-else class="px-5 py-10 text-center">
        <div class="text-[12px] text-gray-500">还没有任务</div>
        <RouterLink to="/create" class="mt-2 inline-block text-[11.5px] text-gray-900 underline underline-offset-2">
          创建第一个生成任务
        </RouterLink>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { generationApi } from '@/api/generation'
import { assetApi } from '@/api/assets'
import { usageApi } from '@/api/platform'
import { useUserStore } from '@/stores/user'
import type { GenerationTask, TaskStatus } from '@/types/api'
import type { AssetOut } from '@/types/asset'
import type { BalanceRunway, UsageSummary } from '@/types/platform'

const userStore = useUserStore()
const tasks = ref<GenerationTask[]>([])
const assets = ref<AssetOut[]>([])
const usage = ref<UsageSummary | null>(null)
const runway = ref<BalanceRunway | null>(null)

const stats = computed(() => [
  {
    label: '可用积分',
    value: userStore.user?.credits ?? '—',
    unit: '积分',
    hint: userStore.user ? '用于图片、视频与世界模型生成' : '登录后查看余额',
    tone: 'bg-amber-50 text-amber-600',
    icon: 'M12 4.5a7.5 7.5 0 1 0 0 15 7.5 7.5 0 0 0 0-15Z M12 8v8M9.6 10.2h3.3a1.6 1.6 0 0 1 0 3.2H9.6',
  },
  {
    label: '生成任务',
    value: tasks.value.length || '—',
    unit: '个',
    hint: tasks.value.length ? `最近 ${tasks.value.length} 条记录` : '还没有生成记录',
    tone: 'bg-sky-50 text-sky-600',
    icon: 'M12 4 5 8v8l7 4 7-4V8l-7-4Z M5 8l7 4 7-4M12 12v8',
  },
  {
    label: '资产',
    value: assets.value.length || '—',
    unit: '件',
    hint: assets.value.length ? '可复用于后续创作' : '生成成功后自动归档',
    tone: 'bg-emerald-50 text-emerald-600',
    icon: 'M4.5 7.5A2 2 0 0 1 6.5 5.5h4l1.5 2h5a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-11a2 2 0 0 1-2-2v-10Z',
  },
  {
    label: 'API 调用',
    value: usage.value ? usage.value.requests : '—',
    unit: '次 / 7 天',
    hint: usage.value
      ? `成功率 ${usage.value.success_rate}% · 消耗 ${usage.value.cost_credits} 积分`
      : '创建密钥后即可用 OpenAI SDK 调用',
    tone: 'bg-rose-50 text-rose-600',
    icon: 'M14.5 4.5a5 5 0 0 0-4.3 7.6L4.8 17.5v2.7h2.7l.9-.9v-1.8h1.8l.9-.9v-1.8h1.8l2-2a5 5 0 1 0-.4-8.3Z',
  },
])

const runwayAlert = computed(() =>
  runway.value?.level === 'critical' || runway.value?.level === 'empty'
)

const entries = [
  {
    to: '/create',
    title: '创作中心',
    desc: '选模型、填参数，实时看生成结果',
    tag: '',
    tone: 'bg-gray-900 text-white',
    icon: 'm12 4 1.7 4.1L18 9.8l-4.3 1.7L12 15.6l-1.7-4.1L6 9.8l4.3-1.7L12 4Z',
  },
  {
    to: '/chat',
    title: '对话创作',
    desc: '聊天式改稿，一句话调整画面',
    tag: '',
    tone: 'bg-violet-50 text-violet-600',
    icon: 'M20 12c0 4-3.6 7.2-8 7.2-1 0-2-.2-2.9-.5L4 20l1.4-3.7A6.9 6.9 0 0 1 4 12c0-4 3.6-7.2 8-7.2s8 3.2 8 7.2Z',
  },
  {
    to: '/world',
    title: '世界模型',
    desc: '提示词生成可漫游的 3D 场景',
    tag: 'NEW',
    tone: 'bg-cyan-50 text-cyan-600',
    icon: 'M12 3.2a8.8 8.8 0 1 0 0 17.6 8.8 8.8 0 0 0 0-17.6Z M3.4 12h17.2 M12 3.2c2.3 2.4 3.6 5.4 3.6 8.8S14.3 18.4 12 20.8c-2.3-2.4-3.6-5.4-3.6-8.8S9.7 5.6 12 3.2Z',
  },
  {
    to: '/model3d',
    title: 'AI 生 3D',
    desc: '单图或多视图重建，导出 GLB',
    tag: '',
    tone: 'bg-amber-50 text-amber-600',
    icon: 'm12 3.5 7.5 4.2v8.6L12 20.5l-7.5-4.2V7.7L12 3.5Z M4.5 7.7 12 12l7.5-4.3M12 12v8.5',
  },
  {
    to: '/keys',
    title: 'API 密钥',
    desc: 'OpenAI 兼容接口，接入你自己的应用',
    tag: 'API',
    tone: 'bg-rose-50 text-rose-600',
    icon: 'M14.5 4.5a5 5 0 0 0-4.3 7.6L4.8 17.5v2.7h2.7l.9-.9v-1.8h1.8l.9-.9v-1.8h1.8l2-2a5 5 0 1 0-.4-8.3Z M16.2 8.4h.02',
  },
  {
    to: '/billing',
    title: '充值与套餐',
    desc: '购买套餐或核销卡密，查看消费流水',
    tag: '',
    tone: 'bg-emerald-50 text-emerald-600',
    icon: 'M4.5 8.5A2 2 0 0 1 6.5 6.5h11a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2h-11a2 2 0 0 1-2-2v-7Z M4.5 11h15 M8 14.5h3',
  },
]

const KIND_LABEL: Record<string, string> = {
  image: '图片',
  video: '视频',
  image3d: '3D',
  agent: 'Agent',
  world: '世界',
}

function kindLabel(kind: string) {
  return KIND_LABEL[kind] ?? kind
}

const KIND_MARK: Record<string, string> = {
  image: '图',
  video: '视',
  image3d: '3D',
  agent: '智',
  world: '世',
}

function kindMark(kind: string) {
  return KIND_MARK[kind] ?? kind.slice(0, 1).toUpperCase()
}

function kindTone(kind: string) {
  const map: Record<string, string> = {
    image: 'bg-sky-50 text-sky-600',
    video: 'bg-violet-50 text-violet-600',
    image3d: 'bg-amber-50 text-amber-600',
    agent: 'bg-gray-100 text-gray-600',
    world: 'bg-cyan-50 text-cyan-600',
  }
  return map[kind] ?? 'bg-gray-100 text-gray-500'
}

const STATUS_LABEL: Record<TaskStatus, string> = {
  pending: '排队中',
  running: '生成中',
  succeeded: '已完成',
  failed: '失败',
}

const STATUS_TONE: Record<TaskStatus, string> = {
  pending: 'bg-gray-100 text-gray-500',
  running: 'bg-sky-50 text-sky-600',
  succeeded: 'bg-emerald-50 text-emerald-600',
  failed: 'bg-red-50 text-red-600',
}

const statusLabel = (s: TaskStatus) => STATUS_LABEL[s] ?? s
const statusTone = (s: TaskStatus) => STATUS_TONE[s] ?? 'bg-gray-100 text-gray-500'

function fmtTime(iso: string) {
  if (!iso) return ''
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso.slice(0, 16)
  return d.toLocaleString('zh-CN', { month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })
}

onMounted(async () => {
  try {
    if (!userStore.user && userStore.token) await userStore.fetchMe()
  } catch {
    /* 未登录时保持占位 */
  }
  try {
    tasks.value = (await generationApi.list()).slice(0, 5)
  } catch {
    /* 忽略 */
  }
  try {
    assets.value = await assetApi.list({ limit: 100, scope: 'mine' })
  } catch {
    /* 忽略 */
  }
  try {
    if (userStore.token) {
      const [summary, estimate] = await Promise.all([
        usageApi.summary(7),
        usageApi.runway(7),
      ])
      usage.value = summary
      runway.value = estimate
    }
  } catch {
    /* 忽略 */
  }
})
</script>
