"""Deer rough cut 1: the whole choreography in one place (times in seconds on output/voice/deer/final_el.wav).
Imported by set/scenes/deer_draft1.py (inside Blender) and tools/deer_comp.py (compositor). Pure Python, no deps.
Every key list is [(t, value), ...]; between two keys the value moves with a cosine ease (no linear moves)."""
import math

FPS, DUR = 30, 66.0
NFRAMES = int(round(DUR * FPS))
CUT1, CUT2 = 24.15, 57.0          # night -> day (location change), day -> night (ring close). 2 hard cuts in 66 s
LEAD = 0.1                        # visuals start ~3 frames before their word

def segment(t): return "night" if t < CUT1 or t >= CUT2 else "day"

def ease(x): x = min(1.0, max(0.0, x)); return 0.5 - 0.5 * math.cos(math.pi * x)
def lerp(a, b, k):
    if isinstance(a, (tuple, list)): return tuple(lerp(x, y, k) for x, y in zip(a, b))
    return a + (b - a) * k
def val(keys, t):
    if t <= keys[0][0]: return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1: return lerp(v0, v1, ease((t - t0) / (t1 - t0)) if t1 > t0 else 1.0)
    return keys[-1][1]
def ramp(t, t0, dur=0.5): return ease((t - t0) / dur)

# ---------------- camera ----------------
# key: (t, dict(tgt=anchor name, dir=(x, y, z) view direction from target to camera: deer-local, but world for
#      "night_look" (fixed point between buck and car, matches output/stills/xray_v4_night.png at 2 s),
#               dist=m, lens=mm, up=extra target z offset)).  Positions are interpolated, so a move = two keys.
CAM_NIGHT_A = [
    (0.00, dict(tgt="night_look", dir=(0.38, 1.0, 0.06), dist=4.15, lens=24)),      # behind the buck, car far away
    (2.00, dict(tgt="night_look", dir=(0.35, 1.0, 0.04), dist=3.9, lens=24)),      # dolly in while the car comes closer
    (3.90, dict(tgt="skull", dir=(1.0, 0.75, 0.25), dist=2.6, lens=28)),           # orbit round the right flank ...
    (6.30, dict(tgt="eye", dir=(1.0, 0.18, 0.22), dist=1.25, lens=35)),            # ... to the head in profile
    (10.8, dict(tgt="eye", dir=(1.0, 0.10, 0.20), dist=1.05, lens=35)),            # slow push on the eye (mirror, light ray)
    (12.8, dict(tgt="eye", dir=(1.0, 0.05, 0.22), dist=1.20, lens=35)),            # small pull back: eyes glow
    (14.9, dict(tgt="eye", dir=(1.0, 0.00, 0.24), dist=1.10, lens=35)),            # reflector label
    (17.6, dict(tgt="night_look", dir=(0.30, 1.0, 0.04), dist=3.2, lens=24)),      # swing back behind: headlights in view
    (22.9, dict(tgt="night_look", dir=(0.28, 1.0, 0.03), dist=2.6, lens=24)),      # push in during the white-out
    (23.5, dict(tgt="night_look", dir=(0.28, 1.0, 0.03), dist=2.53, lens=24)),     # "So you stop." - hard ease-out
    (24.2, dict(tgt="night_look", dir=(0.28, 1.0, 0.03), dist=2.51, lens=24)),
]
CAM_DAY = [
    (24.15, dict(tgt="skull", dir=(1.0, 0.45, 0.55), dist=1.75, lens=35)),        # head, slightly behind and above
    (27.0, dict(tgt="skull", dir=(1.0, 0.36, 0.46), dist=1.15, lens=35)),         # push in on the ears
    (32.8, dict(tgt="skull", dir=(1.0, 0.30, 0.42), dist=1.05, lens=35)),
    (34.4, dict(tgt="rumen", dir=(1.0, -0.30, 0.25), dist=1.85, lens=35)),        # glide along the neck to the belly
    (37.2, dict(tgt="rumen", dir=(1.0, -0.36, 0.22), dist=1.70, lens=35)),
    (38.4, dict(tgt="neck", dir=(1.0, -0.20, 0.25), dist=2.70, lens=32)),         # pull back: food goes up the neck
    (39.6, dict(tgt="neck", dir=(1.0, -0.18, 0.25), dist=2.80, lens=32)),
    (40.6, dict(tgt="rumen", dir=(1.0, -0.35, 0.22), dist=1.75, lens=35)),        # back on the belly: car wash
    (43.3, dict(tgt="rumen", dir=(1.0, -0.40, 0.22), dist=1.80, lens=35)),
    (45.0, dict(tgt="tail", dir=(0.85, 1.0, 0.30), dist=1.25, lens=35)),          # round to the rump
    (50.3, dict(tgt="tail", dir=(0.80, 1.0, 0.36), dist=1.60, lens=35)),
    (51.3, dict(tgt="neck", dir=(1.0, 0.35, 0.40), dist=3.4, lens=30)),          # wide side view: antlers fall off          # pull back: everyone nearby
    (52.6, dict(tgt="antlers", dir=(1.0, -0.85, 0.28), dist=1.70, lens=35)),      # up to the antlers
    (57.0, dict(tgt="antlers", dir=(1.0, -0.75, 0.30), dist=1.45, lens=35)),
]
CAM_NIGHT_B = [
    (57.0, dict(tgt="night_look", dir=(0.42, 1.0, 0.08), dist=4.4, lens=24)),     # ring close: same motif as the hook
    (62.6, dict(tgt="night_look", dir=(0.36, 1.0, 0.05), dist=3.5, lens=24)),
    (66.0, dict(tgt="night_look", dir=(0.35, 1.0, 0.05), dist=3.3, lens=24)),
]
def cam_keys(t): return CAM_DAY if segment(t) == "day" else (CAM_NIGHT_A if t < CUT1 else CAM_NIGHT_B)

