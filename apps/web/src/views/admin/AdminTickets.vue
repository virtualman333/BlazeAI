<template>
  <div class="flex flex-col gap-4">
    <div class="flex flex-wrap items-center gap-2">
      <div class="flex items-center gap-1 p-1 rounded-lg bg-white border border-gray-200/80 shadow-panel">
        <button
          v-for="t in STATUS_TABS"
          :key="t.value"
          class="h-7 px-2.5 rounded-md text-[11.5px] transition-colors"
          :class="status === t.value ? 'bg-gray-900 text-white' : 'text-gray-500 hover:text-gray-900'"
          @click="status = t.value; load(1)"
        >
          {{ t.label }}
        </button>
      </div>
      <div class="relative">
        <svg viewBox="0 0 24 24" class="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-gray-400" fill="none">
          <circle cx="11" cy="11" r="6.2" stroke="currentColor" stroke-width="1.6" />
          <path d="m16 16 4 4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" />
        </svg>
        <input
          v-model="keyword"
          class="h-9 w-[220px] pl-8 pr-2.5 rounded-lg border border-gray-200 bg-white text-[12px] outline-none focus:border-gray-400"
          placeholder="搜索标题或内容"
          @keyup.enter="load(1)"
        />
      </div>
      <span class="text-[11.5px] text-gray-400">共 {{ page.total }} 条</span>
      <p v-if="message" class="text-[12px]" :class="tone === 'error' ? 'text-red-600' : 'text-emerald-600'">{{ message }}</p>
    </div>

    <div class="surface overflow-hidden">
      <table class="w-full text-[12px]">
        <thead class="bg-gray-50/80 text-gray-500">
          <tr>
            <th class="text-left font-medium px-4 py-2.5">工单</th>
            <th class="text-left font-medium px-4 py-2.5 w-[110px]">分类</th>
            <th class="text-left font-medium px-4 py-2.5 w-[100px]">优先级</th>
            <th class="text-left font-medium px-4 py-2.5 w-[100px]">状态</th>
            <th class="text-left font-medium px-4 py-2.5 w-[130px]">提交人</th>
            <th class="text-left font-medium px-4 py-2.5 w-[160px]">更新时间</th>
            <th class="w-[80px]" />
          </tr>
        </thead>
        <tbody>
          <tr v-for="t in items" :key="t.id" class="border-t border-gray-100 hover:bg-gray-50/60">
            <td class="px-4 py-2.5">
              <div class="font-medium text-gray-900 truncate max-w-[380px]">#{{ t.id }} {{ t.title }}</div>
              <div class="text-[11px] text-gray-400 truncate max-w-[380px]">{{ t.content }}</div>
            </td>
            <td class="px-4 py-2.5 text-gray-600">{{ categoryLabel(t.category) }}</td>
            <td class="px-4 py-2.5">
              <span class="text-[10.5px] px-1.5 py-0.5 rounded" :class="priorityTone(t.priority)">{{ priorityLabel(t.priority) }}</span>
            </td>
            <td class="px-4 py-2.5">
              <span class="text-[10.5px] px-1.5 py-0.5 rounded" :class="statusTone(t.status)">{{ statusLabel(t.status) }}</span>
            </td>
            <td class="px-4 py-2.5 text-gray-600">{{ t.username || '—' }}</td>
            <td class="px-4 py-2.5 text-gray-400 tabular-nums">{{ fmt(t.updated_at) }}</td>
            <td class="px-4 py-2.5 text-right">
              <button class="h-7 px-2 rounded-md border border-gray-200 text-[11px] text-gray-600 hover:border-gray-300" @click="open(t.id)">
                处理
              </button>
            </td>
          </tr>
        </tbody>
      </table>
      <div v-if="!items.length" class="px-6 py-16 text-center text-[12px] text-gray-400">没有符合条件的工单</div>
      <div v-if="page.total > page.page_size" class="flex items-center justify-between px-4 py-2.5 border-t border-gray-100">
        <span class="text-[11px] text-gray-400">第 {{ page.page }} / {{ Math.ceil(page.total / page.page_size) }} 页</span>
        <div class="flex gap-1.5">
          <button class="h-7 px-2.5 rounded-md border border-gray-200 text-[11px] text-gray-600 disabled:opacity-40" :disabled="page.page <= 1" @click="load(page.page - 1)">上一页</button>
          <button class="h-7 px-2.5 rounded-md border border-gray-200 text-[11px] text-gray-600 disabled:opacity-40" :disabled="page.page * page.page_size >= page.total" @click="load(page.page + 1)">下一页</button>
        </div>
      </div>
    </div>

    <!-- 详情 -->
    <div v-if="detail" class="fixed inset-0 z-50 bg-black/45 backdrop-blur-[2px] flex items-center justify-center p-4" @click.self="detail = null">
      <div class="w-full max-w-[620px] max-h-[86vh] flex flex-col rounded-2xl bg-white shadow-lift border border-gray-200/70 animate-rise">
        <div class="px-5 pt-4 pb-3 border-b border-gray-100">
          <div class="flex items-center gap-2">
            <span class="text-[10.5px] px-1.5 py-0.5 rounded" :class="statusTone(detail.status)">{{ statusLabel(detail.status) }}</span>
            <span class="text-[10.5px] px-1.5 py-0.5 rounded" :class="priorityTone(detail.priority)">{{ priorityLabel(detail.priority) }}</span>
            <span class="text-[11px] text-gray-400">#{{ detail.id }} · {{ detail.username || '—' }} · {{ fmt(detail.created_at) }}</span>
            <button class="ml-auto w-7 h-7 grid place-items-center rounded-md text-gray-400 hover:text-gray-900 hover:bg-gray-100" @click="detail = null">
              <svg viewBox="0 0 24 24" class="w-4 h-4" fill="none"><path d="m7 7 10 10M17 7 7 17" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" /></svg>
            </button>
          </div>
          <h3 class="mt-2 text-[15px] font-semibold text-gray-900">{{ detail.title }}</h3>
          <p class="mt-1.5 text-[12.5px] leading-relaxed text-gray-600 whitespace-pre-wrap">{{ detail.content }}</p>
        </div>

        <div class="flex-1 overflow-y-auto px-5 py-3 space-y-2.5">
          <div v-if="!detail.replies.length" class="text-[11.5px] text-gray-400 py-6 text-center">暂无回复</div>
          <div v-for="r in detail.replies" :key="r.id" class="flex" :class="r.is_staff ? 'justify-end' : 'justify-start'">
            <div
              class="max-w-[78%] rounded-xl px-3 py-2"
              :class="r.is_staff ? 'bg-gray-900 text-white' : 'bg-gray-100 text-gray-700'"
            >
              <div class="text-[10px] opacity-60">{{ r.is_staff ? '客服' : r.username || '用户' }} · {{ fmt(r.created_at) }}</div>
              <p class="mt-0.5 text-[12px] leading-relaxed whitespace-pre-wrap">{{ r.content }}</p>
            </div>
          </div>
        </div>

        <div class="px-5 py-3 border-t border-gray-100">
          <textarea
            v-model="replyText"
            rows="2"
            class="w-full resize-none rounded-lg border border-gray-200 px-2.5 py-2 text-[12px] outline-none focus:border-gray-400"
            placeholder="输入回复内容，发送后工单转为处理中"
          />
          <div class="mt-2 flex items-center gap-2">
            <button
              v-for="s in ADMIN_STATUS"
              :key="s.value"
              class="h-7 px-2.5 rounded-md border text-[11px] transition-colors"
              :class="detail.status === s.value ? 'border-gray-900 text-gray-900 bg-gray-50' : 'border-gray-200 text-gray-500 hover:border-gray-300'"
              @click="patchStatus(s.value)"
            >
              {{ s.label }}
            </button>
            <button
              class="ml-auto h-8 px-3.5 rounded-lg bg-gray-900 text-white text-[12px] font-medium hover:bg-gray-800 disabled:opacity-40"
              :disabled="!replyText.trim() || busy"
              @click="sendReply"
            >
              {{ busy ? '发送中' : '发送回复' }}
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { adminOpsApi } from '@/api/platform'
import type { Ticket, TicketPage } from '@/types/platform'

