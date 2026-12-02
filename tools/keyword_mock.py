"""Mock-ups for the comparison keyword (STYLEGUIDE §12): two quiet, white-only variants next to our normal caption block.
usage: uv run --with pillow python -I tools/keyword_mock.py BG.png OUT_PREFIX
writes OUT_PREFIX_A.png (label at the organ; the chosen style). variant_b() is kept only for reference.
Placeholder text only (no fact claim)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import captions as C

BG, OUT = sys.argv[1], sys.argv[2]
W, H = 1080, 1920
# caption: one sentence, active word = "sump" (the comparison word), ghost style from captions.py
SENT = "Which means your heart is basically a sump pump.".split()
words = [{"w": w, "start": 0.3 * i, "end": 0.3 * i + 0.28} for i, w in enumerate(SENT)]
T_ACTIVE = words[7]["start"] + 0.2  # "sump"
KEY = "SUMP PUMP"; HEART = (552, 852)   # heart centre in output/stills/xray_test.png

def inter(size, weight):
    f = ImageFont.truetype(C.FONT, size); f.set_variation_by_axes([32, weight]); return f

def soft_shadow(layer):
    """Same soft shadow as tools/captions.py render(): blur 3/12/40, strength .95/.8/.65 x 2.2, colour #0C0E0A."""
    a = layer.split()[3]; out = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    for blur, op in ((3, 0.95), (12, 0.8), (40, 0.65)):
        m = a.filter(ImageFilter.GaussianBlur(blur)).point(lambda v, op=op: int(min(255, v * op * 2.2)))
        sh = Image.new("RGBA", layer.size, (12, 14, 10, 0)); sh.putalpha(m); out = Image.alpha_composite(out, sh)
    return Image.alpha_composite(out, layer)

def caption_layer():
    f = C.font(); blocks = C.build_blocks(words, f)
    return C.render(C.block_at(blocks, T_ACTIVE), T_ACTIVE, f)

def variant_a():
    """A: 'Etikett' - small label pinned to the organ: dot on the organ, thin leader line, caps label with tracking."""
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    f = inter(40, 650); tx, ty = 600, 560            # label above-right of the heart, over the calm back/sky
    elbow = (tx - 24, ty + 26)
    d.line([HEART, (HEART[0] + 10, elbow[1] + 60), elbow], fill=(255, 255, 255, 215), width=4, joint="curve")
    d.line([elbow, (tx - 6, elbow[1])], fill=(255, 255, 255, 215), width=4)
    r = 11; d.ellipse([HEART[0] - r, HEART[1] - r, HEART[0] + r, HEART[1] + r], fill=(255, 255, 255, 255))
    d.ellipse([HEART[0] - r - 9, HEART[1] - r - 9, HEART[0] + r + 9, HEART[1] + r + 9], outline=(255, 255, 255, 150), width=3)
    x = tx
    for ch in KEY:                                    # +6 % tracking
        d.text((x, ty), ch, font=f, fill=(255, 255, 255, 255)); x += f.getlength(ch) + 2.4
    small = inter(26, 500); d.text((tx, ty - 34), "YOUR HEART =", font=small, fill=(255, 255, 255, 190))
    return soft_shadow(L)

def variant_b():
    """B: 'Kapitel-Zeile' - headline at the top under the HUD zone, ghost style: 'your' 50 %, keyword 100 %, thin bar."""
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    f = inter(68, 650); a, b = "your ", "sump pump"
    w = f.getlength(a + b); x0 = (W - w) / 2; y = 238
    d.text((x0, y), a, font=f, fill=(255, 255, 255, 128)); d.text((x0 + f.getlength(a), y), b, font=f, fill=(255, 255, 255, 255))
    bx0 = x0 + f.getlength(a); bw = f.getlength(b); by = y + 92
    d.rounded_rectangle([bx0, by, bx0 + bw, by + 6], radius=3, fill=(255, 255, 255, 230))
    return soft_shadow(L)

base = Image.open(BG).convert("RGBA").resize((W, H)); cap = caption_layer(); outs = []
for tag, layer in (("A", variant_a()),):   # variant B ("Kapitel-Zeile") rejected 10.11.2026, STYLEGUIDE §12.4
    img = Image.alpha_composite(Image.alpha_composite(base, layer), cap).convert("RGB")
    img.save(f"{OUT}_{tag}.png"); outs.append(img)
print("ok", OUT)
