/**
 * 品牌图形：全站唯一来源。
 *
 * 标志 = 渐变圆角方块 + 白色火焰（内焰镂空）+ 右上角星芒。
 * 火焰的不对称火舌尖让它读起来是「火」而不是水滴；星芒点出 AI。
 * 路径集中在这一处，favicon、侧栏、登录页、入场动画都从这里取，避免各处抄一份后漂移。
 */

/** 火焰外轮廓（可用于描边动画） */
export const FLAME_OUTER_D =
  'M11.4 2.6c.5 3 4.6 5.2 4.6 10a5 5 0 0 1-10 0c0-1.7.7-3.1 1.8-4.1.2 1.4 1 2.4 2.1 2.8-.5-3.1.4-6.1 1.5-8.7Z'

/** 火焰内焰（镂空用） */
export const FLAME_INNER_D =
  'M12 11.6c-1.4 1.5-2.3 2.7-2.3 4a2.3 2.3 0 0 0 4.6 0c0-1.3-.9-2.5-2.3-4Z'

/** 火焰整体（外轮廓 + 内焰，evenodd 填充） */
export const FLAME_D = `${FLAME_OUTER_D}${FLAME_INNER_D}`

/** 右上角星芒 */
export const SPARK_D = 'M18.6 3.2l.75 2 2 .75-2 .75-.75 2-.75-2-2-.75 2-.75.75-2Z'

/** 方块渐变：青 → 蓝 → 紫，对角方向 */
export const TILE_GRADIENT = [
  { offset: '0', color: '#22d3ee' },
  { offset: '0.5', color: '#3b82f6' },
  { offset: '1', color: '#8b5cf6' },
] as const

/** 24 网格下的方块圆角 */
export const TILE_RADIUS = 6.6

export const BRAND_NAME = 'BlazeAI'
export const BRAND_TAGLINE = 'GEN STUDIO'
