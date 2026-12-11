# 院生ゼミ宮城スクールZ website

Plain HTML/CSS/JS static site (no build step, no dependencies except Google Fonts) for a cram school with three campuses in southern Miyagi (船岡・角田・亘理), hosted on GitHub Pages from the repo root (`insei`, served under `/insei/` unless a custom domain is set).
`GEMINI.md` is a symlink to this file. Much content is still placeholder — run `python3 tools/site.py check` to see what remains.

## Ground rules

- **Plain HTML is the source of truth.** Don't add a build system, framework or bundler without asking. Everything must work without JS (timetable tabs stack, mobile nav shows inline).
- **Run `python3 tools/site.py check` after every change** and fix every ERROR it reports.
- **Shared layout blocks (`<!-- layout:NAME:start/end -->`):** edit only in `index.html`, then run `python3 tools/site.py sync` (copies `<head>`, header, footer and sets `aria-current`).
- **Never invent facts** (results, school names, prices, addresses, phone numbers). Keep partial data marked with `badge-sample`, or ask. State 延べ vs 実人数 truthfully.
- **Japanese copy & punctuation:** polite です・ます for site text, Japanese maintainer comments in HTML, and keep `README.md` in sync with workflow/file changes. Use half-width ASCII punctuation (`(...)` with spaces around it in Japanese text, `:`, `|`, `~`, `!`, `?`, `-`, `+`, `/`) — not full-width `（）`, `：`, `｜`, `〜`, `！`, `？`, `—`, `＋`, `／`.
- **Visual system:** kachi-iro navy + warm vermilion + warm paper neutrals only (no new hues; tokens in `:root` of `assets/css/style.css`). Levels: 小学生 (`el`, warm paper), 中学生 (`jh`, light navy), 高校生 (`hs`, deep navy) via `tag-`/`grade-`/`slot-`/`lc-` prefixes. Typography: `Shippori Mincho` (`h1`/`h2`, brand title, stat figures) + `Noto Sans JP` (body/`h3`/UI). Keep sharp corners (`2px–4px`), quiet `1px` borders, Japanese-only UI labels, and reserve vermilion for primary CTAs and active states. Per-page `<meta name="theme-color">` is `#183153`.
- **Privacy & Git:** real organisation's site — don't publish externally (no artifacts/hosting). Commit or push only when asked.

## `tools/site.py`

Python 3 stdlib only.

| Command | What it does |
|---|---|
| `check` | **Errors:** broken links/`#anchors`, layout block drift, `data-sync` mismatches, `tel:` digit mismatches. **Warnings:** stale `width`/`height`, photos > 800 KB or 2400 px, EXIF metadata, pending `X.svg` replacements, inconsistent `data-stock`. Also lists remaining placeholders. Exit 1 on errors. |
| `sync` | Copies `layout:*` blocks from `index.html` to all pages and updates `aria-current`. |
| `images` | Syncs `<img>` `width`/`height` to real pixel sizes; swaps referenced `X.svg` (logo/favicon) to a dropped-in `X.{png,jpg,...}` and fixes favicon `type`. |

## Replacing photos

All 12 `.jpg` files in `assets/img/` are unverified stock photos (`data-stock`) to be replaced with school photos.
Slots: `hero` (4:3), `course-{elementary,junior,senior}` (3:2, shared by `index` & `courses`), `campus-{funaoka,kakuda,watari}-{classroom,study}` (3:2, `campus`), `stats` (3:2), `consult` (3:2). Campus exteriors are Google Street View embeds, not files.

1. Resize, strip EXIF/GPS metadata, and overwrite the slot file (`magick` is installed on Fedora):
   `magick in.jpg -auto-orient -resize '2000x2000>' -strip -quality 82 assets/img/<slot>.jpg`
2. Remove `data-stock` from every `<img>` showing that file. On `campus.html`, remove `<p class="media-note">※ 教室・自習室の写真はイメージです。</p>` once both small photos for that campus are real.
3. Run `python3 tools/site.py images`, then `python3 tools/site.py check`.
4. Update Japanese `alt` text if the subject changed; add `style="object-position: ..."` if `object-fit: cover` clips an important area. Photos with identifiable students need student + parent permission.
5. **Logo / favicon:** `logo.svg` renders at 44×44 (`.brand img`, adjust CSS if non-square). To switch to PNG/ICO, drop `logo.png` / `favicon.*` beside the `.svg`, run `images`, and delete the `.svg`.

## Replacing content (cross-page traps)

Most remaining placeholders are marked with inline `TODO` comments and listed by `site.py check`. Watch these cross-page invariants:

- **Statistics (`statistics.html`, `index.html`):** `site.py check` enforces matching `data-sync` keys (`stat-pass-rate`, `stat-passers`, `stat-score-up`), but manually keep the breakdown (`高校入試 46名・大学入試 40名`, `延べ40名 / 延べ46名`, school table totals) and year consistent. Once real, delete `.notice`, all `.badge-sample` spans, and the related `TODO` comments.
- **Campus info:**
  - Phones (`data-sync="tel-*"`): footer (edit in `index.html` → `sync`), `campus.html`, `contact.html`.
  - Street View (`<iframe class="streetview">`): same `src` in `index.html` and `campus.html` — update both.
  - Short address/station appears in `index.html` and `contact.html` (short address only); full details, maps, and 開館時間 are in `campus.html` (check 開館時間 against Sunday classes in `timetable.html`).
  - Reception hours (`data-sync="reception-hours"`): `index.html` CTA and `contact.html`.
- **Email (`contact.html`):** keep the pre-filled `subject`/`body` query string on the CTA `mailto:` link (a Google Form snippet is commented right below it).
- **Timetable (`timetable.html`):** markup rules are in the HTML comment above the tables (`#tt-{funaoka,kakuda,watari}` are linked from other pages). Keep class periods consistent with 授業時間の目安 and the course tables in `courses.html`.
- **無料体験 & news:** 無料体験 appears across multiple pages (`grep -n 無料 *.html` to remove everywhere if not offered). News items on `index.html` use `<span class="tag">サンプル</span>` (not `.badge-sample`, so `site.py check` does not flag them).
- **Public URL known:** add per-page absolute `og:url` and `og:image`. In `404.html`, add `<base href="/insei/">` (or `/` for a custom domain) before the layout block so missing nested paths (e.g. `/insei/campus/`) resolve relative URLs, and verify the `#main` skip link still works with `<base>`.
- **Adding a page:** copy an existing page, update per-page meta/content, add nav and footer links in `index.html`, then run `sync` and `check`.

## Checking visually

```sh
python3 -m http.server 8765 --bind 127.0.0.1    # stop afterwards
# Flatpak Firefox can't access /tmp, so keep the profile under ~/.var/app/...
mkdir -p ~/.var/app/org.mozilla.firefox/shot-profile
flatpak run org.mozilla.firefox --headless --no-remote \
  --profile ~/.var/app/org.mozilla.firefox/shot-profile \
  --screenshot ~/Downloads/shot.png --window-size=1280,4000 \
  http://127.0.0.1:8765/index.html
```

Check both 1280 px and 390 px widths (blank maps/lazy iframes are expected in headless mode), then delete the temporary profile and screenshots.
