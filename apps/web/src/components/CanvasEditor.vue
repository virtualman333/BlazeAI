<template>
  <div class="canvas-app" tabindex="-1">
    <!-- 画布本体 -->
    <div ref="container" class="cx-stage"></div>

    <!-- 左上：画布名 / 保存状态 -->
    <div class="cx-top-left">
      <div class="cx-glass cx-topbar">
        <RouterLink to="/" class="cx-brand" title="返回工作台">
          <svg viewBox="0 0 24 24" fill="none"><path d="M4 10.5 12 4l8 6.5V20H4v-9.5Z M9.5 20v-6h5v6" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" /></svg>
        </RouterLink>
        <span class="cx-divider"></span>
        <input ref="nameInput" v-model="name" class="cx-name" spellcheck="false" @input="markDirty" @keyup.enter="save" />
        <span class="cx-save" :class="saved ? '' : 'cx-save-dirty'"><span class="cx-save-dot"></span>{{ saved ? '已保存' : '未保存' }}</span>
      </div>
      <div class="cx-glass cx-switcher">
        <select :value="currentId ?? ''" title="切换画布" @change="switchCanvas(($event.target as HTMLSelectElement).value)">
          <option value="" disabled>切换画布</option>
          <option v-for="c in canvases" :key="c.id" :value="c.id">{{ c.name }}</option>
        </select>
        <button title="新建画布" @click="newCanvas">
          <svg viewBox="0 0 24 24" fill="none"><path d="M12 5v14M5 12h14" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" /></svg>
        </button>
        <button v-if="currentId" title="删除当前画布" @click="removeCanvas">
          <svg viewBox="0 0 24 24" fill="none"><path d="M5 7h14M9 7V5h6v2M7 7l1 13h8l1-13M10 11v5M14 11v5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" /></svg>
        </button>
      </div>
    </div>

    <!-- 右上：动作 -->
    <div class="cx-top-right">
      <button class="cx-glass cx-icon-btn" title="快捷键" @click="showShortcuts = !showShortcuts">
        <svg viewBox="0 0 24 24" fill="none"><rect x="2.5" y="5.5" width="19" height="13" rx="2.5" stroke="currentColor" stroke-width="1.6" /><path d="M6 9h.01M9.5 9h.01M13 9h.01M16.5 9h.01M6 12.5h.01M9.5 12.5h.01M13 12.5h.01M16.5 12.5h.01M8 15.5h8" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" /></svg>
      </button>
      <button class="cx-glass cx-icon-btn" title="适应画布 (0)" @click="fit">
        <svg viewBox="0 0 24 24" fill="none"><path d="M4 9V5.5A1.5 1.5 0 0 1 5.5 4H9M15 4h3.5A1.5 1.5 0 0 1 20 5.5V9M20 15v3.5a1.5 1.5 0 0 1-1.5 1.5H15M9 20H5.5A1.5 1.5 0 0 1 4 18.5V15" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" /></svg>
      </button>
      <button class="cx-primary cx-save-btn" @click="save">
        <svg viewBox="0 0 24 24" class="w-4 h-4" fill="none"><path d="m5 12 4.5 4.5L19 7" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" /></svg>
        保存
      </button>
    </div>

    <!-- 左侧工具栏 -->
    <div class="cx-glass cx-toolrail">
      <button v-for="t in tools" :key="t.key" class="cx-tool" :class="{ active: tool === t.key }" :title="t.label" @click="tool = t.key">
        <svg viewBox="0 0 24 24" fill="none"><path :d="t.d" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" /></svg>
      </button>
      <span class="cx-rail-sep"></span>
      <button v-for="n in addTools" :key="n.kind" class="cx-tool cx-tool-add" :title="'添加' + n.label" @click="addNode(n.kind)">
        <svg viewBox="0 0 24 24" fill="none"><path :d="n.d" :stroke="n.color" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" /></svg>
      </button>
    </div>

    <!-- 属性面板 -->
    <aside v-if="inspector" class="cx-glass cx-inspector">
      <header class="cx-ins-head">
        <span class="cx-ico" :class="'cx-ico-' + (inspector.nodeKind === 'prompt' ? 'violet' : inspector.kind || 'note')">
          <svg viewBox="0 0 24 24" fill="none"><path d="M4 5h16v10H9l-5 4V5Z" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" /></svg>
        </span>
        <div class="min-w-0 flex-1">
          <p class="cx-ins-title truncate">{{ inspectorLabel }}</p>
          <p class="cx-ins-sub">{{ inspector.nodeKind === 'prompt' ? '提示词节点' : inspector.nodeKind === 'note' ? '便签' : genLabel(inspector.kind) }}</p>
        </div>
        <button class="cx-x" title="关闭" @click="selectNode(null)">×</button>
      </header>

      <div class="cx-ins-body">
        <label v-if="inspector.nodeKind !== 'note'" class="cx-field">
          <span>名称</span>
          <input :value="inspector.label" spellcheck="false" @input="patch({ label: ($event.target as HTMLInputElement).value })" />
        </label>

        <label v-if="inspector.nodeKind === 'generate'" class="cx-field">
          <span>生成能力</span>
          <select :value="inspector.kind" @change="patch({ kind: ($event.target as HTMLSelectElement).value as CanvasGenKind, label: genLabel(($event.target as HTMLSelectElement).value as CanvasGenKind) })">
            <option v-for="k in GEN_KINDS" :key="k.key" :value="k.key">{{ k.label }}</option>
          </select>
        </label>

        <label class="cx-field">
          <span>{{ inspector.nodeKind === 'note' ? '便签内容' : '提示词' }}</span>
          <textarea ref="promptInput" rows="5" spellcheck="false" :value="inspector.nodeKind === 'note' ? inspector.note : inspector.prompt"
            @input="inspector.nodeKind === 'note' ? patch({ note: ($event.target as HTMLTextAreaElement).value }) : patch({ prompt: ($event.target as HTMLTextAreaElement).value })" />
        </label>

        <div v-if="inspector.nodeKind === 'generate'" class="cx-field">
          <span>运行状态</span>
          <div class="cx-status-row">
            <span class="cx-pill" :class="'cx-pill-' + (inspector.status === 'succeeded' ? 'ok' : inspector.status === 'failed' ? 'err' : inspector.status === 'running' ? 'run' : 'idle')">{{ statusText }}</span>
            <span class="cx-progress-text">{{ Math.round(inspector.progress || 0) }}%</span>
          </div>
          <div class="cx-progress"><div class="cx-progress-bar" :style="{ width: Math.round(inspector.progress || 0) + '%' }"></div></div>
        </div>

        <div v-if="inspector.urls?.length" class="cx-field">
          <span>生成结果</span>
          <div class="cx-result-grid">
            <a v-for="url in inspector.urls" :key="url" :href="url" target="_blank" rel="noopener"><img :src="url" alt="生成结果" /></a>
          </div>
        </div>

        <p class="cx-ins-tip">提示：拖动节点右侧圆点连到生成节点，运行生成时会自动取用提示词。</p>
      </div>

      <footer class="cx-ins-foot">
        <button v-if="inspector.nodeKind === 'generate'" class="cx-primary cx-run-btn" @click="runNode(selectedId)">
          <svg viewBox="0 0 24 24" class="w-3.5 h-3.5" fill="none"><path d="M9 6.5 18 12l-9 5.5v-11Z" fill="currentColor" stroke="none" /></svg>
          运行生成
        </button>
        <button class="cx-ghost" @click="duplicateSelected">复制</button>
        <button class="cx-ghost cx-danger" @click="deleteSelected">删除</button>
      </footer>
    </aside>

    <!-- 空状态 -->
    <div v-if="nodeCount === 0" class="cx-empty">
      <div class="cx-empty-card">
        <div class="cx-empty-icon">
          <svg viewBox="0 0 24 24" fill="none"><rect x="3" y="4" width="8" height="6" rx="1.6" stroke="currentColor" stroke-width="1.5" /><rect x="13" y="14" width="8" height="6" rx="1.6" stroke="currentColor" stroke-width="1.5" /><path d="M7 10v5a2 2 0 0 0 2 2h4M11 7h4a2 2 0 0 1 2 2v3" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" /></svg>
        </div>
        <h2>开始你的创作流程</h2>
        <p>添加提示词节点，连到生成节点，一键把想法变成图片、视频与 3D。</p>
        <div class="cx-empty-actions">
          <button @click="addNode('prompt')">＋ 提示词节点</button>
          <button @click="addNode('image')">＋ 生成节点</button>
        </div>
      </div>
    </div>

    <!-- 左下快捷键提示 -->
    <div class="cx-glass cx-hints">
      <kbd>空白处拖拽</kbd> 平移 <span>·</span> <kbd>Ctrl</kbd> + 滚轮 缩放 <span>·</span> <kbd>双击</kbd> 编辑
    </div>

    <!-- 右下：缩略图 + 缩放条 -->
    <div class="cx-bottom-right" :class="{ 'cx-bottom-right--shift': inspector }">
      <div v-if="showMinimap" class="cx-glass cx-minimap">
        <div class="cx-mini-head"><span>导航图</span><button title="收起" @click="showMinimap = false">×</button></div>
        <canvas ref="miniRef" width="196" height="118" @pointerdown="onMiniDown" @pointermove="onMiniMove" @pointerup="onMiniUp" @pointercancel="onMiniUp"></canvas>
      </div>
      <div class="cx-glass cx-zoombar">
        <button title="缩小 (-)" @click="zoomBy(-0.1)">−</button>
        <button class="cx-zoom-value" title="重置为 100%" @click="zoomTo(1)">{{ zoom }}%</button>
        <button title="放大 (+)" @click="zoomBy(0.1)">＋</button>
        <span class="cx-rail-sep"></span>
        <button title="适应画布 (0)" @click="fit">
          <svg viewBox="0 0 24 24" fill="none"><path d="M4 9V5.5A1.5 1.5 0 0 1 5.5 4H9M15 4h3.5A1.5 1.5 0 0 1 20 5.5V9M20 15v3.5a1.5 1.5 0 0 1-1.5 1.5H15M9 20H5.5A1.5 1.5 0 0 1 4 18.5V15" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" /></svg>
        </button>
        <button title="导航图" :class="{ active: showMinimap }" @click="showMinimap = !showMinimap">
          <svg viewBox="0 0 24 24" fill="none"><rect x="3" y="4" width="18" height="16" rx="2" stroke="currentColor" stroke-width="1.6" /><path d="M3 10h6M13 20v-6h8" stroke="currentColor" stroke-width="1.6" /></svg>
        </button>
      </div>
    </div>

    <!-- 快捷键弹层 -->
    <div v-if="showShortcuts" class="cx-modal-mask" @click.self="showShortcuts = false">
      <div class="cx-glass cx-modal">
        <div class="cx-modal-head"><h3>快捷键</h3><button @click="showShortcuts = false">×</button></div>
        <ul>
          <li><span>选择 / 抓手</span><span><kbd>V</kbd> <kbd>H</kbd></span></li>
          <li><span>平移画布</span><span><kbd>空白处拖拽</kbd></span></li>
          <li><span>缩放画布</span><span><kbd>Ctrl</kbd> + <kbd>滚轮</kbd></span></li>
          <li><span>放大 / 缩小</span><span><kbd>+</kbd> <kbd>−</kbd></span></li>
          <li><span>适应画布</span><span><kbd>0</kbd></span></li>
          <li><span>编辑节点</span><span><kbd>双击节点</kbd></span></li>
          <li><span>删除节点</span><span><kbd>Delete</kbd></span></li>
          <li><span>取消选择</span><span><kbd>Esc</kbd></span></li>
        </ul>
      </div>
    </div>

    <Transition name="cx-toast">
      <div v-if="toast" class="cx-toast">{{ toast }}</div>
    </Transition>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { Graph } from '@antv/x6'
