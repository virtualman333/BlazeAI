<template>
  <div class="flex flex-col gap-6">
    <div class="flex items-end justify-between gap-4">
      <div>
        <h1 class="text-[22px] font-semibold tracking-tight text-gray-900">API 密钥</h1>
        <p class="mt-1 text-[13px] text-gray-500">
          用 OpenAI 兼容接口调用平台模型，按 token 从余额扣费，密钥只展示一次
        </p>
      </div>
      <button
        class="h-9 px-3.5 inline-flex items-center gap-1.5 rounded-lg bg-gray-900 text-white text-[12.5px] font-medium hover:bg-gray-800 transition-colors"
        @click="openCreate"
      >
        <svg viewBox="0 0 24 24" class="w-3.5 h-3.5" fill="none">
          <path d="M12 5v14M5 12h14" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" />
        </svg>
        创建密钥
      </button>
    </div>

    <!-- 概览 -->
    <div class="grid grid-cols-2 lg:grid-cols-4 gap-3">
      <div v-for="s in stats" :key="s.label" class="surface px-4 py-3.5">
        <div class="text-[11px] text-gray-500">{{ s.label }}</div>
        <div class="mt-1.5 flex items-baseline gap-1">
          <span class="text-[20px] font-semibold tracking-tight text-gray-900 tabular-nums">{{ s.value }}</span>
          <span class="text-[10.5px] text-gray-400">{{ s.unit }}</span>
        </div>
      </div>
    </div>

    <!-- 密钥列表 -->
    <div class="surface overflow-hidden">
      <div class="px-5 py-3.5 border-b border-gray-100 flex items-center justify-between">
        <h2 class="text-[13px] font-medium text-gray-900">我的密钥</h2>
        <button class="text-[11.5px] text-gray-500 hover:text-gray-900" @click="load">刷新</button>
      </div>

      <div v-if="!keys.length && !loading" class="px-6 py-14 text-center">
        <div class="mx-auto w-11 h-11 rounded-xl bg-gray-50 border border-gray-200/70 grid place-items-center text-gray-400">
          <svg viewBox="0 0 24 24" class="w-5 h-5" fill="none">
            <circle cx="8.5" cy="12" r="3.2" stroke="currentColor" stroke-width="1.5" />
            <path d="M11.7 12H20M17 12v3M14.2 12v2.2" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />
          </svg>
        </div>
        <p class="mt-3 text-[13px] text-gray-700">还没有 API 密钥</p>
        <p class="mt-1 text-[11.5px] text-gray-500">创建后即可用 OpenAI SDK 或 curl 直接调用</p>
      </div>

      <div v-else class="divide-y divide-gray-100">
        <div
          v-for="k in keys"
          :key="k.id"
          class="px-5 py-4 flex flex-wrap lg:flex-nowrap items-center gap-x-4 gap-y-2 hover:bg-gray-50/60 transition-colors"
        >
          <div class="min-w-0 flex-1">
            <div class="flex items-center gap-2">
              <span class="text-[13px] font-medium text-gray-900 truncate">{{ k.name }}</span>
              <span
                class="text-[10px] px-1.5 py-0.5 rounded"
                :class="k.is_active ? 'bg-emerald-50 text-emerald-600' : 'bg-gray-100 text-gray-500'"
              >
                {{ k.is_active ? '启用' : '已禁用' }}
              </span>
              <span v-if="isExpired(k)" class="text-[10px] px-1.5 py-0.5 rounded bg-red-50 text-red-600">
                已过期
              </span>
            </div>
            <div class="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-gray-500">
              <code class="font-mono text-gray-600">{{ k.masked }}</code>
              <span>限流 {{ k.rate_limit }}/分钟</span>
              <span>额度 {{ k.remaining_calls === null ? '不限' : k.remaining_calls + ' 次' }}</span>
              <span>调用 {{ formatNum(k.total_calls) }} 次 · {{ formatNum(k.total_tokens) }} tokens</span>
              <span>{{ k.last_used_at ? '最后调用 ' + fromNow(k.last_used_at) : '从未调用' }}</span>
            </div>
          </div>

          <div class="flex items-center gap-1.5 shrink-0">
            <button class="act" @click="rotate(k)">轮换</button>
            <button class="act" @click="toggle(k)">{{ k.is_active ? '禁用' : '启用' }}</button>
            <button class="act act-danger" @click="remove(k)">删除</button>
          </div>
        </div>
      </div>
    </div>

    <!-- 接入说明 -->
    <div class="surface p-5">
      <h2 class="text-[13px] font-medium text-gray-900">接入方式</h2>
      <p class="mt-1 text-[11.5px] text-gray-500">
        兼容 OpenAI Chat Completions 协议，把 base_url 指向平台即可，SDK 和第三方客户端无需改造。
      </p>
      <div class="mt-3 grid lg:grid-cols-2 gap-3">
        <div class="theme-fixed rounded-lg bg-ink-950 text-gray-300 p-4 overflow-x-auto">
          <pre class="text-[11.5px] leading-relaxed font-mono"><code>curl {{ baseUrl }}/chat/completions \
  -H "Authorization: Bearer sk-..." \
  -H "Content-Type: application/json" \
  -d '{
    "model": "{{ sampleModel }}",
    "messages": [{"role": "user", "content": "你好"}],
    "stream": true
  }'</code></pre>
        </div>
        <div class="rounded-lg bg-gray-50 border border-gray-200/70 p-4 text-[12px] leading-relaxed text-gray-600">
          <div class="flex justify-between gap-3"><span class="text-gray-400">Base URL</span><code class="font-mono text-gray-800">{{ baseUrl }}</code></div>
          <div class="mt-2 flex justify-between gap-3"><span class="text-gray-400">鉴权</span><code class="font-mono text-gray-800">Authorization: Bearer sk-...</code></div>
          <div class="mt-2 flex justify-between gap-3"><span class="text-gray-400">计费</span><span>按输入 / 输出 token，1 积分 = 0.01 元</span></div>
          <div class="mt-2 flex justify-between gap-3"><span class="text-gray-400">可用模型</span><code class="font-mono text-gray-800">GET /v1/models</code></div>
        </div>
      </div>
    </div>

    <!-- 创建弹窗 -->
    <div v-if="showCreate" class="fixed inset-0 z-50 bg-black/45 backdrop-blur-[2px] flex items-center justify-center p-4" @click.self="showCreate = false">
      <div class="w-full max-w-[440px] rounded-2xl bg-white shadow-lift border border-gray-200/70 p-5 animate-rise">
        <h3 class="text-[15px] font-semibold text-gray-900">创建 API 密钥</h3>
        <p class="mt-1 text-[11.5px] text-gray-500">密钥明文只显示一次，请立即保存</p>

        <div class="mt-4 space-y-3.5">
          <div>
            <label class="lbl">名称</label>
            <input v-model="form.name" class="inp" placeholder="例如：生产环境 / 本地调试" />
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="lbl">每分钟限流</label>
              <input v-model.number="form.rate_limit" type="number" min="0" class="inp" />
            </div>
            <div>
              <label class="lbl">总调用额度（留空不限）</label>
              <input v-model.number="form.remaining_calls" type="number" min="0" class="inp" placeholder="不限" />
            </div>
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="lbl">有效期（天，留空长期）</label>
              <input v-model.number="form.expires_days" type="number" min="1" class="inp" placeholder="长期" />
            </div>
            <div>
              <label class="lbl">IP 白名单（逗号分隔）</label>
              <input v-model="form.allow_ips" class="inp" placeholder="留空不限制" />
            </div>
          </div>
        </div>

        <p v-if="error" class="mt-3 text-[11.5px] text-red-600">{{ error }}</p>

        <div class="mt-5 flex gap-2">
          <button class="flex-1 h-9 rounded-lg border border-gray-200 text-[12.5px] text-gray-600 hover:bg-gray-50" @click="showCreate = false">
            取消
          </button>
          <button
            class="flex-1 h-9 rounded-lg bg-gray-900 text-white text-[12.5px] font-medium hover:bg-gray-800 disabled:opacity-40"
            :disabled="busy || !form.name.trim()"
            @click="create"
          >
            {{ busy ? '创建中…' : '创建' }}
          </button>
        </div>
      </div>
    </div>

    <!-- 明文展示 -->
    <div v-if="revealed" class="fixed inset-0 z-50 bg-black/45 backdrop-blur-[2px] flex items-center justify-center p-4" @click.self="revealed = ''">
      <div class="w-full max-w-[480px] rounded-2xl bg-white shadow-lift border border-gray-200/70 p-5 animate-rise">
        <h3 class="text-[15px] font-semibold text-gray-900">密钥已创建</h3>
        <p class="mt-1 text-[11.5px] text-gray-500">关闭后无法再次查看明文，只能轮换</p>

        <div class="mt-4 rounded-lg bg-gray-50 border border-gray-200/70 p-3 flex items-center gap-2">
          <code class="flex-1 text-[11.5px] font-mono text-gray-800 break-all">{{ revealed }}</code>
          <button class="shrink-0 h-7 px-2 rounded-md bg-white border border-gray-200 text-[11px] text-gray-600 hover:border-gray-300" @click="copy(revealed)">
            {{ copied ? '已复制' : '复制' }}
          </button>
        </div>

        <button class="mt-4 w-full h-9 rounded-lg bg-gray-900 text-white text-[12.5px] font-medium hover:bg-gray-800" @click="revealed = ''">
          我已保存
        </button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { keysApi, walletApi } from '@/api/platform'
