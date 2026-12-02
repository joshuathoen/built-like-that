"""Voice a whole episode with a VoiceStudio narrator profile (tools/vs_voice.py) and produce the timing files.

usage: python3 tools/vs_episode.py PROFILE_NAME episodes/<slug>/script.txt OUT_DIR [max_pause=0.25]

1. each script line (paragraph) is generated separately (same profile -> same voice), raw takes kept in OUT_DIR/lines/
2. lines are joined with a 0.12 s gap, then every pause > max_pause is cut to max_pause (STYLEGUIDE §9;
   no time-stretching, the generated tempo is untouched)
3. word timings: Whisper large-v3 Turbo (mlx_whisper, VoiceStudio runtime) on the final wav, aligned to the
   script tokens (script.split() is the truth: the animation keys off word indices W(i))
writes OUT_DIR/narration.wav (48 kHz mono 24 bit), OUT_DIR/words.json ([[word, start, end], ...]), OUT_DIR/report.json
"""
import sys, os, json, re, subprocess, difflib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from projcfg import FFMPEG  # ffmpeg path from config.local.json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vs_voice as V

SR = 48000
name, script, out = sys.argv[1:4]
cap = float(sys.argv[4]) if len(sys.argv) > 4 else 0.25
os.makedirs(os.path.join(out, "lines"), exist_ok=True)
lines = [l.strip() for l in open(script) if l.strip()]
recipe = V.profile(name)["recipe"]

