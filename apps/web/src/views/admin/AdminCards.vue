<template>
  <div class="flex flex-col gap-4">
    <div class="flex flex-wrap items-center gap-2">
      <select v-model="statusFilter" class="h-9 rounded-lg border border-gray-200 bg-white px-2.5 text-[12px] text-gray-700" @change="reload">
        <option value="">全部状态</option>
        <option value="unused">未使用</option>
        <option value="used">已使用</option>
        <option value="disabled">已作废</option>
      </select>
      <input v-model="keyword" class="h-9 w-[200px] rounded-lg border border-gray-200 bg-white px-2.5 text-[12px] text-gray-700 placeholder:text-gray-400" placeholder="搜索卡密 / 批次" @keyup.enter="reload" />
      <button class="h-9 px-3 rounded-lg border border-gray-200 text-[12px] text-gray-600 hover:bg-white" @click="reload">查询</button>
      <span class="text-[11.5px] text-gray-400">未使用 {{ page.unused }} 张</span>
      <button class="ml-auto h-9 px-3.5 rounded-lg bg-gray-900 text-white text-[12px] font-medium hover:bg-gray-800" @click="openGenerate">
        生成卡密
      </button>
    </div>

    <p v-if="message" class="text-[12px]" :class="tone === 'error' ? 'text-red-600' : 'text-emerald-600'">{{ message }}</p>

    <div class="surface overflow-hidden">
      <div class="overflow-x-auto">
        <table class="w-full text-[12px]">
          <thead>
            <tr class="text-left text-[11px] text-gray-400 border-b border-gray-100 bg-gray-50/60">
              <th class="px-4 py-2.5 font-normal">卡密</th>
              <th class="px-4 py-2.5 font-normal">积分</th>
              <th class="px-4 py-2.5 font-normal">批次</th>
              <th class="px-4 py-2.5 font-normal">状态</th>
              <th class="px-4 py-2.5 font-normal">使用人</th>
              <th class="px-4 py-2.5 font-normal">使用时间</th>
              <th class="px-4 py-2.5 font-normal">创建时间</th>
              <th class="px-4 py-2.5 font-normal"></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="c in page.items" :key="c.id" class="border-b border-gray-50 hover:bg-gray-50/50">
              <td class="px-4 py-2.5 font-mono text-[11.5px] text-gray-800 tracking-wide">{{ c.code }}</td>
              <td class="px-4 py-2.5 text-gray-700 tabular-nums">{{ c.credits }}</td>
              <td class="px-4 py-2.5 text-gray-500 font-mono text-[11px]">{{ c.batch_no || '-' }}</td>
              <td class="px-4 py-2.5">
                <span class="text-[10.5px] px-1.5 py-0.5 rounded" :class="toneOf(c.status)">{{ statusText(c.status) }}</span>
              </td>
              <td class="px-4 py-2.5 text-gray-600">{{ c.used_by_name || '-' }}</td>
              <td class="px-4 py-2.5 text-gray-500 whitespace-nowrap">{{ c.used_at ? formatTime(c.used_at) : '-' }}</td>
              <td class="px-4 py-2.5 text-gray-400 whitespace-nowrap">{{ formatTime(c.created_at) }}</td>
              <td class="px-4 py-2.5 text-right">
                <button v-if="c.status === 'unused'" class="text-[11.5px] text-red-500 hover:underline" @click="disable(c)">作废</button>
              </td>
            </tr>
            <tr v-if="!page.items.length">
              <td colspan="8" class="px-4 py-14 text-center text-[12px] text-gray-400">还没有卡密，点右上角生成</td>
            </tr>
          </tbody>
        </table>
      </div>
      <div v-if="page.total > page.page_size" class="px-4 py-3 border-t border-gray-100 flex items-center justify-between text-[11.5px] text-gray-500">
        <span>共 {{ page.total }} 张</span>
        <div class="flex gap-2">
          <button class="h-7 px-2.5 rounded-md border border-gray-200 disabled:opacity-40" :disabled="page.page <= 1" @click="go(page.page - 1)">上一页</button>
          <button class="h-7 px-2.5 rounded-md border border-gray-200 disabled:opacity-40" :disabled="page.page >= Math.ceil(page.total / page.page_size)" @click="go(page.page + 1)">下一页</button>
        </div>
      </div>
    </div>

    <!-- 生成 -->
    <div v-if="showGenerate" class="fixed inset-0 z-50 bg-black/45 backdrop-blur-[2px] flex items-center justify-center p-4" @click.self="showGenerate = false">
      <div class="w-full max-w-[460px] rounded-2xl bg-white shadow-lift border border-gray-200/70 p-5 animate-rise">
        <h3 class="text-[15px] font-semibold text-gray-900">批量生成卡密</h3>
        <p class="mt-1 text-[11.5px] text-gray-500">每张卡密一次核销，直接充入对应积分</p>

        <div class="mt-4 grid grid-cols-2 gap-3">
          <div>
            <label class="block mb-1.5 text-[11.5px] font-medium text-gray-600">每张积分</label>
            <input v-model.number="form.credits" type="number" min="1" class="inp" />
          </div>
          <div>
            <label class="block mb-1.5 text-[11.5px] font-medium text-gray-600">数量</label>
            <input v-model.number="form.count" type="number" min="1" max="1000" class="inp" />
          </div>
        </div>
        <div class="mt-3">
          <label class="block mb-1.5 text-[11.5px] font-medium text-gray-600">批次号（留空自动）</label>
          <input v-model="form.batch_no" class="inp" placeholder="例如 双十二-100元" />
        </div>
        <div class="mt-3">
          <label class="block mb-1.5 text-[11.5px] font-medium text-gray-600">备注</label>
          <input v-model="form.remark" class="inp" placeholder="渠道 / 活动来源" />
        </div>

        <div class="mt-5 flex gap-2">
          <button class="flex-1 h-9 rounded-lg border border-gray-200 text-[12.5px] text-gray-600 hover:bg-gray-50" @click="showGenerate = false">取消</button>
          <button class="flex-1 h-9 rounded-lg bg-gray-900 text-white text-[12.5px] font-medium hover:bg-gray-800 disabled:opacity-40" :disabled="busy || !form.credits || !form.count" @click="generate">
            {{ busy ? '生成中…' : '生成' }}
          </button>
        </div>
      </div>
    </div>

    <!-- 生成结果 -->
    <div v-if="generated.length" class="fixed inset-0 z-50 bg-black/45 backdrop-blur-[2px] flex items-center justify-center p-4" @click.self="generated = []">
      <div class="w-full max-w-[480px] rounded-2xl bg-white shadow-lift border border-gray-200/70 p-5 animate-rise">
        <div class="flex items-center justify-between">
          <h3 class="text-[15px] font-semibold text-gray-900">已生成 {{ generated.length }} 张</h3>
          <button class="text-[11.5px] text-gray-500 hover:text-gray-900" @click="copyAll">{{ copied ? '已复制' : '复制全部' }}</button>
        </div>
        <div class="mt-3 max-h-[300px] overflow-y-auto rounded-lg bg-gray-50 border border-gray-200/70 p-3 font-mono text-[11.5px] text-gray-800 leading-relaxed whitespace-pre-wrap break-all">
          {{ generated.join('\n') }}
        </div>
        <button class="mt-4 w-full h-9 rounded-lg bg-gray-900 text-white text-[12.5px] font-medium hover:bg-gray-800" @click="generated = []">完成</button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { adminOpsApi } from '@/api/platform'