import { modelsApi } from '@/api/models'
import type { ApiKeyItem } from '@/types/platform'

const keys = ref<ApiKeyItem[]>([])
const loading = ref(false)
const busy = ref(false)
const error = ref('')
const showCreate = ref(false)
const revealed = ref('')
const copied = ref(false)
const credits = ref(0)
const totalCalls = ref(0)
const totalTokens = ref(0)
const sampleModel = ref('gpt-4o-mini')

const form = reactive({
  name: '',
  rate_limit: 60,
  remaining_calls: undefined as number | undefined,
  expires_days: undefined as number | undefined,
  allow_ips: '',
})

const baseUrl = computed(() => `${window.location.origin}/v1`)

const stats = computed(() => [
  { label: '有效密钥', value: keys.value.filter((k) => k.is_active && !isExpired(k)).length, unit: '个' },
  { label: '累计调用', value: formatNum(totalCalls.value), unit: '次' },
  { label: '累计 tokens', value: formatNum(totalTokens.value), unit: '' },
  { label: '账户余额', value: (credits.value / 100).toFixed(2), unit: '元' },
])

function isExpired(k: ApiKeyItem) {
  return !!k.expires_at && new Date(k.expires_at).getTime() < Date.now()
}

function formatNum(value: number) {
  if (value >= 1_000_000) return (value / 1_000_000).toFixed(2) + 'M'
  if (value >= 1_000) return (value / 1_000).toFixed(1) + 'k'
  return String(value ?? 0)
}

