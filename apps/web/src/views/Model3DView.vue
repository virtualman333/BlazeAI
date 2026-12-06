<template>
  <div class="flex flex-col gap-5">
    <div class="flex items-end justify-between gap-4">
      <div>
        <h1 class="text-[22px] font-semibold tracking-tight text-gray-900">AI 生 3D</h1>
        <p class="mt-1 text-[13px] text-gray-500">文生 3D / 图生 3D · 生成后可在此直接旋转预览并下载模型</p>
      </div>
      <div class="h-9 flex items-center gap-1.5 px-3 rounded-lg border border-gray-200/80 bg-white shadow-panel">
        <span class="text-[11px] text-gray-500">积分</span>
        <span class="text-[12.5px] font-mono font-medium text-gray-900 tabular-nums">{{ balance }}</span>
      </div>
    </div>

    <div class="grid grid-cols-1 lg:grid-cols-[minmax(320px,380px)_1fr] gap-5 items-start">
      <div class="surface p-5 flex flex-col gap-4">
        <div>
          <label class="block text-[11.5px] font-medium text-gray-500 mb-2">描述你要生成的 3D 模型</label>
          <textarea
            v-model="prompt"
            rows="5"
            placeholder="例如：一只橘猫拟人手办，坐姿，玩具质感，柔和棚拍灯光"
            class="w-full rounded-lg border border-gray-200 px-3 py-2.5 text-[13px] leading-relaxed text-gray-900 placeholder:text-gray-400 outline-none focus:border-gray-900 focus:ring-4 focus:ring-gray-900/[0.06] resize-none"
          />
        </div>

        <label class="block">
          <span class="block text-[11.5px] font-medium text-gray-500 mb-2">参考图 URL（可选）</span>
          <input
            v-model="imageUrl"
            class="w-full h-9 rounded-lg border border-gray-200 px-3 text-[12px] text-gray-900 placeholder:text-gray-400 outline-none focus:border-gray-900"
            placeholder="https://...  留空则为纯文生 3D"
          />
        </label>

        <label class="block">
          <span class="block text-[11.5px] font-medium text-gray-500 mb-2">生成模型</span>
          <select
            v-model="selectedModel"
            class="w-full h-9 rounded-lg border border-gray-200 bg-white px-2.5 text-[12px] text-gray-800 outline-none focus:border-gray-900"
          >
            <option v-for="m in models3d" :key="m.id" :value="m.id">{{ m.label }} · {{ m.credits ?? '—' }} 积分</option>
            <option v-if="!models3d.length" value="">暂无 3D 模型，请联系管理员上架</option>
          </select>
        </label>

        <button
          class="h-11 w-full rounded-lg bg-gray-900 text-white text-[12.5px] font-medium hover:bg-gray-800 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
          :disabled="loading || !prompt.trim() || !models3d.length"
          @click="submitModel"
        >
          {{ loading ? '提交中…' : '生成 3D 模型' }}
        </button>
        <p v-if="error" class="text-[11.5px] text-red-600">{{ error }}</p>

        <div v-if="recentTasks.length" class="pt-4 border-t border-gray-100">
          <p class="text-[11px] font-medium text-gray-500 mb-2">最近任务</p>
          <div class="space-y-1.5">
            <button
              v-for="t in recentTasks"
              :key="t.task_id"
              class="w-full text-left rounded-lg border border-gray-200 px-2.5 py-2 hover:border-gray-400"
              @click="selectTask(t)"
            >
              <div class="flex items-center gap-2 text-[11.5px]">
                <span class="truncate flex-1 text-gray-700">{{ taskLabel(t) }}</span>
                <span class="text-[10px]" :class="statusTone(t.status)">{{ statusText(t.status) }}</span>
              </div>
              <div v-if="t.status === 'running'" class="mt-1.5 h-1 rounded-full bg-gray-100 overflow-hidden">
                <div class="h-full bg-gray-900" :style="{ width: `${t.progress}%` }"></div>
              </div>
            </button>
          </div>
        </div>
      </div>

      <div class="flex flex-col gap-4 min-w-0">
        <section class="surface overflow-hidden">
          <header class="px-4 h-11 flex items-center justify-between border-b border-gray-100">
            <span class="text-[12.5px] font-medium text-gray-900 truncate">
              {{ selectedAsset?.name || '模型预览' }}
            </span>
            <a
              v-if="selectedAsset"
              :href="selectedAsset.url"
              target="_blank"
              rel="noopener"
              class="text-[11px] text-gray-500 hover:text-gray-900 border border-gray-200 rounded-md px-2 py-1"
            >
              下载 GLB
            </a>
          </header>
          <div class="h-[420px]">
            <SceneViewer :objects="previewObjects" />
          </div>
        </section>

        <section v-if="assets3d.length" class="surface overflow-hidden">
          <header class="px-4 h-11 flex items-center justify-between border-b border-gray-100">
            <span class="text-[12.5px] font-medium text-gray-900">我的 3D 资产</span>
            <span class="text-[11px] text-gray-400">{{ assets3d.length }} 个</span>
          </header>
          <div class="p-3 grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-2">
            <button
              v-for="a in assets3d"
              :key="a.id"
              class="rounded-lg border p-2 text-left transition-colors"
              :class="selectedId === a.id ? 'border-gray-900 bg-gray-50' : 'border-gray-200 hover:border-gray-400'"
              @click="selectedId = a.id"
            >
              <div class="aspect-square rounded-md bg-ink-900/5 grid place-items-center text-gray-400">
                <svg viewBox="0 0 24 24" class="w-7 h-7" fill="none">
                  <path d="m12 3 8 4.5v9L12 21l-8-4.5v-9L12 3Z" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round" />
                  <path d="m4 7.5 8 4.5 8-4.5M12 12v9" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round" />
                </svg>
              </div>
              <p class="mt-1.5 text-[11px] text-gray-700 truncate">{{ a.name }}</p>
            </button>
          </div>
        </section>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import SceneViewer from '@/components/SceneViewer.vue'
