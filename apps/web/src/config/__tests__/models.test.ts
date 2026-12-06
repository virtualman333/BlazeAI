import { describe, expect, it } from 'vitest'
import { buildModelOptions, defaultValues, getModelSpec, inferKind, MODEL_SPECS } from '../models'
import type { ModelInfo } from '@/types/model'

const info = (model: string, extra: Partial<ModelInfo> = {}): ModelInfo => ({
  model,
  label: model,
  provider: 'stub',
  kind: 'image',
  capabilities: ['text_to_image'],
  credits_per_call: 5,
  ...extra,
} as ModelInfo)

describe('model config', () => {
  it('infers creation kind from capabilities', () => {
    expect(inferKind(['text_to_video'])).toBe('video')
    expect(inferKind(['image_to_3d'])).toBe('image3d')
    expect(inferKind(['text_to_world'])).toBe('world')
    expect(inferKind(['text_to_image'])).toBe('image')
  })

  it('deduplicates models and pushes stub to the end', () => {
    const options = buildModelOptions([
      info('stub-v1'),
      info('real-image', { provider: 'jimeng' }),
      info('real-image'),
    ])
    expect(options).toHaveLength(2)
    expect(options[options.length - 1].id).toBe('stub-v1')
  })

  it('uses server-provided form fields but keeps a prompt field', () => {
    const spec = getModelSpec('custom', 'image', [{ key: 'size', label: '尺寸', type: 'select', options: [{ label: '1K', value: '1k' }] }])
    expect(spec.fields.map((f) => f.key)).toEqual(['prompt', 'size'])
  })

  it('generates defaults from a spec', () => {
    const values = defaultValues(MODEL_SPECS['jimeng-t2i-4.0'])
    expect(values.prompt).toBe('')
    expect(values.force_single).toBe(false)
    expect(values.size).toBe(4194304)
  })
})
