import type { FormField, ModelInfo, ModelOption, ModelSpec } from '@/types/model'

const promptField: FormField = {
  key: 'prompt',
  label: '提示词',
  type: 'textarea',
  required: true,
  placeholder: '描述你想生成的内容...',
  help: '中英文均可，建议描述具体、简洁',
}

const imageUrlsField: FormField = {
  key: 'image_urls',
  label: '参考图 URL',
  type: 'text',
  placeholder: 'https://example.com/image.jpg（多张用逗号分隔）',
  help: '图生图/图生视频场景填写；留空则为纯文生',
}

/** 模型表单配置：不同模型渲染不同表单。
 *  id 与后端 /models 返回的 model 标识一致，未匹配到的模型走通用表单。 */
export const MODEL_SPECS: Record<string, ModelSpec> = {
  'jimeng-t2i-4.0': {
    id: 'jimeng-t2i-4.0',
    label: '即梦 图片 4.0',
    provider: 'jimeng',
    kind: 'image',
    description: '文生图 / 图生图，支持中文、组图与 4K 输出',
    fields: [
      promptField,
      imageUrlsField,
      {
        key: 'size',
        label: '输出规格',
        type: 'select',
        default: 4194304,
        options: [
          { label: '智能判断（2K · 默认）', value: 4194304 },
          { label: '1K · 1024×1024', value: 1048576 },
          { label: '2K · 2048×2048', value: 4194304 },
          { label: '4K · 4096×4096', value: 16777216 },
        ],
        help: '面积参数，模型按提示词智能决定宽高比',
      },
      {
        key: 'scale',
        label: '提示词影响程度',
        type: 'slider',
        min: 0,
        max: 1,
        step: 0.05,
        default: 0.5,
        help: '越大越遵循提示词，越小越参考输入图',
      },
      {
        key: 'force_single',
        label: '强制单图',
        type: 'switch',
        default: false,
        help: '关闭时模型可能输出组图，耗时更长',
      },
    ],
  },
  'jimeng-ti2v-3.0-pro': {
    id: 'jimeng-ti2v-3.0-pro',
    label: '即梦 视频 3.0 Pro',
    provider: 'jimeng',
    kind: 'video',
    description: '文生视频 / 图生视频，5s / 10s，支持多种比例',
    fields: [
      promptField,
      imageUrlsField,
      {
        key: 'aspect_ratio',
        label: '画面比例',
        type: 'select',
        default: '16:9',
        options: [
          { label: '16:9', value: '16:9' },
          { label: '9:16', value: '9:16' },
          { label: '1:1', value: '1:1' },
          { label: '4:3', value: '4:3' },
          { label: '3:4', value: '3:4' },
          { label: '21:9', value: '21:9' },
        ],
      },
      {
        key: 'frames',
        label: '视频时长',
        type: 'select',
        default: 121,
        options: [
          { label: '约 5 秒（121 帧）', value: 121 },
          { label: '约 10 秒（241 帧）', value: 241 },
        ],
      },
      {
        key: 'seed',
        label: '随机种子',
        type: 'number',
        default: -1,
        help: '-1 为随机；固定正整数可复现相似结果',
      },
    ],
  },
  'stub-v1': {
    id: 'stub-v1',
    label: '测试模型（Stub）',
    provider: 'stub',
    kind: 'image',
    description: '无需 API Key，返回占位结果，用于流程验证',
    fields: [promptField],
  },
  'gpt-image-1': {
    id: 'gpt-image-1',
    label: 'OpenAI GPT Image',
    provider: 'openai_compatible',
    kind: 'image',
    description: 'OpenAI 兼容图片生成接口',
    fields: [
      promptField,
      {
        key: 'size',
        label: '尺寸',
        type: 'select',
        default: '1024x1024',
        options: [
          { label: '1024×1024', value: '1024x1024' },
          { label: '1536×1024', value: '1536x1024' },
          { label: '1024×1536', value: '1024x1536' },
        ],
      },
      { key: 'n', label: '生成数量', type: 'number', min: 1, max: 4, default: 1 },
    ],
  },
  'dall-e-3': {
    id: 'dall-e-3',
    label: 'OpenAI DALL·E 3',
    provider: 'openai_compatible',
    kind: 'image',
    description: 'OpenAI 兼容图片生成接口',
    fields: [
      promptField,
      {
        key: 'size',
        label: '尺寸',
        type: 'select',
        default: '1024x1024',
        options: [
          { label: '1024×1024', value: '1024x1024' },
          { label: '1792×1024', value: '1792x1024' },
          { label: '1024×1792', value: '1024x1792' },
        ],
      },
    ],
  },
  'gpt-4o-mini': {
    id: 'gpt-4o-mini',
    label: 'OpenAI GPT-4o mini',
    provider: 'openai_compatible',
    kind: 'image',
    description: '文本生成（兼容接口）',
    fields: [promptField],
  },
}

