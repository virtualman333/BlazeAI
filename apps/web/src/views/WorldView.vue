<template>
  <div class="h-[calc(100vh-4rem)] flex flex-col -m-2">
    <!-- 顶部：提示词与场景生成 -->
    <header class="flex items-center gap-3 pb-3">
      <div>
        <h1 class="text-xl font-semibold text-gray-900">世界模型</h1>
        <p class="text-xs text-gray-500">提示词 → 位姿视图 → 新视角 → 高斯场景 → 网格</p>
      </div>
      <div class="flex-1" />
      <input
        v-model="prompt"
        placeholder="描述想要的世界，例如「黄昏的日式茶室，木格栅、榻榻米与低矮茶台」"
        class="w-[380px] border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-gray-900"
        @keyup.enter="createProject"
      />
      <select v-model="quality" class="border border-gray-300 rounded-md px-2 py-2 text-sm bg-white">
        <option value="draft">草稿</option>
        <option value="refined">精修</option>
      </select>
      <button
        class="px-4 py-2 rounded-md bg-gray-900 text-white text-sm hover:bg-gray-800 disabled:opacity-40"
        :disabled="busy || prompt.trim().length < 2"
        @click="createProject"
      >
        {{ busy ? '处理中…' : '生成场景' }}
      </button>
    </header>

    <div v-if="error" class="mb-2 px-3 py-2 rounded-md bg-red-50 text-xs text-red-700">{{ error }}</div>
    <div v-if="notice" class="mb-2 px-3 py-2 rounded-md bg-emerald-50 text-xs text-emerald-700">{{ notice }}</div>

    <div class="flex-1 flex gap-3 min-h-0">
      <!-- 左：示例 / 项目 / 视图 -->
      <aside class="w-64 flex flex-col gap-3 min-h-0">
        <section class="bg-white border border-gray-200 rounded-lg">
          <div class="px-3 py-2 border-b border-gray-100 flex items-center justify-between">
            <span class="text-xs font-medium text-gray-500">示例模型</span>
            <span class="text-[10px] px-1.5 py-0.5 rounded bg-emerald-50 text-emerald-600">免费</span>
          </div>
          <div class="p-2 space-y-1">
            <button
              v-for="d in demos"
              :key="d.key"
              class="w-full text-left rounded-md border border-gray-200 p-1.5 flex gap-2 items-center hover:border-gray-900 transition-colors"
              :class="busy ? 'opacity-50' : ''"
              :disabled="busy"
              @click="openDemo(d.key)"
            >
              <img
                v-if="d.preview_url"
                :src="assetUrl(d.preview_url)"
                class="w-10 h-7 rounded object-cover bg-gray-100 flex-shrink-0"
                alt=""
              />
              <div
                v-else
                class="w-10 h-7 rounded bg-gradient-to-br from-slate-700 to-slate-500 flex items-center justify-center flex-shrink-0"
              >
                <span class="text-[10px] text-white/80">{{ d.format }}</span>
              </div>
              <div class="min-w-0 flex-1">
                <div class="text-xs font-medium text-gray-800 truncate">{{ d.name }}</div>
                <div class="text-[10px] text-gray-400 truncate">
                  {{ d.view_count ? `${d.view_count} 个输入视角` : d.source || d.tags.join(' · ') }}
                </div>
              </div>
            </button>
            <div v-if="!demos.length" class="text-xs text-gray-400 px-1 py-2">示例加载中…</div>
          </div>
        </section>

        <section class="bg-white border border-gray-200 rounded-lg flex flex-col min-h-0 flex-1">
          <div class="px-3 py-2 border-b border-gray-100 flex items-center justify-between">
            <span class="text-xs font-medium text-gray-500">项目</span>
            <span class="text-[10px] text-gray-400">{{ projects.length }}</span>
          </div>
          <div class="overflow-y-auto flex-1 p-2 space-y-1.5">
            <button
              v-for="p in projects"
              :key="p.id"
              class="w-full text-left rounded-md border p-2 flex gap-2 items-center transition-colors"
              :class="project?.id === p.id ? 'border-gray-900 bg-gray-50' : 'border-gray-200 hover:border-gray-400'"
              @click="openProject(p.id)"
            >
              <img
                v-if="p.preview_url"
                :src="assetUrl(p.preview_url)"
                class="w-12 h-8 rounded object-cover bg-gray-100"
                alt=""
              />
              <div class="min-w-0 flex-1">
                <div class="text-xs font-medium text-gray-800 truncate">{{ p.name }}</div>
                <div class="text-[10px] text-gray-400">{{ p.view_count }} 视图 · v{{ p.revision }}</div>
              </div>
            </button>
            <div v-if="!projects.length" class="text-xs text-gray-400 px-1 py-3">
              还没有项目，先在上方输入提示词生成
            </div>
          </div>
        </section>

        <section v-if="project" class="bg-white border border-gray-200 rounded-lg flex flex-col min-h-0 flex-1">
          <div class="px-3 py-2 border-b border-gray-100 flex items-center justify-between">
            <span class="text-xs font-medium text-gray-500">视图与机位</span>
            <span class="text-[10px] text-gray-400">{{ enabledCount }}/{{ project.views.length }} 启用</span>
          </div>
          <div class="overflow-y-auto flex-1 p-2">
            <div class="space-y-1">
              <label
                v-for="v in project.views"
                :key="v.id"
                class="flex items-center gap-2 px-2 py-1.5 rounded-md cursor-pointer"
                :class="hoverView === v.id ? 'bg-gray-100' : 'hover:bg-gray-50'"
                @mouseenter="hoverView = v.id"
                @mouseleave="hoverView = ''"
              >
                <input
                  type="checkbox"
                  :checked="v.enabled"
                  class="h-3.5 w-3.5 rounded border-gray-300 flex-shrink-0"
                  @change="toggleView(v)"
                />
                <img
                  v-if="v.image_url"
                  :src="assetUrl(v.image_url)"
                  class="w-10 h-6 rounded object-cover bg-gray-100 flex-shrink-0"
                  alt=""
                  loading="lazy"
                />
                <span
                  v-else
                  class="w-1.5 h-1.5 rounded-full flex-shrink-0"
                  :class="v.kind === 'input' ? 'bg-sky-400' : 'bg-amber-400'"
                />
                <span class="text-xs text-gray-700 truncate flex-1">{{ v.label }}</span>
                <button class="text-[10px] text-gray-400 hover:text-gray-900" @click.stop="gotoPose(v.pose)">
                  定位
                </button>
              </label>
            </div>

            <div v-if="project.keyframes.length" class="mt-3 pt-2 border-t border-gray-100">
              <div class="text-[10px] text-gray-400 px-2 mb-1">待生成机位</div>
              <div
                v-for="k in project.keyframes"
                :key="k.id"
                class="flex items-center gap-2 px-2 py-1.5 rounded-md hover:bg-gray-50"
              >
                <span class="w-1.5 h-1.5 rounded-full bg-gray-300 flex-shrink-0" />
                <span class="text-xs text-gray-600 truncate flex-1">{{ k.label }}</span>
                <button class="text-[10px] text-gray-400 hover:text-gray-900" @click="gotoPose(k.pose)">定位</button>
              </div>
            </div>
          </div>
          <div class="p-2 border-t border-gray-100">
            <button
              class="w-full px-2 py-1.5 text-xs rounded-md border border-gray-200 text-gray-700 hover:bg-gray-50"
              @click="addKeyframe"
            >
              当前机位记为机位（免费）
            </button>
          </div>
        </section>
      </aside>

      <!-- 中：视口 -->
      <section class="flex-1 flex flex-col min-w-0">
        <div
          ref="viewportEl"
          class="relative flex-1 rounded-lg overflow-hidden bg-[#0b0f14] border border-gray-800 min-h-0"
        >
          <canvas ref="canvasEl" class="block w-full h-full" />

          <!-- 点云统计 -->
          <div
            v-if="cloud"
            class="absolute top-3 left-3 text-[11px] text-gray-300 bg-black/45 backdrop-blur px-2.5 py-1.5 rounded-md leading-relaxed"
          >
            <div>{{ cloud.source.toLocaleString() }} 点 · {{ cloud.format.toUpperCase() }}</div>
            <div class="text-gray-400">
              渲染 {{ cloud.count.toLocaleString() }} · 半径 {{ cloud.bounds.radius.toFixed(2) }}m
              <span v-if="cloud.bounds.clipped" class="text-amber-300"> · 已裁飞点</span>
            </div>
          </div>
          <!-- 操作提示 -->
          <div
            class="absolute top-3 right-3 text-[11px] text-gray-400 bg-black/40 backdrop-blur px-2.5 py-1.5 rounded-md leading-relaxed"
          >
            <div>拖拽 转向 · WASD 移动 · 滚轮 前后</div>
            <div class="text-gray-500">Shift 加速 · Q/E 升降</div>
          </div>

          <!-- 空态 -->
          <div v-if="!project" class="absolute inset-0 flex flex-col items-center justify-center text-center px-8">
            <div class="text-sm text-gray-300">输入一句提示词，生成一个可漫游的 3D 世界</div>
            <div class="mt-2 text-xs text-gray-500">
              生成后会得到四个输入机位；在任意机位取景后可继续生成新视角
            </div>
            <div class="mt-4 flex items-center gap-2">
              <span class="text-[11px] text-gray-500">或直接点左侧「示例模型」免费体验</span>
              <button
                v-for="d in demos.slice(0, 2)"
                :key="d.key"
                class="text-[11px] px-2 py-1 rounded border border-gray-700 text-gray-300 hover:border-gray-400"
                @click="openDemo(d.key)"
              >
                {{ d.name }}
              </button>
            </div>
          </div>

          <div
            v-if="loadingScene"
            class="absolute inset-0 flex flex-col items-center justify-center gap-3 bg-black/45 text-xs text-gray-200"
          >
            <div>{{ loadingLabel }}</div>
            <div class="w-48 h-1 rounded-full bg-white/15 overflow-hidden">
              <div class="h-full bg-sky-400 transition-[width] duration-200" :style="{ width: `${Math.round(progress * 100)}%` }" />
            </div>
            <div class="text-[11px] text-gray-400">{{ Math.round(progress * 100) }}%</div>
          </div>
        </div>

        <!-- 空间上下文 -->
        <div
          class="mt-2 bg-white border border-gray-200 rounded-lg px-3 py-2 flex items-center gap-4 text-[11px] text-gray-500"
        >
          <div class="font-medium text-gray-700">Spatial Context</div>
          <div>位置 <span class="font-mono text-gray-800">{{ camPos }}</span></div>
          <div>朝向 <span class="font-mono text-gray-800">{{ camYawPitch }}</span></div>
          <div>FOV <span class="font-mono text-gray-800">{{ camFov }}°</span></div>
          <div>视锥内 <span class="font-mono text-gray-800">{{ inFrustum.toLocaleString() }}</span> 点</div>
          <div class="flex-1" />
          <div class="text-gray-400">余额 <span class="font-mono text-gray-800">{{ credits }}</span></div>
        </div>

        <!-- 付费动作 -->
        <div v-if="project" class="mt-2 flex flex-wrap items-center gap-2">
          <button
            class="px-3 py-1.5 text-xs rounded-md border border-gray-300 text-gray-800 hover:bg-gray-50 disabled:opacity-40"
            :disabled="busy || !project.keyframes.length"
            @click="prepareRender"
          >
            生成新视角（{{ project.keyframes.length }} × {{ price('render') }}）
          </button>
          <button
            class="px-3 py-1.5 text-xs rounded-md border border-gray-300 text-gray-800 hover:bg-gray-50 disabled:opacity-40"
            :disabled="busy"
            @click="addOrbit"
          >
            环绕 ×6 机位
          </button>
          <button
            class="px-3 py-1.5 text-xs rounded-md border border-gray-300 text-gray-800 hover:bg-gray-50 disabled:opacity-40"
            :disabled="busy"
            @click="prepareSplats('draft')"
          >
            高斯重建 · 草稿（{{ price('splats_draft') }}）
          </button>
          <button
            class="px-3 py-1.5 text-xs rounded-md border border-gray-300 text-gray-800 hover:bg-gray-50 disabled:opacity-40"
            :disabled="busy"
            @click="prepareSplats('refined')"
          >
            精修（{{ price('splats_refined') }}）
          </button>
          <button
            class="px-3 py-1.5 text-xs rounded-md border border-gray-300 text-gray-800 hover:bg-gray-50 disabled:opacity-40"
            :disabled="busy || !!project.mesh_url"
            @click="prepareMesh"
          >
            {{ project.mesh_url ? '已导出 GLB' : `导出 GLB（${price('mesh')}）` }}
          </button>
          <div class="flex-1" />
          <a
            v-if="project.mesh_url"
            :href="assetUrl(project.mesh_url)"
            download
            class="text-xs text-gray-600 underline hover:text-gray-900"
          >
            下载网格
          </a>
          <button class="text-xs text-gray-400 hover:text-red-600" @click="removeProject">删除项目</button>
        </div>
      </section>
    </div>

    <!-- 费用确认 -->
    <div v-if="pending" class="fixed inset-0 z-40 bg-black/40 flex items-center justify-center p-4">
      <div class="bg-white rounded-xl w-full max-w-sm p-5">
        <h3 class="text-sm font-semibold text-gray-900">{{ pending.title }}</h3>
        <p class="mt-2 text-xs text-gray-500 leading-relaxed">{{ pending.detail }}</p>
        <div class="mt-3 flex items-baseline gap-2">
          <span class="text-2xl font-semibold text-gray-900">{{ pending.cost }}</span>
          <span class="text-xs text-gray-500">积分 · 余额 {{ credits }}</span>
        </div>
        <p v-if="pending.cost > credits" class="mt-2 text-xs text-red-600">积分不足，请先充值</p>
        <div class="mt-4 flex justify-end gap-2">
          <button class="px-3 py-1.5 text-xs rounded-md border border-gray-200 text-gray-600" @click="pending = null">
            取消
          </button>
          <button
            class="px-3 py-1.5 text-xs rounded-md bg-gray-900 text-white disabled:opacity-40"
            :disabled="pending.cost > credits || busy"
            @click="runPending"
          >
            确认支付并执行
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, shallowRef } from 'vue'
import * as THREE from 'three'
import { assetUrl, worldApi } from '@/api/world'
import { loadScene, type SceneCloud } from '@/lib/pointcloud'
import {
  applyPoseToCamera,
  countInFrustum,
  framingPose,
  frustumCorners,
  frustumEdges,
  orbitPoses,
  poseFromCamera,
  quatFromYawPitch,
  yawPitchFromQuat,
} from '@/lib/pose'
import type {
  WorldDemo,
  WorldPose,
  WorldPricing,
  WorldProject,
  WorldProjectSummary,
  WorldView,
} from '@/types/world'

