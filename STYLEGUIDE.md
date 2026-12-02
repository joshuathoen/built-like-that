# STYLEGUIDE: US-3D-Erklär-Shorts

Gilt für jede Folge. Alle Werte stammen aus der Vermessung der drei Referenzen in `references/`
(Rohdaten: `analysis/measure.json`, `analysis/ref*/`, Messskript `tools/analyze_refs.py`).
**M** = gemessen, **F** = festgelegt (unsere Entscheidung, aus der Messung abgeleitet).
Ref 4 (`references/ref4_elefant.mp4`, Tier-Erklärvideo) gilt nur für Säule 2, siehe §12.

## 0. Messgrundlage

| | Ref 1 (Abwasser) | Ref 2 (Lichterkette) | Ref 3 (Balkon) |
|---|---|---|---|
| Länge | 56,3 s | 64,9 s | 69,8 s |
| Quelle | 720×1280, 30 fps | 720×1280, 30 fps | 720×1280, 30 fps |
| Harte Schnitte (scene > 0,30) | 1 (39,0 s) | 3 (37,8 / 43,6 / 50,4 s) | 1 (47,3 s) |
| Schnitte pro Minute | 1,1 | 2,8 | 0,9 |
| Integrierte Lautheit | −14,1 LUFS | −14,1 LUFS | −14,1 LUFS |
| Lautheitsumfang (LRA) | 2,1 LU | 1,4 LU | 1,9 LU |
| Wörter / Sätze | 151 / 16 | 200 / 22 | 210 / 22 |
| Ø Wörter pro Satz | 9,4 | 9,1 | 9,5 |
| Sprechtempo | 163 wpm | 186 wpm | 181 wpm |
| Pausen > 250 ms (−35 dB) | 0 | 0 | 0 |
| Mittlere Helligkeit (Luma 0–255) | 122 | 122 (Nacht + Schnee) | 126 |
| Mittlere Sättigung | 0,36 | 0,24 | 0,32 |

## 1. Format (F)

- 1080×1920, 9:16, **30 fps**, H.264 High, yuv420p, AAC 48 kHz Stereo 192 kbit/s.
- Länge **55–70 s** (ab 09.11.2026, siehe §11 Flow-Regeln; der Pilot „lawn“ v2 hat 86 s und ist die Ausnahme). Jeder Satz bringt eine **sichtbare Veränderung im Bild** (Kamerabewegung, Einblendung im Bild oder Aktion), nicht zwingend eine eigene Einstellung.
- Safe Area (TikTok/Reels-UI): oben 140 px, unten 380 px, rechts 140 px frei von Untertitel und HUD.

## 2. Farbpalette

Gemessene Hauptfarben (k-means, 10 Cluster, Anteil am Bild):

- Ref 1, Tag/Erdreich: `#826242` 23 %, `#6D5337` 16 %, `#D0CEC2` 14 %, `#513C25` 13 %, `#B2BABA` 8 %, `#A87448` 5 %
- Ref 2, Winternacht: `#7D8696` 18 %, `#2A364A` 15 %, `#4B586B` 14 %, `#C8C5BF` 12 %, `#EDE9E3` 7 %
- Ref 3, Tag/Fassade: `#B2AD9D` 22 %, `#BB6B4D` 13 %, `#988F7A` 12 %, `#818F9D` 10 %, `#518639` 5 %

**Unsere Palette (F)** für das US-Vorstadt-Set. Gleiche Sättigung (≈ 0,30) und Helligkeit wie oben, Farbtöne auf US-Vorstadt angepasst:

| Rolle | Hex | Hinweis |
|---|---|---|
| Himmel oben / unten | `#8FB3D9` / `#D8E4EC` | weicher Verlauf, leichte Wolken |
| Rasen gut („Nachbar“) | `#5E9A3A` | etwas satter als Ref 3 `#518639` |
| Rasen schlecht („du“) | `#9A9A4E` | gelbgrün, fleckig |
| Erde Schnitt hell / dunkel | `#826242` / `#513C25` | 1:1 aus Ref 1 |
| Kies, Steine | `#B2BABA` | aus Ref 1 |
| Siding Haus A / B | `#D0CEC2` / `#B9C3C9` | hell, matt |
| Dach (Asphaltschindeln) | `#4B586B` / `#6D5337` | US-typisch statt Ziegelrot |
| Fensterrahmen, Zaun, Trim | `#EDE9E3` | |
| Beton, Gehweg, Bordstein | `#B2AD9D` | aus Ref 3 |
| Asphalt Straße | `#4A4A48` | |
| Wasserleitung (Kupfer/PVC) | `#BB6B4D` / `#EDE9E3` | aus Ref 3 |
| Wasser | `#4FA3D9` | einzige gesättigte Kühlfarbe |
| UI-Text | `#FFFFFF` | Untertitel und HUD nur Weiß (§6, §7); gemessenes Gelb `#FFD301` wird nicht verwendet |

Regel: nie reines Schwarz oder Weiß in der 3D-Szene. Hellster Wert `#EDE9E3`, dunkelster `#1C1A10`.

## 3. Licht (M → F)

