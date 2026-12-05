<template>
  <div class="grid grid-cols-1 xl:grid-cols-[1fr_320px] gap-4">
    <!-- 字段编辑器 -->
    <div class="space-y-2.5">
      <div
        v-for="(row, index) in rows"
        :key="row.uid"
        class="border border-gray-200 rounded-lg bg-white"
      >
        <!-- 字段头 -->
        <div class="flex items-center gap-2 px-3 py-2">
          <span class="text-[10px] px-1.5 py-0.5 rounded bg-gray-100 text-gray-500 shrink-0">{{ index + 1 }}</span>
          <span class="text-[10px] px-1.5 py-0.5 rounded shrink-0" :class="typeClass(row.field.type)">
            {{ typeLabel(row.field.type) }}
          </span>
          <div class="min-w-0 flex-1">
            <p class="text-sm text-gray-800 truncate">
              {{ row.field.label || '未命名字段' }}
              <span v-if="row.field.required" class="text-red-500">*</span>
            </p>
            <p class="text-[11px] text-gray-400 truncate">key: {{ row.field.key || '—' }}</p>
          </div>
          <button
            class="text-xs text-gray-400 hover:text-gray-700 px-1"
            :disabled="index === 0"
            :class="index === 0 ? 'opacity-30' : ''"
            title="上移"
            @click="move(index, -1)"
          >
            ↑
          </button>
          <button
            class="text-xs text-gray-400 hover:text-gray-700 px-1"
            :disabled="index === rows.length - 1"
            :class="index === rows.length - 1 ? 'opacity-30' : ''"
            title="下移"
            @click="move(index, 1)"
          >
            ↓
          </button>
          <button class="text-xs text-gray-500 hover:text-gray-900 px-1" @click="toggle(row.uid)">
            {{ expanded.has(row.uid) ? '收起' : '编辑' }}
          </button>
          <button class="text-xs text-red-500 hover:text-red-600 px-1" @click="remove(index)">删除</button>
        </div>

        <!-- 字段详情 -->
        <div v-if="expanded.has(row.uid)" class="px-3 pb-3 pt-1 border-t border-gray-100 space-y-3">
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-[11px] text-gray-500 mb-1">字段标识 key *</label>
              <input
                v-model="row.field.key"
                placeholder="如 size"
                class="w-full border rounded-md px-2.5 py-1.5 text-sm"
                :class="keyIssue(row) ? 'border-red-300' : 'border-gray-300'"
                @input="commit"
              />
              <p v-if="keyIssue(row)" class="mt-1 text-[11px] text-red-600">{{ keyIssue(row) }}</p>
            </div>
            <div>
              <label class="block text-[11px] text-gray-500 mb-1">显示名称 *</label>
              <input
                v-model="row.field.label"
                placeholder="如 输出规格"
                class="w-full border rounded-md px-2.5 py-1.5 text-sm"
                :class="!row.field.label ? 'border-red-300' : 'border-gray-300'"
                @input="commit"
              />
            </div>
          </div>

          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-[11px] text-gray-500 mb-1">控件类型</label>
              <select
                :value="row.field.type"
                class="w-full border border-gray-300 rounded-md px-2.5 py-1.5 text-sm bg-white"
                @change="changeType(row, ($event.target as HTMLSelectElement).value as FieldType)"
              >
                <option v-for="t in TYPE_OPTIONS" :key="t.value" :value="t.value">{{ t.label }}</option>
              </select>
            </div>
            <div class="flex items-end pb-1.5">
              <label class="flex items-center gap-2 text-sm text-gray-700 cursor-pointer">
                <input
                  :checked="row.field.required"
                  type="checkbox"
                  class="h-4 w-4 rounded border-gray-300"
                  @change="setProp(row, 'required', ($event.target as HTMLInputElement).checked)"
                />
                必填
              </label>
            </div>
          </div>

          <!-- 占位与帮助 -->
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-[11px] text-gray-500 mb-1">占位提示</label>
              <input
                :value="row.field.placeholder ?? ''"
                placeholder="输入框内的提示文案"
                class="w-full border border-gray-300 rounded-md px-2.5 py-1.5 text-sm"
                @input="setProp(row, 'placeholder', ($event.target as HTMLInputElement).value || undefined)"
              />
            </div>
            <div>
              <label class="block text-[11px] text-gray-500 mb-1">帮助说明</label>
              <input
                :value="row.field.help ?? ''"
                placeholder="字段下方的小字说明"
                class="w-full border border-gray-300 rounded-md px-2.5 py-1.5 text-sm"
                @input="setProp(row, 'help', ($event.target as HTMLInputElement).value || undefined)"
              />
            </div>
          </div>

          <!-- 默认值 -->
          <div>
            <label class="block text-[11px] text-gray-500 mb-1">默认值</label>
            <label v-if="row.field.type === 'switch'" class="flex items-center gap-2 text-sm text-gray-700">
              <input
                :checked="Boolean(row.field.default)"
                type="checkbox"
                class="h-4 w-4 rounded border-gray-300"
                @change="setProp(row, 'default', ($event.target as HTMLInputElement).checked)"
              />
              默认开启
            </label>
            <select
              v-else-if="row.field.type === 'select'"
              :value="String(row.field.default ?? '')"
              class="w-full border border-gray-300 rounded-md px-2.5 py-1.5 text-sm bg-white"
              @change="setSelectDefault(row, ($event.target as HTMLSelectElement).value)"
            >
              <option value="">不设置默认值</option>
              <option v-for="opt in row.field.options ?? []" :key="String(opt.value)" :value="String(opt.value)">
                {{ opt.label }}（{{ opt.value }}）
              </option>
            </select>
            <input
              v-else-if="row.field.type === 'number' || row.field.type === 'slider'"
              :value="row.field.default as number"
              type="number"
              placeholder="不填则为空"
              class="w-full border border-gray-300 rounded-md px-2.5 py-1.5 text-sm"
              @input="setNumberDefault(row, $event)"
            />
            <input
              v-else
              :value="String(row.field.default ?? '')"
              type="text"
              placeholder="不填则为空"
              class="w-full border border-gray-300 rounded-md px-2.5 py-1.5 text-sm"
              @input="setProp(row, 'default', ($event.target as HTMLInputElement).value || undefined)"
            />
          </div>

          <!-- 数值范围 -->
          <div v-if="row.field.type === 'number' || row.field.type === 'slider'" class="grid grid-cols-3 gap-3">
            <div>
              <label class="block text-[11px] text-gray-500 mb-1">最小值</label>
              <input
                :value="row.field.min as number"
                type="number"
                class="w-full border border-gray-300 rounded-md px-2.5 py-1.5 text-sm"
                @input="setNumberProp(row, 'min', $event)"
              />
            </div>
            <div>
              <label class="block text-[11px] text-gray-500 mb-1">最大值</label>
              <input
                :value="row.field.max as number"
                type="number"
                class="w-full border border-gray-300 rounded-md px-2.5 py-1.5 text-sm"
                @input="setNumberProp(row, 'max', $event)"
              />
            </div>
            <div>
              <label class="block text-[11px] text-gray-500 mb-1">步长</label>
              <input
                :value="row.field.step as number"
                type="number"
                class="w-full border border-gray-300 rounded-md px-2.5 py-1.5 text-sm"
                @input="setNumberProp(row, 'step', $event)"
              />
            </div>
          </div>

          <!-- 选项 -->
          <div v-if="row.field.type === 'select'">
            <div class="flex items-center justify-between mb-1">
              <label class="text-[11px] text-gray-500">下拉选项</label>
              <button class="text-[11px] text-gray-600 hover:text-gray-900" @click="addOption(row)">+ 添加选项</button>
            </div>
            <div class="space-y-1.5">
              <div v-for="(opt, oi) in row.field.options ?? []" :key="oi" class="flex items-center gap-1.5">
                <input
                  :value="opt.label"
                  placeholder="显示文案"
                  class="flex-1 border border-gray-300 rounded-md px-2 py-1 text-xs"
                  @input="setOption(row, oi, 'label', ($event.target as HTMLInputElement).value)"
                />
                <input
                  :value="String(opt.value)"
                  placeholder="提交值"
                  class="flex-1 border border-gray-300 rounded-md px-2 py-1 text-xs"
                  @input="setOption(row, oi, 'value', ($event.target as HTMLInputElement).value)"
                />
                <button class="text-[11px] text-red-500 hover:text-red-600 px-1" @click="removeOption(row, oi)">删除</button>
              </div>
              <p v-if="!(row.field.options ?? []).length" class="text-[11px] text-gray-400">尚未添加选项，下拉框将为空</p>
            </div>
          </div>
        </div>
      </div>

      <div class="flex items-center gap-2">
        <select v-model="newType" class="border border-gray-300 rounded-md px-2.5 py-1.5 text-sm bg-white">
          <option v-for="t in TYPE_OPTIONS" :key="t.value" :value="t.value">{{ t.label }}</option>
        </select>
        <button
          class="px-3 py-1.5 text-sm rounded-md border border-gray-300 text-gray-700 hover:bg-gray-50"
          @click="addField"
        >
          + 添加字段
        </button>
        <span class="text-[11px] text-gray-400">未配置时按模型类型使用通用表单</span>
      </div>
    </div>

    <!-- 实时预览 -->
    <div class="border border-gray-200 rounded-lg bg-gray-50/60 p-3 self-start sticky top-0">
      <div class="flex items-center justify-between mb-2">
        <span class="text-[11px] font-medium text-gray-500">表单预览</span>
        <span class="text-[10px] text-gray-400">{{ rows.length }} 个字段</span>
      </div>
      <div class="bg-white border border-gray-200 rounded-md p-3">
        <ModelForm v-if="previewSpec.fields.length" :spec="previewSpec" v-model="previewValues" />
        <p v-else class="text-xs text-gray-400 py-6 text-center">添加字段后在此预览</p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import ModelForm from '@/components/ModelForm.vue'