import { canvasApi } from '@/api/canvas'
import { generationApi } from '@/api/generation'
import type { CanvasGenKind, CanvasNodeData, CanvasNodeKind, CanvasSummary } from '@/types/canvas'
import { GEN_KINDS, genLabel, registerCanvasNodes } from '@/lib/canvasNodes'

const props = defineProps<{ canvasId?: number }>()

const container = ref<HTMLDivElement>()
const miniRef = ref<HTMLCanvasElement>()
const nameInput = ref<HTMLInputElement>()
const promptInput = ref<HTMLTextAreaElement>()

const canvases = ref<CanvasSummary[]>([])
const currentId = ref<number | undefined>(props.canvasId)
const name = ref('未命名画布')
const saved = ref(true)
const toast = ref('')
let toastTimer: ReturnType<typeof setTimeout> | null = null

const selectedId = ref<string | null>(null)
const inspector = ref<CanvasNodeData | null>(null)
const tool = ref<'select' | 'hand'>('select')
const zoom = ref(100)
const nodeCount = ref(0)
const showMinimap = ref(true)
const showShortcuts = ref(false)

let graph: Graph | null = null
let resizeObserver: ResizeObserver | null = null
const streams = new Map<string, EventSource>()
const miniView = { ox: 0, oy: 0, s: 1 }
let miniDragging = false