- Tag-Folgen: eine Sonne, Winkel ca. 45° Höhe, warm (5200 K), Schatten **weich** (Sonnenwinkel 3–5°), dazu Sky-Texture/HDRI als Füllung. Kein harter Kontrast; Schatten nie unter Luma 40.
- Nacht-Folgen (Ref 2): Blau `#2A364A` als Umgebung, warme Fensterlichter, Emission für Lichterketten.
- Eevee: Ambient Occlusion an (Distanz 1 m), Raytracing/Screen-Space-Reflections aus oder sehr schwach, Bloom nur bei Emission.
- Leichte **Tiefenunschärfe** (in Ref 2/3 deutlich: Vordergrund verschwimmt bei Nahfahrten) und **Bewegungsunschärfe** bei schnellen Fahrten (gemessen: verwischte Frames bei Schwenks).

## 4. Materialien und Modellierung (M)

- Low-Poly, Kanten leicht abgeschrägt (Bevel 1–2 cm), keine Fotorealismus-Details.
- Alle Materialien **matt**: Roughness 0,6–0,9, Specular niedrig. Ausnahme Wasser und Fenster (Roughness 0,1).
- Prozedurale Texturen nur leicht: Erdreich mit Steinchen (Ref 1), Rasen als Noise-Variation, Fassaden fast flach.
- Figuren: einfache Mannequins ohne Gesichtsdetails (Ref 1), stehen klein im Bild, dienen als Maßstab.
- **Schnittansichten**: Boden, Wände und Dächer werden als „Tortenstück“ aufgeschnitten. Schnittfläche zeigt Erdschichten (Grasnarbe 5 % → Mutterboden → Erde mit Steinen). Diese Schnitte sind das wichtigste Stilmittel.
- Keine Markenlogos, kein lesbarer Text im 3D außer Zahlen (Schilder neutral).

## 5. Kamera (M)

- **Eine durchgehende Fahrt**; **höchstens 3 harte Schnitte pro Minute** (Referenzen: 0,9–2,8), nur bei Ortswechsel oder Pointe. Neue Inhalte erscheinen durch Kamerabewegung, Einblendung im Bild oder Aktion, nicht durch Schnitt (§11).
- Die Kamera fährt **durch** Boden, Wände und Decken in die Schnittansicht (Ref 1: Garten → Bad → Fallrohr → Grundleitung → Kanal; Ref 2: Dach → Keller → Garage).
- Tempo: alle **3–5 s** ein neues Bildziel (synchron mit „So you …“-Satz). Fahrt beginnt auf dem Wort, das das neue Objekt nennt, Objekt erscheint auf diesem Wort.
- Bewegung: Ease-in/out, **keine linearen Fahrten**; Übergänge zwischen Szenen **mindestens 1 s**. Keine statischen Einstellungen > 2 s; selbst „Stillstand“ hat leichten Drift (≈ 2 %/s Zoom).
- Rückweg zum Totale als Pointe: am Ende zieht die Kamera auf die Ausgangsansicht zurück (alle drei Referenzen).
- Brennweite ca. 28–40 mm (Hochformat), Kamera meist leicht erhöht (Augenhöhe 1,6 m bis Drohne 15 m).

## 6. Untertitel (F, bewusst abweichend von der Messung)

Gemessen wurde: ein Wort, dunkle Pille, Schlüsselwörter auf gelber Pille. **Wir machen es anders** (Entscheidung vom 05.11.2026):

- **Kein Gelb**, keine Pillen, auch nicht für Zahlen oder Schlüsselwörter.
- Schrift: **Inter SemiBold (600)**, optische Größe 32, **46 px** bei 1080 px Breite (Vorgabe 46–52 px; 46 px ist der einzige Wert, bei dem 7–9 Wörter in 918 px passen). Normale Groß- und Kleinschreibung, keine Versalien-Wörter. Datei: `assets/fonts/Inter-Variable.ttf` (OFL).
- Block: **max. 2 Zeilen**, Zeilenbreite **≤ 85 % = 918 px**, mittig, Blockmitte bei **y = 1400 px** (unteres Drittel, über der 380-px-UI-Zone).
- Zeilenhöhe 1,32 × Schriftgröße (61 px).
- Umbruch nur an **Sinneinheiten**: bevorzugt nach Komma/Satzzeichen, nie nach Funktionswort (a, the, of, to, and, your, than …). Lange Sätze werden an Sinneinheiten geteilt. **Ein Block = genau ein Satz** (max. 2 Zeilen; längere Sätze auf mehrere Blöcke verteilt). Ein Block zeigt nie Wörter aus dem nächsten Satz, kurze Sätze und Pointen („Same guy.“, „Front row.“, „Congratulations.“) stehen allein (Entscheidung vom 07.11.2026).
- Wörter pro Zeile: **6–9**. Gemessen bei 46 px: Sätze mit 7–8 Wörtern sind 860–910 px breit. Ist eine Zeile breiter als 918 px, gewinnt die Breite und der Satz wird an einer Sinneinheit geteilt. Kurze Einzelsätze („Not enough.“) dürfen weniger Wörter haben.
- **Geist-Effekt**: aktives Wort reines Weiß 100 %, alle anderen Wörter Weiß **50 %**. Keine Größenänderung.
- Wechsel aktiv ↔ inaktiv: weicher Übergang über **3,5 Frames** (117 ms). In Sprechlücken bleibt das zuletzt gesprochene Wort aktiv.
- Neuer Block erscheint erst, wenn der vorherige zu Ende gesprochen ist, und blendet in **3 Frames** ein. Kein Ausblenden, kein Flackern.
- **Schatten statt Pille**: drei weiche Schichten (Blur 3 / 9 / 30 px, Deckkraft 0,9 / 0,75 / 0,6, Farbe `#0C0E0A`), gleich stark für den ganzen Block. Dazu eine sehr dezente, unscharfe Abdunklung hinter dem Block (abgerundetes Rechteck +40/+26 px, 30 % Deckkraft, Blur 34 px), deren Form nicht erkennbar ist.
- Blockposition pro Einstellung (`CAP_Y`) so wählen, dass er über einer ruhigen Fläche liegt (Straße, Rasen), nie über Stamm, Pfosten oder harten Kanten. Fahrplan je Folge in `episodes/<slug>/cap_sched.json` (`[[t, y, abdunklung], …]`, über `CAP_SCHED`). Liegt keine ruhige Fläche frei, wird die Abdunklung von 30 % auf bis zu 55 % verstärkt.
- Wortzeiten: Whisper large-v3 Turbo auf der fertigen Sprachspur, auf die Skript-Wörter abgeglichen (`episodes/<slug>/words.json`, aus `tools/vs_episode.py`). Renderer: `tools/captions.py` (liest `words.json` direkt).

