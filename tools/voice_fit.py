"""Fit a TTS take to STYLEGUIDE §9: cap every pause at MAX_PAUSE. NO time-stretching (tempo stays as generated).
Timestamps (ElevenLabs alignment) are remapped so captions stay frame-accurate.
usage: uv run --with numpy python tools/voice_fit.py IN.mp3 IN.alignment.json OUT_BASENAME [max_pause=0.20]
writes OUT.wav (48 kHz mono) and OUT.alignment.json"""
import sys, json, subprocess, re
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from projcfg import FFMPEG  # ffmpeg path from config.local.json
import numpy as np
SR = 48000
src, alj, out = sys.argv[1:4]
cap = float(sys.argv[4]) if len(sys.argv) > 4 else 0.20

pcm = subprocess.run([FFMPEG, "-v", "error", "-i", src, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
x = np.frombuffer(pcm, np.float32).copy()
sd = subprocess.run([FFMPEG, "-hide_banner", "-i", src, "-af", f"silencedetect=n=-38dB:d={cap}", "-f", "null", "-"], capture_output=True, text=True).stderr
starts = [float(v) for v in re.findall(r"silence_start: ([\d.]+)", sd)]
ends = [float(v) for v in re.findall(r"silence_end: ([\d.]+)", sd)]
dur = len(x) / SR
# leading silence trimmed to 0.05 s, trailing to 0.25 s, inner pauses to `cap`
cuts = []  # (cut_from, cut_to) in source seconds
for s, e in zip(starts, ends + [dur] * (len(starts) - len(ends))):
    if s <= 0.01: keep_l, keep_r = 0, 0.05
    elif e >= dur - 0.01: keep_l, keep_r = 0.10, 0
    else: keep_l = keep_r = cap / 2
    a, b = s + keep_l, e - keep_r
    if b - a > 0.005: cuts.append((a, b))
segs, t0 = [], 0.0
for a, b in cuts: segs.append((t0, a)); t0 = b
segs.append((t0, dur))
fade = int(0.008 * SR); pieces = []
for a, b in segs:
    p = x[int(a * SR):int(b * SR)].copy()
    if len(p) > 2 * fade:
        p[:fade] *= np.linspace(0, 1, fade); p[-fade:] *= np.linspace(1, 0, fade)
    pieces.append(p)
y = np.concatenate(pieces)

def remap(t):  # source time -> time after pause removal
    removed = sum(min(max(t - a, 0), b - a) for a, b in cuts)
    return t - removed

al = json.load(open(alj)); chars = al["characters"]
S = [remap(t) for t in al["character_start_times_seconds"]]
E = [remap(t) for t in al["character_end_times_seconds"]]
nwords = len("".join(chars).split())
first = next(S[i] for i, c in enumerate(chars) if not c.isspace())
speech = E[-1] - first
factor = 1.0                                         # no time-stretching (STYLEGUIDE §9)
tmp = out + ".tmp.f32"
y.astype(np.float32).tofile(tmp)
subprocess.run([FFMPEG, "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", tmp,
                "-ar", str(SR), "-c:a", "pcm_s24le", out + ".wav"], check=True)
import os; os.remove(tmp)
al2 = {"characters": chars,
       "character_start_times_seconds": [round(t / factor, 4) for t in S],
       "character_end_times_seconds": [round(t / factor, 4) for t in E]}
json.dump(al2, open(out + ".alignment.json", "w"))
print(f"{out}: pauses cut {len(cuts)}, atempo {factor:.3f}, {nwords} words, "
      f"{nwords / (speech / factor) * 60:.0f} wpm, length {len(y) / SR / factor:.2f}s")
