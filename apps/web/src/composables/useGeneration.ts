import { onMounted, ref } from 'vue'
import { authApi } from '@/api/auth'
import { assetApi } from '@/api/assets'
import { generationApi } from '@/api/generation'
import { modelsApi } from '@/api/models'
import type { GenerationPayload, GenerationTask } from '@/types/api'
import type { AssetOut } from '@/types/asset'
import type { ModelInfo } from '@/types/model'
import { buildModelOptions } from '@/config/models'

export interface ModelOption {
  id: string
  label: string
  provider: string
  kind: 'image' | 'video'
  description: string
}

/** 两种布局共用的生成状态与逻辑：模型列表、余额、任务、SSE 进度、结果资产。 */
export function useGeneration() {
  const models = ref<ModelOption[]>([])
  const balance = ref(0)
  const tasks = ref<GenerationTask[]>([])
  const assets = ref<AssetOut[]>([])
  const loading = ref(false)
  const error = ref('')

  const activeStreams = new Map<string, EventSource>()

  async function refresh() {
    try {
      const [user, taskList, assetList, modelList] = await Promise.all([
        authApi.me(),
        generationApi.list(),
        assetApi.list(),
        modelsApi.list(),
      ])
      balance.value = user.credits
      tasks.value = taskList
      assets.value = assetList
      models.value = buildModelOptions(modelList as ModelInfo[])
    } catch (e) {
      error.value = e instanceof Error ? e.message : '加载失败'
    }
  }

  function streamTask(taskId: string, onDone?: (task: GenerationTask) => void) {
    if (activeStreams.has(taskId)) return
    const es = new EventSource(generationApi.streamUrl(taskId))
    activeStreams.set(taskId, es)

    const apply = (data: Record<string, unknown>) => {
      const task = tasks.value.find((t) => t.task_id === taskId)
      if (task) {
        task.status = data.status as GenerationTask['status']
        task.progress = Number(data.progress)
        if (data.result) task.result = data.result as Record<string, unknown>
      }
      if (data.status === 'succeeded' || data.status === 'failed') {
        es.close()
        activeStreams.delete(taskId)
        void refresh()
        if (onDone && task) onDone(task)
      }
    }

    es.onmessage = (event) => {
      try {
        apply(JSON.parse(event.data))
      } catch {
        es.close()
        activeStreams.delete(taskId)
      }
    }
    es.onerror = () => {
      es.close()
      activeStreams.delete(taskId)
      void refresh()
    }
  }

  /** 提交后：本地立即插入一条 pending 任务，同时开 SSE 跟踪。 */
  async function submit(payload: GenerationPayload, onDone?: (task: GenerationTask) => void) {
    if (!payload.prompt?.trim()) {
      error.value = '请输入提示词'
      return null
    }
    loading.value = true
    error.value = ''
    try {
      const res = await generationApi.create(payload)
      const optimistic: GenerationTask = {
        task_id: res.task_id,
        kind: payload.kind,
        status: 'pending',
        progress: 0,
        result: null,
        error: null,
        created_at: new Date().toISOString(),
      }
      tasks.value.unshift(optimistic)
      streamTask(res.task_id, onDone)
      return res
    } catch (e) {
      error.value = e instanceof Error ? e.message : '提交失败，请检查余额与登录状态'
      return null
    } finally {
      loading.value = false
    }
  }

  function trackExistingTasks() {
    for (const t of tasks.value) {
      if (t.status === 'pending' || t.status === 'running') streamTask(t.task_id)
    }
  }

  onMounted(refresh)

  return {
    models,
    balance,
    tasks,
    assets,
    loading,
    error,
    refresh,
    submit,
    streamTask,
    trackExistingTasks,
  }
}
