/**
 * 场景点云解码：PLY（binary / ascii）与 SPZ v1–v3。
 *
 * 真实世界模型上游（Atlas / Marble / 自建高斯）产物格式不统一，
 * 这里只做「解码成 positions + colors」这一层，渲染与取景与格式解耦。
 */

export interface SceneBounds {
  center: [number, number, number]
  radius: number
  points: number
  format: 'ply' | 'spz'
  clipped: boolean
}

export interface SceneCloud {
  positions: Float32Array
  colors: Float32Array
  count: number
  bounds: SceneBounds
  format: 'ply' | 'spz'
}

const CLIP_Q = 0.005

function quantile(sorted: Float32Array, q: number): number {
  const i = Math.min(sorted.length - 1, Math.max(0, Math.round((sorted.length - 1) * q)))
  return sorted[i]
}

/**
 * 用分位数而非 min/max 估包围盒：重建结果常有飞点，
 * min/max 会被拉到几十米外，自动取景直接失效。
 */
function estimateBounds(
  positions: Float32Array,
  format: 'ply' | 'spz',
): SceneBounds {
  const n = positions.length / 3
  const xs = new Float32Array(n)
  const ys = new Float32Array(n)
  const zs = new Float32Array(n)
  for (let i = 0; i < n; i += 1) {
    xs[i] = positions[i * 3]
    ys[i] = positions[i * 3 + 1]
    zs[i] = positions[i * 3 + 2]
  }
  if (!n) {
    return { center: [0, 0, 0], radius: 1, points: 0, format, clipped: false }
  }

  const sx = Float32Array.from(xs).sort()
  const sy = Float32Array.from(ys).sort()
  const sz = Float32Array.from(zs).sort()
  const center: [number, number, number] = [
    quantile(sx, 0.5),
    quantile(sy, 0.5),
    quantile(sz, 0.5),
  ]

  const dist = new Float32Array(n)
  for (let i = 0; i < n; i += 1) {
    dist[i] = Math.hypot(xs[i] - center[0], ys[i] - center[1], zs[i] - center[2])
  }
  const sortedDist = Float32Array.from(dist).sort()
  const med = Math.max(1e-6, quantile(sortedDist, 0.5))
  const cutoff = Math.max(med * 4, med + 0.5)
  let radius = 0
  for (let i = 0; i < n; i += 1) {
    if (dist[i] <= cutoff && dist[i] > radius) radius = dist[i]
  }
  const far = quantile(sortedDist, 1 - CLIP_Q)
  return {
    center,
    radius: Math.max(1e-3, radius),
    points: n,
    format,
    clipped: far > radius * 1.6,
  }
}

/** 颜色归一化：uchar / ushort / float 三种来源都收敛到 0–1。 */
function normalizeColor(v: number, max: number): number {
  if (max <= 0) return 1
  const x = v / max
  return x > 1 ? 1 : x < 0 ? 0 : x
}

interface PlyProp {
  name: string
  type: string
  offset: number
}

const PLY_TYPE_SIZE: Record<string, number> = {
  char: 1,
  int8: 1,
  uchar: 1,
  uint8: 1,
  short: 2,
  int16: 2,
  ushort: 2,
  uint16: 2,
  int: 4,
  int32: 4,
  uint: 4,
  uint32: 4,
  float: 4,
  float32: 4,
  double: 8,
  float64: 8,
}

function readPlyValue(dv: DataView, offset: number, type: string): number {
  switch (type) {
    case 'char':
    case 'int8':
      return dv.getInt8(offset)
    case 'uchar':
    case 'uint8':
      return dv.getUint8(offset)
    case 'short':
    case 'int16':
      return dv.getInt16(offset, true)
    case 'ushort':
    case 'uint16':
      return dv.getUint16(offset, true)
    case 'int':
    case 'int32':
      return dv.getInt32(offset, true)
    case 'uint':
    case 'uint32':
      return dv.getUint32(offset, true)
    case 'double':
    case 'float64':
      return dv.getFloat64(offset, true)
    default:
      return dv.getFloat32(offset, true)
  }
}

