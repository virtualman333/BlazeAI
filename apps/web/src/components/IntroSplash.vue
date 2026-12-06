<template>
  <div
    class="intro-root fixed inset-0 z-[100] overflow-hidden select-none cursor-pointer"
    :class="leaving ? 'intro-leave' : ''"
    @click="skip"
  >
    <!-- 背景：光斑 + 点阵 + 暗角 -->
    <div class="intro-orb intro-orb-a" />
    <div class="intro-orb intro-orb-b" />
    <div class="intro-grid" />
    <div class="intro-vignette" />

    <!-- 主体 -->
    <div class="relative z-10 h-full grid place-items-center px-6" :class="leaving ? 'intro-content-out' : ''">
      <div class="flex flex-col items-center">
        <!-- 标志：外圈扫光 + 品牌方块（火焰先描边再点亮，星芒最后弹出） -->
        <div class="relative w-20 h-20 grid place-items-center">
          <span class="intro-ring" />
          <svg viewBox="0 0 24 24" class="intro-mark relative w-20 h-20" fill="none" role="img" aria-label="BlazeAI">
            <defs>
              <linearGradient id="intro-tile" x1="2" y1="1" x2="22" y2="23" gradientUnits="userSpaceOnUse">
                <stop v-for="stop in TILE_GRADIENT" :key="stop.offset" :offset="stop.offset" :stop-color="stop.color" />
              </linearGradient>
            </defs>
            <rect width="24" height="24" :rx="TILE_RADIUS" fill="url(#intro-tile)" />
            <path :d="FLAME_OUTER_D" class="intro-draw" stroke="#fff" stroke-width="0.9" stroke-linejoin="round" />
            <path :d="FLAME_D" fill="#fff" fill-rule="evenodd" clip-rule="evenodd" class="intro-fill" />
            <path :d="SPARK_D" fill="#fff" class="intro-spark" />
          </svg>
        </div>

        <!-- 字标：逐字升起 -->
        <div class="mt-7 flex items-baseline gap-[1px] text-[34px] leading-none font-semibold tracking-tight">
          <span
            v-for="(ch, i) in wordmark"
            :key="i"
            class="intro-char bg-gradient-to-b from-white via-white to-cyan-200 bg-clip-text text-transparent"
            :style="{ animationDelay: `${420 + i * 55}ms` }"
          >
            {{ ch }}
          </span>
        </div>

        <!-- 副标：字距展开 -->
        <div class="intro-tag mt-3 text-[10.5px] font-medium text-white/45">GEN STUDIO</div>

        <!-- 进度线 -->
        <div class="mt-8 w-[220px] h-[2px] rounded-full bg-white/10 overflow-hidden">
          <div class="intro-bar h-full rounded-full" />
        </div>
      </div>
    </div>

    <span class="intro-hint absolute bottom-6 right-7 z-10 text-[10.5px] text-white/30">
      点击任意处跳过
    </span>
  </div>
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { FLAME_D, FLAME_OUTER_D, SPARK_D, TILE_GRADIENT, TILE_RADIUS } from '@/config/brand'

const emit = defineEmits<{ (e: 'done'): void }>()

const wordmark = 'BlazeAI'.split('')
const leaving = ref(false)
let autoTimer: ReturnType<typeof setTimeout> | null = null
let doneTimer: ReturnType<typeof setTimeout> | null = null

const HOLD_MS = 1750
const EXIT_MS = 700

function finish() {
  if (leaving.value) return
  leaving.value = true
  document.body.style.overflow = ''
  doneTimer = setTimeout(() => emit('done'), EXIT_MS)
}

function skip() {
  if (autoTimer) clearTimeout(autoTimer)
  finish()
}

function onKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape' || event.key === 'Enter' || event.key === ' ') skip()
}

onMounted(() => {
  document.body.style.overflow = 'hidden'
  window.addEventListener('keydown', onKeydown)
  autoTimer = setTimeout(finish, HOLD_MS)
})

onBeforeUnmount(() => {
  if (autoTimer) clearTimeout(autoTimer)
  if (doneTimer) clearTimeout(doneTimer)
  window.removeEventListener('keydown', onKeydown)
  document.body.style.overflow = ''
})
</script>

<style scoped>
.intro-root {
  background-color: #07080a;
  animation: intro-in 0.25s ease-out both;
}

/* 离场：整块幕布上滑，露出下面的应用 */
.intro-leave {
  animation: intro-leave 0.7s cubic-bezier(0.76, 0, 0.24, 1) both;
}
.intro-content-out {
  animation: intro-content-out 0.32s ease-out both;
}

.intro-orb {
  position: absolute;
  border-radius: 9999px;
  filter: blur(90px);
  will-change: transform, opacity;
}
.intro-orb-a {
  width: 460px;
  height: 460px;
  left: 50%;
  top: 38%;
  margin: -230px 0 0 -420px;
  background: rgba(34, 211, 238, 0.22);
  animation: intro-orb-a 3.2s ease-out both;
}
.intro-orb-b {
  width: 520px;
  height: 520px;
  left: 50%;
  top: 46%;
  margin: -260px 0 0 -80px;
  background: rgba(139, 92, 246, 0.22);
  animation: intro-orb-b 3.2s ease-out both;
}