const projects = ref<WorldProjectSummary[]>([])
const demos = ref<WorldDemo[]>([])
const project = ref<WorldProject | null>(null)
const pricing = ref<WorldPricing | null>(null)
const credits = ref(0)
const prompt = ref('')
const quality = ref<'draft' | 'refined'>('draft')
const busy = ref(false)
const loadingScene = ref(false)
const loadingLabel = ref('正在连接场景…')
const progress = ref(0)
const error = ref('')
const notice = ref('')
const hoverView = ref('')

const canvasEl = ref<HTMLCanvasElement | null>(null)
const viewportEl = ref<HTMLElement | null>(null)

const cloud = shallowRef<SceneCloud | null>(null)

const camPos = ref('0.00, 0.00, 0.00')
const camYawPitch = ref('0°, 0°')
const camFov = ref('58.0')
const inFrustum = ref(0)

interface Pending {
  title: string
  detail: string
  cost: number
  run: () => Promise<void>
}
const pending = ref<Pending | null>(null)

const enabledCount = computed(() => project.value?.views.filter((v) => v.enabled).length ?? 0)

function price(key: string): number {
  return pricing.value?.items.find((i) => i.key === key)?.credits ?? 0
}

// ---------------------------------------------------------------- Three.js

let renderer: THREE.WebGLRenderer | null = null
let scene3d: THREE.Scene | null = null
let camera: THREE.PerspectiveCamera | null = null
let cloudObject: THREE.Points | null = null
let helperGroup: THREE.Group | null = null
let frameId = 0
let lastTime = 0
let ro: ResizeObserver | null = null
let readoutAt = 0

