"""Compositor for the deer rough cut 1 (STYLEGUIDE §6, §11b, §12.3 look v4, §12.4).
usage: uv run --with numpy --with pillow python -I tools/deer_comp.py FRAMEDIR OUT.mp4 [--jobs 8] [--range F0,F1] [--stills T1,T2,...]
Reads FRAMEDIR/fNNNNN_<pass>.png + fNNNNN.json (set/scenes/deer_draft1.py), episodes/deer/plan_draft1.py,
episodes/deer/words.json, episodes/deer/cap_sched.json. Composites at 1080x1920 and writes 540x960 / 30 fps with the voice.
X-ray as tools/xray_comp.py STYLE=v4, but the contour comes from the hull alpha (no Freestyle pass)."""
import sys, os, json, math, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from projcfg import FFMPEG  # ffmpeg path from config.local.json
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools")); sys.path.insert(0, os.path.join(ROOT, "episodes", "deer"))
os.environ.setdefault("CAP_SCHED", os.path.join(ROOT, "episodes", "deer", "cap_sched.json"))
import captions as C
import xray_comp as XC
import plan_draft1 as P

W, H = 1080, 1920
OW, OH = 540, 960
HULL_OPA, HULL_SAT, CTX_A, CTX_UNDER, LINE_A, RIM_A, GLOW_A, LOCAL = 0.50, 0.65, 0.18, 0.05, 0.85, 0.35, 0.30, 0.6
D = None
WORDS = C.words_from_alignment(json.load(open(os.path.join(ROOT, "episodes", "deer", "words.json"))))
FONT = C.font(); BLOCKS = C.build_blocks(WORDS, FONT)

def load(f, n):
    p = f"{D}/f{f:05d}_{n}.png"
    im = Image.open(p).convert("RGBA").resize((W, H), Image.BILINEAR)
    return np.asarray(im).astype(np.float32) / 255.0
