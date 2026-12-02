"""Encode the final master audio to AAC without overshooting the true-peak ceiling (macOS and Windows).
Replaces the hand-run `afconvert` step (macOS only). The pilot showed ffmpeg's built-in `aac` encoder
overshooting a -1.7 dBTP master to +3.5 dBTP, so after encoding the true peak is measured and, if it is above
--tp, the input gain is lowered by the overshoot and the encode is repeated (max 4 passes).

Encoder (config.local.json "aac_encoder", or --enc):
  auto     macOS: ffmpeg aac_at (Apple AudioToolbox = the afconvert encoder); Windows: qaac if found, else ffmpeg aac
  aac_at   ffmpeg -c:a aac_at        (macOS only)
  qaac     qaac64 --tvbr             (Windows; needs Apple's CoreAudioToolbox, same encoder as afconvert)
  fdk      ffmpeg -c:a libfdk_aac    (only in self-built "nonfree" ffmpeg)
  ffmpeg   ffmpeg -c:a aac           (always available; relies on the peak check)

usage: python tools/master_aac.py MASTER.wav OUT.m4a [--tp -1.5] [--bitrate 256k] [--enc auto]
       python tools/master_aac.py MASTER.wav OUT.mp4 --video PICTURE.mp4    # mux: copy the video stream, add the AAC"""
import sys, os, re, subprocess, argparse, tempfile, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import projcfg
from projcfg import FFMPEG

ap = argparse.ArgumentParser()
ap.add_argument("master"); ap.add_argument("out")
ap.add_argument("--video"); ap.add_argument("--tp", type=float, default=-1.5)
ap.add_argument("--bitrate", default="256k"); ap.add_argument("--enc", default=projcfg.setting("aac_encoder", "auto"))
a = ap.parse_args()


def ffmpeg_has(enc):
    r = subprocess.run([FFMPEG, "-hide_banner", "-encoders"], capture_output=True, text=True)
    return re.search(rf"\s{re.escape(enc)}\s", r.stdout) is not None


enc = a.enc
if enc == "auto":
    if projcfg.IS_MAC and ffmpeg_has("aac_at"): enc = "aac_at"
    elif projcfg.qaac(): enc = "qaac"
    elif ffmpeg_has("libfdk_aac"): enc = "fdk"
    else: enc = "ffmpeg"
print("encoder:", enc, flush=True)


def true_peak(path):
    r = subprocess.run([FFMPEG, "-hide_banner", "-nostats", "-i", path, "-map", "0:a:0", "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", r.stderr)
    lufs = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    return float(m[-1]), (float(lufs[-1]) if lufs else None)


def encode(gain_db, dst):
    kbps = int(a.bitrate.rstrip("k"))
    if enc == "qaac":
        tmp = dst + ".gain.wav"
        subprocess.run([FFMPEG, "-v", "error", "-y", "-i", a.master, "-af", f"volume={gain_db}dB", "-c:a", "pcm_f32le", tmp], check=True)
        subprocess.run([projcfg.qaac(), "--cvbr", str(kbps), "--quality", "2", "-o", dst, tmp], check=True, capture_output=True)
        os.remove(tmp); return
    codec = {"aac_at": ["-c:a", "aac_at", "-aac_at_mode", "cvbr"], "fdk": ["-c:a", "libfdk_aac"], "ffmpeg": ["-c:a", "aac"]}[enc]
    subprocess.run([FFMPEG, "-v", "error", "-y", "-i", a.master, "-af", f"volume={gain_db}dB", *codec, "-b:a", a.bitrate, dst], check=True)


work = tempfile.mkdtemp()
aac = os.path.join(work, "master.m4a")
gain = 0.0
for it in range(4):
    encode(gain, aac)
    tp, lufs = true_peak(aac)
    print(f"pass {it + 1}: gain {gain:+.2f} dB -> {tp:+.2f} dBTP, {lufs} LUFS", flush=True)
    if tp <= a.tp: break
    gain -= (tp - a.tp) + 0.1
else:
    print("WARNING: true peak still above", a.tp)

if a.video:
    subprocess.run([FFMPEG, "-v", "error", "-y", "-i", a.video, "-i", aac, "-map", "0:v:0", "-map", "1:a:0", "-c", "copy",
                    "-movflags", "+faststart", "-shortest", a.out], check=True)
else:
    shutil.copyfile(aac, a.out)
shutil.rmtree(work)
print("WROTE", a.out)
