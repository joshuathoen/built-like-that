"""VoiceStudio (local, 127.0.0.1:3900) narrator voices on Qwen3-TTS (mlx-audio engine): VoiceDesign or Base (clone).

A Qwen3 VoiceDesign voice is fully defined by (model, description text, seed): the model ignores
reference audio. VoiceStudio's profile `instruct` field only keeps OmniVoice tags, so the full recipe
is stored as JSON in the profile's `personality` field (not used for synthesis by VoiceStudio), and the
identity take is stored as the profile's reference audio so the voice is audible in the app.
OmniVoice is never called: every request pins engine=mlx-audio and checks the active model first.

usage:
  python3 tools/vs_voice.py create NAME SEED "description" [sample_text]
  python3 tools/vs_voice.py say NAME "text" OUT.wav          # also writes OUT.words.json
  python3 tools/vs_voice.py words IN.wav OUT.words.json        # VoiceStudio transcription (mlx-whisper)
  python3 tools/vs_voice.py show NAME
  python3 tools/vs_voice.py clone-create NAME REF.wav "exact ref transcript" SEED [BASE_REPO]
      clone profile on Qwen3-TTS Base: voice = Base model + fixed reference take + its transcript + seed.
      The reference take is stored as the profile's audio (VOICES dir) and as a copy in assets/voices/.
"""
import sys, os, json, re, uuid, urllib.request

B = "http://127.0.0.1:3900"
MODEL = "mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-4bit"
BASE_MODEL = "mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit"
ALLOWED = {MODEL, BASE_MODEL, "mlx-community/Qwen3-TTS-12Hz-1.7B-Base-4bit", "mlx-community/Qwen3-TTS-12Hz-1.7B-Base-bf16"}  # all Apache-2.0
SAMPLE = "Your neighbor's lawn is greener than yours. His gets sun all day."


def _req(method, path, body=None, ctype=None):
    h = {"Content-Type": ctype} if ctype else {}
    r = urllib.request.Request(B + path, data=body, method=method, headers=h)
    try:
        resp = urllib.request.urlopen(r, timeout=900)
    except urllib.error.HTTPError as e:
        sys.exit(f"{method} {path}: HTTP {e.code} {e.read().decode()[:400]}")
    return resp.read(), resp.headers


def _multipart(fields, files=None):
    bd = uuid.uuid4().hex
    out = b""
    for k, v in fields.items():
        out += f'--{bd}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    for k, (fn, data, ct) in (files or {}).items():
        out += f'--{bd}\r\nContent-Disposition: form-data; name="{k}"; filename="{fn}"\r\nContent-Type: {ct}\r\n\r\n'.encode() + data + b"\r\n"
    return out + f"--{bd}--\r\n".encode(), f"multipart/form-data; boundary={bd}"


def _ensure_engine(model=MODEL):
    if model not in ALLOWED:
        sys.exit(f"refusing: {model} is not an allowed (Apache-2.0) Qwen3-TTS model")
    st = json.loads(_req("GET", "/engines/tts")[0])
    if st.get("active") != "mlx-audio" or st.get("active_model") != model:
        body = json.dumps({"family": "tts", "backend_id": "mlx-audio", "model_id": "qwen3-tts" if model == MODEL else model}).encode()
        _req("POST", "/engines/select", body, "application/json")
        st = json.loads(_req("GET", "/engines/tts")[0])
    if st.get("active") != "mlx-audio" or st.get("active_model") != model:
        sys.exit(f"refusing: active TTS is {st.get('active')} / {st.get('active_model')}, wanted mlx-audio / {model}")


def tts(text, instruct=None, seed=None, recipe=None):
    """recipe (from a profile) wins: design -> instruct + seed, clone -> ref audio + ref text + seed"""
    r = recipe or {"model": MODEL, "instruct": instruct, "seed": seed}
    _ensure_engine(r["model"])
    fields = {"text": text, "seed": r["seed"], "language": "English", "engine": "mlx-audio", "effect_preset": "raw", "wav_bits": "16"}
    files = None
    if r.get("ref_audio"):
        fields["ref_text"] = r["ref_text"]
        files = {"ref_audio": ("ref.wav", open(r["ref_audio"], "rb").read(), "audio/wav")}
    else:
        fields["instruct"] = r["instruct"]
    body, ct = _multipart(fields, files)
    data, h = _req("POST", "/generate", body, ct)
    if h.get("content-type", "").split(";")[0] != "audio/wav":
        sys.exit("unexpected response: " + data[:300].decode(errors="replace"))
    return data, h


