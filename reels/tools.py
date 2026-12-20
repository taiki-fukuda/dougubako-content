"""Helpers for making reels from free stock footage (Mixkit, free for commercial use, no credit needed).

  python3 reels/tools.py search TAG [TAG ...]        list videos on mixkit.co/free-stock-video/<tag>/ (id, title, size)
  python3 reels/tools.py sheet OUT.jpg ID [ID ...]    contact sheet of thumbnails to look at before choosing
  python3 reels/tools.py get ID NAME START DUR [X]   download, cut and crop to 1080x1920 -> reels/public/work/NAME.mp4
                                                     X = horizontal crop position 0..1 for landscape clips (0.5 = centre)
  python3 reels/tools.py frame NAME SEC OUT.jpg      still from a prepared clip (check the crop)
  python3 reels/tools.py used [DAYS]                 clip ids used in the last DAYS days (default 14) - do not reuse them
  python3 reels/tools.py log DATE FORMAT STYLES BGM IDS TOPIC   append to reels/history.json after a reel is made
                                                     (STYLES and IDS comma separated)
Downloads are cached in reels/.cache (git-ignored). Mixkit licence: https://mixkit.co/license/#videoFree
"""
import json
import os
import re
import subprocess
import sys
import urllib.request
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, ".cache")
WORK = os.path.join(HERE, "public", "work")
HIST = os.path.join(HERE, "history.json")
UA = {"User-Agent": "Mozilla/5.0"}


def fetch(url, out=None):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read()
    if out:
        with open(out, "wb") as f:
            f.write(data)
    return data


def search(tags):
    seen = set()
    for tag in tags:
        for page in (1, 2):
            url = f"https://mixkit.co/free-stock-video/{tag}/" + (f"?page={page}" if page > 1 else "")
            try:
                html = fetch(url).decode("utf-8", "ignore")
            except Exception as e:
                print(f"# {url}: {e}")
                break
            items = {}
            for blk in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', html, re.S):
                try:
                    data = json.loads(blk)
                except Exception:
                    continue
                for node in data.get("@graph", [data]) if isinstance(data, dict) else data:
                    if isinstance(node, dict) and node.get("@type") == "VideoObject":
                        m = re.search(r"/(\d+)/", node.get("contentUrl", ""))
                        if m:
                            items[m.group(1)] = (node.get("name", ""), node.get("contentUrl"))
            for vid in re.findall(r"assets\.mixkit\.co/videos/(\d+)/\1-360\.mp4", html):
                items.setdefault(vid, ("", f"https://assets.mixkit.co/videos/{vid}/{vid}-1080.mp4"))
            for vid, (name, _) in items.items():
                if vid not in seen:
                    seen.add(vid)
                    print(f"{vid}\t{tag}\t{name}")


def thumb(vid):
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, f"{vid}-thumb.jpg")
    if not os.path.exists(p):
        for u in (f"https://assets.mixkit.co/videos/{vid}/{vid}-thumb-720-0.jpg",
                  f"https://assets.mixkit.co/videos/{vid}/{vid}-thumb-360-0.jpg"):
            try:
                fetch(u, p)
                break
            except Exception:
                continue
    return p if os.path.exists(p) else None


def sheet(out, ids):
    from PIL import Image, ImageDraw
    tiles = []
    for v in ids:
        p = thumb(v)
        im = Image.open(p).convert("RGB") if p else Image.new("RGB", (360, 202), "gray")
        im.thumbnail((360, 360))
        tiles.append((v, im))
    cols = 4
    w, h = 360, max(t.height for _, t in tiles) + 24
    rows = (len(tiles) + cols - 1) // cols
    S = Image.new("RGB", (cols * w, rows * h), "white")
    d = ImageDraw.Draw(S)
    for i, (v, im) in enumerate(tiles):
        x, y = (i % cols) * w, (i // cols) * h
        S.paste(im, (x, y + 24))
        d.text((x + 4, y + 4), v, fill="black")
    S.save(out, quality=85)
    print(out)


def source(vid):
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, f"{vid}.mp4")
    if os.path.exists(p) and os.path.getsize(p) > 10000:
        return p
    for q in ("1080", "720"):
        try:
            fetch(f"https://assets.mixkit.co/videos/{vid}/{vid}-{q}.mp4", p)
            return p
        except Exception:
            continue
    sys.exit(f"could not download {vid} (newer Mixkit items may need the contentUrl printed by search: pass it instead of the id)")


def get(vid, name, start, dur, x=0.5):
    src = fetch_url(vid) if vid.startswith("http") else source(vid)
    os.makedirs(WORK, exist_ok=True)
    w, h = map(int, subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                             "stream=width,height", "-of", "csv=p=0", src]).decode().strip().split(",")[:2])
    if w / h > 1080 / 1920:
        vf = f"scale=-2:1920,crop=1080:1920:(iw-1080)*{x}:0"
    else:
        vf = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920"
    out = os.path.join(WORK, f"{name}.mp4")
    tmp = out + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(start), "-t", str(dur), "-i", src, "-vf", vf + ",setsar=1,fps=30",
                    "-an", "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp], check=True)
    os.replace(tmp, out)
    print(f"work/{name}.mp4  (from {vid}, {start}s +{dur}s)")


def fetch_url(url):
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, re.sub(r"[^A-Za-z0-9]+", "_", url)[-80:] + ".mp4")
    if not os.path.exists(p):
        fetch(url, p)
    return p


def frame(name, sec, out):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(sec), "-i", os.path.join(WORK, f"{name}.mp4"),
                    "-frames:v", "1", "-vf", "scale=360:-1", out], check=True)
    print(out)


def hist():
    return json.load(open(HIST, encoding="utf-8")) if os.path.exists(HIST) else []


def used(days=14):
    since = (date.today() - timedelta(days=days)).isoformat()
    ids = sorted({i for h in hist() if h["date"] >= since for i in h.get("clips", [])})
    print(",".join(ids))


def log(d, fmt, styles, bgm, ids, topic):
    h = hist()
    h.append({"date": d, "format": fmt, "styles": styles.split(","), "bgm": bgm, "clips": ids.split(","), "topic": topic})
    json.dump(h, open(HIST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"logged {d}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    cmd = a[0]
    if cmd == "search":
        search(a[1:])
    elif cmd == "sheet":
        sheet(a[1], a[2:])
    elif cmd == "get":
        get(a[1], a[2], float(a[3]), float(a[4]), float(a[5]) if len(a) > 5 else 0.5)
    elif cmd == "frame":
        frame(a[1], float(a[2]), a[3])
    elif cmd == "used":
        used(int(a[1]) if len(a) > 1 else 14)
    elif cmd == "log":
        log(*a[1:7])
    else:
        sys.exit(__doc__)
