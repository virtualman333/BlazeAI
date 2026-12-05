<template>
  <div class="flex flex-col gap-4">
    <!-- 顶部 -->
    <div class="flex items-center justify-between">
      <div>
        <h1 class="text-[22px] font-semibold tracking-tight text-gray-900">Agents 模式</h1>
        <p class="mt-1 text-sm text-gray-500">用 LLM 编排 3D 场景 · 优先复用已有模型，缺失的自动调用 3D 生成</p>
      </div>
      <button
        class="px-3 py-1.5 text-sm rounded-md border border-gray-200 text-gray-600 hover:bg-gray-50"
        @click="showLLMConfig = !showLLMConfig"
      >
        {{ showLLMConfig ? '收起配置' : 'LLM 配置' }}
      </button>
    </div>

    <!-- LLM 配置面板 -->
    <div v-if="showLLMConfig" class="bg-white border border-gray-200 rounded-xl p-5">
      <h2 class="text-sm font-medium text-gray-800 mb-3">自定义接入 LLM（OpenAI 兼容 Chat Completions）</h2>
      <div class="grid grid-cols-1 md:grid-cols-5 gap-3 items-end">
        <div>
          <label class="block text-xs text-gray-500 mb-1">名称</label>
          <input v-model="llmForm.name" placeholder="gpt-4o" class="w-full border border-gray-300 rounded-md px-2.5 py-1.5 text-sm" />
        </div>
        <div class="md:col-span-2">
          <label class="block text-xs text-gray-500 mb-1">Base URL</label>
          <input v-model="llmForm.base_url" placeholder="https://api.openai.com/v1" class="w-full border border-gray-300 rounded-md px-2.5 py-1.5 text-sm" />
        </div>
        <div>
          <label class="block text-xs text-gray-500 mb-1">模型</label>
          <input v-model="llmForm.model" placeholder="gpt-4o" class="w-full border border-gray-300 rounded-md px-2.5 py-1.5 text-sm" />
        </div>
        <div>
          <label class="block text-xs text-gray-500 mb-1">API Key</label>
          <input v-model="llmForm.api_key" type="password" placeholder="sk-..." class="w-full border border-gray-300 rounded-md px-2.5 py-1.5 text-sm" />
        </div>
      </div>
      <div class="mt-3 flex items-center gap-3">
        <button class="px-4 py-1.5 text-sm rounded-md bg-gray-900 text-white hover:bg-gray-800" @click="saveLLM">保存配置</button>
        <span class="text-xs text-gray-400">仅管理员可保存；API Key 不会回显</span>
        <span v-if="llmMessage" class="text-xs" :class="llmError ? 'text-red-600' : 'text-green-600'">{{ llmMessage }}</span>
      </div>
      <div v-if="llmConfigs.length" class="mt-4 flex flex-wrap gap-2">
        <button
          v-for="cfg in llmConfigs"
          :key="cfg.id"
          class="px-2.5 py-1 text-xs rounded-full border"
          :class="selectedLLM === cfg.id ? 'border-gray-900 bg-gray-900 text-white' : 'border-gray-200 text-gray-600'"
          @click="selectedLLM = selectedLLM === cfg.id ? null : cfg.id"
        >
          {{ cfg.name }} · {{ cfg.model }}
        </button>
        <button
          class="px-2.5 py-1 text-xs rounded-full border border-dashed border-gray-300 text-gray-400"
          @click="selectedLLM = null"
        >
          内置规划器
        </button>
      </div>
    </div>

    <div class="grid grid-cols-1 xl:grid-cols-[340px_1fr_280px] gap-5 items-start">
      <!-- 左：输入 -->
      <div class="bg-white border border-gray-200 rounded-xl p-5 space-y-5">
        <div>
          <label class="block text-xs font-medium text-gray-500 mb-2">场景描述</label>
          <textarea
            v-model="prompt"
            rows="5"
            placeholder="例如：一个赛博朋克风格的城市天台，有机器人、霓虹灯牌和一张长椅"
            class="w-full border border-gray-300 rounded-md px-3 py-2 text-sm resize-none focus:outline-none focus:ring-2 focus:ring-gray-900"
          />
        </div>

        <div>
          <label class="block text-xs font-medium text-gray-500 mb-2">参考图片 URL（可选，每行一个）</label>
          <textarea
            v-model="imageUrls"
            rows="2"
            placeholder="https://example.com/ref.jpg"
            class="w-full border border-gray-300 rounded-md px-3 py-2 text-xs resize-none"
          />
        </div>

        <div>
          <label class="block text-xs font-medium text-gray-500 mb-2">已有 3D 模型 URL（可选，每行一个）</label>
          <textarea
            v-model="modelUrls"
            rows="2"
            placeholder="https://example.com/robot.glb"
            class="w-full border border-gray-300 rounded-md px-3 py-2 text-xs resize-none"
          />
          <p class="mt-1 text-[11px] text-gray-400">这些模型会直接进入场景，不会重复生成</p>
        </div>

        <div v-if="assets.length">
          <label class="block text-xs font-medium text-gray-500 mb-2">资产库（点击加入输入）</label>
          <div class="max-h-32 overflow-y-auto space-y-1">
            <button
              v-for="a in assets"
              :key="a.id"
              class="w-full text-left px-2.5 py-1.5 rounded border border-gray-100 hover:border-gray-300 text-xs truncate"
              @click="addAsset(a)"
            >
              {{ a.name }}
            </button>
          </div>
        </div>

        <div class="pt-3 border-t border-gray-100">
          <div class="flex items-center justify-between text-xs text-gray-500 mb-3">
            <span>规划器：{{ selectedLLM ? llmConfigs.find(c => c.id === selectedLLM)?.model : '内置规则' }}</span>
          </div>
          <button
            :disabled="loading || !prompt.trim()"
            class="w-full py-2.5 rounded-lg bg-gray-900 text-white text-sm font-medium hover:bg-gray-800 disabled:opacity-40"
            @click="createScene"
          >
            {{ loading ? '生成中...' : '生成 3D 场景' }}
          </button>
          <p v-if="error" class="mt-2 text-xs text-red-600">{{ error }}</p>
          <p v-if="statusMessage" class="mt-2 text-xs text-gray-500">{{ statusMessage }}</p>
        </div>
      </div>

      <!-- 中：3D 预览 -->
      <div class="min-w-0">
        <div class="flex items-center justify-between mb-2">
          <h2 class="text-sm font-medium text-gray-700">场景预览</h2>
          <span v-if="currentScene" class="text-xs text-gray-400">
            {{ statusText(currentScene.status) }} · {{ currentScene.progress }}%
          </span>
        </div>
        <div class="h-[560px]">
          <SceneViewer :objects="sceneObjects" />
        </div>
        <div v-if="currentScene?.graph?.description" class="mt-3 bg-white border border-gray-200/80 rounded-xl shadow-panel p-3">
          <p class="text-xs text-gray-600">{{ currentScene.graph.description }}</p>
        </div>
      </div>

      <!-- 右：场景对象 + 历史 -->
      <div class="space-y-4">
        <div class="bg-white border border-gray-200 rounded-xl p-4">
          <h2 class="text-sm font-medium text-gray-700 mb-3">场景对象 <span class="text-gray-400">({{ sceneObjects.length }})</span></h2>
          <div v-if="!sceneObjects.length" class="text-xs text-gray-400 py-4 text-center">尚未生成</div>
          <div v-for="obj in sceneObjects" :key="obj.id" class="py-2 border-b border-gray-100 last:border-0">
            <div class="flex items-center justify-between">
              <span class="text-sm text-gray-700">{{ obj.name }}</span>
              <span class="text-[10px] px-1.5 py-0.5 rounded" :class="sourceClass(obj.source)">{{ sourceText(obj.source) }}</span>
            </div>
            <p class="mt-0.5 text-[11px] text-gray-400 truncate">{{ obj.description }}</p>
            <p class="mt-0.5 text-[10px] text-gray-300">位置 {{ obj.position?.join(', ') }}</p>
          </div>
        </div>

        <div class="bg-white border border-gray-200 rounded-xl p-4">
          <h2 class="text-sm font-medium text-gray-700 mb-3">历史场景</h2>
          <div v-if="!scenes.length" class="text-xs text-gray-400 py-4 text-center">暂无场景</div>
          <div v-for="s in scenes" :key="s.id" class="py-2 border-b border-gray-100 last:border-0 group">
            <div class="flex items-start justify-between gap-2">
              <button class="text-left flex-1 min-w-0" @click="selectScene(s)">
                <p class="text-xs text-gray-700 truncate">{{ s.name }}</p>
                <p class="mt-0.5 text-[10px] text-gray-400">{{ statusText(s.status) }} · {{ s.cost_credits }} 积分</p>
              </button>
              <button class="text-[10px] text-gray-300 hover:text-red-500 opacity-0 group-hover:opacity-100" @click="removeScene(s)">删除</button>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import SceneViewer from '@/components/SceneViewer.vue'
