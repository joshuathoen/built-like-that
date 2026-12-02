"""Machine-specific tool paths for this project (macOS and Windows).

Every script finds ffmpeg, ffprobe, Blender, qaac and the VoiceStudio Python through this module instead of
hard-coded paths. Lookup order for each tool:
  1. config.local.json in the project root (not in git; copy config.example.json)
  2. environment variable (FFMPEG, FFPROBE, BLENDER, QAAC, VOICESTUDIO_PY)
  3. the PATH (shutil.which)
  4. the usual install location of the platform
Relative paths in config.local.json are relative to the project root.

usage:  python tools/projcfg.py            # print the resolved paths
        python tools/projcfg.py blender    # print one path (for shell scripts)
In Blender's Python this module is importable too (it only uses the standard library)."""
import os, sys, json, glob, shutil, platform

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IS_WIN, IS_MAC = sys.platform == "win32", sys.platform == "darwin"


def _load():
    p = os.path.join(ROOT, "config.local.json")
    if not os.path.exists(p):
        return {}
    with open(p, encoding="utf-8") as f:
        return json.load(f)


CFG = _load()


def _abs(p):
    p = os.path.expanduser(os.path.expandvars(p))
    return p if os.path.isabs(p) else os.path.join(ROOT, p)


def _blender_defaults():
    if IS_MAC:
        return ["/Applications/Blender.app/Contents/MacOS/Blender"]
    if IS_WIN:
        pf = os.environ.get("ProgramFiles", r"C:\Program Files")
        return sorted(glob.glob(os.path.join(pf, "Blender Foundation", "Blender *", "blender.exe")), reverse=True)
    return []


def _ffmpeg_defaults(name):
    if IS_MAC:
        return [f"/opt/homebrew/bin/{name}", f"/usr/local/bin/{name}"]
    if IS_WIN:
        exe = name + ".exe"
        local = os.environ.get("LOCALAPPDATA", "")
        return glob.glob(os.path.join(local, "Microsoft", "WinGet", "Packages", "Gyan.FFmpeg*", "*", "bin", exe)) + \
               [os.path.join(r"C:\ffmpeg\bin", exe)]
    return []


def _vs_defaults():
    if IS_MAC:
        return [os.path.expanduser("~/Library/Application Support/VoiceStudio/runtime/project/.venv/bin/python")]
    return []


def tool(key, env, which, defaults=(), required=True):
    """Resolve one tool path; returns None if not required and not found."""
    v = CFG.get(key) or os.environ.get(env)
    if v:
        p = _abs(v)
        if os.path.exists(p) or shutil.which(v):
            return p if os.path.exists(p) else shutil.which(v)
        sys.exit(f"projcfg: {key} = {v!r} (config.local.json / ${env}) does not exist")
    if which:
        w = shutil.which(which)
        if w:
            return w
    for d in defaults:
        if os.path.exists(d):
            return d
    if required:
        sys.exit(f"projcfg: {key} not found. Set it in config.local.json (see config.example.json) or ${env}.")
    return None


def ffmpeg(): return tool("ffmpeg", "FFMPEG", "ffmpeg", _ffmpeg_defaults("ffmpeg"))
def ffprobe(): return tool("ffprobe", "FFPROBE", "ffprobe", _ffmpeg_defaults("ffprobe"))
def blender(): return tool("blender", "BLENDER", "blender", _blender_defaults())
def qaac(): return tool("qaac", "QAAC", "qaac64" if IS_WIN else "qaac", required=False)
def voicestudio_python(): return tool("voicestudio_python", "VOICESTUDIO_PY", None, _vs_defaults(), required=False)
def setting(key, default=None): return CFG.get(key, default)


# Module-level names used by the tools (resolved on import). Falls back to the bare name so that a missing
# ffmpeg only fails when it is actually called, with the usual "file not found" error.
FFMPEG = tool("ffmpeg", "FFMPEG", "ffmpeg", _ffmpeg_defaults("ffmpeg"), required=False) or "ffmpeg"
FFPROBE = tool("ffprobe", "FFPROBE", "ffprobe", _ffmpeg_defaults("ffprobe"), required=False) or "ffprobe"


if __name__ == "__main__":
    names = {"ffmpeg": ffmpeg, "ffprobe": ffprobe, "blender": blender, "qaac": qaac, "voicestudio_python": voicestudio_python}
    if len(sys.argv) > 1:
        print(names[sys.argv[1]]() or "")
    else:
        print("platform     ", platform.platform())
        print("project root ", ROOT)
        print("config       ", os.path.join(ROOT, "config.local.json"), "(found)" if CFG else "(missing, using defaults)")
        for k, fn in names.items():
            try:
                print(f"{k:13}", fn() or "-")
            except SystemExit as e:
                print(f"{k:13}", "MISSING:", e)
