<template>
  <div>
    <!-- 工具栏 -->
    <div class="flex flex-wrap items-center gap-2 mb-4">
      <input
        v-model="keyword"
        placeholder="搜索资产名称"
        class="border border-gray-200 rounded-md px-3 py-1.5 text-sm w-52 focus:outline-none focus:ring-2 focus:ring-gray-900"
        @keyup.enter="resetAndLoad"
      />
      <select v-model="kindFilter" class="border border-gray-200 rounded-md px-2.5 py-1.5 text-sm bg-white" @change="resetAndLoad">
        <option value="">全部类型</option>
        <option value="image">图片</option>
        <option value="video">视频</option>
        <option value="image3d">3D 模型</option>
        <option value="agent">文本</option>
        <option value="world">世界</option>
      </select>
      <select v-model="scope" class="border border-gray-200 rounded-md px-2.5 py-1.5 text-sm bg-white" @change="resetAndLoad">
        <option value="all">全部资产</option>
        <option value="public">公共资产库</option>
        <option value="private">私有资产</option>
      </select>
      <button class="px-3 py-1.5 text-sm rounded-md border border-gray-200 text-gray-600 hover:bg-gray-50" @click="resetAndLoad">
        查询
      </button>

      <div class="ml-auto flex items-center gap-2">
        <template v-if="selected.length">
          <span class="text-xs text-gray-500">已选 {{ selected.length }} 项</span>
          <button
            class="px-3 py-1.5 text-sm rounded-md border border-gray-200 text-gray-700 hover:bg-gray-50"
            @click="batchPublic(true)"
          >
            加入公共库
          </button>
          <button
            class="px-3 py-1.5 text-sm rounded-md border border-gray-200 text-gray-700 hover:bg-gray-50"
            @click="batchPublic(false)"
          >
            移出公共库
          </button>
        </template>
        <span class="text-xs text-gray-400">共 {{ total }} 项</span>
      </div>
    </div>

    <p v-if="error" class="mb-3 text-sm text-red-600">{{ error }}</p>
    <p v-if="notice" class="mb-3 text-sm text-green-600">{{ notice }}</p>

    <!-- 资产网格 -->
    <div class="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-4 gap-3">
      <div
        v-for="a in assets"
        :key="a.id"
        class="bg-white border rounded-lg overflow-hidden group"
        :class="selected.includes(a.id) ? 'border-gray-900 ring-1 ring-gray-900' : 'border-gray-200'"
      >
        <div class="relative aspect-square bg-gray-100 flex items-center justify-center overflow-hidden">
          <img v-if="isImage(a)" :src="a.url" :alt="a.name" class="w-full h-full object-cover" />
          <video v-else-if="isVideo(a)" :src="a.url" class="w-full h-full object-cover" muted />
          <div v-else class="text-center px-3">
            <div class="text-2xl text-gray-300">◈</div>
            <p class="mt-1 text-xs text-gray-400">{{ a.mime_type || a.kind }}</p>
          </div>

          <label class="absolute top-2 left-2 flex items-center">
            <input
              type="checkbox"
              :checked="selected.includes(a.id)"
              class="h-4 w-4 rounded border-gray-300 bg-white"
              @change="toggleSelect(a.id)"
            />
          </label>
          <span
            class="absolute top-2 right-2 text-[10px] px-1.5 py-0.5 rounded"
            :class="a.is_public ? 'bg-gray-900 text-white' : 'bg-white/90 text-gray-500'"
          >
            {{ a.is_public ? '公共' : '私有' }}
          </span>
          <button
            class="absolute inset-x-0 bottom-0 py-2 bg-gray-900/80 text-white text-xs opacity-0 group-hover:opacity-100 transition-opacity"
            @click="preview(a)"
          >
            预览
          </button>
        </div>

        <div class="p-3">
          <div class="flex items-center justify-between gap-2">
            <p class="text-sm text-gray-800 truncate" :title="a.name">{{ a.name }}</p>
            <span class="text-[10px] px-1.5 py-0.5 rounded bg-gray-100 text-gray-500 shrink-0">{{ a.kind }}</span>
          </div>
          <p class="mt-1 text-[11px] text-gray-400 truncate">用户 #{{ a.user_id }} · {{ formatTime(a.created_at) }}</p>
          <div v-if="a.tags.length" class="mt-1.5 flex flex-wrap gap-1">
            <span v-for="t in a.tags" :key="t" class="text-[10px] px-1.5 py-0.5 rounded bg-gray-100 text-gray-500">{{ t }}</span>
          </div>
          <div class="mt-2.5 flex items-center justify-between text-xs">
            <button class="text-gray-600 hover:text-gray-900" @click="togglePublic(a)">
              {{ a.is_public ? '移出公共库' : '加入公共库' }}
            </button>
            <div class="flex items-center gap-3">
              <button class="text-gray-600 hover:text-gray-900" @click="rename(a)">重命名</button>
              <button class="text-red-600 hover:text-red-700" @click="remove(a)">删除</button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div v-if="!assets.length" class="py-16 text-center text-sm text-gray-400 bg-white border border-gray-200/80 rounded-xl shadow-panel">
      暂无资产
    </div>

    <!-- 分页 -->
    <div v-if="total > pageSize" class="mt-4 flex items-center justify-end gap-2 text-sm">
      <button
        class="px-3 py-1.5 rounded-md border border-gray-200 text-gray-600 hover:bg-gray-50 disabled:opacity-40"
        :disabled="page <= 1"
        @click="changePage(page - 1)"
      >
        上一页
      </button>
      <span class="text-gray-500">{{ page }} / {{ totalPages }}</span>
      <button
        class="px-3 py-1.5 rounded-md border border-gray-200 text-gray-600 hover:bg-gray-50 disabled:opacity-40"
        :disabled="page >= totalPages"
        @click="changePage(page + 1)"
      >
        下一页
      </button>
    </div>

    <!-- 预览弹窗 -->
    <div v-if="current" class="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
      <div class="bg-white rounded-xl w-full max-w-3xl max-h-[90vh] overflow-y-auto p-5">
        <div class="flex items-center justify-between mb-3">
          <div>
            <h2 class="text-sm font-semibold text-gray-900">{{ current.name }}</h2>
            <p class="text-xs text-gray-400">{{ current.kind }} · 用户 #{{ current.user_id }} · {{ current.url }}</p>
          </div>
          <button class="text-gray-400 hover:text-gray-700" @click="current = null">✕</button>
        </div>

        <div class="bg-gray-50 rounded-lg overflow-hidden">
          <img v-if="isImage(current)" :src="current.url" :alt="current.name" class="w-full max-h-[60vh] object-contain" />
          <video v-else-if="isVideo(current)" :src="current.url" controls class="w-full max-h-[60vh]" />
          <div v-else-if="is3D(current)" class="h-[55vh]">
            <SceneViewer :objects="sceneObjects" />
          </div>
          <div v-else class="p-8 text-center text-sm text-gray-500">
            该类型不支持预览，
            <a :href="current.url" target="_blank" rel="noreferrer" class="text-gray-900 underline">直接打开链接</a>
          </div>
        </div>

        <div class="mt-4">
          <label class="block text-xs font-medium text-gray-500 mb-1">标签（逗号分隔）</label>
          <div class="flex items-center gap-2">
            <input v-model="tagsInput" class="flex-1 border border-gray-300 rounded-md px-3 py-1.5 text-sm" placeholder="角色, 建筑, 可复用" />
            <button class="px-3 py-1.5 text-sm rounded-md bg-gray-900 text-white hover:bg-gray-800" @click="saveTags">
              保存标签
            </button>
          </div>
        </div>

        <div v-if="current.meta && Object.keys(current.meta).length" class="mt-4">
          <div class="text-xs font-medium text-gray-500 mb-1">元数据</div>
          <pre class="bg-gray-50 rounded-md p-3 text-[11px] text-gray-600 overflow-x-auto">{{ JSON.stringify(current.meta, null, 2) }}</pre>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import SceneViewer from '@/components/SceneViewer.vue'