# ---------------- night: car, headlights, eyeshine, white-out ----------------
CAR_Y = [(0.0, -24.0), (6.0, -13.0), (14.9, -12.5), (18.0, -10.5), (24.2, -10.0),       # hook: car comes closer
         (57.0, -24.0), (62.0, -13.5), (66.0, -12.5)]                                   # ring close
HEADW = [(0.0, 1800.0), (3.0, 3800.0), (14.9, 3800.0), (17.8, 9500.0), (24.2, 9500.0),  # "way brighter"
         (57.0, 1800.0), (60.0, 3800.0), (66.0, 4200.0)]
EYESHINE = [(0.0, 0.0), (0.85, 0.0), (1.25, 140.0), (4.5, 140.0), (6.2, 22.0), (14.9, 22.0), (16.5, 160.0), (24.2, 160.0),
            (57.0, 0.0), (59.5, 40.0), (60.1, 220.0), (66.0, 220.0)]                  # eyes light up / "see too well"
WHITEOUT = [(0.0, 0.0), (18.6, 0.0), (19.9, 0.88), (22.4, 0.80), (22.95, 0.0)]          # "your vision whites out"
def idle_frozen(t): return 22.95 <= t < CUT1                                           # "So you stop."

# ---------------- x-ray segments (compositor) ----------------
# per segment: t_on, t_off (0.5 s ramps), focus group, focus2 group, morph start (organ -> object, 0.7 s)
XRAY = [
    dict(name="eye", t_on=6.45, t_off=14.9, focus="tapetum", focus2="reflector", morph=12.8),
    dict(name="ears", t_on=24.55, t_off=32.85, focus="funnels", focus2="dishes", morph=30.53),
    dict(name="belly", t_on=32.85, t_off=43.4, focus="stomach", focus2="carwash", morph=39.8),
]
def xray_state(t):
    """-> (segment dict or None, x = 0..1 x-ray strength, m = 0..1 morph)"""
    for s in XRAY:
        if s["t_on"] <= t < s["t_off"] + 0.5:
            x = ramp(t, s["t_on"]) if s["name"] != "belly" else 1.0      # ears -> belly: x-ray stays on, focus changes
            if s["name"] == "ears" and t >= s["t_off"]: x = 1.0
            if s["name"] == "belly" and t >= s["t_off"]: x = 1 - ramp(t, s["t_off"])
            if s["name"] == "eye" and t >= s["t_off"]: x = 1 - ramp(t, s["t_off"])
            m = ramp(t, s["morph"], 0.7)
            return s, x, m
    return None, 0.0, 0.0