## 7. HUD-Zähler (F)

- Oben links, x = 48 px, erste Zeile Mitte y = 170 px, zweite y = 232 px. Klein und dezent.
- **Kein Gelb, keine Pille.** Inter SemiBold **34 px**, gleicher weicher Schatten wie die Untertitel (Blur 3 / 9 / 30 px).
- Beschriftung **„YOU“** und **„NEIGHBOR“** in Weiß mit **75 % Deckkraft**, Wert in **Weiß 100 %**, Werte bündig ab x = 248 px. Einheit Dollar: `$14,089`.
- Zwei Zeilen im Vergleich: **YOU vs. NEIGHBOR** (Ref 2 nutzt dieselbe Struktur). Werte je Folge in `episodes/<slug>/hud_*.json` (`t`, `you`, `neighbor`).
- Wert springt auf dem Wort, das die Ursache nennt: Hochzählen über 400 ms (ease-out).

## 7b. Bildaufbau unter dem Text (F)
- Die Kamera hält das untere Drittel (y 1280–1540) möglichst ruhig: Straße, Rasen, Himmel. Keine dünnen Kontrastkanten (Stamm, Pfosten) direkt hinter dem Block.
- Das obere Achtel bleibt für das HUD frei (Himmel oder ruhige Fläche).

## 8. Ton (M → F)

- Master **−14 LUFS integriert** (gemessen −14,1 in allen drei), True Peak ≤ −1 dBTP, LRA ≤ 3 LU (gemessen 1,4–2,1).
- Stimme durchgehend, Pausen kommen aus der natürlichen Satzmelodie der absatzweise erzeugten Takes (§11); keine künstlich eingefügten Pausen. Darunter liegt ein Bett ohne Lücken.
- Musikbett leise (Stimme +18 dB darüber), neutral, ohne Gesang.
- Soundeffekte **nur bei sichtbaren Aktionen** (Objekt erscheint, Wasser fließt, Schnitt in den Boden), −6 bis −10 dB unter der Stimme.

## 9. Erzählung (M → F)

- Sprache Englisch (US), Ansprache „you“, trocken, leicht sarkastisch.
- **Serienstimme (Standard für jede Folge, ab 29.11.2026): ElevenLabs „Chris“** (`iP95p4xoKVk53GoZ742B`), bezahlter Tarif
  (Starter oder höher, kommerzielle Nutzung erlaubt).
  - Modell `eleven_multilingual_v2`, Endpunkt `/with-timestamps`, `previous_text` und `next_text` (Nachbarabsätze) für
    natürliche Übergänge, `mp3_44100_128`.
  - Einstellungen: Stability **0,5**, Similarity **0,75**, Style **0**, Speaker Boost an, **speed ab 0,9** (pro Absatz
    so gewählt, dass er bei ca. 180 wpm landet; Höchstwert 1,2). Ausnahme nur auf Anweisung (Hirsch: Schlussabsatz 0,85).
  - Verfahren: ein Absatz = eine Zeile in `script.txt`; **bis zu 3 Varianten pro Absatz** (Seeds 606, 1606, 2606).
    Auswahl zuerst nach **Fehlerfreiheit** (Whisper large-v3 Turbo, Wortfehlerrate 0), dann nach **natürlichem Fluss**
    (keine Lücke > 450 ms im Absatz, keine verschluckten Satzgrenzen, hohe Whisper-Sicherheit, nicht gehetzt > 195 wpm,
    nicht schleppend < 165 wpm). Tempo ist kein hartes Kriterium (siehe unten).
    1. `SPEEDS_JSON="$(cat output/voice/<slug>/speeds_el.json)" uv run --with numpy python tools/el_paid.py gen episodes/<slug>/script.txt output/voice/<slug>/el`
    2. `"<VoiceStudio-venv>/bin/python" -I tools/asr_batch.py output/voice/<slug>/el/list.txt output/voice/<slug>/el/asr.json`
    3. `uv run --with numpy python tools/el_paid.py select episodes/<slug>/script.txt output/voice/<slug>/el`
    4. `PAUSE_CAP=off FLOW=1 uv run --with numpy --with scipy --with num2words python tools/voice_assemble.py output/voice/<slug>/el episodes/<slug>/script.txt`
       — 250 ms zwischen Absätzen, Pausen im Absatz bleiben unverändert, kein Time-Stretching. Wortzeiten (Whisper,
       auf die Skript-Wörter abgeglichen) nach `episodes/<slug>/words.json`.
  - Fertige Spur: `output/voice/<slug>/final_el.wav` + `final_el.words.json`. Hirsch (29.11.2026): 65,6 s, 176 wpm,
    3.162 angefragte Zeichen für 21 Varianten.
  - Verbrauch: pro Folge ca. 3 × Skriptlänge in Zeichen (3 Varianten). Kontostand mit `GET /v1/user/subscription`
    (Key braucht „User: Read“).
  - **ElevenLabs-Free-Tarif (11.11.2026 bis 28.11.2026):** Dateien aus dem kostenlosen Tarif tragen **„_free“ im
    Dateinamen** und sind **nicht kommerziell nutzbar**, nur zum Testen. Nie veröffentlichen.
