# Einrichtung auf dem Windows-PC

Für: i5-14600K, RTX 5070, 32 GB RAM, Windows 11. Alle Befehle für **PowerShell** (nicht als Administrator,
außer wo angegeben). Nach jedem Installationsblock PowerShell **schließen und neu öffnen**, damit der neue PATH gilt.
Hintergrund zu den Plattform-Unterschieden: `PLATFORM.md`.

## 1. NVIDIA-Treiber

Den aktuellen **NVIDIA Studio-Treiber** über die NVIDIA App installieren (die RTX 5070 braucht einen aktuellen Treiber
für OptiX). Danach prüfen, ob die Karte erkannt wird:

```powershell
nvidia-smi
```

## 2. Programme installieren

Git:

```powershell
winget install --id Git.Git -e
```

GitHub CLI (zum Klonen des privaten Repos):

```powershell
winget install --id GitHub.cli -e
```

Python 3.12:

```powershell
winget install --id Python.Python.3.12 -e
```

uv (startet die Python-Skripte mit ihren Paketen, wie auf dem Mac):

```powershell
winget install --id astral-sh.uv -e
```

ffmpeg:

```powershell
winget install --id Gyan.FFmpeg -e
```

Node.js LTS:

```powershell
winget install --id OpenJS.NodeJS.LTS -e
```

Blender **5.2.3 LTS** (genau dieselbe Version wie auf dem Mac) herunterladen:

```powershell
Invoke-WebRequest https://download.blender.org/release/Blender5.2/blender-5.2.3-windows-x64.msi -OutFile "$env:TEMP\blender-5.2.3.msi"
```

… und installieren:

```powershell
Start-Process msiexec.exe -ArgumentList "/i `"$env:TEMP\blender-5.2.3.msi`" /passive" -Wait
```

Claude Code:

```powershell
irm https://claude.ai/install.ps1 | iex
```

Python soll Textdateien immer als UTF-8 lesen (Windows nimmt sonst cp1252):

```powershell
[Environment]::SetEnvironmentVariable("PYTHONUTF8", "1", "User")
```

Damit der PC während langer Renders nicht in den Standby geht (am Netzteil, 0 = nie):

```powershell
powercfg /change standby-timeout-ac 0
```

**PowerShell jetzt schließen und neu öffnen.** Prüfen:

```powershell
git --version; gh --version; uv --version; ffmpeg -version | Select-Object -First 1; node --version; claude --version
```

## 3. Repo klonen

Bei GitHub anmelden (Browser-Login, einmalig):

```powershell
gh auth login --hostname github.com --git-protocol https --web
```

Projektordner anlegen (nicht unter OneDrive/Dokumente, das synchronisiert sonst Gigabytes an Frames):

```powershell
New-Item -ItemType Directory -Force C:\Projekte
```

Klonen:

```powershell
gh repo clone joshuathoen/built-like-that C:\Projekte\built-like-that
```

In den Ordner wechseln (alle folgenden Befehle laufen dort):

```powershell
Set-Location C:\Projekte\built-like-that
```

## 4. .env und config.local.json anlegen

`.env` aus der Vorlage erzeugen:

```powershell
Copy-Item .env.example .env
```

Den ElevenLabs-Key eintragen (`ELEVENLABS_API_KEY=...`), speichern, schließen:

```powershell
notepad .env
```

`config.local.json` aus der Vorlage erzeugen:

```powershell
Copy-Item config.example.json config.local.json
```

Öffnen und prüfen. Leere Werte = automatisch suchen; das reicht normalerweise. Falls etwas nicht gefunden wird,
den Pfad mit Vorwärts-Schrägstrichen eintragen, z. B. `"blender": "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"`.
`"render_jobs"` = Zahl paralleler Blender-Jobs (Start: 3).

```powershell
notepad config.local.json
```

Anzeigen, welche Pfade das Projekt jetzt verwendet (Blender und ffmpeg müssen gefunden werden;
`qaac` und `voicestudio_python` dürfen auf dem PC fehlen):

```powershell
uv run python tools\projcfg.py
```

## 5. Testrender

**a) GPU-Check mit Eevee** (Standard für alle Folgen). Erwartet: eine Zeile `GPU: engine=BLENDER_EEVEE ...` und `GPU-CHECK OK`:

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b -P set\scenes\gpu_check.py
```

**b) GPU-Check mit Cycles.** Erwartet: `cycles_device=OPTIX devices=['NVIDIA GeForce RTX 5070']`. Der erste Lauf
kompiliert die Kernel und kann einige Minuten dauern, danach Sekunden.

```powershell
$env:ENGINE = "CYCLES"
```

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b -P set\scenes\gpu_check.py
```

```powershell
Remove-Item Env:ENGINE
```

Bilder ansehen:

```powershell
Invoke-Item output\test
```

**c) Echte Szene: 1 Sekunde Hirsch-Rohschnitt** (Frames 0–29, 2 parallele Jobs, 540x960, 16 Samples):

```powershell
uv run python tools\render_parallel.py set/scenes/deer_draft1.py output/test/deer_frames 0 29 --jobs 2 --env SAMPLES=16
```

Compositing mit Untertiteln und Stimme zu einem MP4:

```powershell
uv run --with numpy --with pillow python -I tools\deer_comp.py output\test\deer_frames output\test\deer_test.mp4 --range 0,29 --jobs 8
```

Ansehen:

```powershell
Invoke-Item output\test\deer_test.mp4
```

Während eines Renders die GPU-Auslastung beobachten (in einem zweiten Fenster; Strg+C beendet):

```powershell
nvidia-smi -l 2
```

## 6. Arbeiten mit beiden Rechnern

Vor der Arbeit den neuesten Stand holen:

```powershell
git pull
```

Nach Änderungen (Skripte, Szenen, Episoden, neue `final*.wav`) hochladen:

```powershell
git add -A
```

```powershell
git commit -m "kurze Beschreibung"
```

```powershell
git push
```

Render-Ausgaben (`output/`, außer `output/voice/*/final*`) sind nicht im Repo. Fertige MP4s vom PC holst du per
Netzwerkfreigabe, USB oder Cloud-Ordner.

## Fehlerbehebung

- `projcfg: blender not found`: Pfad in `config.local.json` eintragen (siehe oben).
- Cycles zeigt `cycles_device=CPU`: Treiber aktualisieren, dann mit `$env:CYCLES_DEVICE = "OPTIX"` erzwingen und die Fehlermeldung lesen.
- Ein Render-Teil bricht ab: denselben `render_parallel.py`-Befehl erneut starten, fertige Frames werden übersprungen. Logs in `output/test/logs/`.
- Eevee-Jobs laufen aus dem Grafikspeicher (12 GB): `--jobs` verringern.