import { defaultValues } from '@/config/models'
import type { FieldType, FormField, ModelSpec, SelectOption } from '@/types/model'

interface Row {
  uid: number
  field: FormField
}

const props = defineProps<{ modelValue: FormField[] }>()
const emit = defineEmits<{
  'update:modelValue': [value: FormField[]]
  'update:valid': [value: boolean]
}>()

const TYPE_OPTIONS: { value: FieldType; label: string }[] = [
  { value: 'textarea', label: '多行文本' },
  { value: 'text', label: '单行文本' },
  { value: 'select', label: '下拉选择' },
  { value: 'number', label: '数字' },
  { value: 'slider', label: '滑块' },
  { value: 'switch', label: '开关' },
]

let uidSeed = 0
const rows = ref<Row[]>([])
const expanded = ref<Set<number>>(new Set())
const newType = ref<FieldType>('select')
const previewValues = ref<Record<string, string | number | boolean>>({})

function clone(fields: FormField[]): Row[] {
  return (fields ?? []).map((f) => ({ uid: ++uidSeed, field: JSON.parse(JSON.stringify(f)) }))
}

function reset(fields: FormField[]) {
  rows.value = clone(fields)
  expanded.value = new Set(rows.value.slice(0, 1).map((r) => r.uid))
  syncPreview()
}

