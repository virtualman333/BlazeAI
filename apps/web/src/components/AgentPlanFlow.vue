<template>
  <div class="plan-flow">
    <div v-if="!steps.length" class="rounded-xl border border-dashed border-gray-200 px-4 py-7 text-center">
      <p class="text-[12px] text-gray-500">还没有执行计划</p>
      <p class="mt-1 text-[11px] text-gray-400">点上方「生成计划」，目标会被拆解成下面的流程节点</p>
    </div>

    <template v-else>
      <div class="flow-canvas">
        <!-- 起点 -->
        <div class="flow-row">
          <div class="terminal-node">
            <svg viewBox="0 0 24 24" class="w-3.5 h-3.5" fill="none">
              <path d="M12 3v3M12 18v3M3 12h3M18 12h3M12 7.5a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" />
            </svg>
            <span>创作目标</span>
          </div>
        </div>

        <template v-for="(step, i) in steps" :key="i">
          <div class="connector" :class="step.use_previous ? 'connector--ref' : ''">
            <span class="connector__line" />
            <span v-if="step.use_previous" class="connector__label">引用上一步产物</span>
            <svg viewBox="0 0 24 24" class="connector__arrow" fill="none">
              <path d="M8 10l4 4 4-4" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
          </div>

          <div class="flow-row">
            <div
              role="button"
              tabindex="0"
              class="step-node w-full text-left cursor-pointer"
              :class="{ 'step-node--active': selected === step }"
              @click="toggle(step)"
              @keydown.enter.prevent="toggle(step)"
              @keydown.space.prevent="toggle(step)"
            >
              <div class="flex items-start gap-2">
                <span class="step-index" :class="meta(step.kind).soft">{{ i + 1 }}</span>
                <span class="step-icon" :class="meta(step.kind).soft">
                  <svg viewBox="0 0 24 24" class="w-3.5 h-3.5" fill="none">
                    <path :d="meta(step.kind).icon" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
                  </svg>
                </span>
                <div class="min-w-0 flex-1">
                  <p class="text-[12.5px] font-medium text-gray-900 truncate">
                    {{ step.title || '未命名步骤' }}
                  </p>
                  <p class="mt-0.5 text-[10.5px] text-gray-400 line-clamp-2">{{ step.prompt }}</p>
                </div>
                <svg viewBox="0 0 24 24" class="w-3.5 h-3.5 text-gray-400 mt-0.5 shrink-0 transition-transform"
                  :class="selected === step ? 'rotate-180' : ''" fill="none">
                  <path d="M8 10l4 4 4-4" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" />
                </svg>
              </div>
              <div class="mt-2 flex items-center gap-1.5 pl-0.5">
                <span class="kind-tag" :class="meta(step.kind).soft">{{ meta(step.kind).label }}</span>
                <span v-if="step.use_previous" class="ref-tag">带参考图</span>
              </div>

              <!-- 点节点展开的内联编辑器 -->
              <div v-if="selected === step" class="step-editor" @click.stop>
                <div class="grid grid-cols-2 gap-2">
                  <label class="block">
                    <span class="editor-label">能力</span>
                    <select v-model="step.kind" class="editor-input h-8">
                      <option v-for="cap in caps" :key="cap.key" :value="cap.key">{{ cap.label }}</option>
                    </select>
                  </label>
                  <label class="block">
                    <span class="editor-label">步骤名</span>
                    <input v-model="step.title" class="editor-input h-8" placeholder="这一步做什么" />
                  </label>
                </div>
                <label class="block mt-2">
                  <span class="editor-label">提示词</span>
                  <textarea v-model="step.prompt" rows="2" class="editor-input py-1.5 leading-relaxed resize-none" placeholder="描述这一步要生成的内容…" />
                </label>
                <div class="mt-2 flex items-center gap-2">
                  <label class="inline-flex items-center gap-1.5 text-[10.5px] text-gray-500 cursor-pointer select-none">
                    <input v-model="step.use_previous" type="checkbox" class="rounded border-gray-300" />
                    把上一步产物作为参考输入
                  </label>
                  <div class="ml-auto flex items-center gap-1">
                    <button type="button" class="editor-btn" title="上移" :disabled="i === 0" @click="move(i, -1)">
                      <svg viewBox="0 0 24 24" class="w-3.5 h-3.5" fill="none"><path d="M12 15l-4-4 4-4" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" /></svg>
                    </button>
                    <button type="button" class="editor-btn" title="下移" :disabled="i === steps.length - 1" @click="move(i, 1)">
                      <svg viewBox="0 0 24 24" class="w-3.5 h-3.5" fill="none"><path d="M12 9l4 4-4 4" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" /></svg>
                    </button>
                    <button type="button" class="editor-btn editor-btn--danger" title="删除这一步" @click="remove(i)">
                      <svg viewBox="0 0 24 24" class="w-3.5 h-3.5" fill="none"><path d="M6 6l12 12M18 6L6 18" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" /></svg>
                    </button>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </template>

        <div class="connector">
          <span class="connector__line" />
          <svg viewBox="0 0 24 24" class="connector__arrow" fill="none">
            <path d="M8 10l4 4 4-4" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" />
          </svg>
        </div>
        <div class="flow-row">
          <div class="terminal-node terminal-node--end">
            <svg viewBox="0 0 24 24" class="w-3.5 h-3.5" fill="none">
              <path d="M4 8l8-4 8 4-8 4-8-4zM4 8v8l8 4 8-4V8M12 12v8" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" />
            </svg>
            <span>生成产物</span>
          </div>
        </div>
      </div>

      <button type="button" class="add-step" @click="addStep">
        <span class="text-[15px] leading-none">＋</span> 插入一步
      </button>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import type { AgentPlanStep } from '@/api/agents'