const genericImageSpec: ModelSpec = {
  id: 'generic-image',
  label: '通用图片模型',
  provider: 'custom',
  kind: 'image',
  description: '未配置专属表单的模型，使用通用参数',
  fields: [promptField],
}

const genericVideoSpec: ModelSpec = {
  id: 'generic-video',
  label: '通用视频模型',
  provider: 'custom',
  kind: 'video',
  description: '未配置专属表单的模型，使用通用参数',
  fields: [promptField],
}

/** 模型库配置的表单字段（管理端可视化配置）优先于前端内置表单。 */
export function getModelSpec(
  modelId: string,
  kind: string,
  serverFields?: FormField[],
  label?: string,
  description?: string,
): ModelSpec {
  const builtin = MODEL_SPECS[modelId]
  if (serverFields && serverFields.length) {
    const hasPrompt = serverFields.some((f) => f.key === 'prompt')
    return {
      id: modelId,
      label: label ?? builtin?.label ?? modelId,
      provider: builtin?.provider ?? 'custom',
      kind,
      description: description ?? builtin?.description ?? '',
      fields: hasPrompt ? serverFields : [promptField, ...serverFields],
    }
  }
  if (builtin) return builtin
  const generic = kind === 'video' ? genericVideoSpec : genericImageSpec
  return { ...generic, id: modelId, label: label ?? modelId }
}

/** 根据后端返回的模型能力推断创作类型。 */
export function inferKind(capabilities: string[]): string {
  if (capabilities.some((c) => c.includes('video'))) return 'video'
  if (capabilities.some((c) => c.includes('3d'))) return 'image3d'
  if (capabilities.some((c) => c.includes('world'))) return 'world'
  return 'image'
}

/** 从后端模型列表构造前端展示项，合并模型库配置与内置配置。 */
export function buildModelOptions(infos: ModelInfo[]): ModelOption[] {
  const seen = new Set<string>()
  const options: ModelOption[] = []
  for (const info of infos) {
    if (seen.has(info.model)) continue
    seen.add(info.model)
    const kind = info.kind ?? inferKind(info.capabilities ?? [])
    const spec = MODEL_SPECS[info.model]
    options.push({
      id: info.model,
      label: info.label ?? spec?.label ?? info.model,
      provider: info.provider,
      kind,
      description:
        info.description ?? spec?.description ?? `${info.provider} · ${(info.capabilities ?? []).join(', ')}`,
      credits: info.credits_per_call ?? null,
      tags: info.tags ?? [],
      available: info.available ?? true,
      source: info.source ?? 'registry',
      formSchema: info.form_schema?.length ? info.form_schema : undefined,
    })
  }
  return options.sort((a, b) => {
    // 不可用排最后，stub 排最后
    const ua = a.available ? 0 : 1
    const ub = b.available ? 0 : 1
    if (ua !== ub) return ua - ub
    const pa = a.provider === 'stub' ? 1 : 0
    const pb = b.provider === 'stub' ? 1 : 0
    return pa - pb
  })
}

export function defaultValues(spec: ModelSpec): Record<string, string | number | boolean> {
  const values: Record<string, string | number | boolean> = {}
  for (const field of spec.fields) {
    if (field.default !== undefined) {
      values[field.key] = field.default
    } else if (field.type === 'switch') {
      values[field.key] = false
    } else if (field.type === 'slider' || field.type === 'number' || field.type === 'select') {
      values[field.key] = field.options?.[0]?.value ?? field.min ?? 0
    } else {
      values[field.key] = ''
    }
  }
  return values
}
