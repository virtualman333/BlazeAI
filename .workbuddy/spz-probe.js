const fs = require('node:fs')

const path = 'E:/Project/active/company/atlasWeb/public/scenes/atlas-case/splats/01-splats-1.spz'

async function main() {
  const raw = fs.readFileSync(path)
  const buf = raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength)
  const t0 = Date.now()
  const stream = new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'))
  const un = await new Response(stream).arrayBuffer()
  console.log('gzip', (un.byteLength / 1e6).toFixed(1), 'MB', Date.now() - t0, 'ms')

  const dv = new DataView(un)
  const magic = dv.getUint32(0, true)
  const version = dv.getUint32(4, true)
  const n = dv.getUint32(8, true)
  const frac = dv.getUint8(13)
  console.log('magic', magic.toString(16), 'version', version, 'n', n, 'frac', frac)

  const u8 = new Uint8Array(un)
  const posOff = 16
  const alphaOff = posOff + n * 9
  const colorOff = alphaOff + n
  console.log('need bytes', colorOff + n * 3, 'have', u8.length)

  const t1 = Date.now()
  const scale = 1 / (1 << frac)
  let minY = 1e9, maxY = -1e9
  for (let i = 0; i < n; i += 1) {
    const o = posOff + i * 9
    const y = (((u8[o + 3] | (u8[o + 4] << 8) | (u8[o + 5] << 16)) << 8) >> 8) * scale
    if (y < minY) minY = y
    if (y > maxY) maxY = y
  }
  console.log('positions scan', Date.now() - t1, 'ms, y range', minY.toFixed(2), maxY.toFixed(2))

  let alphaOk = 0
  for (let i = 0; i < n; i += 1) if (u8[alphaOff + i] >= 30) alphaOk += 1
  console.log('alpha>=30:', alphaOk, '/', n)
  console.log('first colors', u8[colorOff], u8[colorOff + 1], u8[colorOff + 2])
}

main()