watch(
  () => props.modelValue,
  (value) => {
    // 外部整体替换时同步（避免自身 emit 回环）
    if (JSON.stringify(value ?? []) !== JSON.stringify(rows.value.map((r) => r.field))) {
      reset(value ?? [])
    }
  },
  { immediate: true, deep: true },
)

const errors = computed(() => {
  const list: string[] = []
  const keys = new Set<string>()
  for (const row of rows.value) {
    if (!row.field.key?.trim()) list.push('存在未填写 key 的字段')
    else if (keys.has(row.field.key)) list.push(`字段 key 重复：${row.field.key}`)
    else keys.add(row.field.key)
    if (!row.field.label?.trim()) list.push('存在未填写显示名称的字段')
    if (row.field.type === 'select' && !(row.field.options ?? []).length) {
      list.push(`下拉字段「${row.field.label || row.field.key}」缺少选项`)
    }
  }
  return list
})

watch(errors, (list) => emit('update:valid', list.length === 0), { immediate: true })

const previewSpec = computed<ModelSpec>(() => ({
  id: 'schema-preview',
  label: '表单预览',
  provider: 'preview',
  kind: 'image',
  description: '',
  fields: rows.value.map((r) => r.field),
}))

function syncPreview() {
  previewValues.value = defaultValues(previewSpec.value)
}

