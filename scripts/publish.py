"""Publish today's queued post (JST) to Instagram via the Graph API.

Queue layout:
  queue/YYYY-MM-DD/post.json   {"caption": "...", "slides": ["1.jpg", "2.jpg", ...]}
  queue/YYYY-MM-DD/1.jpg ...    JPEG, 1080x1350 recommended (all slides same ratio)
After publishing, queue/YYYY-MM-DD/published.json is written (media id, time).

Modes (first argument):
  check            verify the token can read the account (publishes nothing)
  publish [DATE]   publish the post for DATE (default: today in JST)

The token comes from the IG_ACCESS_TOKEN environment variable and is never printed.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

GRAPH = "https://graph.facebook.com/v25.0"
IG_USER_ID = "17841412839351689"  # @dev_dougubako
REPO_RAW = "https://raw.githubusercontent.com/taiki-fukuda/dougubako-content/main"
JST = timezone(timedelta(hours=9))


def token():
    t = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not t:
        sys.exit("IG_ACCESS_TOKEN is not set")
    return t


def call(method, path, params):
    params = dict(params, access_token=token())
    data = urllib.parse.urlencode(params).encode()
    url = f"{GRAPH}/{path}"
    if method == "GET":
        req = urllib.request.Request(f"{url}?{data.decode()}")
    else:
        req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            err = json.load(e).get("error", {})
            msg = f"{err.get('type')}: {err.get('message')} (code {err.get('code')})"
        except Exception:
            msg = f"HTTP {e.code}"
        sys.exit(f"Graph API error on {method} {path.split('?')[0]}: {msg}")


def wait_ready(container_id, label):
    for _ in range(30):
        st = call("GET", container_id, {"fields": "status_code"}).get("status_code")
        if st == "FINISHED":
            return
        if st in ("ERROR", "EXPIRED"):
            sys.exit(f"{label}: container status {st}")
        time.sleep(5)
    sys.exit(f"{label}: container not ready in time")


def check():
    me = call("GET", IG_USER_ID, {"fields": "username,media_count"})
    print(f"OK: @{me.get('username')} (posts: {me.get('media_count')})")


def publish(date):
    folder = os.path.join("queue", date)
    post_path = os.path.join(folder, "post.json")
    done_path = os.path.join(folder, "published.json")
    if not os.path.exists(post_path):
        print(f"No post queued for {date}. Nothing to do.")
        return
    if os.path.exists(done_path):
        print(f"{date} is already published. Nothing to do.")
        return
    post = json.load(open(post_path, encoding="utf-8"))
    caption = post["caption"]
    slides = post["slides"]
    urls = [f"{REPO_RAW}/queue/{date}/{s}" for s in slides]
    for s in slides:
        if not os.path.exists(os.path.join(folder, s)):
            sys.exit(f"Missing image {s}")

    if len(urls) == 1:
        cid = call("POST", f"{IG_USER_ID}/media", {"image_url": urls[0], "caption": caption})["id"]
        wait_ready(cid, "image")
    else:
        children = []
        for i, u in enumerate(urls, 1):
            c = call("POST", f"{IG_USER_ID}/media", {"image_url": u, "is_carousel_item": "true"})["id"]
            wait_ready(c, f"slide {i}")
            children.append(c)
        cid = call("POST", f"{IG_USER_ID}/media",
                   {"media_type": "CAROUSEL", "children": ",".join(children), "caption": caption})["id"]
        wait_ready(cid, "carousel")

    media_id = call("POST", f"{IG_USER_ID}/media_publish", {"creation_id": cid})["id"]
    json.dump({"media_id": media_id, "published_at": datetime.now(JST).isoformat()},
              open(done_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"Published {date}: {len(urls)} image(s)")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "publish"
    if mode == "check":
        check()
    elif mode == "publish":
        d = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] else datetime.now(JST).strftime("%Y-%m-%d")
        publish(d)
    else:
        sys.exit("usage: publish.py check | publish [YYYY-MM-DD]")
