<template>
  <span class="inline-flex items-center" :class="variant === 'lockup' ? 'gap-2.5' : ''">
    <svg
      :width="size"
      :height="size"
      viewBox="0 0 24 24"
      fill="none"
      class="shrink-0"
      role="img"
      :aria-label="BRAND_NAME"
    >
      <defs>
        <linearGradient :id="gradientId" x1="2" y1="1" x2="22" y2="23" gradientUnits="userSpaceOnUse">
          <stop v-for="stop in TILE_GRADIENT" :key="stop.offset" :offset="stop.offset" :stop-color="stop.color" />
        </linearGradient>
      </defs>
      <rect width="24" height="24" :rx="TILE_RADIUS" :fill="`url(#${gradientId})`" />
      <path :d="FLAME_D" fill="#fff" fill-rule="evenodd" clip-rule="evenodd" />
      <path :d="SPARK_D" fill="#fff" />
    </svg>

    <span v-if="variant === 'lockup'" class="flex flex-col leading-none">
      <span
        class="text-[15px] font-semibold tracking-tight"
        :class="tone === 'dark' ? 'text-white' : 'text-gray-900'"
      >
        {{ BRAND_NAME }}
      </span>
      <span
        v-if="showTagline"
        class="mt-1 text-[9px] font-medium tracking-[0.18em]"
        :class="tone === 'dark' ? 'text-white/40' : 'text-gray-400'"
      >
        {{ BRAND_TAGLINE }}
      </span>
    </span>
  </span>
</template>

<script setup lang="ts">
import {
  BRAND_NAME,
  BRAND_TAGLINE,
  FLAME_D,
  SPARK_D,
  TILE_GRADIENT,
  TILE_RADIUS,
} from '@/config/brand'

withDefaults(
  defineProps<{
    /** 图标边长（px） */
    size?: number
    /** mark = 只有图标；lockup = 图标 + 字标 */
    variant?: 'mark' | 'lockup'
    /** 字标配色：light 用于浅色背景，dark 用于深色背景 */
    tone?: 'light' | 'dark'
    showTagline?: boolean
  }>(),
  { size: 32, variant: 'mark', tone: 'light', showTagline: true },
)

// 同一页面可能同时渲染多个图标，渐变 id 必须唯一，否则隐藏的 svg 会让引用失效
let seq = 0
const gradientId = `blaze-tile-${++seq}-${Math.random().toString(36).slice(2, 8)}`
</script>