import { adminApi } from '@/api/admin'
import type { AssetOut } from '@/types/asset'
import type { SceneObject } from '@/types/agent'

const assets = ref<AssetOut[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(24)
const keyword = ref('')
const kindFilter = ref('')
const scope = ref<'all' | 'public' | 'private'>('all')
const selected = ref<number[]>([])
const error = ref('')
const notice = ref('')

const current = ref<AssetOut | null>(null)
const tagsInput = ref('')

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / pageSize.value)))

const sceneObjects = computed<SceneObject[]>(() =>
  current.value
    ? [
        {
          id: String(current.value.id),
          name: current.value.name,
          description: '',
          source: 'asset',
          asset_id: current.value.id,
          url: current.value.url,
          position: [0, 0, 0],
          rotation: [0, 0, 0],
          scale: [1, 1, 1],
        },
      ]
    : [],
)

function isImage(a: AssetOut) {
  return a.mime_type?.startsWith('image/') ?? a.kind === 'image'
}

function isVideo(a: AssetOut) {
  return a.mime_type?.startsWith('video/') ?? a.kind === 'video'
}

function is3D(a: AssetOut) {
  return a.kind === 'image3d' || !!a.mime_type?.includes('gltf') || !!a.url.endsWith('.glb')
}

function formatTime(value: string) {
  return new Date(value).toLocaleString('zh-CN', { hour12: false })
}

