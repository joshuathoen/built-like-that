"""Measure narrator takes: tempo, pauses, pitch.
usage: uv run --with librosa --with numpy python tools/voice_metrics.py A.wav [B.wav ...]   (expects A.words.json next to each wav)
prints a markdown table.
- wpm: words / (last word end - first word start) * 60
- syl/s: syllables (vowel-group heuristic) per second of speech span
- pauses: silent gaps inside the speech span (energy < -38 dBFS for >= 120 ms): count, mean, max, total
- WPM after cap: speech span with every pause > 250 ms cut to 250 ms (what voice_fit.py 0.25 would leave)
- sentence gaps: gap between the last word of a sentence and the next word (from word timings)
- F0: pYIN over voiced frames; median Hz, spread = std in semitones, range = p10..p90 in semitones
"""
import sys, json, re
import numpy as np, librosa

def syl(w):
    w = re.sub(r"[^a-z]", "", w.lower())
    n = len(re.findall(r"[aeiouy]+", w))
    if w.endswith("e") and not w.endswith(("le", "ee")) and n > 1: n -= 1
    return max(n, 1)

rows = []
for path in sys.argv[1:]:
    words = json.load(open(re.sub(r"\.wav$", "", path) + ".words.json"))
    y, sr = librosa.load(path, sr=24000, mono=True)
    t0, t1 = words[0]["start"], words[-1]["end"]
    span = t1 - t0
    n = len(words)
    wpm = n / span * 60
    sps = sum(syl(w["word"]) for w in words) / span
    # pauses from energy
    hop = 240
    rms = librosa.feature.rms(y=y, frame_length=960, hop_length=hop)[0]
    db = 20 * np.log10(rms / (np.abs(y).max() + 1e-9) + 1e-9)
    sil = db < -38
    times = np.arange(len(db)) * hop / sr
    gaps, run = [], None
    for t, s in zip(times, sil):
        if s and run is None: run = t
        if not s and run is not None:
            if t - run >= 0.12 and run > t0 and t < t1: gaps.append(t - run)
            run = None
    sent = [words[i + 1]["start"] - w["end"] for i, w in enumerate(words[:-1]) if w["word"].endswith((".", "?", "!"))]
    f0, vf, _ = librosa.pyin(y, fmin=60, fmax=400, sr=sr, frame_length=1024, hop_length=hop)
    f = f0[vf & ~np.isnan(f0)]
    st = 12 * np.log2(f / np.median(f))
    rows.append(dict(take=path.split("/")[-1].replace(".wav", ""), dur=len(y) / sr, n=n, wpm=wpm, sps=sps,
                     np=len(gaps), pm=np.mean(gaps) if gaps else 0, px=max(gaps) if gaps else 0, pt=sum(gaps),
                     sg=" / ".join(f"{g:.2f}" for g in sent), f0=np.median(f), sd=np.std(st),
                     rg=np.percentile(st, 90) - np.percentile(st, 10),
                     wc=n / (span - sum(max(g - 0.25, 0) for g in gaps)) * 60))

print("| Take | Länge s | Wörter | WPM | WPM nach Kappung 250 ms | Silben/s | Pausen (n) | Pause Ø / max s | Pausen gesamt s | Satzpausen s | F0 Median Hz | F0 Streuung HT | F0 Spanne p10-p90 HT |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for r in rows:
    print(f"| {r['take']} | {r['dur']:.2f} | {r['n']} | {r['wpm']:.0f} | {r['wc']:.0f} | {r['sps']:.2f} | {r['np']} | {r['pm']:.2f} / {r['px']:.2f} | {r['pt']:.2f} | {r['sg']} | {r['f0']:.0f} | {r['sd']:.2f} | {r['rg']:.1f} |")
