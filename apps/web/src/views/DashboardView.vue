<template>
  <div class="dash-home">
    <!-- 顶部：欢迎 + 账户 -->
    <div class="topbar">
      <div class="min-w-0">
        <div class="flex items-center gap-2">
          <h1 class="dash-title">你好，今天想要创作什么？</h1>
          <span class="dash-online hidden md:inline-flex items-center gap-1.5 h-6 px-2.5 rounded-full">
            <span class="w-1.5 h-1.5 rounded-full bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.9)]" />
            Agent 在线
          </span>
        </div>
        <p class="dash-subtitle mt-1">输入想法、剧本或上传参考，用技能与 Agent 一起创作</p>
      </div>
      <div class="flex items-center gap-2.5 shrink-0">
        <RouterLink to="/billing" class="credit-pill h-9 px-3.5 inline-flex items-center gap-2 rounded-lg">
          <svg viewBox="0 0 24 24" class="w-4 h-4 text-amber-300" fill="none"><circle cx="12" cy="12" r="8" stroke="currentColor" stroke-width="1.5"/><path d="M12 8v8M9.8 10h3a1.6 1.6 0 0 1 0 3.2H9.8" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>
          <span class="text-[12px] font-medium tabular-nums">{{ credits }}</span>
          <span class="dash-muted text-[10.5px]">积分</span>
        </RouterLink>
        <button class="dash-icon-btn h-9 w-9 rounded-lg grid place-items-center" title="刷新" @click="loadAll">
          <svg viewBox="0 0 24 24" class="w-4 h-4" fill="none"><path d="M20 11a8 8 0 1 0-.6 4M20 5v6h-6" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>
        </button>
      </div>
    </div>

    <!-- 模式切换 -->
    <div class="mode-switch">
      <button :class="['mode-btn', mode === 'create' ? 'active' : '']" @click="mode = 'create'">
        <svg viewBox="0 0 24 24" class="w-3.5 h-3.5" fill="none"><path d="m12 3 1.8 4.2L18 9l-4.2 1.8L12 15l-1.8-4.2L6 9l4.2-1.8L12 3Z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/></svg>
        生成
      </button>
      <RouterLink to="/canvas" :class="['mode-btn', 'nav-btn']">
        <svg viewBox="0 0 24 24" class="w-3.5 h-3.5" fill="none"><rect x="3" y="4" width="18" height="16" rx="2" stroke="currentColor" stroke-width="1.5"/><path d="M3 9h18M9 9v11" stroke="currentColor" stroke-width="1.5"/></svg>
        画布
        <span class="mode-tag">Hot</span>
      </RouterLink>
    </div>

    <!-- 中央创作台 -->
    <section class="composer">
      <div class="composer-glow pointer-events-none absolute -top-24 left-1/2 -translate-x-1/2 w-[620px] h-[260px] rounded-full bg-cyan-500/10 blur-[90px]" />
      <textarea
        v-model="prompt"
        class="composer-input"
        rows="3"
        placeholder="输入想法、剧本或上传参考——例如「赛博朋克雨夜城市，霓虹倒映在湿地路面，电影感镜头推进」"
      />

      <div class="composer-toolbar">
        <div class="flex items-center gap-1.5 flex-wrap">
          <button class="tool-chip" @click="go('/agent')">
            <svg viewBox="0 0 24 24" class="w-3.5 h-3.5" fill="none"><path d="M12 3 9.5 9.5 3 12l6.5 2.5L12 21l2.5-6.5L21 12l-6.5-2.5L12 3Z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/></svg>
            Agent 模式
          </button>
          <button class="tool-chip" @click="go('/create')">
            <svg viewBox="0 0 24 24" class="w-3.5 h-3.5" fill="none"><path d="M4 7h16M4 12h16M4 17h10" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>
            创作设置
          </button>
          <button class="tool-chip" @click="go('/agent')">
            <svg viewBox="0 0 24 24" class="w-3.5 h-3.5" fill="none"><path d="m12 3 1.8 4.2L18 9l-4.2 1.8L12 15l-1.8-4.2L6 9l4.2-1.8L12 3Z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/></svg>
            技能
          </button>
        </div>
        <div class="flex items-center gap-2">
          <select v-model="kind" class="kind-select" title="创作类型">
            <option value="image">图片</option>
            <option value="video">视频</option>
            <option value="image3d">3D 模型</option>
            <option value="world">场景</option>
          </select>
          <button
            class="send-btn w-9 h-9 rounded-full grid place-items-center shrink-0 disabled:opacity-40"
            :disabled="submitting || !prompt.trim()"
            title="生成"
            @click="generate"
          >
            <svg viewBox="0 0 24 24" class="w-4 h-4" fill="none"><path d="M12 19V5m0 0-6 6m6-6 6 6" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>
          </button>
        </div>
      </div>
      <p v-if="tip" class="mt-3 text-[11px]" :class="tipOk ? 'text-emerald-400' : 'text-red-400'">{{ tip }}</p>
    </section>

    <!-- 技能标签 -->
    <div class="skills-row">
      <button
        v-for="s in skills"
        :key="s.name"
        class="skill-chip"
        :title="s.hint"
        @click="useSkill(s)"
      >
        <span class="skill-slash">/</span>{{ s.name }}
        <span v-if="s.tag" class="skill-tag" :class="s.tagTone">{{ s.tag }}</span>
      </button>
      <RouterLink to="/agent" class="skill-chip more">更多技能 <span>›</span></RouterLink>
    </div>

    <!-- 功能卡片 -->
    <section class="features">
      <RouterLink v-for="f in features" :key="f.to" :to="f.to" class="feature-card group">
        <span class="feature-cover" :class="f.cover">
          <svg viewBox="0 0 24 24" class="w-6 h-6" fill="none"><path :d="f.icon" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>
        </span>
        <span class="feature-meta">
          <span class="feature-title">{{ f.title }} <span v-if="f.tag" class="feature-tag">{{ f.tag }}</span></span>
          <span class="feature-desc">{{ f.desc }}</span>
        </span>
        <svg viewBox="0 0 24 24" class="feature-arrow" fill="none"><path d="M5 12h13m0 0-5-5m5 5-5 5" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>
      </RouterLink>
    </section>

    <!-- 最近创作 -->
    <section class="works">
      <div class="works-head">
        <div class="flex items-center gap-4">
          <button
            v-for="tab in workTabs"
            :key="tab.key"
            class="work-tab"
            :class="workTab === tab.key ? 'active' : ''"
            @click="workTab = tab.key"
          >
            {{ tab.label }}
          </button>
        </div>
        <div class="flex items-center gap-3">
          <div class="search-box">
            <svg viewBox="0 0 24 24" class="w-3.5 h-3.5" fill="none"><circle cx="11" cy="11" r="6.5" stroke="currentColor" stroke-width="1.5"/><path d="m16 16 4 4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>
            <input v-model="keyword" placeholder="搜索我的创作" />
          </div>
          <RouterLink to="/assets" class="dash-link text-[11px] shrink-0">查看全部 →</RouterLink>
        </div>
      </div>
      <div v-if="filteredWorks.length" class="works-grid">
        <RouterLink
          v-for="a in filteredWorks.slice(0, 12)"
          :key="a.id"
          to="/assets"
          class="work-card"
        >
          <div class="work-thumb">
            <img v-if="isImage(a)" :src="a.url" :alt="a.name" loading="lazy" />
            <video v-else-if="isVideo(a)" :src="a.url" muted loading="lazy" />
            <svg v-else viewBox="0 0 24 24" class="w-8 h-8" fill="none"><path d="m12 3 8 4.5v9L12 21l-8-4.5v-9L12 3Z" stroke="currentColor" stroke-width="1.3" stroke-linejoin="round"/></svg>
            <span class="work-kind">{{ kindLabel(a.kind) }}</span>
          </div>
          <p class="work-name">{{ a.name }}</p>
        </RouterLink>
      </div>
      <div v-else class="works-empty">
        <span class="works-empty-icon">
          <svg viewBox="0 0 24 24" class="w-6 h-6" fill="none"><rect x="3" y="4" width="18" height="16" rx="2" stroke="currentColor" stroke-width="1.4"/><path d="m3 16 5-5 4 4 3-3 6 6" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/></svg>
        </span>
        <p class="mt-3 text-[12.5px] dash-muted">还没有作品</p>
        <p class="mt-1 text-[11px] dash-faint">在上方输入想法，生成你的第一件作品</p>
      </div>
    </section>

    <!-- 任务状态条 -->
    <section v-if="tasks.length" class="task-strip">
      <div class="flex items-center gap-2 text-[11.5px] dash-muted">
        <span class="w-1.5 h-1.5 rounded-full bg-sky-400" />最近任务
      </div>
      <div v-for="t in tasks.slice(0, 3)" :key="t.task_id" class="task-item">
        <span class="task-kind" :class="kindTone(t.kind)">{{ kindMark(t.kind) }}</span>
        <span class="task-id">{{ kindLabel(t.kind) }} · {{ t.task_id.slice(0, 8) }}</span>
        <span class="task-status" :class="statusTone(t.status)">{{ statusLabel(t.status) }}</span>
      </div>
      <RouterLink to="/create" class="ml-auto dash-link text-[11px]">查看全部 →</RouterLink>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { generationApi } from '@/api/generation'
