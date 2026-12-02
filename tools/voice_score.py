"""Score sentence candidates and pick the best per sentence.

usage: uv run --python 3.11 --with resemblyzer --with "numpy<2" --with "setuptools<70" --with librosa --with num2words --with scipy \
         python tools/voice_score.py OUT_DIR REF.wav [ASR_JSON]
reads OUT_DIR/sentences.json, OUT_DIR/cands/*.wav, ASR_JSON (default OUT_DIR/asr.json from tools/asr_batch.py)
writes OUT_DIR/scores.json (every candidate) and OUT_DIR/selection.json (best per sentence + why)

Checks per candidate (hard = must pass to count as "clean"):
  wer       word error rate vs the spoken text after normalisation (numbers as words, punctuation off)   hard: 0
  gap       silence > 300 ms inside the sentence (energy, -40 dB under the clip's speech level)            hard: none
  syll      a word stretched (> 0.42 s per syllable) or swallowed (< 0.05 s per syllable, >= 2 syllables)  hard: none
  pitch     clip median F0 more than 2.5 semitones off the reference, or > 6 % voiced frames 7+ ST off the clip median
  loud      speech RMS more than 4 dB off the median of all candidates, or a 50 ms spike 14 dB over the clip median
  emb       resemblyzer cosine to the reference take                                                     hard: >= 0.88 (clips >= 1.2 s)
Ranking: clean first, then embedding, then fewer soft flags, then pace (syllables/s closest to 4.0).
"""
import sys, os, re, json, glob
import numpy as np, librosa
from num2words import num2words
from resemblyzer import VoiceEncoder, preprocess_wav

out, ref = sys.argv[1:3]
asr = json.load(open(sys.argv[3] if len(sys.argv) > 3 else os.path.join(out, "asr.json")))
S = json.load(open(os.path.join(out, "sentences.json")))
GAP_MAX = 0.60 if os.environ.get("FLOW") else 0.30   # paragraphs (FLOW=1): natural pauses between sentences are fine

def syl(w):
    w = re.sub(r"[^a-z]", "", w.lower())
    n = len(re.findall(r"[aeiouy]+", w))
    if w.endswith("e") and not w.endswith(("le", "ee")) and n > 1: n -= 1
    return max(n, 1)

def clean(t): return re.sub(r"[^a-z0-9' ]", " ", t.lower().replace("-", " ")).split()

def variants(tok):
    """normalised word sequences a whisper token may stand for"""
    t = tok.lower().strip(".,?!;:\"")
    dollars = t.startswith("$"); t = t.lstrip("$").replace(",", "")
    m = re.fullmatch(r"(\d+)(\D*)", t)
    if not m:
        raw = tok.strip(".,?!;:\"")
        if raw.isupper() and 2 <= len(raw) <= 4: return [clean(tok), list(raw.lower())]   # NFL -> n f l
        return [clean(tok)]
    n = int(m.group(1)); rest = clean(m.group(2))
    vs = [clean(num2words(n).replace(" and ", " "))]
    if 1100 <= n <= 9999 and n % 100 == 0: vs.append(clean(num2words(n, to="year")))
    return [v + rest + (["dollars"] if dollars else []) for v in vs]

def align_norm(words, expected):
    """greedy: pick the variant of each whisper token that matches the expected sequence at the pointer"""
    seq, owner, ptr, picks = [], [], 0, []
    for wi, w in enumerate(words):
        vs = variants(w["word"]); pick = vs[0]
        for v in vs:
            if expected[ptr:ptr + len(v)] == v: pick = v; break
        if pick and pick[-1] == "dollars" and wi + 1 < len(words) and clean(words[wi + 1]["word"]) == ["dollars"]: pick = pick[:-1]  # "$3,000 dollars"
        seq += pick; owner += [wi] * len(pick); ptr += len(pick); picks.append(pick)
    return seq, owner, picks

def merge_numbers(words):
    """whisper splits "$3,000." into "$3" + ",000." - glue number pieces back together (times: union)"""
    out = []
    for w in words:
        if out and re.match(r"^[,.]\d", w["word"]) and re.search(r"\d$", out[-1]["word"]):
            out[-1] = dict(out[-1], word=out[-1]["word"] + w["word"], end=w["end"])
        else: out.append(dict(w))
    return out

def wer(a, b):
    d = np.arange(len(b) + 1)
    for i, x in enumerate(a, 1):
        prev, d[0] = d.copy(), i
        for j, y in enumerate(b, 1): d[j] = min(prev[j] + 1, d[j - 1] + 1, prev[j - 1] + (x != y))
    return d[-1] / max(1, len(a))

enc = VoiceEncoder("cpu"); E_ref = enc.embed_utterance(preprocess_wav(ref))
y_ref, _ = librosa.load(ref, sr=24000); f_ref, v_ref, _ = librosa.pyin(y_ref, fmin=60, fmax=300, sr=24000, frame_length=1024, hop_length=240)
F_REF = np.nanmedian(f_ref[v_ref])

