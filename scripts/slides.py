"""Carousel slide renderer with several layouts and colour themes.

Usage (from Python):
    from slides import render
    render(out_dir, [ {"layout": "cover", "theme": "dark", ...}, ... ])

Each slide is a dict with "layout" and "theme" (default "cream") plus layout fields:

  cover      kicker, title (str, auto-wrapped), sub
  statement  head (str), accent (str, 2nd line in accent colour), body (list[str])
  stat       big (str, 1-4 chars), label (str), sub (str, optional)
  compare    title, left {"head","items"}, right {"head","items"}     (NG / OK style)
  code       title, lines (list[str]; "# " comment, "+ " added, "- " removed), note
  steps      title, steps (list of str or (str, str)), note
  checklist  title, items (list[str]), note
  cta        question, sub, handle, source
  --- photo layouts (image = path to a JPEG/PNG; use free photos, see scripts/photos.py) ---
  photo      image, kicker, title, sub, pos ("bottom" | "top")          full-bleed photo cover
  catalog    image, brand, name, price, desc, tag                       photo on top, info card below
  callout    image, title, labels [{"x","y","name","text"}]             labelled boxes on a desk photo
  editorial  image, point, head, caption, body                          magazine: rounded photo + colour band
  numbered   num, title_en, title, image, desc                          "01 Goodnotes" notebook style

Themes: cream (default), dark, orange.  Use at least 3 different layouts and
2 different themes in one post; never repeat the same layout on neighbouring slides.
Output: <out_dir>/1.jpg ... N.jpg (1080x1350).
"""
import math
import os
import shutil
import subprocess

import cairocffi as cairo
from PIL import Image

W, H = 1080, 1350
FONT = "Noto Sans CJK JP"
HAND = "Klee One"   # handwriting-like font for photo layouts (installed from reels/public/fonts)


def _install_fonts():
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "reels", "public", "fonts")
    dst = os.path.expanduser("~/.local/share/fonts")
    if not os.path.isdir(src):
        return
    os.makedirs(dst, exist_ok=True)
    new = False
    for f in os.listdir(src):
        if f.endswith(".ttf") and not os.path.exists(os.path.join(dst, f)):
            shutil.copy(os.path.join(src, f), dst)
            new = True
    if new:
        subprocess.run(["fc-cache", "-f"], capture_output=True)


_install_fonts()
PAD = 80

THEMES = {
    "cream":  dict(bg=(0xF7, 0xF1, 0xE6), fg=(0x24, 0x2A, 0x33), accent=(0xE8, 0x7A, 0x2E),
                   muted=(0x6B, 0x6F, 0x76), card=(0xFF, 0xFF, 0xFF), bar=(0xE8, 0x7A, 0x2E)),
    "dark":   dict(bg=(0x1E, 0x23, 0x2B), fg=(0xF7, 0xF1, 0xE6), accent=(0xF2, 0x9A, 0x55),
                   muted=(0x9A, 0xA0, 0xA8), card=(0x2A, 0x31, 0x3B), bar=(0xF2, 0x9A, 0x55)),
    "orange": dict(bg=(0xE8, 0x7A, 0x2E), fg=(0x24, 0x2A, 0x33), accent=(0xFF, 0xF4, 0xE6),
                   muted=(0x5A, 0x3A, 0x1E), card=(0xF7, 0xF1, 0xE6), bar=(0x24, 0x2A, 0x33)),
}


def rgb(t):
    return tuple(v / 255 for v in t)


def setf(c, size, bold=True, face=None):
    c.select_font_face(face or FONT, cairo.FONT_SLANT_NORMAL,
                       cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)


def tw(c, s, size, bold=True):
    setf(c, size, bold)
    return c.text_extents(s)[4]


NO_START = set("、。，．・：；？！）」』】〕ー）,.:;?!)]}")


def wrap(c, s, size, bold, maxw):
    """Wrap by measured width. "\n" forces a break; punctuation never starts a line."""
    out = []
    for part in s.split("\n"):
        cur = ""
        for ch in part:
            if tw(c, cur + ch, size, bold) > maxw and cur:
                if ch in NO_START:
                    cur += ch
                    out.append(cur)
                    cur = ""
                else:
                    out.append(cur)
                    cur = ch
            else:
                cur += ch
        if cur:
            out.append(cur)
    return out


