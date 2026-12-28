# dougubako-content

エンジニアの道具箱（Instagram @dev_dougubako）の投稿予定を置くリポジトリです。

- `queue/YYYY-MM-DD/post.json` … 本文（caption）と画像のファイル名（slides）
- `queue/YYYY-MM-DD/1.jpg` … カルーセルの画像（JPEG、1080×1350 推奨、全枚同じ比率）
- 投稿は Claude のスケジュールタスクが publish ワークフローを起動して行います（リール毎日19:00、カルーセル月・水・金21:00。GitHub の定時実行は遅れるため使いません）。投稿後は `published.json` が残ります
- 手動テスト：Actions → Instagram publish → Run workflow（mode = check でトークン確認のみ）

アクセストークンはリポジトリのシークレット `IG_ACCESS_TOKEN` にだけ保存しています。

## リール（毎日 19:00）

- `queue/YYYY-MM-DD-reel/post.json` … `{"caption": "...", "video": "reel.mp4", "cover": "cover.jpg"}`、同じフォルダに `reel.mp4` と `cover.jpg`（どちらも1080×1920）
- 作り方は `reels/README.md`、型と守ることは `FORMATS.md`
- 手動テスト：Run workflow で kind = reel
