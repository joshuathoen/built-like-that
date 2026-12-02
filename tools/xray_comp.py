"""Composite the x-ray look from the passes of set/scenes/xray_v2.py (STYLEGUIDE §12.3).
  python -I tools/xray_comp.py still  PASSDIR SHOT OUT.png [--label "YOUR HEART =|SUMP PUMP"] [--bg FILE] [--t 1.0]
  python -I tools/xray_comp.py anim   PASSDIR SHOT OUT.mp4 --label "...|..." [--strip STRIP.png]
  python -I tools/xray_comp.py morph  PASSDIR SHOT OUT.mp4 --label "...|..." [--strip STRIP.png]   (needs SHOT_focus2.png)
  STYLE=v3 env: coat-coloured hull 38 %, colour background through it, bones 18 %, glow behind the focus
Look:
- hull = the animal's own skin, desaturated to 32 % of its colour, at 52 % over a GREYSCALE copy of the background (brightness pulled halfway to 0.55),
  so grass, sand or asphalt never tint the hull
- context innards (bones etc.) at 50 %, and at 15 % where they cover the explained part
- the explained part (focus pass) is drawn last, in front of the bones, full strength
- white Freestyle contour 85 % + soft inner rim; contour fades in over the first 30 % of the switch and then stays
- switch normal -> x-ray: 15 frames (0.5 s at 30 fps), ease in-out, no cut"""
import sys, os, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from projcfg import FFMPEG  # ffmpeg path from config.local.json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import captions as C

STYLE = os.environ.get("STYLE", "v2")
LOCAL = 0.0         # v4: hull gets more transparent only around the explained part
if STYLE == "v4":   # 10.11.2026: hull 50 %, down to ~20 % around the explained part; otherwise as v3
    HULL_OPA, HULL_SAT, CTX_A, CTX_UNDER_FOCUS, VEIL, LINE_A, RIM_A, GLOW_A = 0.50, 0.65, 0.18, 0.05, 0.0, 0.85, 0.35, 0.30
    LOCAL = 0.6
elif STYLE == "v3":   # 10.11.2026: hull in coat colour, environment clearly visible through it (like ref 4), faint bones
    HULL_OPA, HULL_SAT, CTX_A, CTX_UNDER_FOCUS, VEIL, LINE_A, RIM_A, GLOW_A = 0.38, 0.65, 0.18, 0.05, 0.0, 0.85, 0.35, 0.30
else:               # v2: neutral desaturated hull over a greyscale background
    HULL_OPA, HULL_SAT, CTX_A, CTX_UNDER_FOCUS, VEIL, LINE_A, RIM_A, GLOW_A = 0.52, 0.32, 0.50, 0.15, 0.12, 0.85, 0.40, 0.0
W, H = 1080, 1920
BG_LEVEL = 0.55   # v2: target brightness of what shows through the hull

def load(p, rgba=True):
    im = Image.open(p).convert("RGBA" if rgba else "RGB")
    return np.asarray(im).astype(np.float32) / 255.0
