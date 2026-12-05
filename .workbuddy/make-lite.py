"""把 atlasWeb 的示例资产降采样成轻量 PLY（xyz float32 + rgb uchar）。

服务器上行只有几 Mbps，原始 SPZ 30MB 打开要两分钟；这里按 ~30 万点抽稀，
文件降到 4–5MB，画面结构基本不丢。
"""

import gzip
import math
import pathlib
import struct

SRC = pathlib.Path(r"E:/Project/active/company/atlasWeb/public/scenes")
OUT = pathlib.Path(r"E:/workbuddy/BlazeAI/world-assets-lite")

TARGET = 300000
SH_C0 = 0.28209479177387814
CLAMP = lambda v: 0.0 if v < 0 else 1.0 if v > 1 else v


def decode_spz(raw: bytes):
    buf = gzip.decompress(raw)
    magic, version, n = struct.unpack_from("<III", buf, 0)
    assert magic == 0x5053474E, "not SPZ"
    frac = buf[13]
    pos_off = 16
    alpha_off = pos_off + n * 9
    color_off = alpha_off + n
    assert len(buf) >= color_off + n * 3, (len(buf), color_off + n * 3)
    scale = 1.0 / (1 << frac)
    step = max(1, math.ceil(n / TARGET))
    pts = []
    for i in range(0, n, step):
        if buf[alpha_off + i] < 30:
            continue
        o = pos_off + i * 9
        xyz = []
        for k in range(3):
            v = buf[o + k * 3] | (buf[o + k * 3 + 1] << 8) | (buf[o + k * 3 + 2] << 16)
            if v >= 1 << 23:
                v -= 1 << 24
            xyz.append(v * scale)
        rgb = []
        for c in range(3):
            f = (buf[color_off + i * 3 + c] / 255 - 0.5) / 0.15
            rgb.append(int(CLAMP(0.5 + SH_C0 * f) * 255))
        pts.append((*xyz, *rgb))
    return pts, n


def decode_ply(raw: bytes):
    end = raw.index(b"end_header")
    body = raw.index(b"\n", end) + 1
    header = raw[:end].decode("utf-8")
    n = 0
    props = []
    in_vertex = False
    for line in header.splitlines():
        p = line.split()
        if not p:
            continue
        if p[0] == "element":
            in_vertex = p[1] == "vertex"
            if in_vertex:
                n = int(p[2])
        elif p[0] == "property" and in_vertex:
            props.append((p[1], p[2]))

    size = {"char": 1, "uchar": 1, "int8": 1, "uint8": 1, "short": 2, "ushort": 2,
            "int16": 2, "uint16": 2, "int": 4, "uint": 4, "int32": 4, "uint32": 4,
            "float": 4, "float32": 4, "double": 8, "float64": 8}
    off = {}
    stride = 0
    for t, name in props:
        off[name] = (stride, t)
        stride += size[t]

    def read(at, t):
        if t in ("float", "float32"):
            return struct.unpack_from("<f", raw, at)[0]
        if t in ("double", "float64"):
            return struct.unpack_from("<d", raw, at)[0]
        if t in ("uchar", "uint8"):
            return raw[at]
        if t in ("char", "int8"):
            return struct.unpack_from("<b", raw, at)[0]
        if t in ("ushort", "uint16"):
            return struct.unpack_from("<H", raw, at)[0]
        if t in ("short", "int16"):
            return struct.unpack_from("<h", raw, at)[0]
        if t in ("uint", "uint32"):
            return struct.unpack_from("<I", raw, at)[0]
        return struct.unpack_from("<i", raw, at)[0]

    step = max(1, math.ceil(n / TARGET))
    pts = []
    for i in range(0, n, step):
        base = body + i * stride
        if base + stride > len(raw):
            break
        if "opacity" in off:
            a = 1 / (1 + math.exp(-read(base + off["opacity"][0], off["opacity"][1])))
            if a < 0.12:
                continue
        xyz = [read(base + off[k][0], off[k][1]) for k in ("x", "y", "z")]
        if "f_dc_0" in off:
            rgb = [int(CLAMP(0.5 + SH_C0 * read(base + off[f"f_dc_{c}"][0], off[f"f_dc_{c}"][1])) * 255) for c in range(3)]
        elif "red" in off:
            rgb = [int(CLAMP(read(base + off[k][0], off[k][1]) / 255) * 255) for k in ("red", "green", "blue")]
        else:
            rgb = [178, 178, 184]
        pts.append((*xyz, *rgb))
    return pts, n


def write_ply(path: pathlib.Path, pts):
    header = (
        "ply\nformat binary_little_endian 1.0\n"
        f"element vertex {len(pts)}\n"
        "property float x\nproperty float y\nproperty float z\n"
        "property uchar red\nproperty uchar green\nproperty uchar blue\n"
        "end_header\n"
    ).encode("ascii")
    body = bytearray()
    pack = struct.Struct("<fffBBB").pack
    for p in pts:
        body += pack(*p)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(header + bytes(body))


def main():
    jobs = [
        ("atlas-case/splats/01-splats-1.spz", "atlas-case/splats/01-splats-lite.ply"),
        ("hornedlizard.spz", "hornedlizard-lite.ply"),
        ("utsuho_plush.ply", "utsuho_plush-lite.ply"),
        ("CL.ply", "CL-lite.ply"),
        ("butterfly.spz", "butterfly-lite.ply"),
    ]
    for src_rel, out_rel in jobs:
        raw = (SRC / src_rel).read_bytes()
        pts, total = decode_ply(raw) if raw[:3] == b"ply" else decode_spz(raw)
        out = OUT / out_rel
        write_ply(out, pts)
        print(f"{src_rel}: {total} -> {len(pts)} pts, {out.stat().st_size/1e6:.1f} MB")


if __name__ == "__main__":
    main()
