<template>
  <div>
    <div class="flex items-center justify-between mb-4">
      <p class="text-sm text-gray-500">配置真实上游（即梦 / OpenAI 兼容），网关按优先级路由并自动故障转移</p>
      <button class="px-3 py-1.5 text-sm rounded-md bg-gray-900 text-white hover:bg-gray-800" @click="openCreate">
        新增上游
      </button>
    </div>

    <p v-if="error" class="mb-3 text-sm text-red-600">{{ error }}</p>
    <p v-if="notice" class="mb-3 text-sm text-green-600">{{ notice }}</p>

    <div class="space-y-3">
      <div v-for="u in upstreams" :key="u.name" class="bg-white border border-gray-200/80 rounded-xl shadow-panel p-5">
        <div class="flex items-start justify-between gap-4">
          <div>
            <div class="flex items-center gap-2">
              <h3 class="text-sm font-semibold text-gray-900">{{ u.name }}</h3>
              <span class="text-[11px] px-1.5 py-0.5 rounded bg-gray-100 text-gray-600">{{ u.provider_type }}</span>
              <span
                class="text-[11px] px-1.5 py-0.5 rounded"
                :class="u.enabled ? 'bg-green-50 text-green-600' : 'bg-gray-100 text-gray-500'"
              >
                {{ u.enabled ? '启用' : '禁用' }}
              </span>
              <span class="text-[11px] text-gray-400">优先级 {{ u.priority }}</span>
            </div>
            <p class="mt-1 text-xs text-gray-400">{{ u.base_url || '默认地址' }}</p>
            <div class="mt-2 flex flex-wrap gap-1">
              <span v-for="c in u.capabilities" :key="c" class="text-[10px] px-1.5 py-0.5 rounded bg-gray-100 text-gray-500">
                {{ c }}
              </span>
            </div>
            <div class="mt-2 text-xs text-gray-500">模型：{{ u.models.join('、') || '未配置' }}</div>
          </div>
          <div class="flex items-center gap-3 text-xs shrink-0">
            <button class="text-gray-600 hover:text-gray-900" @click="openEdit(u)">编辑</button>
            <button class="text-red-600 hover:text-red-700" @click="remove(u)">删除</button>
          </div>
        </div>
      </div>

      <div v-if="!upstreams.length" class="py-14 text-center text-sm text-gray-400 bg-white border border-gray-200/80 rounded-xl shadow-panel">
        尚未配置上游，当前仅 stub 测试模型可用
      </div>
    </div>

    <!-- 编辑弹窗 -->
    <div v-if="showEditor" class="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4">
      <div class="bg-white rounded-xl w-full max-w-xl max-h-[90vh] overflow-y-auto p-6">
        <div class="flex items-center justify-between mb-4">
          <h2 class="text-base font-semibold text-gray-900">{{ editing ? '编辑上游' : '新增上游' }}</h2>
          <button class="text-gray-400 hover:text-gray-700" @click="showEditor = false">✕</button>
        </div>

        <div class="space-y-4">
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-medium text-gray-500 mb-1">名称 *</label>
              <input
                v-model="form.name"
                :disabled="!!editing"
                placeholder="如 jimeng"
                class="w-full border border-gray-300 rounded-md px-3 py-2 text-sm disabled:bg-gray-50 disabled:text-gray-400"
              />
            </div>
            <div>
              <label class="block text-xs font-medium text-gray-500 mb-1">类型</label>
              <select v-model="form.provider_type" class="w-full border border-gray-300 rounded-md px-3 py-2 text-sm bg-white">
                <option value="jimeng">jimeng（即梦）</option>
                <option value="openai_compatible">openai_compatible</option>
                <option value="anthropic">anthropic（Claude 官方协议）</option>
              </select>
            </div>
          </div>

          <div>
            <label class="block text-xs font-medium text-gray-500 mb-1">Base URL</label>
            <input
              v-model="form.base_url"
              :placeholder="baseUrlPlaceholder""
              class="w-full border border-gray-300 rounded-md px-3 py-2 text-sm"
            />
          </div>

          <div>
            <label class="block text-xs font-medium text-gray-500 mb-1">
              API Key {{ editing ? '（留空则保持不变）' : form.provider_type === 'jimeng' ? ' *' : '' }}
            </label>
            <input v-model="form.api_key" type="password" class="w-full border border-gray-300 rounded-md px-3 py-2 text-sm" />
          </div>

          <div>
            <label class="block text-xs font-medium text-gray-500 mb-1">能力</label>
            <div class="grid grid-cols-2 gap-2">
              <label v-for="c in CAPABILITIES" :key="c" class="flex items-center gap-2 text-sm text-gray-700">
                <input
                  type="checkbox"
                  :checked="form.capabilities.includes(c)"
                  class="h-4 w-4 rounded border-gray-300"
                  @change="toggleCapability(c)"
                />
                {{ c }}
              </label>
            </div>
          </div>

          <div>
            <label class="block text-xs font-medium text-gray-500 mb-1">模型列表（逗号分隔）</label>
            <input
              v-model="form.models"
              placeholder="jimeng-t2i-4.0, jimeng-ti2v-3.0-pro"
              class="w-full border border-gray-300 rounded-md px-3 py-2 text-sm"
            />
          </div>

          <div class="grid grid-cols-2 gap-3 items-center">
            <div>
              <label class="block text-xs font-medium text-gray-500 mb-1">优先级（越小越优先）</label>
              <input v-model.number="form.priority" type="number" class="w-full border border-gray-300 rounded-md px-3 py-2 text-sm" />
            </div>
            <label class="flex items-center gap-2 text-sm text-gray-700 mt-5">
              <input v-model="form.enabled" type="checkbox" class="h-4 w-4 rounded border-gray-300" />
              启用
            </label>
          </div>
        </div>

        <div class="mt-6 flex items-center justify-end gap-2">
          <button class="px-4 py-2 text-sm rounded-md border border-gray-200 text-gray-600 hover:bg-gray-50" @click="showEditor = false">
            取消
          </button>
          <button
            class="px-4 py-2 text-sm rounded-md bg-gray-900 text-white hover:bg-gray-800 disabled:opacity-40"
            :disabled="saving || !form.name.trim()"
            @click="save"
          >
            {{ saving ? '保存中...' : '保存' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { adminApi, type UpstreamConfig } from '@/api/admin'

const CAPABILITIES = [
  'text_to_image',
  'image_to_image',
  'text_to_video',
  'image_to_video',
  'text_to_3d',
  'image_to_3d',
  'text_generation',
  'world_generation',
]

const upstreams = ref<UpstreamConfig[]>([])
const error = ref('')
const notice = ref('')
const showEditor = ref(false)
const saving = ref(false)
const editing = ref(false)

const baseUrlPlaceholder = computed(() => {
  if (form.value.provider_type === 'jimeng') return 'https://openapi.cv.volces.com'
  if (form.value.provider_type === 'anthropic') return 'https://api.anthropic.com/v1'
  return 'https://api.openai.com/v1'
})

const form = ref({
  name: '',
  provider_type: 'jimeng',
  base_url: '',
  api_key: '',
  capabilities: [] as string[],
  models: '',
  priority: 100,
  enabled: true,
})

async function load() {
  error.value = ''
  try {
    upstreams.value = await adminApi.upstreams()
  } catch (e) {
    error.value = e instanceof Error ? e.message : '加载失败'
  }
}

function openCreate() {
  editing.value = false
  form.value = {
    name: '',
    provider_type: 'jimeng',
    base_url: 'https://openapi.cv.volces.com',
    api_key: '',
    capabilities: ['text_to_image', 'image_to_image', 'text_to_video', 'image_to_video'],
    models: 'jimeng-t2i-4.0, jimeng-ti2v-3.0-pro',
    priority: 10,
    enabled: true,
  }
  showEditor.value = true
}

function openEdit(u: UpstreamConfig) {
  editing.value = true
  form.value = {
    name: u.name,
    provider_type: u.provider_type,
    base_url: u.base_url ?? '',
    api_key: '',
    capabilities: [...u.capabilities],
    models: u.models.join(', '),
    priority: u.priority,
    enabled: u.enabled,
  }
  showEditor.value = true
}

function toggleCapability(cap: string) {
  form.value.capabilities = form.value.capabilities.includes(cap)
    ? form.value.capabilities.filter((c) => c !== cap)
    : [...form.value.capabilities, cap]
}

async function save() {
  saving.value = true
  error.value = ''
  notice.value = ''
  try {
    await adminApi.upsertUpstream({
      name: form.value.name.trim(),
      provider_type: form.value.provider_type,
      base_url: form.value.base_url.trim() || null,
      api_key: form.value.api_key.trim() || null,
      capabilities: form.value.capabilities,
      models: form.value.models
        .split(',')
        .map((m) => m.trim())
        .filter(Boolean),
      priority: Number(form.value.priority) || 100,
      enabled: form.value.enabled,
    })
    notice.value = `上游 ${form.value.name} 已保存并生效`
    showEditor.value = false
    await load()
  } catch (e) {
    error.value = e instanceof Error ? e.message : '保存失败'
  } finally {
    saving.value = false
  }
}

async function remove(u: UpstreamConfig) {
  if (!window.confirm(`确认删除上游「${u.name}」？依赖它的模型将不可调用。`)) return
  error.value = ''
  try {
    await adminApi.deleteUpstream(u.name)
    notice.value = `已删除上游 ${u.name}`
    await load()
  } catch (e) {
    error.value = e instanceof Error ? e.message : '删除失败'
  }
}

onMounted(load)
</script>
