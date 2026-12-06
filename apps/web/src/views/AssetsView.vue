<template>
  <div class="flex flex-col gap-5">
    <div class="flex items-end justify-between gap-4">
      <div>
        <h1 class="text-[22px] font-semibold tracking-tight text-gray-900">资产库</h1>
        <p class="mt-1 text-[13px] text-gray-500">管理所有生成的图片、视频、3D 模型与场景；设为公开即可被 Agents 复用</p>
      </div>
      <button class="h-9 px-3 rounded-lg border border-gray-200 bg-white text-[12px] text-gray-600 hover:border-gray-900 hover:text-gray-900" @click="load">
        刷新
      </button>
    </div>

    <div class="surface px-4 py-3 flex flex-wrap items-center gap-2">
      <button
        v-for="k in kinds"
        :key="k.key"
        class="h-8 px-3 rounded-lg text-[12px] border"
        :class="kind === k.key ? 'border-gray-900 bg-gray-900 text-white' : 'border-gray-200 text-gray-600 hover:border-gray-400'"
        @click="kind = k.key"
      >
        {{ k.label }}
      </button>
      <span class="w-px h-5 bg-gray-200 mx-1"></span>
      <button
        v-for="s in scopes"
        :key="s.key"
        class="h-8 px-3 rounded-lg text-[12px] border"
        :class="scope === s.key ? 'border-gray-900 bg-gray-900 text-white' : 'border-gray-200 text-gray-600 hover:border-gray-400'"
        @click="scope = s.key"
      >
        {{ s.label }}
      </button>
      <input
        v-model="keyword"
        class="ml-auto h-8 w-52 rounded-lg border border-gray-200 px-3 text-[12px] outline-none focus:border-gray-900"
        placeholder="搜索资产名称"
        @keyup.enter="load"
      />
    </div>

    <div v-if="selected.length" class="surface px-4 py-2.5 flex flex-wrap items-center gap-2">
      <span class="text-[12px] text-gray-600">已选 {{ selected.length }} 项</span>
      <button class="h-8 px-3 rounded-lg border border-gray-200 text-[11.5px] text-gray-600 hover:border-gray-900" @click="batch('public')">批量公开</button>
      <button class="h-8 px-3 rounded-lg border border-gray-200 text-[11.5px] text-gray-600 hover:border-gray-900" @click="batch('private')">批量转私有</button>
      <button class="h-8 px-3 rounded-lg border border-red-200 text-[11.5px] text-red-600 hover:border-red-500" @click="batch('delete')">批量删除</button>
      <button class="ml-auto text-[11.5px] text-gray-400 hover:text-gray-900" @click="selected = []">取消选择</button>
    </div>

    <p v-if="notice" class="text-[11.5px] text-emerald-600">{{ notice }}</p>
    <p v-if="error" class="text-[11.5px] text-red-600">{{ error }}</p>

    <div v-if="assets.length" class="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3">
      <div v-for="a in assets" :key="a.id" class="surface overflow-hidden flex flex-col relative">
        <input type="checkbox" class="absolute top-2 right-2 z-10 w-4 h-4 accent-gray-900"
          :checked="selected.includes(a.id)" @change="toggleSelect(a.id)" />
        <a class="aspect-[4/3] bg-gray-100 grid place-items-center overflow-hidden" :href="previewUrl(a)" target="_blank" rel="noopener">
          <img v-if="isImage(a)" :src="previewUrl(a)" :alt="a.name" class="w-full h-full object-cover" loading="lazy" />
          <video v-else-if="isVideo(a)" :src="previewUrl(a)" muted class="w-full h-full object-cover" />
          <svg v-else viewBox="0 0 24 24" class="w-9 h-9 text-gray-400" fill="none">
            <path d="m12 3 8 4.5v9L12 21l-8-4.5v-9L12 3Z" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round" />
            <path d="m4 7.5 8 4.5 8-4.5M12 12v9" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round" />
          </svg>
        </a>
        <div class="p-3 flex flex-col gap-2">
          <input
            v-if="editingId === a.id"
            v-model="editName"
            class="h-8 rounded-md border border-gray-300 px-2 text-[12px] outline-none focus:border-gray-900"
            @keyup.enter="rename(a)"
          />
          <p v-else class="text-[12.5px] font-medium text-gray-800 truncate" :title="a.name">{{ a.name }}</p>
          <div class="flex items-center gap-1.5 text-[10px] text-gray-400">
            <span class="px-1.5 py-0.5 rounded bg-gray-100 text-gray-500">{{ kindLabel(a.kind) }}</span>
            <span v-if="a.is_public" class="px-1.5 py-0.5 rounded bg-emerald-50 text-emerald-600">公开</span>
            <span class="ml-auto">{{ date(a.created_at) }}</span>
          </div>
          <div class="flex items-center gap-1.5 pt-1">
            <button class="text-[10.5px] px-2 py-1 rounded border border-gray-200 hover:border-gray-900" @click="togglePublic(a)">
              {{ a.is_public ? '转私有' : '设公开' }}
            </button>
            <button class="text-[10.5px] px-2 py-1 rounded border border-gray-200 hover:border-gray-900" @click="startRename(a)">
              改名
            </button>
            <button class="text-[10.5px] px-2 py-1 rounded border border-gray-200 text-red-500 hover:border-red-400" @click="remove(a)">
              删除
            </button>
          </div>
        </div>
      </div>
    </div>

    <div v-else class="surface py-16 text-center">
      <p class="text-[13px] text-gray-500">暂无资产</p>
      <p class="mt-1 text-[11.5px] text-gray-400">去「创作中心」生成内容后，作品会出现在这里</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { assetApi } from '@/api/assets'