function decodePly(buf: ArrayBuffer): SceneCloud | null {
  const bytes = new Uint8Array(buf)
  // header 以 ASCII 编码，end_header 之后是数据区
  const marker = 'end_header'
  let headerEnd = -1
  const headLimit = Math.min(bytes.length, 1 << 16)
  const headText = new TextDecoder('utf-8', { fatal: false }).decode(bytes.subarray(0, headLimit))
  const idx = headText.indexOf(marker)
  if (idx < 0) return null
  // 定位 end_header 行的换行结束位置
  const afterMarker = headText.indexOf('\n', idx + marker.length)
  headerEnd = afterMarker < 0 ? bytes.length : afterMarker + 1

  const header = headText.slice(0, afterMarker < 0 ? headText.length : afterMarker)
  const lines = header.split(/\r?\n/).map((l) => l.trim())
  const formatLine = lines.find((l) => l.startsWith('format ')) ?? ''
  const isAscii = /ascii/i.test(formatLine)

  let vertexCount = 0
  let inVertex = false
  const props: PlyProp[] = []
  for (const line of lines) {
    if (line.startsWith('element ')) {
      const [, name, count] = line.split(/\s+/)
      inVertex = name === 'vertex'
      if (inVertex) vertexCount = Number(count) || 0
      continue
    }
    if (inVertex && line.startsWith('property ')) {
      const parts = line.split(/\s+/)
      if (parts[1] === 'list') continue
      props.push({ type: parts[1], name: parts[2], offset: 0 })
    }
  }
  if (!vertexCount || !props.length) return null

  const find = (names: string[]) => props.find((p) => names.includes(p.name.toLowerCase()))
  const px = find(['x'])
  const py = find(['y'])
  const pz = find(['z'])
  if (!px || !py || !pz) return null
  const pr = find(['red', 'r', 'diffuse_red'])
  const pg = find(['green', 'g', 'diffuse_green'])
  const pb = find(['blue', 'b', 'diffuse_blue'])

  const positions = new Float32Array(vertexCount * 3)
  const colors = new Float32Array(vertexCount * 3)

  if (isAscii) {
    const body = new TextDecoder().decode(bytes.subarray(headerEnd))
    const tokens = body.split(/\s+/).filter(Boolean)
    const stride = props.length
    for (let i = 0; i < vertexCount; i += 1) {
      const base = i * stride
      positions[i * 3] = Number(tokens[base + props.indexOf(px)])
      positions[i * 3 + 1] = Number(tokens[base + props.indexOf(py)])
      positions[i * 3 + 2] = Number(tokens[base + props.indexOf(pz)])
      if (pr && pg && pb) {
        colors[i * 3] = normalizeColor(Number(tokens[base + props.indexOf(pr)]), 255)
        colors[i * 3 + 1] = normalizeColor(Number(tokens[base + props.indexOf(pg)]), 255)
        colors[i * 3 + 2] = normalizeColor(Number(tokens[base + props.indexOf(pb)]), 255)
      } else {
        colors[i * 3] = colors[i * 3 + 1] = colors[i * 3 + 2] = 0.8
      }
    }
  } else {
    let stride = 0
    for (const p of props) {
      p.offset = stride
      stride += PLY_TYPE_SIZE[p.type] ?? 4
    }
    if (headerEnd + stride * vertexCount > bytes.length) {
      // 只读到截断数据时尽量解出前面的点，而不是整体失败
      vertexCount = Math.floor((bytes.length - headerEnd) / stride)
    }
    const dv = new DataView(buf, headerEnd)
    const colorMax: Record<string, number> = { uchar: 255, uint8: 255, ushort: 65535, uint16: 65535 }
    const cs = colorMax[pr?.type ?? 'uchar'] ?? 1
    for (let i = 0; i < vertexCount; i += 1) {
      const base = i * stride
      positions[i * 3] = readPlyValue(dv, base + px.offset, px.type)
      positions[i * 3 + 1] = readPlyValue(dv, base + py.offset, py.type)
      positions[i * 3 + 2] = readPlyValue(dv, base + pz.offset, pz.type)
      if (pr && pg && pb) {
        colors[i * 3] = normalizeColor(readPlyValue(dv, base + pr.offset, pr.type), cs)
        colors[i * 3 + 1] = normalizeColor(readPlyValue(dv, base + pg.offset, pg.type), cs)
        colors[i * 3 + 2] = normalizeColor(readPlyValue(dv, base + pb.offset, pb.type), cs)
      } else {
        colors[i * 3] = colors[i * 3 + 1] = colors[i * 3 + 2] = 0.8
      }
    }
  }

  return {
    positions: positions.subarray(0, vertexCount * 3),
    colors: colors.subarray(0, vertexCount * 3),
    count: vertexCount,
    bounds: estimateBounds(positions.subarray(0, vertexCount * 3), 'ply'),
    format: 'ply',
  }
}

