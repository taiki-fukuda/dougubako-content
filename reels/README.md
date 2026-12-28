# 毎日のリール（エンジニアの道具箱）

無料の実写素材（Mixkit）を縦型に切り出し、Remotion でテロップ・比較表・効果音・BGMを付けて 1080×1920 の動画にする。
型と守ることは `../FORMATS.md`。

## 作り方（1本）

```bash
cd reels
npm ci                                   # 初回だけ
python3 tools.py used                    # 直近14日に使った映像ID（使わない）
python3 tools.py search desk keyboard    # 候補を探す（ID と題名）
python3 tools.py sheet /tmp/s.jpg ID ID  # サムネイルを並べて見る
python3 tools.py get ID c1 2.0 3.0 0.4   # 2.0秒目から3秒、横位置0.4で縦に切り出し -> public/work/c1.mp4
# reel.json を書く（例：examples/desk-3points.json）
npx remotion still src/index.tsx Reel /tmp/f.jpg --props=reel.json --frame=60   # 数枚見る
npx remotion render src/index.tsx Reel out/reel.mp4 --props=reel.json --codec=h264 --crf=20 --concurrency=2
python3 tools.py log 2026-12-22 VS比較 pop,label mixkit-257.mp3 1800,4876 "ノートPC直打ち vs 外付けキーボード"
```

Chrome が無い環境では `--browser-executable=$(ls -d /opt/pw-browsers/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell | head -1)` を付ける（無ければ Remotion が自分で取ってくる）。

## reel.json

- `scenes[]`：`clip`（映像＋文字）、`split`（上下に分けたVS）、`table`（比較表）、`list`（番号つき一覧）
- `texts[]`：`style` は pop / type / hand / label / sub。`lines` は `[["普通の文字", {"t": "強調", "hl": true}], ["2行目"]]`
- `cut`：その場面の入り方（punch / flash / whip / none）
- `theme`：`accent`（強調の文字色）と `mark`（下線・丸囲みの色）。毎回少し変えてよい
- `hand`：手書きの書体（klee / yomogi / kurenaido）
- `bgm`：`public/bgm/` のファイル名（Mixkit の無料曲）。前日と違う曲にする
- `cta`：最後の場面のアイコン（save / comment / follow）

出来た動画は `queue/YYYY-MM-DD-reel/reel.mp4` と `cover.jpg`（サムネ。必須。`cover.py` で作る。決まりは `../FORMATS.md`）と `post.json`（`{"caption": "...", "video": "reel.mp4", "cover": "cover.jpg"}`）に置くと、19:00（日本時間）に Claude のスケジュールタスクが publish ワークフローを起動して投稿する。

素材のライセンス：Mixkit（映像・曲・効果音）https://mixkit.co/license/ 、書体は SIL Open Font License（Google Fonts）。