const keys = new Set<string>()
let dragging = false
let dragX = 0
let dragY = 0

function initThree() {
  if (!canvasEl.value || !viewportEl.value) return
  renderer = new THREE.WebGLRenderer({ canvas: canvasEl.value, antialias: true })
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
  scene3d = new THREE.Scene()
  scene3d.background = new THREE.Color('#0b0f14')
  camera = new THREE.PerspectiveCamera(58, 1, 0.05, 200)

  helperGroup = new THREE.Group()
  scene3d.add(helperGroup)

  resize()
  ro = new ResizeObserver(() => resize())
  ro.observe(viewportEl.value)

  canvasEl.value.addEventListener('pointerdown', onPointerDown)
  canvasEl.value.addEventListener('pointermove', onPointerMove)
  canvasEl.value.addEventListener('pointerup', onPointerUp)
  canvasEl.value.addEventListener('pointerleave', onPointerUp)
  canvasEl.value.addEventListener('wheel', onWheel, { passive: false })
  window.addEventListener('keydown', onKeyDown)
  window.addEventListener('keyup', onKeyUp)

  lastTime = performance.now()
  frameId = requestAnimationFrame(loop)
}

function resize() {
  if (!renderer || !camera || !viewportEl.value) return
  const w = viewportEl.value.clientWidth
  const h = viewportEl.value.clientHeight
  if (!w || !h) return
  renderer.setSize(w, h, false)
  camera.aspect = w / h
  camera.updateProjectionMatrix()
}

