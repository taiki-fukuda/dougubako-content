"""リールのサムネ（cover.jpg 1080x1920）を作る。決まりは ../FORMATS.md の「リールのサムネ」。

  python3 reels/cover.py make OUT.jpg BG LINE [LINE ...] [--tag 小見出し] [--sec 1.0] [--x 0.5] [--y 0.5] [--top 500] [--accent '#FFE400']
      BG    写真（jpg/png）か映像（mp4。--sec 秒目を使う）
      LINE  1行ずつ、最大3行。先頭に * を付けた行が黄色で大きくなる（1行以上必須）
            例: "その手首の痛み" "*マウスの型かも"
      --x --y  縦長に切り抜くときの位置（0〜1）
      --top    文字の一番上の位置（px）。被写体に重なるときは下へ動かす（例 1080）
  python3 reels/cover.py grid OUT.jpg COVER.jpg [COVER.jpg ...]
      プロフィール一覧と同じ見え方（3:4に切り抜き、右上の印と左下の再生数つき、小さい表示）で並べる
"""
import argparse
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont, ImageOps

W, H = 1080, 1920
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "public", "fonts", "NotoSansJP.ttf")
# 一覧では上下240pxが切れ、右上に印、左下に再生数が重なる。文字はこの範囲に置く
SAFE_TOP, SAFE_BOTTOM, SIDE = 470, 1470, 60


def font(size):
    f = ImageFont.truetype(FONT, size)
    f.set_variation_by_axes([900])
    return f


def load(bg, sec):
    if bg.lower().endswith((".mp4", ".mov", ".webm")):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "f.png")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(sec), "-i", bg, "-frames:v", "1", p], check=True)
            return Image.open(p).convert("RGB")
    return ImageOps.exif_transpose(Image.open(bg)).convert("RGB")


def make(a):
    if len(a.lines) > 3:
        sys.exit("文字は3行まで")
    if not any(l.startswith("*") for l in a.lines):
        sys.exit("黄色で目立たせる行（先頭に *）を1行以上入れる")
    im = ImageOps.fit(load(a.bg, a.sec), (W, H), Image.LANCZOS, centering=(a.x, a.y))
    d = ImageDraw.Draw(im)
    rows = []
    for l in a.lines:
        hl = l.startswith("*")
        t = l[1:] if hl else l
        size = 170 if hl else 112
        while d.textlength(t, font=font(size)) > W - SIDE * 2 - 30:
            size -= 2
        if size < 84:
            sys.exit(f"「{t}」が長くて小さくなる。短くするか行を分ける")
        rows.append((t, size, hl))
    total = sum(int(s * 1.24) for _, s, _ in rows) + (96 if a.tag else 0)
    if a.top < SAFE_TOP or a.top + total > SAFE_BOTTOM:
        sys.exit(f"文字が一覧で隠れる位置に出る。--top は {SAFE_TOP}〜{SAFE_BOTTOM - total} にする")
    y = a.top
    if a.tag:
        f = font(46)
        w = d.textlength(a.tag, font=f)
        d.rounded_rectangle([(W - w) / 2 - 28, y, (W + w) / 2 + 28, y + 76], 14, fill="#C8202F")
        d.text((W / 2, y + 38), a.tag, font=f, fill="#fff", anchor="mm")
        y += 96
    for t, s, hl in rows:
        h = int(s * 1.24)
        d.text((W / 2, y + h / 2), t, font=font(s), fill=a.accent if hl else "#fff", anchor="mm",
               stroke_width=max(9, s // 11), stroke_fill="#000")
        y += h
    im.save(a.out, quality=92)
    print(a.out)


def grid(out, paths):
    w, h = 250, 333
    cols = min(3, len(paths))
    S = Image.new("RGB", (cols * (w + 2), (len(paths) + cols - 1) // cols * (h + 2)), "white")
    for i, p in enumerate(paths):
        t = Image.open(p).convert("RGB").resize((W, H)).crop((0, 240, W, 1680)).resize((w, h), Image.LANCZOS)
        d = ImageDraw.Draw(t)
        d.rounded_rectangle([205, 15, 233, 49], 8, fill="#fff")
        d.text((18, 292), "◎ 123", font=font(20), fill="#fff")
        S.paste(t, (i % cols * (w + 2), i // cols * (h + 2)))
    S.save(out, quality=92)
    print(out)


if __name__ == "__main__":
    if len(sys.argv) > 3 and sys.argv[1] == "grid":
        grid(sys.argv[2], sys.argv[3:])
    elif len(sys.argv) > 1 and sys.argv[1] == "make":
        p = argparse.ArgumentParser()
        p.add_argument("out")
        p.add_argument("bg")
        p.add_argument("lines", nargs="+")
        p.add_argument("--tag")
        p.add_argument("--sec", type=float, default=1.0)
        p.add_argument("--x", type=float, default=.5)
        p.add_argument("--y", type=float, default=.5)
        p.add_argument("--top", type=int, default=500)
        p.add_argument("--accent", default="#FFE400")
        make(p.parse_intermixed_args(sys.argv[2:]))
    else:
        sys.exit(__doc__)
