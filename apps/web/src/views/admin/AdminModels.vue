<template>
  <div>
    <!-- 工具栏 -->
    <div class="flex flex-wrap items-center gap-2 mb-4">
      <input
        v-model="keyword"
        placeholder="搜索模型标识 / 名称"
        class="border border-gray-200 rounded-md px-3 py-1.5 text-sm w-56 focus:outline-none focus:ring-2 focus:ring-gray-900"
        @keyup.enter="load"
      />
      <select v-model="kindFilter" class="border border-gray-200 rounded-md px-2.5 py-1.5 text-sm bg-white" @change="load">
        <option value="">全部类型</option>
        <option v-for="k in KINDS" :key="k.value" :value="k.value">{{ k.label }}</option>
      </select>
      <select v-model="statusFilter" class="border border-gray-200 rounded-md px-2.5 py-1.5 text-sm bg-white" @change="load">
        <option value="">全部状态</option>
        <option value="published">已上架</option>
        <option value="draft">未上架</option>
      </select>
      <button class="px-3 py-1.5 text-sm rounded-md border border-gray-200 text-gray-600 hover:bg-gray-50" @click="load">
        查询
      </button>
      <div class="ml-auto flex items-center gap-2">
        <button
          class="px-3 py-1.5 text-sm rounded-md border border-gray-200 text-gray-700 hover:bg-gray-50"
          @click="openDiscover"
        >
          从上游同步
        </button>
        <button class="px-3 py-1.5 text-sm rounded-md bg-gray-900 text-white hover:bg-gray-800" @click="openCreate">
          新建模型
        </button>
      </div>
    </div>

    <p v-if="error" class="mb-3 text-sm text-red-600">{{ error }}</p>
    <p v-if="notice" class="mb-3 text-sm text-green-600">{{ notice }}</p>

    <!-- 模型列表 -->
    <div class="bg-white border border-gray-200/80 rounded-xl shadow-panel overflow-hidden">
      <div class="overflow-x-auto">
        <table class="w-full text-sm">
          <thead>
            <tr class="text-left text-xs text-gray-400 border-b border-gray-100 bg-gray-50/60">
              <th class="px-4 py-2.5 font-normal">模型</th>
              <th class="px-4 py-2.5 font-normal">类型</th>
              <th class="px-4 py-2.5 font-normal">上游</th>
              <th class="px-4 py-2.5 font-normal">可用性</th>
              <th class="px-4 py-2.5 font-normal">价格</th>
              <th class="px-4 py-2.5 font-normal">排序</th>
              <th class="px-4 py-2.5 font-normal">上架</th>
              <th class="px-4 py-2.5 font-normal text-right">操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="m in models" :key="m.id" class="border-b border-gray-50 hover:bg-gray-50/50">
              <td class="px-4 py-3">
                <div class="font-medium text-gray-900">{{ m.display_name }}</div>
                <div class="text-xs text-gray-400">{{ m.model_key }}</div>
                <div v-if="m.description" class="mt-0.5 text-xs text-gray-500 line-clamp-1">{{ m.description }}</div>
                <div v-if="m.tags.length" class="mt-1 flex flex-wrap gap-1">
                  <span v-for="t in m.tags" :key="t" class="text-[10px] px-1.5 py-0.5 rounded bg-gray-100 text-gray-500">
                    {{ t }}
                  </span>
                </div>
              </td>
              <td class="px-4 py-3 text-gray-600">{{ kindLabel(m.kind) }}</td>
              <td class="px-4 py-3 text-gray-600">
                <div>{{ m.upstream_name || m.provider_type }}</div>
                <div v-if="m.upstream_name" class="text-xs text-gray-400">{{ m.provider_type }}</div>
              </td>
              <td class="px-4 py-3">
                <span
                  class="text-xs px-1.5 py-0.5 rounded"
                  :class="available(m) ? 'bg-green-50 text-green-600' : 'bg-amber-50 text-amber-700'"
                >
                  {{ available(m) ? '可调用' : '上游未就绪' }}
                </span>
              </td>
              <td class="px-4 py-3 text-gray-700">{{ m.credits_per_call }} 积分</td>
              <td class="px-4 py-3 text-gray-500">{{ m.sort_order }}</td>
              <td class="px-4 py-3">
                <button
                  class="relative inline-flex h-5 w-9 items-center rounded-full transition-colors"
                  :class="m.published ? 'bg-gray-900' : 'bg-gray-200'"
                  :title="m.published ? '点击下架' : '点击上架'"
                  @click="togglePublish(m)"
                >
                  <span
                    class="inline-block h-4 w-4 transform rounded-full bg-white transition-transform"
                    :class="m.published ? 'translate-x-4' : 'translate-x-1'"
                  />
                </button>
              </td>
              <td class="px-4 py-3 text-right whitespace-nowrap">
                <button class="text-xs text-gray-600 hover:text-gray-900 mr-3" @click="openEdit(m)">编辑</button>
                <button class="text-xs text-red-600 hover:text-red-700" @click="remove(m)">删除</button>
              </td>
            </tr>
            <tr v-if="!models.length">
              <td colspan="8" class="px-4 py-12 text-center text-gray-400">
                模型库为空。点击「从上游同步」导入上游已配置的模型，或「新建模型」手动添加。
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- 编辑弹窗 -->
    <div v-if="showEditor" class="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4">
      <div class="bg-white rounded-xl w-full max-w-4xl max-h-[92vh] overflow-y-auto p-6">
        <div class="flex items-center justify-between mb-4">
          <h2 class="text-base font-semibold text-gray-900">{{ form.id ? '编辑模型' : '新建模型' }}</h2>
          <button class="text-gray-400 hover:text-gray-700" @click="showEditor = false">✕</button>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label class="block text-xs font-medium text-gray-500 mb-1">模型标识 model_key *</label>
            <input
              v-model="form.model_key"
              :disabled="!!form.id"
              placeholder="如 jimeng-t2i-4.0"
              class="w-full border border-gray-300 rounded-md px-3 py-2 text-sm disabled:bg-gray-50 disabled:text-gray-400"
            />
            <p class="mt-1 text-[11px] text-gray-400">需与上游模型名一致，生成时透传给网关</p>
          </div>
          <div>
            <label class="block text-xs font-medium text-gray-500 mb-1">展示名称 *</label>
            <input v-model="form.display_name" placeholder="如 即梦 图片 4.0" class="w-full border border-gray-300 rounded-md px-3 py-2 text-sm" />
          </div>
          <div>
            <label class="block text-xs font-medium text-gray-500 mb-1">创作类型</label>
            <select v-model="form.kind" class="w-full border border-gray-300 rounded-md px-3 py-2 text-sm bg-white">
              <option v-for="k in KINDS" :key="k.value" :value="k.value">{{ k.label }}</option>
            </select>
          </div>
          <div>
            <label class="block text-xs font-medium text-gray-500 mb-1">提供方类型</label>
            <select v-model="form.provider_type" class="w-full border border-gray-300 rounded-md px-3 py-2 text-sm bg-white">
              <option value="jimeng">jimeng（即梦）</option>
              <option value="openai_compatible">openai_compatible</option>
            </select>
          </div>
          <div>
            <label class="block text-xs font-medium text-gray-500 mb-1">绑定上游（可选）</label>
            <select v-model="form.upstream_name" class="w-full border border-gray-300 rounded-md px-3 py-2 text-sm bg-white">
              <option value="">不绑定（任一上游提供即可）</option>
              <option v-for="u in upstreams" :key="u.name" :value="u.name">
                {{ u.name }}{{ u.enabled ? '' : '（已禁用）' }}
              </option>
            </select>
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-medium text-gray-500 mb-1">单次价格（积分）</label>
              <input v-model.number="form.credits_per_call" type="number" min="0" class="w-full border border-gray-300 rounded-md px-3 py-2 text-sm" />
            </div>
            <div>
              <label class="block text-xs font-medium text-gray-500 mb-1">排序（越小越靠前）</label>
              <input v-model.number="form.sort_order" type="number" class="w-full border border-gray-300 rounded-md px-3 py-2 text-sm" />
            </div>
          </div>
          <div class="md:col-span-2">
            <label class="block text-xs font-medium text-gray-500 mb-1">描述</label>
            <input v-model="form.description" placeholder="一句话说明模型能力与适用场景" class="w-full border border-gray-300 rounded-md px-3 py-2 text-sm" />
          </div>
          <div>
            <label class="block text-xs font-medium text-gray-500 mb-1">封面图 URL（可选）</label>
            <input v-model="form.cover_url" placeholder="https://..." class="w-full border border-gray-300 rounded-md px-3 py-2 text-sm" />
          </div>
          <div>
            <label class="block text-xs font-medium text-gray-500 mb-1">标签（逗号分隔）</label>
            <input v-model="form.tags" placeholder="写实, 4K, 中文" class="w-full border border-gray-300 rounded-md px-3 py-2 text-sm" />
          </div>
        </div>

        <!-- 模型专属表单：可视化配置 / JSON -->
        <div class="mt-5 pt-4 border-t border-gray-100">
          <div class="flex items-center justify-between gap-2 mb-2 flex-wrap">
            <div class="flex items-center gap-2">
              <label class="text-xs font-medium text-gray-500">模型专属表单</label>
              <div class="flex items-center gap-0.5 p-0.5 bg-gray-100 rounded-md">
                <button
                  class="px-2 py-0.5 text-[11px] rounded"
                  :class="schemaMode === 'visual' ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-500'"
                  @click="switchSchemaMode('visual')"
                >
                  可视化
                </button>
                <button
                  class="px-2 py-0.5 text-[11px] rounded"
                  :class="schemaMode === 'json' ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-500'"
                  @click="switchSchemaMode('json')"
                >
                  JSON
                </button>
              </div>
            </div>
            <div class="flex items-center gap-1.5">
              <button
                v-if="builtinFields.length"
                class="text-[11px] px-2 py-1 rounded border border-gray-200 text-gray-600 hover:bg-gray-50"
                @click="loadBuiltin"
              >
                载入内置表单
              </button>
              <button
                v-if="schemaMode === 'visual' && schema.length"
                class="text-[11px] px-2 py-1 rounded border border-gray-200 text-gray-600 hover:bg-gray-50"
                @click="schema = []"
              >
                清空
              </button>
            </div>
          </div>

          <FormSchemaEditor
            v-if="schemaMode === 'visual'"
            v-model="schema"
            @update:valid="schemaValid = $event"
          />

          <template v-else>
            <textarea
              v-model="schemaText"
              rows="10"
              placeholder='[{"key":"size","label":"输出规格","type":"select","default":"1024x1024","options":[{"label":"1024×1024","value":"1024x1024"}]}]'
              class="w-full border border-gray-300 rounded-md px-3 py-2 text-xs font-mono"
            />
            <p class="mt-1 text-[11px] text-gray-400">
              直接编辑 JSON 后切换到「可视化」会解析并同步；未包含 prompt 时会自动补提示词输入框。
            </p>
          </template>

          <p v-if="schemaError" class="mt-1 text-xs text-red-600">{{ schemaError }}</p>
          <div v-else-if="schemaMode === 'visual' && schemaErrors.length" class="mt-1 text-xs text-red-600">
            {{ schemaErrors[0] }}
          </div>
        </div>

        <label class="mt-4 flex items-center gap-2 cursor-pointer">
          <input v-model="form.published" type="checkbox" class="h-4 w-4 rounded border-gray-300" />
          <span class="text-sm text-gray-700">立即上架（创作端可见）</span>
        </label>

        <div class="mt-6 flex items-center justify-end gap-2">
          <button class="px-4 py-2 text-sm rounded-md border border-gray-200 text-gray-600 hover:bg-gray-50" @click="showEditor = false">
            取消
          </button>
          <button
            class="px-4 py-2 text-sm rounded-md bg-gray-900 text-white hover:bg-gray-800 disabled:opacity-40"
            :disabled="saving || !form.model_key.trim() || !form.display_name.trim() || (schemaMode === 'visual' && !schemaValid)"
            @click="save"
          >
            {{ saving ? '保存中...' : '保存' }}
          </button>
        </div>
      </div>
    </div>

    <!-- 上游发现弹窗 -->
    <div v-if="showDiscover" class="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4">
      <div class="bg-white rounded-xl w-full max-w-xl max-h-[85vh] overflow-y-auto p-6">
        <div class="flex items-center justify-between mb-4">
          <h2 class="text-base font-semibold text-gray-900">上游模型</h2>
          <button class="text-gray-400 hover:text-gray-700" @click="showDiscover = false">✕</button>
        </div>
        <div class="space-y-2">
          <div
            v-for="d in discovered"
            :key="d.provider + d.model"
            class="flex items-center justify-between gap-2 px-3 py-2.5 border border-gray-200 rounded-lg"
            :class="d.in_catalog ? 'bg-gray-50' : 'hover:border-gray-400'"
          >
            <label class="flex items-center gap-3 flex-1 min-w-0" :class="d.in_catalog ? '' : 'cursor-pointer'">
              <input
                type="checkbox"
                :disabled="d.in_catalog"
                :checked="d.in_catalog || selectedImports.includes(d.model)"
                class="h-4 w-4 rounded border-gray-300"
                @change="toggleImport(d.model)"
              />
              <div class="min-w-0">
                <div class="text-sm text-gray-800 truncate">{{ d.model }}</div>
                <div class="text-xs text-gray-400 truncate">{{ d.provider }} · {{ d.capabilities.join(', ') || '未声明能力' }}</div>
              </div>
            </label>
            <span
              class="text-[11px] px-1.5 py-0.5 rounded shrink-0"
              :class="d.in_catalog
                ? 'bg-gray-100 text-gray-500'
                : d.enabled ? 'bg-green-50 text-green-600' : 'bg-amber-50 text-amber-700'"
            >
              {{ d.in_catalog ? '已在模型库' : d.enabled ? '上游启用' : '上游禁用' }}
            </span>
            <select
              v-if="!d.in_catalog"
              :value="importKinds[d.model] ?? defaultKind(d)"
              class="border border-gray-200 rounded px-1.5 py-1 text-xs bg-white shrink-0"
              title="导入后的创作类型"
              @change="setImportKind(d.model, ($event.target as HTMLSelectElement).value)"
            >
              <option v-for="k in KINDS" :key="k.value" :value="k.value">{{ k.label }}</option>
            </select>
          </div>
          <div v-if="!discovered.length" class="py-8 text-center text-sm text-gray-400">
            未发现上游模型，请先在「上游配置」中添加
          </div>
        </div>
        <div class="mt-5 flex items-center justify-end gap-2">
          <button class="px-4 py-2 text-sm rounded-md border border-gray-200 text-gray-600 hover:bg-gray-50" @click="showDiscover = false">
            取消
          </button>
          <button
            class="px-4 py-2 text-sm rounded-md bg-gray-900 text-white hover:bg-gray-800 disabled:opacity-40"
            :disabled="!selectedImports.length || importing"
            @click="doImport"
          >
            {{ importing ? '导入中...' : `导入 ${selectedImports.length} 个为草稿` }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import FormSchemaEditor from '@/components/FormSchemaEditor.vue'
import { adminApi, type UpstreamConfig } from '@/api/admin'
import { MODEL_SPECS, inferKind } from '@/config/models'
import type { CatalogModel, DiscoveredModel, FormField } from '@/types/model'

const KINDS = [
  { value: 'image', label: '图片' },
  { value: 'video', label: '视频' },
  { value: 'image3d', label: '3D 模型' },
  { value: 'agent', label: '文本' },
  { value: 'world', label: '世界' },
]

const models = ref<CatalogModel[]>([])
const upstreams = ref<UpstreamConfig[]>([])
const keyword = ref('')
const kindFilter = ref('')
const statusFilter = ref('')
const error = ref('')
const notice = ref('')

const showEditor = ref(false)
const saving = ref(false)
const schemaError = ref('')
const schemaMode = ref<'visual' | 'json'>('visual')
const schema = ref<FormField[]>([])
const schemaText = ref('')
const schemaValid = ref(true)
const form = ref({
  id: 0,
  model_key: '',
  display_name: '',
  provider_type: 'openai_compatible',
  upstream_name: '',
  kind: 'image',
  credits_per_call: 10,
  sort_order: 100,
  description: '',
  cover_url: '',
  tags: '',
  published: false,
})

const showDiscover = ref(false)
const discovered = ref<DiscoveredModel[]>([])
const selectedImports = ref<string[]>([])
const importKinds = ref<Record<string, string>>({})
const importing = ref(false)

const builtinFields = computed(() => MODEL_SPECS[form.value.model_key]?.fields ?? [])

function kindLabel(kind: string) {
  return KINDS.find((k) => k.value === kind)?.label ?? kind
}

function available(m: CatalogModel): boolean {
  if (m.model_key.startsWith('stub')) return true
  if (m.upstream_name) {
    const u = upstreams.value.find((x) => x.name === m.upstream_name)
    return !!u && u.enabled && u.models.includes(m.model_key)
  }
  return upstreams.value.some((u) => u.enabled && u.models.includes(m.model_key))
}

async function load() {
  error.value = ''
  try {
    models.value = await adminApi.catalog({
      keyword: keyword.value || undefined,
      kind: kindFilter.value || undefined,
      published:
        statusFilter.value === 'published' ? true : statusFilter.value === 'draft' ? false : undefined,
    })
  } catch (e) {
    error.value = e instanceof Error ? e.message : '加载失败'
  }
}

function resetForm() {
  form.value = {
    id: 0,
    model_key: '',
    display_name: '',
    provider_type: 'openai_compatible',
    upstream_name: '',
    kind: 'image',
    credits_per_call: 10,
    sort_order: 100,
    description: '',
    cover_url: '',
    tags: '',
    published: false,
  }
  schema.value = []
  schemaText.value = ''
  schemaMode.value = 'visual'
  schemaValid.value = true
  schemaError.value = ''
}

function openCreate() {
  resetForm()
  showEditor.value = true
}

function openEdit(m: CatalogModel) {
  resetForm()
  form.value = {
    id: m.id,
    model_key: m.model_key,
    display_name: m.display_name,
    provider_type: m.provider_type,
    upstream_name: m.upstream_name ?? '',
    kind: m.kind,
    credits_per_call: m.credits_per_call,
    sort_order: m.sort_order,
    description: m.description ?? '',
    cover_url: m.cover_url ?? '',
    tags: (m.tags ?? []).join(', '),
    published: m.published,
  }
  schema.value = (m.form_schema ?? []).map((f) => JSON.parse(JSON.stringify(f)) as FormField)
  showEditor.value = true
}

const schemaErrors = computed(() => {
  const list: string[] = []
  const keys = new Set<string>()
  for (const f of schema.value) {
    if (!f.key?.trim()) list.push('存在未填写 key 的字段')
    else if (keys.has(f.key)) list.push(`字段 key 重复：${f.key}`)
    else keys.add(f.key)
    if (!f.label?.trim()) list.push('存在未填写显示名称的字段')
    if (f.type === 'select' && !(f.options ?? []).length) {
      list.push(`下拉字段「${f.label || f.key}」缺少选项`)
    }
  }
  return list
})

/** 可视化 ⇄ JSON 双向切换，JSON 解析失败时保留原内容并提示。 */
function switchSchemaMode(mode: 'visual' | 'json') {
  if (mode === schemaMode.value) return
  if (mode === 'json') {
    schemaText.value = schema.value.length ? JSON.stringify(schema.value, null, 2) : ''
    schemaError.value = ''
    schemaMode.value = 'json'
    return
  }

  const text = schemaText.value.trim()
  if (!text) {
    schema.value = []
    schemaMode.value = 'visual'
    schemaError.value = ''
    return
  }
  try {
    const parsed = JSON.parse(text)
    if (!Array.isArray(parsed)) {
      schemaError.value = '表单配置必须是数组'
      return
    }
    schema.value = parsed as FormField[]
    schemaError.value = ''
    schemaMode.value = 'visual'
  } catch (e) {
    schemaError.value = `JSON 解析失败：${e instanceof Error ? e.message : ''}`
  }
}

function loadBuiltin() {
  schema.value = JSON.parse(JSON.stringify(builtinFields.value)) as FormField[]
  schemaMode.value = 'visual'
  schemaError.value = ''
}

async function save() {
  if (schemaMode.value === 'json') {
    // 保存前先尝试把 JSON 同步到可视化状态
    switchSchemaMode('visual')
    if (schemaMode.value === 'json') return
  }
  if (schemaErrors.value.length) {
    schemaError.value = schemaErrors.value[0]
    return
  }

  saving.value = true
  error.value = ''
  notice.value = ''
  try {
    const payload = {
      model_key: form.value.model_key.trim(),
      display_name: form.value.display_name.trim(),
      provider_type: form.value.provider_type,
      upstream_name: form.value.upstream_name || null,
      kind: form.value.kind,
      credits_per_call: Number(form.value.credits_per_call) || 0,
      sort_order: Number(form.value.sort_order) || 100,
      description: form.value.description || null,
      cover_url: form.value.cover_url || null,
      tags: form.value.tags
        .split(',')
        .map((t) => t.trim())
        .filter(Boolean),
      form_schema: schema.value.map((f) => JSON.parse(JSON.stringify(f)) as FormField),
      published: form.value.published,
    }
    if (form.value.id) {
      await adminApi.patchCatalog(form.value.id, payload)
      notice.value = `已保存 ${payload.display_name}`
    } else {
      await adminApi.upsertCatalog(payload)
      notice.value = `已创建 ${payload.display_name}`
    }
    showEditor.value = false
    await load()
  } catch (e) {
    error.value = e instanceof Error ? e.message : '保存失败'
  } finally {
    saving.value = false
  }
}

async function togglePublish(m: CatalogModel) {
  error.value = ''
  try {
    const updated = await adminApi.publishCatalog(m.id, !m.published)
    m.published = updated.published
    notice.value = `${m.display_name} 已${updated.published ? '上架' : '下架'}`
  } catch (e) {
    error.value = e instanceof Error ? e.message : '操作失败'
  }
}

async function remove(m: CatalogModel) {
  if (!window.confirm(`确认删除模型「${m.display_name}」？删除后创作端不再展示。`)) return
  error.value = ''
  try {
    await adminApi.deleteCatalog(m.id)
    notice.value = `已删除 ${m.display_name}`
    await load()
  } catch (e) {
    error.value = e instanceof Error ? e.message : '删除失败'
  }
}

async function openDiscover() {
  showDiscover.value = true
  selectedImports.value = []
  importKinds.value = {}
  try {
    discovered.value = await adminApi.discover()
  } catch (e) {
    error.value = e instanceof Error ? e.message : '加载上游模型失败'
  }
}

/** 上游能力往往声明过宽，导入时给出可改的默认类型。 */
function defaultKind(d: DiscoveredModel): string {
  const key = d.model.toLowerCase()
  if (key.includes('t2i') || key.includes('image')) return 'image'
  if (key.includes('ti2v') || key.includes('t2v') || key.includes('video')) return 'video'
  if (key.includes('3d')) return 'image3d'
  return inferKind(d.capabilities ?? [])
}

function setImportKind(model: string, kind: string) {
  importKinds.value = { ...importKinds.value, [model]: kind }
}

function toggleImport(model: string) {
  if (selectedImports.value.includes(model)) {
    selectedImports.value = selectedImports.value.filter((m) => m !== model)
  } else {
    selectedImports.value = [...selectedImports.value, model]
  }
}

async function doImport() {
  importing.value = true
  error.value = ''
  try {
    const items = discovered.value
      .filter((d) => selectedImports.value.includes(d.model))
      .map((d) => ({
        provider: d.provider,
        model: d.model,
        kind: importKinds.value[d.model] ?? defaultKind(d),
      }))
    const created = await adminApi.importCatalog(items)
    notice.value = `已导入 ${created.length} 个模型（草稿状态，请在列表中上架）`
    showDiscover.value = false
    await load()
  } catch (e) {
    error.value = e instanceof Error ? e.message : '导入失败'
  } finally {
    importing.value = false
  }
}

onMounted(async () => {
  try {
    upstreams.value = await adminApi.upstreams()
  } catch {
    // 上游列表失败不阻塞模型库展示
  }
  await load()
})
</script>
