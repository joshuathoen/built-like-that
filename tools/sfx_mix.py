"""Sound effects for the lawn episode: only for visible actions, placed on the word timings, 9-13 dB under the voice.

usage: uv run --with numpy --with scipy python tools/sfx_mix.py episodes/lawn/words.json NARRATION.wav OUT_DIR
writes OUT_DIR/sfx.wav (48 kHz stereo), OUT_DIR/mix.wav (voice + sfx, not yet mastered), OUT_DIR/sfx_cues.json

Sources: assets/sfx/src/* (Wikimedia Commons, CC0 / public domain, see assets/sfx/src/SOURCES.json and assets/LICENSES.md)
plus effects synthesised here (water jet, pump, whoosh, low impact): self-made, no third-party rights.
Level rule (STYLEGUIDE): the loudest 400 ms of each effect sits SFX_UNDER-1 dB (default 10) or more under the voice around it;
after the last word, crowd and drums may rise to voice - TAIL_UNDER dB (default 4). No music under the voice.
"""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from projcfg import FFMPEG  # ffmpeg path from config.local.json
import numpy as np
from scipy import signal

SR = 48000
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets", "sfx", "src")
SFX_UNDER = float(os.environ.get("SFX_UNDER", "11")); TAIL_UNDER = float(os.environ.get("TAIL_UNDER", "4"))
words_p, narr_p, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
Wd = json.load(open(words_p)); W = lambda i: Wd[i][1]
SPEECH_END = Wd[-1][2]; END = SPEECH_END + 1.6
rng = np.random.default_rng(7)

def load(name, t0=0.0, dur=None):
    a = [FFMPEG, "-v", "error", "-ss", str(t0)] + (["-t", str(dur)] if dur else []) + ["-i", os.path.join(SRC, name), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(a, capture_output=True, check=True).stdout, np.float32).copy()

def lufs(x):
    """integrated loudness (BS.1770 K-weighting, -70 LUFS absolute + -10 LU relative gate), mono"""
    b1, a1 = signal.iirfilter(2, 1500, btype="highshelf", ftype="butter", fs=SR) if False else ([1.53512485958697, -2.69169618940638, 1.19839281085285], [1.0, -1.69065929318241, 0.73248077421585])
    b2, a2 = [1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621]
    y = signal.lfilter(b2, a2, signal.lfilter(b1, a1, x))
    blk, hop = int(0.4 * SR), int(0.1 * SR)
    if len(y) < blk: y = np.pad(y, (0, blk - len(y)))
    ms = np.array([np.mean(y[i:i + blk] ** 2) for i in range(0, len(y) - blk + 1, hop)])
    L = -0.691 + 10 * np.log10(ms + 1e-12)
    g = ms[L > -70]
    if not len(g): return -70.0
    rel = -0.691 + 10 * np.log10(g.mean()) - 10
    g2 = ms[(L > -70) & (L > rel)]
    return float(-0.691 + 10 * np.log10(g2.mean()))

def fade(x, fi=0.01, fo=0.05):
    x = x.copy(); n1, n2 = int(fi * SR), int(fo * SR)
    if n1: x[:n1] *= np.linspace(0, 1, n1)
    if n2: x[-n2:] *= np.linspace(1, 0, n2)
    return x

def bp(x, lo, hi, order=4):
    return signal.sosfilt(signal.butter(order, [lo, hi], btype="band", fs=SR, output="sos"), x)

# ---------- synthesised effects ----------
def water_jet(dur):
    n = int(dur * SR); w = rng.standard_normal(n)
    hiss = bp(w, 900, 7000) * (0.75 + 0.25 * np.sin(2 * np.pi * 7.3 * np.arange(n) / SR + rng.uniform(0, 6)))
    splash = bp(rng.standard_normal(n), 250, 1800) * (0.5 + 0.5 * np.abs(signal.sosfilt(signal.butter(2, 6, fs=SR, output="sos"), rng.standard_normal(n))) * 8)
    t = np.arange(n) / SR
    pump = 0.6 * np.sin(2 * np.pi * 58 * t) + 0.3 * np.sin(2 * np.pi * 116 * t) + 0.15 * bp(rng.standard_normal(n), 60, 300)
    return fade(hiss + 0.6 * splash + 0.5 * pump, 0.15, 0.4)

def whoosh(dur=0.9):
    n = int(dur * SR); w = rng.standard_normal(n); out_ = np.zeros(n); seg = 1024
    for i in range(0, n, seg):
        f = 300 * (12 ** (i / n)); out_[i:i + seg] = bp(w[i:i + seg + 512], f, f * 2.2, 2)[:len(out_[i:i + seg])]
    env = np.sin(np.pi * np.arange(n) / n) ** 1.5
    return out_ * env

