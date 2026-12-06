<template>
  <IntroSplash v-if="showIntro" @done="onDone" />
  <RouterView />
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { RouterView } from 'vue-router'
import IntroSplash from '@/components/IntroSplash.vue'

const STORAGE_KEY = 'blazeai_intro_seen'

/**
 * 入场动画只在本次会话第一次打开时播一次：
 * - 新开标签页/重新打开浏览器会看到，刷新页面不会反复播
 * - `?intro=1` 可强制重播（验收用）
 * - 系统开了「减少动态效果」就直接跳过
 */
function shouldPlay(): boolean {
  if (typeof window === 'undefined') return false
  const params = new URLSearchParams(window.location.search)
  if (params.get('intro') === '1') return true
  if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) return false
  try {
    return sessionStorage.getItem(STORAGE_KEY) !== '1'
  } catch {
    // 隐私模式下 sessionStorage 可能不可用：播一次，记录失败也无所谓
    return true
  }
}

const showIntro = ref(shouldPlay())

function onDone() {
  showIntro.value = false
  try {
    sessionStorage.setItem(STORAGE_KEY, '1')
  } catch {
    /* 忽略 */
  }
}
</script>
