"""ElevenLabs paid-tier narration, paragraph by paragraph with up to 3 variants (STYLEGUIDE §9, from 29.11.2026).

usage:
  python3 tools/el_paid.py gen    episodes/<slug>/script.txt OUT_DIR        # TTS variants + list.txt
  "<VoiceStudio venv python>" -I tools/asr_batch.py OUT_DIR/list.txt OUT_DIR/asr.json   # Whisper large-v3 Turbo
  python3 tools/el_paid.py select episodes/<slug>/script.txt OUT_DIR        # score -> OUT_DIR/selection.json
  FLOW=1 uv run --with numpy --with scipy --with num2words python tools/voice_assemble.py OUT_DIR episodes/<slug>/script.txt

Voice Chris (iP95p4xoKVk53GoZ742B), eleven_multilingual_v2, /with-timestamps, previous_text + next_text,
stability 0.5, similarity 0.75, style 0, speaker boost on. speed >= 0.9 (SPEEDS below, calibrated on the
11.11.2026 test read to land near 178 wpm per paragraph); SPEED_OVERRIDE "7:0.85" etc. pins a paragraph.
Variants = seeds 606, 1606, 2606 at the same speed. No time-stretching.
Selection: 1) Whisper word error rate 0 (else fewest errors), 2) natural flow: no pause > 450 ms inside the
paragraph, no run-on sentence joins (< 60 ms at a full stop), Whisper confidence, not rushed (> 195 wpm) or dragging
(< 165 wpm); otherwise tempo is only a weak tiebreak (overall target 170-190 wpm, short punchlines may be faster).
"""
import sys, os, json, base64, re, subprocess, urllib.request, urllib.error
import numpy as np

mode, script, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY = next(l.split("=", 1)[1].strip().strip('"').strip("'") for l in open(os.path.join(ROOT, ".env")) if l.startswith("ELEVENLABS_API_KEY="))
VOICE, MODEL = "iP95p4xoKVk53GoZ742B", "eleven_multilingual_v2"
SEEDS = [int(x) for x in os.environ.get("SEEDS", "606,1606,2606").split(",")]  # SEEDS=606 for a single test read
L = [l.strip() for l in open(script) if l.strip()]
# paragraph (1-based) -> speed. Default 0.9; deer calibration from output/voice/deer/el_free/report.json (t1 takes)
SPEEDS = {i + 1: 0.9 for i in range(len(L))}
if os.environ.get("SPEEDS_JSON"): SPEEDS.update({int(k): float(v) for k, v in json.loads(os.environ["SPEEDS_JSON"]).items()})
for kv in filter(None, os.environ.get("SPEED_OVERRIDE", "").split(",")):
    k, v = kv.split(":"); SPEEDS[int(k)] = float(v)

def tts(i, seed):
    mp3, js = f"{out}/p{i + 1:02d}_s{seed}.mp3", f"{out}/p{i + 1:02d}_s{seed}.json"
    if os.path.exists(mp3): return mp3, 0
    body = {"text": L[i], "model_id": MODEL, "seed": seed,
            "voice_settings": {"stability": 0.5, "similarity_boost": 0.75, "style": 0.0, "use_speaker_boost": True, "speed": SPEEDS[i + 1]}}
    if i > 0: body["previous_text"] = L[i - 1]
    if i + 1 < len(L): body["next_text"] = L[i + 1]
    req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE}/with-timestamps?output_format=mp3_44100_128",
                                 data=json.dumps(body).encode(), headers={"xi-api-key": KEY, "Content-Type": "application/json"})
    try: r = json.load(urllib.request.urlopen(req, timeout=180))
    except urllib.error.HTTPError as e: sys.exit(f"ELEVENLABS HTTP {e.code}: {e.read().decode()[:400]}")
    open(mp3, "wb").write(base64.b64decode(r["audio_base64"]))
    json.dump({"speed": SPEEDS[i + 1], "seed": seed, "text": L[i], "alignment": r.get("alignment"), "normalized": r.get("normalized_alignment")}, open(js, "w"))
    return mp3, len(L[i])

def norm(t): return re.sub(r"[^a-z0-9' ]", " ", t.lower().replace("-", " ").replace("’", "'")).split()

def wer(ref, hyp):
    d = np.arange(len(hyp) + 1)
    for i, r in enumerate(ref, 1):
        prev, d[0] = d.copy(), i
        for j, h in enumerate(hyp, 1): d[j] = min(prev[j] + 1, d[j - 1] + 1, prev[j - 1] + (r != h))
    return int(d[-1])

if mode == "gen":
    chars, files = 0, []
    for i in range(len(L)):
        for s in SEEDS:
            f, c = tts(i, s); chars += c; files.append(os.path.abspath(f))
            print(f"p{i + 1} seed {s} speed {SPEEDS[i + 1]}", "new" if c else "cached", flush=True)
    open(f"{out}/list.txt", "w").write("\n".join(files) + "\n")
    log = json.load(open(f"{out}/chars.json")) if os.path.exists(f"{out}/chars.json") else {"runs": []}
    log["runs"].append({"chars": chars, "speeds": SPEEDS}); json.dump(log, open(f"{out}/chars.json", "w"), indent=1)
    print("chars this run", chars)

elif mode == "select":
    asr = json.load(open(f"{out}/asr.json")); sel, rep = [], []
    for i in range(len(L)):
        ref = norm(L[i]); cands = []
        for s in SEEDS:
            f = os.path.abspath(f"{out}/p{i + 1:02d}_s{s}.mp3")
            if f not in asr: continue
            ws = asr[f]["words"]; e = wer(ref, norm(" ".join(w["word"] for w in ws)))
            gaps = [(ws[k]["word"], round(ws[k + 1]["start"] - ws[k]["end"], 3)) for k in range(len(ws) - 1)]
            inner_long = sum(1 for w, g in gaps if g > 0.45)
            runon = sum(1 for w, g in gaps if w.endswith((".", "?", "!")) and g < 0.06)
            conf = float(np.mean([w["prob"] for w in ws]))
            span = ws[-1]["end"] - ws[0]["start"]; wpm = len(L[i].split()) / span * 60
            score = e * 10 + inner_long * 1.0 + runon * 0.7 + (1 - conf) * 5 + abs(wpm - 180) / 60 + max(0, abs(wpm - 180) - 15) / 10  # rushed (>195) or dragging (<165) reads unnatural
            cands.append(dict(file=f, seed=s, speed=SPEEDS[i + 1], errors=e, pauses_over_450ms=inner_long, runon_joins=runon,
                              conf=round(conf, 3), wpm=round(wpm, 1), max_gap=max(g for _, g in gaps), score=round(score, 3),
                              heard=asr[f]["text"]))
        best = min(cands, key=lambda c: c["score"])
        sel.append({"s": i + 1, "text": L[i], "file": best["file"], "seed": best["seed"]})
        rep.append({"p": i + 1, "pick": os.path.basename(best["file"]), "cands": cands})
        print(f"p{i + 1}: " + " | ".join(f"s{c['seed']} err{c['errors']} gap{c['max_gap']:.2f} runon{c['runon_joins']} conf{c['conf']} {c['wpm']}wpm" for c in cands)
              + f"  -> s{best['seed']}")
    json.dump(sel, open(f"{out}/selection.json", "w"), indent=1)
    json.dump(rep, open(f"{out}/selection_report.json", "w"), indent=1)
