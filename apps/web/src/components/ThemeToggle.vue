<template>
  <button
    type="button"
    class="w-7 h-7 grid place-items-center rounded-md text-gray-500 hover:text-gray-900 hover:bg-gray-100 transition-colors"
    :title="theme === 'dark' ? '切换到浅色' : '切换到深色'"
    :aria-label="theme === 'dark' ? '切换到浅色主题' : '切换到深色主题'"
    @click="toggle"
  >
    <!-- 当前是暗色：显示太阳（点了去浅色） -->
    <svg v-if="theme === 'dark'" viewBox="0 0 24 24" class="w-4 h-4" fill="none">
      <circle cx="12" cy="12" r="4" stroke="currentColor" stroke-width="1.6" />
      <path
        d="M12 3.5v2M12 18.5v2M3.5 12h2M18.5 12h2M5.8 5.8l1.4 1.4M16.8 16.8l1.4 1.4M5.8 18.2l1.4-1.4M16.8 7.2l1.4-1.4"
        stroke="currentColor"
        stroke-width="1.6"
        stroke-linecap="round"
      />
    </svg>
    <!-- 当前是浅色：显示月亮 -->
    <svg v-else viewBox="0 0 24 24" class="w-4 h-4" fill="none">
      <path
        d="M20 14.2A8.2 8.2 0 0 1 9.8 4a8.2 8.2 0 1 0 10.2 10.2Z"
        stroke="currentColor"
        stroke-width="1.6"
        stroke-linejoin="round"
      />
    </svg>
  </button>
</template>

<script setup lang="ts">
import { useTheme } from '@/composables/useTheme'

const { theme, toggle } = useTheme()
</script>
