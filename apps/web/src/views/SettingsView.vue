<template>
  <div class="flex flex-col gap-5">
    <!-- 沉浸式身份卡 -->
    <section class="theme-fixed profile-hero relative overflow-hidden rounded-2xl bg-ink-900 text-white px-7 py-7">
      <div class="hero-dots pointer-events-none absolute inset-0 opacity-[0.5]" />
      <div class="pointer-events-none absolute -right-16 -top-24 w-[340px] h-[340px] rounded-full bg-cyan-500/20 blur-[90px]" />
      <div class="pointer-events-none absolute right-40 -bottom-32 w-[280px] h-[280px] rounded-full bg-violet-500/20 blur-[100px]" />

      <div class="relative z-10 flex flex-wrap items-center gap-6">
        <div class="avatar-glow w-16 h-16 rounded-2xl grid place-items-center text-[22px] font-semibold shrink-0">
          {{ initial }}
        </div>
        <div class="min-w-0 flex-1">
          <div class="flex items-center gap-2.5">
            <h1 class="text-[24px] leading-tight font-semibold tracking-tight truncate">
              {{ user?.username || '创作者' }}
            </h1>
            <span class="chip-chip">{{ user?.is_superuser ? '管理员' : '创作者' }}</span>
          </div>
          <p class="mt-1.5 text-[12.5px] text-white/50 truncate">{{ user?.email || '未绑定邮箱信息' }}</p>
          <div class="mt-3 flex flex-wrap items-center gap-x-5 gap-y-1.5 text-[11px] text-white/45">
            <span class="inline-flex items-center gap-1.5">
              <span class="w-1.5 h-1.5 rounded-full bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.9)]" />
              账号在线
            </span>
            <span>加入于 {{ joined }}</span>
          </div>
        </div>
        <div class="hero-credit text-right shrink-0">
          <p class="text-[10.5px] tracking-[0.14em] text-white/40 uppercase">可用积分</p>
          <p class="mt-1 text-[34px] leading-none font-semibold tracking-tight tabular-nums">
            {{ formatCredits(user?.credits ?? 0) }}
          </p>
          <RouterLink to="/billing" class="mt-3 inline-flex items-center gap-1 text-[11.5px] text-cyan-200/90 hover:text-cyan-100">
            管理积分
            <svg viewBox="0 0 24 24" class="w-3.5 h-3.5" fill="none"><path d="M5 12h13m0 0-5-5m5 5-5 5" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" /></svg>
          </RouterLink>
        </div>
      </div>
    </section>

    <div class="grid grid-cols-1 lg:grid-cols-[1.05fr_0.95fr] gap-5 items-start">
      <!-- 邀请卡 -->
      <section class="theme-fixed invite-card relative overflow-hidden rounded-xl border border-white/[0.08] p-6">
        <div class="pointer-events-none absolute -right-10 -top-14 w-44 h-44 rounded-full bg-violet-500/10 blur-3xl" />
        <div class="relative flex items-start gap-3">
          <span class="w-9 h-9 rounded-xl bg-violet-500/15 border border-violet-400/20 grid place-items-center text-violet-300 shrink-0">
            <svg viewBox="0 0 24 24" class="w-4.5 h-4.5" fill="none"><circle cx="9" cy="8" r="3.2" stroke="currentColor" stroke-width="1.5"/><path d="M3.5 19c0-3 2.5-5 5.5-5s5.5 2 5.5 5M16 6.2a3 3 0 0 1 0 5.6M18 14c2 .8 3.2 2.5 3.2 5" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>
          </span>
          <div class="min-w-0">
            <h2 class="text-[14px] font-medium">邀请创作者</h2>
            <p class="mt-1 text-[11.5px] text-white/45 leading-relaxed">
              好友用你的邀请码注册，首次充值后按比例返积分给你。
            </p>
          </div>
        </div>

        <div class="relative mt-5 flex items-center gap-2">
          <div class="invite-code flex-1 h-12 px-4 inline-flex items-center rounded-lg font-mono text-[17px] tracking-[0.24em]">
            {{ user?.invite_code || '——' }}
          </div>
          <button
            class="copy-btn h-12 px-4 rounded-lg inline-flex items-center gap-2 text-[12px] font-medium shrink-0"
            @click="copyInvite"
          >
            <svg viewBox="0 0 24 24" class="w-4 h-4" fill="none"><rect x="9" y="9" width="11" height="11" rx="2" stroke="currentColor" stroke-width="1.6"/><path d="M15 9V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h3" stroke="currentColor" stroke-width="1.6"/></svg>
            {{ copied ? '已复制' : '复制' }}
          </button>
        </div>
        <p v-if="inviteTip" class="relative mt-3 text-[11px]" :class="copied ? 'text-emerald-400' : 'text-red-400'">{{ inviteTip }}</p>
        <p v-else class="relative mt-3 text-[10.5px] text-white/30">邀请码只在本人账号下展示，请勿发给陌生人</p>
      </section>

      <!-- 安全卡 -->
      <section class="surface p-6">
        <div class="flex items-center gap-3">
          <span class="w-9 h-9 rounded-xl bg-cyan-50 text-cyan-600 border border-cyan-200/60 grid place-items-center shrink-0">
            <svg viewBox="0 0 24 24" class="w-4.5 h-4.5" fill="none"><rect x="4.5" y="10" width="15" height="10" rx="2.5" stroke="currentColor" stroke-width="1.5"/><path d="M8 10V7a4 4 0 0 1 8 0v3M12 14v2.5" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>
          </span>
          <div>
            <h2 class="text-[14px] font-medium text-gray-900">安全设置</h2>
            <p class="mt-0.5 text-[11px] text-gray-400">定期更新密码，保护你的创作资产</p>
          </div>
        </div>

        <form class="mt-5 flex flex-col gap-3" @submit.prevent="submit">
          <label class="field-label">
            <span>当前密码</span>
            <input v-model="oldPwd" type="password" autocomplete="current-password" placeholder="输入当前密码" />
          </label>
          <div class="grid grid-cols-2 gap-3">
            <label class="field-label">
              <span>新密码</span>
              <input v-model="newPwd" type="password" autocomplete="new-password" placeholder="至少 8 位" />
            </label>
            <label class="field-label">
              <span>确认新密码</span>
              <input v-model="confirmPwd" type="password" autocomplete="new-password" placeholder="再输一次" />
            </label>
          </div>

          <!-- 强度指示 -->
          <div class="flex items-center gap-2">
            <div class="flex-1 flex gap-1">
              <span v-for="i in 4" :key="i" class="h-1 flex-1 rounded-full transition-colors" :class="i <= strength ? strengthTone : 'bg-gray-100 dark:bg-white/10'" />
            </div>
            <span class="text-[10px] text-gray-400 w-10 text-right">{{ strengthLabel }}</span>
          </div>

          <p v-if="error" class="text-[11.5px] text-red-500">{{ error }}</p>
          <p v-if="done" class="text-[11.5px] text-emerald-500">密码已更新，下次登录请使用新密码。</p>

          <button type="submit" :disabled="busy || !oldPwd || !newPwd"
            class="mt-1 h-10 rounded-lg bg-gray-900 text-white text-[12.5px] font-medium hover:bg-gray-800 disabled:opacity-40 transition-colors inline-flex items-center justify-center gap-2">
            <svg viewBox="0 0 24 24" class="w-4 h-4" fill="none"><path d="M5 11V8a7 7 0 0 1 14 0v3M4.5 11h15v9h-15z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/></svg>
            {{ busy ? '更新中…' : '更新密码' }}
          </button>
        </form>
      </section>
    </div>

    <!-- 安全提示 -->
    <div class="safety-strip rounded-xl px-5 py-4 flex flex-wrap items-center gap-x-6 gap-y-2">
      <span class="inline-flex items-center gap-2 text-[12px] font-medium text-gray-700">
        <svg viewBox="0 0 24 24" class="w-4 h-4 text-cyan-500" fill="none"><path d="M12 3 4.5 6v5.5c0 4.3 3 7.5 7.5 9 4.5-1.5 7.5-4.7 7.5-9V6L12 3Z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/><path d="m9 12 2 2 4-4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>
        账号保护建议
      </span>
      <span class="text-[11px] text-gray-500">使用 12 位以上、包含大小写与数字的独立密码</span>
      <span class="text-[11px] text-gray-500">API 密钥仅在创建时展示一次，请妥善保存</span>
      <RouterLink to="/keys" class="ml-auto text-[11px] text-cyan-600 hover:text-cyan-500 inline-flex items-center gap-1">
        查看我的密钥
        <svg viewBox="0 0 24 24" class="w-3.5 h-3.5" fill="none"><path d="M5 12h13m0 0-5-5m5 5-5 5" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>
      </RouterLink>
    </div>

    <!-- 底层信息 -->
    <div class="grid grid-cols-2 md:grid-cols-4 gap-3">
      <div v-for="m in meta" :key="m.label" class="surface px-4 py-3.5">
        <p class="text-[10.5px] text-gray-400">{{ m.label }}</p>
        <p class="mt-1.5 text-[13px] font-medium text-gray-800 truncate">{{ m.value }}</p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { authApi } from '@/api/auth'
