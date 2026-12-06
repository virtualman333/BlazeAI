<template>
  <div class="flex flex-col gap-6">
    <div>
      <h1 class="text-[22px] font-semibold tracking-tight text-gray-900">充值中心</h1>
      <p class="mt-1 text-[13px] text-gray-500">积分全站通用：创作扣费与 API 调用共用同一个余额，1 积分 = 0.01 元</p>
    </div>

    <!-- 余额 + 消费 -->
    <div class="grid lg:grid-cols-[1.4fr_1fr] gap-3">
      <div class="theme-fixed relative overflow-hidden rounded-xl bg-ink-900 text-white p-5 shadow-lift">
        <div
          class="pointer-events-none absolute inset-0 opacity-[0.45]"
          style="
            background-image: radial-gradient(circle at 1px 1px, rgba(255,255,255,0.18) 1px, transparent 0);
            background-size: 20px 20px;
            mask-image: radial-gradient(ellipse at 85% 10%, #000 5%, transparent 70%);
            -webkit-mask-image: radial-gradient(ellipse at 85% 10%, #000 5%, transparent 70%);
          "
        />
        <div class="relative">
          <div class="text-[11px] text-white/50">当前余额</div>
          <div class="mt-1.5 flex items-baseline gap-2">
            <span class="text-[32px] leading-none font-semibold tracking-tight tabular-nums">
              {{ (summary.credits / 100).toFixed(2) }}
            </span>
            <span class="text-[12px] text-white/60">元</span>
            <span class="ml-1 text-[11px] text-white/40">{{ formatNum(summary.credits) }} 积分</span>
          </div>
          <div class="mt-4 flex gap-6 text-[11px]">
            <div>
              <div class="text-white/40">今日消耗</div>
              <div class="mt-1 text-white/85 tabular-nums">{{ (summary.today_cost / 100).toFixed(2) }} 元</div>
            </div>
            <div>
              <div class="text-white/40">近 30 天消耗</div>
              <div class="mt-1 text-white/85 tabular-nums">{{ (summary.month_cost / 100).toFixed(2) }} 元</div>
            </div>
            <div>
              <div class="text-white/40">累计充值</div>
              <div class="mt-1 text-white/85 tabular-nums">{{ (summary.total_recharged / 100).toFixed(2) }} 元</div>
            </div>
          </div>
        </div>
      </div>

      <!-- 卡密 -->
      <div class="surface p-5 flex flex-col">
        <div class="flex items-center gap-2">
          <span class="w-7 h-7 rounded-lg bg-gray-900 text-white grid place-items-center">
            <svg viewBox="0 0 24 24" class="w-3.5 h-3.5" fill="none">
              <rect x="3.5" y="6.5" width="17" height="11" rx="2" stroke="currentColor" stroke-width="1.5" />
              <path d="M3.5 10.5h17M7 14.5h3" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />
            </svg>
          </span>
          <div class="text-[13px] font-medium text-gray-900">卡密充值</div>
        </div>
        <p class="mt-2 text-[11.5px] leading-relaxed text-gray-500">输入 20 位卡密，立即到账，适合兑换码与线下售卖</p>
        <input v-model="cardCode" class="mt-3 w-full h-10 rounded-lg border border-gray-200 px-3 text-[12.5px] font-mono tracking-wider uppercase placeholder:text-gray-400 outline-none focus:border-gray-900 focus:ring-4 focus:ring-gray-900/[0.06]" placeholder="XXXX-XXXX-XXXX-XXXX" />
        <button
          class="mt-auto pt-3 w-full h-9 rounded-lg bg-gray-900 text-white text-[12.5px] font-medium hover:bg-gray-800 disabled:opacity-40"
          :disabled="redeeming || cardCode.trim().length < 4"
          @click="redeem"
        >
          {{ redeeming ? '兑换中…' : '立即兑换' }}
        </button>
      </div>
    </div>

    <p v-if="message" class="text-[12px]" :class="messageTone === 'error' ? 'text-red-600' : 'text-emerald-600'">
      {{ message }}
    </p>

    <!-- 套餐 -->
    <div>
      <div class="flex items-end justify-between">
        <h2 class="text-[13px] font-medium text-gray-900">充值套餐</h2>
        <span class="text-[11px] text-gray-400">支付为演示链路，接入真实支付后替换下单回调</span>
      </div>
      <div v-if="plans.length" class="mt-3 grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
        <button
          v-for="p in plans"
          :key="p.id"
          class="surface relative p-4 text-left hover:border-gray-300 hover:shadow-lift transition-all group"
          @click="buy(p)"
        >
          <span v-if="p.badge" class="absolute top-3 right-3 text-[9.5px] px-1.5 py-0.5 rounded-full bg-gray-900 text-white">
            {{ p.badge }}
          </span>
          <div class="text-[12px] text-gray-500">{{ p.name }}</div>
          <div class="mt-2 flex items-baseline gap-1">
            <span class="text-[11px] text-gray-500">¥</span>
            <span class="text-[24px] leading-none font-semibold tracking-tight text-gray-900 tabular-nums">
              {{ (p.price_cents / 100).toFixed(0) }}
            </span>
          </div>
          <div class="mt-2 text-[11.5px] text-gray-600">
            {{ formatNum(p.credits) }} 积分
            <span v-if="p.bonus_credits" class="text-emerald-600">+ 送 {{ formatNum(p.bonus_credits) }}</span>
          </div>
          <div class="mt-3 h-8 rounded-md border border-gray-200 grid place-items-center text-[11.5px] text-gray-600 group-hover:bg-gray-900 group-hover:text-white group-hover:border-gray-900 transition-colors">
            购买
          </div>
        </button>
      </div>
      <div v-else class="mt-3 surface px-5 py-10 text-center text-[12px] text-gray-500">
        暂无可用套餐，请联系管理员在管理端配置
      </div>
    </div>

    <!-- 订单 -->
    <div class="surface overflow-hidden">
      <div class="px-5 py-3.5 border-b border-gray-100 flex items-center justify-between">
        <h2 class="text-[13px] font-medium text-gray-900">充值订单</h2>
        <button class="text-[11.5px] text-gray-500 hover:text-gray-900" @click="load">刷新</button>
      </div>
      <div class="overflow-x-auto">
        <table class="w-full text-[12px]">
          <thead>
            <tr class="text-left text-[11px] text-gray-400 border-b border-gray-100 bg-gray-50/60">
              <th class="px-5 py-2.5 font-normal">订单号</th>
              <th class="px-5 py-2.5 font-normal">积分</th>
              <th class="px-5 py-2.5 font-normal">金额</th>
              <th class="px-5 py-2.5 font-normal">状态</th>
              <th class="px-5 py-2.5 font-normal">时间</th>
              <th class="px-5 py-2.5 font-normal"></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="o in orders" :key="o.order_no" class="border-b border-gray-50">
              <td class="px-5 py-2.5 font-mono text-[11px] text-gray-500">{{ o.order_no }}</td>
              <td class="px-5 py-2.5 text-gray-800 tabular-nums">{{ formatNum(o.credits) }}</td>
              <td class="px-5 py-2.5 text-gray-800 tabular-nums">¥{{ (o.amount_cents / 100).toFixed(2) }}</td>
              <td class="px-5 py-2.5">
                <span class="text-[10.5px] px-1.5 py-0.5 rounded" :class="o.status === 'paid' ? 'bg-emerald-50 text-emerald-600' : 'bg-amber-50 text-amber-600'">
                  {{ o.status === 'paid' ? '已支付' : '待支付' }}
                </span>
              </td>
              <td class="px-5 py-2.5 text-gray-500">{{ formatTime(o.created_at) }}</td>
              <td class="px-5 py-2.5 text-right">
                <button v-if="o.status !== 'paid'" class="text-[11.5px] text-gray-700 underline decoration-gray-300 underline-offset-2 hover:decoration-gray-900" @click="pay(o)">
                  去支付
                </button>
              </td>
            </tr>
            <tr v-if="!orders.length">
              <td colspan="6" class="px-5 py-12 text-center text-[12px] text-gray-400">还没有充值记录</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- 邀请 -->
    <div class="surface p-5">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 class="text-[13px] font-medium text-gray-900">邀请返利</h2>
          <p class="mt-1 text-[11.5px] text-gray-500">
            好友用你的邀请码注册，充值后你可获得 {{ Math.round(invite.rebate_ratio * 100) }}% 积分返利；当前已邀请 {{ invite.invited_count }} 人，累计返利 {{ formatNum(invite.total_reward) }} 积分
          </p>
        </div>
        <div class="flex items-center gap-2">
          <code class="h-9 px-3 rounded-lg bg-gray-50 border border-gray-200/70 font-mono text-[12.5px] text-gray-800 grid place-items-center tracking-wider">{{ invite.code || '—' }}</code>
          <button class="h-9 px-3 rounded-lg border border-gray-200 text-[12px] text-gray-600 hover:bg-white hover:border-gray-300" @click="copyInvite">
            {{ inviteCopied ? '已复制' : '复制链接' }}
          </button>
        </div>
      </div>
    </div>

    <div v-if="checkout" class="fixed inset-0 z-50 bg-black/40 grid place-items-center p-6" @click.self="checkout = null">
      <div class="surface w-full max-w-md p-5">
        <div class="flex items-center justify-between">
          <h3 class="text-[14px] font-medium text-gray-900">前往收银台</h3>
          <button class="text-gray-400 hover:text-gray-900 text-lg leading-none" @click="checkout = null">×</button>
        </div>
        <p class="mt-3 text-[12px] text-gray-600">订单 {{ checkout.order_no }} · {{ checkout.credits }} 积分 · {{ (checkout.amount_cents / 100).toFixed(2) }} 元</p>
        <p class="mt-1.5 text-[11px] text-gray-400">支付渠道：{{ checkout.provider }}</p>
        <code class="mt-3 block rounded-lg bg-gray-50 border border-gray-200 p-3 text-[11px] break-all text-gray-700">{{ checkout.checkout_url }}</code>
        <div class="mt-3 flex gap-2">
          <button class="h-9 px-3 rounded-lg border border-gray-200 text-[12px] text-gray-600 hover:border-gray-900" @click="copyCheckout">复制收银台链接</button>
          <button class="h-9 px-3 rounded-lg bg-gray-900 text-white text-[12px]" @click="checkout = null">知道了</button>
        </div>
        <p class="mt-3 text-[11px] text-gray-400">支付完成后刷新页面，订单状态与积分余额会自动更新。</p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { inviteApi, walletApi } from '@/api/platform'
import type { BillingSummary, InviteInfo, Plan, RechargeOrder } from '@/types/platform'

const summary = ref<BillingSummary>({ credits: 0, today_cost: 0, month_cost: 0, total_recharged: 0 })
const plans = ref<Plan[]>([])
const orders = ref<RechargeOrder[]>([])
const invite = ref<InviteInfo>({ code: '', invited_count: 0, reward_credits: 0, rebate_ratio: 0, total_reward: 0, invitees: [] })
const cardCode = ref('')
const redeeming = ref(false)
const message = ref('')
const messageTone = ref<'ok' | 'error'>('ok')
const inviteCopied = ref(false)
const checkout = ref<{
  provider: string
  order_no: string
  checkout_url: string
  qr_text: string | null
  credits: number
  amount_cents: number
} | null>(null)

function formatNum(value: number) {
  if (value >= 1_000_000) return (value / 1_000_000).toFixed(2) + 'M'
  if (value >= 1_000) return (value / 1_000).toFixed(1) + 'k'
  return String(value ?? 0)
}

function formatTime(value: string) {
  return new Date(value).toLocaleString('zh-CN', { hour12: false })
}

function notify(text: string, tone: 'ok' | 'error' = 'ok') {
  message.value = text
  messageTone.value = tone
  setTimeout(() => (message.value = ''), 4000)
}

async function load() {
  try {
    const [s, p, o, i] = await Promise.all([
      walletApi.summary(),
      walletApi.plans(),
      walletApi.orders(),
      inviteApi.get(),
    ])
    summary.value = s
    plans.value = p
    orders.value = o
    invite.value = i
  } catch (e) {
    notify(e instanceof Error ? e.message : '加载失败', 'error')
  }
}

async function buy(plan: Plan) {
  try {
    const order = await walletApi.createOrder(plan.id)
    orders.value = await walletApi.orders()
    notify(`订单 ${order.order_no} 已创建，请完成支付`)
  } catch (e) {
    notify(e instanceof Error ? e.message : '下单失败', 'error')
  }
}

async function pay(order: RechargeOrder) {
  try {
    const info = await walletApi.checkout(order.order_no)
    if (info.provider === 'sandbox') {
      await walletApi.pay(order.order_no)
      notify('已到账 ' + formatNum(order.credits) + ' 积分')
      await load()
    } else {
      checkout.value = info
      notify('请在收银台完成支付')
    }
  } catch (e) {
    notify(e instanceof Error ? e.message : '支付失败', 'error')
  }
}

async function copyCheckout() {
  if (!checkout.value) return
  try {
    await navigator.clipboard.writeText(checkout.value.checkout_url)
    notify('收银台链接已复制')
  } catch {
    notify('复制失败，请手动复制链接', 'error')
  }
}

async function redeem() {
  redeeming.value = true
  try {
    const result = await walletApi.redeem(cardCode.value.trim().toUpperCase())
    cardCode.value = ''
    notify(`兑换成功，到账 ${result.credits} 积分`)
    await load()
  } catch (e) {
    notify(e instanceof Error ? e.message : '兑换失败', 'error')
  } finally {
    redeeming.value = false
  }
}

async function copyInvite() {
  const link = `${window.location.origin}/login?invite=${invite.value.code}`
  try {
    await navigator.clipboard.writeText(link)
    inviteCopied.value = true
    setTimeout(() => (inviteCopied.value = false), 1600)
  } catch {
    inviteCopied.value = false
  }
}

onMounted(load)
</script>