.intro-grid {
  position: absolute;
  inset: 0;
  opacity: 0.5;
  background-image: radial-gradient(circle at 1px 1px, rgba(255, 255, 255, 0.22) 1px, transparent 0);
  background-size: 22px 22px;
  mask-image: radial-gradient(ellipse at 50% 45%, #000 8%, transparent 68%);
  -webkit-mask-image: radial-gradient(ellipse at 50% 45%, #000 8%, transparent 68%);
  animation: intro-fade 1.1s ease-out both;
}

.intro-vignette {
  position: absolute;
  inset: 0;
  box-shadow: inset 0 0 160px 40px rgba(0, 0, 0, 0.75);
}

.intro-ring {
  position: absolute;
  inset: -6px;
  border-radius: 26px;
  background: conic-gradient(from 0deg, transparent 0deg, rgba(34, 211, 238, 0.9) 70deg, rgba(167, 139, 250, 0.9) 130deg, transparent 200deg);
  filter: blur(8px);
  opacity: 0;
  animation: intro-ring 1.5s cubic-bezier(0.22, 1, 0.36, 1) 120ms both;
}

.intro-mark {
  filter: drop-shadow(0 24px 44px rgba(34, 211, 238, 0.35));
  animation: intro-mark 0.75s cubic-bezier(0.22, 1, 0.36, 1) 80ms both;
}

.intro-draw {
  stroke-dasharray: 46;
  stroke-dashoffset: 46;
  animation: intro-draw 0.7s cubic-bezier(0.22, 1, 0.36, 1) 300ms both;
}
.intro-fill {
  opacity: 0;
  animation: intro-fade 0.45s ease-out 720ms both;
}
.intro-spark {
  opacity: 0;
  transform-origin: 18.6px 5.95px;
  animation: intro-spark 0.5s cubic-bezier(0.34, 1.56, 0.64, 1) 980ms both;
}

.intro-char {
  display: inline-block;
  opacity: 0;
  animation: intro-char 0.62s cubic-bezier(0.22, 1, 0.36, 1) both;
}

.intro-tag {
  letter-spacing: 0.2em;
  opacity: 0;
  animation: intro-tag 0.9s cubic-bezier(0.22, 1, 0.36, 1) 700ms both;
}

.intro-bar {
  width: 100%;
  background: linear-gradient(90deg, rgba(34, 211, 238, 0.2), #22d3ee 55%, #a78bfa);
  transform-origin: left center;
  animation: intro-bar 1.5s cubic-bezier(0.65, 0, 0.35, 1) 220ms both;
}

.intro-hint {
  animation: intro-fade 0.6s ease-out 900ms both;
}

@keyframes intro-in {
  from {
    opacity: 0;
  }
  to {
    opacity: 1;
  }
}

@keyframes intro-leave {
  0% {
    transform: translateY(0) scale(1);
    border-bottom-left-radius: 0;
    border-bottom-right-radius: 0;
  }
  100% {
    transform: translateY(-102%) scale(1);
    border-bottom-left-radius: 28px;
    border-bottom-right-radius: 28px;
  }
}

@keyframes intro-content-out {
  from {
    opacity: 1;
    transform: translateY(0);
  }
  to {
    opacity: 0;
    transform: translateY(-18px);
  }
}

@keyframes intro-orb-a {
  0% {
    opacity: 0;
    transform: translate3d(-60px, 30px, 0) scale(0.8);
  }
  100% {
    opacity: 1;
    transform: translate3d(0, 0, 0) scale(1);
  }
}

@keyframes intro-orb-b {
  0% {
    opacity: 0;
    transform: translate3d(70px, -20px, 0) scale(0.85);
  }
  100% {
    opacity: 1;
    transform: translate3d(0, 0, 0) scale(1);
  }
}

@keyframes intro-fade {
  from {
    opacity: 0;
  }
  to {
    opacity: 1;
  }
}

@keyframes intro-mark {
  0% {
    opacity: 0;
    transform: scale(0.72) translateY(10px);
    filter: blur(10px);
  }
  100% {
    opacity: 1;
    transform: scale(1) translateY(0);
    filter: blur(0);
  }
}

@keyframes intro-ring {
  0% {
    opacity: 0;
    transform: rotate(0deg) scale(0.9);
  }
  35% {
    opacity: 0.85;
  }
  100% {
    opacity: 0;
    transform: rotate(260deg) scale(1.08);
  }
}

@keyframes intro-draw {
  to {
    stroke-dashoffset: 0;
  }
}

@keyframes intro-spark {
  0% {
    opacity: 0;
    transform: scale(0.2) rotate(-45deg);
  }
  100% {
    opacity: 1;
    transform: scale(1) rotate(0deg);
  }
}

@keyframes intro-char {
  0% {
    opacity: 0;
    transform: translateY(18px) scale(0.96);
    filter: blur(6px);
  }
  100% {
    opacity: 1;
    transform: translateY(0) scale(1);
    filter: blur(0);
  }
}

@keyframes intro-tag {
  0% {
    opacity: 0;
    letter-spacing: 0.08em;
  }
  100% {
    opacity: 1;
    letter-spacing: 0.42em;
  }
}

@keyframes intro-bar {
  0% {
    transform: scaleX(0);
  }
  100% {
    transform: scaleX(1);
  }
}

@media (prefers-reduced-motion: reduce) {
  .intro-root,
  .intro-leave,
  .intro-content-out {
    animation-duration: 0.01s !important;
  }
}
</style>
