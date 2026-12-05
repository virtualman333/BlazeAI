/**
 * 场景点云解码：SPZ v2/v3 与 3DGS PLY（x/y/z + f_dc 颜色 + opacity）。
 *
 * 与 atlasWeb 的格式约定保持一致：
 * - SPZ 整体 gzip，解压后 header 16B，随后 positions(n×9 定点) · alphas(n) · colors(n×3)
 * - PLY 的 3DGS 颜色在 f_dc_0..2（SH 直流项），透明度在 opacity(logit)
 * - 超过 90 万点按步长抽稀，既要看清结构，又不能把主线程拖死
 */

export interface SceneBounds {
  center: [number, number, number]
  radius: number
  points: number
  source: number
  format: 'spz' | 'ply'
  clipped: boolean
}

export interface SceneCloud {
  positions: Float32Array
  colors: Float32Array
  /** 抽稀后实际渲染的点数 */
  count: number
  /** 文件里的原始点数 */
  source: number
  bounds: SceneBounds
  format: 'spz' | 'ply'
}

const MAX_POINTS = 900000
const SH_C0 = 0.28209479177387814

const clamp01 = (v: number) => (v < 0 ? 0 : v > 1 ? 1 : v)

function quantile(sorted: Float32Array, q: number): number {
  const i = Math.min(sorted.length - 1, Math.max(0, Math.round((sorted.length - 1) * q)))
  return sorted[i]
}

/**
 * 用三轴中位数定中心，按「中位距离 × 4」剔飞点后取最大距离作半径。
 * 真实重建常有稀疏飞点，min/max 会被拉到几十米外，自动取景直接失效。
 */
function computeBounds(
  positions: Float32Array,
  source: number,
  format: 'spz' | 'ply',
): SceneBounds {
  const n = positions.length / 3
  if (!n) {
    return { center: [0, 0, 0], radius: 1, points: 0, source, format, clipped: false }
  }
  const step = Math.max(1, Math.floor(n / 120000))
  const m = Math.ceil(n / step)
  const xs = new Float32Array(m)
  const ys = new Float32Array(m)
  const zs = new Float32Array(m)
  let k = 0
  for (let i = 0; i < n; i += step) {
    xs[k] = positions[i * 3]
    ys[k] = positions[i * 3 + 1]
    zs[k] = positions[i * 3 + 2]
    k += 1
  }
  const sx = Float32Array.from(xs.subarray(0, k)).sort()
  const sy = Float32Array.from(ys.subarray(0, k)).sort()
  const sz = Float32Array.from(zs.subarray(0, k)).sort()
  const center: [number, number, number] = [quantile(sx, 0.5), quantile(sy, 0.5), quantile(sz, 0.5)]

  const dist = new Float32Array(k)
  for (let i = 0; i < k; i += 1) {
    dist[i] = Math.hypot(xs[i] - center[0], ys[i] - center[1], zs[i] - center[2])
  }
  const sorted = Float32Array.from(dist).sort()
  const med = quantile(sorted, 0.5)
  const cutoff = Math.max(med * 4, med + 0.5)
  let radius = 0
  for (let i = 0; i < k; i += 1) if (dist[i] <= cutoff && dist[i] > radius) radius = dist[i]
  const far = quantile(sorted, 0.995)

  return {
    center,
    radius: Math.max(1e-3, radius),
    points: n,
    source,
    format,
    clipped: far > radius * 1.6,
  }
}

// ------------------------------------------------------------------ SPZ