function fromNow(value: string) {
  const diff = Date.now() - new Date(value).getTime()
  const mins = Math.floor(diff / 60000)
  if (mins < 1) return '刚刚'
  if (mins < 60) return `${mins} 分钟前`
  const hours = Math.floor(mins / 60)
  if (hours < 24) return `${hours} 小时前`
  return `${Math.floor(hours / 24)} 天前`
}

async function load() {
  loading.value = true
  try {
    keys.value = await keysApi.list()
    totalCalls.value = keys.value.reduce((sum, k) => sum + k.total_calls, 0)
    totalTokens.value = keys.value.reduce((sum, k) => sum + k.total_tokens, 0)
    const balance = await walletApi.balance()
    credits.value = balance.credits ?? 0
  } catch (e) {
    error.value = e instanceof Error ? e.message : '加载失败'
  } finally {
    loading.value = false
  }
}

function openCreate() {
  form.name = ''
  form.rate_limit = 60
  form.remaining_calls = undefined
  form.expires_days = undefined
  form.allow_ips = ''
  error.value = ''
  showCreate.value = true
}

async function create() {
  busy.value = true
  error.value = ''
  try {
    const expires_at = form.expires_days
      ? new Date(Date.now() + form.expires_days * 86400000).toISOString()
      : null
    const created = await keysApi.create({
      name: form.name.trim(),
      rate_limit: form.rate_limit || 0,
      remaining_calls: form.remaining_calls ?? null,
      allow_ips: form.allow_ips.trim(),
      expires_at,
    })
    showCreate.value = false
    revealed.value = created.key
    await load()
  } catch (e) {
    error.value = e instanceof Error ? e.message : '创建失败'
  } finally {
    busy.value = false
  }
}

async function toggle(k: ApiKeyItem) {
  await keysApi.update(k.id, { is_active: !k.is_active })
  await load()
}

async function rotate(k: ApiKeyItem) {
  const created = await keysApi.rotate(k.id)
  revealed.value = created.key
  await load()
}

async function remove(k: ApiKeyItem) {
  if (!window.confirm(`确定删除密钥「${k.name}」？调用会立即失效。`)) return
  await keysApi.remove(k.id)
  await load()
}

async function copy(text: string) {
  try {
    await navigator.clipboard.writeText(text)
    copied.value = true
    setTimeout(() => (copied.value = false), 1600)
  } catch {
    copied.value = false
  }
}

onMounted(async () => {
  await load()
  try {
    const models = await modelsApi.list()
    const first = models.find((m) => m.kind === 'text' || m.available)
    if (first) sampleModel.value = first.model
  } catch {
    /* 忽略：仅用于示例 */
  }
})
</script>

<style scoped>
.lbl {
  @apply block mb-1.5 text-[11.5px] font-medium text-gray-600;
}
.inp {
  @apply w-full h-10 rounded-lg border border-gray-200 bg-white px-3 text-[12.5px] text-gray-900 placeholder:text-gray-400 outline-none transition-all focus:border-gray-900 focus:ring-4 focus:ring-gray-900/[0.06];
}
.act {
  @apply h-7 px-2.5 rounded-md border border-gray-200 text-[11.5px] text-gray-600 hover:bg-white hover:border-gray-300 transition-colors;
}
.act-danger {
  @apply text-red-500 border-red-200/70 hover:bg-red-50 hover:border-red-300;
}
</style>