def text(c, s, x, y, size, color, bold=True, align="left"):
    setf(c, size, bold)
    c.set_source_rgb(*rgb(color))
    w = c.text_extents(s)[4]
    if align == "center":
        x = x - w / 2
    elif align == "right":
        x = x - w
    assert x >= 0 and x + w <= W - 40, f"text overflows: {s!r} ({x:.0f}+{w:.0f})"
    c.move_to(x, y)
    c.show_text(s)
    return w


def para(c, s, x, y, size, color, bold=False, maxw=W - 2 * PAD, lh=1.55):
    for ln in wrap(c, s, size, bold, maxw):
        text(c, ln, x, y, size, color, bold)
        y += size * lh
    return y


def rrect(c, x, y, w, h, r, color):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    c.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    c.close_path()
    c.set_source_rgb(*rgb(color))
    c.fill()


def circle(c, x, y, r, color, alpha=1.0):
    c.set_source_rgba(*rgb(color), alpha)
    c.arc(x, y, r, 0, 2 * math.pi)
    c.fill()


def footer(c, th, page, total, dots=True):
    text(c, "エンジニアの道具箱", PAD, H - 62, 28, th["muted"])
    if dots:
        x = W - PAD
        for i in range(total, 0, -1):
            r = 9 if i == page else 6
            circle(c, x - r, H - 73, r, th["fg"] if i == page else th["muted"], 1.0 if i == page else 0.45)
            x -= 30


def title_block(c, th, s, y=210, size=72, maxw=W - 2 * PAD):
    for ln in wrap(c, s, size, True, maxw):
        text(c, ln, PAD, y, size, th["fg"])
        y += size * 1.3
    return y


# ---------------------------------------------------------------- layouts
def cover(c, th, d):
    circle(c, W - 60, H - 260, 380, th["accent"], 0.16)
    circle(c, W - 60, H - 260, 240, th["accent"], 0.16)
    text(c, d.get("kicker", ""), PAD, 280, 44, th["accent"])
    for size in (112, 100, 92, 84, 76):
        lines = wrap(c, d["title"], size, True, W - 2 * PAD - 20)
        if len(lines) <= 5 and all(tw(c, ln, size, True) <= W - 2 * PAD for ln in lines):
            break
    y = 450
    for ln in lines:
        text(c, ln, PAD, y, size, th["fg"])
        y += size * 1.28
    c.set_source_rgb(*rgb(th["accent"]))
    c.rectangle(PAD, y + 10, 160, 12)
    c.fill()
    if d.get("sub"):
        text(c, d["sub"], PAD, y + 110, 40, th["muted"], False)


def statement(c, th, d):
    text(c, "“", W - 200, 330, 420, th["accent"])  # decorative quote mark
    y = 330
    text(c, d["head"], PAD, y, 84, th["fg"])
    y += 120
    if d.get("accent"):
        text(c, d["accent"], PAD, y, 84, th["accent"])
        y += 70
    c.set_source_rgb(*rgb(th["accent"]))
    c.rectangle(PAD, y, 160, 12)
    c.fill()
    y += 110
    for b in d.get("body", []):
        y = para(c, b, PAD, y, 46, th["fg"], False)


def stat(c, th, d):
    big = d["big"]
    size = 420 if len(big) <= 2 else 300 if len(big) == 3 else 220
    text(c, big, PAD - 10, 600, size, th["accent"])
    y = 800
    for ln in wrap(c, d["label"], 64, True, W - 2 * PAD):
        text(c, ln, PAD, y, 64, th["fg"])
        y += 90
    if d.get("sub"):
        para(c, d["sub"], PAD, y + 30, 40, th["muted"], False)


