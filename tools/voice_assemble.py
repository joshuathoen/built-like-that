"""Assemble the chosen sentence takes into one narration track + word timings on the ORIGINAL script tokens.

usage: uv run --with numpy --with scipy --with num2words python tools/voice_assemble.py OUT_DIR episodes/<slug>/script.txt
reads OUT_DIR/selection.json, OUT_DIR/asr.json; writes OUT_DIR/narration.wav (48 kHz mono 24 bit),
OUT_DIR/words.json ([[token, start, end], ...] = script.split()), OUT_DIR/sentence_times.json, OUT_DIR/assemble_report.json

Rules (STYLEGUIDE §9): no time-stretching. Silence inside a take > 250 ms -> 250 ms. Between sentences 120 ms,
after punchlines PUNCH (450 ms), before "Congratulations." 600 ms. Each take: leading/trailing silence trimmed,
speech level matched to the median (max +-3 dB), 15 ms fades into a continuous room tone at the takes' noise floor.
"""
import sys, os, re, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from projcfg import FFMPEG  # ffmpeg path from config.local.json
import numpy as np
from num2words import num2words

SR = 48000
out, script = sys.argv[1:3]
sel = json.load(open(os.path.join(out, "selection.json"))); asr = json.load(open(os.path.join(out, "asr.json")))
FLOW = bool(os.environ.get("FLOW"))   # STYLEGUIDE §11: paragraph takes, no inserted pauses, natural pauses kept up to 450 ms
GAP, PUNCH, PRE_CONGRATS, XF = (0.25, 0.25, 0.25, 0.015) if FLOW else (0.12, 0.42, 0.60, 0.015)
INNER_MAX = 0.45 if FLOW else 0.25
if os.environ.get("PAUSE_CAP") == "off": INNER_MAX = 99.0   # 11.11.2026: natural pauses kept untouched (deer read_v3)
PUNCHLINES = ["It lands on your garage.", "looks like a cornflake.", "your mulch is in the next county.", "Your yard is thirty feet wide.",
              "It harvests his lawn too.", "Small town.", "In December.", "out of your old fence.", "what's left of your garage.", "He brought a cooler."]
SPOKEN = {"NFL": ["N", "F", "L"], "Forty-foot": ["Forty", "foot"]}

def clean(t): return re.sub(r"[^a-z0-9' ]", " ", t.lower().replace("-", " ")).split()
def variants(tok):
    t = tok.lower().strip(".,?!;:\""); dollars = t.startswith("$"); t = t.lstrip("$").replace(",", "")
    m = re.fullmatch(r"(\d+)(\D*)", t)
    if not m: return [clean(tok)]
    n = int(m.group(1)); rest = clean(m.group(2)); vs = [clean(num2words(n).replace(" and ", " "))]
    if 1100 <= n <= 9999 and n % 100 == 0: vs.append(clean(num2words(n, to="year")))
    return [v + rest + (["dollars"] if dollars else []) for v in vs]

def merge_numbers(words):
    """whisper splits "$3,000." into "$3" + ",000." - glue number pieces back together (times: union)"""
    out = []
    for w in words:
        if out and re.match(r"^[,.]\d", w["word"]) and re.search(r"\d$", out[-1]["word"]):
            out[-1] = dict(out[-1], word=out[-1]["word"] + w["word"], end=w["end"])
        else: out.append(dict(w))
    return out

