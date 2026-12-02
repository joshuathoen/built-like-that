# Plattform: macOS und Windows

Stand 30.11.2026. Ziel: Rendern und Compositing laufen auf dem Windows-PC (i5-14600K, RTX 5070, 32 GB),
alles läuft weiterhin auf dem Mac. Rechnerspezifische Pfade stehen nur in `config.local.json` (nicht im Repo,
Vorlage `config.example.json`), Schlüssel nur in `.env` (Vorlage `.env.example`).

Alle Pfade im Code sind relativ zum Projektordner (`ROOT` aus `__file__`). Werkzeugpfade liefert `tools/projcfg.py`:
`config.local.json` → Umgebungsvariable → PATH → übliche Installationsorte. Prüfen mit `python tools/projcfg.py`.

## Stellen, die nur auf macOS liefen, und was jetzt gilt

| # | Stelle | Problem unter Windows | Lösung (umgesetzt ✔ / Empfehlung →) |
|---|--------|----------------------|--------------------------------------|
| 1 | `set/scenes/lawn_opening*_variants.sh`: `/Applications/Blender.app/...` | Pfad existiert nicht | ✔ `$BLENDER` aus `tools/projcfg.py blender`. Die `.sh` brauchen weiter zsh/bash (auf dem PC: Git Bash), für neue Renders `tools/render_parallel.py` nutzen |
| 2 | Paralleler Start der Blender-Render-Jobs (bisher von Hand per `blender ... &` in zsh) | kein `&`/`nohup` in PowerShell | ✔ `tools/render_parallel.py`: teilt den Frame-Bereich auf N Jobs auf, startet Blender per `subprocess`, Logs in `<outdir>/../logs/`, wiederaufnehmbar |
| 3 | `ffmpeg` als nackter Name (11 Aufrufe in `tools/*.py`), auf dem Mac aus Homebrew | ffmpeg nicht im PATH / anderer Ort | ✔ alle Aufrufe nutzen `FFMPEG` aus `tools/projcfg.py` (Config-Schlüssel `ffmpeg`) |
| 4 | AAC-Master mit Apples `afconvert` (Handschritt beim Lawn-Pilot, weil ffmpegs `aac` auf +3,5 dBTP überschoss) | `afconvert` gibt es nur auf macOS | ✔ `tools/master_aac.py`: Mac `aac_at` (derselbe Apple-Encoder über ffmpeg), Windows `qaac` (ebenfalls Apple-Encoder, optional), sonst `libfdk_aac` falls vorhanden, sonst ffmpeg `aac`. In jedem Fall wird danach der True Peak gemessen und bei Überschreitung die Verstärkung gesenkt und neu kodiert (getestet: −1,0 → −1,6 dBTP) |
| 5 | `tools/vs_voice.py`: VoiceStudio-Python fest auf einen absoluten Benutzerpfad | Pfad, Benutzername | ✔ Config-Schlüssel `voicestudio_python`, Standard `~/Library/...` ohne Benutzernamen |
| 6 | VoiceStudio + Qwen3-TTS über `mlx-audio` (Erzählerstimme) | MLX läuft nur auf Apple Silicon, VoiceStudio ist eine Mac-App | → **Stimme bleibt auf dem Mac** (Minuten, nicht Stunden). Ergebnis `output/voice/<folge>/final*.wav/.json` wird committet (Ausnahme in `.gitignore`), der PC rendert damit. Später möglich: Qwen3-TTS-Base per PyTorch/CUDA (Apache-2.0), dann aber Klon-Konsistenz neu prüfen (STYLEGUIDE §9) |
| 7 | Wort-Timings mit `mlx_whisper` (`tools/asr_batch.py`) | MLX nur auf Apple Silicon | ✔ automatischer Rückfall auf `faster-whisper` (MIT, CUDA, gleiches Modell large-v3-turbo). `vs_voice.py words` bleibt Teil des Mac-Stimmschritts |
| 8 | Cycles-Gerät Metal | auf dem PC soll die RTX rechnen | ✔ `setlib.gpu_setup()` (wird von `render_setup()` aufgerufen): OPTIX > CUDA > HIP > ONEAPI > METAL > CPU, Override `CYCLES_DEVICE=...`. Eevee (alle aktuellen Szenen) rendert ohnehin auf der GPU, auf der Blender läuft. Cycles nur per `ENGINE=CYCLES` (der Look ist auf Eevee abgestimmt) |
| 9 | `open()` ohne `encoding` | Windows liest standardmäßig cp1252 | ✔ neue/geänderte Dateien lesen UTF-8; alle Folgen-Daten sind ASCII. Zusätzlich auf dem PC `PYTHONUTF8=1` setzen (SETUP_WINDOWS.md) |
| 10 | Compositor-Worker (`multiprocessing.Pool` in `tools/deer_comp.py`) | Windows startet Worker per *spawn* (Modul wird neu importiert) | ✔ nichts zu ändern: macOS nutzt seit Python 3.8 ebenfalls *spawn*, der Start steht schon unter `if __name__ == "__main__"`, globaler Zustand kommt über den `initializer`. Auf dem Mac mit 2 Workern getestet |
| 11 | `python3` in Befehlen | heißt unter Windows `python`/`py` | → in der Doku `uv run python ...` (gleich auf beiden Systemen) |
| 12 | Zeilenenden | CRLF könnte `.sh` brechen | ✔ `.gitattributes`: `.sh`/`.py` immer LF |
| 13 | `analysis/ref*/transcript.json` enthielten absolute Benutzerpfade | nur Metadaten alter Analysen | → keine Änderung nötig |
| 14 | `set/*.blend` (lawn_opening, test_scene) | evtl. absolute Texturpfade | → werden von den `.py`-Szenen neu erzeugt; beim Öffnen auf dem PC ggf. *Datei > Externe Daten > Fehlende Dateien suchen* |

## Was wo läuft

| Schritt | Mac | Windows-PC |
|---------|-----|-----------|
| Skript, Recherche, Styleguide | ✔ | ✔ |
| Stimme (VoiceStudio/Qwen3) | ✔ | ✘ (bleibt auf dem Mac) |
| Stimme (ElevenLabs, `tools/el_paid.py`) | ✔ | ✔ (`.env` mit Key) |
| Wort-Timings | ✔ mlx_whisper | ✔ faster-whisper |
| Blender-Renders (Eevee, optional Cycles) | ✔ Metal | ✔ RTX 5070 (Eevee GPU, Cycles OptiX) |
| Compositing, Captions, SFX-Mix, Master | ✔ | ✔ |

Blender-Version auf beiden Rechnern: **5.2.3 LTS**.