- **Ersatzstimme (nur wenn ElevenLabs ausfällt): VoiceStudio-Profil „WhatIf Narrator B clone“** (lokal, `http://127.0.0.1:3900`,
  Serienstimme vom 07.11. bis 28.11.2026).
  - Modell: `mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit` (Apache-2.0, rev `e7dd0585652209fa0d7783659aad4e8a324de11c`), Engine `mlx-audio`, Voice Clone.
  - Referenz (fest, nie austauschen): `assets/voices/WhatIf_Narrator_B_clone_ref.wav` (7,44 s, 24 kHz), Referenztext: „Your neighbor's lawn is greener than yours. His gets sun all day. Yours sits in the shadow of your oak tree.“ Herkunft: Take von „WhatIf Narrator B“ (Qwen3-TTS 1.7B VoiceDesign 4bit, Seed 606, Beschreibung „American male narrator, about 35 years old, medium-low pitch, clear and dry. Speaks evenly at a steady pace with understated sarcasm and a hint of boredom, very little pitch movement, matter-of-fact like a weary nature documentary voiceover.“).
  - Einstellungen: Profil-Seed 606, Sprache English, `effect_preset raw`, 16 bit.
  - Verfahren absatzweise mit Kandidaten (`FLOW=1`): `tools/vs_sentences.py` (Kandidaten, Seeds 606, 1606, …) →
    `tools/asr_batch.py` → `tools/voice_score.py` (Wortfehlerrate 0, Sprecher-Embedding ≥ 0,88 zur Referenz) →
    `tools/voice_assemble.py`. Sprechhilfen nur für die Stimme (Abkürzungen buchstabiert, „N F L“); Untertitel kommen
    aus dem Original-Skript. Testvertonung: `python3 tools/vs_episode.py "WhatIf Narrator B clone" episodes/<slug>/script.txt output/voice/<slug>/read 0.45`.
  - Gemessen (07.11.2026): Sprecher-Embedding Klon 0,93; Rasen-Folge 186 wpm, 64,1 s.
  - Nicht verwenden: OmniVoice, NLLB (nicht kommerziell). Whisper nur für Wortzeiten.
- **Feste Figuren (jede Folge):** Quaternius „Ultimate Modular Men“ (CC0) über `setlib.character()`. **YOU** = Outfit `Casual2`, **NEIGHBOR** = Outfit `Beach`, Nebenfiguren aus denselben Outfits (z. B. `Suit` für den Anwalt). Bewegungen aus den mitgelieferten Animationen (Walk, Wave, Idle, Interact …), Sitzen und Zeigen als Pose-Overrides (Beine über die IK-Ziele `Foot.L/R` plus `Body`). Bäume und Büsche nur aus `setlib.qtree()` (Quaternius Nature, CC0), keine selbst gebauten Kugelbäume.
- **Satzlänge 9 ± 2 Wörter** (gemessen 9,1–9,5), **18–24 Sätze pro Minute**. Kein Satz > 14 Wörter. **Keine Ein-Wort-Sätze**, außer höchstens zwei bewussten Pointen pro Folge. Sätze hängen über „so“, „but“, „and“, „which means“ zusammen (§11).
- **Sprechtempo (ab 29.11.2026): gesamt 170–190 wpm** über die fertige Spur (Referenzen gemessen 163–186). Tempo ist **kein hartes Kriterium** pro Absatz mehr: Auswahl nach Fehlerfreiheit und natürlichem Fluss, kurze Pointen dürfen schneller sein. **Kein Time-Stretching**: Ist eine Fassung insgesamt zu schnell oder zu langsam, wird mit anderem `speed` neu erzeugt, nicht gedehnt.
- **Pausen:** kommen aus der natürlichen Satzmelodie der absatzweise erzeugten Takes. **Keine künstlich eingefügten Pointen-Pausen** und keine gezielte Pause vor dem Schlusssatz (galt nur für den Pilot lawn v2). ElevenLabs-Spuren (ab 29.11.2026): Pausen im Absatz bleiben unverändert (`PAUSE_CAP=off`); lange Pausen sind ein Auswahlkriterium, kein Schnittgrund. VoiceStudio (Ersatz): Ausreißer > 450 ms kürzen.
- Bauplan (gemessen, alle drei identisch):
  1. Satz 1: Alltagsproblem + erste Lösung („You … but …“).
  2. Ketten aus „So you …“ / „But …“, jede Lösung erzeugt das nächste Problem. 8–12 Glieder.
  3. Eine Zahl je Eskalationsstufe im Text (gemessen: „8 Meter“, „40 Tonnen“, „150 Meter“, „1.100 Schuss“).
  4. Pointe mit Umkehr: Ref 1 „Congrats, you built a sewer line“, Ref 3 „…a perfectly normal balcony“, Ref 2 der Nachbar hat nur eine Kerze.
