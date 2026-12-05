<template>
  <div class="space-y-4">
    <div v-for="field in spec.fields" :key="field.key">
      <label class="block text-[11.5px] font-medium text-gray-600 mb-1.5">
        {{ field.label }}<span v-if="field.required" class="text-red-500 ml-0.5">*</span>
      </label>

      <textarea
        v-if="field.type === 'textarea'"
        :value="String(modelValue[field.key] ?? '')"
        :placeholder="field.placeholder"
        rows="5"
        class="w-full resize-y rounded-lg border border-gray-200 bg-white px-3.5 py-3 text-[13px] leading-relaxed text-gray-900 placeholder:text-gray-400 outline-none transition-all focus:border-gray-900 focus:ring-4 focus:ring-gray-900/[0.06]"
        @input="update(field.key, ($event.target as HTMLTextAreaElement).value)"
      />

      <input
        v-else-if="field.type === 'text'"
        :value="String(modelValue[field.key] ?? '')"
        :placeholder="field.placeholder"
        type="text"
        class="w-full h-11 rounded-lg border border-gray-200 bg-white px-3.5 text-[13px] text-gray-900 placeholder:text-gray-400 outline-none transition-all focus:border-gray-900 focus:ring-4 focus:ring-gray-900/[0.06]"
        @input="update(field.key, ($event.target as HTMLInputElement).value)"
      />

      <select
        v-else-if="field.type === 'select'"
        :value="modelValue[field.key]"
        class="w-full h-11 appearance-none rounded-lg border border-gray-200 bg-white pl-3.5 pr-9 text-[13px] text-gray-900 outline-none transition-all focus:border-gray-900 focus:ring-4 focus:ring-gray-900/[0.06]"
        style="
          background-image: url('data:image/svg+xml;utf8,<svg xmlns=%22http://www.w3.org/2000/svg%22 width=%2216%22 height=%2216%22 viewBox=%220 0 24 24%22 fill=%22none%22 stroke=%22%239ca3af%22 stroke-width=%222%22 stroke-linecap=%22round%22 stroke-linejoin=%22round%22><path d=%22m6 9 6 6 6-6%22/></svg>');
          background-repeat: no-repeat;
          background-position: right 12px center;
        "
        @change="update(field.key, parseSelect($event, field))"
      >
        <option v-for="opt in field.options" :key="String(opt.value)" :value="opt.value">
          {{ opt.label }}
        </option>
      </select>

      <div v-else-if="field.type === 'slider'" class="flex items-center gap-3 h-11">
        <input
          type="range"
          :min="field.min ?? 0"
          :max="field.max ?? 1"
          :step="field.step ?? 0.05"
          :value="modelValue[field.key]"
          class="flex-1 accent-gray-900"
          @input="update(field.key, Number(($event.target as HTMLInputElement).value))"
        />
        <span class="w-10 text-right text-[12.5px] font-mono text-gray-600 tabular-nums">{{ modelValue[field.key] }}</span>
      </div>

      <input
        v-else-if="field.type === 'number'"
        :value="modelValue[field.key]"
        type="number"
        :min="field.min"
        :max="field.max"
        class="w-full h-11 rounded-lg border border-gray-200 bg-white px-3.5 text-[13px] text-gray-900 outline-none transition-all focus:border-gray-900 focus:ring-4 focus:ring-gray-900/[0.06]"
        @input="update(field.key, Number(($event.target as HTMLInputElement).value))"
      />

      <label v-else-if="field.type === 'switch'" class="flex items-center gap-2 h-11 cursor-pointer">
        <input
          type="checkbox"
          :checked="Boolean(modelValue[field.key])"
          class="h-4 w-4 rounded border-gray-300 accent-gray-900"
          @change="update(field.key, ($event.target as HTMLInputElement).checked)"
        />
        <span class="text-[13px] text-gray-700">启用</span>
      </label>

      <p v-if="field.help" class="mt-1 text-[10.5px] text-gray-400">{{ field.help }}</p>

      <slot name="after-field" :field="field" />
    </div>
  </div>
</template>

<script setup lang="ts">
import type { FormField, ModelSpec } from '@/types/model'

const props = defineProps<{
  spec: ModelSpec
  modelValue: Record<string, string | number | boolean>
}>()

const emit = defineEmits<{
  'update:modelValue': [value: Record<string, string | number | boolean>]
}>()

function update(key: string, value: string | number | boolean) {
  emit('update:modelValue', { ...props.modelValue, [key]: value })
}

function parseSelect(event: Event, field: FormField): string | number {
  const raw = (event.target as HTMLSelectElement).value
  const opt = field.options?.find((o) => String(o.value) === raw)
  return opt?.value ?? raw
}
</script>