async function load() {
  error.value = ''
  try {
    const res = await adminApi.assets({
      keyword: keyword.value || undefined,
      kind: kindFilter.value || undefined,
      scope: scope.value,
      page: page.value,
      page_size: pageSize.value,
    })
    assets.value = res.items
    total.value = res.total
    selected.value = []
  } catch (e) {
    error.value = e instanceof Error ? e.message : '加载失败'
  }
}

function resetAndLoad() {
  page.value = 1
  void load()
}

function changePage(next: number) {
  page.value = next
  void load()
}

function toggleSelect(id: number) {
  selected.value = selected.value.includes(id)
    ? selected.value.filter((x) => x !== id)
    : [...selected.value, id]
}

async function togglePublic(a: AssetOut) {
  error.value = ''
  try {
    const updated = await adminApi.patchAsset(a.id, { is_public: !a.is_public })
    a.is_public = updated.is_public
    notice.value = `${a.name} 已${updated.is_public ? '加入' : '移出'}公共资产库`
  } catch (e) {
    error.value = e instanceof Error ? e.message : '操作失败'
  }
}

async function batchPublic(isPublic: boolean) {
  error.value = ''
  try {
    const res = await adminApi.batchPublic(selected.value, isPublic)
    notice.value = `已更新 ${res.updated} 项资产`
    await load()
  } catch (e) {
    error.value = e instanceof Error ? e.message : '批量操作失败'
  }
}

async function rename(a: AssetOut) {
  const name = window.prompt('新的资产名称', a.name)
  if (!name || name === a.name) return
  error.value = ''
  try {
    const updated = await adminApi.patchAsset(a.id, { name })
    a.name = updated.name
  } catch (e) {
    error.value = e instanceof Error ? e.message : '重命名失败'
  }
}

async function remove(a: AssetOut) {
  if (!window.confirm(`确认删除资产「${a.name}」？该操作不可恢复。`)) return
  error.value = ''
  try {
    await adminApi.deleteAsset(a.id)
    notice.value = `已删除 ${a.name}`
    await load()
  } catch (e) {
    error.value = e instanceof Error ? e.message : '删除失败'
  }
}

function preview(a: AssetOut) {
  current.value = a
  tagsInput.value = (a.tags ?? []).join(', ')
}

async function saveTags() {
  if (!current.value) return
  error.value = ''
  try {
    const tags = tagsInput.value
      .split(',')
      .map((t) => t.trim())
      .filter(Boolean)
    const updated = await adminApi.patchAsset(current.value.id, { tags })
    current.value.tags = updated.tags
    const target = assets.value.find((x) => x.id === updated.id)
    if (target) target.tags = updated.tags
    notice.value = '标签已保存'
  } catch (e) {
    error.value = e instanceof Error ? e.message : '保存标签失败'
  }
}

onMounted(load)
</script>