import { assetApi } from '@/api/assets'
import { usageApi } from '@/api/platform'
import { useUserStore } from '@/stores/user'
import type { GenerationTask, TaskStatus } from '@/types/api'
import type { AssetOut } from '@/types/asset'

const router = useRouter()
const userStore = useUserStore()
const tasks = ref<GenerationTask[]>([])
const assets = ref<AssetOut[]>([])
const prompt = ref('')
const kind = ref('image')
const mode = ref<'create' | 'canvas'>('create')
const submitting = ref(false)
const tip = ref('')
const tipOk = ref(true)
const workTab = ref('all')
const keyword = ref('')

const credits = computed(() => userStore.user?.credits ?? '—')

const skills = [
  { name: '创意视频复刻', hint: '爆款视频，全新演绎', tag: '', tagTone: '' },
  { name: 'HappyWan一镜到底', hint: '电影感长镜头', tag: 'New', tagTone: 'skill-new' },
  { name: '电商详情页', hint: '商品主图与详情', tag: 'Hot', tagTone: 'skill-hot' },
  { name: '爆款带货短视频', hint: '剧情种草', tag: '', tagTone: '' },
  { name: '去除AI感', hint: '更自然的画面', tag: '', tagTone: '' },
  { name: '叙事短片导演', hint: '镜头调度与叙事', tag: '', tagTone: '' },
  { name: '系列套图', hint: '统一风格多图', tag: '', tagTone: '' },
]

