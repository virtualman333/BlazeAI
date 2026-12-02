<template>
  <div>
    <h1 class="text-2xl font-semibold text-gray-900">概览</h1>
    <p class="mt-2 text-gray-600">多模态 AI 创作平台 · 一期 MVP</p>
    <div class="mt-8 grid grid-cols-1 md:grid-cols-3 gap-4">
      <div v-for="stat in stats" :key="stat.label" class="bg-white border border-gray-200 rounded-lg p-6">
        <div class="text-sm text-gray-500">{{ stat.label }}</div>
        <div class="mt-2 text-2xl font-semibold text-gray-900">{{ stat.value }}</div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
const stats = [
  { label: '可用积分', value: '--' },
  { label: '生成任务', value: '--' },
  { label: '资产数量', value: '--' },
]
</script>
