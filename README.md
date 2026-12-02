# Built Like That

An open pipeline for producing short, fully animated 3D explainer videos (9:16 Shorts / Reels / TikTok)
with Blender, local text-to-speech and Python, designed to be driven by Claude Code.

Each episode answers one question, e.g. *"Why is X built like that?"* or *"Why is this animal built like that?"*,
and is built from a plain-text script: narration, word-level timing, 3D scenes, captions, sound effects and
final mastering are all generated from code.

## What's inside

| Folder | Content |
|---|---|
| `set/` | Blender scene scripts (`setlib.py` shared helpers, `scenes/` per episode, procedural vehicles) |
| `tools/` | Pipeline: TTS and voice selection, word timing (Whisper), captions, SFX mix, compositing, parallel rendering, loudness-safe AAC mastering |
| `episodes/` | Scripts, scene plans, caption schedules and sources for the episodes *lawn* and *deer* |
| `assets/` | CC0 / public-domain textures, HDRIs, 3D models, sound effects, font, narrator voice reference |
| `.claude/skills/` | Claude Code skills for YouTube scripting, packaging and retention analysis |
| `STYLEGUIDE.md`, `CHANNEL.md` | Measured style rules (pacing, loudness, safe areas, captions) and series concept |

## Pipeline

1. **Script**: `episodes/<name>/script.txt`
2. **Voice**: local Qwen3-TTS (Apache-2.0) via `tools/vs_voice.py`, or ElevenLabs via `tools/el_paid.py`
3. **Word timings**: `tools/asr_batch.py` (mlx-whisper on Apple Silicon, faster-whisper on CUDA)
4. **3D scenes**: `set/scenes/*.py`, rendered with Blender 5.2 (Eevee), in parallel via `tools/render_parallel.py`
5. **Captions, SFX, compositing**: `tools/captions.py`, `tools/sfx_mix.py`, `tools/*_comp.py`
6. **Master**: `tools/master_aac.py` (-14 LUFS, true-peak safe)

## Setup

- Blender 5.2, ffmpeg, Python 3.11+
- Copy `config.example.json` to `config.local.json` and `.env.example` to `.env` (both ignored by git)
- Check tool paths: `python tools/projcfg.py`
- Windows / macOS details: `SETUP_WINDOWS.md`, `PLATFORM.md`

## Notes

- Reference videos and their analysis data used to derive the style guide are **not** included (third-party content).
  Paths like `references/` and `analysis/` in the docs refer to that local material.
- Generated renders and narration takes are not included; run the pipeline to create them.
- Project docs are partly in German.

## License

Code: MIT, see `LICENSE`. Assets: see `assets/LICENSES.md`.
