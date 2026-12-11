# 院生ゼミ宮城スクールZ Webサイト

船岡校・角田校・亘理校をもつ学習塾「院生ゼミ宮城スクールZ」の静的Webサイトです。
HTML / CSS / JavaScript のみで構成されており、ビルド作業は不要です。GitHub Pages でそのまま公開できます。

## ファイル構成

| ファイル | 内容 |
|---|---|
| `index.html` | ホーム (特長・コース・校舎・実績・お知らせ) |
| `courses.html` | コース案内 (小学生・中学生・高校生、指導形式、料金、季節講習) |
| `timetable.html` | 時間割 (授業時間の目安 + 校舎別の週間時間割) |
| `statistics.html` | 実績 (主な数値・主な合格校) |
| `campus.html` | 校舎案内 (所在地・アクセス・地図) |
| `contact.html` | 無料体験・お問い合わせ (流れ・電話・メール・FAQ) |
| `404.html` | ページが見つからないときの表示 |
| `assets/css/style.css` | デザイン全体 (色・フォントは先頭の `:root` で管理) |
| `assets/js/main.js` | スマホ用メニュー、時間割タブ |
| `assets/img/` | 画像 (現在は仮のフリー素材) |
| `tools/site.py` | 保守用スクリプト (チェック・共通部分同期・画像サイズ更新、Python 3 のみ) |
| `CLAUDE.md` / `GEMINI.md` | AIアシスタント向けの作業メモ (`GEMINI.md` はシンボリックリンク) |

## 確認と公開

手元での確認:

```sh
python3 -m http.server 8000
# → ブラウザで http://localhost:8000 を開く
```

GitHub Pages での公開:

1. リポジトリの **Settings → Pages** を開く
2. **Source** を「Deploy from a branch」、**Branch** を `main` / `/ (root)` にして保存
3. `https://<ユーザー名>.github.io/ismsz/` (独自ドメイン設定時はそのドメイン) で公開されます

## 公開前に差し替える箇所

差し替えが必要な箇所には HTML コメントで `TODO` を付けています。編集後は次のコマンドでエラーと残りの仮データを確認してください。

```sh
python3 tools/site.py check
```

主な注意点:

- **実績 (`statistics.html` / `index.html`)**: 数値・学校名はすべてサンプルです。実データに差し替えたら `<p class="notice">` と各 `<span class="badge-sample">` を削除してください (延べ人数か実人数かを明記し、事実に基づく数値のみ掲載)。
- **校舎情報・連絡先**: 電話番号は表示と `tel:` の数字をそろえてください (フッターは `index.html` で編集して `sync`)。外観の Google ストリートビュー (`<iframe class="streetview">`) は `index.html` と `campus.html` の2か所を同じ `src` にします。地図 (`<iframe class="map">`) の差し替え方法は `campus.html` 内のコメントを参照してください。
- **コース・時間割・料金・お知らせ**: 小学生コース・料金・時間割・FAQ にある `◯` の空欄と、`index.html` のお知らせ (「サンプル」タグ) を実際の内容に更新してください。時間割の書き方は `timetable.html` 内のコメントを参照してください。
- **公開URL確定後**: 各ページの `<head>` に `og:url` と `og:image` (絶対URL) を追加し、`404.html` の `<head>` には `<base href="/ismsz/">` (独自ドメインなら `/`) を追加してください。

### 画像の差し替え

現在の写真 (`assets/img/*.jpg`) は出典・ライセンス未確認の仮のフリー素材 (`data-stock`) です。塾の実際の写真に置き換えてください。

1. 写真を縮小し、位置情報などのメタデータを削除して**同じファイル名に上書き**します (ImageMagick の例):
   `magick 元の写真.jpg -auto-orient -resize '2000x2000>' -strip -quality 82 assets/img/hero.jpg`
2. 該当するすべての `<img>` から `data-stock` を削除し、不要になった「※ 教室・自習室の写真はイメージです。」の注記も削除します。
3. 画像サイズを反映し、チェックを実行します:

```sh
python3 tools/site.py images
python3 tools/site.py check
```

| ファイル名 | 使われている場所 | 推奨比率 |
|---|---|---|
| `hero` | ホーム最上部 | 4:3 |
| `course-elementary` / `course-junior` / `course-senior` | ホーム・コース案内 | 3:2 |
| `campus-◯◯-classroom` / `campus-◯◯-study` | 校舎案内 (教室・自習室) | 3:2 |
| `stats` | 実績ページ | 3:2 |
| `consult` | お問い合わせページ | 3:2 |
| `logo` / `favicon` | ロゴ・ファビコン (SVG。PNG 等に替える場合は同名ファイルを置いて `images` を実行) | 1:1 |

※ 生徒が写る写真は、本人・保護者の掲載許可を取ってください。

### 共通部分 (ヘッダー・フッター) の編集

`<head>` の共通部分・ヘッダー・フッター (`<!-- layout:NAME:start -->` ~ `<!-- layout:NAME:end -->`) は **`index.html` のみ編集**し、次で全ページに反映してください。

```sh
python3 tools/site.py sync
```