import { agentsApi } from '@/api/agents'
import type { AgentScene, AvailableAsset, LLMConfig, SceneObject } from '@/types/agent'

const prompt = ref('')
const imageUrls = ref('')
const modelUrls = ref('')
const scenes = ref<AgentScene[]>([])
const currentScene = ref<AgentScene | null>(null)
const assets = ref<AvailableAsset[]>([])
const llmConfigs = ref<LLMConfig[]>([])
const selectedLLM = ref<number | null>(null)
const loading = ref(false)
const error = ref('')
const statusMessage = ref('')
const showLLMConfig = ref(false)
const llmForm = ref({ name: '', base_url: '', api_key: '', model: '', enabled: true })
const llmMessage = ref('')
const llmError = ref(false)

const sceneObjects = computed<SceneObject[]>(() => currentScene.value?.graph?.objects ?? [])

async function refresh() {
  try {
    const [sceneList, assetList, llmList] = await Promise.all([
      agentsApi.listScenes(),
      agentsApi.assets(),
      agentsApi.llmConfigs(),
    ])
    scenes.value = sceneList
    assets.value = assetList
    llmConfigs.value = llmList
    if (!currentScene.value && sceneList.length) currentScene.value = sceneList[0]
  } catch (e) {
    error.value = e instanceof Error ? e.message : '加载失败'
  }
}

