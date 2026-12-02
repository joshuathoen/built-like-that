"""Start N Blender render jobs in parallel on one frame range and wait for them (macOS and Windows).
Replaces the hand-started background jobs (`blender ... &` in zsh), which do not exist in PowerShell.

usage: python tools/render_parallel.py SCENE.py OUTDIR F0 F1 [--jobs 3] [--step 1] [--env KEY=VAL ...] [--dry]
  e.g. python tools/render_parallel.py set/scenes/deer_draft1.py output/deer_d1/frames 0 1979 --jobs 3 --env SETV=night --env SAMPLES=16
The range is split into JOBS contiguous parts; each part runs
  <blender> -b -P SCENE.py -- OUTDIR f0 f1 [STEP]
(the argument convention of set/scenes/deer_draft1.py). Blender comes from config.local.json ("blender").
Logs: OUTDIR/../logs/<scene>_<f0>-<f1>.log. The scenes skip existing frames, so a re-run resumes.
Job count: config.local.json "render_jobs" (default 3). On the RTX 5070 (12 GB) 2-3 Eevee jobs at 1080x1920 fit;
more jobs only help while the GPU is not fully loaded (watch with nvidia-smi)."""
import sys, os, subprocess, time, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import projcfg

ap = argparse.ArgumentParser()
ap.add_argument("scene"); ap.add_argument("outdir"); ap.add_argument("f0", type=int); ap.add_argument("f1", type=int)
ap.add_argument("--jobs", type=int, default=int(projcfg.setting("render_jobs", 3)))
ap.add_argument("--step", type=int, default=1)
ap.add_argument("--env", action="append", default=[], help="KEY=VAL passed to Blender (repeatable)")
ap.add_argument("--dry", action="store_true", help="only print the commands")
a = ap.parse_args()

os.chdir(projcfg.ROOT)                       # all relative paths are relative to the project root
blender = projcfg.blender()
outdir = os.path.abspath(a.outdir); os.makedirs(outdir, exist_ok=True)
logdir = os.path.join(os.path.dirname(outdir), "logs"); os.makedirs(logdir, exist_ok=True)
env = dict(os.environ)
for kv in a.env:
    k, v = kv.split("=", 1); env[k] = v

n = a.f1 - a.f0 + 1; jobs = max(1, min(a.jobs, n))
parts, s = [], a.f0
for j in range(jobs):
    size = n // jobs + (1 if j < n % jobs else 0); parts.append((s, s + size - 1)); s += size

tag = os.path.splitext(os.path.basename(a.scene))[0]
procs = []
for f0, f1 in parts:
    cmd = [blender, "-b", "-P", a.scene, "--", outdir, str(f0), str(f1)] + ([str(a.step)] if a.step != 1 else [])
    log = os.path.join(logdir, f"{tag}_{f0}-{f1}.log")
    print("start", f0, f1, "->", log, flush=True)
    if a.dry:
        print("   ", subprocess.list2cmdline(cmd)); continue
    fh = open(log, "w", encoding="utf-8", errors="replace")
    procs.append((f0, f1, subprocess.Popen(cmd, stdout=fh, stderr=subprocess.STDOUT, env=env), fh))

t0 = time.time()
try:
    while any(p.poll() is None for _, _, p, _ in procs):
        time.sleep(10)
except KeyboardInterrupt:
    for _, _, p, _ in procs: p.terminate()
    sys.exit("stopped (frames already written are kept; re-run resumes)")
bad = 0
for f0, f1, p, fh in procs:
    fh.close(); print(f"part {f0}-{f1}: exit {p.returncode}")
    bad += p.returncode != 0
print(f"done in {(time.time() - t0) / 60:.1f} min, {bad} failed part(s)")
sys.exit(1 if bad else 0)