import { useUserStore } from '@/stores/user'

const store = useUserStore()
const user = computed(() => store.user)
const oldPwd = ref('')
const newPwd = ref('')
const confirmPwd = ref('')
const busy = ref(false)
const error = ref('')
const done = ref(false)
const copied = ref(false)
const inviteTip = ref('')

const initial = computed(() => (user.value?.username || 'B').slice(0, 1).toUpperCase())
const joined = computed(() => user.value?.created_at ? new Date(user.value.created_at).toLocaleDateString('zh-CN') : '—')
const formatCredits = (n: number) => n >= 1000 ? (n / 1000).toFixed(1) + 'k' : String(n)

const strength = computed(() => {
  const p = newPwd.value
  if (!p) return 0
  let s = 0
  if (p.length >= 8) s++
  if (p.length >= 12) s++
  if (/[A-Z]/.test(p) && /[a-z]/.test(p)) s++
  if (/\d|[^A-Za-z0-9]/.test(p)) s++
  return Math.max(1, Math.min(4, s))
})
const strengthLabel = computed(() => ['', '弱', '一般', '强', '很强'][strength.value])
const strengthTone = computed(() => ['', 'bg-red-400', 'bg-amber-400', 'bg-cyan-400', 'bg-emerald-400'][strength.value])