import type { CardItem, CardPage } from '@/types/platform'

const page = ref<CardPage>({ items: [], total: 0, page: 1, page_size: 30, unused: 0 })
const statusFilter = ref('')
const keyword = ref('')
const showGenerate = ref(false)
const busy = ref(false)
const generated = ref<string[]>([])
const copied = ref(false)
const message = ref('')
const tone = ref<'ok' | 'error'>('ok')

const form = reactive({ credits: 10000, count: 10, batch_no: '', remark: '' })

function notify(text: string, t: 'ok' | 'error' = 'ok') {
  message.value = text
  tone.value = t
  setTimeout(() => (message.value = ''), 4000)
}

function statusText(status: string) {
  return { unused: '未使用', used: '已使用', disabled: '已作废' }[status] ?? status
}
function toneOf(status: string) {
  if (status === 'unused') return 'bg-emerald-50 text-emerald-600'
  if (status === 'used') return 'bg-gray-100 text-gray-500'
  return 'bg-red-50 text-red-600'
}
function formatTime(value: string) {
  return new Date(value).toLocaleString('zh-CN', { hour12: false })
}

async function load() {
  try {
    page.value = await adminOpsApi.cards({
      page: page.value.page,
      page_size: 30,
      status: statusFilter.value,
      keyword: keyword.value.trim(),
    })
  } catch (e) {
    notify(e instanceof Error ? e.message : '加载失败', 'error')
  }
}

async function reload() {
  page.value.page = 1
  await load()
}

async function go(next: number) {
  page.value.page = next
  await load()
}

function openGenerate() {
  form.credits = 10000
  form.count = 10
  form.batch_no = ''
  form.remark = ''
  showGenerate.value = true
}

async function generate() {
  busy.value = true
  try {
    const res = await adminOpsApi.generateCards({ ...form })
    generated.value = res.codes
    showGenerate.value = false
    notify(`批次 ${res.batch_no} 生成 ${res.count} 张`)
    await reload()
  } catch (e) {
    notify(e instanceof Error ? e.message : '生成失败', 'error')
  } finally {
    busy.value = false
  }
}

async function disable(card: CardItem) {
  if (!window.confirm(`作废卡密 ${card.code}？`)) return
  try {
    await adminOpsApi.disableCard(card.id)
    await load()
  } catch (e) {
    notify(e instanceof Error ? e.message : '操作失败', 'error')
  }
}

async function copyAll() {
  try {
    await navigator.clipboard.writeText(generated.value.join('\n'))
    copied.value = true
    setTimeout(() => (copied.value = false), 1600)
  } catch {
    copied.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.inp {
  @apply w-full h-10 rounded-lg border border-gray-200 bg-white px-3 text-[12.5px] text-gray-900 placeholder:text-gray-400 outline-none transition-all focus:border-gray-900 focus:ring-4 focus:ring-gray-900/[0.06];
}
</style>
