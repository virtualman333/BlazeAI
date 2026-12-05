import json
import pathlib

p = pathlib.Path(r"E:/workbuddy/BlazeAI/apps/api/app/world/demo_assets.json")
data = json.loads(p.read_text(encoding="utf-8"))

swap = {
    "atlas-case": "atlas-case/splats/01-splats-lite.ply",
    "hornedlizard": "hornedlizard-lite.ply",
    "butterfly": "butterfly-lite.ply",
    "plush": "utsuho_plush-lite.ply",
    "cl": "CL-lite.ply",
}
source = {
    "atlas-case": "SPZ v2 · 200 万点",
    "hornedlizard": "SPZ v2 · 78 万点",
    "butterfly": "SPZ v2 · 17 万点",
    "plush": "3DGS PLY · 5 万点",
    "cl": "3DGS PLY · 10 万点",
}

for key, path in swap.items():
    data[key]["asset"] = path
    data[key]["source"] = source[key]

p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
print("ok", [ (k, v["asset"]) for k, v in data.items() ])
