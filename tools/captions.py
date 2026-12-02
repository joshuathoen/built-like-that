"""Caption renderer, STYLEGUIDE.md §6 (ghost-word style).
- words + times from ElevenLabs alignment json
- blocks: one sentence (or two short ones) per block, <=2 lines, lines broken at
  phrase boundaries, line width <= 85 % of frame
- active word white 100 %, others white 35 %, 3.5-frame crossfade, block fades in over 3 frames
- soft dark shadow, no pill
usage:
  python tools/captions.py still  ALIGN.json BG.png OUT.png  T_SECONDS
  python tools/captions.py video  ALIGN.json OUT.mov DURATION_S   (ProRes 4444 with alpha)
"""
import sys, json, re, subprocess, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from projcfg import FFMPEG  # ffmpeg path from config.local.json
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
FONT = os.path.join(os.path.dirname(__file__), "..", "assets", "fonts", "Inter-Variable.ttf")
SIZE, WEIGHT = 46, 600
MAX_WORDS = 9
MAXW = int(W * 0.85)
CENTER_Y = int(os.environ.get("CAP_Y", "1400"))  # lower third, above the 380 px bottom UI zone; per shot
# optional schedule: JSON [[t, y, backdrop_alpha], ...] -> from time t on, block centre y and darkening strength
CAP_SCHED = json.load(open(os.environ["CAP_SCHED"])) if os.environ.get("CAP_SCHED") else None
def cap_at(t):
    y, dark = CENTER_Y, 0.30
    for row in (CAP_SCHED or []):
        if row[0] <= t: y, dark = row[1], row[2]
    return y, dark
LINE_H = int(SIZE * 1.32)
DIM, FADE_F, BLOCK_IN_F = 0.50, 3.5, 3
NO_LINE_END = {"a", "an", "the", "of", "to", "and", "on", "in", "your", "his", "her", "its", "my",
               "that's", "is", "for", "with", "at", "than", "so", "but", "then", "about", "up"}

def font():
    f = ImageFont.truetype(FONT, SIZE); f.set_variation_by_axes([32, WEIGHT]); return f

def words_from_alignment(al):
    if isinstance(al, list):  # episodes/<slug>/words.json: [[word, start, end], ...] or [{"word", "start", "end"}, ...]
        return [{"w": x[0], "start": x[1], "end": x[2]} if isinstance(x, list) else {"w": x["word"], "start": x["start"], "end": x["end"]} for x in al]
    chars, st, en = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    words, cur, s0 = [], "", None
    for c, a, b in zip(chars, st, en):
        if c.isspace():
            if cur: words.append({"w": cur, "start": s0, "end": last}); cur = ""
            continue
        if not cur: s0 = a
        cur += c; last = b
    if cur: words.append({"w": cur, "start": s0, "end": last})
    return words

def text_w(f, s): return f.getlength(s)

def split_lines(ws, f):
    """Break a sentence (list of word dicts) into lines <= MAXW at phrase boundaries."""
    text = lambda seq: " ".join(x["w"] for x in seq)
    if text_w(f, text(ws)) <= MAXW: return [ws]
    best, best_score = None, 1e9
    for k in range(1, len(ws)):
        a, b = ws[:k], ws[k:]
        wa, wb = text_w(f, text(a)), text_w(f, text(b))
        if wa > MAXW: break
        score = abs(wa - wb)
        if re.search(r"[,;:.?!]$", a[-1]["w"]): score -= 400      # prefer punctuation breaks
        if a[-1]["w"].lower().strip(",.") in NO_LINE_END: score += 600  # never end on a function word
        if wb > MAXW: score += 2000 + wb
        if score < best_score: best, best_score = k, score
    return [ws[:best]] + split_lines(ws[best:], f)