def boom(dur=1.4):
    n = int(dur * SR); t = np.arange(n) / SR
    f = 75 * np.exp(-t * 1.2) + 35
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 3.5)
    crunch = bp(rng.standard_normal(n), 400, 5000) * np.exp(-t * 9)
    return body + 0.5 * crunch

# ---------- cue list: (name, start_s, clip, tail_allowed) ----------
cues = []
def cue(name, t, x, tail=False, gain_db=0.0):
    cues.append((name, t, x, tail, gain_db))

T_LAND = W(27) + 0.75
saw = load("Chainsaw_10.ogg", 2.0, 2.0); saw = fade(np.tile(fade(saw, 0.08, 0.08), 3)[:int((T_LAND - 0.25 - W(21)) * SR)], 0.05, 0.25)
cue("chainsaw", W(21) + 0.05, saw)
crack = fade(load("Snapping_twig.ogg", 0.0, 1.2), 0.005, 0.2)
cue("tree_crack", W(27) + 0.05, crack, gain_db=-2)
cue("tree_impact", T_LAND - 0.02, fade(boom(1.4) * 0.8 + np.pad(load("Dull_thud.ogg"), (0, int(1.4 * SR)))[:int(1.4 * SR)] * 2.0, 0.002, 0.4), gain_db=2)
cue("splinters", T_LAND + 0.08, fade(load("Bones_breaking_wood_fire_ice_crackling.ogg", 2.0, 1.2), 0.01, 0.3), gain_db=-2)
cue("siren", W(62) + 0.1, fade(load("Siren.ogg", 0.0, 1.6), 0.05, 0.5), gain_db=-1)
cue("water_jet", W(69), water_jet(W(81) - W(69)))
cue("mulch_whoosh", W(74) - 0.05, whoosh(1.0), gain_db=1)
mow = load("Lawnmover_diesel.ogg", 20.0, W(91) - (W(88) - 0.3) + 0.2)
k = np.linspace(1.0, 0.35, int(1.1 * SR))                     # dying: engine slows (resampled tail) and fades
tail_ = mow[-int(0.7 * SR):]; idx = np.cumsum(k * len(tail_) / len(k) / k.mean()); idx = idx[idx < len(tail_) - 1]
dying = np.interp(idx, np.arange(len(tail_)), tail_) * np.linspace(1, 0, len(idx))
cue("mower_dies", W(88) - 0.3, fade(np.concatenate([mow[:-int(0.7 * SR)], dying]), 0.1, 0.05), gain_db=-2)
eng = load("Detroit62.ogg", 0.5, 8.5); dur_c = W(127) - W(94)
cue("combine_engine", W(94), fade(np.tile(fade(eng, 0.3, 0.3), int(dur_c / 8.0) + 2)[:int(dur_c * SR)], 0.6, 0.8), gain_db=0)
T_HIT = W(109) + 0.15
cue("fence_break", T_HIT, fade(np.concatenate([load("Snapping_twig.ogg", 0.0, 0.8), load("Splinter_of_wood_falls_on_ground.ogg")]), 0.005, 0.2), gain_db=0)
ring = load("Telephone.ogg", 0.5, 1.6)
cue("phone_ring_1", W(127) + 0.05, fade(ring, 0.01, 0.2)); cue("phone_ring_2", W(131) + 0.05, fade(ring, 0.01, 0.2))
V2 = len(Wd) == 275          # v2 script (December build-up); v1 had 197 words
I_ADM, I_FRI, I_BAND = (242, 249, 255) if V2 else (166, 171, 177)
ratchet = load("Tools_Ratchet.ogg", 1.0, 2.0)
cue("gas_meter", W(160) + 0.1, fade(np.tile(ratchet, 4)[:int(((W(165) + 0.5 if V2 else W(166)) - W(160) - 0.2) * SR)], 0.1, 0.3), gain_db=-2)
if V2:
    # --- December build-up: self-made effects where Commons had nothing usable (see LICENSES.md)
    def air_brake(d=1.1):
        n = int(d * SR); t = np.arange(n) / SR
        return bp(rng.standard_normal(n), 1800, 7000) * np.exp(-t * 3.2) * (t > 0.02) + 0.3 * bp(rng.standard_normal(n), 200, 900) * np.exp(-t * 6)
    def ice_slide(d):
        n = int(d * SR); w = rng.standard_normal(n); lfo = 0.6 + 0.4 * np.sin(2 * np.pi * 1.7 * np.arange(n) / SR)
        return fade(bp(w, 2500, 9000) * lfo * 0.7 + bp(w, 150, 600) * 0.4, 0.05, 0.4)
    def line_cart(d):
        n = int(d * SR); t = np.arange(n) / SR
        roll = bp(rng.standard_normal(n), 60, 400) * (0.7 + 0.3 * np.sin(2 * np.pi * 9 * t))
        spray = bp(rng.standard_normal(n), 3000, 10000) * 0.5
        return fade(roll + spray, 0.08, 0.3)
    def weld(d):
        n = int(d * SR); t = np.arange(n) / SR
        buzz = 0.35 * np.sign(np.sin(2 * np.pi * 100 * t)) * (0.5 + 0.5 * rng.random(n) ** 3)
        crackle = np.zeros(n); idx = rng.integers(0, n, int(d * 900)); crackle[idx] = rng.uniform(-1, 1, len(idx))
        crackle = bp(crackle, 1500, 9000) * 6
        return fade(bp(buzz, 80, 4000) + crackle, 0.02, 0.15)
    def knock(f=420):
        n = int(0.18 * SR); t = np.arange(n) / SR
        return (np.sin(2 * np.pi * f * t) * np.exp(-t * 38) + 0.6 * bp(rng.standard_normal(n), 800, 4000) * np.exp(-t * 90))
    kids = load("Douzen_kids_on_playground.ogg", 6.0, W(186) - W(178) + 0.6)
    cue("kids_play", W(178) - 0.1, fade(kids, 0.4, 0.6), gain_db=-1)
    eng_bus = load("Detroit62.ogg", 0.5, 4.0)
    cue("bus_engine", W(186), fade(eng_bus[:int((W(190) + 0.5 - W(186)) * SR)], 0.4, 0.3), gain_db=-2)
    cue("bus_air_brake", W(190) + 0.4, air_brake(1.1), gain_db=0)
    cue("ice_slide", W(193) + 0.05, ice_slide(W(197) - W(193) - 0.1), gain_db=-1)
    cue("line_cart", W(199) - 0.05, line_cart(W(202) - W(199)), gain_db=-2)
    spr = fade(load("Deodorant_spray_short.ogg", 0.05, 0.12), 0.005, 0.03)
    cue("line_sprays", W(202), np.concatenate([np.pad(spr, (0, max(0, int(0.13 * SR) - len(spr)))) for _ in range(9)]), gain_db=-3)
    cue("welding", W(210) - 0.05, weld(W(216) + 0.3 - W(210)), gain_db=-1)
    hammer = np.zeros(int(2.4 * SR))
    for k in range(10): seg = knock(380 + 40 * (k % 3)); hammer[int(k * 0.22 * SR):int(k * 0.22 * SR) + len(seg)] += seg
    cue("hammering", W(225) - 0.05, hammer, gain_db=-1)
    cue("gas_meter_2", W(235) + 0.1, fade(np.tile(ratchet, 4)[:int((W(241) + 0.4 - W(235) - 0.2) * SR)], 0.1, 0.3), gain_db=-2)
    cue("coins", W(247) + 0.1, fade(load("Cash_register.ogg", 0.0, 0.9), 0.005, 0.2), gain_db=-4)