- Unsere Ergänzung: 2–3 **echte, belegte** Fakten mit Zahl, jede Zahl mit Quelle in `episodes/<slug>/SOURCES.md`.
- US-Bezüge (HOA, Costco, Home Depot, Thanksgiving …) erlaubt; nichts Politisches, keine Logos.

## 10. Prüfliste vor der Abnahme

- [ ] Harte Schnitte ≤ 3 / min (`ffmpeg select=gt(scene\,0.30)`), Szenenübergänge ≥ 1 s, keine linearen Fahrten
- [ ] Testvertonung des ganzen Skripts in einem Durchgang an Joshua gegeben, bevor gebaut wurde
- [ ] −14 LUFS ± 0,5, True Peak ≤ −1 dBTP
- [ ] Jede Zahl im Skript hat eine Quelle
- [ ] 55–70 s, 18–24 Sätze/min, Ø Satzlänge 8–11 Wörter, höchstens 2 Ein-Wort-Sätze, gesamt 170–190 wpm ohne Time-Stretching, keine eingefügten Pausen
- [ ] Stimme mit bezahltem ElevenLabs-Tarif erzeugt, keine „_free“-Datei in der Veröffentlichung
- [ ] Untertitel ≤ 80 ms Versatz zur Wortzeit, kein Gelb, keine Pillen
- [ ] Kein Text/HUD in den Safe-Area-Rändern
- [ ] Keine Logos, kein politischer Bezug

## 11. Flow-Regeln (ab 09.11.2026, Lehren aus dem Pilot „lawn“)

Diese Regeln gehen allen älteren Angaben in diesem Dokument vor. Der Pilot war zu zerhackt: 55 Sätze satzweise vertont, künstliche Pausen und fast jeder Satz eine neue Einstellung.

**Skript**
- **18–24 Sätze pro Minute**, Ziellänge **55–70 s**.
- **Keine Ein-Wort-Sätze**, außer höchstens zwei bewussten Pointen pro Folge.
- Sätze hängen über „so“, „but“, „and“, „which means“ zusammen, damit es als durchgehende Erzählung läuft und nicht als Liste.

**Stimme**
- **Absatzweise erzeugen** (3–5 Sätze am Stück, eine Zeile in `script.txt`), nicht satzweise, damit Betonung und Melodie durchlaufen.
- Bis zu 3 Varianten pro Absatz; Auswahl nach Fehlerfreiheit (Whisper, Wortfehlerrate 0) und natürlichem Fluss (§9, `tools/el_paid.py`).
- Nur einzelne Absätze neu erzeugen, **nie einzelne Sätze herausschneiden** oder zusammensetzen.

**Tempo**
- **Gesamt 170–190 Wörter pro Minute** (ab 29.11.2026; pro Absatz kein hartes Kriterium, kurze Pointen dürfen schneller sein, §9).
- **Keine künstlich eingefügten Pointen-Pausen.** Pausen kommen aus der natürlichen Satzmelodie.

**Kamera**
- Durchgehende Fahrt wie in den Referenzen, **höchstens 3 harte Schnitte pro Minute**.
- Neue Inhalte erscheinen durch Kamerabewegung, Einblendung im Bild oder Aktion, nicht durch Schnitt.
- „Jeder Satz eine eigene Einstellung“ gilt nicht mehr. Stattdessen: **jeder Satz eine sichtbare Veränderung im Bild**.
- Übergänge zwischen Szenen **mindestens 1 s**; die Kamera beschleunigt und bremst weich (Ease-in/out, **keine linearen Fahrten**).

**Ablauf**
- **Vor jeder neuen Folge:** Testvertonung des ganzen Skripts in einem Durchgang (ElevenLabs Chris, je Absatz eine Variante: `tools/el_paid.py gen` mit nur Seed 606, oder mit der Ersatzstimme `tools/vs_episode.py`), die Datei geht an Joshua, **bevor irgendetwas gebaut wird**. Erst nach seinem OK folgen Absatz-Kandidaten, Szene und Rohschnitt.

## 11b. Hook und CTA (ab 10.11.2026, gilt für beide Säulen)

Geht älteren Angaben zu Einstieg und Schluss vor (§9 Bauplan, §12.1 Hook/Schluss).

**Hook**
- Der **erste Satz ist innerhalb von 2 s gesprochen**. Er greift eine bekannte Redensart, ein Klischee oder einen
  verbreiteten Irrglauben auf und **widerspricht ihm sofort** (im selben oder im nächsten Satz).
- **Bild ab Frame 1:** Bewegung (Kamera fährt bereits, Tier/Objekt in Aktion) und das Thema **groß sichtbar**
  (Tier oder Objekt füllt ≥ 50 % der Bildhöhe). Kein Aufblenden aus Schwarz, keine Totale, die sich erst aufbaut,
  kein Titel.

**Ringschluss**
- Der **vorletzte Satz greift den Hook wieder auf** (dieselbe Redensart oder dasselbe Klischee, jetzt aufgelöst),
  damit das Video sauber in die Wiederholung übergeht. Bild dazu: zurück zum Motiv des Hooks.