function decodeSpz(buf: ArrayBuffer): SceneCloud | null {
  const dv = new DataView(buf)
  if (buf.byteLength < 16 || dv.getUint32(0, true) !== 0x5053474e) return null // "NGSP"
  const version = dv.getUint32(4, true)
  const n = dv.getUint32(8, true)
  const frac = dv.getUint8(13)
  if (version < 1 || version > 3 || !n) return null

  const u8 = new Uint8Array(buf)
  const posOff = 16
  const alphaOff = posOff + n * 9
  const colorOff = alphaOff + n
  if (u8.length < colorOff + n * 3) return null

  const step = Math.max(1, Math.ceil(n / MAX_POINTS))
  const cap = Math.ceil(n / step)
  const pos = new Float32Array(cap * 3)
  const col = new Float32Array(cap * 3)
  const scale = 1 / (1 << frac)
  let k = 0
  for (let i = 0; i < n; i += step) {
    if (u8[alphaOff + i] < 30) continue
    const o = posOff + i * 9
    pos[k * 3] = (((u8[o] | (u8[o + 1] << 8) | (u8[o + 2] << 16)) << 8) >> 8) * scale
    pos[k * 3 + 1] = (((u8[o + 3] | (u8[o + 4] << 8) | (u8[o + 5] << 16)) << 8) >> 8) * scale
    pos[k * 3 + 2] = (((u8[o + 6] | (u8[o + 7] << 8) | (u8[o + 8] << 16)) << 8) >> 8) * scale
    for (let c = 0; c < 3; c += 1) {
      const f = (u8[colorOff + i * 3 + c] / 255 - 0.5) / 0.15
      col[k * 3 + c] = clamp01(0.5 + SH_C0 * f)
    }
    k += 1
  }

  const positions = pos.slice(0, k * 3)
  const colors = col.slice(0, k * 3)
  return {
    positions,
    colors,
    count: k,
    source: n,
    bounds: computeBounds(positions, n, 'spz'),
    format: 'spz',
  }
}

// ------------------------------------------------------------------ PLY

const TYPE_SIZE: Record<string, number> = {
  char: 1,
  uchar: 1,
  int8: 1,
  uint8: 1,
  short: 2,
  ushort: 2,
  int16: 2,
  uint16: 2,
  int: 4,
  uint: 4,
  int32: 4,
  uint32: 4,
  float: 4,
  float32: 4,
  double: 8,
  float64: 8,
}

function readValue(dv: DataView, at: number, type: string): number {
  switch (type) {
    case 'double':
    case 'float64':
      return dv.getFloat64(at, true)
    case 'uchar':
    case 'uint8':
      return dv.getUint8(at)
    case 'char':
    case 'int8':
      return dv.getInt8(at)
    case 'short':
    case 'int16':
      return dv.getInt16(at, true)
    case 'ushort':
    case 'uint16':
      return dv.getUint16(at, true)
    case 'int':
    case 'int32':
      return dv.getInt32(at, true)
    case 'uint':
    case 'uint32':
      return dv.getUint32(at, true)
    default:
      return dv.getFloat32(at, true)
  }
}

function findHeaderEnd(bytes: Uint8Array): number {
  const needle = 'end_header'
  const limit = Math.min(bytes.length, 64 * 1024)
  for (let i = 0; i < limit - needle.length; i += 1) {
    let hit = true
    for (let j = 0; j < needle.length; j += 1) {
      if (bytes[i + j] !== needle.charCodeAt(j)) {
        hit = false
        break
      }
    }
    if (hit) return i
  }
  return -1
}

