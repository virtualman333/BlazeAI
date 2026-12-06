import type { AgentPlanStep } from '@/api/agents'

export interface AgentTemplate {
  id: string
  name: string
  tagline: string
  color: string
  goal: string
  capabilities: string[]
  steps: AgentPlanStep[]
}

/** 内置创作流水线模板：一键套用后可在可视化计划里继续改。 */
export const AGENT_TEMPLATES: AgentTemplate[] = [
  {
    id: 'film',
    name: '赛博短片',
    tagline: '关键帧 → 运镜视频',
    color: '#e11d48',
    goal: '做一段赛博朋克雨夜城市短片，先出关键帧再让镜头推进',
    capabilities: ['image', 'video'],
    steps: [
      {
        kind: 'image',
        title: '主视觉关键帧',
        prompt: '赛博朋克雨夜城市街道，霓虹招牌倒映在湿地路面，电影级布光，广角构图',
        use_previous: false,
      },
      {
        kind: 'video',
        title: '镜头推进短片',
        prompt: '沿街道缓慢推进的长镜头，霓虹灯闪烁，雨丝与行人剪影，电影感调色',
        use_previous: true,
      },
    ],
  },
  {
    id: 'figure',
    name: '3D 手办',
    tagline: '概念图 → 3D 模型',
    color: '#0891b2',
    goal: '把这只猫做成可打印的 3D 手办',
    capabilities: ['image', 'image3d'],
    steps: [
      {
        kind: 'image',
        title: '手办概念图',
        prompt: '一只橘猫拟人手办，坐姿，玩具质感，柔和棚拍灯光，三视图参考',
        use_previous: false,
      },
      {
        kind: 'image3d',
        title: '3D 手办模型',
        prompt: '根据概念图生成可打印的 3D 手办模型，表面光滑，细节清晰',
        use_previous: true,
      },
    ],
  },
  {
    id: 'garden',
    name: '漫游庭院',
    tagline: '氛围图 → 可走进场景',
    color: '#059669',
    goal: '生成一个可以走进去的日式庭院',
    capabilities: ['image', 'world'],
    steps: [
      {
        kind: 'image',
        title: '庭院氛围图',
        prompt: '日式枯山水庭院，午后阳光穿过枫叶，石灯笼与木廊，宁静氛围',
        use_previous: false,
      },
      {
        kind: 'world',
        title: '可漫游场景',
        prompt: '参考氛围图生成可自由漫游的庭院场景，包含石径、水池与观景台',
        use_previous: true,
      },
    ],
  },
  {
    id: 'brand',
    name: '品牌四件套',
    tagline: 'Logo → 视频 → 3D → 展台',
    color: '#7c3aed',
    goal: '为一个新锐咖啡品牌做完整视觉物料：Logo、宣传视频、3D 吉祥物和线下展台',
    capabilities: ['image', 'video', 'image3d', 'world'],
    steps: [
      { kind: 'image', title: '品牌主视觉', prompt: '极简咖啡品牌 Logo，棕色与奶油色，现代几何风格', use_previous: false },
      { kind: 'video', title: '品牌短片', prompt: '咖啡豆落下的慢镜头，暖色调，品牌标语浮现', use_previous: true },
      { kind: 'image3d', title: '3D 吉祥物', prompt: '圆润可爱的咖啡杯拟人吉祥物，3D 卡通渲染', use_previous: true },
      { kind: 'world', title: '线下展台', prompt: '以品牌视觉为基础的快闪展台，可漫游，含吧台与打卡区', use_previous: true },
    ],
  },
]