def ease(x): return P.ease(x)
def smooth(a, b, t): x = np.clip((t - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def blur(a, r): return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255
def over(dst, rgb, a): return dst * (1 - a[..., None]) + rgb * a[..., None]
def unpm(x): return np.clip(x[..., :3] / np.maximum(x[..., 3:], 1e-4), 0, 1)
def lum(x): return (0.2126 * x[..., 0] + 0.7152 * x[..., 1] + 0.0722 * x[..., 2])[..., None]
def edge(A, w=9):
    im = Image.fromarray((A * 255).astype(np.uint8)); r = w // 2 * 2 + 1
    mx = np.asarray(im.filter(ImageFilter.MaxFilter(r))).astype(np.float32); mn = np.asarray(im.filter(ImageFilter.MinFilter(r))).astype(np.float32)
    return blur(np.clip((mx - mn) / 255.0, 0, 1), 1.2)

def centre(F):
    ys, xs = np.nonzero(F[..., 3] > 0.5); return (float(xs.mean()), float(ys.mean())) if len(xs) else None
def scaled(F, c, k, a):
    im = Image.fromarray((np.clip(F, 0, 1) * 255).astype(np.uint8), "RGBA")
    im = im.transform((W, H), Image.AFFINE, (1 / k, 0, c[0] - c[0] / k, 0, 1 / k, c[1] - c[1] / k), resample=Image.BILINEAR)
    out = np.asarray(im).astype(np.float32) / 255; out[..., 3] *= a; out[..., :3] *= a; return out

def xray(f, t, seg, x, m, fk):
    bg = load(f, "bg")[..., :3]; hull = load(f, "hull"); feat = load(f, "feat"); ctx = load(f, "ctx"); foc = load(f, "focus")
    A = hull[..., 3]; hrgb = unpm(hull)
    hull_n = np.clip((lum(hrgb) + HULL_SAT * (hrgb - lum(hrgb))) * 1.08, 0, 1)
    F = foc
    if m > 0 and os.path.exists(f"{D}/f{f:05d}_focus2.png"):
        F2 = load(f, "focus2"); c1, c2 = centre(foc), centre(F2)
        if m >= 1 or c1 is None: F = F2
        elif c2 is not None:
            a1 = 1 - smooth(0.0, 0.7, m); a2 = smooth(0.3, 1.0, m)
            A_ = scaled(foc, c1, 1 - 0.4 * ease(m), a1); B_ = scaled(F2, c2, 0.6 + 0.4 * ease(m), a2); F = B_ + A_ * (1 - B_[..., 3:])
    e = ease(x); fa = F[..., 3] * fk
    near = np.clip(blur(np.clip(F[..., 3] * 3, 0, 1), 70) * 2.5, 0, 1) * fk
    opa = (HULL_OPA * (1 - LOCAL * near))[..., None]
    body = hrgb * (1 - e) + (opa * hull_n + (1 - opa) * bg) * e
    img = over(bg.copy(), body, A)
    ca = ctx[..., 3] * e * CTX_A * (1 - (1 - CTX_UNDER / CTX_A) * (fa > 0.02))
    img = over(img, unpm(ctx), np.clip(ca, 0, 1))
    img = over(img, unpm(feat), feat[..., 3])          # eyes, hooves, antlers, eyeshine: opaque
    img = over(img, np.ones_like(img), blur(fa, 16) * GLOW_A * (1 - fa))
    img = over(img, unpm(F), fa)
    rim = np.clip((A - blur(A, 10)) * 2.2, 0, 1)
    img = over(img, np.ones_like(img), rim * RIM_A * e * A)
    img = over(img, np.ones_like(img), edge(A) * LINE_A * smooth(0.0, 0.3, x))
    return np.clip(img, 0, 1)

# ---------------- 2D strokes (white, 4 px, 85 %, soft shadow) ----------------
def stroke_layer(draw_fn):
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); draw_fn(ImageDraw.Draw(L)); return XC.soft_shadow(L)
WH = (255, 255, 255, 217)
def arrow(d, a, b, k=1.0):
    bx, by = a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k
    d.line([a, (bx, by)], fill=WH, width=4)
    ang = math.atan2(by - a[1], bx - a[0])
    for s in (-1, 1): d.line([(bx, by), (bx - 26 * math.cos(ang + s * 0.5), by - 26 * math.sin(ang + s * 0.5))], fill=WH, width=4)

def overlays(t, anc):
    layers = []
    def A(n): return anc.get(n, [W / 2, H / 2, 1])[:2]
    # light ray: in from the headlights (left), bounce on the mirror, back out
    if P.RAY[0] <= t < P.RAY[1] + 0.2:
        e = A("eye"); src = (60, e[1] - 220); out = (60, e[1] + 120); u = (t - P.RAY[0]) / (P.RAY[1] - P.RAY[0])
        fade = 1 - P.ramp(t, P.RAY[1], 0.2)
        def dr(d):
            if u < 0.45: arrow(d, src, e, min(1, u / 0.35))
            else:
                d.line([src, e], fill=(255, 255, 255, 120), width=4); arrow(d, e, out, min(1, (u - 0.45) / 0.35))
        L = stroke_layer(dr); L.putalpha(L.split()[3].point(lambda v: int(v * fade))); layers.append(L)
    # eyes glow: expanding rings on the eye
    if P.GLOW[0] <= t < P.GLOW[1]:
        e = A("eye"); u = (t - P.GLOW[0]) * 1.4
        def dr(d):
            for k in range(3):
                r = 40 + 120 * ((u + k / 3) % 1.0); a_ = int(217 * (1 - (u + k / 3) % 1.0))
                d.ellipse([e[0] - r, e[1] - r, e[0] + r, e[1] + r], outline=(255, 255, 255, a_), width=4)
        layers.append(stroke_layer(dr))
    # sound arcs from behind into the ear
    if P.WAVES[0] <= t < P.WAVES[1]:
        e = A("ear"); u = (t - P.WAVES[0])
        def dr(d):
            for k in range(3):
                ph = (u * 0.9 + k / 3) % 1.0; r = 60 + 260 * (1 - ph); a_ = int(217 * min(1, ph * 3) * min(1, (1 - ph) * 4))
                cx = e[0] + 40
                d.arc([cx - r, e[1] - r, cx + r, e[1] + r], start=-40, end=40, fill=(255, 255, 255, a_), width=4)
        layers.append(stroke_layer(dr))
    # bacteria: small dots swarming in the rumen (deterministic)
    if P.BACTERIA[0] <= t < P.BACTERIA[1]:
        r_ = A("rumen"); rs = np.random.RandomState(5); pts = rs.uniform(-1, 1, (40, 2)); ph = rs.uniform(0, 6.28, 40)
        k = min(P.ramp(t, P.BACTERIA[0], 0.3), 1 - P.ramp(t, P.BACTERIA[1] - 0.3, 0.3))
        def dr(d):
            for (px, py), p_ in zip(pts, ph):
                x_ = r_[0] - 150 + px * 120 + 14 * math.sin(t * 5 + p_); y_ = r_[1] + py * 90 + 14 * math.cos(t * 4 + p_)
                d.ellipse([x_ - 6, y_ - 6, x_ + 6, y_ + 6], fill=(255, 255, 255, int(230 * k)))
        layers.append(stroke_layer(dr))
    # cud: a ball travels from the rumen up the neck to the mouth, then chewing ticks at the mouth
    if P.CUD[0] <= t < P.CUD[1]:
        r_, n_, m_ = A("rumen"), A("neck"), A("mouth"); u = (t - P.CUD[0]) / 1.3
        def dr(d):
            if u < 1:
                k = ease(u); path = [r_, n_, m_]
                seg = min(1, int(k * 2)); kk = k * 2 - seg
                a, b = path[seg], path[min(seg + 1, 2)]; x_, y_ = a[0] + (b[0] - a[0]) * kk, a[1] + (b[1] - a[1]) * kk
                d.line([r_, n_, m_], fill=(255, 255, 255, 90), width=4)
                d.ellipse([x_ - 16, y_ - 16, x_ + 16, y_ + 16], fill=(255, 255, 255, 235))
            else:
                ch = abs(math.sin((t - P.CUD[0] - 1.3) * 9)); r = 26 + 16 * ch
                d.ellipse([m_[0] - r, m_[1] - r, m_[0] + r, m_[1] + r], outline=WH, width=4)
        layers.append(stroke_layer(dr))
    # alarm rings
    if P.RINGS[0] <= t < P.RINGS[1]:
        a_ = A("alarm"); u = t - P.RINGS[0]
        def dr(d):
            for k in range(3):
                ph = (u * 1.2 + k / 3) % 1.0; r = 40 + 380 * ph; al = int(217 * (1 - ph))
                d.ellipse([a_[0] - r, a_[1] - r, a_[0] + r, a_[1] + r], outline=(255, 255, 255, al), width=4)
        layers.append(stroke_layer(dr))
    # labels (Etikett / number): dot -> line 6 frames -> text 3 frames; fade out 3 frames at the end
    for lb in P.LABELS:
        if lb["t0"] <= t < lb["t1"]:
            kl = min(1, (t - lb["t0"]) * P.FPS / 6); kt = min(1, max(0, ((t - lb["t0"]) * P.FPS - 6) / 3))
            L = XC.label_layer(tuple(A(lb["anchor"])), lb["small"], lb["big"], kl, kt, off=lb["off"])
            fo = min(1, (lb["t1"] - t) * P.FPS / 3)
            if fo < 1: L.putalpha(L.split()[3].point(lambda v: int(v * fo)))
            layers.append(L)
    return layers

def endcard(img, t):
    k = P.ramp(t, P.ENDCARD, 0.1)
    img = Image.blend(img, Image.new("RGB", img.size, (0, 0, 0)), 0.30 * k).convert("RGBA")
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    fq = XC.inter(56, 600); fc = XC.inter(40, 600)
    q = P.QUESTION; words = q.split(); lines = [q]
    if fq.getlength(q) > W * 0.85:
        best = min(range(1, len(words)), key=lambda i: abs(fq.getlength(" ".join(words[:i])) - fq.getlength(" ".join(words[i:]))))
        lines = [" ".join(words[:best]), " ".join(words[best:])]
    lh = int(56 * 1.25); y0 = 1100 - lh * len(lines) / 2
    for i, ln in enumerate(lines): d.text(((W - fq.getlength(ln)) / 2, y0 + i * lh), ln, font=fq, fill=(255, 255, 255, 255))
    c = "Tell me in the comments"; cy = y0 + lh * len(lines) + 40; tw = fc.getlength(c) + 22 + 36; cx0 = (W - tw) / 2
    d.text((cx0, cy), c, font=fc, fill=(255, 255, 255, 191))
    bob = 6 * math.sin(2 * math.pi * (t - P.ENDCARD)); ax = cx0 + fc.getlength(c) + 22 + 18; ay = cy + 26 + bob
    d.line([(ax - 18, ay - 9), (ax, ay + 9), (ax + 18, ay - 9)], fill=(255, 255, 255, 217), width=4, joint="curve")
    L = XC.soft_shadow(L); L.putalpha(L.split()[3].point(lambda v: int(v * k)))
    return Image.alpha_composite(img, L)

def frame(f):
    t = f / P.FPS; meta = json.load(open(f"{D}/f{f:05d}.json")); anc = meta["anchors"]
    seg, x, m = P.xray_state(t)
    if "beauty" in meta["passes"]: arr = load(f, "beauty")[..., :3]
    else: arr = xray(f, t, seg, x, m, P.focus_alpha(t))
    w_ = P.val(P.WHITEOUT, t)
    if w_ > 0:
        b = blur(lum(arr)[..., 0], 30)[..., None]
        arr = np.clip(arr * (1 - w_) + (0.85 + 0.15 * b) * w_ + 0.25 * w_ * blur(np.clip(lum(arr)[..., 0] * 2 - 1, 0, 1), 60)[..., None], 0, 1)
    img = Image.fromarray((arr * 255 + 0.5).astype(np.uint8)).convert("RGBA")
    for L in overlays(t, anc): img = Image.alpha_composite(img, L)
    if t >= P.ENDCARD: img = endcard(img.convert("RGB"), t)
    else: img = Image.alpha_composite(img, C.render(C.block_at(BLOCKS, t), t, FONT))
    return img.convert("RGB")

def work(f): return frame(f).resize((OW, OH), Image.LANCZOS).tobytes()
def init(d):
    global D; D = d

if __name__ == "__main__":
    D, out = sys.argv[1], sys.argv[2]; opt = sys.argv[3:]
    get = lambda k, dflt=None: opt[opt.index(k) + 1] if k in opt else dflt
    jobs = int(get("--jobs", "8"))
    if get("--stills"):
        for ts in get("--stills").split(","):
            f = int(round(float(ts) * P.FPS)); frame(f).save(f"{out}_{f:05d}.png"); print("still", f)
        sys.exit(0)
    f0, f1 = (int(v) for v in get("--range", f"0,{P.NFRAMES - 1}").split(","))
    voice = os.path.join(ROOT, "output", "voice", "deer", "final_el.wav")
    p = subprocess.Popen([FFMPEG, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OW}x{OH}", "-r", str(P.FPS), "-i", "-",
                          "-i", voice, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium",
                          "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-af", "loudnorm=I=-14:TP=-1.5:LRA=7,apad", "-t", f"{(f1 - f0 + 1) / P.FPS:.3f}", out], stdin=subprocess.PIPE)
    with Pool(jobs, initializer=init, initargs=(D,)) as pool:
        for i, b in enumerate(pool.imap(work, range(f0, f1 + 1), chunksize=4)):
            p.stdin.write(b)
            if i % 150 == 0: print("frame", f0 + i, flush=True)
    p.stdin.close(); p.wait(); print("WROTE", out)