function loop(t: number) {
  frameId = requestAnimationFrame(loop)
  const dt = Math.min(0.05, (t - lastTime) / 1000)
  lastTime = t
  if (!renderer || !scene3d || !camera) return

  moveCamera(dt)
  renderer.render(scene3d, camera)

  if (t - readoutAt > 120) {
    readoutAt = t
    updateReadout()
  }
}

function moveCamera(dt: number) {
  if (!camera) return
  const speed = (keys.has('shift') ? 3.4 : 1.3) * dt
  const forward = new THREE.Vector3(0, 0, -1).applyQuaternion(camera.quaternion)
  const right = new THREE.Vector3(1, 0, 0).applyQuaternion(camera.quaternion)
  const move = new THREE.Vector3()
  if (keys.has('w')) move.add(forward)
  if (keys.has('s')) move.sub(forward)
  if (keys.has('d')) move.add(right)
  if (keys.has('a')) move.sub(right)
  if (keys.has('e')) move.y += 1
  if (keys.has('q')) move.y -= 1
  if (move.lengthSq() > 0) {
    camera.position.addScaledVector(move.normalize(), speed)
  }
}

function updateReadout() {
  if (!camera) return
  camPos.value = `${camera.position.x.toFixed(2)}, ${camera.position.y.toFixed(2)}, ${camera.position.z.toFixed(2)}`
  const { yaw, pitch } = yawPitchFromQuat([
    camera.quaternion.x,
    camera.quaternion.y,
    camera.quaternion.z,
    camera.quaternion.w,
  ])
  camYawPitch.value = `${((yaw * 180) / Math.PI).toFixed(0)}°, ${((pitch * 180) / Math.PI).toFixed(0)}°`
  camFov.value = camera.fov.toFixed(1)
  if (cloud.value) {
    // 视锥内点数抽样统计：几十万点时全量扫会卡住主线程
    const stride = Math.max(1, Math.ceil(cloud.value.count / 150000))
    inFrustum.value = countInFrustum(cloud.value.positions, poseFromCamera(camera), camera.aspect, stride) * stride
  }
}