registerCanvasNodes()

const inspectorLabel = computed(() => {
  const d = inspector.value
  if (!d) return ''
  return d.label || (d.nodeKind === 'prompt' ? '提示词' : d.nodeKind === 'note' ? '便签' : genLabel(d.kind))
})
const statusText = computed(() =>
  ({ idle: '待运行', pending: '排队中', running: '生成中', succeeded: '已完成', failed: '失败' } as Record<string, string>)[inspector.value?.status || 'idle'],
)

const tools = [
  { key: 'select', label: '选择 (V)', d: 'M5 3l14 9-6 1.6L9.5 20 5 3Z' },
  { key: 'hand', label: '抓手 (H)', d: 'M8 12V6.5a1.5 1.5 0 0 1 3 0V11m0-4.5a1.5 1.5 0 0 1 3 0V11m0-4a1.5 1.5 0 0 1 3 0v5m0-2a1.5 1.5 0 0 1 3 0v3.5c0 3.5-2.5 5.5-5.5 5.5h-1.5c-1.8 0-3-1-4-2.5L6 14.5a1.5 1.5 0 0 1 2-2l2 2' },
] as const

const addTools = [
  { kind: 'prompt', label: '提示词节点', d: 'M4 5h16v10H9l-5 4V5Z M8 9h8', color: '#7c3aed' },
  { kind: 'image', label: '图片生成', d: 'M3 5h18v14H3z M3 16l5-5 4 4 3-3 6 6', color: '#0284c7' },
  { kind: 'video', label: '视频生成', d: 'M3 5h18v14H3z M10 9l5 3-5 3V9Z', color: '#e11d48' },
  { kind: 'image3d', label: '3D 生成', d: 'm12 3 9 5v8l-9 5-9-5V8z M3 8l9 5 9-5M12 13v8', color: '#0891b2' },
  { kind: 'world', label: '场景生成', d: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z M3 12h18', color: '#059669' },
  { kind: 'note', label: '便签', d: 'M5 4h14v11l-5 5H5V4Z', color: '#d97706' },
] as const

function toastMsg(msg: string) {
  toast.value = msg
  if (toastTimer) clearTimeout(toastTimer)
  toastTimer = setTimeout(() => { toast.value = '' }, 2400)
}
function markDirty() { saved.value = false }

async function loadList() {
  try { canvases.value = await canvasApi.list() } catch { canvases.value = [] }
}
function countNodes() { nodeCount.value = graph?.getNodes().length ?? 0 }

function centerPoint() {
  const r = container.value!.getBoundingClientRect()
  const p = graph!.clientToLocal(r.left + r.width / 2, r.top + r.height / 2)
  return { x: p.x, y: p.y }
}

function addNode(kind: CanvasNodeKind | CanvasGenKind) {
  if (!graph) return
  const c = centerPoint()
  const idx = graph.getNodes().length
  const col = idx % 3
  const row = Math.floor(idx / 3) % 3
  const x = c.x - 135 + col * 300
  const y = c.y - 88 + row * 210
  let node
  if (kind === 'prompt') {
    node = graph.addNode({
      shape: 'cx-prompt', x, y, width: 268, height: 150,
      data: { nodeKind: 'prompt', label: '提示词', prompt: '' } as CanvasNodeData,
      ports: { items: [{ group: 'out' }] },
    })
  } else if (kind === 'note') {
    node = graph.addNode({
      shape: 'cx-note', x, y, width: 220, height: 132,
      data: { nodeKind: 'note', note: '' } as CanvasNodeData,
    })
  } else {
    const genKind: CanvasGenKind = kind === 'generate' ? 'image' : kind
    node = graph.addNode({
      shape: 'cx-generate', x, y, width: 270, height: 176,
      data: { nodeKind: 'generate', label: genLabel(genKind), kind: genKind, status: 'idle', prompt: '', urls: [] } as CanvasNodeData,
      ports: { items: [{ group: 'in' }, { group: 'out' }] },
    })
  }
  selectNode(node.id)
  countNodes()
  markDirty()
  renderMini()
}

function selectNode(id: string | null, focusPrompt = false) {
  selectedId.value = id
  const cell = id ? graph?.getCellById(id) : null
  inspector.value = cell ? { ...cell.getData<CanvasNodeData>() } : null
  if (focusPrompt) void nextTick(() => promptInput.value?.focus())
}

function patch(p: Partial<CanvasNodeData>, id = selectedId.value) {
  if (!id || !graph) return
  const cell = graph.getCellById(id)
  if (!cell) return
  const next = { ...cell.getData<CanvasNodeData>(), ...p } as CanvasNodeData
  cell.setData(next)
  inspector.value = { ...next }
  markDirty()
}

function extractUrls(result: unknown): string[] {
  if (!result || typeof result !== 'object') return []
  const r = result as Record<string, unknown>
  const raw = r.urls ?? r.url ?? r.images ?? r.outputs ?? []
  const arr = Array.isArray(raw) ? raw : [raw]
  return arr.map((x) => {
    if (typeof x === 'string') return x
    if (x && typeof x === 'object') {
      const o = x as Record<string, unknown>
      return String(o.url ?? o.image_url ?? o.src ?? '')
    }
    return ''
  }).filter((u) => /^https?:\/\//.test(u) || u.startsWith('/'))
}

async function runNode(id: string | null) {
  if (!id || !graph) return
  const cell = graph.getCellById(id)
  if (!cell) return
  const d = cell.getData<CanvasNodeData>()
  if (d.nodeKind !== 'generate') return
  const edges = graph.getEdges().filter((e) => e.getTargetCellId() === id)
  const src = edges
    .map((e) => graph!.getCellById(e.getSourceCellId()))
    .find((c) => c?.getData<CanvasNodeData>()?.nodeKind === 'prompt')
  const prompt = src?.getData<CanvasNodeData>()?.prompt?.trim() || d.prompt?.trim() || 'a beautiful landscape'
  const kind = d.kind || 'image'
  try {
    patch({ status: 'running', progress: 0, urls: [], taskId: undefined }, id)
    const task = await generationApi.create({ kind, prompt })
    patch({ taskId: task.task_id, status: 'running', progress: 0 }, id)
    toastMsg('任务已提交，生成中…')
    streamTask(task.task_id, id)
  } catch {
    patch({ status: 'failed' }, id)
    toastMsg('提交失败，请检查余额与登录状态')
  }
}

function streamTask(taskId: string, nodeId: string) {
  streams.get(nodeId)?.close()
  const es = new EventSource(generationApi.streamUrl(taskId), { withCredentials: false })
  streams.set(nodeId, es)
  es.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data) as Record<string, unknown>
      if (!graph?.getCellById(nodeId)) { es.close(); streams.delete(nodeId); return }
      const status = String(data.status || 'running') as CanvasNodeData['status']
      patch({ status, progress: Number(data.progress) || 0, urls: extractUrls(data.result) }, nodeId)
      if (status === 'succeeded' || status === 'failed') {
        es.close()
        streams.delete(nodeId)
        toastMsg(status === 'succeeded' ? '生成完成' : '生成失败')
      }
    } catch {
      es.close()
      streams.delete(nodeId)
    }
  }
  es.onerror = () => { es.close(); streams.delete(nodeId) }
}