**CTA**
- Der **letzte gesprochene Satz ist eine echte Frage** an die Zuschauer, die zum Kommentieren einlädt (konkret,
  mit einer Antwort in wenigen Wörtern, z. B. „Which animal should I take apart next?“). **Nach der Frage wird nichts
  mehr gesprochen**, kein Nachsatz wie „Tell me in the comments.“
- **Endkarte ca. 2 s** ab Beginn der Frage, im Stil der Untertitel (§6): oben die Frage als Text (Inter SemiBold,
  56 px, Weiß, max. 2 Zeilen, mittig bei y ≈ 1100 px), darunter die **nur geschriebene** Zeile
  „**Tell me in the comments ↓**“ (Inter SemiBold 40 px, Weiß 75 %), der Pfeil als Chevron (4 px Strich, 36 px
  breit, Weiß 85 %), der langsam 6 px auf und ab wippt (Periode 1 s). Gleicher weicher Schatten wie §6, keine Pille,
  kein Gelb. Der normale Untertitelblock ist während der Endkarte aus. Das Schlussbild läuft weiter (höchstens 30 %
  abgedunkelt).
- Säule 1: Die feste Schlusszeile „And that's why every X in America looks like this.“ wird zum vorletzten Satz
  (Ringschluss), danach die Frage.

## 12. Säule 2: Tiere (ab 10.11.2026, aus Ref 4)

Gilt für die Tier-Folgen („Why is this animal built like that?“, CHANNEL.md). §1–§11 gelten weiter. Wo Ref 4
den Flow-Regeln (§11) oder dem Untertitelstil (§6) widerspricht, gewinnen §11 und §6. Messung und Bauplan der
Referenz: `analysis/ref4/ANALYSE.md` (Rohdaten in `analysis/ref4/`).

**Messgrundlage Ref 4 (M):** 91,7 s, 41 Sätze, 7,5 Wörter/Satz, 27 Sätze/min, 205 wpm (deutsch), −14,1 LUFS,
LRA 1,1 LU, 0 Pausen > 250 ms, **46 harte Schnitte = 30/min**, 0 Überblendungen, 53 Einblendungen = 35/min,
Luma 122, Sättigung 0,37.