def compare(c, th, d):
    title_block(c, th, d["title"], 210, 66)
    col_w, gap = 440, 40
    top, hh = 400, 560
    for i, key in enumerate(("left", "right")):
        side = d[key]
        x = PAD + i * (col_w + gap)
        good = i == 1 and not d.get("neutral")
        rrect(c, x, top, col_w, hh, 28, th["card"])
        hc = th["accent"] if good else th["fg"]
        rrect(c, x, top, col_w, 110, 28, hc)
        c.set_source_rgb(*rgb(hc))
        c.rectangle(x, top + 80, col_w, 40)
        c.fill()
        text(c, side["head"], x + col_w / 2, top + 72, 48, th["bg"], True, "center")
        y = top + 190
        for it in side["items"]:
            lines = wrap(c, it, 34, False, col_w - 56)
            for ln in lines:
                text(c, ln, x + 28, y, 34, (0x24, 0x2A, 0x33), False)
                y += 52
            y += 34


def code(c, th, d):
    y = title_block(c, th, d["title"], 210, 72)
    top = max(y + 40, 380)
    lines = d["lines"]
    h = 160 + 66 * len(lines)
    rrect(c, PAD, top, W - 2 * PAD, h, 28, (0x14, 0x17, 0x1C))
    for i, col in enumerate(((0xFF, 0x5F, 0x57), (0xFE, 0xBC, 0x2E), (0x28, 0xC8, 0x40))):
        circle(c, PAD + 44 + i * 40, top + 46, 12, col)
    y = top + 140
    for ln in lines:
        col, s = (0xE6, 0xE6, 0xE6), ln
        if ln.startswith("# "):
            col = (0x8A, 0x93, 0x9E)
        elif ln.startswith("+ "):
            col = (0x6C, 0xD9, 0x8B)
        elif ln.startswith("- "):
            col = (0xFF, 0x7B, 0x72)
        text(c, s, PAD + 40, y, 38, col, False)
        y += 66
    if d.get("note"):
        para(c, d["note"], PAD, top + h + 80, 40, th["muted"], False)


def steps(c, th, d):
    y = title_block(c, th, d["title"], 210, 72)
    y += 50
    items = d["steps"]
    x = PAD + 44
    c.set_source_rgb(*rgb(th["accent"]))
    c.set_line_width(6)
    c.move_to(x, y + 40)
    c.line_to(x, y + 40 + 230 * (len(items) - 1))
    c.stroke()
    for i, it in enumerate(items, 1):
        head, sub = (it, "") if isinstance(it, str) else it
        circle(c, x, y + 40, 44, th["accent"])
        text(c, str(i), x, y + 58, 48, th["bg"], True, "center")
        text(c, head, x + 100, y + 30, 50, th["fg"])
        if sub:
            para(c, sub, x + 100, y + 95, 36, th["muted"], False, W - (x + 100) - PAD)
        y += 230
    if d.get("note"):
        para(c, d["note"], PAD, y + 20, 40, th["accent"], True)


def checklist(c, th, d):
    y = title_block(c, th, d["title"], 220, 76)
    y += 70
    for it in d["items"]:
        rrect(c, PAD, y, 84, 84, 18, th["card"])
        c.set_source_rgb(*rgb(th["accent"]))
        c.set_line_width(10)
        c.move_to(PAD + 20, y + 44)
        c.line_to(PAD + 38, y + 62)
        c.line_to(PAD + 68, y + 22)
        c.stroke()
        text(c, it, PAD + 125, y + 60, 50, th["fg"])
        y += 140
    if d.get("note"):
        y = para(c, d["note"], PAD, y + 40, 40, th["muted"], False)
    if d.get("source"):
        text(c, d["source"], PAD, H - 130, 28, th["muted"], False)


def cta(c, th, d):
    circle(c, 80, 140, 300, th["accent"], 0.18)
    y = 480
    for ln in wrap(c, d["question"], 76, True, W - 2 * PAD):
        text(c, ln, PAD, y, 76, th["fg"])
        y += 110
    if d.get("sub"):
        y = para(c, d["sub"], PAD, y + 20, 42, th["muted"], False)
    if d.get("handle"):
        hw = tw(c, d["handle"], 46, True)
        rrect(c, PAD, y + 60, hw + 80, 110, 55, th["fg"])
        text(c, d["handle"], PAD + 40, y + 133, 46, th["bg"])
    if d.get("source"):
        text(c, d["source"], PAD, H - 130, 28, th["muted"], False)