function deleteSelected() {
  if (!selectedId.value || !graph) return
  const cell = graph.getCellById(selectedId.value)
  if (!cell) return
  streams.get(cell.id)?.close()
  streams.delete(cell.id)
  graph.removeCell(cell)
  selectNode(null)
  countNodes()
  markDirty()
  renderMini()
}

function duplicateSelected() {
  if (!selectedId.value || !graph) return
  const cell = graph.getCellById(selectedId.value)
  if (!cell || !cell.isNode()) return
  const b = cell.getBBox()
  const json = cell.toJSON() as Record<string, unknown>
  delete json.id
  const copy = graph.addNode({ ...json, x: b.x + 28, y: b.y + 28 } as never)
  selectNode(copy.id)
  countNodes()
  markDirty()
  renderMini()
}

function zoomBy(delta: number) {
  if (!graph) return
  graph.zoom(graph.zoom() + delta)
  zoom.value = Math.round(graph.zoom() * 100)
  renderMini()
}
function zoomTo(v: number) {
  if (!graph) return
  graph.zoomTo(v)
  zoom.value = Math.round(v * 100)
  renderMini()
}
function fit() {
  if (!graph) return
  if (!graph.getNodes().length) { zoomTo(1); return }
  graph.zoomToFit({ padding: 120, maxScale: 1.15 })
  zoom.value = Math.round(graph.zoom() * 100)
  renderMini()
}

function roundRect(ctx: CanvasRenderingContext2D, x: number, y: number, w: number, h: number, r: number) {
  const rr = Math.min(r, w / 2, h / 2)
  ctx.beginPath()
  ctx.moveTo(x + rr, y)
  ctx.arcTo(x + w, y, x + w, y + h, rr)
  ctx.arcTo(x + w, y + h, x, y + h, rr)
  ctx.arcTo(x, y + h, x, y, rr)
  ctx.arcTo(x, y, x + w, y, rr)
  ctx.closePath()
}

function renderMini() {
  if (!graph || !miniRef.value) return
  const canvas = miniRef.value
  const ctx = canvas.getContext('2d')
  if (!ctx) return
  const W = canvas.width
  const H = canvas.height
  ctx.clearRect(0, 0, W, H)
  const nodes = graph.getNodes()
  const content = nodes.length
    ? graph.getContentArea()
    : { x: 0, y: 0, width: 620, height: 420 }
  const area = graph.getGraphArea()
  const pad = 60
  const minX = Math.min(content.x, area.x) - pad
  const minY = Math.min(content.y, area.y) - pad
  const maxX = Math.max(content.x + content.width, area.x + area.width) + pad
  const maxY = Math.max(content.y + content.height, area.y + area.height) + pad
  const s = Math.min((W - 16) / (maxX - minX), (H - 16) / (maxY - minY))
  const ox = (W - (maxX - minX) * s) / 2 - minX * s
  const oy = (H - (maxY - minY) * s) / 2 - minY * s
  miniView.s = s
  miniView.ox = ox
  miniView.oy = oy

  ctx.globalAlpha = 0.28
  ctx.fillStyle = '#d4d4d8'
  for (let gx = minX; gx < maxX; gx += 40) {
    for (let gy = minY; gy < maxY; gy += 40) {
      ctx.fillRect(gx * s + ox, gy * s + oy, 1.2, 1.2)
    }
  }
  ctx.globalAlpha = 1

  for (const n of nodes) {
    const b = n.getBBox()
    const d = n.getData<CanvasNodeData>()
    ctx.fillStyle = d.nodeKind === 'prompt' ? '#a78bfa' : d.nodeKind === 'note' ? '#fbbf24' : '#60a5fa'
    roundRect(ctx, b.x * s + ox, b.y * s + oy, Math.max(3, b.width * s), Math.max(3, b.height * s), 3)
    ctx.fill()
  }
  ctx.strokeStyle = '#18181b'
  ctx.lineWidth = 1.3
  ctx.strokeRect(area.x * s + ox, area.y * s + oy, area.width * s, area.height * s)
}