### 12.1 Skript (F)
- **Hook, 3 Sätze, ≤ 5 s (erster Satz ≤ 2 s, §11b):** Identität („You're a [animal].“) → ein bekanntes Klischee oder eine US-Redensart über
  das Tier → Umkehr („But …“) mit einer Tatsache, die dem Klischee widerspricht. Der erste Block erklärt die Umkehr.
- **4–5 Blöcke à 10–13 s**, jeder mit vier Schritten:
  1. Problem: „But [Umwelt/Physik macht Ärger] …“ (Bild: Problem-Einfärbung, 12.3)
  2. Lösung: „So your [Körperteil] …“ (Bild: Röntgen oder Ranfahrt)
  3. Beleg: **eine** Zahl mit Absicherung („up to“, „about“, „more than“), Quelle in `SOURCES.md` (Bild: Zahl im Etikett-Stil + Messgrafik)
  4. Etikett: „**That's your [Alltagsgerät].**“ (Bild: Vergleichs-Schlagwort, 12.4)
- **Klammer:** Die Blöcke folgen einem Tagesablauf oder einer Jahreszeit (Morgen → Mittag → Abend, Licht wandert
  mit). Wo es echt passt, darf wie in Säule 1 die Lösung das nächste Problem erzeugen.
- **Alltagsvergleich:** erst Mechanismus zeigen, dann benennen; verglichen wird die **Funktion**, nicht die Form;
  immer Possessiv „your“; Geräte aus dem US-Alltag (Garage, Küche, Keller, Auto, Garten, Baumarkt), z. B. sump pump,
  garbage disposal, cruise control, snow tires, smoke detector, shop vac, garage door opener. Jedes Gerät höchstens
  einmal pro Folge. **Nicht verwenden** (aus Ref 4): Stoßdämpfer, Heizkörper, Förderband, Staubsauger, Stethoskop, Navi.
- **„you“-Ansprache:** Der Zuschauer *ist* das Tier („your neck“, „you swallow“), etwa jedes zehnte Wort ist
  you/your. „we/us/humans“ höchstens einmal pro Block als Kontrast („flat feet like ours“).
- **Schluss, 3–4 Sätze:** Klischee verneinen → ein konkretes Bild als Gegenbeweis → ein Satz Zusammenfassung über
  Ganzkörper-Röntgen mit allen Organen der Folge → **Ringschluss im vorletzten Satz, letzter Satz = Frage (§11b)**.
- **Flow (§11 gilt):** 55–70 s (Ref 4: 92 s), 18–24 Sätze/min (Ref 4: 27), 9 ± 2 Wörter pro Satz, Sätze verbunden mit
  so/but/and/which means, gesamt 170–190 wpm, absatzweise vertont (ein Block = ein Absatz in `script.txt`), keine
  eingefügten Pausen, höchstens zwei Ein-Wort-Pointen. Testvertonung vor dem Bau wie in §11.

### 12.2 Kamera und Schnitt (F, bewusst abweichend von Ref 4)
- Ref 4 schneidet fast jeden Satz (30/min). **Wir bleiben bei ≤ 3 harten Schnitten pro Minute** (§5, §11).
- **Pro Block eine durchgehende Fahrt** (Ease-in/out): Totale beim Problem → Ranfahrt aufs Körperteil bei der
  Lösung → leichter Rückzug beim Etikett. Harte Schnitte nur an Blockgrenzen mit Orts- oder Tageszeitwechsel.
- Ref-4-Schnitte werden durch **Umschaltungen am selben Bildausschnitt** ersetzt: Röntgen an/aus, Problem-Einfärbung,
  Organ einblenden, Messgrafik, Zahl, Schlagwort. Ziel: **jeder Satz eine sichtbare Veränderung**, insgesamt
  20–30 Bildwechsel pro Minute (Ref 4: 65; Säule 1 deutlich weniger).
- Kamera leicht erhöht (2–3 m, Blick schräg nach unten), damit **Boden hinter dem Tier** liegt und nicht Himmel:
  im Röntgentest war die Hülle vor Himmel fast unsichtbar.

### 12.3 Röntgen-Effekt und Problem-Einfärbung (F, Look v2 vom 10.11.2026)
Gebaut aus getrennten Render-Durchgängen (`set/scenes/xray_v2.py`) und deterministisch zusammengesetzt
(`tools/xray_comp.py`). Durchgänge: Hintergrund (Tier wirft nur Schatten), Hülle (normale Haut), Kontur (Freestyle),
Kontext-Innenleben, erklärtes Teil. Testbilder: `output/stills/xray_v2_{head,chest,leg}.png`, Böden-Vergleich
`xray_v2_grounds.png`, Übergang `output/drafts/xray_v2_transition.mp4`.
- **Hülle mit eigener, neutraler Tönung:** Fellfarbe des Tiers auf **32 % Sättigung** (+8 % Helligkeit), deckt zu
  **52 %**; was durchscheint, ist eine **Graustufen-Kopie** des Hintergrunds, deren Helligkeit zur Hälfte auf 0,55
  gezogen wird. Gras, Sand und Asphalt färben die Hülle dadurch nicht mehr ein (geprüft, `xray_v2_grounds.png`).
- **Kontur:** Freestyle nur auf der Hülle (Silhouette + Border + External Contour), **9 px**, Weiß 85 %, dazu ein
  weicher Innenrand (Weiß 40 %, 10 px Verlauf).
- **Nahe Kamera:** Bildausschnitt nur auf das erklärte Körperteil, das Tier füllt **mindestens 70 % der Bildhöhe**
  (Test: Kopf 100 %, Brust 100 %, Bein 96 %). Kamera leicht erhöht, Boden hinter dem Tier.
- **Erklärtes Teil vor den Knochen:** Es wird zuletzt und voll deckend gezeichnet, also immer vor Rippen und
  Schulterblatt. Übriges Innenleben (Kontext) bei **50 %**, wo es das erklärte Teil überdeckt, nur noch **15 %**,
  dazu ein leichter Hüllenschleier (12 %) über dem Kontext.
- **Farben Innenleben:** Knochen `#DDD5C4`, Zähne `#F1EEE8`, Herz `#D42A3A`, Lunge `#E2607A`, Sehnen `#9DB8D2`,
  Adern rot `#D42A3A` / blau `#4A6FD0`, Wasser `#4FA3D9`. Im Schluss-Röntgen alles bei voller Stärke.
- **Übergang normal ↔ Röntgen ohne Schnitt: 15 Frames (0,5 s), Ease-in/out.** Kontur blendet in den ersten 30 % ein
  und bleibt; die Hülle wird von der echten Fellfarbe zur neutralen Tönung durchsichtig; Kontext-Innenleben
  blendet mit, das erklärte Teil ab 25 % des Übergangs. Danach folgt das Etikett (Punkt, Linie in 6 Frames,
  Text in 3 Frames). Die Kamera darf dabei weiterfahren.
- **Look v3 (Test 10.11.2026, Hirsch, noch nicht abgenommen):** Hülle in Fellfarbe (65 % der Fellsättigung), Deckkraft
  **38 %**, Umgebung scheint farbig durch (wie Ref 4); Kontur bleibt; Kontext-Knochen **18 %** (5 % über dem erklärten
  Teil); erklärtes Teil voll deckend mit weichem weißem Schein dahinter (30 %), damit es das hellste Element ist;
  **Augen und Hufe bleiben deckend** (sonst ist der Kopf bei 38 % nicht lesbar). Vergleichsobjekt als echtes Objekt im
  Körper: erst Organ, dann skalierte Überblendung zum Objekt (0,7 s), dann Etikett A. `STYLE=v3` in
  `tools/xray_comp.py`, Szene `set/scenes/deer_v3.py`, Bilder `output/stills/xray_v3_*.png`.
- **Look v4 (Test 10.11.2026, Bock, noch nicht abgenommen):** wie v3, aber Hülle **50 %** deckend und nur rund
  um das erklärte Teil durchsichtiger (bis ca. 20 %, weicher Übergang über ~70 px). Kopf-Nahaufnahmen von der Seite,
  leicht von hinten oben, damit das Vergleichsobjekt das Gesicht nicht verdeckt. Teile außerhalb des Körpers
  (Geweih) im normalen Look mit Zahl im Etikett-Stil. `STYLE=v4`, Szene `set/scenes/deer_v4.py`,
  Bilder `output/stills/xray_v4_*.png`.
- **Problem-Einfärbung:** auf „But …“ wird das ganze Tier einfarbig `#A8382F` (matt, `MODE=problem`), auf „So …“
  kehrt die Haut zurück (Übergang 6 Frames). Nur Rot, außer Wasser-Themen: Blau `#4FA3D9`.
- Tiere: Quaternius „Ultimate Animated Animals“ (CC0): Alpaca, Bull, Cow, Deer, Donkey, Fox, Horse, Horse_White,
  Husky, ShibaInu, Stag, Wolf, mit Rig und Animationen. Innenleben wird aus den Gelenkpositionen des Rigs gebaut.
  Andere Tiere brauchen eine eigene CC0-Quelle (Eintrag in `assets/LICENSES.md`).

### 12.4 Einblendungen (F, kein Gelb, keine Pillen, nur Weiß wie §6/§7)
- **Zahlen im Etikett-Stil, keine Pille (entschieden 10.11.2026):** gleiche Bauweise wie das Vergleichs-Etikett
  (unten): weißer Punkt (22 px + Ring) auf dem Bezugspunkt am Körper, dünne Linie (4 px, Weiß 85 %) mit einem Knick
  zur Zahl. Kleine Zeile darüber optional (Inter 500, 26 px, 75 %), die Zahl selbst in Versalien (Inter 650, 40 px,
  Weiß 100 %, +6 % Laufweite), US-Einheiten, z. B. „UP TO 1/4 IN / DAY“, „2 FT“, „40 LB“. Kein Hintergrund, kein
  farbiger Punkt, Schatten wie §6. Erscheint auf dem Wort mit der Zahl (Linie 6 Frames, Text 3 Frames) und bleibt
  bis zum Satzende. Zahl und Vergleichs-Etikett nie gleichzeitig. Testbild `output/stills/xray_v4_antlers.png`.
- **Messgrafiken als weiße Strichgrafik** (4 px, 85 % Deckkraft, Schatten wie §6), immer am Körper verankert:
  Maßband = Maßlinie mit Endstrichen und Skala neben dem Körperteil, wächst auf die Länge; Thermometer = Umriss,
  Füllung `#D42A3A` (warm) oder `#4FA3D9` (kalt); Waage = Balken mit Skala. Wert jeweils als Zahl im Etikett-Stil.
- **Vergleichs-Schlagwort = „Etikett“ (Variante A, entschieden 10.11.2026; Variante B „Kapitel-Zeile“ verworfen):**
  genau eins pro Block, auf dem Vergleichswort, 1,5–2 s, nie gleichzeitig mit einer Messgrafik.
  - **Punkt auf dem Organ:** weißer Punkt 22 px Durchmesser, dazu ein Ring (Abstand 9 px, 3 px, 60 %), sitzt auf dem
    erklärten Organ und wandert mit ihm.
  - **Dünne Linie:** 4 px, Weiß 85 %, vom Punkt mit einem Knick zum Etikett. Das Etikett steht neben dem Tier über
    einer ruhigen Fläche, nie über dem Untertitelblock, nie in der Safe Area.
  - **Etikett:** kleine Zeile „**YOUR [ORGAN] =**“ (Inter 500, 26 px, Weiß 75 %, Versalien), direkt darunter der
    Vergleich groß in Versalien (Inter 650, 40 px, Weiß 100 %, +6 % Laufweite), linksbündig am Linienende.
  - Schatten wie §6. Aufbau: Punkt → Linie zeichnet sich (6 Frames) → Etikett blendet ein (3 Frames), kein Überschwinger.
  - Referenzbild `output/stills/keyword_variant_A.png`, Generator `tools/keyword_mock.py`; im Röntgen-Test v2
    `output/stills/xray_v2_chest.png`.
- **Markierungen:** weiße Kreise oder Ringe (4 px) statt gelber, rotes X nur im Problem-Teil.

### 12.5 Untertitel und Ton
- **Untertitel bleiben wie §6** (ganze Sätze, Geist-Effekt, kein Gelb). Ref 4 nutzt Einzelwörter und gelbe
  Schlüsselwörter, das übernehmen wir nicht.
- Ton wie §8: −14 LUFS (Ref 4: −14,1), LRA ≤ 3 LU.

### 12.6 Prüfliste Tier-Folge (zusätzlich zu §10)
- [ ] Erster Satz ≤ 2 s mit Widerspruch, vorletzter Satz greift den Hook auf, letzter gesprochener Satz = Frage, „Tell me in the comments ↓“ nur auf der Endkarte (§11b)
- [ ] 4–5 Blöcke Problem → Lösung → Zahl → „That's your …“, jedes Gerät einmal, keines aus Ref 4
- [ ] ≤ 3 harte Schnitte/min, jede Umschaltung (Röntgen, Einfärbung) am selben Bildausschnitt
- [ ] Nahe Kamera (Tier ≥ 70 % der Bildhöhe), erklärtes Teil vor den Knochen, Kontext ≤ 50 %, Boden hinter dem Tier
- [ ] Röntgen an/aus als 0,5-s-Übergang am selben Bildausschnitt, Kontur bleibt
- [ ] Kein Gelb, keine Pillen; Zahlen im Etikett-Stil in US-Einheiten mit Quelle
- [ ] Vergleich als Etikett (Punkt auf dem Organ, Linie, „YOUR [ORGAN] =“ + Gerät)