const STATUS_TABS = [
  { value: '', label: '全部' },
  { value: 'pending', label: '待处理' },
  { value: 'processing', label: '处理中' },
  { value: 'resolved', label: '已解决' },
]
const ADMIN_STATUS = [
  { value: 'processing', label: '处理中' },
  { value: 'resolved', label: '标记已解决' },
]

const CATEGORY: Record<string, string> = {
  billing: '充值与计费',
  api: 'API 调用',
  model: '模型效果',
  account: '账号问题',
  other: '其他',
}
const PRIORITY: Record<string, string> = { low: '低', medium: '中', high: '高', urgent: '紧急' }
const STATUS: Record<string, string> = { pending: '待处理', processing: '处理中', resolved: '已解决' }

const status = ref('')
const keyword = ref('')
const items = ref<Ticket[]>([])
const page = reactive<TicketPage>({ items: [], total: 0, page: 1, page_size: 20 })
const detail = ref<Ticket | null>(null)
const replyText = ref('')
const busy = ref(false)
const message = ref('')
const tone = ref<'ok' | 'error'>('ok')

const categoryLabel = (v: string) => CATEGORY[v] ?? v
const priorityLabel = (v: string) => PRIORITY[v] ?? v
const statusLabel = (v: string) => STATUS[v] ?? v

function priorityTone(v: string) {
  if (v === 'high' || v === 'urgent') return 'bg-rose-50 text-rose-600'
  if (v === 'low') return 'bg-gray-100 text-gray-500'
  return 'bg-sky-50 text-sky-600'
}

function statusTone(v: string) {
  if (v === 'resolved') return 'bg-emerald-50 text-emerald-600'
  if (v === 'processing') return 'bg-amber-50 text-amber-600'
  return 'bg-gray-100 text-gray-600'
}

function fmt(v: string) {
  if (!v) return '—'
  const d = new Date(v)
  if (Number.isNaN(d.getTime())) return v
  return `${d.getMonth() + 1}/${d.getDate()} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

function say(text: string, t: 'ok' | 'error' = 'ok') {
  message.value = text
  tone.value = t
  window.setTimeout(() => (message.value = ''), 2600)
}

async function load(p = 1) {
  const res = await adminOpsApi.tickets({ page: p, page_size: page.page_size, status: status.value, keyword: keyword.value.trim() })
  Object.assign(page, res)
  items.value = res.items
}

async function open(id: number) {
  detail.value = await adminOpsApi.ticket(id)
  replyText.value = ''
}

async function sendReply() {
  if (!detail.value) return
  busy.value = true
  try {
    detail.value = await adminOpsApi.replyTicket(detail.value.id, replyText.value.trim())
    replyText.value = ''
    say('回复已发送')
    await load(page.page)
  } catch (e) {
    say((e as Error).message || '发送失败', 'error')
  } finally {
    busy.value = false
  }
}

async function patchStatus(next: string) {
  if (!detail.value) return
  try {
    detail.value = await adminOpsApi.patchTicket(detail.value.id, { status: next })
    say(`已标记为${statusLabel(next)}`)
    await load(page.page)
  } catch (e) {
    say((e as Error).message || '操作失败', 'error')
  }
}

onMounted(() => void load())
</script>