def load(p):
    return np.frombuffer(subprocess.run([FFMPEG, "-v", "error", "-i", p, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).copy()
def env_db(x, hop):
    n = len(x) // hop; r = np.sqrt(np.mean(x[:n * hop].reshape(n, hop) ** 2, 1)); return 20 * np.log10(r + 1e-9)

hop = int(0.005 * SR); takes = []
for s in sel:
    x = load(s["file"]); db = env_db(x, hop); sp = np.percentile(db, 90); act = np.where(db > max(sp - 30, -38))[0]
    a, b = max(0, act[0] * hop - int(0.012 * SR)), min(len(x), (act[-1] + 1) * hop + int(0.02 * SR))
    floor = np.percentile(db, 5)
    words = merge_numbers((asr.get(s["file"]) or asr[os.path.abspath(s["file"])])["words"])
    # inner silences > 250 ms -> 250 ms, remapping word times
    sil = db < sp - 35; cuts = []; run = None
    for k, v in enumerate(np.append(sil, False)):
        if v and run is None: run = k
        if not v and run is not None:
            s0, s1 = run * hop, k * hop
            if s0 > a and s1 < b and (s1 - s0) / SR > INNER_MAX: cuts.append((s0 + int(INNER_MAX / 2 * SR), s1 - int(INNER_MAX / 2 * SR)))
            run = None
    keep, cur = [], a
    for c0, c1 in cuts: keep.append(x[cur:c0]); cur = c1
    keep.append(x[cur:b]); y = np.concatenate(keep)
    def remap(t):
        smp = t * SR - a
        for c0, c1 in cuts:
            if t * SR > c1: smp -= (c1 - c0)
            elif t * SR > c0: smp -= (t * SR - c0)
        return max(0.0, smp / SR)
    for w in words: w["start"], w["end"] = remap(w["start"]), remap(w["end"])
    takes.append({"s": s, "y": y, "speech_db": float(np.median(db[act])), "floor_db": float(floor), "words": words, "inner_cuts": len(cuts)})

med = np.median([t["speech_db"] for t in takes]); floor = np.median([t["floor_db"] for t in takes]); floor = max(floor, -78.0)
for t in takes:
    lim = 9 if len(t["s"]["text"].split()) <= 2 else 3   # one/two-word lines ("Fast.") come out quieter: allow more make-up gain
    g = float(np.clip(med - t["speech_db"], -lim, lim)); t["y"] = t["y"] * 10 ** (g / 20); t["gain_db"] = round(g, 2)

# layout
pos, layout = 0.12, []
for i, t in enumerate(takes):
    layout.append(pos); pos += len(t["y"]) / SR
    if i + 1 < len(takes):
        nxt = takes[i + 1]["s"]["text"]
        gap = PRE_CONGRATS if nxt.startswith("Congratulations") else (PUNCH if any(t["s"]["text"].endswith(p) for p in PUNCHLINES) else GAP)
        t["gap_after"] = gap; pos += gap
total = pos + 0.3
rng = np.random.default_rng(3); n = int(total * SR)
white = rng.standard_normal(n); b_, a_ = [0.049922035, -0.095993537, 0.050612699, -0.004408786], [1, -2.494956002, 2.017265875, -0.522189400]
from scipy.signal import lfilter
pink = lfilter(b_, a_, white)   # pink-ish room tone; level = the takes' noise floor
pink = pink / (np.sqrt(np.mean(pink ** 2)) + 1e-12) * 10 ** (floor / 20)
track = pink.astype(np.float32).copy(); xf = int(XF * SR)
for t, p0 in zip(takes, layout):
    y = t["y"].copy(); i0 = int(p0 * SR); i1 = i0 + len(y)
    ramp_in, ramp_out = np.linspace(0, 1, xf), np.linspace(1, 0, xf)
    y[:xf] *= ramp_in; y[-xf:] *= ramp_out
    duck = np.ones(len(y)); duck[:xf] = 1 - ramp_in; duck[-xf:] = 1 - ramp_out; duck[xf:-xf] = 0
    track[i0:i1] = track[i0:i1] * duck + y
peak = np.abs(track).max(); track = track / peak * 0.89 if peak > 0.89 else track
tmp = os.path.join(out, "narration.f32"); track.astype(np.float32).tofile(tmp)
subprocess.run([FFMPEG, "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", tmp, "-c:a", "pcm_s24le", os.path.join(out, "narration.wav")], check=True); os.remove(tmp)

# word timings on the original tokens
lines = [l.strip() for l in open(script) if l.strip()]
all_words, sent_times, report = [], [], []
for t, p0 in zip(takes, layout):
    orig = t["s"]["text"].split(); spoken_norm, owner = [], []
    for oi, tok in enumerate(orig):
        for sp in SPOKEN.get(tok.strip(".,?!"), [tok]):
            for w in clean(sp): spoken_norm.append(w); owner.append(oi)
    wt = [None] * len(spoken_norm); ptr = 0
    for w in t["words"]:
        vs = variants(w["word"]); pick = next((v for v in vs if spoken_norm[ptr:ptr + len(v)] == v), vs[0])
        L = len(pick)
        for k in range(L):
            if ptr + k < len(wt):
                wt[ptr + k] = (w["start"] + (w["end"] - w["start"]) * k / L, w["start"] + (w["end"] - w["start"]) * (k + 1) / L)
        ptr += L
    for k in range(len(wt)):  # fill holes (non-clean takes) by interpolation
        if wt[k] is None:
            prev = wt[k - 1][1] if k and wt[k - 1] else 0.0
            nxt = next((wt[j][0] for j in range(k + 1, len(wt)) if wt[j]), len(t["y"]) / SR)
            wt[k] = (prev, max(prev + 0.05, min(nxt, prev + 0.3)))
    for oi, tok in enumerate(orig):
        ks = [k for k, o in enumerate(owner) if o == oi]
        all_words.append([tok, round(p0 + wt[ks[0]][0], 4), round(p0 + wt[ks[-1]][1], 4)])
    sent_times.append({"s": t["s"]["s"], "text": t["s"]["text"], "start": round(p0, 3), "end": round(p0 + len(t["y"]) / SR, 3)})
    report.append({"s": t["s"]["s"], "seed": t["s"]["seed"], "gain_db": t["gain_db"], "inner_cuts": t["inner_cuts"], "gap_after": t.get("gap_after")})
assert [w[0] for w in all_words] == open(script).read().split(), "token mismatch vs script"
json.dump(all_words, open(os.path.join(out, "words.json"), "w"))
json.dump(sent_times, open(os.path.join(out, "sentence_times.json"), "w"), indent=1)
span = all_words[-1][2] - all_words[0][1]
summary = {"duration_s": round(total, 2), "speech_span_s": round(span, 2), "words": len(all_words), "wpm_overall": round(len(all_words) / span * 60, 1),
           "room_tone_dbfs": round(floor, 1), "takes": report}
json.dump(summary, open(os.path.join(out, "assemble_report.json"), "w"), indent=1)
print({k: summary[k] for k in ("duration_s", "speech_span_s", "words", "wpm_overall", "room_tone_dbfs")})
