<template>
  <div>
    <h1 class="text-2xl font-semibold text-gray-900">生图 / 视频</h1>
    <p class="mt-2 text-gray-600">生成任务骨架已就绪，上游模型网关待接入。</p>
    <div class="mt-8 max-w-2xl bg-white border border-gray-200 rounded-lg p-6">
      <label class="block text-sm text-gray-700 mb-2">提示词</label>
      <textarea v-model="prompt" rows="4" class="w-full border border-gray-300 rounded-md px-3 py-2" placeholder="描述你想生成的内容..." />
      <div class="mt-4 flex items-center gap-4">
        <select v-model="kind" class="border border-gray-300 rounded-md px-3 py-2 text-sm">
          <option value="image">生图</option>
          <option value="video">生视频</option>
        </select>
        <button class="bg-gray-900 text-white rounded-md px-6 py-2 text-sm hover:bg-gray-800" @click="submit">提交生成</button>
      </div>
      <p v-if="message" class="mt-4 text-sm text-gray-600">{{ message }}</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { generationApi } from '@/api/generation'
import type { GenerationPayload } from '@/types/api'

const prompt = ref('')
const kind = ref<GenerationPayload['kind']>('image')
const message = ref('')

async function submit() {
  if (!prompt.value) return
  message.value = '提交中...'
  try {
    const res = await generationApi.create({ kind: kind.value, prompt: prompt.value })
    message.value = `任务已提交：${res.task_id}`
  } catch {
    message.value = '提交失败，请检查登录状态'
  }
}
</script>