const meta = computed(() => [
  { label: '账号 ID', value: String(user.value?.id ?? '—') },
  { label: '登录邮箱', value: user.value?.email || '—' },
  { label: '账号状态', value: user.value?.is_active === false ? '已禁用' : '正常' },
  { label: '角色', value: user.value?.is_superuser ? '管理员' : '创作者' },
])

async function copyInvite() {
  const code = user.value?.invite_code
  if (!code) { inviteTip.value = '邀请码暂未生成'; return }
  try {
    await navigator.clipboard.writeText(code)
    copied.value = true
    inviteTip.value = '已复制到剪贴板'
    setTimeout(() => { copied.value = false; inviteTip.value = '' }, 2400)
  } catch {
    inviteTip.value = '复制失败，请手动选择邀请码'
  }
}

async function submit() {
  error.value = ''
  done.value = false
  if (newPwd.value !== confirmPwd.value) {
    error.value = '两次输入的新密码不一致'
    return
  }
  if (newPwd.value.length < 8) {
    error.value = '新密码至少 8 位'
    return
  }
  busy.value = true
  try {
    await authApi.changePassword({ old_password: oldPwd.value, new_password: newPwd.value })
    done.value = true
    oldPwd.value = ''
    newPwd.value = ''
    confirmPwd.value = ''
  } catch (e) {
    error.value = e instanceof Error ? e.message : '更新失败'
  } finally {
    busy.value = false
  }
}

onMounted(() => { void store.fetchMe() })
</script>

<style scoped>
.profile-hero { border: 1px solid rgba(255,255,255,0.06); }
.hero-dots {
  background-image: radial-gradient(circle at 1px 1px, rgba(255,255,255,0.28) 1px, transparent 0);
  background-size: 18px 18px;
  mask-image: radial-gradient(ellipse at 78% 40%, #000 12%, transparent 72%);
  -webkit-mask-image: radial-gradient(ellipse at 78% 40%, #000 12%, transparent 72%);
}
.avatar-glow {
  background: linear-gradient(140deg, rgba(34,211,238,0.22), rgba(139,92,246,0.28));
  border: 1px solid rgba(255,255,255,0.14);
  box-shadow: 0 0 0 6px rgba(255,255,255,0.03), 0 12px 40px -16px rgba(34,211,238,0.5);
}
.chip-chip {
  font-size: 10px; line-height: 1; padding: 4px 8px; border-radius: 999px;
  background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.12); color: rgba(255,255,255,0.7);
}
.hero-credit { color: #fff; }
.invite-card {
  background: #0a0c10;
  border-color: rgba(255,255,255,0.07);
  color: #fff;
  box-shadow: 0 18px 40px -24px rgba(0,0,0,0.6);
}
.invite-code {
  background: rgba(255,255,255,0.05);
  border: 1px solid rgba(255,255,255,0.1);
  color: #e9d5ff;
}
.copy-btn {
  background: linear-gradient(135deg, #22d3ee, #8b5cf6);
  color: #0b0e14;
  box-shadow: 0 8px 24px -12px rgba(139,92,246,0.8);
}
.copy-btn:hover { filter: brightness(1.08); }
.safety-strip {
  background: linear-gradient(100deg, rgb(var(--c-gray-50)), transparent 70%);
  border: 1px solid rgb(var(--c-gray-200) / .7);
}
.field-label > span { display: block; font-size: 11px; color: rgb(var(--c-gray-400)); margin-bottom: 6px; }
.field-label > input {
  width: 100%; height: 40px; border-radius: 9px; padding: 0 12px; font-size: 12.5px;
  background: rgb(var(--c-white)); color: rgb(var(--c-gray-900));
  border: 1px solid rgb(var(--c-gray-200)); outline: none; transition: border-color .18s, box-shadow .18s;
}
.field-label > input:focus { border-color: rgb(var(--c-gray-900)); box-shadow: 0 0 0 3px rgb(var(--c-gray-900) / 0.05); }
.w-4\.5 { width: 18px; height: 18px; }
</style>
