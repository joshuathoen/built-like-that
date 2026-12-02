# Deer in the Headlights: Szenentabelle Rohschnitt 1 (29.11.2026)

Stimme: `output/voice/deer/final_el.wav` (ElevenLabs Chris, 65,6 s, 176 wpm). Zeiten = Satzbeginn auf dieser Spur.
Choreografie als Daten: `episodes/deer/plan_draft1.py` (Kamera-Keys, Röntgen-Fenster, Etiketten, Grafiken).
Szene: `set/scenes/deer_draft1.py` (Blender), Compositor: `tools/deer_comp.py`.

**Schnitte: 2 harte Schnitte in 66 s (1,8/min)** — 24,15 s (Nacht → Tag, Ortswechsel) und 57,0 s (Tag → Nacht, Ringschluss).
Innerhalb jedes Absatzes eine durchgehende Kamerafahrt mit Ease-in/out; Absatz 4–7 (Tag) ist sogar eine einzige Fahrt.

| Abs. | Zeit | Ort / Fahrt | Satz | Sichtbare Veränderung |
|---|---|---|---|---|
| 1 Hook | 0,1–6,3 | Nacht, Landstraße (Look `xray_v4_night`). Kamera hinter dem Bock fährt ab Frame 1 auf ihn zu, dann um die rechte Flanke bis zum Kopf im Profil | You're a deer in the headlights. | Auto mit Scheinwerfern kommt näher, **Augen leuchten auf** (1,0 s) |
| | 2,0 | | Everybody thinks that means you're dumb. | Kamera beginnt Bogen um die Flanke |
| | 4,2 | | You're not. | Kamera an der Flanke, Kopf rückt ins Bild |
| | 5,0 | | You're built for the dark. | Ankunft Kopf im Profil, leuchtendes Auge groß |
| 2 Auge | 6,6–14,9 | Nacht, Kopf im Profil, langsame Ranfahrt aufs Auge | Behind your eyes there's a mirror. | **Röntgen an** (0,5 s), Tapetum (Spiegel) leuchtet hinter dem Auge |
| | 8,2 | | It bounces light back through a second time. | Lichtstrahl (weiße Strichgrafik) rein ins Auge und wieder raus |
| | 11,0 | | That's why your eyes glow at night. | Kleiner Rückzug, Ringe pulsieren vom Auge |
| | 12,9 | | They're basically road reflectors. | **Organ wird Objekt:** Tapetum → Straßenreflektor (0,7 s), Etikett „YOUR EYES = ROAD REFLECTORS“ |
| 3 Blendung | 15,0–24,0 | Nacht, Kamera schwenkt zurück hinter den Bock, Blick in die Scheinwerfer | But headlights are way brighter … | **Röntgen aus**, Scheinwerfer werden deutlich heller, Auto rückt näher |
| | 18,7 | | So your vision probably just whites out … | Bild läuft weiß aus (Blendung), Kamera schiebt nach |
| | 23,0 | | So you stop. | Weiß weg, Kamera stoppt hart (Ease-out) |
| **Schnitt 1** | 24,15 | | | Nacht → Tag (Garten mit Zaun, Laub, Ranch-Haus) |
| 4 Ohren | 24,3–32,8 | Tag, Kopf von schräg hinten oben, Ranfahrt aufs Ohr | Your ears turn on their own, all the way to the back. | **Röntgen an**, Ohr-Trichter (Organ) drehen von vorn nach ganz hinten |
| | 27,5 | | You hear what's behind you … | Schallbögen kommen von hinten ins Ohr |
| | 30,6 | | Two satellite dishes on your skull. | **Organ wird Objekt:** Trichter → **Satellitenschüsseln**, Etikett „YOUR EARS = SATELLITE DISHES“ |
| 5 Magen | 33,1–43,2 | Tag, Fahrt am Hals entlang zum Bauch; kurzer Rückzug auf Hals+Kopf, dann zurück | Your stomach has four chambers. | Röntgen bleibt, Fokus wechselt, **vier Kammern ploppen nacheinander auf**, Zahl „YOUR STOMACH / 4 CHAMBERS“ |
| | 35,2 | | Bacteria break down the leaves first. | Bakterien-Punkte wimmeln im Pansen |
| | 37,2 | | Then you bring them back up and chew them again. | Kamera zieht auf, Futterkugel wandert den Hals hoch zum Maul, Kau-Ring am Maul |
| | 39,9 | | It's a four-step car wash … | **Organ wird Objekt:** Kammern → **Waschanlage im Bauch**, Etikett „YOUR STOMACH = FOUR-STEP CAR WASH“ |
| 6 Schwanz | 43,6–50,4 | Tag, Fahrt um den Bock zum Hinterteil | When something scares you, your tail flips up and flashes white. | **Röntgen aus**, Schwanz klappt hoch, weiße Unterseite blitzt |
| | 47,2 | | That's your car alarm … | **Alarmanlage am Schwanz** wächst heraus (Blinklicht), Etikett „YOUR TAIL = CAR ALARM“, Alarm-Ringe |
| 7 Geweih + Schluss | 50,7–56,7 | Tag, Rückzug in die Seitenansicht, dann hoch zum Geweih | Your antlers fall off every winter and grow back every summer. | **Geweih fällt ab** (Seitenansicht), wächst aus den Rosen nach |
| | 54,8 | | Up to a quarter inch a day. | **Zahl im Etikett-Stil** „ANTLERS GROW / UP TO 1/4 IN / DAY“ |
| **Schnitt 2** | 57,0 | | | Tag → Nacht: Ringschluss mit dem Hook-Motiv |
| | 57,4 | Nacht, hinter dem Bock wie im Hook, Kamera fährt ran | So no, you're not dumb. | Scheinwerfer kommen wieder näher |
| | 59,6 | | You just see too well in the dark. | Augen leuchten auf |
| | 62,7–66,0 | | Which animal should I take apart next? | **Endkarte** (§11b): Frage 56 px bei y ≈ 1100, „Tell me in the comments“ + wippender Chevron, Bild 30 % dunkler, Untertitel aus |

Untertitel: §6 (Inter SemiBold 46 px, Geist-Effekt, y = 1400, Abdunklung 40–45 %, `episodes/deer/cap_sched.json`).
Röntgen: Look v4 (§12.3), Kontur aus der Hüllen-Maske statt Freestyle.
