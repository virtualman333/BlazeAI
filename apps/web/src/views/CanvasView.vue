<template>
  <div class="h-full flex flex-col">
    <div class="flex items-center justify-between mb-4">
      <div>
        <h1 class="text-2xl font-semibold text-gray-900">无限画布</h1>
        <p class="mt-1 text-sm text-gray-600">双击提示词节点编辑，连线到生成节点后单击运行</p>
      </div>
      <select v-model="selectedId" class="border border-gray-300 rounded-md px-3 py-2 text-sm">
        <option :value="undefined">新画布</option>
        <option v-for="c in canvases" :key="c.id" :value="c.id">{{ c.name }}</option>
      </select>
    </div>
    <CanvasEditor :key="selectedId ?? 'new'" :canvas-id="selectedId" class="flex-1" />
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import CanvasEditor from '@/components/CanvasEditor.vue'
import { canvasApi } from '@/api/canvas'
import type { CanvasSummary } from '@/types/canvas'

const canvases = ref<CanvasSummary[]>([])
const selectedId = ref<number | undefined>(undefined)

async function loadCanvases() {
  try {
    canvases.value = await canvasApi.list()
  } catch {
    canvases.value = []
  }
}

onMounted(loadCanvases)
</script>