const steps = defineModel<AgentPlanStep[]>('steps', { required: true })

interface Cap {
  key: AgentPlanStep['kind']
  label: string
  icon: string
  soft: string
}

const caps: Cap[] = [
  {
    key: 'image', label: '图片',
    icon: 'M3 5h18v14H3z M3 16l5-5 4 4 3-3 6 6 M16 8.5a1 1 0 1 0 0 2 1 1 0 0 0 0-2',
    soft: 'bg-violet-50 text-violet-600 ring-violet-200/70',
  },
  {
    key: 'video', label: '视频',
    icon: 'M3 6h18v12H3z M8 6v12M16 6v12M3 10h5M3 14h5M16 10h5M16 14h5',
    soft: 'bg-rose-50 text-rose-600 ring-rose-200/70',
  },
  {
    key: 'image3d', label: '3D 模型',
    icon: 'M12 3l9 5v8l-9 5-9-5V8z M3 8l9 5 9-5M12 13v8',
    soft: 'bg-cyan-50 text-cyan-600 ring-cyan-200/70',
  },
  {
    key: 'world', label: '可漫游场景',
    icon: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z M3 12h18 M12 3c2.5 2.6 3.8 5.7 3.8 9S14.5 18.4 12 21 M12 3C9.5 5.6 8.2 8.7 8.2 12s1.3 6.4 3.8 9',
    soft: 'bg-emerald-50 text-emerald-600 ring-emerald-200/70',
  },
]

function meta(kind: string): Cap {
  return caps.find((c) => c.key === kind) ?? caps[0]
}

const selected = ref<AgentPlanStep | null>(null)

function toggle(step: AgentPlanStep) {
  selected.value = selected.value === step ? null : step
}

function addStep() {
  steps.value = [
    ...steps.value,
    { kind: 'image', title: '', prompt: '', use_previous: steps.value.length > 0 },
  ]
  selected.value = steps.value[steps.value.length - 1]
}

function remove(i: number) {
  steps.value = steps.value.filter((_, idx) => idx !== i)
  if (selected.value && !steps.value.includes(selected.value)) selected.value = null
}

function move(i: number, delta: number) {
  const j = i + delta
  if (j < 0 || j >= steps.value.length) return
  const next = steps.value.slice()
  ;[next[i], next[j]] = [next[j], next[i]]
  steps.value = next
}
</script>