rows = []
for s in S:
    exp = clean(s["spoken"])
    for p in sorted(glob.glob(os.path.join(out, "cands", f"s{s['i']:02d}_k*.wav"))):
        a = asr.get(p) or asr.get(os.path.abspath(p))
        if not a: continue
        y, sr = librosa.load(p, sr=24000); dur = len(y) / sr
        hop = 240; rms = librosa.feature.rms(y=y, frame_length=960, hop_length=hop)[0]
        db = 20 * np.log10(rms + 1e-9); speech_db = np.percentile(db, 90)
        act = np.where(db > speech_db - 40)[0]
        t0, t1 = (act[0] * hop / sr, act[-1] * hop / sr) if len(act) else (0, dur)
        # silences inside the speech span
        sil = db < speech_db - 40; gaps = []; run = None
        for k, v in enumerate(sil):
            tk = k * hop / sr
            if v and run is None: run = tk
            if not v and run is not None:
                if run > t0 and tk < t1 and tk - run > GAP_MAX: gaps.append(round(tk - run, 2))
                run = None
        seq, owner, picks = align_norm(merge_numbers(a["words"]), exp); w_ = wer(exp, seq)
        syl_flags = []
        for wi, w in enumerate(merge_numbers(a["words"])):
            st_, en_ = max(w["start"], t0), min(w["end"], t1)          # first/last word: clamp to the real voice onset/offset
            d_, n_ = en_ - st_, max(1, sum(syl(x) for x in picks[wi]))
            if w["word"].endswith((".", "?", "!", ",")): continue      # phrase-final lengthening is natural
            if (n_ == 1 and d_ > 0.62) or (n_ >= 2 and d_ / n_ > 0.42): syl_flags.append(f"stretched '{w['word']}' {d_:.2f}s")
            if n_ >= 2 and d_ / n_ < 0.05: syl_flags.append(f"swallowed '{w['word']}' {d_:.2f}s")
        f0, vf, _ = librosa.pyin(y, fmin=60, fmax=300, sr=sr, frame_length=1024, hop_length=hop)
        f = f0[vf & ~np.isnan(f0)]
        if len(f) > 5:
            med = np.median(f); st_off = 12 * np.log2(med / F_REF); wild = np.mean(np.abs(12 * np.log2(f / med)) > 7)
        else: st_off, wild = 0.0, 0.0
        spk = db[act] if len(act) else db
        win = int(0.05 * sr / hop) or 1
        r50 = np.convolve(rms[act] if len(act) else rms, np.ones(win) / win, mode="valid")
        spike = 20 * np.log10(r50.max() + 1e-9) - 20 * np.log10(np.median(r50) + 1e-9) if len(r50) else 0
        emb = float(enc.embed_utterance(preprocess_wav(p)) @ E_ref) if dur >= 0.6 else None
        nsyl = sum(syl(x) for x in exp)
        rows.append({"s": s["i"], "file": p, "seed": int(re.search(r"_k(\d+)", p).group(1)), "dur": round(dur, 2),
                     "asr": a["text"], "wer": round(float(w_), 3), "gaps": gaps, "syll": syl_flags,
                     "pitch_st": round(float(st_off), 2), "pitch_wild": round(float(wild), 3), "speech_db": round(float(np.median(spk)), 1),
                     "spike_db": round(float(spike), 1), "emb": None if emb is None else round(emb, 3),
                     "sps": round(nsyl / max(0.3, t1 - t0), 2)})
    print(f"s{s['i']:02d} scored", flush=True)

med_db = np.median([r["speech_db"] for r in rows]); med_st = np.median([r["pitch_st"] for r in rows])
for r in rows:
    r["loud_off"] = round(r["speech_db"] - med_db, 1)
    r["flags"] = []
    if r["wer"] > 0: r["flags"].append(f"WER {r['wer']:.2f}")
    if r["gaps"]: r["flags"].append(f"gap {max(r['gaps'])}s")
    r["flags"] += r["syll"]
    r["soft"] = []
    dst = r["pitch_st"] - med_st
    if abs(dst) > 3.0 or r["pitch_wild"] > 0.20: r["flags"].append(f"pitch {dst:+.1f}st vs median / {r['pitch_wild']:.0%} wild")
    elif abs(dst) > 2.0: r["soft"].append(f"pitch {dst:+.1f}st")
    if abs(r["loud_off"]) > 5 or r["spike_db"] > 16: r["flags"].append(f"loud {r['loud_off']:+.1f}dB spike {r['spike_db']}")
    if r["emb"] is not None and r["emb"] < 0.88:
        (r["flags"] if r["dur"] >= 2.0 else r["soft"]).append(f"emb {r['emb']:.2f}" + ("" if r["dur"] >= 2.0 else " (short clip)"))
    r["clean"] = not r["flags"]
json.dump(rows, open(os.path.join(out, "scores.json"), "w"), indent=1)

sel = []
for s in S:
    cs = [r for r in rows if r["s"] == s["i"]]
    # clean first; among clean takes: embedding >= 0.88 bucket, then fewer soft flags, then the brisker take (episode length)
    cs.sort(key=lambda r: (not r["clean"], r["wer"], len(r["gaps"]), len(r["flags"]), not ((r["emb"] or 0) >= 0.88), len(r["soft"]), -r["sps"], -(r["emb"] or 0)))
    b = cs[0]
    sel.append({"s": s["i"], "text": s["text"], "spoken": s["spoken"], "file": b["file"], "seed": b["seed"], "clean": b["clean"],
                "flags": b["flags"], "soft": b["soft"], "emb": b["emb"], "wer": b["wer"], "n_clean": sum(r["clean"] for r in cs), "n": len(cs)})
json.dump(sel, open(os.path.join(out, "selection.json"), "w"), indent=1)
print("clean sentences:", sum(x["clean"] for x in sel), "of", len(sel))
for x in sel:
    if not x["clean"]: print(f"  s{x['s']:02d} NOT clean ({x['n_clean']}/{x['n']} clean cands): {x['text']} -> {x['flags']}")