import { useGeneration } from '@/composables/useGeneration'
import type { GenerationTask } from '@/types/api'
import type { SceneObject } from '@/types/agent'

const { models, assets, tasks, balance, loading, error, submit, streamTask, refresh } = useGeneration()

const prompt = ref('')
const imageUrl = ref('')
const selectedModel = ref('')
const selectedId = ref<number | null>(null)

const models3d = computed(() => models.value.filter((m) => m.kind === 'image3d'))
const assets3d = computed(() => assets.value.filter((a) => a.kind === 'image3d'))
const recentTasks = computed(() => tasks.value.filter((t) => t.kind === 'image3d').slice(0, 8))
const selectedAsset = computed(() => assets3d.value.find((a) => a.id === selectedId.value) ?? assets3d.value[0] ?? null)

const previewObjects = computed<SceneObject[]>(() => {
  const a = selectedAsset.value
  if (!a) return []
  return [{
    id: String(a.id),
    name: a.name,
    description: '',
    source: 'generated',
    asset_id: a.id,
    url: a.url,
    position: [0, 0.5, 0],
    rotation: [0, 0, 0],
    scale: [1, 1, 1],
  }]
})

watch(models3d, (list) => {
  if (!selectedModel.value && list.length) selectedModel.value = list[0].id
}, { immediate: true })

watch(assets3d, (list) => {
  if (!selectedId.value && list.length) selectedId.value = list[0].id
}, { immediate: true })

function taskLabel(t: GenerationTask) {
  const p = (t.result as { assets?: { meta?: { prompt?: string } }[] } | null)?.assets?.[0]?.meta?.prompt
  return p || prompt.value.slice(0, 40) || '3D 生成任务'
}
function statusText(s: string) {
  return { pending: '排队中', running: '生成中', succeeded: '已完成', failed: '失败' }[s] ?? s
}
function statusTone(s: string) {
  if (s === 'succeeded') return 'text-emerald-600'
  if (s === 'failed') return 'text-red-600'
  if (s === 'running') return 'text-sky-600'
  return 'text-gray-400'
}
function selectTask(t: GenerationTask) {
  const a = assets3d.value.find((x) => x.task_id === t.task_id)
  if (a) selectedId.value = a.id
}

async function submitModel() {
  const res = await submit({
    kind: 'image3d',
    prompt: prompt.value.trim(),
    model: selectedModel.value || undefined,
    params: imageUrl.value.trim() ? { image_urls: [imageUrl.value.trim()] } : {},
  }, () => { void refresh() })
  if (res) {
    streamTask(res.task_id, () => { void refresh() })
    prompt.value = ''
  }
}

onMounted(() => { void refresh() })
</script>
