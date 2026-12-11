#!/usr/bin/env python3
"""Maintenance helper for this static site. Python 3.8+, standard library only.

    python3 tools/site.py check            # errors + everything still placeholder (run after every change)
    python3 tools/site.py sync             # copy shared head/header/footer from index.html to every page
    python3 tools/site.py images           # fix <img> width/height; switch X.svg refs to a dropped-in X.png/.jpg/...

The site itself needs no build step; this script only edits the HTML files in place.
"""
import argparse
import html
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IMG_DIR = ROOT / "assets" / "img"
MASTER = "index.html"                      # source of the shared layout blocks
PHOTO_EXTS = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif", ".ico")
MIME = {".svg": "image/svg+xml", ".png": "image/png", ".ico": "image/x-icon", ".webp": "image/webp",
        ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".avif": "image/avif"}
LARGE_BYTES = 800 * 1024
LARGE_PIXELS = 2400

BLOCK_RE = re.compile(r"<!-- layout:(\w+):start.*?-->.*?<!-- layout:\1:end -->", re.S)
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
IMG_TAG_RE = re.compile(r"<img\b[^>]*>")
SYNC_RE = re.compile(r'<(\w+)\b[^>]*\bdata-sync="([^"]+)"[^>]*>(.*?)</\1>', re.S)
TEL_RE = re.compile(r'<a\b[^>]*\bhref="tel:([^"]*)"[^>]*>(.*?)</a>', re.S)
STOCK_RE = re.compile(r"\bdata-stock\b")       # <img data-stock>: stock photo, not the school's own


def pages():
    return sorted(ROOT.glob("*.html"))


def read(p):
    return p.read_text(encoding="utf-8")


def plain(fragment):
    """Visible text of an HTML fragment."""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", fragment)).split())


def digits(s):
    return re.sub(r"\D", "", s)


