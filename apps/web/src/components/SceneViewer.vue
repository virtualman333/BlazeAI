<template>
  <div ref="container" class="w-full h-full bg-gradient-to-b from-slate-900 to-slate-800 rounded-lg overflow-hidden relative">
    <div v-if="!objects.length" class="absolute inset-0 flex flex-col items-center justify-center text-slate-400 pointer-events-none">
      <div class="text-4xl mb-3">◈</div>
      <p class="text-sm">场景预览</p>
      <p class="mt-1 text-xs text-slate-500">生成后将在此显示 3D 场景</p>
    </div>
    <div class="absolute bottom-3 left-3 text-[10px] text-slate-500 pointer-events-none">
      拖拽旋转 · 滚轮缩放 · 右键平移
    </div>
  </div>
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import type { SceneObject } from '@/types/agent'

const props = defineProps<{ objects: SceneObject[] }>()

const container = ref<HTMLElement | null>(null)
let renderer: THREE.WebGLRenderer | null = null
let scene: THREE.Scene | null = null
let camera: THREE.PerspectiveCamera | null = null
let controls: OrbitControls | null = null
let animationId = 0
let objectGroup: THREE.Group | null = null
let resizeObserver: ResizeObserver | null = null

function init() {
  if (!container.value) return
  const el = container.value
  scene = new THREE.Scene()
  scene.background = new THREE.Color('#0f172a')

  camera = new THREE.PerspectiveCamera(50, el.clientWidth / Math.max(1, el.clientHeight), 0.1, 1000)
  camera.position.set(6, 5, 8)

  renderer = new THREE.WebGLRenderer({ antialias: true })
  renderer.setSize(el.clientWidth, el.clientHeight)
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
  el.appendChild(renderer.domElement)

  controls = new OrbitControls(camera, renderer.domElement)
  controls.enableDamping = true
  controls.target.set(0, 0.5, 0)

  scene.add(new THREE.AmbientLight(0xffffff, 0.7))
  const dir = new THREE.DirectionalLight(0xffffff, 1.2)
  dir.position.set(5, 10, 5)
  scene.add(dir)

  const grid = new THREE.GridHelper(20, 20, 0x475569, 0x1e293b)
  scene.add(grid)

  objectGroup = new THREE.Group()
  scene.add(objectGroup)

  const animate = () => {
    animationId = requestAnimationFrame(animate)
    controls?.update()
    renderer?.render(scene!, camera!)
  }
  animate()

  resizeObserver = new ResizeObserver(() => {
    if (!renderer || !camera || !container.value) return
    const w = container.value.clientWidth
    const h = Math.max(1, container.value.clientHeight)
    renderer.setSize(w, h)
    camera.aspect = w / h
    camera.updateProjectionMatrix()
  })
  resizeObserver.observe(el)
}

function addPlaceholder(obj: SceneObject, index: number) {
  if (!objectGroup) return
  const hue = (index * 0.18) % 1
  const color = new THREE.Color().setHSL(hue, 0.55, 0.5)
  const geo = new THREE.BoxGeometry(0.9, 0.9, 0.9)
  const mat = new THREE.MeshStandardMaterial({ color, roughness: 0.6, metalness: 0.1 })
  const mesh = new THREE.Mesh(geo, mat)
  const pos = obj.position?.length === 3 ? obj.position : [index * 1.2, 0.5, 0]
  const rot = obj.rotation?.length === 3 ? obj.rotation : [0, 0, 0]
  mesh.position.set(pos[0], pos[1], pos[2])
  mesh.rotation.set(rot[0], rot[1], rot[2])
  const scale = obj.scale?.length === 3 ? obj.scale : [1, 1, 1]
  mesh.scale.set(scale[0], scale[1], scale[2])
  objectGroup.add(mesh)
}

function rebuild() {
  if (!objectGroup) return
  while (objectGroup.children.length) {
    const child = objectGroup.children[0] as THREE.Mesh
    objectGroup.remove(child)
    child.geometry?.dispose()
    if (child.material) {
      const mats = Array.isArray(child.material) ? child.material : [child.material]
      mats.forEach((m) => m.dispose())
    }
  }
  const loader = new GLTFLoader()
  props.objects.forEach((obj, index) => {
    if (!obj.url) {
      addPlaceholder(obj, index)
      return
    }
    loader.load(
      obj.url,
      (gltf) => {
        const model = gltf.scene
        const pos = obj.position?.length === 3 ? obj.position : [0, 0, 0]
        const rot = obj.rotation?.length === 3 ? obj.rotation : [0, 0, 0]
        model.position.set(pos[0], pos[1], pos[2])
        model.rotation.set(rot[0], rot[1], rot[2])
        const scale = obj.scale?.length === 3 ? obj.scale : [1, 1, 1]
        model.scale.set(scale[0], scale[1], scale[2])
        objectGroup?.add(model)
      },
      undefined,
      () => addPlaceholder(obj, index),
    )
  })
}

watch(() => props.objects, rebuild, { deep: true })

onMounted(init)
onBeforeUnmount(() => {
  cancelAnimationFrame(animationId)
  resizeObserver?.disconnect()
  controls?.dispose()
  renderer?.dispose()
  if (renderer?.domElement.parentElement === container.value) {
    container.value?.removeChild(renderer.domElement)
  }
})
</script>
