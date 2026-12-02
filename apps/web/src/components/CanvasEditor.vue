<template>
  <div class="flex flex-col h-full gap-3">
    <div class="flex items-center gap-2 flex-wrap">
      <input
        v-model="name"
        class="border border-gray-300 rounded-md px-3 py-2 text-sm w-56"
        placeholder="画布名称"
      />
      <button class="px-3 py-2 text-sm rounded-md bg-gray-900 text-white hover:bg-gray-800" @click="addPrompt">
        + 提示词节点
      </button>
      <button class="px-3 py-2 text-sm rounded-md bg-gray-900 text-white hover:bg-gray-800" @click="addGenerate">
        + 生成节点
      </button>
      <button class="px-3 py-2 text-sm rounded-md border border-gray-300 hover:bg-gray-50" @click="save">
        保存
      </button>
      <span v-if="hint" class="text-sm text-gray-500">{{ hint }}</span>
    </div>
    <div ref="container" class="flex-1 min-h-[480px] border border-gray-200 rounded-lg bg-white"></div>
  </div>
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { Graph } from '@antv/x6'
import { canvasApi } from '@/api/canvas'
import { generationApi } from '@/api/generation'
import type { CanvasOut } from '@/types/canvas'

const props = defineProps<{ canvasId?: number }>()
const container = ref<HTMLDivElement>()
const name = ref('未命名画布')
const hint = ref('')
let graph: Graph | null = null

const NODE_STYLE = {
  width: 200,
  height: 100,
  attrs: {
    body: {
      fill: '#ffffff',
      stroke: '#d1d5db',
      strokeWidth: 1,
      rx: 8,
      ry: 8,
    },
    label: { fill: '#1f2937', fontSize: 13, fontWeight: 500 },
  },
  ports: {
    groups: {
      in: { position: 'left', attrs: { circle: { r: 5, magnet: true, stroke: '#9ca3af' } } },
      out: { position: 'right', attrs: { circle: { r: 5, magnet: true, stroke: '#9ca3af' } } },
    },
  },
}

function addPrompt() {
  graph?.addNode({
    ...NODE_STYLE,
    shape: 'rect',
    position: { x: 80, y: 80 },
    label: '提示词',
    data: { nodeKind: 'prompt', prompt: '描述你想生成的内容' },
    ports: { items: [{ group: 'out' }] },
  })
}

function addGenerate() {
  graph?.addNode({
    ...NODE_STYLE,
    shape: 'rect',
    position: { x: 380, y: 80 },
    label: '生成（image）',
    data: { nodeKind: 'generate', kind: 'image', status: 'idle' },
    ports: { items: [{ group: 'in' }, { group: 'out' }] },
  })
}

function bindEvents() {
  graph?.on('node:click', async ({ node }) => {
    const data = node.getData<{ nodeKind?: string; prompt?: string; kind?: string; taskId?: string }>()
    if (data?.nodeKind !== 'generate') return

    const connected = graph?.getEdges().filter((e) => e.getTargetCellId() === node.id) ?? []
    const promptNode = connected.map((e) => graph?.getCellById(e.getSourceCellId())).find((c) => c?.getData()?.nodeKind === 'prompt')
    const prompt = promptNode?.getData()?.prompt || 'a beautiful landscape'

    try {
      hint.value = '提交生成任务...'
      const task = await generationApi.create({ kind: (data.kind as 'image' | 'video') || 'image', prompt })
      node.setData({ ...data, taskId: task.task_id, status: 'running' })
      hint.value = `任务 ${task.task_id} 已提交`
      streamTask(task.task_id, node.id)
    } catch {
      hint.value = '提交失败，请检查余额与登录状态'
    }
  })

  graph?.on('node:dblclick', ({ node }) => {
    const data = node.getData<{ nodeKind?: string; prompt?: string }>()
    if (data?.nodeKind !== 'prompt') return
    const next = window.prompt('编辑提示词', data.prompt || '')
    if (next !== null) {
      node.setData({ ...data, prompt: next })
      ;(node as unknown as { setLabelAt: (i: number, label: unknown) => void }).setLabelAt(0, {
        attrs: { text: { text: next.slice(0, 20) } },
      })
    }
  })
}

function streamTask(taskId: string, nodeId: string) {
  const url = generationApi.streamUrl(taskId)
  const es = new EventSource(url, { withCredentials: false })
  es.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data)
      const node = graph?.getCellById(nodeId)
      if (node) {
        node.setData({ ...node.getData(), status: data.status, progress: Number(data.progress) })
        ;(node as unknown as { setLabelAt: (i: number, label: unknown) => void }).setLabelAt(0, {
          attrs: { text: { text: `${data.status} ${data.progress}%` } },
        })
      }
      if (data.status === 'succeeded' || data.status === 'failed') es.close()
    } catch {
      es.close()
    }
  }
  es.onerror = () => es.close()
}

async function save() {
  if (!graph) return
  const data = {
    name: name.value,
    graph: graph.toJSON(),
    thumbnail: null,
  }
  try {
    if (props.canvasId) {
      await canvasApi.save(props.canvasId, data)
      hint.value = '已保存'
    } else {
      const created = await canvasApi.create(data)
      hint.value = `已创建画布 #${created.id}`
    }
  } catch {
    hint.value = '保存失败，请检查登录状态'
  }
}

onMounted(async () => {
  if (!container.value) return
  graph = new Graph({
    container: container.value,
    grid: { visible: true, size: 20, args: { color: '#f3f4f6', thickness: 1 } },
    panning: true,
    mousewheel: { enabled: true, modifiers: ['ctrl', 'meta'] },
    connecting: {
      router: 'manhattan',
      connector: { name: 'rounded' },
      connectionPoint: 'anchor',
      allowBlank: false,
      createEdge: () => graph!.createEdge({ shape: 'edge', attrs: { line: { stroke: '#9ca3af', strokeWidth: 2 } } }),
    },
  })
  bindEvents()

  if (props.canvasId) {
    try {
      const canvas: CanvasOut = await canvasApi.get(props.canvasId)
      name.value = canvas.name
      if (canvas.graph?.cells?.length) {
        graph.fromJSON(canvas.graph as Parameters<Graph['fromJSON']>[0])
      }
    } catch {
      hint.value = '画布加载失败'
    }
  }
})

onBeforeUnmount(() => {
  graph?.dispose()
  graph = null
})
</script>
