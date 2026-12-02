"""ElevenLabs test read, paragraph by paragraph (deer episode, 11.11.2026). Text-to-speech calls only, no account queries.
usage: python3 tools/el_episode.py episodes/<slug>/script.txt OUT_DIR OUT.wav
Voice Chris (iP95p4xoKVk53GoZ742B), model eleven_multilingual_v2, /with-timestamps, previous_text/next_text for
natural joins. Tempo via voice_settings.speed: start 0.9; a 2nd take only if the 1st is outside 170-185 wpm
(speed scaled towards 177.5 wpm, clamped 0.7-1.2). Max 2 takes per paragraph. Pick = closer to 177.5 wpm.
Join: leading/trailing silence trimmed, 250 ms between paragraphs, NO pause shortening, no time-stretching.
Files made on the free tier carry "_free" in the name and are NOT for commercial use (STYLEGUIDE §9).
writes OUT_DIR/pNN_tK.mp3 + .json (alignment), OUT_DIR/report.json, OUT.wav, OUT_DIR/words.json"""
import sys, os, json, base64, re, subprocess, urllib.request, urllib.error
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from projcfg import FFMPEG  # ffmpeg path from config.local.json
import numpy as np
script, out, wav_out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY = next(l.split("=", 1)[1].strip().strip('"').strip("'") for l in open(os.path.join(ROOT, ".env")) if l.startswith("ELEVENLABS_API_KEY="))
VOICE, MODEL, SR, TARGET = "iP95p4xoKVk53GoZ742B", "eleven_multilingual_v2", 48000, 177.5
L = [l.strip() for l in open(script) if l.strip()]
chars = 0

def tts(i, speed, k):
    global chars
    mp3, js = f"{out}/p{i:02d}_t{k}.mp3", f"{out}/p{i:02d}_t{k}.json"
    if not os.path.exists(mp3):
        body = {"text": L[i], "model_id": MODEL, "seed": 606,
                "voice_settings": {"stability": 0.5, "similarity_boost": 0.75, "style": 0.0, "use_speaker_boost": True, "speed": round(speed, 3)}}
        if i > 0: body["previous_text"] = L[i - 1]
        if i + 1 < len(L): body["next_text"] = L[i + 1]
        req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE}/with-timestamps?output_format=mp3_44100_128",
                                     data=json.dumps(body).encode(), headers={"xi-api-key": KEY, "Content-Type": "application/json"})
        try: r = json.load(urllib.request.urlopen(req, timeout=120))
        except urllib.error.HTTPError as e:
            sys.exit(f"ELEVENLABS HTTP {e.code}: {e.read().decode()[:400]}")
        chars += len(L[i])
        open(mp3, "wb").write(base64.b64decode(r["audio_base64"]))
        json.dump({"speed": speed, "alignment": r.get("alignment"), "normalized": r.get("normalized_alignment")}, open(js, "w"))
    a = json.load(open(js))
    al = a["alignment"] or a["normalized"]
    st, en = al["character_start_times_seconds"], al["character_end_times_seconds"]
    span = max(en) - min(t for t, c in zip(st, al["characters"]) if not c.isspace())
    return dict(file=mp3, speed=a["speed"], wpm=round(len(L[i].split()) / span * 60, 1), span=round(span, 2))

report = []
for i in range(len(L)):
    t0 = tts(i, 0.9, 0); takes = [t0]
    if not (170 <= t0["wpm"] <= 185):
        sp = min(1.2, max(0.7, 0.9 * TARGET / t0["wpm"])); takes.append(tts(i, sp, 1))
    best = min(takes, key=lambda t: abs(t["wpm"] - TARGET))
    report.append(dict(p=i + 1, words=len(L[i].split()), takes=takes, pick=best["file"]))
    print(f"p{i + 1}: " + ", ".join(f"speed {t['speed']:.2f} -> {t['wpm']} wpm" for t in takes) + f"  pick {os.path.basename(best['file'])}", flush=True)

def load(p):
    pcm = subprocess.run([FFMPEG, "-v", "error", "-i", p, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(pcm, np.float32).copy()
def trim(x, db=-45):
    e = np.convolve(np.abs(x), np.ones(240) / 240, "same"); idx = np.nonzero(e > 10 ** (db / 20))[0]
    return x[max(0, idx[0] - 480): idx[-1] + 960] if len(idx) else x
gap = np.zeros(int(0.25 * SR), np.float32); parts = []; offs = []; t = 0.0
for r in report:
    x = trim(load(r["pick"])); offs.append(t); parts += [x, gap]; t += (len(x) + len(gap)) / SR
y = np.concatenate(parts[:-1])
subprocess.run([FFMPEG, "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "pcm_s24le", wav_out], input=y.tobytes())
json.dump(dict(chars_this_run=chars, chars_all_requests=sum(len(L[r["p"] - 1]) * len(r["takes"]) for r in report),
               duration_s=round(len(y) / SR, 2), paragraphs=report), open(f"{out}/report.json", "w"), indent=1)
print("chars this run", chars, "| chars all takes", sum(len(L[r["p"] - 1]) * len(r["takes"]) for r in report), "| duration", round(len(y) / SR, 2))