import { assetUrl } from '@/api/world'
import type { AssetOut } from '@/types/asset'

const assets = ref<AssetOut[]>([])
const kind = ref('')
const scope = ref<'mine' | 'public'>('mine')
const keyword = ref('')
const loading = ref(false)
const error = ref('')
const editingId = ref<number | null>(null)
const editName = ref('')
const selected = ref<number[]>([])
const notice = ref('')

const kinds = [
  { key: '', label: '全部' },
  { key: 'image', label: '图片' },
  { key: 'video', label: '视频' },
  { key: 'image3d', label: '3D 模型' },
  { key: 'world', label: '场景' },
]
const scopes = [
  { key: 'mine', label: '我的' },
  { key: 'public', label: '公共库' },
] as const

function kindLabel(k: string) {
  return { image: '图片', video: '视频', image3d: '3D', world: '场景' }[k] ?? k
}
function isImage(a: AssetOut) {
  return (a.mime_type || '').startsWith('image/')
}
function isVideo(a: AssetOut) {
  return (a.mime_type || '').startsWith('video/')
}
function previewUrl(a: AssetOut) {
  return assetUrl(a.url)
}
function date(s: string) {
  return new Date(s).toLocaleDateString('zh-CN')
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    assets.value = await assetApi.list({
      kind: kind.value || undefined,
      scope: scope.value,
      keyword: keyword.value || undefined,
    })
  } catch (e) {
    error.value = e instanceof Error ? e.message : '加载失败'
  } finally {
    loading.value = false
  }
}

async function togglePublic(a: AssetOut) {
  try {
    await assetApi.update(a.id, { is_public: !a.is_public })
    await load()
  } catch (e) {
    error.value = e instanceof Error ? e.message : '更新失败'
  }
}
function startRename(a: AssetOut) {
  editingId.value = a.id
  editName.value = a.name
}
async function rename(a: AssetOut) {
  if (!editName.value.trim()) return
  try {
    await assetApi.update(a.id, { name: editName.value.trim() })
    editingId.value = null
    await load()
  } catch (e) {
    error.value = e instanceof Error ? e.message : '重命名失败'
  }
}
async function remove(a: AssetOut) {
  if (!window.confirm('确定删除这个资产？该操作不可撤销。')) return
  try {
    await assetApi.remove(a.id)
    await load()
  } catch (e) {
    error.value = e instanceof Error ? e.message : '删除失败'
  }
}

function toggleSelect(id: number) {
  selected.value = selected.value.includes(id)
    ? selected.value.filter((x) => x !== id)
    : [...selected.value, id]
}

async function batch(action: 'public' | 'private' | 'delete') {
  if (action === 'delete' && !window.confirm('确定删除选中的资产？该操作不可撤销。')) return
  try {
    const result = await assetApi.batch(selected.value, action)
    selected.value = []
    notify(action === 'delete' ? '已删除 ' + result.affected + ' 项' : '已更新 ' + result.affected + ' 项')
    await load()
  } catch (e) {
    error.value = e instanceof Error ? e.message : '批量操作失败'
  }
}

function notify(text: string) {
  notice.value = text
  setTimeout(() => { notice.value = '' }, 3000)
}

watch([kind, scope], () => { void load(); selected.value = [] })
onMounted(() => { void load() })
</script>
