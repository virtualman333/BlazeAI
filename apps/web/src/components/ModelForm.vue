<template>
  <div class="space-y-4">
    <div v-for="field in spec.fields" :key="field.key">
      <label class="block text-sm font-medium text-gray-700 mb-1.5">
        {{ field.label }}
        <span v-if="field.required" class="text-red-500">*</span>
      </label>

      <textarea
        v-if="field.type === 'textarea'"
        :value="String(modelValue[field.key] ?? '')"
        :placeholder="field.placeholder"
        rows="5"
        class="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-gray-900 focus:border-transparent"
        @input="update(field.key, ($event.target as HTMLTextAreaElement).value)"
      />

      <input
        v-else-if="field.type === 'text'"
        :value="String(modelValue[field.key] ?? '')"
        :placeholder="field.placeholder"
        type="text"
        class="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-gray-900 focus:border-transparent"
        @input="update(field.key, ($event.target as HTMLInputElement).value)"
      />

      <select
        v-else-if="field.type === 'select'"
        :value="modelValue[field.key]"
        class="w-full border border-gray-300 rounded-md px-3 py-2 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-gray-900"
        @change="update(field.key, parseSelect($event, field))"
      >
        <option v-for="opt in field.options" :key="String(opt.value)" :value="opt.value">
          {{ opt.label }}
        </option>
      </select>

      <div v-else-if="field.type === 'slider'" class="flex items-center gap-3">
        <input
          type="range"
          :min="field.min ?? 0"
          :max="field.max ?? 1"
          :step="field.step ?? 0.05"
          :value="modelValue[field.key]"
          class="flex-1"
          @input="update(field.key, Number(($event.target as HTMLInputElement).value))"
        />
        <span class="text-sm text-gray-600 w-10 text-right">{{ modelValue[field.key] }}</span>
      </div>

      <input
        v-else-if="field.type === 'number'"
        :value="modelValue[field.key]"
        type="number"
        :min="field.min"
        :max="field.max"
        class="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-gray-900"
        @input="update(field.key, Number(($event.target as HTMLInputElement).value))"
      />

      <label v-else-if="field.type === 'switch'" class="flex items-center gap-2 cursor-pointer">
        <input
          type="checkbox"
          :checked="Boolean(modelValue[field.key])"
          class="h-4 w-4 rounded border-gray-300"
          @change="update(field.key, ($event.target as HTMLInputElement).checked)"
        />
        <span class="text-sm text-gray-700">启用</span>
      </label>

      <p v-if="field.help" class="mt-1 text-xs text-gray-400">{{ field.help }}</p>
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