function onPointerDown(e: PointerEvent) {
  dragging = true
  dragX = e.clientX
  dragY = e.clientY
  ;(e.target as HTMLElement).setPointerCapture?.(e.pointerId)
}

function onPointerMove(e: PointerEvent) {
  if (!dragging || !camera) return
  const dx = e.clientX - dragX
  const dy = e.clientY - dragY
  dragX = e.clientX
  dragY = e.clientY
  const { yaw, pitch } = yawPitchFromQuat([
    camera.quaternion.x,
    camera.quaternion.y,
    camera.quaternion.z,
    camera.quaternion.w,
  ])
  const nextYaw = yaw - dx * 0.0035
  const nextPitch = Math.max(-1.45, Math.min(1.45, pitch - dy * 0.0035))
  camera.quaternion.set(...quatFromYawPitch(nextYaw, nextPitch))
}

function onPointerUp() {
  dragging = false
}

function onWheel(e: WheelEvent) {
  if (!camera) return
  e.preventDefault()
  const forward = new THREE.Vector3(0, 0, -1).applyQuaternion(camera.quaternion)
  camera.position.addScaledVector(forward, -Math.sign(e.deltaY) * 0.18)
}

function onKeyDown(e: KeyboardEvent) {
  const k = e.key.toLowerCase()
  if (e.key === 'Shift') keys.add('shift')
  else if (['w', 'a', 's', 'd', 'q', 'e'].includes(k)) keys.add(k)
}

