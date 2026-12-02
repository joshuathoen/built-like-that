"""Measure reference videos: palette, brightness, caption cadence, pill colours.
usage: uv run --with numpy,pillow,scikit-learn tools/analyze_refs.py analysis/ref1 ..."""
import sys, json, subprocess, glob
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from projcfg import FFMPEG  # ffmpeg path from config.local.json
import numpy as np
from PIL import Image
from sklearn.cluster import KMeans

def hexc(c): return "#%02X%02X%02X" % tuple(int(x) for x in c)

out = {}
for d in sys.argv[1:]:
    frames = sorted(glob.glob(f"{d}/frames/*.jpg"))
    px = []
    lum = []; sat = []
    for f in frames:
        im = np.asarray(Image.open(f).convert("RGB").resize((90, 160))).reshape(-1, 3).astype(float)
        px.append(im[::7])
        lum.append((0.2126*im[:,0]+0.7152*im[:,1]+0.0722*im[:,2]).mean())
        mx, mn = im.max(1), im.min(1); sat.append(((mx-mn)/(mx+1e-6)).mean())
    px = np.concatenate(px)
    km = KMeans(10, n_init=4, random_state=0).fit(px)
    counts = np.bincount(km.labels_)
    pal = sorted(zip(counts, km.cluster_centers_), key=lambda t: -t[0])
    # caption cadence: decode the caption band (y 61-70%) at 30fps, count changes
    w, h = 180, 32
    raw = subprocess.run([FFMPEG,"-v","error","-i",f"{d}/source.mp4","-vf",
        "crop=iw:ih*0.09:0:ih*0.61,scale=180:32,format=gray","-f","rawvideo","-"],capture_output=True).stdout
    band = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(float)
    diff = np.abs(np.diff(band, axis=0)).mean((1, 2))
    thr = np.percentile(diff, 50) * 4
    ev = np.where(diff > thr)[0]
    changes = [ev[0]] if len(ev) else []
    for e in ev[1:]:
        if e - changes[-1] > 4: changes.append(e)
    dur = band.shape[0] / 30
    gaps = np.diff(changes) / 30
    out[d] = dict(
        duration=round(dur, 2),
        palette=[(hexc(c), round(n / len(px) * 100, 1)) for n, c in pal],
        mean_luma=round(float(np.mean(lum)), 1), mean_sat=round(float(np.mean(sat)), 3),
        caption_changes=len(changes), caption_changes_per_s=round(len(changes) / dur, 2),
        caption_hold_median_s=round(float(np.median(gaps)), 2) if len(gaps) else None)
print(json.dumps(out, indent=1))
