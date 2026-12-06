import { Shape, type Cell } from '@antv/x6'
import type { CanvasGenKind, CanvasNodeData, CanvasNodeStatus } from '@/types/canvas'

const esc = (v: unknown) =>
  String(v ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]!))

const ICONS: Record<string, string> = {
  prompt: '<path d="M4 5h16v10H9l-5 4V5Z"/><path d="M8 9h8M8 12h5"/>',
  image: '<rect x="3" y="4" width="18" height="16" rx="2.5"/><circle cx="8.5" cy="9" r="1.4"/><path d="m4 17 4.5-4.5 3.2 3.2 3.4-3.4L20 17"/>',
  video: '<rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="m10 9 5 3-5 3V9Z"/>',
  image3d: '<path d="m12 3 9 5v8l-9 5-9-5V8l9-5Z"/><path d="m3 8 9 5 9-5M12 13v8"/>',
  world: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.6 3.8 5.7 3.8 9S14.5 18.4 12 21M12 3C9.5 5.6 8.2 8.7 8.2 12s1.3 6.4 3.8 9"/>',
  note: '<path d="M5 4h14v11l-5 5H5V4Z"/><path d="M14 20v-5h5"/>',
  play: '<path d="M9 6.5 18 12l-9 5.5v-11Z" fill="currentColor" stroke="none"/>',
  check: '<path d="m5 12 4 4L19 6"/>',
  alert: '<path d="M12 8v5M12 17h.01"/><circle cx="12" cy="12" r="9"/>',
  bolt: '<path d="M13 3 5 14h6l-1 7 8-11h-6l1-7Z"/>',
}

function icon(name: string, size = 15) {
  return `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">${ICONS[name] ?? ICONS.prompt}</svg>`
}

export const GEN_KINDS: { key: CanvasGenKind; label: string; short: string }[] = [
  { key: 'image', label: '图片生成', short: '图片' },
  { key: 'video', label: '视频生成', short: '视频' },
  { key: 'image3d', label: '3D 模型', short: '3D' },
  { key: 'world', label: '可漫游场景', short: '场景' },
]

export function genLabel(kind?: CanvasGenKind) {
  return GEN_KINDS.find((k) => k.key === kind)?.label ?? '图片生成'
}

function statusPill(status: CanvasNodeStatus = 'idle') {
  const map: Record<CanvasNodeStatus, [string, string]> = {
    idle: ['待运行', 'cx-pill-idle'],
    pending: ['排队中', 'cx-pill-idle'],
    running: ['生成中', 'cx-pill-run'],
    succeeded: ['已完成', 'cx-pill-ok'],
    failed: ['失败', 'cx-pill-err'],
  }
  const [text, cls] = map[status] ?? map.idle
  const ico = status === 'running' ? 'bolt' : status === 'succeeded' ? 'check' : status === 'failed' ? 'alert' : 'bolt'
  return `<span class="cx-pill ${cls}">${icon(ico, 11)}${text}</span>`
}

function promptHtml(d: CanvasNodeData) {
  return `<div class="cx-node cx-prompt-node">
    <div class="cx-head">
      <span class="cx-ico cx-ico-violet">${icon('prompt')}</span>
      <span class="cx-title">${esc(d.label || '提示词')}</span>
      <span class="cx-kind">PROMPT</span>
    </div>
    <div class="cx-body">
      <div class="cx-text ${d.prompt ? '' : 'cx-text-empty'}">${esc(d.prompt || '双击节点，写下你想生成的内容…')}</div>
    </div>
    <div class="cx-foot">
      <span class="cx-foot-hint">双击编辑</span>
      <span class="cx-port-hint">拖出连线 →</span>
    </div>
  </div>`
}

function genHtml(d: CanvasNodeData) {
  const kind = d.kind || 'image'
  const urls = (d.urls || []).slice(0, 1)
  const thumb = urls.length
    ? `<div class="cx-thumb"><img src="${esc(urls[0])}" alt="" /></div>`
    : ''
  const progress =
    d.status === 'running'
      ? `<div class="cx-progress"><div class="cx-progress-bar" style="width:${Math.min(100, Math.max(0, Number(d.progress) || 0))}%"></div></div>`
      : ''
  return `<div class="cx-node cx-gen-node">
    <div class="cx-head">
      <span class="cx-ico cx-ico-${kind}">${icon(kind)}</span>
      <span class="cx-title">${esc(d.label || genLabel(kind))}</span>
      ${statusPill(d.status)}
    </div>
    <div class="cx-body">
      <div class="cx-text ${d.prompt ? '' : 'cx-text-empty'}">${esc(d.prompt || '连接一个提示词节点，或直接运行使用默认提示词')}</div>
      ${progress}
      ${thumb}
    </div>
    <div class="cx-foot">
      <button type="button" class="cx-run" data-action="run">${icon('play', 13)} 运行生成</button>
      <span class="cx-foot-hint">点节点查看属性</span>
    </div>
  </div>`
}

function noteHtml(d: CanvasNodeData) {
  return `<div class="cx-node cx-note-node">
    <div class="cx-note-head">${icon('note', 14)} 便签</div>
    <div class="cx-note-text ${d.note ? '' : 'cx-text-empty'}">${esc(d.note || '写点备注…')}</div>
  </div>`
}

export function nodeHtml(cell: Cell): string {
  const d = (cell.getData<CanvasNodeData>() || { nodeKind: 'prompt' }) as CanvasNodeData
  const inner = d.nodeKind === 'prompt' ? promptHtml(d) : d.nodeKind === 'note' ? noteHtml(d) : genHtml(d)
  // foreignObject 里百分比高度不可靠，用节点实际尺寸固定外层容器
  const { width, height } = (cell as unknown as { getSize(): { width: number; height: number } }).getSize()
  return `<div class="cx-size" style="width:${width}px;height:${height}px">${inner}</div>`
}

const PORT_GROUPS = {
  in: {
    position: 'left' as const,
    attrs: { circle: { r: 5, magnet: true, stroke: '#a1a1aa', strokeWidth: 1.5, fill: '#ffffff', cursor: 'crosshair' } },
  },
  out: {
    position: 'right' as const,
    attrs: { circle: { r: 5, magnet: true, stroke: '#a1a1aa', strokeWidth: 1.5, fill: '#ffffff', cursor: 'crosshair' } },
  },
}

let registered = false

export function registerCanvasNodes() {
  if (registered) return
  registered = true

  Shape.HTML.register({
    shape: 'cx-prompt',
    width: 268,
    height: 150,
    html: nodeHtml,
    effect: ['data'],
    ports: { groups: PORT_GROUPS },
  } as never)

  Shape.HTML.register({
    shape: 'cx-generate',
    width: 270,
    height: 176,
    html: nodeHtml,
    effect: ['data'],
    ports: { groups: PORT_GROUPS },
  } as never)

  Shape.HTML.register({
    shape: 'cx-note',
    width: 220,
    height: 132,
    html: nodeHtml,
    effect: ['data'],
  } as never)
}