# ---------------------------------------------------------------- photo helpers
def photo(c, path, x, y, w, h, r=0, focus=(0.5, 0.5)):
    """Draw an image cover-cropped into the box (optionally rounded)."""
    from PIL import Image as PI
    im = PI.open(path).convert("RGB")
    sw, sh = im.size
    scale = max(w / sw, h / sh)
    nw, nh = int(sw * scale + 1), int(sh * scale + 1)
    im = im.resize((nw, nh), PI.LANCZOS)
    ox = int((nw - w) * focus[0])
    oy = int((nh - h) * focus[1])
    im = im.crop((ox, oy, ox + int(w), oy + int(h)))
    tmp = "/tmp/_photo.png"
    im.save(tmp)
    img = cairo.ImageSurface.create_from_png(tmp)
    c.save()
    if r:
        c.new_sub_path()
        c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
        c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
        c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
        c.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
        c.close_path()
    else:
        c.rectangle(x, y, w, h)
    c.clip()
    c.set_source_surface(img, x, y)
    c.paint()
    c.restore()


def shade(c, y0, y1, a0, a1):
    g = cairo.LinearGradient(0, y0, 0, y1)
    g.add_color_stop_rgba(0, 0, 0, 0, a0)
    g.add_color_stop_rgba(1, 0, 0, 0, a1)
    c.rectangle(0, y0, W, y1 - y0)
    c.set_source(g)
    c.fill()


def htext(c, s, x, y, size, color, align="left"):
    """Handwriting-like text (no overflow assert; caller keeps it short)."""
    setf(c, size, False, HAND)
    c.set_source_rgb(*rgb(color))
    w = c.text_extents(s)[4]
    if align == "center":
        x -= w / 2
    c.move_to(x, y)
    c.show_text(s)
    return w


WHITE, INK = (0xFF, 0xFF, 0xFF), (0x24, 0x2A, 0x33)


def photo_cover(c, th, d):
    photo(c, d["image"], 0, 0, W, H, focus=tuple(d.get("focus", (0.5, 0.5))))
    top = d.get("pos", "bottom") == "top"
    if top:
        shade(c, 0, 760, 0.72, 0.0)
        shade(c, H - 200, H, 0.0, 0.5)
        y = 200
    else:
        shade(c, H - 820, H, 0.0, 0.78)
        y = H - 560
    if d.get("kicker"):
        text(c, d["kicker"], PAD, y, 40, th["accent"])
        y += 90
    for ln in wrap(c, d["title"], 92, True, W - 2 * PAD):
        text(c, ln, PAD, y, 92, WHITE)
        y += 118
    if d.get("sub"):
        para(c, d["sub"], PAD, y + 10, 38, WHITE, False)


def catalog(c, th, d):
    photo(c, d["image"], 0, 0, W, 690, focus=tuple(d.get("focus", (0.5, 0.5))))
    rrect(c, 0, 650, W, H - 650, 40, (0xFF, 0xFF, 0xFF))
    y = 760
    if d.get("brand"):
        text(c, d["brand"], PAD, y, 32, (0x6B, 0x6F, 0x76), False)
        y += 70
    for ln in wrap(c, d["name"], 60, True, W - 2 * PAD):
        text(c, ln, PAD, y, 60, INK)
        y += 78
    if d.get("price"):
        text(c, d["price"], PAD, y, 34, th["accent"])
        y += 70
    else:
        y += 16
    para(c, d.get("desc", ""), PAD, y, 34, (0x44, 0x48, 0x50), False, W - 2 * PAD, 1.6)
    if d.get("tag"):
        tw_ = tw(c, d["tag"], 28, True)
        rrect(c, W - PAD - tw_ - 40, 40, tw_ + 40, 56, 28, (0x24, 0x2A, 0x33))
        text(c, d["tag"], W - PAD - tw_ - 20, 78, 28, WHITE)