# ---------------------------------------------------------------- image helpers
def image_size(path):
    """(width, height) of a PNG/JPEG/GIF/WebP file, or None."""
    data = path.read_bytes()
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", data[16:24])
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return struct.unpack("<HH", data[6:10])
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        kind = data[12:16]
        if kind == b"VP8 ":
            w, h = struct.unpack("<HH", data[26:30])
            return w & 0x3FFF, h & 0x3FFF
        if kind == b"VP8L":
            bits = int.from_bytes(data[21:25], "little")
            return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
        if kind == b"VP8X":
            return int.from_bytes(data[24:27], "little") + 1, int.from_bytes(data[27:30], "little") + 1
    if data[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            if marker in (0xD8, 0x01, 0xFF) or 0xD0 <= marker <= 0xD7:
                i += 2 if marker != 0xFF else 1
                continue
            seg_len = struct.unpack(">H", data[i + 2:i + 4])[0]
            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                return w, h
            i += 2 + seg_len
    return None


def has_exif(path):
    data = path.read_bytes()[:256 * 1024]
    if data[:2] == b"\xff\xd8":
        return b"Exif\x00\x00" in data
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return b"EXIF" in data[12:4096]
    return False


def photo_warnings(path):
    out = []
    size = image_size(path)
    if path.stat().st_size > LARGE_BYTES:
        out.append(f"{path.stat().st_size // 1024} KB (aim for < {LARGE_BYTES // 1024} KB)")
    if size and max(size) > LARGE_PIXELS:
        out.append(f"{size[0]}x{size[1]} px (aim for <= {LARGE_PIXELS} px on the long side)")
    if has_exif(path):
        out.append("has EXIF metadata (may include GPS location)")
    return out


# ---------------------------------------------------------------- layout blocks
def blocks(text):
    return {m.group(1): m.group(0) for m in BLOCK_RE.finditer(text)}


def localize(block, name, page_name):
    """Master block adapted to one page: aria-current on that page's nav link."""
    block = block.replace(' aria-current="page"', "")
    if name != "header":
        return block
    start = block.find('<nav id="site-nav"')
    end = block.find("</nav>", start)
    if start < 0 or end < 0:
        return block
    nav = block[start:end].replace(f'href="{page_name}"', f'href="{page_name}" aria-current="page"', 1)
    return block[:start] + nav + block[end:]


def cmd_sync(_args):
    master = blocks(read(ROOT / MASTER))
    if not master:
        sys.exit(f"No <!-- layout:NAME:start --> blocks found in {MASTER}")
    for p in pages():
        text = read(p)
        missing = [n for n in master if n not in blocks(text)]
        new = BLOCK_RE.sub(lambda m: localize(master[m.group(1)], m.group(1), p.name)
                           if m.group(1) in master else m.group(0), text)
        if new != text:
            p.write_text(new, encoding="utf-8")
            print(f"updated  {p.name}")
        if missing:
            print(f"WARNING  {p.name}: no block(s) {', '.join(missing)} (add the marker comments by hand)")
    print("sync done")


# ---------------------------------------------------------------- images
def find_replacement(svg_name):
    stem = Path(svg_name).stem
    cands = [f for f in IMG_DIR.iterdir() if f.stem == stem and f.suffix.lower() in PHOTO_EXTS]
    return cands


def cmd_images(_args):
    texts = {p: read(p) for p in pages()}
    refs = set()
    for t in texts.values():
        refs.update(re.findall(r"assets/img/([\w.\-]+)", t))

    swaps = {}
    for ref in sorted(refs):
        if not ref.endswith(".svg"):
            continue
        cands = find_replacement(ref)
        if len(cands) > 1:
            print(f"SKIP     {ref}: several candidates ({', '.join(c.name for c in cands)}) - keep only one")
        elif cands:
            swaps[ref] = cands[0].name

    def fix_img(m):
        tag = m.group(0)
        src = re.search(r'src="assets/img/([^"]+)"', tag)
        if not src:
            return tag
        f = IMG_DIR / src.group(1)
        size = image_size(f) if f.exists() and f.suffix.lower() in PHOTO_EXTS else None
        if not size:
            return tag
        w, h = size
        for attr, val in (("width", w), ("height", h)):
            if re.search(rf'\b{attr}="\d+"', tag):
                tag = re.sub(rf'\b{attr}="\d+"', f'{attr}="{val}"', tag)
            else:
                tag = tag.replace(src.group(0), f'{src.group(0)} {attr}="{val}"', 1)
        return tag

    def fix_icon_type(m):
        ext = Path(m.group(2)).suffix.lower()
        return f'{m.group(1)}{MIME.get(ext, "image/png")}{m.group(3)}'

    for p, t in texts.items():
        new = t
        for old, repl in swaps.items():
            new = new.replace(f"assets/img/{old}", f"assets/img/{repl}")
        new = IMG_TAG_RE.sub(fix_img, new)
        new = re.sub(r'(<link rel="icon" href="(assets/img/[^"]+)" type=")[^"]*(")', fix_icon_type, new)
        if new != t:
            p.write_text(new, encoding="utf-8")
            print(f"updated  {p.name}")

    for old, repl in swaps.items():
        print(f"swapped  {old} -> {repl}")
        if (IMG_DIR / old).exists():
            print(f"         assets/img/{old} is now unused - delete it if it is no longer needed")

    for f in sorted(IMG_DIR.iterdir()):
        if f.suffix.lower() in PHOTO_EXTS:
            for w in photo_warnings(f):
                print(f"WARNING  {f.name}: {w}")
    print("images done - run `python3 tools/site.py check` next")


# ---------------------------------------------------------------- check
def cmd_check(_args):
    errors, warns, info = [], [], []
    texts = {p: read(p) for p in pages()}
    visible = {p: COMMENT_RE.sub("", t) for p, t in texts.items()}

    # 1. local links, images and #anchors resolve
    for p, t in visible.items():
        for url in re.findall(r'\b(?:href|src)="([^"]*)"', t):
            if not url or re.match(r"^[a-zA-Z][\w+.\-]*:|^//", url):
                continue
            path, _, frag = url.partition("#")
            path = path.split("?")[0]
            target = ROOT / path if path else p
            if not target.exists():
                errors.append(f"{p.name}: broken link/src '{url}'")
            elif frag and target.suffix == ".html" and f'id="{frag}"' not in read(target):
                errors.append(f"{p.name}: '{url}' - no id=\"{frag}\" in {target.name}")

    # 2. shared layout blocks identical to index.html
    master = blocks(texts[ROOT / MASTER])
    for p, t in texts.items():
        mine = blocks(t)
        for name, block in master.items():
            if name not in mine:
                errors.append(f"{p.name}: layout block '{name}' missing")
            elif mine[name] != localize(block, name, p.name):
                errors.append(f"{p.name}: layout block '{name}' differs from {MASTER} "
                              f"(edit it in {MASTER}, then run: python3 tools/site.py sync)")

    # 3. repeated facts agree (data-sync), tel:/mailto: match what is shown
    seen = {}
    for p, t in visible.items():
        for _tag, key, inner in SYNC_RE.findall(t):
            seen.setdefault(key, []).append((p.name, plain(inner)))
    for key, items in sorted(seen.items()):
        by_value = {}
        for page_name, v in items:
            by_value.setdefault(v, [])
            if page_name not in by_value[v]:
                by_value[v].append(page_name)
        if len(by_value) > 1:
            detail = "; ".join(f"'{v}' in {', '.join(ns)}" for v, ns in by_value.items())
            errors.append(f'data-sync="{key}" differs - {detail}')
    for p, t in visible.items():
        for href, inner in TEL_RE.findall(t):
            shown = plain(inner)
            if "X" not in shown.upper() and digits(href) != digits(shown):
                errors.append(f"{p.name}: tel:{href} does not match the number shown '{shown}'")
    mails = {m for t in visible.values() for m in re.findall(r'href="mailto:([^"?]+)', t)}
    if len(mails) > 1:
        warns.append(f"several e-mail addresses in mailto: links: {', '.join(sorted(mails))}")

    # 4. images
    referenced = set()
    stock = {}                                  # file name -> {page name: has data-stock}
    for p, t in visible.items():
        referenced.update(re.findall(r"assets/img/([\w.\-]+)", t))
        for tag in IMG_TAG_RE.findall(t):
            src = re.search(r'src="assets/img/([^"]+)"', tag)
            if not src:
                continue
            f = IMG_DIR / src.group(1)
            if not f.exists():
                continue
            stock.setdefault(f.name, {})[p.name] = bool(STOCK_RE.search(tag))
            if not re.search(r'\bwidth="\d+"', tag) or not re.search(r'\bheight="\d+"', tag):
                warns.append(f"{p.name}: <img src={f.name}> has no width/height")
            if f.suffix.lower() in PHOTO_EXTS:
                size = image_size(f)
                w = re.search(r'\bwidth="(\d+)"', tag)
                h = re.search(r'\bheight="(\d+)"', tag)
                if size and w and h and (int(w.group(1)), int(h.group(1))) != tuple(size):
                    warns.append(f"{p.name}: {f.name} is {size[0]}x{size[1]} but width/height say "
                                 f"{w.group(1)}x{h.group(1)} (run: python3 tools/site.py images)")
    for name in sorted(referenced):
        if name.endswith(".svg") and find_replacement(name):
            warns.append(f"{name}: a replacement photo is waiting (run: python3 tools/site.py images)")
    stock_photos = sorted(n for n, by_page in stock.items() if any(by_page.values()))
    for name in stock_photos:
        if not all(stock[name].values()):
            marked = sorted(k for k, v in stock[name].items() if v)
            unmarked = sorted(k for k, v in stock[name].items() if not v)
            warns.append(f"{name}: data-stock in {', '.join(marked)} but not in {', '.join(unmarked)} "
                         "(same photo - mark it everywhere or nowhere)")
    for f in sorted(IMG_DIR.iterdir()):
        if f.name not in referenced:
            info.append(f"assets/img/{f.name} is not used by any page")
        elif f.suffix.lower() in PHOTO_EXTS:
            for w in photo_warnings(f):
                warns.append(f"{f.name}: {w}")

    # 5. placeholder content still on the site
    todo = {p.name: len(re.findall(r"<!--[^>]*?TODO", t)) for p, t in texts.items()}
    patterns = {"phone 'XX'": r"\d{4}-XX-XXXX", "'◯' blanks": "◯+", "example.com": r"example\.com",
                "'サンプル' badges": r'class="badge-sample"', "sample notice": r'class="notice"'}
    counts = {label: {p.name: len(re.findall(rx, t)) for p, t in visible.items()} for label, rx in patterns.items()}

    # ---- report
    def section(title, items):
        if items:
            print(f"\n== {title} ({len(items)}) ==")
            for i in items:
                print(f"  - {i}")

    section("ERRORS", errors)
    section("Warnings", warns)
    print("\n== Still placeholder ==")
    print(f"  stock photos ({len(stock_photos)}): {', '.join(stock_photos) or 'none'}")
    for label, per_page in counts.items():
        hits = {k: v for k, v in per_page.items() if v}
        if hits:
            print(f"  {label}: " + ", ".join(f"{k} {v}" for k, v in hits.items()))
    hits = {k: v for k, v in todo.items() if v}
    print("  TODO comments: " + (", ".join(f"{k} {v}" for k, v in hits.items()) or "none"))
    section("Info", info)
    print("\nOK" if not errors else f"\n{len(errors)} error(s)")
    return 1 if errors else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check", help="report errors and remaining placeholders")
    sub.add_parser("sync", help=f"copy shared layout blocks from {MASTER} to all pages")
    sub.add_parser("images", help="fix <img> width/height; switch X.svg references to a dropped-in X.png etc.")
    args = ap.parse_args()
    sys.exit({"check": cmd_check, "sync": cmd_sync, "images": cmd_images}[args.cmd](args) or 0)


if __name__ == "__main__":
    main()