<style scoped>
.flow-canvas {
  padding: 14px 12px;
  border: 1px solid rgb(var(--c-gray-200) / 0.8);
  border-radius: 12px;
  background-color: rgb(var(--c-gray-50));
  background-image: radial-gradient(rgb(var(--c-gray-300) / 0.6) 0.8px, transparent 0.8px);
  background-size: 15px 15px;
}
.flow-row {
  display: flex;
  justify-content: center;
}
.terminal-node {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 12px;
  border: 1px dashed rgb(var(--c-gray-300));
  border-radius: 999px;
  background: rgb(var(--c-white));
  color: rgb(var(--c-gray-500));
  font-size: 11px;
}
.terminal-node--end {
  border-style: solid;
  background: rgb(var(--c-gray-900));
  border-color: rgb(var(--c-gray-900));
  color: rgb(var(--c-white));
}
.connector {
  position: relative;
  height: 30px;
  display: flex;
  justify-content: center;
}
.connector__line {
  width: 1px;
  height: 100%;
  background: rgb(var(--c-gray-300));
}
.connector--ref .connector__line {
  background: rgb(var(--c-violet-600) / 0.6);
}
.connector__arrow {
  position: absolute;
  bottom: 0;
  width: 12px;
  height: 12px;
  color: rgb(var(--c-gray-400));
}
.connector--ref .connector__arrow {
  color: rgb(var(--c-violet-600));
}
.connector__label {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  padding: 1px 5px;
  font-size: 9.5px;
  white-space: nowrap;
  color: rgb(var(--c-violet-600));
  background: rgb(var(--c-white));
  border-radius: 4px;
}
.step-node {
  position: relative;
  display: block;
  cursor: pointer;
  padding: 9px 10px;
  border: 1px solid rgb(var(--c-gray-200) / 0.9);
  border-radius: 10px;
  background: rgb(var(--c-white));
  box-shadow: 0 1px 2px rgb(var(--c-gray-900) / 0.03);
  transition: border-color .18s, box-shadow .18s, transform .18s;
}
.step-node:hover {
  border-color: rgb(var(--c-gray-400));
}
.step-node--active {
  border-color: rgb(var(--c-gray-900));
  box-shadow: 0 0 0 3px rgb(var(--c-gray-900) / 0.05);
}
.step-index {
  flex: none;
  width: 19px;
  height: 19px;
  border-radius: 7px;
  display: grid;
  place-items: center;
  font-size: 10px;
  font-weight: 600;
  box-shadow: inset 0 0 0 1px;
}
.step-icon {
  flex: none;
  width: 19px;
  height: 19px;
  border-radius: 7px;
  display: grid;
  place-items: center;
  box-shadow: inset 0 0 0 1px;
}
.kind-tag, .ref-tag {
  font-size: 10px;
  line-height: 1;
  padding: 3px 6px;
  border-radius: 5px;
  box-shadow: inset 0 0 0 1px;
}
.ref-tag {
  color: rgb(var(--c-gray-500));
  background: rgb(var(--c-gray-100));
  box-shadow: none;
}
.step-editor {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px dashed rgb(var(--c-gray-200));
  cursor: default;
}
.editor-label {
  display: block;
  margin-bottom: 4px;
  font-size: 10px;
  color: rgb(var(--c-gray-400));
}
.editor-input {
  width: 100%;
  padding: 0 8px;
  border: 1px solid rgb(var(--c-gray-200));
  border-radius: 6px;
  background: rgb(var(--c-white));
  color: rgb(var(--c-gray-900));
  font-size: 11.5px;
  outline: none;
}
.editor-input:focus {
  border-color: rgb(var(--c-gray-900));
}
.editor-btn {
  width: 22px;
  height: 22px;
  display: grid;
  place-items: center;
  border: 1px solid rgb(var(--c-gray-200));
  border-radius: 5px;
  color: rgb(var(--c-gray-500));
}
.editor-btn:hover:not(:disabled) {
  color: rgb(var(--c-gray-900));
  background: rgb(var(--c-gray-50));
}
.editor-btn:disabled {
  opacity: .35;
  cursor: not-allowed;
}
.editor-btn--danger:hover {
  color: rgb(var(--c-red-600));
  background: rgb(var(--c-red-50));
  border-color: rgb(var(--c-red-200));
}
.add-step {
  margin-top: 8px;
  width: 100%;
  height: 30px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 5px;
  border: 1px dashed rgb(var(--c-gray-300));
  border-radius: 8px;
  color: rgb(var(--c-gray-500));
  font-size: 11.5px;
}
.add-step:hover {
  border-color: rgb(var(--c-gray-900));
  color: rgb(var(--c-gray-900));
}
</style>
