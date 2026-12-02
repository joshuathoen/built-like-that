"""Read-only topic research (public YouTube search via yt-dlp, no login). Same method as CHANNEL.md 07.11.2026:
search queries per topic, keep Shorts <= 75 s, channel median from that channel's last 30 Shorts (>= 4 needed),
multiple = views / channel median. Score = 2*(Shorts >= 1M) + 3*(outliers >= 2x) + median views / 100k.
usage: python3 tools/topic_research.py TOPICS.json OUTDIR      TOPICS.json: {"topic": ["query", ...], ...}"""
import sys, json, os, subprocess, statistics
from concurrent.futures import ThreadPoolExecutor
topics = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
def ytdlp(url, end=None):
    cmd = ["yt-dlp", "--flat-playlist", "-J", "--no-warnings"] + (["--playlist-end", str(end)] if end else []) + [url]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        return json.loads(r.stdout).get("entries", []) or []
    except Exception: return []
cache = os.path.join(out, "search.json"); S = json.load(open(cache)) if os.path.exists(cache) else {}
jobs = [q for qs in topics.values() for q in qs if q not in S]
with ThreadPoolExecutor(6) as ex:
    for q, ents in zip(jobs, ex.map(lambda q: ytdlp(f"ytsearch30:{q}"), jobs)):
        S[q] = [dict(id=e.get("id"), title=e.get("title"), views=e.get("view_count"), dur=e.get("duration"),
                     channel=e.get("channel") or e.get("uploader"), cid=e.get("channel_id")) for e in ents]
json.dump(S, open(cache, "w"))
shorts = {}
for t, qs in topics.items():
    seen = {}
    for q in qs:
        for e in S.get(q, []):
            if e["id"] and e["views"] and e["dur"] and e["dur"] <= 75: seen[e["id"]] = dict(e, topic=t)
    shorts[t] = list(seen.values())
ccache = os.path.join(out, "channels.json"); CM = json.load(open(ccache)) if os.path.exists(ccache) else {}
need = sorted({e["cid"] for v in shorts.values() for e in v if e["cid"] and e["views"] >= 50000 and e["cid"] not in CM})
def chan(cid):
    ents = ytdlp(f"https://www.youtube.com/channel/{cid}/shorts", end=30)[:30]
    v = [e.get("view_count") for e in ents if e.get("view_count")]
    return cid, (statistics.median(v) if len(v) >= 4 else None, len(v))
with ThreadPoolExecutor(6) as ex:
    for i, (cid, res) in enumerate(ex.map(chan, need)):
        CM[cid] = res
        if i % 20 == 0: json.dump(CM, open(ccache, "w")); print("channels", i, len(need), flush=True)
json.dump(CM, open(ccache, "w"))
rows = []
for t, v in shorts.items():
    mult = []
    for e in v:
        m = CM.get(e["cid"], [None])[0]
        if m: e["mult"] = round(e["views"] / m, 1); mult.append(e)
    med = statistics.median([e["views"] for e in v]) if v else 0
    outl = [e for e in mult if e["mult"] >= 2]; big = [e for e in v if e["views"] >= 1_000_000]
    best = max(outl, key=lambda e: e["views"], default=None)
    rows.append(dict(topic=t, n=len(v), m1=len(big), outliers=len(outl), median=int(med),
                     score=round(2 * len(big) + 3 * len(outl) + med / 100000, 1),
                     best=(f'{best["mult"]}x "{best["title"][:60]}" ({best["channel"]}, {best["views"]:,})' if best else "-")))
rows.sort(key=lambda r: -r["score"])
json.dump(dict(rows=rows, shorts=shorts), open(os.path.join(out, "ranking.json"), "w"), indent=1)
collected = [dict(channel=e["channel"], title=e["title"], views=e["views"], url=f"https://youtu.be/{e['id']}", duration=e["dur"]) for v in shorts.values() for e in v]
json.dump(collected, open(os.path.join(out, "collected.json"), "w"))
for r in rows: print(r)