def focus_alpha(t):
    """explained part fades in from 25 % of the switch; ears -> belly cross-fade of the focus at the hand-over"""
    s, x, m = xray_state(t)
    if s is None: return 0.0
    if s["name"] == "ears" and t >= s["t_off"]: return 1 - ramp(t, s["t_off"], 0.3)
    if s["name"] == "belly": return ramp(t, s["t_on"] + 0.25, 0.4) * (1 - ramp(t, s["t_off"], 0.5))
    return min(1.0, max(0.0, (x - 0.25) / 0.75))

# ---------------- day: animated parts (Blender) ----------------
FUNNEL_ROT = [(0.0, 0.0), (25.2, 0.0), (26.9, 1.0)]          # ears turn from forward (0) to all the way back (1)
CHAMBERS = [33.45, 33.75, 34.05, 34.35]                       # rumen, reticulum, omasum, abomasum pop in (0.3 s)
TAIL_UP = [(0.0, 0.0), (45.0, 0.0), (45.45, 1.0), (50.6, 1.0), (51.2, 0.0)]
TAIL_FLASH = [(0.0, 0.0), (45.6, 0.0), (45.8, 1.0), (46.2, 0.35), (46.5, 1.0), (46.9, 0.35), (47.3, 0.0)]
ALARM = [(0.0, 0.0), (47.05, 0.0), (47.55, 1.0), (50.6, 1.0), (51.0, 0.0)]   # car alarm unit grows out of the tail
def alarm_blink(t): return 1.0 if 47.4 <= t < 50.6 and int((t - 47.4) * 4) % 2 == 0 else 0.0
ANTLER_DROP = (51.55, 0.55)                                   # "fall off": start, fall time
ANTLER_GROW = (53.0, 1.4)                                     # "grow back": start, duration

# ---------------- 2D overlays (compositor) ----------------
LABELS = [   # Etikett (comparison) and number labels, STYLEGUIDE §12.4; anchor = per-frame screen point from Blender
    dict(t0=13.5, t1=14.95, anchor="reflector", small="YOUR EYES =", big="ROAD REFLECTORS", off=(-420, -330)),
    dict(t0=31.2, t1=32.85, anchor="dishes", small="YOUR EARS =", big="SATELLITE DISHES", off=(-520, -360)),
    dict(t0=33.95, t1=35.05, anchor="rumen", small="YOUR STOMACH", big="4 CHAMBERS", off=(-430, -420)),
    dict(t0=40.5, t1=43.3, anchor="carwash", small="YOUR STOMACH =", big="FOUR-STEP CAR WASH", off=(-470, -470)),
    dict(t0=47.6, t1=50.4, anchor="alarm", small="YOUR TAIL =", big="CAR ALARM", off=(-470, -380)),
    dict(t0=54.75, t1=56.95, anchor="antler_top", small="ANTLERS GROW", big="UP TO 1/4 IN / DAY", off=(-420, 60)),
]
RAY = (8.15, 10.75)          # light ray into the eye and back out ("bounces light back through a second time")
GLOW = (10.95, 12.8)         # eyes glow: halo pulse on the explained part
WAVES = (27.35, 30.15)       # sound arcs from behind into the ear
BACTERIA = (35.1, 37.0)      # dots swarming in the rumen
CUD = (37.3, 39.4)           # food goes up the neck to the mouth and is chewed again
RINGS = (48.6, 50.4)         # alarm rings: everyone nearby gets the message
ENDCARD = 62.56              # question starts 62.66; end card from here to the end (STYLEGUIDE §11b)
QUESTION = "Which animal should I take apart next?"
