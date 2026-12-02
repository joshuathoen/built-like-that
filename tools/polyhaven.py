"""Download CC0 assets from Poly Haven (https://polyhaven.com, license CC0).
usage: python3 tools/polyhaven.py tex ID [res=1k]   -> assets/textures/ID/{diff,rough,nor}.jpg/png
       python3 tools/polyhaven.py hdri ID [res=2k]  -> assets/hdri/ID.exr"""
import sys, json, os, urllib.request
kind, aid = sys.argv[1], sys.argv[2]; res = sys.argv[3] if len(sys.argv) > 3 else ("1k" if kind == "tex" else "2k")
UA = {"User-Agent": "us-3d-pipeline/1.0"}
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA)).read()
files = json.loads(get(f"https://api.polyhaven.com/files/{aid}"))
root = os.path.join(os.path.dirname(__file__), "..", "assets")
if kind == "hdri":
    os.makedirs(f"{root}/hdri", exist_ok=True)
    open(f"{root}/hdri/{aid}.exr", "wb").write(get(files["hdri"][res]["exr"]["url"]))
else:
    d = f"{root}/textures/{aid}"; os.makedirs(d, exist_ok=True)
    for key, name in (("Diffuse", "diff"), ("Rough", "rough"), ("nor_gl", "nor")):
        if key not in files: continue
        fmt = "jpg" if "jpg" in files[key][res] else "png"
        open(f"{d}/{name}.{fmt}", "wb").write(get(files[key][res][fmt]["url"]))
with open(f"{root}/LICENSES.md", "a") as fh:
    fh.write(f"- {aid} ({kind}, {res}): Poly Haven, CC0 1.0, https://polyhaven.com/a/{aid}\n")
print("ok", aid)