def lum(x): return (0.2126 * x[..., 0] + 0.7152 * x[..., 1] + 0.0722 * x[..., 2])[..., None]
def over(dst, rgb, a): return dst * (1 - a[..., None]) + rgb * a[..., None]
def ease(t): return 0.5 - 0.5 * np.cos(np.pi * np.clip(t, 0, 1))
def smooth(a, b, t): x = np.clip((t - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def blur(a, r): return np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255

class Shot:
    def __init__(s, d, shot, bgfile=None, focus_always=False):
        s.focus_always = focus_always   # parts outside the body (antlers) are visible in the normal look too
        s.bg = load(bgfile or f"{d}/{shot}_bg.png")[..., :3]
        s.hull = load(f"{d}/{shot}_hull.png"); s.line = load(f"{d}/{shot}_line.png")
        s.ctx = load(f"{d}/{shot}_ctx.png"); s.focus = load(f"{d}/{shot}_focus.png")
        f2 = f"{d}/{shot}_focus2.png"; s.focus2 = load(f2) if os.path.exists(f2) else None
        ft = f"{d}/{shot}_feat.png"; s.feat = load(ft) if os.path.exists(ft) else None   # eyes/hooves: opaque in x-ray
        A = s.hull[..., 3]; s.A = A
        hrgb = s.hull[..., :3] / np.maximum(A[..., None], 1e-4)            # un-premultiply edges
        s.hrgb = np.clip(hrgb, 0, 1)
        s.hull_n = np.clip((lum(s.hrgb) + HULL_SAT * (s.hrgb - lum(s.hrgb))) * 1.08, 0, 1)
        s.rim = np.clip((A - blur(A, 10)) * 2.2, 0, 1)
        def centre(F):
            ys, xs = np.nonzero(F[..., 3] > 0.5); return (float(xs.mean()), float(ys.mean())) if len(xs) else None
        s.focus_c = centre(s.focus); s.focus2_c = centre(s.focus2) if s.focus2 is not None else None
        rows = np.nonzero(np.maximum(A, s.focus[..., 3] if s.focus_always else 0).max(1) > 0.5)[0]; s.fill = (rows.max() - rows.min() + 1) / H if len(rows) else 0
    def focus_at(s, m):
        """m = 0: organ (focus), m = 1: everyday object (focus2); in between scaled cross-fade around each centre."""
        if s.focus2 is None or m <= 0: return s.focus
        if m >= 1: return s.focus2
        def scaled(F, c, k, a):
            im = Image.fromarray((np.clip(F, 0, 1) * 255).astype(np.uint8), "RGBA")
            im = im.transform((W, H), Image.AFFINE, (1 / k, 0, c[0] - c[0] / k, 0, 1 / k, c[1] - c[1] / k), resample=Image.BILINEAR)
            out = np.asarray(im).astype(np.float32) / 255; out[..., 3] *= a; out[..., :3] *= a; return out
        a1 = 1 - smooth(0.0, 0.7, m); a2 = smooth(0.3, 1.0, m)
        A_ = scaled(s.focus, s.focus_c, 1 - 0.4 * ease(m), a1); B_ = scaled(s.focus2, s.focus2_c, 0.6 + 0.4 * ease(m), a2)
        return B_ + A_ * (1 - B_[..., 3:])
    def frame(s, t, m=0.0):
        e = ease(t); A = s.A; F = s.focus_at(m)
        if STYLE in ("v3", "v4"): through = s.bg
        else: through = np.repeat(0.5 * lum(s.bg) + 0.5 * BG_LEVEL, 3, -1)  # half-normalised brightness: same hull on grass, sand, asphalt
        if LOCAL:   # per-pixel hull opacity: HULL_OPA far from the explained part, (1 - LOCAL) * HULL_OPA close to it
            if not hasattr(s, "near"): s.near = np.clip(blur(np.clip(s.focus[..., 3] * 3, 0, 1), 70) * 2.5, 0, 1)
            opa = (HULL_OPA * (1 - LOCAL * s.near))[..., None]
        else: opa = HULL_OPA
        xray_body = opa * s.hull_n + (1 - opa) * through
        body = s.hrgb * (1 - e) + xray_body * e
        img = over(s.bg.copy(), body, A)
        fa = F[..., 3]
        ca = s.ctx[..., 3] * e * CTX_A * (1 - (1 - CTX_UNDER_FOCUS / CTX_A) * (fa > 0.02))
        img = over(img, s.ctx[..., :3] / np.maximum(s.ctx[..., 3:], 1e-4), np.clip(ca, 0, 1))
        img = over(img, s.hull_n, A * VEIL * e * np.clip(s.ctx[..., 3], 0, 1))
        if s.feat is not None: img = over(img, np.clip(s.feat[..., :3] / np.maximum(s.feat[..., 3:], 1e-4), 0, 1), s.feat[..., 3] * e)
        if GLOW_A: img = over(img, np.ones_like(img), blur(fa, 16) * GLOW_A * smooth(0.25, 1.0, t) * (1 - fa))
        if s.focus_always and t < 0.5: img = over(img, np.clip(F[..., :3] / np.maximum(fa[..., None], 1e-4), 0, 1), fa)   # soft halo: focus = brightest element
        img = over(img, np.clip(F[..., :3] / np.maximum(fa[..., None], 1e-4), 0, 1), fa * (1.0 if s.focus_always else smooth(0.25, 1.0, t)))
        img = over(img, np.ones_like(img), s.rim * RIM_A * e * A)
        img = over(img, np.ones_like(img), s.line[..., 3] * LINE_A * smooth(0.0, 0.3, t))
        return np.clip(img, 0, 1)

# ---------- comparison label "Etikett" (STYLEGUIDE §12.4) ----------
def inter(size, weight):
    f = ImageFont.truetype(C.FONT, size); f.set_variation_by_axes([32, weight]); return f
def soft_shadow(layer):
    a = layer.split()[3]; out = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    for r, op in ((3, 0.95), (12, 0.8), (40, 0.65)):
        m = a.filter(ImageFilter.GaussianBlur(r)).point(lambda v, op=op: int(min(255, v * op * 2.2)))
        sh = Image.new("RGBA", layer.size, (12, 14, 10, 0)); sh.putalpha(m); out = Image.alpha_composite(out, sh)
    return Image.alpha_composite(out, layer)
def label_layer(anchor, small, big, k_line=1.0, k_text=1.0, off=(230, 260)):
    """anchor = organ centre px; label at anchor + off (choose a calm area beside the animal); build progress 0..1."""
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    fb, fs = inter(40, 650), inter(26, 500)
    bw = sum(fb.getlength(ch) + 2.4 for ch in big)
    ax, ay = anchor
    tx = min(max(ax + off[0], 60), W - 140 - bw); ty = min(max(ay + off[1], 300), 1240)   # out of safe area and caption band
    left = ax > tx + bw / 2                                   # label sits left of the organ: line enters from the right
    elbow = (tx + bw + 24, ty + 26) if left else (tx - 24, ty + 26)
    end = (tx + bw + 6, elbow[1]) if left else (tx - 6, elbow[1])
    pts = [(ax, ay), (ax + (elbow[0] - ax) * 0.35, elbow[1]), elbow, end]
    segs = list(zip(pts, pts[1:])); lens = [np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in segs]; tot = sum(lens) * k_line
    for (a, b), l in zip(segs, lens):
        if tot <= 0: break
        f_ = min(1, tot / l); d.line([a, (a[0] + (b[0] - a[0]) * f_, a[1] + (b[1] - a[1]) * f_)], fill=(255, 255, 255, 217), width=4); tot -= l
    r = 11; d.ellipse([ax - r, ay - r, ax + r, ay + r], fill=(255, 255, 255, 255))
    d.ellipse([ax - r - 9, ay - r - 9, ax + r + 9, ay + r + 9], outline=(255, 255, 255, 150), width=3)
    if k_text > 0:
        T = Image.new("RGBA", (W, H), (0, 0, 0, 0)); td = ImageDraw.Draw(T)
        td.text((tx + bw - fs.getlength(small) if left else tx, ty - 34), small, font=fs, fill=(255, 255, 255, 191)); x = tx
        for ch in big: td.text((x, ty), ch, font=fb, fill=(255, 255, 255, 255)); x += fb.getlength(ch) + 2.4
        T.putalpha(T.split()[3].point(lambda v: int(v * k_text))); L = Image.alpha_composite(L, T)
    return soft_shadow(L)

def to_img(a): return Image.fromarray((a * 255 + 0.5).astype(np.uint8))

if __name__ == "__main__":
    mode, d, shot, out = sys.argv[1:5]; opt = sys.argv[5:]
    get = lambda k, dflt=None: opt[opt.index(k) + 1] if k in opt else dflt
    S = Shot(d, shot, get("--bg"), focus_always="--focus-always" in opt); lab = get("--label"); OFF = tuple(int(v) for v in get("--labelpos", "230,260").split(","))
    print(f"{shot}: animal fills {S.fill * 100:.0f} % of the frame height; focus centre {S.focus_c}")
    if mode == "still":
        m = float(get("--m", "1.0" if S.focus2 is not None else "0"))
        im = to_img(S.frame(float(get("--t", "1.0")), m)).convert("RGBA")
        anchor = S.focus2_c if (m >= 1 and S.focus2_c) else S.focus_c
        if get("--anchor"):   # explicit anchor px "x,y" or "top" (highest point of the explained part)
            if get("--anchor") == "top":
                ys, xs = np.nonzero(S.focus[..., 3] > 0.5); k = int(np.argmin(ys)); anchor = (float(xs[k]), float(ys[k]) + 14)
            else: anchor = tuple(float(v) for v in get("--anchor").split(","))
        if lab: sm, bg_ = lab.split("|"); im = Image.alpha_composite(im, label_layer(anchor, sm, bg_, off=OFF))
        im.convert("RGB").save(out)
    elif mode == "morph":   # organ -> everyday object -> label, ~2 s at 30 fps, x-ray already on
        sm, bg_ = lab.split("|")
        plan = [(0.0, 0, 0)] * 12 + [((i + 1) / 21, 0, 0) for i in range(21)] + [(1.0, (i + 1) / 6, 0) for i in range(6)] \
             + [(1.0, 1, (i + 1) / 3) for i in range(3)] + [(1.0, 1, 1)] * 18
        p = subprocess.Popen([FFMPEG, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30", "-i", "-",
                              "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", out], stdin=subprocess.PIPE)
        frames = []
        for m, kl, kt in plan:
            im = to_img(S.frame(1.0, m)).convert("RGBA")
            if kl > 0: im = Image.alpha_composite(im, label_layer(S.focus2_c, sm, bg_, kl, kt, off=OFF))
            im = im.convert("RGB"); p.stdin.write(im.tobytes()); frames.append(im)
        p.stdin.close(); p.wait()
        if get("--strip"):
            idx = [0, 14, 20, 26, 33, 41, len(frames) - 1]; th = [frames[i].resize((360, 640)) for i in idx]
            st = Image.new("RGB", (len(th) * 370 - 10, 680), (20, 20, 20)); dr = ImageDraw.Draw(st)
            for k, (i, im) in enumerate(zip(idx, th)):
                st.paste(im, (k * 370, 40)); dr.text((k * 370 + 8, 8), f"Frame {i + 1}  ({i / 30:.2f} s)", font=inter(22, 600), fill=(255, 255, 255))
            st.save(get("--strip"))
    else:
        sm, bg_ = lab.split("|"); frames = []
        plan = [(0.0, 0, 0)] * 12 + [(i / 14, 0, 0) for i in range(15)] + [(1.0, 0, 0)] * 9 \
             + [(1.0, (i + 1) / 6, 0) for i in range(6)] + [(1.0, 1, (i + 1) / 3) for i in range(3)] + [(1.0, 1, 1)] * 36
        p = subprocess.Popen([FFMPEG, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30", "-i", "-",
                              "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", out], stdin=subprocess.PIPE)
        cache = {}
        for t, kl, kt in plan:
            if t not in cache: cache[t] = to_img(S.frame(t)).convert("RGBA")
            im = cache[t]
            if kl > 0: im = Image.alpha_composite(im, label_layer(S.focus_c, sm, bg_, kl, kt, off=OFF))
            im = im.convert("RGB"); p.stdin.write(im.tobytes()); frames.append(im)
        p.stdin.close(); p.wait()
        if get("--strip"):
            idx = [11, 15, 19, 23, 27, 44, len(frames) - 1]; th = [frames[i].resize((360, 640)) for i in idx]
            st = Image.new("RGB", (len(th) * 370 - 10, 680), (20, 20, 20)); dr = ImageDraw.Draw(st)
            for k, (i, im) in enumerate(zip(idx, th)):
                st.paste(im, (k * 370, 40)); dr.text((k * 370 + 8, 8), f"Frame {i + 1}  ({i / 30:.2f} s)", font=inter(22, 600), fill=(255, 255, 255))
            st.save(get("--strip"))
    print("WROTE", out)