function miniPoint(e: PointerEvent) {
  const r = miniRef.value!.getBoundingClientRect()
  return {
    x: (e.clientX - r.left - miniView.ox) / miniView.s,
    y: (e.clientY - r.top - miniView.oy) / miniView.s,
  }
}
function onMiniDown(e: PointerEvent) {
  miniDragging = true
  const p = miniPoint(e)
  graph?.centerPoint(p.x, p.y)
  ;(e.currentTarget as HTMLElement).setPointerCapture(e.pointerId)
}
function onMiniMove(e: PointerEvent) {
  if (!miniDragging) return
  const p = miniPoint(e)
  graph?.centerPoint(p.x, p.y)
}
function onMiniUp(e: PointerEvent) {
  miniDragging = false
  ;(e.currentTarget as HTMLElement).releasePointerCapture(e.pointerId)
}

function migrate(cells: unknown[]): unknown[] {
  return cells.map((raw) => {
    const c = { ...(raw as Record<string, unknown>) }
    if (c.shape === 'rect' && (c.data as CanvasNodeData | undefined)?.nodeKind) {
      const d = c.data as CanvasNodeData
      c.shape = d.nodeKind === 'prompt' ? 'cx-prompt' : 'cx-generate'
      c.width = d.nodeKind === 'prompt' ? 268 : 270
      c.height = d.nodeKind === 'prompt' ? 150 : 176
    }
    return c
  })
}

async function switchCanvas(raw: string) {
  const id = raw ? Number(raw) : undefined
  if (!id || !graph) return
  try {
    const c = await canvasApi.get(id)
    currentId.value = c.id
    name.value = c.name
    graph.clearCells()
    if (c.graph?.cells?.length) {
      graph.fromJSON({ cells: migrate(c.graph.cells) } as Parameters<Graph['fromJSON']>[0])
    }
    selectNode(null)
    saved.value = true
    countNodes()
    await nextTick()
    fit()
  } catch {
    toastMsg('画布加载失败')
  }
}

async function save() {
  if (!graph) return
  try {
    const payload = { name: name.value, graph: graph.toJSON(), thumbnail: null }
    if (currentId.value) await canvasApi.save(currentId.value, payload)
    else {
      const created = await canvasApi.create(payload)
      currentId.value = created.id
      await loadList()
    }
    saved.value = true
    toastMsg('画布已保存')
  } catch {
    toastMsg('保存失败，请检查登录状态')
  }
}

function newCanvas() {
  if (!graph) return
  graph.clearCells()
  currentId.value = undefined
  name.value = '未命名画布'
  selectNode(null)
  countNodes()
  markDirty()
  renderMini()
  void nextTick(() => nameInput.value?.focus())
}

async function removeCanvas() {
  if (!currentId.value) return
  const id = currentId.value
  try {
    await canvasApi.remove(id)
    await loadList()
    newCanvas()
    toastMsg('画布已删除')
  } catch {
    toastMsg('删除失败')
  }
}

function bindEvents() {
  const g = graph!
  g.on('node:click', ({ e, node }) => {
    const target = e.target as HTMLElement | null
    if (target?.closest?.('[data-action="run"]')) { void runNode(node.id); return }
    selectNode(node.id)
  })
  g.on('node:dblclick', ({ node }) => {
    const d = node.getData<CanvasNodeData>()
    selectNode(node.id, d.nodeKind !== 'generate')
  })
  g.on('blank:click', () => selectNode(null))
  g.on('node:change:data', ({ node }) => {
    if (node.id === selectedId.value) inspector.value = { ...node.getData<CanvasNodeData>() }
  })
  g.on('cell:added', () => { countNodes(); markDirty(); renderMini() })
  g.on('cell:removed', () => { countNodes(); markDirty(); renderMini() })
  g.on('node:moved', () => { markDirty(); renderMini() })
  g.on('edge:connected', markDirty)
  g.on('scale', () => { zoom.value = Math.round(g.zoom() * 100); renderMini() })
  g.on('translate', renderMini)
}

function onKeydown(e: KeyboardEvent) {
  const tag = (e.target as HTMLElement | null)?.tagName
  if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return
  const k = e.key.toLowerCase()
  if (k === 'v') { tool.value = 'select'; e.preventDefault() }
  else if (k === 'h') { tool.value = 'hand'; e.preventDefault() }
  else if (k === 'delete' || k === 'backspace') { deleteSelected(); e.preventDefault() }
  else if (k === 'escape') { selectNode(null); showShortcuts.value = false }
  else if (k === '0') { fit(); e.preventDefault() }
  else if (k === '=' || k === '+') { zoomBy(0.1); e.preventDefault() }
  else if (k === '-') { zoomBy(-0.1); e.preventDefault() }
}

function initGraph() {
  if (!container.value) return
  graph = new Graph({
    container: container.value,
    background: { color: '#fafafa' },
    grid: { visible: true, size: 20, args: { color: '#d9dade', thickness: 1 } },
    panning: { enabled: true, eventTypes: ['leftMouseDown'] },
    mousewheel: { enabled: true, modifiers: ['ctrl', 'meta'], factor: 1.08, minScale: 0.25, maxScale: 2.5 },
    connecting: {
      router: 'manhattan',
      connector: { name: 'rounded', args: { radius: 10 } },
      connectionPoint: 'anchor',
      allowBlank: false,
      allowLoop: false,
      createEdge: () => graph!.createEdge({
        shape: 'edge',
        zIndex: -1,
        attrs: {
          line: {
            stroke: '#8b8b93',
            strokeWidth: 1.8,
            targetMarker: { name: 'block', width: 9, height: 7, args: { dx: 1 } },
          },
        },
      }),
    },
  })
  bindEvents()
}