function addAsset(asset: AvailableAsset) {
  const lines = modelUrls.value.split('\n').filter(Boolean)
  if (!lines.includes(asset.url)) lines.push(asset.url)
  modelUrls.value = lines.join('\n')
}

async function createScene() {
  if (!prompt.value.trim()) return
  loading.value = true
  error.value = ''
  statusMessage.value = '提交中...'
  try {
    const scene = await agentsApi.createScene({
      prompt: prompt.value.trim(),
      name: prompt.value.trim().slice(0, 40),
      input_images: imageUrls.value.split('\n').map((s) => s.trim()).filter(Boolean),
      input_models: modelUrls.value.split('\n').map((s) => s.trim()).filter(Boolean),
      llm_config_id: selectedLLM.value,
    })
    currentScene.value = scene
    scenes.value.unshift(scene)
    statusMessage.value = '场景生成中...'
    streamScene(scene.id)
  } catch (e) {
    error.value = e instanceof Error ? e.message : '创建失败'
    statusMessage.value = ''
  } finally {
    loading.value = false
  }
}

function streamScene(sceneId: string) {
  const es = new EventSource(agentsApi.streamUrl(sceneId))
  es.onmessage = async (event) => {
    try {
      const data = JSON.parse(event.data)
      statusMessage.value = data.message || ''
      if (data.status === 'succeeded' || data.status === 'failed') {
        es.close()
        const fresh = await agentsApi.getScene(sceneId)
        currentScene.value = fresh
        scenes.value = [fresh, ...scenes.value.filter((s) => s.id !== sceneId)]
        await refresh()
        statusMessage.value = ''
      }
    } catch {
      es.close()
    }
  }
  es.onerror = () => es.close()
}

function selectScene(scene: AgentScene) {
  currentScene.value = scene
  prompt.value = scene.prompt
  imageUrls.value = (scene.input_images ?? []).join('\n')
  modelUrls.value = (scene.input_models ?? []).join('\n')
  selectedLLM.value = scene.llm_config_id
}

async function removeScene(scene: AgentScene) {
  try {
    await agentsApi.deleteScene(scene.id)
    scenes.value = scenes.value.filter((s) => s.id !== scene.id)
    if (currentScene.value?.id === scene.id) currentScene.value = null
  } catch (e) {
    error.value = e instanceof Error ? e.message : '删除失败'
  }
}

async function saveLLM() {
  llmError.value = false
  try {
    const cfg = await agentsApi.upsertLLMConfig({
      name: llmForm.value.name,
      base_url: llmForm.value.base_url,
      api_key: llmForm.value.api_key || null,
      model: llmForm.value.model,
      enabled: true,
    })
    llmMessage.value = `已保存：${cfg.name}`
    selectedLLM.value = cfg.id
    await refresh()
  } catch (e) {
    llmError.value = true
    llmMessage.value = e instanceof Error ? e.message : '保存失败'
  }
}

function statusText(status: string) {
  return { pending: '排队中', running: '生成中', succeeded: '已完成', failed: '失败' }[status] ?? status
}

function sourceText(source: string) {
  return { asset: '复用', generated: '新生成', input_model: '输入' }[source] ?? source
}

function sourceClass(source: string) {
  return {
    asset: 'bg-blue-50 text-blue-600',
    generated: 'bg-green-50 text-green-600',
    input_model: 'bg-purple-50 text-purple-600',
  }[source] ?? 'bg-gray-100 text-gray-500'
}

onMounted(refresh)
</script>
