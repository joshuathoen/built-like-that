"""Pick one take per paragraph from voice_score.py output, with a tempo target (STYLEGUIDE §11, deer episode 10.11.2026).
usage: python3 tools/voice_pick.py OUT_DIR [target_wpm=175]
reads OUT_DIR/scores.json, asr.json, sentences.json; keeps voice_score's own pick as selection_voicescore.json and
writes OUT_DIR/selection.json (format of voice_score.py, + wpm and the rule used).
Rule: clean candidates (WER 0, no hard flags, embedding >= 0.88) first; among them tempo closest to the target in
5-wpm bins, then higher embedding. If no candidate is clean: WER 0 and highest embedding."""
import sys, json, os, shutil
out = sys.argv[1]; TARGET = float(sys.argv[2]) if len(sys.argv) > 2 else 175.0
sc = json.load(open(f"{out}/scores.json")); asr = json.load(open(f"{out}/asr.json")); S = json.load(open(f"{out}/sentences.json"))
if os.path.exists(f"{out}/selection.json"): shutil.copy(f"{out}/selection.json", f"{out}/selection_voicescore.json")
by = {}
for c in sc:
    w = asr[c["file"]]["words"]; n = len(S[c["s"]]["text"].split())
    span = (w[-1]["end"] - w[0]["start"]) if w else c["dur"]
    c["wpm"] = round(n / span * 60, 1); by.setdefault(c["s"], []).append(c)
sel = []
for i, s in enumerate(S):
    cs = by[i]; clean = [c for c in cs if c["clean"]]
    if clean: best = min(clean, key=lambda c: (abs(c["wpm"] - TARGET) // 5, -c["emb"])); rule = f"clean+emb, |wpm-{TARGET:.0f}| in 5-wpm bins, then emb"
    else:
        pool = [c for c in cs if c["wer"] == 0] or cs; best = max(pool, key=lambda c: c["emb"]); rule = "no clean candidate: WER 0, highest embedding"
    sel.append({"s": i, "text": s["text"], "spoken": s["spoken"], "file": best["file"], "seed": best["seed"], "clean": best["clean"],
                "flags": best["flags"], "soft": best["soft"], "emb": best["emb"], "wer": best["wer"], "wpm": best["wpm"],
                "n_clean": len(clean), "n": len(cs), "rule": rule,
                "cands": sorted([(c["seed"], c["wpm"], c["emb"], c["clean"]) for c in cs])})
    print(f"s{i}: {len(clean)}/{len(cs)} clean, pick seed {best['seed']} {best['wpm']} wpm emb {best['emb']}  "
          f"(fastest..slowest clean: {min((c['wpm'] for c in clean), default=None)}..{max((c['wpm'] for c in clean), default=None)})")
json.dump(sel, open(f"{out}/selection.json", "w"), indent=1)
