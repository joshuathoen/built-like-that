"""Caption placement per block (STYLEGUIDE §6): put each caption block over the darkest, calmest strip
of the lower third of the rendered frame (street, lawn, sky), never over bright sidewalk/concrete.
If even the best strip is bright or busy, the soft backdrop darkening goes up to 55 %, on very bright/busy ground 65 %.

usage: python tools/cap_place.py ALIGN.json FRAMES_DIR/f%04d.png OUT_sched.json [fps=30]
Frames may be any resolution with 9:16 aspect; positions are written in 1080x1920 caption space."""
import sys, json, os
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import captions as C

def strip_cost(img, cy, h=150):
    """mean luma + texture of the band around cy (1920 space), centre 85 % of the width"""
    W, H = img.size; s = H / 1920
    y0, y1 = int((cy - h / 2) * s), int((cy + h / 2) * s)
    x0, x1 = int(W * 0.075), int(W * 0.925)
    a = np.asarray(img.convert("L").crop((x0, y0, x1, y1)), dtype=np.float32) / 255
    grad = np.abs(np.diff(a, axis=1)).mean() + np.abs(np.diff(a, axis=0)).mean()
    return float(a.mean()), float(grad)

def main():
    align, pattern, out = sys.argv[1:4]; fps = int(sys.argv[4]) if len(sys.argv) > 4 else 30
    words = C.words_from_alignment(json.load(open(align))); blocks = C.build_blocks(words, C.font())
    sched = []
    for b in blocks:
        ts = [b["show_from"] + (b["show_to"] - b["show_from"]) * k for k in (0.2, 0.5, 0.8)]
        imgs = [Image.open(pattern % (int(round(t * fps)) + 1)) for t in ts if os.path.exists(pattern % (int(round(t * fps)) + 1))]
        best = None
        for cy in range(1330, 1741, 30):         # lower third, above the bottom UI zone
            lum = grad = 0
            for im in imgs:
                l_, g_ = strip_cost(im, cy); lum += l_ / len(imgs); grad += g_ / len(imgs)
            cost = lum + 4.0 * grad
            if best is None or cost < best[0]: best = (cost, cy, lum, grad)
        _, cy, lum, grad = best
        # soft falloff behind the block: 40 % on calm dark ground, 55 % on bright or busy ground, 65 % on very bright/busy
        dark = 0.65 if (lum > 0.55 or grad > 0.09) else 0.55 if (lum > 0.42 or grad > 0.06) else 0.40
        sched.append([round(b["show_from"], 3), cy, dark, round(lum, 3), round(grad, 3)])
    json.dump([r[:3] for r in sched], open(out, "w"))
    for r in sched: print(r)

if __name__ == "__main__":
    main()