onMounted(async () => {
  initGraph()
  window.addEventListener('keydown', onKeydown)
  if (container.value && 'ResizeObserver' in window) {
    resizeObserver = new ResizeObserver(() => renderMini())
    resizeObserver.observe(container.value)
  }
  await loadList()
  if (props.canvasId) await switchCanvas(String(props.canvasId))
  await nextTick()
  renderMini()
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
  streams.forEach((es) => es.close())
  streams.clear()
  if (toastTimer) clearTimeout(toastTimer)
  resizeObserver?.disconnect()
  graph?.dispose()
  graph = null
})
</script>

<style>
/* 节点 HTML 由 X6 动态注入 foreignObject，必须走全局样式（scoped 不会命中） */
.canvas-app { position: fixed; inset: 0; overflow: hidden; background: #fafafa; color: #18181b; font-family: inherit; }
.canvas-app * { box-sizing: border-box; }
.cx-stage { position: absolute; inset: 0; }
.cx-stage .x6-graph-svg-viewport { cursor: default; }
.cx-glass { background: rgba(255, 255, 255, .9); border: 1px solid rgba(24, 24, 27, .07); box-shadow: 0 8px 28px -14px rgba(16, 24, 40, .22), 0 1px 2px rgba(16, 24, 27, .04); backdrop-filter: blur(16px) saturate(160%); -webkit-backdrop-filter: blur(16px) saturate(160%); }

.cx-top-left { position: absolute; z-index: 20; top: 16px; left: 16px; display: flex; align-items: center; gap: 8px; }
.cx-topbar { height: 42px; border-radius: 12px; display: flex; align-items: center; gap: 9px; padding: 0 11px; }
.cx-brand { width: 25px; height: 25px; display: grid; place-items: center; border-radius: 7px; color: #fff; background: #18181b; transition: transform .18s; }
.cx-brand:hover { transform: translateY(-1px); }
.cx-brand svg { width: 15px; height: 15px; }
.cx-divider { width: 1px; height: 17px; background: rgba(24, 24, 27, .1); }
.cx-name { width: 158px; border: 0; outline: 0; background: transparent; font-size: 13px; font-weight: 600; color: #18181b; }
.cx-name:focus { box-shadow: inset 0 -1px 0 #18181b; }
.cx-save { display: inline-flex; align-items: center; gap: 5px; font-size: 10.5px; color: #a1a1aa; white-space: nowrap; }
.cx-save-dot { width: 5px; height: 5px; border-radius: 99px; background: #a1a1aa; }
.cx-save:not(.cx-save-dirty) .cx-save-dot { background: #10b981; }
.cx-save-dirty { color: #d97706; }
.cx-save-dirty .cx-save-dot { background: #f59e0b; }

.cx-switcher { height: 42px; border-radius: 12px; display: flex; align-items: center; padding: 0 5px; gap: 2px; }
.cx-switcher select { height: 32px; max-width: 150px; border: 0; outline: 0; background: transparent; font-size: 11.5px; color: #52525b; cursor: pointer; padding: 0 4px; }
.cx-switcher button { width: 28px; height: 28px; display: grid; place-items: center; border-radius: 7px; color: #71717a; }
.cx-switcher button:hover { background: #f4f4f5; color: #18181b; }
.cx-switcher button svg { width: 15px; height: 15px; }

.cx-top-right { position: absolute; z-index: 20; top: 16px; right: 16px; display: flex; align-items: center; gap: 8px; }
.cx-icon-btn { width: 38px; height: 38px; border-radius: 11px; display: grid; place-items: center; color: #52525b; }
.cx-icon-btn:hover { color: #18181b; }
.cx-icon-btn svg { width: 17px; height: 17px; }
.cx-primary { height: 38px; padding: 0 15px; border-radius: 11px; background: #18181b; color: #fff; font-size: 12.5px; font-weight: 500; display: inline-flex; align-items: center; gap: 7px; box-shadow: 0 5px 14px -6px rgba(24, 24, 27, .5); transition: background .18s, transform .18s; }
.cx-primary:hover { background: #3f3f46; transform: translateY(-1px); }
.cx-save-btn svg { width: 15px; height: 15px; }

.cx-toolrail { position: absolute; z-index: 20; left: 16px; top: 50%; transform: translateY(-50%); border-radius: 14px; padding: 6px; display: flex; flex-direction: column; gap: 3px; }
.cx-tool { width: 36px; height: 36px; display: grid; place-items: center; border-radius: 9px; color: #71717a; transition: background .16s, color .16s; }
.cx-tool svg { width: 18px; height: 18px; }
.cx-tool:hover { background: #f4f4f5; color: #18181b; }
.cx-tool.active { background: #18181b; color: #fff; box-shadow: 0 4px 10px -4px rgba(24, 24, 27, .5); }
.cx-rail-sep { display: block; height: 1px; width: 22px; margin: 5px auto; background: rgba(24, 24, 27, .09); }
.cx-zoombar .cx-rail-sep { width: 1px; height: 18px; margin: 0 4px; }

.cx-inspector { position: absolute; z-index: 20; top: 68px; right: 16px; bottom: 16px; width: 296px; border-radius: 14px; display: flex; flex-direction: column; overflow: hidden; animation: cx-in .22s cubic-bezier(.22,1,.36,1) both; }
@keyframes cx-in { from { opacity: 0; transform: translateX(10px); } to { opacity: 1; transform: translateX(0); } }
.cx-ins-head { display: flex; align-items: center; gap: 9px; padding: 13px 13px 11px; border-bottom: 1px solid rgba(24, 24, 27, .06); }
.cx-ico { width: 28px; height: 28px; border-radius: 8px; display: grid; place-items: center; flex: none; box-shadow: inset 0 0 0 1px; }
.cx-ico svg { width: 15px; height: 15px; }
.cx-ico-violet { color: #7c3aed; background: #f5f3ff; box-shadow: inset 0 0 0 1px #ddd6fe; }
.cx-ico-image { color: #0284c7; background: #f0f9ff; box-shadow: inset 0 0 0 1px #bae6fd; }
.cx-ico-video { color: #e11d48; background: #fff1f2; box-shadow: inset 0 0 0 1px #fecdd3; }
.cx-ico-image3d { color: #0891b2; background: #ecfeff; box-shadow: inset 0 0 0 1px #a5f3fc; }
.cx-ico-world { color: #059669; background: #ecfdf5; box-shadow: inset 0 0 0 1px #a7f3d0; }
.cx-ico-note { color: #d97706; background: #fffbeb; box-shadow: inset 0 0 0 1px #fde68a; }
.cx-ins-title { font-size: 12.5px; font-weight: 600; color: #18181b; }
.cx-ins-sub { font-size: 10px; color: #a1a1aa; margin-top: 1px; }
.cx-x { margin-left: auto; width: 23px; height: 23px; border-radius: 6px; color: #a1a1aa; font-size: 17px; line-height: 1; }
.cx-x:hover { background: #f4f4f5; color: #18181b; }
.cx-ins-body { flex: 1; overflow-y: auto; padding: 13px; display: flex; flex-direction: column; gap: 12px; }
.cx-field { display: block; }
.cx-field > span { display: block; font-size: 10.5px; color: #a1a1aa; margin-bottom: 5px; }
.cx-field input, .cx-field select, .cx-field textarea { width: 100%; border: 1px solid #e4e4e7; border-radius: 8px; background: #fff; outline: 0; font-size: 12px; color: #27272a; padding: 8px 9px; font-family: inherit; }
.cx-field textarea { resize: vertical; line-height: 1.6; }
.cx-field input:focus, .cx-field select:focus, .cx-field textarea:focus { border-color: #18181b; box-shadow: 0 0 0 3px rgba(24, 24, 27, .05); }
.cx-status-row { display: flex; align-items: center; gap: 8px; }
.cx-progress-text { font-size: 10.5px; color: #71717a; }
.cx-progress { margin-top: 7px; height: 4px; border-radius: 99px; background: #f4f4f5; overflow: hidden; }
.cx-progress-bar { height: 100%; border-radius: 99px; background: #18181b; transition: width .3s ease; }
.cx-result-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 6px; }
.cx-result-grid a { display: block; aspect-ratio: 1; border-radius: 8px; overflow: hidden; border: 1px solid #e4e4e7; background: #f4f4f5; }
.cx-result-grid img { width: 100%; height: 100%; object-fit: cover; }
.cx-ins-tip { font-size: 10.5px; line-height: 1.6; color: #a1a1aa; padding: 9px; border-radius: 8px; background: #fafafa; border: 1px dashed #e4e4e7; }
.cx-ins-foot { display: flex; align-items: center; gap: 6px; padding: 11px 13px; border-top: 1px solid rgba(24, 24, 27, .06); }
.cx-run-btn { flex: 1; height: 33px; padding: 0 10px; justify-content: center; font-size: 11.5px; }
.cx-ghost { height: 33px; padding: 0 10px; border-radius: 8px; border: 1px solid #e4e4e7; background: #fff; font-size: 11.5px; color: #52525b; }
.cx-ghost:hover { background: #f4f4f5; color: #18181b; }
.cx-danger:hover { color: #dc2626; border-color: #fecaca; background: #fef2f2; }

.cx-empty { position: absolute; inset: 0; z-index: 5; display: grid; place-items: center; pointer-events: none; }
.cx-empty-card { pointer-events: auto; text-align: center; max-width: 360px; padding: 28px; }
.cx-empty-icon { margin: 0 auto 14px; width: 52px; height: 52px; border-radius: 15px; display: grid; place-items: center; color: #71717a; background: rgba(255, 255, 255, .85); border: 1px solid rgba(24, 24, 27, .07); box-shadow: 0 10px 30px -16px rgba(16, 24, 40, .25); }
.cx-empty-icon svg { width: 26px; height: 26px; }
.cx-empty h2 { margin: 0 0 6px; font-size: 16px; font-weight: 600; color: #27272a; }
.cx-empty p { margin: 0 0 18px; font-size: 12px; line-height: 1.7; color: #a1a1aa; }
.cx-empty-actions { display: flex; justify-content: center; gap: 8px; }
.cx-empty-actions button { height: 34px; padding: 0 13px; border-radius: 9px; background: #fff; border: 1px solid #e4e4e7; font-size: 11.5px; color: #3f3f46; box-shadow: 0 4px 14px -8px rgba(16, 24, 40, .25); }
.cx-empty-actions button:hover { border-color: #18181b; color: #18181b; }

.cx-hints { position: absolute; z-index: 15; left: 66px; bottom: 16px; height: 32px; padding: 0 11px; border-radius: 9px; display: flex; align-items: center; gap: 6px; font-size: 10.5px; color: #a1a1aa; }
.cx-hints span { color: #d4d4d8; }
.cx-hints kbd { font-family: inherit; font-size: 10px; color: #71717a; background: #f4f4f5; border: 1px solid #e4e4e7; border-radius: 4px; padding: 1px 5px; }
.cx-bottom-right { position: absolute; z-index: 20; right: 16px; bottom: 16px; display: flex; flex-direction: column; align-items: flex-end; gap: 8px; transition: right .2s; }
.cx-bottom-right--shift { right: 324px; }
.cx-minimap { border-radius: 12px; padding: 7px; }
.cx-mini-head { display: flex; align-items: center; justify-content: space-between; font-size: 10px; color: #a1a1aa; padding: 0 2px 5px; }
.cx-mini-head button { font-size: 14px; line-height: 1; color: #a1a1aa; }
.cx-mini-head button:hover { color: #18181b; }
.cx-minimap canvas { display: block; border-radius: 7px; background: #fafafa; border: 1px solid #f4f4f5; cursor: crosshair; touch-action: none; }
.cx-zoombar { height: 38px; border-radius: 11px; display: flex; align-items: center; padding: 0 5px; gap: 2px; }
.cx-zoombar button { width: 28px; height: 28px; display: grid; place-items: center; border-radius: 7px; color: #71717a; font-size: 16px; }
.cx-zoombar button:hover, .cx-zoombar button.active { background: #f4f4f5; color: #18181b; }
.cx-zoombar button svg { width: 15px; height: 15px; }
.cx-zoom-value { width: 46px !important; font-size: 11px !important; font-variant-numeric: tabular-nums; }

.cx-modal-mask { position: absolute; inset: 0; z-index: 40; display: grid; place-items: center; background: rgba(24, 24, 27, .16); backdrop-filter: blur(2px); }
.cx-modal { width: 340px; border-radius: 16px; padding: 18px; animation: cx-rise .22s cubic-bezier(.22,1,.36,1) both; }
@keyframes cx-rise { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }
.cx-modal-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
.cx-modal-head h3 { margin: 0; font-size: 14px; font-weight: 600; }
.cx-modal-head button { font-size: 18px; line-height: 1; color: #a1a1aa; }
.cx-modal ul { list-style: none; margin: 0; padding: 0; }
.cx-modal li { display: flex; align-items: center; justify-content: space-between; padding: 7px 0; font-size: 11.5px; color: #52525b; border-bottom: 1px solid rgba(24, 24, 27, .05); }
.cx-modal li:last-child { border-bottom: 0; }
.cx-modal kbd { font-family: inherit; font-size: 10px; background: #f4f4f5; border: 1px solid #e4e4e7; border-radius: 4px; padding: 2px 6px; color: #3f3f46; }
.cx-toast { position: absolute; z-index: 50; top: 68px; left: 50%; transform: translateX(-50%); padding: 8px 14px; border-radius: 9px; background: #18181b; color: #fff; font-size: 11.5px; box-shadow: 0 10px 30px -12px rgba(0, 0, 0, .5); }
.cx-toast-enter-active, .cx-toast-leave-active { transition: opacity .2s, transform .2s; }
.cx-toast-enter-from, .cx-toast-leave-to { opacity: 0; transform: translate(-50%, -6px); }

/* ---- 节点卡片（X6 HTML 节点） ---- */
.cx-size { width: 100%; height: 100%; }
.cx-node { width: 100%; height: 100%; display: flex; flex-direction: column; border-radius: 12px; border: 1px solid #e4e4e7; background: #fff; box-shadow: 0 1px 2px rgba(16, 24, 40, .04), 0 10px 24px -16px rgba(16, 24, 40, .28); overflow: hidden; font-family: inherit; user-select: none; transition: border-color .18s, box-shadow .18s; }
.x6-node.selected .cx-node { border-color: #18181b; box-shadow: 0 0 0 3px rgba(24, 24, 27, .07), 0 12px 28px -16px rgba(16, 24, 40, .3); }
.cx-head { display: flex; align-items: center; gap: 8px; padding: 10px 11px 8px; }
.cx-ico { width: 24px; height: 24px; border-radius: 7px; display: grid; place-items: center; flex: none; box-shadow: inset 0 0 0 1px; }
.cx-ico svg { width: 14px; height: 14px; }
.cx-ico-violet { color: #7c3aed; background: #f5f3ff; box-shadow: inset 0 0 0 1px #ddd6fe; }
.cx-ico-image { color: #0284c7; background: #f0f9ff; box-shadow: inset 0 0 0 1px #bae6fd; }
.cx-ico-video { color: #e11d48; background: #fff1f2; box-shadow: inset 0 0 0 1px #fecdd3; }
.cx-ico-image3d { color: #0891b2; background: #ecfeff; box-shadow: inset 0 0 0 1px #a5f3fc; }
.cx-ico-world { color: #059669; background: #ecfdf5; box-shadow: inset 0 0 0 1px #a7f3d0; }
.cx-title { font-size: 12.5px; font-weight: 600; color: #18181b; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.cx-kind { margin-left: auto; font-size: 8.5px; letter-spacing: .08em; color: #a1a1aa; }
.cx-pill { margin-left: auto; display: inline-flex; align-items: center; gap: 3px; flex: none; font-size: 9.5px; line-height: 1; padding: 4px 6px; border-radius: 99px; }
.cx-pill-idle { color: #71717a; background: #f4f4f5; }
.cx-pill-run { color: #0284c7; background: #f0f9ff; }
.cx-pill-ok { color: #059669; background: #ecfdf5; }
.cx-pill-err { color: #dc2626; background: #fef2f2; }
.cx-body { flex: 1; min-height: 0; padding: 0 11px; overflow: hidden; }
.cx-text { font-size: 11px; line-height: 1.6; color: #52525b; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; word-break: break-word; }
.cx-text-empty { color: #c4c4c8; font-style: italic; }
.cx-foot { display: flex; align-items: center; justify-content: space-between; padding: 8px 11px 9px; border-top: 1px solid #f4f4f5; }
.cx-foot-hint { font-size: 9.5px; color: #c4c4c8; }
.cx-port-hint { font-size: 9.5px; color: #a1a1aa; }
.cx-run { display: inline-flex; align-items: center; gap: 5px; height: 25px; padding: 0 9px; border-radius: 7px; background: #18181b; color: #fff; font-size: 10.5px; font-family: inherit; }
.cx-run:hover { background: #3f3f46; }
.cx-progress { height: 3px; border-radius: 99px; background: #f4f4f5; overflow: hidden; margin-top: 7px; }
.cx-progress-bar { height: 100%; border-radius: 99px; background: #0284c7; transition: width .3s; }
.cx-thumb { margin-top: 7px; height: 46px; border-radius: 7px; overflow: hidden; border: 1px solid #f4f4f5; background: #fafafa; }
.cx-thumb img { width: 100%; height: 100%; object-fit: cover; }
.cx-note-node { background: #fffbeb; border-color: #fde68a; }
.cx-note-head { display: flex; align-items: center; gap: 6px; padding: 9px 11px 5px; font-size: 10.5px; font-weight: 600; color: #b45309; }
.cx-note-text { flex: 1; padding: 4px 11px 10px; font-size: 11.5px; line-height: 1.65; color: #78350f; overflow: hidden; white-space: pre-wrap; word-break: break-word; }
</style>