function onKeyUp(e: KeyboardEvent) {
  if (e.key === 'Shift') keys.delete('shift')
  else keys.delete(e.key.toLowerCase())
}

// ---------------------------------------------------------------- 场景装载

async function openProject(id: number) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try {
    const p = await worldApi.get(id)
    setProject(p)
    await loadCloud(p)
  } catch (e) {
    error.value = msgOf(e)
  } finally {
    busy.value = false
  }
}

function setProject(p: WorldProject) {
  project.value = p
  buildHelpers()
}

async function loadCloud(p: WorldProject) {
  if (!p.scene_url) return
  loadingScene.value = true
  loadingLabel.value = '正在连接场景…'
  progress.value = 0
  try {
    if (cloudObject) cloudObject.visible = false
    const data = await loadScene(
      assetUrl(p.scene_url),
      (r) => {
        progress.value = r
        loadingLabel.value = r >= 1 ? '正在解码点云…' : '正在下载场景点云…'
      },
    )
    cloud.value = data
    attachCloud(data)
    if (camera) {
      // 优先站在场景自己的输入机位上（真实案例就是这样拍的），没有机位才用包围盒取景
      const home = p.views.find((v) => v.enabled) ?? p.views[0]
      applyPoseToCamera(
        camera,
        home ? home.pose : framingPose(data.bounds.center, data.bounds.radius, 58),
      )
    }
    // 对象类示例（单个玩偶 / 蝴蝶）没有自带机位，环绕补四个，后面的流程才走得通
    if (!p.views.length) {
      p.views = orbitPoses(data.bounds.center, data.bounds.radius, 4, 58).map((pose, i) => ({
        id: `v_auto_${i + 1}`,
        label: `环绕 ${i + 1} · 自动`,
        kind: 'input' as const,
        pose,
        image_url: null,
        enabled: true,
        points: 0,
      }))
      buildHelpers()
      if (camera) applyPoseToCamera(camera, p.views[0].pose)
      void persistState()
    }
  } catch (e) {
    error.value = `场景文件不可用（${msgOf(e)}）。可点「高斯重建」按当前视图重算，或改用左侧示例模型。`
  } finally {
    loadingScene.value = false
  }
}

function attachCloud(data: SceneCloud) {
  if (!scene3d) return
  if (cloudObject) {
    scene3d.remove(cloudObject)
    cloudObject.geometry.dispose()
    ;(cloudObject.material as THREE.Material).dispose()
  }
  const geom = new THREE.BufferGeometry()
  geom.setAttribute('position', new THREE.BufferAttribute(data.positions, 3))
  geom.setAttribute('color', new THREE.BufferAttribute(data.colors, 3))
  geom.computeBoundingSphere()
  // 点大小跟随场景尺度，点越密越要小，否则糊成一片色块
  const density = Math.min(1, Math.sqrt(200000 / Math.max(data.count, 1)))
  const size = Math.min(0.04, Math.max(0.003, data.bounds.radius * 0.0032 * density))
  const mat = new THREE.PointsMaterial({
    size,
    vertexColors: true,
    sizeAttenuation: true,
  })
  cloudObject = new THREE.Points(geom, mat)
  scene3d.add(cloudObject)
}

