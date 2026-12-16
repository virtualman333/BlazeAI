<template>
  <div class="flex flex-col gap-5">
    <!-- 支持中心 Hero -->
    <section class="theme-fixed support-hero relative overflow-hidden rounded-2xl bg-ink-900 text-white px-7 py-6">
      <div class="hero-dots pointer-events-none absolute inset-0 opacity-[0.45]" />
      <div class="pointer-events-none absolute -right-20 -top-28 w-[340px] h-[340px] rounded-full bg-cyan-500/20 blur-[90px]" />
      <div class="pointer-events-none absolute right-52 -bottom-32 w-[260px] h-[260px] rounded-full bg-violet-500/20 blur-[90px]" />
      <div class="relative z-10 flex flex-wrap items-center justify-between gap-5">
        <div>
          <div class="flex items-center gap-2">
            <span class="w-8 h-8 rounded-lg bg-white/[0.08] border border-white/10 grid place-items-center">
              <svg viewBox="0 0 24 24" class="w-4 h-4" fill="none"><path d="M20 12.5c0 3.6-3.6 6.5-8 6.5-1 0-2-.15-2.9-.42L4 20l1.3-3.4A6.4 6.4 0 0 1 4 12.5C4 8.9 7.6 6 12 6s8 2.9 8 6.5Z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" /></svg>
            </span>
            <span class="text-[10.5px] tracking-[0.16em] text-white/40 uppercase">Support Center</span>
          </div>
          <h1 class="mt-3 text-[22px] font-semibold tracking-tight">需要帮助？</h1>
          <p class="mt-1 text-[12px] text-white/50">API 报错、扣费异常、账号问题，直接告诉我们，平台客服会在这里回复</p>
        </div>
        <button
          class="h-10 px-4 inline-flex items-center gap-2 rounded-lg bg-white text-gray-900 text-[12.5px] font-medium hover:bg-gray-100 transition-colors shrink-0"
          @click="openCreateWith()"
        >
          <svg viewBox="0 0 24 24" class="w-4 h-4" fill="none"><path d="M12 5v14M5 12h14" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" /></svg>
          发起会话
        </button>
      </div>
    </section>

    <!-- 快捷入口 -->
    <div class="grid grid-cols-2 md:grid-cols-4 gap-2.5">
      <button
        v-for="c in categories"
        :key="c.code"
        class="shortcut-card surface px-3.5 py-3 text-left flex items-center gap-3 group"
        @click="openCreateWith(c.code)"
      >
        <span class="w-8 h-8 rounded-lg grid place-items-center shrink-0" :class="shortcutTone(c.code)">
          <svg viewBox="0 0 24 24" class="w-4 h-4" fill="none"><path :d="shortcutIcon(c.code)" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" /></svg>
        </span>
        <span class="min-w-0">
          <span class="block text-[12px] font-medium text-gray-800 truncate">{{ c.name }}</span>
          <span class="block text-[10px] text-gray-400 mt-0.5">发起咨询 →</span>
        </span>
      </button>
    </div>
    <div class="grid lg:grid-cols-[340px_1fr] gap-4 items-start">
      <!-- 会话列表 -->
      <div class="surface overflow-hidden">
        <div class="px-4 py-3 border-b border-gray-100 flex items-center justify-between">
          <span class="text-[12.5px] font-medium text-gray-900">我的会话</span>
          <span class="text-[10.5px] px-2 py-0.5 rounded-full bg-gray-100 text-gray-500">{{ total }}</span>
        </div>
        <div v-if="!tickets.length" class="px-4 py-14 text-center">
          <div class="mx-auto w-10 h-10 rounded-xl bg-gray-50 border border-gray-200/70 grid place-items-center text-gray-400">
            <svg viewBox="0 0 24 24" class="w-5 h-5" fill="none"><path d="M20 12.5c0 3.6-3.6 6.5-8 6.5-1 0-2-.15-2.9-.42L4 20l1.3-3.4A6.4 6.4 0 0 1 4 12.5C4 8.9 7.6 6 12 6s8 2.9 8 6.5Z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/></svg>
          </div>
          <p class="mt-2.5 text-[12px] text-gray-500">还没有会话</p>
          <p class="mt-1 text-[10.5px] text-gray-400">点上方快捷入口或「发起会话」</p>
        </div>
        <button
          v-for="t in tickets"
          :key="t.id"
          class="ticket-row w-full text-left px-4 py-3.5 border-b border-gray-50 last:border-0 relative"
          :class="active?.id === t.id ? 'active' : ''"
          @click="select(t)"
        >
          <div class="flex items-center gap-2">
            <span class="status-dot shrink-0" :class="dotTone(t.status)" />
            <span class="text-[12.5px] text-gray-800 truncate flex-1">{{ t.title }}</span>
            <span class="text-[10px] text-gray-400 shrink-0">{{ fromNow(t.updated_at) }}</span>
          </div>
          <div class="mt-1.5 flex items-center gap-2 text-[10.5px] text-gray-400 pl-3.5">
            <span>{{ categoryText(t.category) }}</span>
            <span>·</span>
            <span>{{ t.replies.length }} 条回复</span>
            <span class="ml-auto px-1.5 py-0.5 rounded-full" :class="statusTone(t.status)">{{ statusText(t.status) }}</span>
          </div>
        </button>
      </div>

      <!-- 详情 -->
      <div class="surface min-h-[420px] flex flex-col">
        <template v-if="active">
          <div class="px-5 py-4 border-b border-gray-100">
            <div class="flex items-start justify-between gap-3">
              <div class="min-w-0">
                <div class="flex items-center gap-2">
                  <h2 class="text-[14px] font-medium text-gray-900 truncate">{{ active.title }}</h2>
                  <span class="text-[10px] px-2 py-0.5 rounded-full shrink-0" :class="statusTone(active.status)">{{ statusText(active.status) }}</span>
                </div>
                <div class="mt-1.5 flex items-center gap-2 text-[10.5px] text-gray-400">
                  <span class="inline-flex items-center gap-1">
                    <svg viewBox="0 0 24 24" class="w-3.5 h-3.5" fill="none"><rect x="3" y="5" width="18" height="14" rx="2" stroke="currentColor" stroke-width="1.5"/><path d="M3 10h18" stroke="currentColor" stroke-width="1.5"/></svg>
                    {{ categoryText(active.category) }}
                  </span>
                  <span>·</span>
                  <span>{{ formatTime(active.created_at) }}</span>
                  <span>·</span>
                  <span class="priority-tag" :class="'p-' + active.priority">{{ priorityText(active.priority) }}优先级</span>
                </div>
              </div>
              <span class="ticket-id shrink-0 font-mono">#{{ String(active.id).padStart(5, '0') }}</span>
            </div>
          </div>

          <div ref="scrollEl" class="flex-1 overflow-y-auto px-5 py-4 space-y-4 max-h-[520px]">
            <div class="flex gap-3">
              <span class="msg-avatar user w-7 h-7 rounded-full text-[10px] grid place-items-center shrink-0">我</span>
              <div class="min-w-0">
                <div class="bubble-user rounded-2xl rounded-tl-sm px-3.5 py-2.5 text-[12.5px] leading-relaxed whitespace-pre-wrap">{{ active.content }}</div>
                <div v-if="active.attachments?.length" class="mt-2 flex flex-wrap gap-1.5">
                  <a
                    v-for="url in active.attachments"
                    :key="url"
                    :href="url"
                    target="_blank"
                    rel="noopener"
                    class="w-16 h-16 rounded-lg overflow-hidden border border-gray-200/70 bg-gray-50"
                  >
                    <img :src="url" alt="附件" class="w-full h-full object-cover" loading="lazy" />
                  </a>
                </div>
              </div>
            </div>

            <div v-for="r in active.replies" :key="r.id" class="flex gap-3" :class="r.is_staff ? '' : 'flex-row-reverse'">
              <span
                class="msg-avatar w-7 h-7 rounded-full text-[10px] grid place-items-center shrink-0"
                :class="r.is_staff ? 'staff' : 'user'"
              >
                {{ r.is_staff ? '官' : '我' }}
              </span>
              <div class="min-w-0 max-w-[85%]">
                <div class="text-[10.5px] text-gray-400 mb-1 inline-flex items-center gap-1.5" :class="r.is_staff ? '' : 'flex-row-reverse'">
                  <span :class="r.is_staff ? 'text-cyan-600 font-medium' : ''">{{ r.is_staff ? 'BlazeAI 支持' : '我' }}</span>
                  <span>{{ formatTime(r.created_at) }}</span>
                </div>
                <div
                  class="rounded-2xl px-3.5 py-2.5 text-[12.5px] leading-relaxed whitespace-pre-wrap"
                  :class="r.is_staff ? 'bubble-staff rounded-tl-sm' : 'bubble-self rounded-tr-sm'"
                >
                  {{ r.content }}
                </div>
                <div v-if="r.attachments?.length" class="mt-1.5 flex flex-wrap gap-1.5" :class="r.is_staff ? '' : 'justify-end'">
                  <a
                    v-for="url in r.attachments"
                    :key="url"
                    :href="url"
                    target="_blank"
                    rel="noopener"
                    class="w-16 h-16 rounded-lg overflow-hidden border border-gray-200/70 bg-gray-50"
                  >
                    <img :src="url" alt="附件" class="w-full h-full object-cover" loading="lazy" />
                  </a>
                </div>
              </div>
            </div>
          </div>

          <div class="px-5 py-3 border-t border-gray-100">
            <div v-if="active.status === 'resolved'" class="text-[11.5px] text-gray-500 text-center py-1.5">
              工单已解决，如需继续沟通请新建工单
            </div>
            <div v-else>
              <div v-if="replyFiles.length" class="mb-2 flex flex-wrap gap-1.5">
                <div v-for="(url, i) in replyFiles" :key="url" class="relative w-12 h-12 rounded-lg overflow-hidden border border-gray-200/70">
                  <img :src="url" alt="附件" class="w-full h-full object-cover" />
                  <button
                    class="absolute top-0 right-0 w-4 h-4 bg-black/60 text-white text-[9px] grid place-items-center"
                    @click="replyFiles.splice(i, 1)"
                  >
                    ×
                  </button>
                </div>
              </div>
              <div class="flex items-end gap-2">
                <button
                  class="h-9 w-9 shrink-0 rounded-lg border border-gray-200 text-gray-500 hover:bg-gray-50 grid place-items-center disabled:opacity-40"
                  :disabled="uploading || replyFiles.length >= 5"
                  title="添加图片（最多 5 张）"
                  @click="pickFiles('reply')"
                >
                  <svg viewBox="0 0 24 24" class="w-4 h-4" fill="none">
                    <path d="M4 16.5 9 11l4 4 3-3 4 4.5M4 6.5h16v11H4z" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" />
                  </svg>
                </button>
                <textarea
                  v-model="replyText"
                  rows="2"
                  class="flex-1 resize-none rounded-lg border border-gray-200 px-3 py-2 text-[12.5px] text-gray-800 placeholder:text-gray-400 outline-none focus:border-gray-900 focus:ring-4 focus:ring-gray-900/[0.06]"
                  placeholder="补充说明…"
                  @keydown.enter.exact.prevent="sendReply"
                />
                <button
                  class="h-9 px-3.5 rounded-lg bg-gray-900 text-white text-[12px] font-medium hover:bg-gray-800 disabled:opacity-40"
                  :disabled="sending || uploading || !replyText.trim()"
                  @click="sendReply"
                >
                  发送
                </button>
              </div>
            </div>
          </div>
        </template>

        <div v-else class="flex-1 grid place-items-center text-center px-6 py-10">
          <div class="max-w-[360px]">
            <div class="empty-orbit mx-auto w-16 h-16 rounded-2xl grid place-items-center">
              <svg viewBox="0 0 24 24" class="w-7 h-7" fill="none">
                <path d="M20 12.5c0 3.6-3.6 6.5-8 6.5-1 0-2-.15-2.9-.42L4 20l1.3-3.4A6.4 6.4 0 0 1 4 12.5C4 8.9 7.6 6 12 6s8 2.9 8 6.5Z" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round" />
              </svg>
            </div>
            <p class="mt-4 text-[14px] font-medium text-gray-800">你的专属支持通道</p>
            <p class="mt-1.5 text-[11.5px] leading-relaxed text-gray-500">
              还没有会话。遇到问题随时发起，平台客服会直接在这里回复你。
            </p>
            <button
              class="mt-5 h-9 px-4 inline-flex items-center gap-1.5 rounded-lg bg-gray-900 text-white text-[12px] font-medium hover:bg-gray-800"
              @click="openCreateWith()"
            >
              <svg viewBox="0 0 24 24" class="w-4 h-4" fill="none"><path d="M12 5v14M5 12h14" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" /></svg>
              发起第一个会话
            </button>
            <div class="mt-6 flex items-center justify-center gap-4 text-[10.5px] text-gray-400">
              <span class="inline-flex items-center gap-1.5"><span class="w-1.5 h-1.5 rounded-full bg-cyan-400" />通常 24h 内回复</span>
              <span class="inline-flex items-center gap-1.5"><span class="w-1.5 h-1.5 rounded-full bg-violet-400" />支持图片附件</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <input
      ref="fileInput"
      type="file"
      accept="image/jpeg,image/png,image/gif,image/webp"
      multiple
      class="hidden"
      @change="onFilesPicked"
    />

    <!-- 新建工单 -->
    <div v-if="showCreate" class="fixed inset-0 z-50 bg-black/45 backdrop-blur-[2px] flex items-center justify-center p-4" @click.self="showCreate = false">
      <div class="w-full max-w-[480px] rounded-2xl bg-white shadow-lift border border-gray-200/70 p-5 animate-rise">
        <h3 class="text-[15px] font-semibold text-gray-900">提交工单</h3>
        <p class="mt-1 text-[11.5px] text-gray-500">尽量附上模型名、请求时间与错误信息，便于快速定位</p>

        <div class="mt-4 space-y-3.5">
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block mb-1.5 text-[11.5px] font-medium text-gray-600">分类</label>
              <select v-model="draft.category" class="w-full h-10 rounded-lg border border-gray-200 px-2.5 text-[12.5px] bg-white outline-none focus:border-gray-900">
                <option v-for="c in categories" :key="c.code" :value="c.code">{{ c.name }}</option>
              </select>
            </div>
            <div>
              <label class="block mb-1.5 text-[11.5px] font-medium text-gray-600">优先级</label>
              <select v-model="draft.priority" class="w-full h-10 rounded-lg border border-gray-200 px-2.5 text-[12.5px] bg-white outline-none focus:border-gray-900">
                <option value="low">低</option>
                <option value="medium">中</option>
                <option value="high">高</option>
                <option value="urgent">紧急</option>
              </select>
            </div>
          </div>
          <div>
            <label class="block mb-1.5 text-[11.5px] font-medium text-gray-600">标题</label>
            <input v-model="draft.title" class="w-full h-10 rounded-lg border border-gray-200 px-3 text-[12.5px] outline-none focus:border-gray-900 focus:ring-4 focus:ring-gray-900/[0.06]" placeholder="一句话说明问题" />
          </div>
          <div>
            <label class="block mb-1.5 text-[11.5px] font-medium text-gray-600">详细描述</label>
            <textarea v-model="draft.content" rows="5" class="w-full rounded-lg border border-gray-200 px-3 py-2 text-[12.5px] outline-none focus:border-gray-900 focus:ring-4 focus:ring-gray-900/[0.06] resize-none" placeholder="调用时间、模型、报错信息、复现步骤…" />
          </div>
          <div>
            <div class="flex items-center justify-between mb-1.5">
              <label class="text-[11.5px] font-medium text-gray-600">图片</label>
              <span class="text-[10.5px] text-gray-400">{{ draftFiles.length }}/5</span>
            </div>
            <div class="flex flex-wrap items-center gap-1.5">
              <div v-for="(url, i) in draftFiles" :key="url" class="relative w-14 h-14 rounded-lg overflow-hidden border border-gray-200/70">
                <img :src="url" alt="附件" class="w-full h-full object-cover" />
                <button
                  class="absolute top-0 right-0 w-4 h-4 bg-black/60 text-white text-[9px] grid place-items-center"
                  @click="draftFiles.splice(i, 1)"
                >
                  ×
                </button>
              </div>
              <button
                class="w-14 h-14 rounded-lg border border-dashed border-gray-300 text-gray-400 hover:border-gray-400 hover:text-gray-600 grid place-items-center disabled:opacity-40"
                :disabled="uploading || draftFiles.length >= 5"
                @click="pickFiles('draft')"
              >
                <svg viewBox="0 0 24 24" class="w-5 h-5" fill="none">
                  <path d="M12 5v14M5 12h14" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" />
                </svg>
              </button>
            </div>
            <p class="mt-1 text-[10px] text-gray-400">支持 JPG / PNG / GIF / WebP，单张不超过 5MB</p>
          </div>
        </div>

        <p v-if="error" class="mt-3 text-[11.5px] text-red-600">{{ error }}</p>

        <div class="mt-5 flex gap-2">
          <button class="flex-1 h-9 rounded-lg border border-gray-200 text-[12.5px] text-gray-600 hover:bg-gray-50" @click="showCreate = false">取消</button>
          <button class="flex-1 h-9 rounded-lg bg-gray-900 text-white text-[12.5px] font-medium hover:bg-gray-800 disabled:opacity-40" :disabled="sending || !draft.title.trim() || !draft.content.trim()" @click="submit">
            {{ sending ? '提交中…' : '提交' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { nextTick, onMounted, reactive, ref } from 'vue'
import { ticketApi } from '@/api/platform'
import type { Ticket } from '@/types/platform'

const tickets = ref<Ticket[]>([])
const total = ref(0)
const active = ref<Ticket | null>(null)
const replyText = ref('')
const sending = ref(false)
const error = ref('')
const showCreate = ref(false)
const scrollEl = ref<HTMLElement | null>(null)
const categories = ref<{ code: string; name: string }[]>([
  { code: 'api', name: 'API 调用' },
  { code: 'billing', name: '充值与账单' },
  { code: 'account', name: '账号问题' },
  { code: 'other', name: '其他' },
])

const draft = reactive({ title: '', content: '', category: 'api', priority: 'medium' })
const draftFiles = ref<string[]>([])
const replyFiles = ref<string[]>([])
const uploading = ref(false)
const fileInput = ref<HTMLInputElement | null>(null)
let picking: 'draft' | 'reply' = 'draft'

const STATUS_TEXT: Record<string, string> = { pending: '待处理', processing: '处理中', resolved: '已解决' }
const PRIORITY_TEXT: Record<string, string> = { low: '低', medium: '中', high: '高', urgent: '紧急' }

function statusText(status: string) {
  return STATUS_TEXT[status] ?? status
}
function priorityText(priority: string) {
  return PRIORITY_TEXT[priority] ?? priority
}
function categoryText(code: string) {
  return categories.value.find((c) => c.code === code)?.name ?? code
}
function statusTone(status: string) {
  if (status === 'resolved') return 'bg-emerald-50 text-emerald-600'
  if (status === 'processing') return 'bg-sky-50 text-sky-600'
  return 'bg-amber-50 text-amber-600'
}
function dotTone(status: string) {
  if (status === 'resolved') return 'dot-resolved'
  if (status === 'processing') return 'dot-processing'
  return 'dot-pending'
}
function shortcutIcon(code: string) {
  return {
    api: 'M8 9 4 12l4 3M16 9l4 3-4 3M13.5 6l-3 12',
    billing: 'M4 7h16v10H4z M4 10h16 M7 14h3',
    account: 'M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8Z M4.5 20c0-3.6 3.4-6 7.5-6s7.5 2.4 7.5 6',
    other: 'M12 5v3M12 16v3M5 12h3M16 12h3M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6',
  }[code] ?? 'M12 5v14M5 12h14'
}
function shortcutTone(code: string) {
  return {
    api: 'bg-violet-50 text-violet-600',
    billing: 'bg-amber-50 text-amber-600',
    account: 'bg-cyan-50 text-cyan-600',
    other: 'bg-gray-100 text-gray-500',
  }[code] ?? 'bg-gray-100 text-gray-500'
}
function formatTime(value: string) {
  return new Date(value).toLocaleString('zh-CN', { hour12: false })
}
function fromNow(value: string) {
  const mins = Math.floor((Date.now() - new Date(value).getTime()) / 60000)
  if (mins < 1) return '刚刚'
  if (mins < 60) return `${mins} 分钟前`
  const hours = Math.floor(mins / 60)
  if (hours < 24) return `${hours} 小时前`
  return `${Math.floor(hours / 24)} 天前`
}

async function load() {
  try {
    const [page, cats] = await Promise.all([ticketApi.list(1, 50), ticketApi.categories()])
    tickets.value = page.items
    total.value = page.total
    categories.value = cats.length ? cats : categories.value
    if (active.value) {
      active.value = tickets.value.find((t) => t.id === active.value?.id) ?? active.value
    } else if (tickets.value.length) {
      // 默认打开最新一条，避免右侧大面积空态
      await select(tickets.value[0])
    }
  } catch (e) {
    error.value = e instanceof Error ? e.message : '加载失败'
  }
}

async function select(ticket: Ticket) {
  active.value = await ticketApi.detail(ticket.id)
  replyText.value = ''
  replyFiles.value = []
  await nextTick()
  if (scrollEl.value) scrollEl.value.scrollTop = scrollEl.value.scrollHeight
}

function pickFiles(target: 'draft' | 'reply') {
  picking = target
  fileInput.value?.click()
}

async function onFilesPicked(event: Event) {
  const input = event.target as HTMLInputElement
  const files = Array.from(input.files ?? [])
  input.value = ''
  if (!files.length) return
  const target = picking === 'draft' ? draftFiles : replyFiles
  uploading.value = true
  try {
    for (const file of files.slice(0, 5 - target.value.length)) {
      if (file.size > 5 * 1024 * 1024) {
        error.value = `${file.name} 超过 5MB`
        continue
      }
      const result = await ticketApi.upload(file)
      target.value.push(result.url)
    }
  } catch (e) {
    error.value = e instanceof Error ? e.message : '上传失败'
  } finally {
    uploading.value = false
  }
}

async function sendReply() {
  if (!active.value || !replyText.value.trim()) return
  sending.value = true
  try {
    active.value = await ticketApi.reply(
      active.value.id,
      replyText.value.trim(),
      replyFiles.value,
    )
    replyText.value = ''
    replyFiles.value = []
    await load()
    await nextTick()
    if (scrollEl.value) scrollEl.value.scrollTop = scrollEl.value.scrollHeight
  } catch (e) {
    error.value = e instanceof Error ? e.message : '发送失败'
  } finally {
    sending.value = false
  }
}

function openCreateWith(code?: string) {
  openCreate(code)
}

function openCreate(category?: string) {
  draft.title = ''
  draft.content = ''
  draft.category = category ?? 'api'
  draft.priority = 'medium'
  error.value = ''
  draftFiles.value = []
  showCreate.value = true
}

async function submit() {
  sending.value = true
  try {
    const created = await ticketApi.create({
      title: draft.title.trim(),
      content: draft.content.trim(),
      category: draft.category,
      priority: draft.priority,
      attachments: draftFiles.value,
    })
    showCreate.value = false
    await load()
    active.value = created
  } catch (e) {
    error.value = e instanceof Error ? e.message : '提交失败'
  } finally {
    sending.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.support-hero { border: 1px solid rgba(255,255,255,0.06); }
.empty-orbit {
  background: linear-gradient(140deg, rgba(34,211,238,.12), rgba(139,92,246,.14));
  border: 1px solid rgb(var(--c-gray-200));
  color: rgb(var(--c-gray-400));
  box-shadow: 0 0 0 8px rgb(var(--c-gray-50)), 0 0 0 9px rgb(var(--c-gray-200) / .6);
}
.hero-dots {
  background-image: radial-gradient(circle at 1px 1px, rgba(255,255,255,0.26) 1px, transparent 0);
  background-size: 20px 20px;
  mask-image: radial-gradient(ellipse at 80% 50%, #000 14%, transparent 72%);
  -webkit-mask-image: radial-gradient(ellipse at 80% 50%, #000 14%, transparent 72%);
}
.shortcut-card { transition: border-color .18s, transform .18s, box-shadow .18s; }
.shortcut-card:hover { border-color: rgb(var(--c-gray-400)); transform: translateY(-2px); box-shadow: 0 12px 24px -18px rgba(16,24,40,.4); }
.ticket-row { transition: background .16s; }
.ticket-row:hover { background: rgb(var(--c-gray-50)); }
.ticket-row.active { background: linear-gradient(90deg, rgb(var(--c-gray-100)), transparent); }
.ticket-row.active::before {
  content: ''; position: absolute; left: 0; top: 12%; bottom: 12%; width: 3px;
  border-radius: 0 3px 3px 0; background: linear-gradient(180deg, #22d3ee, #8b5cf6);
}
.status-dot { width: 6px; height: 6px; border-radius: 999px; display: inline-block; }
.dot-pending { background: #f59e0b; box-shadow: 0 0 6px rgba(245,158,11,.45); }
.dot-processing { background: #38bdf8; box-shadow: 0 0 6px rgba(56,189,248,.45); }
.dot-resolved { background: #34d399; box-shadow: 0 0 6px rgba(52,211,153,.45); }
.priority-tag { font-size: 10px; }
.priority-tag.p-urgent { color: #e11d48; }
.priority-tag.p-high { color: #d97706; }
.priority-tag.p-medium { color: #0891b2; }
.priority-tag.p-low { color: #9ca3af; }
.ticket-id { font-size: 10.5px; color: rgb(var(--c-gray-400)); opacity: .7; }
.msg-avatar.user { background: rgb(var(--c-gray-100)); color: rgb(var(--c-gray-500)); }
.msg-avatar.staff { background: linear-gradient(135deg, #22d3ee, #8b5cf6); color: #0b0e14; }
.bubble-user { background: rgb(var(--c-gray-50)); border: 1px solid rgb(var(--c-gray-200) / .7); color: rgb(var(--c-gray-700)); }
.bubble-staff { background: rgb(var(--c-white)); border: 1px solid rgb(var(--c-gray-200) / .7); color: rgb(var(--c-gray-700)); box-shadow: 0 6px 18px -14px rgba(16,24,40,.35); }
.bubble-self { background: linear-gradient(135deg, #0e7490, #6d28d9); color: #fff; box-shadow: 0 8px 20px -14px rgba(109,40,217,.7); }
</style>