def load(path):
    pcm = subprocess.run([FFMPEG, "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(pcm, np.float32).copy()

# 1) generate lines
pieces = []
for i, line in enumerate(lines):
    p = os.path.join(out, "lines", f"l{i:02d}.wav")
    if not os.path.exists(p):
        wav, h = V.tts(line, recipe=recipe); open(p, "wb").write(wav)
        print(f"line {i:02d}: {h.get('x-audio-duration')} s", flush=True)
    pieces.append(load(p))
gap = np.zeros(int(0.12 * SR), np.float32)
x = np.concatenate([np.concatenate([pc, gap]) for pc in pieces])

# 2) cap pauses (energy based, -38 dBFS, like voice_fit.py)
hop = int(0.005 * SR)
frames = len(x) // hop
rms = np.sqrt(np.mean(x[:frames * hop].reshape(frames, hop) ** 2, axis=1))
db = 20 * np.log10(rms / (np.abs(x).max() + 1e-9) + 1e-9)
sil = db < -38
runs, s0 = [], None
for k, v in enumerate(np.append(sil, False)):
    if v and s0 is None: s0 = k
    if not v and s0 is not None: runs.append((s0 * hop / SR, k * hop / SR)); s0 = None
dur = len(x) / SR; cuts = []
for a, b in runs:
    if a <= 0.01: keep_l, keep_r = 0, 0.05            # leading silence -> 50 ms
    elif b >= dur - 0.01: keep_l, keep_r = 0.25, 0     # trailing -> 250 ms
    else:
        if b - a <= cap: continue
        keep_l = keep_r = cap / 2
    if (b - keep_r) - (a + keep_l) > 0.005: cuts.append((a + keep_l, b - keep_r))
segs, t0 = [], 0.0
for a, b in cuts: segs.append((t0, a)); t0 = b
segs.append((t0, dur))
fade = int(0.008 * SR); outp = []
for a, b in segs:
    p_ = x[int(a * SR):int(b * SR)].copy()
    if len(p_) > 2 * fade: p_[:fade] *= np.linspace(0, 1, fade); p_[-fade:] *= np.linspace(1, 0, fade)
    outp.append(p_)
y = np.concatenate(outp)
y = y / (np.abs(y).max() + 1e-9) * 0.89
tmp = os.path.join(out, "narration.f32")
y.astype(np.float32).tofile(tmp)
wav_out = os.path.join(out, "narration.wav")
subprocess.run([FFMPEG, "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", tmp, "-c:a", "pcm_s24le", wav_out], check=True)
os.remove(tmp)

# 3) word timings on the final file, aligned to the script tokens
asr, asr_text = V.words(open(wav_out, "rb").read())
toks = open(script).read().split()
norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())
sm = difflib.SequenceMatcher(a=[norm(t) for t in toks], b=[norm(w["word"]) for w in asr], autojunk=False)
times = [None] * len(toks)
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag == "equal":
        for k in range(i2 - i1): times[i1 + k] = (asr[j1 + k]["start"], asr[j1 + k]["end"])
    elif j2 > j1:  # replaced / merged words: spread the ASR span evenly over the script tokens
        a, b = asr[j1]["start"], asr[j2 - 1]["end"]; n = i2 - i1
        for k in range(n): times[i1 + k] = (a + (b - a) * k / n, a + (b - a) * (k + 1) / n)
matched = sum(1 for t in times if t is not None)
for k in range(len(toks)):  # leftover (deleted) tokens: squeeze between neighbours
    if times[k] is None:
        prev = times[k - 1][1] if k and times[k - 1] else 0.0
        nxt = next((times[j][0] for j in range(k + 1, len(toks)) if times[j]), prev + 0.2)
        times[k] = (prev, max(prev + 0.05, min(nxt, prev + 0.25)))
# 4) second pass: gaps between words > cap that the energy gate kept (breaths, room tone) are cut to cap,
#    using the word timings; later words shift left by the removed time (pause shortening only, no stretch)
y48 = load(wav_out); removed = 0.0; keep = []; cur = 0
shift = [0.0] * len(times); cuts2 = 0
for k in range(len(times) - 1):
    a, b = times[k][1], times[k + 1][0]
    if b - a > cap + 0.02:
        c0, c1 = a + cap / 2, b - cap / 2
        keep.append(y48[cur:int(c0 * SR)]); cur = int(c1 * SR); removed += c1 - c0; cuts2 += 1
    shift[k + 1] = removed
keep.append(y48[cur:])
for i in range(len(keep) - 1):  # 8 ms crossfade-ish fades at each splice
    if len(keep[i]) > fade: keep[i][-fade:] *= np.linspace(1, 0, fade)
    if len(keep[i + 1]) > fade: keep[i + 1][:fade] *= np.linspace(0, 1, fade)
y = np.concatenate(keep)
y.astype(np.float32).tofile(tmp)
subprocess.run([FFMPEG, "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", tmp, "-c:a", "pcm_s24le", wav_out], check=True)
os.remove(tmp)
times = [(a - sh, b - sh) for (a, b), sh in zip(times, shift)]
words = [[t, round(a, 4), round(b, 4)] for t, (a, b) in zip(toks, times)]
json.dump(words, open(os.path.join(out, "words.json"), "w"))
cuts += [None] * cuts2

span = words[-1][2] - words[0][1]
gaps = [words[i + 1][1] - words[i][2] for i in range(len(words) - 1)]
rep = {"profile": name, "recipe": {k: v for k, v in recipe.items() if k != "note"}, "words": len(words),
       "asr_words": len(asr), "exact_matches": sum(b - a for tag, a, b, _, _ in sm.get_opcodes() if tag == "equal"),
       "duration_s": round(len(y) / SR, 2), "speech_span_s": round(span, 2), "wpm": round(len(words) / span * 60, 1),
       "pauses_cut": len(cuts), "max_word_gap_s": round(max(gaps), 3),
       "asr_diff": [(tag, " ".join(toks[i1:i2]), " ".join(w["word"] for w in asr[j1:j2])) for tag, i1, i2, j1, j2 in sm.get_opcodes() if tag != "equal"]}
json.dump(rep, open(os.path.join(out, "report.json"), "w"), indent=1)
print(json.dumps({k: rep[k] for k in ("words", "exact_matches", "duration_s", "wpm", "pauses_cut", "max_word_gap_s")}))
for d in rep["asr_diff"]: print("  diff:", d)