/** SPZ v1–v3：header 16B + n×9B 的 24 位定点坐标（小数位 12）。 */
function decodeSpz(buf: ArrayBuffer): SceneCloud | null {
  const dv = new DataView(buf)
  if (dv.getUint32(0, true) !== 0x5053474e) return null
  const version = dv.getUint32(8, true)
  const count = dv.getUint32(12, true)
  if (!count) return null
  const positions = new Float32Array(count * 3)
  const colors = new Float32Array(count * 3)
  const origin = 16
  const frac = 1 / 4096
  if (version >= 4) return null
  const stride = 9
  for (let i = 0; i < count; i += 1) {
    const o = origin + i * stride
    if (o + stride > buf.byteLength) break
    // 24 位小端有符号定点
    const x = dv.getUint8(o) | (dv.getUint8(o + 1) << 8) | (dv.getUint8(o + 2) << 16)
    const y = dv.getUint8(o + 3) | (dv.getUint8(o + 4) << 8) | (dv.getUint8(o + 5) << 16)
    const z = dv.getUint8(o + 6) | (dv.getUint8(o + 7) << 8) | (dv.getUint8(o + 8) << 16)
    positions[i * 3] = ((x << 8) >> 8) * frac
    positions[i * 3 + 1] = ((y << 8) >> 8) * frac
    positions[i * 3 + 2] = ((z << 8) >> 8) * frac
    colors[i * 3] = colors[i * 3 + 1] = colors[i * 3 + 2] = 0.82
  }
  return {
    positions,
    colors,
    count,
    bounds: estimateBounds(positions, 'spz'),
    format: 'spz',
  }
}

async function gunzip(buf: ArrayBuffer): Promise<ArrayBuffer> {
  const stream = new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'))
  return new Response(stream).arrayBuffer()
}

/** 载入场景：按魔数分派 PLY / SPZ，未知格式直接报错由页面提示。 */
export async function loadScene(url: string, signal?: AbortSignal): Promise<SceneCloud> {
  const res = await fetch(url, { signal })
  if (!res.ok) throw new Error(`场景加载失败：HTTP ${res.status}`)
  const raw = await res.arrayBuffer()
  const head = new Uint8Array(raw, 0, Math.min(4, raw.byteLength))

  if (head[0] === 0x70 && head[1] === 0x6c && head[2] === 0x79) {
    const cloud = decodePly(raw)
    if (cloud) return cloud
    throw new Error('PLY 解析失败：缺少 vertex 属性')
  }
  if (head[0] === 0x1f && head[1] === 0x8b) {
    const cloud = decodeSpz(await gunzip(raw))
    if (cloud) return cloud
    throw new Error('SPZ 解析失败：暂不支持该版本')
  }
  if (head[0] === 0x4e && head[1] === 0x47 && head[2] === 0x53 && head[3] === 0x50) {
    throw new Error('SPZ v4 使用 zstd 压缩，浏览器端暂不支持')
  }
  throw new Error('未知场景格式，仅支持 PLY / SPZ')
}