const features = [
  { to: '/create', title: '创作中心', desc: '选模型、填参数，实时看生成结果', tag: '', cover: 'cover-violet', icon: 'm12 4 1.7 4.1L18 9.8l-4.3 1.7L12 15.6l-1.7-4.1L6 9.8l4.3-1.7L12 4Z' },
  { to: '/agent', title: 'Agents 模式', desc: '目标拆解为多步流水线', tag: 'Hot', cover: 'cover-cyan', icon: 'M12 3 9.5 9.5 3 12l6.5 2.5L12 21l2.5-6.5L21 12l-6.5-2.5L12 3Z' },
  { to: '/model3d', title: 'AI 生 3D', desc: '单图重建，导出 GLB', tag: '', cover: 'cover-amber', icon: 'm12 3.5 7.5 4.2v8.6L12 20.5l-7.5-4.2V7.7L12 3.5Z M4.5 7.7 12 12l7.5-4.3M12 12v8.5' },
  { to: '/world', title: '世界模型', desc: '生成可漫游的 3D 场景', tag: 'New', cover: 'cover-emerald', icon: 'M12 3.2a8.8 8.8 0 1 0 0 17.6 8.8 8.8 0 0 0 0-17.6Z M3.4 12h17.2' },
  { to: '/canvas', title: '即梦画布', desc: '串联灵感，自由创作', tag: '', cover: 'cover-rose', icon: 'M4 5h6v6H4z M14 5h6v6h-6z M4 13h6v6H4z M14 13h6v6h-6z' },
  { to: '/chat', title: '对话创作', desc: '聊天式改稿，一句话调整', tag: '', cover: 'cover-sky', icon: 'M20 12c0 4-3.6 7.2-8 7.2-1 0-2-.2-2.9-.5L4 20l1.4-3.7A6.9 6.9 0 0 1 4 12c0-4 3.6-7.2 8-7.2s8 3.2 8 7.2Z' },
]

const workTabs = [
  { key: 'all', label: '全部' },
  { key: 'image', label: '图片' },
  { key: 'video', label: '视频' },
  { key: 'image3d', label: '3D' },
  { key: 'world', label: '场景' },
]

const KIND_LABEL: Record<string, string> = { image: '图片', video: '视频', image3d: '3D', agent: 'Agent', world: '场景' }
const KIND_MARK: Record<string, string> = { image: '图', video: '视', image3d: '3D', agent: '智', world: '世' }
const STATUS_LABEL: Record<TaskStatus, string> = { pending: '排队中', running: '生成中', succeeded: '已完成', failed: '失败' }