/** 每个启用视图画一个视锥线框；悬停时加亮。 */
function buildHelpers() {
  if (!helperGroup) return
  for (const child of [...helperGroup.children]) {
    helperGroup.remove(child)
    child.traverse((o) => {
      const line = o as THREE.LineSegments
      line.geometry?.dispose?.()
      ;(line.material as THREE.Material | undefined)?.dispose?.()
    })
  }
  const p = project.value
  if (!p || !camera) return
  const aspect = camera.aspect || 1.6
  const addFrustum = (pose: WorldPose, color: string, opacity: number, far: number) => {
    const corners = frustumCorners(pose, aspect, 0.08, far)
    const geom = new THREE.BufferGeometry()
    geom.setAttribute('position', new THREE.Float32BufferAttribute(frustumEdges(corners), 3))
    const mat = new THREE.LineBasicMaterial({ color, transparent: true, opacity })
    helperGroup!.add(new THREE.LineSegments(geom, mat))
  }
  for (const v of p.views) {
    if (!v.enabled) continue
    const active = hoverView.value === v.id
    addFrustum(v.pose, active ? '#ffffff' : v.kind === 'input' ? '#38bdf8' : '#f59e0b', active ? 0.95 : 0.45, 0.9)
  }
  for (const k of p.keyframes) {
    addFrustum(k.pose, '#a3a3a3', 0.35, 0.9)
  }
}

function gotoPose(pose: WorldPose) {
  if (camera) applyPoseToCamera(camera, pose)
}

// ---------------------------------------------------------------- 付费动作

async function createProject() {
  if (busy.value || prompt.value.trim().length < 2) return
  busy.value = true
  error.value = ''
  notice.value = ''
  try {
    const res = await worldApi.create({ prompt: prompt.value.trim(), quality: quality.value })
    credits.value = res.credits
    setProject(res.project)
    await loadCloud(res.project)
    await refreshProjects()
    notice.value = `场景已生成：${res.project.views.length} 个输入机位，消耗 ${res.project.credits_spent} 积分`
  } catch (e) {
    error.value = msgOf(e)
  } finally {
    busy.value = false
  }
}

async function openDemo(key: string) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  notice.value = ''
  try {
    const res = await worldApi.createDemo(key)
    credits.value = res.credits
    setProject(res.project)
    await loadCloud(res.project)
    await refreshProjects()
    notice.value = `已载入示例场景「${res.project.name}」，不消耗积分`
  } catch (e) {
    error.value = msgOf(e)
  } finally {
    busy.value = false
  }
}

function addKeyframe() {
  const p = project.value
  if (!p || !camera) return
  const pose = poseFromCamera(camera)
  p.keyframes = [
    ...p.keyframes,
    {
      id: `k_${Math.random().toString(36).slice(2, 10)}`,
      label: `机位 ${p.keyframes.length + 1}`,
      pose,
      status: 'pending',
    },
  ]
  buildHelpers()
  void persistState()
}

function addOrbit() {
  const p = project.value
  if (!p || !cloud.value) return
  const poses = orbitPoses(cloud.value.bounds.center, cloud.value.bounds.radius, 6, camera?.fov ?? 58)
  const base = p.keyframes.length
  p.keyframes = [
    ...p.keyframes,
    ...poses.map((pose, i) => ({
      id: `k_${Math.random().toString(36).slice(2, 10)}`,
      label: `环绕 ${base + i + 1}`,
      pose,
      status: 'pending' as const,
    })),
  ]
  buildHelpers()
  void persistState()
  notice.value = '已加入 6 个环绕机位，点「生成新视角」提交'
}

function toggleView(v: WorldView) {
  v.enabled = !v.enabled
  buildHelpers()
  void persistState()
}

