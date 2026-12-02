"""Batch word-timed transcription with Whisper large-v3 Turbo.
macOS: mlx_whisper, run inside VoiceStudio's runtime (as before).
Windows/Linux: faster-whisper (CTranslate2, CUDA if available) with the same model size, used automatically
when mlx_whisper is not importable. Model: config.local.json "whisper_model" (default "large-v3-turbo").
usage: macOS   "<VoiceStudio venv python>" -I tools/asr_batch.py LIST.txt OUT.json
       Windows uv run --with faster-whisper python -I tools/asr_batch.py LIST.txt OUT.json
LIST.txt: one wav path per line. OUT.json: {path: {"text": ..., "words": [{"word", "start", "end", "prob"}]}}.
Existing entries in OUT.json are kept (incremental). Offline (HF_HUB_OFFLINE=1): the model must be downloaded once beforehand."""
import sys, os, json
os.environ["HF_HUB_OFFLINE"] = "1"
lst, out = sys.argv[1:3]

try:
    from huggingface_hub import snapshot_download
    import mlx_whisper
    src = snapshot_download("mlx-community/whisper-large-v3-turbo", local_files_only=True)

    def transcribe(p):
        r = mlx_whisper.transcribe(p, path_or_hf_repo=src, word_timestamps=True, language="en",
                                   condition_on_previous_text=False, temperature=0.0)
        return r["text"], [w for s in r["segments"] for w in s.get("words", [])]
except ImportError:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import projcfg
    from faster_whisper import WhisperModel
    try:
        model = WhisperModel(projcfg.setting("whisper_model", "large-v3-turbo"), device="cuda", compute_type="float16")
    except Exception as e:  # no CUDA runtime -> CPU
        print("faster-whisper: CUDA not usable, CPU fallback:", e, flush=True)
        model = WhisperModel(projcfg.setting("whisper_model", "large-v3-turbo"), device="cpu", compute_type="int8")

    def transcribe(p):
        segs, _ = model.transcribe(p, word_timestamps=True, language="en", condition_on_previous_text=False, temperature=0.0)
        segs = list(segs)
        return "".join(s.text for s in segs), [{"word": w.word, "start": w.start, "end": w.end, "probability": w.probability}
                                               for s in segs for w in (s.words or [])]

res = json.load(open(out, encoding="utf-8")) if os.path.exists(out) else {}
paths = [l.strip() for l in open(lst, encoding="utf-8") if l.strip()]
for i, p in enumerate(paths):
    if p in res: continue
    text, words = transcribe(p)
    res[p] = {"text": text.strip(), "words": [{"word": w["word"].strip(), "start": round(w["start"], 3), "end": round(w["end"], 3),
                                               "prob": round(w.get("probability", 1.0), 3)} for w in words]}
    if i % 20 == 0:
        json.dump(res, open(out, "w", encoding="utf-8")); print(i, len(paths), flush=True)
json.dump(res, open(out, "w", encoding="utf-8"), indent=0)
print("done", len(res))