function kindLabel(k: string) { return KIND_LABEL[k] ?? k }
function kindMark(k: string) { return KIND_MARK[k] ?? k.slice(0, 1).toUpperCase() }
function statusLabel(s: TaskStatus) { return STATUS_LABEL[s] ?? s }
const KIND_TONE: Record<string, string> = {
  image: 'bg-sky-500/15 text-sky-300',
  video: 'bg-violet-500/15 text-violet-300',
  image3d: 'bg-amber-500/15 text-amber-300',
  agent: 'dash-tone',
  world: 'bg-cyan-500/15 text-cyan-300',
}
const STATUS_TONE: Record<string, string> = {
  succeeded: 'text-emerald-400',
  running: 'text-sky-400',
  pending: 'dash-tone',
  failed: 'text-red-400',
}
function kindTone(kind: string) {
  return KIND_TONE[kind] ?? 'dash-tone'
}
function statusTone(s: TaskStatus) {
  return STATUS_TONE[s] ?? 'dash-tone'
}
function isImage(a: AssetOut) { return (a.mime_type || '').startsWith('image/') }
function isVideo(a: AssetOut) { return (a.mime_type || '').startsWith('video/') }
function go(path: string) { void router.push(path) }

const filteredWorks = computed(() => assets.value.filter((a) => {
  const tab = workTab.value === 'all' || a.kind === workTab.value
  const kw = !keyword.value.trim() || a.name.toLowerCase().includes(keyword.value.trim().toLowerCase())
  return tab && kw
}))

function useSkill(s: { name: string }) {
  prompt.value = s.name + '：'
  document.querySelector<HTMLTextAreaElement>('.composer-input')?.focus()
}

async function generate() {
  if (!prompt.value.trim()) return
  if (!userStore.token) { router.push('/login'); return }
  submitting.value = true
  tip.value = ''
  try {
    await generationApi.create({ kind: kind.value as 'image' | 'video' | 'image3d' | 'world', prompt: prompt.value.trim() })
    tipOk.value = true
    tip.value = '任务已提交，正在生成中，可在创作中心查看进度'
    prompt.value = ''
    await loadAll()
  } catch (e) {
    tipOk.value = false
    tip.value = e instanceof Error ? e.message : '提交失败，请检查余额与登录状态'
  } finally {
    submitting.value = false
  }
}

async function loadAll() {
  try { if (!userStore.user && userStore.token) await userStore.fetchMe() } catch { /* ignore */ }
  try { tasks.value = (await generationApi.list()).slice(0, 5) } catch { /* ignore */ }
  try { assets.value = await assetApi.list({ limit: 100, scope: 'mine' }) } catch { /* ignore */ }
  try { if (userStore.token) await usageApi.summary(7) } catch { /* ignore */ }
}

onMounted(loadAll)
</script>

<style scoped>

