"""Colour metrics to match the reference look: warmth, saturation, contrast, luma.
usage: uv run --with numpy,pillow python tools/look_metrics.py img1.png img2.png ..."""
import sys, numpy as np
from PIL import Image
for p in sys.argv[1:]:
    a = np.asarray(Image.open(p).convert("RGB").resize((270, 480))).astype(float) / 255
    a = a[int(480 * 0.05):int(480 * 0.6)]  # exclude caption/HUD zones roughly
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    L = 0.2126 * r + 0.7152 * g + 0.0722 * b
    mx, mn = a.max(-1), a.min(-1); sat = (mx - mn) / (mx + 1e-6)
    neutral = sat < 0.18                       # near-neutral pixels -> white balance
    wb = (r[neutral].mean() - b[neutral].mean()) if neutral.any() else float("nan")
    print(f"{p.split('/')[-1]:32s} luma {L.mean():.3f}  contrast(std) {L.std():.3f}  sat {sat.mean():.3f}  "
          f"warmth(R-B all) {(r - b).mean():+.3f}  neutral R-B {wb:+.3f}  p5/p95 luma {np.percentile(L,5):.2f}/{np.percentile(L,95):.2f}")