def build_blocks(words, f):
    """sentences -> phrases (long sentences split at phrase boundaries) -> lines (short phrases
    packed together up to MAXW / MAX_WORDS) -> blocks of <= 2 lines."""
    sents, cur = [], []
    for w in words:
        cur.append(w)
        if re.search(r"[.?!]$", w["w"]): sents.append(cur); cur = []
    if cur: sents.append(cur)
    # STYLEGUIDE §6: a block never shows words of the next sentence. Each sentence is its own block
    # (short punchlines stand alone); a sentence longer than 2 lines is split into several blocks.
    out = []
    for s_ in sents:
        lines = split_lines(s_, f)
        for i in range(0, len(lines), 2):
            blk = lines[i:i + 2]; ws = [w for line in blk for w in line]
            out.append({"lines": blk, "start": ws[0]["start"], "end": ws[-1]["end"]})
    # a block stays on screen until the next block's first word starts
    for i, b in enumerate(out):
        b["show_from"] = b["start"] if i == 0 else max(out[i - 1]["end"], b["start"])
        b["show_to"] = out[i + 1]["start"] if i + 1 < len(out) else b["end"] + 1.0
    return out

def word_alpha(ws, i, t):
    fade = FADE_F / FPS
    on = min(1, max(0, (t - ws[i]["start"]) / fade))
    off = min(1, max(0, (t - ws[i + 1]["start"]) / fade)) if i + 1 < len(ws) else 0
    act = on * (1 - off)
    return DIM + (1 - DIM) * act