cue("cash_register", W(I_ADM) + 0.35, fade(load("Cash_register.ogg"), 0.005, 0.2))
cheer = np.concatenate([load("Clapping_hurray.ogg"), load("Applause_i.ogg")])
cue("crowd_cheer", W(I_FRI), fade(np.tile(cheer, 2)[:int((END - W(I_FRI) + 0.2) * SR)], 0.4, 1.2), tail=True, gain_db=-1)
drums = load("The_United_States_Army_Old_Guard_Fife_and_Drum_Corps_-_05_-_Three_Little_Drummers_from_the_George_Washington_Show.ogg", 2.0, 30.0)
cue("band_drums_short", W(I_BAND) + 0.1, fade(drums[:int(1.6 * SR)], 0.02, 0.4), gain_db=-2)
cue("band_drums_end", SPEECH_END + 0.05, fade(drums[int(3 * SR):int(3 * SR + (END - SPEECH_END + 0.5) * SR)], 0.3, 0.8), tail=True)

# ---------- level + place ----------
v = np.frombuffer(subprocess.run([FFMPEG, "-v", "error", "-i", narr_p, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).copy()
Lv = lufs(v); n_total = int(END * SR) + SR
sfx = np.zeros((n_total, 2), np.float32); report = []
speech_mask = np.zeros(n_total, bool)
for w_ in Wd: speech_mask[int(w_[1] * SR):int(w_[2] * SR)] = True
pan = {"chainsaw": -0.2, "tree_impact": -0.3, "siren": 0.3, "water_jet": -0.1, "combine_engine": 0.0, "phone_ring_1": 0.35, "phone_ring_2": -0.35,
       "gas_meter": -0.2, "cash_register": -0.3}
def rms_db(a_): return 20 * np.log10(np.sqrt(np.mean(a_ ** 2)) + 1e-12)
def peak400_db(a_):
    n4 = int(0.4 * SR); h_ = int(0.1 * SR)
    if len(a_) <= n4: return rms_db(a_)
    return max(rms_db(a_[i:i + n4]) for i in range(0, len(a_) - n4 + 1, h_))
v_active = np.concatenate([v[int(w_[1] * SR):int(w_[2] * SR)] for w_ in Wd]); Vall = rms_db(v_active)
for name, t, x, tail, gdb in cues:
    # voice level around the cue (speech only); loudest 400 ms of the effect = voice - (SFX_UNDER - 1) + gain_db
    seg = [v[max(0, int(max(w_[1], t - 0.5) * SR)):int(min(w_[2], t + len(x) / SR + 0.5) * SR)] for w_ in Wd if w_[2] > t - 0.5 and w_[1] < t + len(x) / SR + 0.5]
    seg = np.concatenate(seg) if seg and sum(len(z) for z in seg) > 0.2 * SR else v_active
    Vwin = rms_db(seg); target = Vwin - (SFX_UNDER - 1) + min(gdb, 0)
    g = 10 ** ((target - peak400_db(x)) / 20); y = x * g
    i0 = int(t * SR); i1 = min(n_total, i0 + len(y)); y = y[:i1 - i0]
    if tail:  # after the last word the crowd / drums may rise to voice - TAIL_UNDER (2 s ramp)
        tt = (np.arange(i0, i1) / SR - SPEECH_END) / 1.5
        y = y * 10 ** ((SFX_UNDER - TAIL_UNDER) * np.clip(tt, 0, 1) / 20)
    p_ = pan.get(name, 0.0); l_, r_ = np.cos((p_ + 1) * np.pi / 4), np.sin((p_ + 1) * np.pi / 4)
    sfx[i0:i1, 0] += y * l_ * 1.414; sfx[i0:i1, 1] += y * r_ * 1.414
    report.append({"cue": name, "src_lufs": round(lufs(x), 1), "start_s": round(t, 2), "dur_s": round(len(y) / SR, 2), "peak400_vs_voice_db": round(float(target - Vwin), 1), "tail_rise": tail})
# ---------- ducking on the whole sfx bus while the narrator speaks ----------
# reference = voice RMS over 0.3 s windows, held over 0.6 s (so the short gaps between words keep the word level);
# wherever overlapping effects would come closer than DUCK_DB to that, the bus is pulled down (instant attack with 100 ms look-ahead, 300 ms release)
DUCK_DB = float(os.environ.get("DUCK_DB", "12")); hop = int(0.05 * SR); win = int(0.3 * SR)
vpad = np.zeros(n_total, np.float32); vpad[:min(len(v), n_total)] = v[:n_total]
smono = sfx.mean(1)
frames = range(0, n_total - win, hop)
venv = np.array([rms_db(vpad[i:i + win]) for i in frames]); senv = np.array([rms_db(smono[i:i + win]) for i in frames])
hold = int(0.6 / 0.05); vref = np.array([venv[max(0, k - hold // 2):k + hold // 2 + 1].max() for k in range(len(venv))])
tframe = np.array([(i + win / 2) / SR for i in frames])
gdb = np.where((tframe < SPEECH_END + 0.1) & (vref > -45), np.minimum(0, (vref - DUCK_DB) - senv), 0.0)
gdb = np.array([gdb[max(0, k - 1):k + 3].min() for k in range(len(gdb))])   # 100 ms look-ahead, 50 ms look-back
sm = np.zeros_like(gdb); a_rel = np.exp(-0.05 / 0.3)
for k in range(len(gdb)):   # instant attack, 300 ms release
    prev = sm[k - 1] if k else 0.0
    sm[k] = gdb[k] if gdb[k] < prev else a_rel * prev + (1 - a_rel) * gdb[k]
gain = 10 ** (np.interp(np.arange(n_total) / SR, tframe, sm) / 20)
sfx *= gain[:, None].astype(np.float32)
print(f"ducking: max {sm.min():.1f} dB, frames ducked >1 dB: {(sm < -1).sum()} of {len(sm)}")
json.dump({"voice_lufs": round(Lv, 2), "cues": report, "duck_max_db": round(float(sm.min()), 1)}, open(os.path.join(out, "sfx_cues.json"), "w"), indent=1)
def wr(path, a):
    tmp = path + ".f32"; a.astype(np.float32).tofile(tmp)
    subprocess.run([FFMPEG, "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", tmp, "-c:a", "pcm_s24le", path], check=True); os.remove(tmp)
wr(os.path.join(out, "sfx.wav"), sfx)
vv = np.zeros(n_total, np.float32); vv[:len(v)] = v[:n_total]
wr(os.path.join(out, "mix.wav"), sfx + np.stack([vv, vv], 1))
for r in report: print(r)
print("voice LUFS", round(Lv, 2))
