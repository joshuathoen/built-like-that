"""Sentence-wise (or with FLOW=1 paragraph-wise, STYLEGUIDE §11) narration candidates with a VoiceStudio profile (tools/vs_voice.py).

usage: python3 tools/vs_sentences.py PROFILE episodes/<slug>/script.txt OUT_DIR [n_candidates=5]
writes OUT_DIR/sentences.json (index, line, original text, spoken text) and OUT_DIR/cands/sNN_kSEED.wav

Spoken-text helpers (only what the TTS reads; captions keep the original script):
abbreviations spelled out ("NFL" -> "N F L"), hyphenated number compounds split ("Forty-foot" -> "Forty foot").
Seeds: profile seed (606) + 1000*k, so candidate 0 is always the profile's own seed.
"""
import sys, os, re, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vs_voice as V

SPOKEN = [(r"\bNFL\b", "N F L"), (r"\bForty-foot\b", "Forty foot")]

FLOW = bool(os.environ.get("FLOW"))   # STYLEGUIDE §11: one unit = one paragraph (script line, 3-5 sentences)

def sentences(script):
    out = []
    for li, line in enumerate(l.strip() for l in open(script) if l.strip()):
        for s in ([line] if FLOW else re.findall(r"[^.?!]+[.?!]", line)):
            s = s.strip(); sp = s
            for a, b in SPOKEN: sp = re.sub(a, b, sp)
            out.append({"i": len(out), "line": li, "text": s, "spoken": sp})
    return out

if __name__ == "__main__":
    prof, script, out = sys.argv[1:4]
    n = int(sys.argv[4]) if len(sys.argv) > 4 else 5
    os.makedirs(os.path.join(out, "cands"), exist_ok=True)
    S = sentences(script); json.dump(S, open(os.path.join(out, "sentences.json"), "w"), indent=1)
    recipe = V.profile(prof)["recipe"]
    only = {int(x) for x in os.environ.get("ONLY", "").split(",") if x}
    k0 = int(os.environ.get("K0", "0"))   # extra rounds: K0=5 -> seeds 606+5000 ...
    for s in S:
        if only and s["i"] not in only: continue
        for k in range(k0, k0 + n):
            seed = recipe["seed"] + 1000 * k
            p = os.path.join(out, "cands", f"s{s['i']:02d}_k{seed}.wav")
            if os.path.exists(p): continue
            wav, h = V.tts(s["spoken"], recipe=dict(recipe, seed=seed))
            open(p, "wb").write(wav)
        print(f"s{s['i']:02d} done: {s['spoken']}", flush=True)