def profile(name):
    rows = json.loads(_req("GET", "/profiles")[0])
    hit = [r for r in rows if r["name"].lower() == name.lower()]
    if len(hit) != 1:
        sys.exit(f"profile {name!r}: {len(hit)} matches")
    p = hit[0]
    p["recipe"] = json.loads(p["personality"])
    assert p["recipe"]["model"] in ALLOWED, "profile is not a Qwen3-TTS recipe"
    return p


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import projcfg
# VoiceStudio is a macOS app (mlx, Apple Silicon only). Path from config.local.json "voicestudio_python",
# default ~/Library/Application Support/VoiceStudio/runtime/project/.venv/bin/python. On Windows: see PLATFORM.md.
VS_PY = projcfg.voicestudio_python() or "VoiceStudio-python-not-found (macOS only, see PLATFORM.md)"
ASR = "mlx-community/whisper-large-v3-turbo"
# VoiceStudio's /transcribe gives word timings only in mode=accurate, which is hard-wired to
# whisper-large-v3-mlx (not installed). So the installed Turbo model is run through VoiceStudio's own
# runtime (its venv + mlx_whisper), offline, with word_timestamps=True. Same model and library, no HTTP.
_ASR_CODE = r"""
import sys, json, os
from huggingface_hub import snapshot_download
import mlx_whisper
src = snapshot_download(sys.argv[2], local_files_only=True)
r = mlx_whisper.transcribe(sys.argv[1], path_or_hf_repo=src, word_timestamps=True, language="en",
                           condition_on_previous_text=False, temperature=0.0)
w = [{"word": x["word"].strip(), "start": round(x["start"], 3), "end": round(x["end"], 3)}
     for s in r["segments"] for x in s.get("words", [])]
print(json.dumps({"text": r["text"], "words": w}))
"""


def words(wav_bytes):
    import subprocess, tempfile, os
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        f.write(wav_bytes); tmp = f.name
    env = dict(os.environ, HF_HUB_OFFLINE="1")
    p = subprocess.run([VS_PY, "-I", "-c", _ASR_CODE, tmp, ASR], capture_output=True, text=True, env=env)
    os.remove(tmp)
    if p.returncode:
        sys.exit("asr failed: " + p.stderr[-800:])
    r = json.loads(p.stdout.strip().splitlines()[-1])
    return r["words"], r["text"]


def main():
    cmd = sys.argv[1]
    if cmd == "create":
        name, seed, desc = sys.argv[2], int(sys.argv[3]), sys.argv[4]
        text = sys.argv[5] if len(sys.argv) > 5 else SAMPLE
        wav, _ = tts(text, desc, seed)
        recipe = {"engine": "mlx-audio", "model": MODEL, "instruct": desc, "seed": seed, "language": "English",
                  "effect_preset": "raw", "note": "Qwen3 VoiceDesign: voice = model + instruct + seed; ref audio is the identity take only"}
        body, ct = _multipart({"name": name, "ref_text": text, "language": "English", "seed": seed, "kind": "clone",
                               "personality": json.dumps(recipe)}, {"ref_audio": (f"{name}.wav", wav, "audio/wav")})
        print(_req("POST", "/profiles", body, ct)[0].decode()[:300])
    elif cmd == "show":
        print(json.dumps(profile(sys.argv[2])["recipe"], indent=1))
    elif cmd == "say":
        p = profile(sys.argv[2]); r = p["recipe"]
        wav, h = tts(sys.argv[3], recipe=r)
        out = sys.argv[4]
        open(out, "wb").write(wav)
        w, txt = words(wav)
        json.dump(w, open(re.sub(r"\.wav$", "", out) + ".words.json", "w"), indent=1)
        print(f"{out}: {h.get('x-audio-duration')} s, seed {h.get('x-seed')}, gen {h.get('x-gen-time')} s | asr: {txt.strip()}")
    elif cmd == "clone-create":
        import os, shutil
        name, ref, ref_text, seed = sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5])
        model = sys.argv[6] if len(sys.argv) > 6 else BASE_MODEL
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        keep = os.path.join(root, "assets", "voices", re.sub(r"\W+", "_", name).strip("_") + "_ref.wav")
        os.makedirs(os.path.dirname(keep), exist_ok=True); shutil.copyfile(ref, keep)
        recipe = {"engine": "mlx-audio", "model": model, "ref_audio": keep, "ref_text": ref_text, "seed": seed,
                  "language": "English", "effect_preset": "raw",
                  "note": "Qwen3 Base voice clone: voice = model + this reference take + its transcript + seed"}
        body, ct = _multipart({"name": name, "ref_text": ref_text, "language": "English", "seed": seed, "kind": "clone",
                               "personality": json.dumps(recipe)}, {"ref_audio": (os.path.basename(keep), open(keep, "rb").read(), "audio/wav")})
        print(_req("POST", "/profiles", body, ct)[0].decode()[:300])
    elif cmd == "words":
        w, txt = words(open(sys.argv[2], "rb").read())
        json.dump(w, open(sys.argv[3], "w"), indent=1)
        print(len(w), "words |", txt.strip())


if __name__ == "__main__":
    main()