.dash-title { font-size: 20px; font-weight: 600; letter-spacing: -0.02em; color: #fff; }
.dash-subtitle { margin-top: 4px; font-size: 11.5px; color: rgba(255,255,255,.58); }
.dash-muted { color: rgba(255,255,255,.42); }
.dash-faint { color: rgba(255,255,255,.3); }
.dash-online { border: 1px solid rgba(255,255,255,.1); background: rgba(255,255,255,.05); font-size: 10px; color: #9ca3af; }
.dash-icon-btn { border: 1px solid rgba(255,255,255,.1); color: rgba(255,255,255,.5); }
.dash-icon-btn:hover { color: #fff; background: rgba(255,255,255,.06); }
.dash-link { color: rgba(255,255,255,.4); }
.dash-link:hover { color: #fff; }
.dash-tone { color: rgba(255,255,255,.55); background: rgba(255,255,255,.08); }
.dash-home {
  margin: -1.75rem -2rem 0;
  min-height: calc(100vh - 4rem);
  padding: 2rem 2.5rem 3rem;
  background: #080a0e;
  color: #fff;
  background-image:
    radial-gradient(70% 40% at 50% 0%, rgba(34,211,238,.10), transparent 70%),
    radial-gradient(50% 35% at 85% 30%, rgba(139,92,246,.09), transparent 70%),
    radial-gradient(circle at 1px 1px, rgba(255,255,255,.045) 1px, transparent 0);
  background-size: auto, auto, 22px 22px;
}
.topbar { display: flex; align-items: flex-start; justify-content: space-between; gap: 1rem; position: relative; z-index: 2; }
.credit-pill { border: 1px solid rgba(255,255,255,.1); background: rgba(255,255,255,.05); color: #fff; }
.credit-pill:hover { background: rgba(255,255,255,.09); }
.mode-switch {
  display: flex; justify-content: center; gap: 6px; margin: 1.6rem auto 1.1rem;
  padding: 4px; width: max-content; border-radius: 999px;
  background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.08);
  position: relative; z-index: 2;
}
.mode-btn {
  height: 36px; padding: 0 18px; border-radius: 999px; display: inline-flex; align-items: center; gap: 6px;
  font-size: 12.5px; color: rgba(255,255,255,.55); transition: all .18s;
}
.mode-btn:hover { color: #fff; }
.mode-btn.active { background: linear-gradient(100deg, #22d3ee, #8b5cf6); color: #06121a; font-weight: 600; box-shadow: 0 8px 24px -12px rgba(139,92,246,.8); }
.mode-tag { font-size: 9px; padding: 1px 5px; border-radius: 99px; background: rgba(251,113,133,.18); color: #fda4af; }
.composer {
  position: relative; z-index: 2; max-width: 980px; margin: 0 auto;
  border-radius: 18px; border: 1px solid rgba(255,255,255,.1);
  background: linear-gradient(160deg, rgba(24,28,38,.94), rgba(14,17,24,.96));
  box-shadow: 0 30px 80px -40px rgba(0,0,0,.9), inset 0 1px 0 rgba(255,255,255,.05);
  padding: 20px 22px 16px; overflow: hidden;
}
.composer-input {
  width: 100%; min-height: 84px; max-height: 220px; resize: vertical; outline: none;
  background: transparent; border: 0; color: #fff; font-size: 14px; line-height: 1.7;
}
.composer-input::placeholder { color: rgba(255,255,255,.4); }
.composer-toolbar { display: flex; align-items: center; justify-content: space-between; gap: 1rem; padding-top: 12px; border-top: 1px solid rgba(255,255,255,.06); }
.tool-chip {
  height: 30px; padding: 0 10px; border-radius: 8px; display: inline-flex; align-items: center; gap: 5px;
  font-size: 11.5px; color: rgba(255,255,255,.65); border: 1px solid rgba(255,255,255,.1); background: rgba(255,255,255,.04);
  transition: all .16s;
}
.tool-chip:hover { color: #fff; border-color: rgba(255,255,255,.25); background: rgba(255,255,255,.08); }
.kind-select {
  height: 32px; border-radius: 8px; padding: 0 8px; font-size: 11.5px;
  background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.1); color: rgba(255,255,255,.8); outline: none;
}
.kind-select option { background: #141821; color: #fff; }
.send-btn { background: linear-gradient(135deg, #22d3ee, #8b5cf6); color: #06121a; box-shadow: 0 8px 20px -10px rgba(139,92,246,.9); }
.send-btn:hover { filter: brightness(1.1); }
.skills-row { display: flex; align-items: center; gap: 8px; overflow-x: auto; padding: 14px 2px 4px; position: relative; z-index: 2; scrollbar-width: none; }
.skills-row::-webkit-scrollbar { display: none; }
.skill-chip {
  flex: none; height: 32px; padding: 0 12px; border-radius: 999px; display: inline-flex; align-items: center; gap: 4px;
  font-size: 11.5px; color: rgba(255,255,255,.6); border: 1px solid rgba(255,255,255,.09); background: rgba(255,255,255,.035);
  transition: all .16s;
}
.skill-chip:hover { color: #fff; border-color: rgba(255,255,255,.25); background: rgba(255,255,255,.08); }
.skill-slash { color: rgba(255,255,255,.3); }
.skill-tag { font-size: 9px; padding: 1px 5px; border-radius: 99px; margin-left: 2px; }
.skill-new { background: rgba(34,211,238,.15); color: #67e8f9; }
.skill-hot { background: rgba(251,113,133,.15); color: #fda4af; }
.skill-chip.more { color: rgba(255,255,255,.4); }
.features { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; margin-top: 14px; position: relative; z-index: 2; }
@media (min-width: 1100px) { .features { grid-template-columns: repeat(3, 1fr); } }
.feature-card {
  min-height: 92px; display: flex; align-items: center; gap: 12px; padding: 12px;
  border-radius: 14px; border: 1px solid rgba(255,255,255,.08); background: rgba(255,255,255,.035);
  transition: all .18s;
}
.feature-card:hover { border-color: rgba(255,255,255,.2); background: rgba(255,255,255,.06); transform: translateY(-2px); }
.feature-cover { width: 56px; height: 56px; border-radius: 11px; display: grid; place-items: center; color: #fff; flex: none; box-shadow: inset 0 0 0 1px rgba(255,255,255,.12); }
.cover-violet { background: linear-gradient(135deg, #7c3aed, #c026d3); }
.cover-cyan { background: linear-gradient(135deg, #0891b2, #22d3ee); }
.cover-amber { background: linear-gradient(135deg, #b45309, #f59e0b); }
.cover-emerald { background: linear-gradient(135deg, #047857, #34d399); }
.cover-rose { background: linear-gradient(135deg, #be123c, #fb7185); }
.cover-sky { background: linear-gradient(135deg, #1d4ed8, #60a5fa); }
.feature-meta { min-width: 0; flex: 1; display: flex; flex-direction: column; gap: 4px; }
.feature-title { font-size: 12.5px; font-weight: 500; color: #fff; display: flex; align-items: center; gap: 6px; }
.feature-tag { font-size: 9px; padding: 1px 5px; border-radius: 99px; background: rgba(251,113,133,.18); color: #fda4af; }
.feature-desc { font-size: 10.5px; color: rgba(255,255,255,.4); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.feature-arrow { width: 15px; height: 15px; color: rgba(255,255,255,.25); flex: none; transition: all .18s; }
.feature-card:hover .feature-arrow { color: #fff; transform: translateX(3px); }
.works { margin-top: 26px; position: relative; z-index: 2; }
.works-head { display: flex; align-items: center; justify-content: space-between; gap: 1rem; flex-wrap: wrap; margin-bottom: 14px; }
.work-tab { font-size: 12px; color: rgba(255,255,255,.45); padding: 5px 10px; border-radius: 8px; transition: all .16s; }
.work-tab:hover { color: #fff; }
.work-tab.active { color: #fff; background: rgba(255,255,255,.09); }
.search-box { height: 32px; width: 190px; display: flex; align-items: center; gap: 7px; padding: 0 10px; border-radius: 8px; border: 1px solid rgba(255,255,255,.1); background: rgba(255,255,255,.04); color: rgba(255,255,255,.35); }
.search-box input { flex: 1; min-width: 0; outline: none; border: 0; background: transparent; color: #fff; font-size: 11.5px; }
.search-box input::placeholder { color: rgba(255,255,255,.45); }
.works-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; }
@media (min-width: 900px) { .works-grid { grid-template-columns: repeat(4, 1fr); } }
.work-card { border-radius: 12px; overflow: hidden; border: 1px solid rgba(255,255,255,.07); background: rgba(255,255,255,.03); transition: all .18s; }
.work-card:hover { border-color: rgba(255,255,255,.2); transform: translateY(-2px); }
.work-thumb { aspect-ratio: 4/3; position: relative; overflow: hidden; background: rgba(255,255,255,.04); display: grid; place-items: center; color: rgba(255,255,255,.25); }
.work-thumb img, .work-thumb video { width: 100%; height: 100%; object-fit: cover; }
.work-kind { position: absolute; top: 8px; left: 8px; font-size: 9.5px; padding: 2px 6px; border-radius: 99px; background: rgba(0,0,0,.55); color: rgba(255,255,255,.85); backdrop-filter: blur(4px); }
.work-name { padding: 9px 10px; font-size: 11px; color: rgba(255,255,255,.7); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.works-empty { border: 1px dashed rgba(255,255,255,.1); border-radius: 14px; padding: 42px 20px; text-align: center; }
.works-empty-icon { width: 46px; height: 46px; border-radius: 13px; display: inline-grid; place-items: center; color: rgba(255,255,255,.4); background: rgba(255,255,255,.05); border: 1px solid rgba(255,255,255,.08); }
.task-strip { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; margin-top: 22px; padding: 12px 14px; border-radius: 12px; border: 1px solid rgba(255,255,255,.07); background: rgba(255,255,255,.03); position: relative; z-index: 2; }
.task-item { display: inline-flex; align-items: center; gap: 6px; }
.task-kind { font-size: 9.5px; padding: 2px 6px; border-radius: 6px; }
.task-id { font-size: 10.5px; color: rgba(255,255,255,.5); }
.task-status { font-size: 10.5px; }
</style>
