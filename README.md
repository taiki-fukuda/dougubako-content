# dougubako-content

エンジニアの道具箱（Instagram @dev_dougubako）の投稿予定を置くリポジトリです。

- `queue/YYYY-MM-DD/post.json` … 本文（caption）と画像のファイル名（slides）
- `queue/YYYY-MM-DD/1.jpg` … カルーセルの画像（JPEG、1080×1350 推奨、全枚同じ比率）
- 毎日 21:00（日本時間）に GitHub Actions がその日の分を投稿し、`published.json` を残します
- 手動テスト：Actions → Instagram publish → Run workflow（mode = check でトークン確認のみ）

アクセストークンはリポジトリのシークレット `IG_ACCESS_TOKEN` にだけ保存しています。

## リール（毎日 19:00）

- `queue/YYYY-MM-DD-reel/post.json` … `{"caption": "...", "video": "reel.mp4"}`、同じフォルダに `reel.mp4`（1080×1920）
- 作り方は `reels/README.md`、型と守ることは `FORMATS.md`
- 手動テスト：Run workflow で kind = reel