def callout(c, th, d):
    photo(c, d["image"], 0, 0, W, H, focus=tuple(d.get("focus", (0.5, 0.5))))
    shade(c, 0, 300, 0.55, 0.0)
    shade(c, H - 200, H, 0.0, 0.55)
    if d.get("title"):
        text(c, d["title"], PAD, 150, 56, WHITE)
    for lb in d["labels"]:
        x, y = lb["x"], lb["y"]
        nw = max(tw(c, lb["name"], 30, True), 200) + 40
        lines = wrap(c, lb.get("text", ""), 26, False, max(nw - 40, 360))
        bw = max(nw, max([tw(c, l, 26, False) for l in lines] + [0]) + 40)
        x = min(x, W - 40 - bw)
        rrect(c, x, y, bw, 58, 6, (0x1E, 0x23, 0x2B))
        text(c, lb["name"], x + 20, y + 41, 30, WHITE)
        if lines:
            bh = 26 * 1.55 * len(lines) + 30
            c.set_source_rgba(1, 1, 1, 0.94)
            c.rectangle(x, y + 58, bw, bh)
            c.fill()
            yy = y + 58 + 42
            for l in lines:
                text(c, l, x + 20, yy, 26, INK, False)
                yy += 26 * 1.55


def editorial(c, th, d):
    band = th["accent"]
    c.set_source_rgb(*rgb(th["bg"]))
    c.paint()
    if d.get("point"):
        pw = tw(c, d["point"], 26, True) + 40
        rrect(c, W / 2 - pw / 2, 70, pw, 48, 24, band)
        text(c, d["point"], W / 2, 104, 26, th["bg"], True, "center")
    text(c, d["head"], W / 2, 190, 52, th["fg"], True, "center")
    photo(c, d["image"], PAD, 240, W - 2 * PAD, 620, r=36, focus=tuple(d.get("focus", (0.5, 0.5))))
    c.set_source_rgb(*rgb(band))
    c.rectangle(0, 900, W, H - 900)
    c.fill()
    cw = tw(c, d.get("caption", ""), 34, True) + 36
    rrect(c, PAD, 930, cw, 60, 8, th["bg"])
    text(c, d.get("caption", ""), PAD + 18, 972, 34, th["fg"])
    para(c, d.get("body", ""), PAD, 1060, 34, th["bg"], False, W - 2 * PAD, 1.6)


def numbered(c, th, d):
    photo(c, d["image"], 0, 0, W, H, focus=tuple(d.get("focus", (0.5, 0.5))))
    c.set_source_rgba(*rgb(th["bg"]), 0.55)
    c.paint()
    circle(c, PAD + 40, 110, 40, th["accent"])
    text(c, d.get("num", "01"), PAD + 40, 126, 36, WHITE, True, "center")
    if d.get("title"):
        text(c, d["title"], W / 2, 220, 34, th["fg"], False, "center")
    htext(c, d.get("title_en", ""), W / 2, 360, 108, th["fg"], "center")
    if d.get("card"):
        photo(c, d["card"], 150, 430, W - 300, 560, r=28)
    if d.get("desc"):
        para(c, d["desc"], PAD + 20, 1090, 32, th["fg"], False, W - 2 * PAD - 40, 1.6)


LAYOUTS = dict(photo=photo_cover, catalog=catalog, callout=callout, editorial=editorial, numbered=numbered,
               cover=cover, statement=statement, stat=stat, compare=compare,
               code=code, steps=steps, checklist=checklist, cta=cta)


def render(out_dir, slides):
    os.makedirs(out_dir, exist_ok=True)
    total = len(slides)
    layouts = [s["layout"] for s in slides]
    assert len(set(layouts)) >= 3 or total < 3, "use at least 3 different layouts"
    assert all(a != b for a, b in zip(layouts, layouts[1:])), "no same layout on neighbouring slides"
    for n, d in enumerate(slides, 1):
        th = THEMES[d.get("theme", "cream")]
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        c = cairo.Context(surf)
        c.set_source_rgb(*rgb(th["bg"]))
        c.paint()
        LAYOUTS[d["layout"]](c, th, d)
        if d["layout"] in ("photo", "callout"):
            footer(c, THEMES["dark"], n, total)
        else:
            footer(c, th, n, total)
        png = f"/tmp/_slide{n}.png"
        surf.write_to_png(png)
        Image.open(png).convert("RGB").save(os.path.join(out_dir, f"{n}.jpg"), quality=92)
    return total