def render(block, t, f):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if block is None: return img
    ws = [w for line in block["lines"] for w in line]
    blk_a = min(1, max(0, (t - block["show_from"]) / (BLOCK_IN_F / FPS)))
    cy, dark = cap_at(block["show_from"])
    n = len(block["lines"]); y0 = cy - (n * LINE_H) / 2
    space = text_w(f, " ")
    mask = Image.new("L", (W, H), 0); md = ImageDraw.Draw(mask)
    txt = Image.new("RGBA", (W, H), (0, 0, 0, 0)); td = ImageDraw.Draw(txt)
    k = 0
    for li, line in enumerate(block["lines"]):
        lw = text_w(f, " ".join(w["w"] for w in line)); x = (W - lw) / 2; y = y0 + li * LINE_H
        for w in line:
            a = word_alpha(ws, k, t) * blk_a
            md.text((x, y), w["w"], font=f, fill=255)
            td.text((x, y), w["w"], font=f, fill=(255, 255, 255, int(255 * a)))
            x += text_w(f, w["w"]) + space; k += 1
    # darkening behind the block: a soft, heavily blurred elliptical falloff (no box edge), peak = `dark` (<= 65 %)
    bb = mask.getbbox()
    if bb:
        cx_, cy_ = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2
        rx, ry = (bb[2] - bb[0]) / 2 + 70, (bb[3] - bb[1]) / 2 + 60
        sm = 4  # build the falloff at 1/4 resolution, then upscale (smooth and fast)
        g = Image.new("L", (W // sm, H // sm), 0); gd = ImageDraw.Draw(g)
        steps = 24
        for k in range(steps):  # concentric ellipses -> radial gradient, then blurred
            f_ = 1 - k / steps; a_ = (k + 1) / steps
            gd.ellipse(((cx_ - rx * (0.55 + 0.75 * f_)) / sm, (cy_ - ry * (0.55 + 0.9 * f_)) / sm,
                        (cx_ + rx * (0.55 + 0.75 * f_)) / sm, (cy_ + ry * (0.55 + 0.9 * f_)) / sm), fill=int(255 * a_ ** 1.6))
        g = g.filter(ImageFilter.GaussianBlur(40 / sm)).resize((W, H), Image.BILINEAR)
        g = g.point(lambda v: int(v * min(dark, 0.65) * blk_a))
        layer = Image.new("RGBA", (W, H), (8, 10, 7, 0)); layer.putalpha(g)
        img = Image.alpha_composite(img, layer)
    # soft shadow, wider than draft 3: tight + medium + wide blur, constant per block (dim words stay readable)
    for radius, strength in ((3, 0.95), (12, 0.8), (40, 0.65)):
        sh = mask.filter(ImageFilter.GaussianBlur(radius)).point(lambda v: int(min(255, v * strength * 2.2 * blk_a)))
        layer = Image.new("RGBA", (W, H), (12, 14, 10, 0)); layer.putalpha(sh)
        img = Image.alpha_composite(img, layer)
    return Image.alpha_composite(img, txt)

HUD_SIZE, HUD_X, HUD_Y, HUD_ROW, HUD_VAL_X = 34, 48, 170, 62, 248
def money(v): return f"${v:,.0f}"

def hud_values(events, t):
    """events: list of {t, you, neighbor}; values count up over 0.4 s after each event."""
    cur = {"you": 0, "neighbor": 0}; prev = dict(cur)
    for e in sorted(events, key=lambda e: e["t"]):
        if e["t"] > t: break
        prev = dict(cur); cur = {"you": e.get("you", cur["you"]), "neighbor": e.get("neighbor", cur["neighbor"])}
        k = min(1, (t - e["t"]) / 0.4); k = 1 - (1 - k) ** 3
        live = {key: prev[key] + (cur[key] - prev[key]) * k for key in cur}
    return live if events and events[0]["t"] <= t else cur

def render_hud(vals):
    f = ImageFont.truetype(FONT, HUD_SIZE); f.set_variation_by_axes([32, WEIGHT])
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    mask = Image.new("L", (W, H), 0); md = ImageDraw.Draw(mask)
    txt = Image.new("RGBA", (W, H), (0, 0, 0, 0)); td = ImageDraw.Draw(txt)
    for i, (label, key) in enumerate((("YOU", "you"), ("NEIGHBOR", "neighbor"))):
        y = HUD_Y + i * HUD_ROW - HUD_SIZE * 0.6
        for x, s_, a in ((HUD_X, label, 0.75), (HUD_VAL_X, money(vals[key]), 1.0)):
            md.text((x, y), s_, font=f, fill=255); td.text((x, y), s_, font=f, fill=(255, 255, 255, int(255 * a)))
    for radius, strength in ((3, 0.9), (9, 0.75), (30, 0.6)):
        sh = mask.filter(ImageFilter.GaussianBlur(radius)).point(lambda v: int(min(255, v * strength * 2.2)))
        layer = Image.new("RGBA", (W, H), (12, 14, 10, 0)); layer.putalpha(sh); img = Image.alpha_composite(img, layer)
    return Image.alpha_composite(img, txt)

def block_at(blocks, t):
    for b in blocks:
        if b["show_from"] <= t < b["show_to"]: return b
    return None

if __name__ == "__main__":
    mode = sys.argv[1]; al = json.load(open(sys.argv[2])); f = font()
    words = words_from_alignment(al); blocks = build_blocks(words, f)
    json.dump([{"lines": [[w["w"] for w in l] for l in b["lines"]], "show_from": round(b["show_from"], 3),
                "show_to": round(b["show_to"], 3)} for b in blocks], sys.stdout, indent=1); print()
    if mode == "still":
        bg, out, t = sys.argv[3], sys.argv[4], float(sys.argv[5])
        base = Image.open(bg).convert("RGBA").resize((W, H))
        img = Image.alpha_composite(base, render(block_at(blocks, t), t, f))
        if len(sys.argv) > 6:  # optional HUD events json
            img = Image.alpha_composite(img, render_hud(hud_values(json.load(open(sys.argv[6])), t)))
        img.convert("RGB").save(out)
    elif mode == "video":
        out, dur = sys.argv[3], float(sys.argv[4])
        p = subprocess.Popen([FFMPEG, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}",
                              "-r", str(FPS), "-i", "-", "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", out],
                             stdin=subprocess.PIPE)
        hud = json.load(open(sys.argv[5])) if len(sys.argv) > 5 else None
        cache = {}
        for fr in range(int(dur * FPS)):
            t = fr / FPS; img = render(block_at(blocks, t), t, f)
            if hud:
                v = hud_values(hud, t); k_ = (round(v["you"]), round(v["neighbor"]))
                if k_ not in cache: cache[k_] = render_hud(v)
                img = Image.alpha_composite(img, cache[k_])
            p.stdin.write(img.tobytes())
        p.stdin.close(); p.wait()
