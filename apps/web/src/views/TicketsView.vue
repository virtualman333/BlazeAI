<template>
  <div class="flex flex-col gap-6">
    <div class="flex items-end justify-between gap-4">
      <div>
        <h1 class="text-[22px] font-semibold tracking-tight text-gray-900">工单</h1>
        <p class="mt-1 text-[13px] text-gray-500">API 报错、扣费异常、账号问题都可以在这里提交，管理员回复会出现在会话里</p>
      </div>
      <button
        class="h-9 px-3.5 inline-flex items-center gap-1.5 rounded-lg bg-gray-900 text-white text-[12.5px] font-medium hover:bg-gray-800"
        @click="openCreate"
      >
        <svg viewBox="0 0 24 24" class="w-3.5 h-3.5" fill="none">
          <path d="M12 5v14M5 12h14" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" />
        </svg>
        提交工单
      </button>
    </div>

    <div class="grid lg:grid-cols-[360px_1fr] gap-4 items-start">
      <!-- 列表 -->
      <div class="surface overflow-hidden">
        <div class="px-4 py-3 border-b border-gray-100 flex items-center justify-between">
          <span class="text-[12.5px] font-medium text-gray-900">我的工单</span>
          <span class="text-[11px] text-gray-400">{{ total }} 条</span>
        </div>
        <div v-if="!tickets.length" class="px-4 py-12 text-center text-[12px] text-gray-400">
          暂无工单
        </div>
        <button
          v-for="t in tickets"
          :key="t.id"
          class="w-full text-left px-4 py-3.5 border-b border-gray-50 last:border-0 transition-colors"
          :class="active?.id === t.id ? 'bg-gray-50' : 'hover:bg-gray-50/60'"
          @click="select(t)"
        >
          <div class="flex items-center gap-2">
            <span class="text-[12.5px] text-gray-900 truncate flex-1">{{ t.title }}</span>
            <span class="text-[10px] px-1.5 py-0.5 rounded shrink-0" :class="statusTone(t.status)">
              {{ statusText(t.status) }}
            </span>
          </div>
          <div class="mt-1.5 flex items-center gap-2 text-[10.5px] text-gray-400">
            <span>{{ categoryText(t.category) }}</span>
            <span>·</span>
            <span>{{ t.replies.length }} 条回复</span>
            <span class="ml-auto">{{ fromNow(t.updated_at) }}</span>
          </div>
        </button>
      </div>

      <!-- 详情 -->
      <div class="surface min-h-[420px] flex flex-col">
        <template v-if="active">
          <div class="px-5 py-4 border-b border-gray-100">
            <div class="flex items-start justify-between gap-3">
              <div class="min-w-0">
                <h2 class="text-[14px] font-medium text-gray-900 truncate">{{ active.title }}</h2>
                <div class="mt-1 flex items-center gap-2 text-[11px] text-gray-400">
                  <span>{{ categoryText(active.category) }}</span>
                  <span>·</span>
                  <span>{{ formatTime(active.created_at) }}</span>
                  <span>·</span>
                  <span>优先级 {{ priorityText(active.priority) }}</span>
                </div>
              </div>
              <span class="text-[10.5px] px-2 py-1 rounded shrink-0" :class="statusTone(active.status)">
                {{ statusText(active.status) }}
              </span>
            </div>
          </div>

          <div ref="scrollEl" class="flex-1 overflow-y-auto px-5 py-4 space-y-4 max-h-[520px]">
            <div class="flex gap-3">
              <span class="w-7 h-7 rounded-full bg-gray-100 text-gray-600 text-[10px] grid place-items-center shrink-0">我</span>
              <div class="min-w-0">
                <div class="rounded-xl rounded-tl-sm bg-gray-50 border border-gray-200/70 px-3.5 py-2.5 text-[12.5px] leading-relaxed text-gray-700 whitespace-pre-wrap">{{ active.content }}</div>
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
                class="w-7 h-7 rounded-full text-[10px] grid place-items-center shrink-0"
                :class="r.is_staff ? 'bg-gray-900 text-white' : 'bg-gray-100 text-gray-600'"
              >
                {{ r.is_staff ? '官' : '我' }}
              </span>
              <div class="min-w-0 max-w-[85%]">
                <div class="text-[10.5px] text-gray-400 mb-1" :class="r.is_staff ? '' : 'text-right'">
                  {{ r.is_staff ? '平台客服' : '我' }} · {{ formatTime(r.created_at) }}
                </div>
                <div
                  class="rounded-xl px-3.5 py-2.5 text-[12.5px] leading-relaxed whitespace-pre-wrap"
                  :class="r.is_staff ? 'bg-white border border-gray-200/70 text-gray-700 rounded-tl-sm' : 'bg-gray-900 text-white rounded-tr-sm'"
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

        <div v-else class="flex-1 grid place-items-center text-center px-6">
          <div>
            <div class="mx-auto w-11 h-11 rounded-xl bg-gray-50 border border-gray-200/70 grid place-items-center text-gray-400">
              <svg viewBox="0 0 24 24" class="w-5 h-5" fill="none">
                <path d="M20 12.5c0 3.6-3.6 6.5-8 6.5-1 0-2-.15-2.9-.42L4 20l1.3-3.4A6.4 6.4 0 0 1 4 12.5C4 8.9 7.6 6 12 6s8 2.9 8 6.5Z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" />
              </svg>
            </div>
            <p class="mt-3 text-[13px] text-gray-700">选择左侧工单查看会话</p>
            <p class="mt-1 text-[11.5px] text-gray-500">或提交一条新的问题</p>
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

function openCreate() {
  draft.title = ''
  draft.content = ''
  draft.category = 'api'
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