async function persistState() {
  const p = project.value
  if (!p) return
  try {
    await worldApi.saveState(p.id, { views: p.views, keyframes: p.keyframes })
  } catch (e) {
    error.value = `状态保存失败：${msgOf(e)}`
  }
}

function prepareRender() {
  const p = project.value
  if (!p) return
  const count = p.keyframes.length
  pending.value = {
    title: '生成新视角',
    detail: `在 ${count} 个待生成机位出图并回传深度。上游接入前后端只记录机位与计费，图像由 Atlas 类服务补齐。`,
    cost: price('render') * count,
    run: async () => {
      const res = await worldApi.render(p.id, p.keyframes.map((k) => k.pose))
      credits.value = res.credits
      setProject({ ...res.project, keyframes: [] })
      await worldApi.saveState(res.project.id, { keyframes: [] })
      notice.value = `已提交 ${res.added_views} 个机位`
    },
  }
}

function prepareSplats(q: 'draft' | 'refined') {
  const p = project.value
  if (!p) return
  pending.value = {
    title: q === 'draft' ? '高斯重建 · 草稿' : '高斯重建 · 精修',
    detail:
      q === 'draft'
        ? '用启用中的视图重建一版可漫游点云，约 3.2 万点。'
        : '更高密度重建，约 9.6 万点，表面更干净，耗时更长。',
    cost: price(q === 'draft' ? 'splats_draft' : 'splats_refined'),
    run: async () => {
      const res = await worldApi.splats(
        p.id,
        q,
        p.views.filter((v) => v.enabled).map((v) => v.id),
      )
      credits.value = res.credits
      setProject(res.project)
      await loadCloud(res.project)
      notice.value = `已重建到 v${res.project.revision}`
    },
  }
}

function prepareMesh() {
  const p = project.value
  if (!p) return
  pending.value = {
    title: '导出网格 GLB',
    detail: '把当前高斯场景转成三角网格，可下载后导入 Blender / Three.js。',
    cost: price('mesh'),
    run: async () => {
      const res = await worldApi.mesh(p.id)
      credits.value = res.credits
      setProject(res.project)
      notice.value = '网格已导出，可点「下载网格」'
    },
  }
}

async function runPending() {
  if (!pending.value) return
  const action = pending.value
  pending.value = null
  busy.value = true
  error.value = ''
  notice.value = ''
  try {
    await action.run()
  } catch (e) {
    error.value = msgOf(e)
  } finally {
    busy.value = false
  }
}

async function removeProject() {
  const p = project.value
  if (!p) return
  if (!window.confirm(`删除项目「${p.name}」？已消耗积分不退回。`)) return
  busy.value = true
  try {
    await worldApi.remove(p.id)
    project.value = null
    cloud.value = null
    if (cloudObject && scene3d) {
      scene3d.remove(cloudObject)
      cloudObject = null
    }
    buildHelpers()
    await refreshProjects()
    notice.value = '项目已删除'
  } catch (e) {
    error.value = msgOf(e)
  } finally {
    busy.value = false
  }
}

// ---------------------------------------------------------------- 通用

async function refreshProjects() {
  projects.value = await worldApi.list()
}

function msgOf(e: unknown): string {
  if (e && typeof e === 'object' && 'response' in e) {
    const resp = (e as { response?: { data?: { detail?: string } } }).response
    if (resp?.data?.detail) return resp.data.detail
  }
  return e instanceof Error ? e.message : '请求失败'
}

onMounted(async () => {
  initThree()
  try {
    const [p, list, demoList] = await Promise.all([worldApi.pricing(), worldApi.list(), worldApi.demos()])
    pricing.value = p
    credits.value = p.credits
    projects.value = list
    demos.value = demoList
    if (list.length) await openProject(list[0].id)
  } catch (e) {
    error.value = msgOf(e)
  }
})

onBeforeUnmount(() => {
  cancelAnimationFrame(frameId)
  ro?.disconnect()
  window.removeEventListener('keydown', onKeyDown)
  window.removeEventListener('keyup', onKeyUp)
  cloudObject?.geometry.dispose()
  ;(cloudObject?.material as THREE.Material | undefined)?.dispose()
  renderer?.dispose()
})
</script>
