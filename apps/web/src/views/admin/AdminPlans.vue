<template>
  <div class="flex flex-col gap-4">
    <div class="flex items-center justify-between">
      <p class="text-[12px] text-gray-500">套餐决定用户充值页展示的价格与到账积分，积分按 1 积分 = 0.01 元换算</p>
      <button class="h-9 px-3.5 rounded-lg bg-gray-900 text-white text-[12px] font-medium hover:bg-gray-800" @click="openEdit()">
        新增套餐
      </button>
    </div>

    <p v-if="message" class="text-[12px]" :class="tone === 'error' ? 'text-red-600' : 'text-emerald-600'">{{ message }}</p>

    <div v-if="plans.length" class="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
      <div v-for="p in plans" :key="p.id" class="surface p-4">
        <div class="flex items-start justify-between">
          <div class="text-[13px] font-medium text-gray-900">{{ p.name }}</div>
          <span v-if="p.badge" class="text-[9.5px] px-1.5 py-0.5 rounded-full bg-gray-900 text-white">{{ p.badge }}</span>
        </div>
        <div class="mt-2 flex items-baseline gap-1">
          <span class="text-[11px] text-gray-500">¥</span>
          <span class="text-[22px] leading-none font-semibold text-gray-900 tabular-nums">{{ (p.price_cents / 100).toFixed(2) }}</span>
        </div>
        <div class="mt-1.5 text-[11.5px] text-gray-600">
          {{ p.credits }} 积分
          <span v-if="p.bonus_credits" class="text-emerald-600">+ 送 {{ p.bonus_credits }}</span>
        </div>
        <p v-if="p.description" class="mt-2 text-[11px] text-gray-400 line-clamp-2">{{ p.description }}</p>
        <div class="mt-3 flex items-center gap-2">
          <span class="text-[10.5px] px-1.5 py-0.5 rounded" :class="p.enabled ? 'bg-emerald-50 text-emerald-600' : 'bg-gray-100 text-gray-500'">
            {{ p.enabled ? '在售' : '停售' }}
          </span>
          <div class="ml-auto flex gap-1.5">
            <button class="h-7 px-2 rounded-md border border-gray-200 text-[11px] text-gray-600 hover:border-gray-300" @click="openEdit(p)">编辑</button>
            <button v-if="p.enabled" class="h-7 px-2 rounded-md border border-red-200/70 text-[11px] text-red-500 hover:bg-red-50" @click="remove(p)">停售</button>
          </div>
        </div>
      </div>
    </div>
    <div v-else class="surface px-6 py-16 text-center text-[12px] text-gray-400">
      还没有充值套餐，新增一个后用户端才会出现购买入口
    </div>

    <div v-if="showEdit" class="fixed inset-0 z-50 bg-black/45 backdrop-blur-[2px] flex items-center justify-center p-4" @click.self="showEdit = false">
      <div class="w-full max-w-[460px] rounded-2xl bg-white shadow-lift border border-gray-200/70 p-5 animate-rise">
        <h3 class="text-[15px] font-semibold text-gray-900">{{ editing ? '编辑套餐' : '新增套餐' }}</h3>

        <div class="mt-4 grid grid-cols-2 gap-3">
          <div class="col-span-2">
            <label class="lbl">名称</label>
            <input v-model="form.name" class="inp" placeholder="例如 入门包 / 专业包" />
          </div>
          <div>
            <label class="lbl">价格（元）</label>
            <input v-model.number="form.yuan" type="number" min="0.01" step="0.01" class="inp" />
          </div>
          <div>
            <label class="lbl">到账积分</label>
            <input v-model.number="form.credits" type="number" min="1" class="inp" />
          </div>
          <div>
            <label class="lbl">赠送积分</label>
            <input v-model.number="form.bonus_credits" type="number" min="0" class="inp" />
          </div>
          <div>
            <label class="lbl">角标（选填）</label>
            <input v-model="form.badge" class="inp" placeholder="热门 / 超值" />
          </div>
          <div class="col-span-2">
            <label class="lbl">说明</label>
            <input v-model="form.description" class="inp" placeholder="一句话说明" />
          </div>
          <div>
            <label class="lbl">排序（越小越前）</label>
            <input v-model.number="form.sort_order" type="number" class="inp" />
          </div>
          <div class="flex items-end pb-2">
            <label class="inline-flex items-center gap-2 text-[12px] text-gray-600">
              <input v-model="form.enabled" type="checkbox" class="w-3.5 h-3.5 rounded border-gray-300" />
              在售
            </label>
          </div>
        </div>

        <p v-if="error" class="mt-3 text-[11.5px] text-red-600">{{ error }}</p>

        <div class="mt-5 flex gap-2">
          <button class="flex-1 h-9 rounded-lg border border-gray-200 text-[12.5px] text-gray-600 hover:bg-gray-50" @click="showEdit = false">取消</button>
          <button class="flex-1 h-9 rounded-lg bg-gray-900 text-white text-[12.5px] font-medium hover:bg-gray-800 disabled:opacity-40" :disabled="busy || !form.name.trim()" @click="save">
            {{ busy ? '保存中…' : '保存' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { adminOpsApi } from '@/api/platform'
import type { Plan } from '@/types/platform'

const plans = ref<Plan[]>([])
const showEdit = ref(false)
const editing = ref<Plan | null>(null)
const busy = ref(false)
const error = ref('')
const message = ref('')
const tone = ref<'ok' | 'error'>('ok')

const form = reactive({
  name: '',
  yuan: 10,
  credits: 1000,
  bonus_credits: 0,
  badge: '',
  description: '',
  sort_order: 100,
  enabled: true,
})

function notify(text: string, t: 'ok' | 'error' = 'ok') {
  message.value = text
  tone.value = t
  setTimeout(() => (message.value = ''), 4000)
}

async function load() {
  try {
    plans.value = await adminOpsApi.plans()
  } catch (e) {
    notify(e instanceof Error ? e.message : '加载失败', 'error')
  }
}

function openEdit(plan?: Plan) {
  editing.value = plan ?? null
  error.value = ''
  form.name = plan?.name ?? ''
  form.yuan = plan ? plan.price_cents / 100 : 10
  form.credits = plan?.credits ?? 1000
  form.bonus_credits = plan?.bonus_credits ?? 0
  form.badge = plan?.badge ?? ''
  form.description = plan?.description ?? ''
  form.sort_order = plan?.sort_order ?? 100
  form.enabled = plan?.enabled ?? true
  showEdit.value = true
}

async function save() {
  busy.value = true
  error.value = ''
  const payload = {
    name: form.name.trim(),
    price_cents: Math.round(form.yuan * 100),
    credits: form.credits,
    bonus_credits: form.bonus_credits,
    badge: form.badge.trim() || null,
    description: form.description.trim() || null,
    sort_order: form.sort_order,
    enabled: form.enabled,
  }
  try {
    if (editing.value) {
      await adminOpsApi.updatePlan(editing.value.id, payload)
    } else {
      await adminOpsApi.createPlan(payload)
    }
    showEdit.value = false
    notify('已保存')
    await load()
  } catch (e) {
    error.value = e instanceof Error ? e.message : '保存失败'
  } finally {
    busy.value = false
  }
}

async function remove(plan: Plan) {
  if (!window.confirm(`停售套餐「${plan.name}」？用户端将不再展示。`)) return
  try {
    await adminOpsApi.deletePlan(plan.id)
    await load()
  } catch (e) {
    notify(e instanceof Error ? e.message : '操作失败', 'error')
  }
}

onMounted(load)
</script>

<style scoped>
.lbl {
  @apply block mb-1.5 text-[11.5px] font-medium text-gray-600;
}
.inp {
  @apply w-full h-10 rounded-lg border border-gray-200 bg-white px-3 text-[12.5px] text-gray-900 placeholder:text-gray-400 outline-none transition-all focus:border-gray-900 focus:ring-4 focus:ring-gray-900/[0.06];
}
</style>