function commit() {
  emit('update:modelValue', rows.value.map((r) => JSON.parse(JSON.stringify(r.field))))
  syncPreview()
}

function typeLabel(type: FieldType) {
  return TYPE_OPTIONS.find((t) => t.value === type)?.label ?? type
}

function typeClass(type: FieldType) {
  return {
    textarea: 'bg-blue-50 text-blue-600',
    text: 'bg-sky-50 text-sky-600',
    select: 'bg-violet-50 text-violet-600',
    number: 'bg-amber-50 text-amber-700',
    slider: 'bg-orange-50 text-orange-600',
    switch: 'bg-green-50 text-green-600',
  }[type]
}

function keyIssue(row: Row): string {
  if (!row.field.key?.trim()) return 'key 必填'
  const duplicated = rows.value.filter((r) => r.field.key === row.field.key).length > 1
  return duplicated ? 'key 重复' : ''
}

function toggle(uid: number) {
  const next = new Set(expanded.value)
  if (next.has(uid)) next.delete(uid)
  else next.add(uid)
  expanded.value = next
}

function move(index: number, delta: number) {
  const target = index + delta
  if (target < 0 || target >= rows.value.length) return
  const list = [...rows.value]
  const [item] = list.splice(index, 1)
  list.splice(target, 0, item)
  rows.value = list
  commit()
}

function remove(index: number) {
  rows.value = rows.value.filter((_, i) => i !== index)
  commit()
}

function addField() {
  const type = newType.value
  const base = Date.now().toString(36).slice(-4)
  const field: FormField = {
    key: `${type}_${base}`,
    label: TYPE_OPTIONS.find((t) => t.value === type)?.label ?? '新字段',
    type,
  }
  if (type === 'switch') field.default = false
  if (type === 'number' || type === 'slider') {
    field.min = 0
    field.max = type === 'slider' ? 1 : 100
    field.step = type === 'slider' ? 0.05 : 1
    field.default = 0
  }
  if (type === 'select') field.options = [{ label: '选项一', value: 'option1' }]

  const row = { uid: ++uidSeed, field }
  rows.value = [...rows.value, row]
  expanded.value = new Set([...expanded.value, row.uid])
  commit()
}

function setProp(row: Row, key: keyof FormField, value: unknown) {
  ;(row.field as unknown as Record<string, unknown>)[key] = value
  commit()
}

function setNumberProp(row: Row, key: keyof FormField, event: Event) {
  const raw = (event.target as HTMLInputElement).value
  setProp(row, key, raw === '' ? undefined : Number(raw))
}

function setNumberDefault(row: Row, event: Event) {
  const raw = (event.target as HTMLInputElement).value
  setProp(row, 'default', raw === '' ? undefined : Number(raw))
}

function setSelectDefault(row: Row, raw: string) {
  const opt = (row.field.options ?? []).find((o) => String(o.value) === raw)
  setProp(row, 'default', opt ? opt.value : undefined)
}

function changeType(row: Row, type: FieldType) {
  row.field.type = type
  if (type === 'select' && !(row.field.options ?? []).length) {
    row.field.options = [{ label: '选项一', value: 'option1' }]
    row.field.default = 'option1'
  }
  if (type === 'switch') row.field.default = Boolean(row.field.default)
  commit()
}

function addOption(row: Row) {
  const options: SelectOption[] = [...(row.field.options ?? [])]
  options.push({ label: `选项 ${options.length + 1}`, value: `option${options.length + 1}` })
  row.field.options = options
  commit()
}

function removeOption(row: Row, index: number) {
  row.field.options = (row.field.options ?? []).filter((_, i) => i !== index)
  commit()
}

function setOption(row: Row, index: number, key: 'label' | 'value', value: string) {
  const options = [...(row.field.options ?? [])]
  if (!options[index]) return
  options[index] = { ...options[index], [key]: value }
  row.field.options = options
  commit()
}
</script>