function decodePly(buf: ArrayBuffer): SceneCloud | null {
  const bytes = new Uint8Array(buf)
  const headEnd = findHeaderEnd(bytes)
  if (headEnd < 0) return null

  let bodyStart = headEnd + 'end_header'.length
  while (bodyStart < bytes.length && bytes[bodyStart] !== 0x0a) bodyStart += 1
  bodyStart += 1

  const header = new TextDecoder().decode(bytes.subarray(0, headEnd))
  let n = 0
  let inVertex = false
  let binaryLE = false
  const props: Array<{ name: string; type: string }> = []
  for (const line of header.split(/\r?\n/)) {
    const p = line.trim().split(/\s+/)
    if (p[0] === 'format') binaryLE = p[1] === 'binary_little_endian'
    if (p[0] === 'element') {
      inVertex = p[1] === 'vertex'
      if (inVertex) n = Number(p[2]) || 0
    } else if (p[0] === 'property' && inVertex) {
      if (p[1] === 'list') return null
      props.push({ name: p[2], type: p[1] })
    }
  }
  if (!binaryLE || !n) return null

  const off: Record<string, { at: number; type: string }> = {}
  let stride = 0
  for (const pr of props) {
    off[pr.name] = { at: stride, type: pr.type }
    stride += TYPE_SIZE[pr.type] ?? 4
  }
  if (!off.x || !off.y || !off.z) return null
  const dc = off.f_dc_0 && off.f_dc_1 && off.f_dc_2
  const rgb = off.red && off.green && off.blue

  const dv = new DataView(buf, bodyStart)
  const step = Math.max(1, Math.ceil(n / MAX_POINTS))
  const cap = Math.ceil(n / step)
  const pos = new Float32Array(cap * 3)
  const col = new Float32Array(cap * 3)
  let k = 0
  for (let i = 0; i < n; i += step) {
    const base = i * stride
    if (base + stride > dv.byteLength) break
    if (off.opacity) {
      const a = 1 / (1 + Math.exp(-readValue(dv, base + off.opacity.at, off.opacity.type)))
      if (a < 0.12) continue
    }
    pos[k * 3] = readValue(dv, base + off.x.at, off.x.type)
    pos[k * 3 + 1] = readValue(dv, base + off.y.at, off.y.type)
    pos[k * 3 + 2] = readValue(dv, base + off.z.at, off.z.type)
    if (dc) {
      col[k * 3] = clamp01(0.5 + SH_C0 * readValue(dv, base + off.f_dc_0.at, off.f_dc_0.type))
      col[k * 3 + 1] = clamp01(0.5 + SH_C0 * readValue(dv, base + off.f_dc_1.at, off.f_dc_1.type))
      col[k * 3 + 2] = clamp01(0.5 + SH_C0 * readValue(dv, base + off.f_dc_2.at, off.f_dc_2.type))
    } else if (rgb) {
      col[k * 3] = clamp01(readValue(dv, base + off.red.at, off.red.type) / 255)
      col[k * 3 + 1] = clamp01(readValue(dv, base + off.green.at, off.green.type) / 255)
      col[k * 3 + 2] = clamp01(readValue(dv, base + off.blue.at, off.blue.type) / 255)
    } else {
      col[k * 3] = 0.7
      col[k * 3 + 1] = 0.7
      col[k * 3 + 2] = 0.72
    }
    k += 1
  }

  const positions = pos.slice(0, k * 3)
  const colors = col.slice(0, k * 3)
  return {
    positions,
    colors,
    count: k,
    source: n,
    bounds: computeBounds(positions, n, 'ply'),
    format: 'ply',
  }
}

// ------------------------------------------------------------------ 入口

async function gunzip(buf: ArrayBuffer): Promise<ArrayBuffer> {
  const stream = new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'))
  return new Response(stream).arrayBuffer()
}

/** 载入场景：按魔数分派 SPZ / PLY。onProgress 报告下载进度（0–1）。 */
export async function loadScene(
  url: string,
  onProgress?: (ratio: number) => void,
  signal?: AbortSignal,
): Promise<SceneCloud> {
  const res = await fetch(url, { signal })
  if (!res.ok) throw new Error(`场景加载失败：HTTP ${res.status}`)

  const total = Number(res.headers.get('content-length') || 0)
  let raw: ArrayBuffer
  if (res.body && total > 0 && onProgress) {
    // 示例资产几 MB 起步，服务端上行有限，必须有进度反馈
    const reader = res.body.getReader()
    const chunks: Uint8Array[] = []
    let read = 0
    for (;;) {
      const { done, value } = await reader.read()
      if (done) break
      if (value) {
        chunks.push(value)
        read += value.length
        onProgress(Math.min(1, read / total))
      }
    }
    const merged = new Uint8Array(read)
    let at = 0
    for (const c of chunks) {
      merged.set(c, at)
      at += c.length
    }
    raw = merged.buffer
  } else {
    raw = await res.arrayBuffer()
  }
  onProgress?.(1)

  const head = new Uint8Array(raw, 0, Math.min(4, raw.byteLength))

  if (head[0] === 0x1f && head[1] === 0x8b) {
    const cloud = decodeSpz(await gunzip(raw))
    if (cloud) return cloud
    throw new Error('SPZ 解析失败：版本或结构不符')
  }
  if (head[0] === 0x70 && head[1] === 0x6c && head[2] === 0x79) {
    const cloud = decodePly(raw)
    if (cloud) return cloud
    throw new Error('PLY 解析失败：需要 binary_little_endian 且含 x/y/z')
  }
  if (head[0] === 0x4e && head[1] === 0x47 && head[2] === 0x53 && head[3] === 0x50) {
    throw new Error('未压缩的 SPZ v4 暂不支持，请导出 v2/v3 或 PLY')
  }
  throw new Error('未知场景格式，仅支持 SPZ / PLY')
}
