"""Free photos for carousels (commercial use OK, no credit needed).

  python3 scripts/photos.py pakutaso WORD [N]      search ぱくたそ (pakutaso.com), prints page URL + title (N pages, default 12)
  python3 scripts/photos.py get URL OUT.jpg         download a photo:
                                                    - a pakutaso page URL (https://www.pakutaso.com/....html), or
                                                    - an Unsplash image URL (https://images.unsplash.com/photo-...)
                                                      found with WebSearch / WebFetch on unsplash.com (not Unsplash+ / premium)
  python3 scripts/photos.py sheet OUT.jpg IMG...    contact sheet of downloaded photos to look at

Rules (see FORMATS.md): never use manufacturers' product photos, logos or other people's posts.
Pakutaso terms: https://www.pakutaso.com/userpolicy.html  Unsplash licence: https://unsplash.com/license
Do not use photos of people in a way that suggests they endorse a product.
"""
import os
import re
import sys
import urllib.parse
import urllib.request

UA = {"User-Agent": "Mozilla/5.0"}
CACHE = "/tmp/photos_cache"


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read()


def pakutaso(word, n=12):
    q = urllib.parse.quote(word)
    html = fetch(f"https://www.pakutaso.com/search.html?search={q}").decode("utf-8", "ignore")
    pages = list(dict.fromkeys(re.findall(r'href="(https://www\.pakutaso\.com/\d+post-\d+\.html)"', html)))[:n]
    for p in pages:
        try:
            h = fetch(p).decode("utf-8", "ignore")
            t = re.search(r"<title>([^<]+)", h)
            print(p + "\t" + (t.group(1).split(" - ")[0] if t else ""))
        except Exception as e:
            print(p + "\t(" + str(e) + ")")


def get(url, out):
    if "pakutaso.com" in url and url.endswith(".html"):
        h = fetch(url).decode("utf-8", "ignore")
        imgs = re.findall(r"https://www\.pakutaso\.com/shared/img/thumb/[^\"']+_TP_V\.jpg", h)
        if not imgs:
            sys.exit("no image found on the page")
        url = imgs[0]
    elif "images.unsplash.com" in url:
        base = url.split("?")[0]
        url = base + "?w=1600&q=85&fm=jpg"
    data = fetch(url)
    with open(out, "wb") as f:
        f.write(data)
    from PIL import Image
    im = Image.open(out)
    print(f"{out} {im.size[0]}x{im.size[1]}")


def sheet(out, paths):
    from PIL import Image, ImageDraw
    tiles = []
    for p in paths:
        im = Image.open(p).convert("RGB")
        im.thumbnail((360, 360))
        tiles.append((os.path.basename(p), im))
    w, h = 360, max(t.height for _, t in tiles) + 24
    cols = 4
    S = Image.new("RGB", (cols * w, ((len(tiles) + cols - 1) // cols) * h), "white")
    d = ImageDraw.Draw(S)
    for i, (n, im) in enumerate(tiles):
        x, y = (i % cols) * w, (i // cols) * h
        S.paste(im, (x, y + 24))
        d.text((x + 4, y + 4), n, fill="black")
    S.save(out, quality=85)
    print(out)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == "pakutaso":
        pakutaso(a[1], int(a[2]) if len(a) > 2 else 12)
    elif a[0] == "get":
        get(a[1], a[2])
    elif a[0] == "sheet":
        sheet(a[1], a[2:])
    else:
        sys.exit(__doc__)
