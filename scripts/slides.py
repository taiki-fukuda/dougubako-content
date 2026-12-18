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

Themes: cream (default), dark, orange.  Use at least 3 different layouts and
2 different themes in one post; never repeat the same layout on neighbouring slides.
Output: <out_dir>/1.jpg ... N.jpg (1080x1350).
"""
import math
import os

import cairocffi as cairo
from PIL import Image

W, H = 1080, 1350
FONT = "Noto Sans CJK JP"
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


def setf(c, size, bold=True):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL,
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
        good = i == 1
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


LAYOUTS = dict(cover=cover, statement=statement, stat=stat, compare=compare,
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
        footer(c, th, n, total)
        png = f"/tmp/_slide{n}.png"
        surf.write_to_png(png)
        Image.open(png).convert("RGB").save(os.path.join(out_dir, f"{n}.jpg"), quality=92)
    return total
