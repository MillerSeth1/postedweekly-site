#!/usr/bin/env python3
"""Per-article social/search preview images for postedweekly.com.

Renders a branded 1200x630 JPG for every article page (news articles, Bible
studies, Special Articles, Discover the Bible studies, and Articles/blog posts)
and points the page's og:image, og:image:width/height/alt, twitter:card,
twitter:image and JSON-LD "image" at it (absolute https://postedweekly.com URL).

Images are stored at og/<section>/<slug>.jpg, matching the article slug.

Usage:
  python3 og_preview.py            update every article page (generate missing or
                                   outdated images, fix meta tags and JSON-LD)
  python3 og_preview.py --force    re-render every image
  python3 og_preview.py --check    report pages that are not up to date (exit 1)

The builders call this automatically: news/build_news.py, bible/build_bible.py,
bible/build_discovery.py, bible/build_christmas.py and blog/add_share_buttons.py.
Only <head> meta tags and the JSON-LD "image" field are changed; page content is
left alone. Safe to run again: unchanged pages are not rewritten.
"""
import glob
import hashlib
import html
import json
import os
import re
import sys
import datetime

SITE = os.path.dirname(os.path.abspath(__file__))
BASE = "https://postedweekly.com"
OG_DIR = os.path.join(SITE, "og")
FONT_DIR = os.path.join(SITE, "assets", "fonts")
SERIF = os.path.join(FONT_DIR, "Newsreader-Variable.ttf")
SANS = os.path.join(FONT_DIR, "PlusJakartaSans-Variable.ttf")
W, H = 1200, 630
RENDER_VERSION = "1"

PAPER = (250, 248, 244)
INK = (24, 26, 24)
GREEN = (31, 81, 67)
GREEN_DARK = (27, 78, 64)
ORANGE = (184, 97, 63)
RULE = (208, 200, 185)
MUTED = (80, 83, 79)

SECTION_LABEL = {"news": "NEWS", "bible": "BIBLE", "articles": "ARTICLES"}


# ---------------------------------------------------------------- fonts
def _font(path, size, weight, opsz=None):
    from PIL import ImageFont
    f = ImageFont.truetype(path, size)
    try:
        axes = f.get_variation_axes()
        vals = []
        for ax in axes:
            name = ax.get("name", b"")
            name = name.decode() if isinstance(name, bytes) else str(name)
            if name.lower().startswith("opt"):
                vals.append(max(ax["minimum"], min(ax["maximum"], opsz if opsz else size)))
            elif name.lower().startswith("weight"):
                vals.append(weight)
            else:
                vals.append(ax["default"])
        f.set_variation_by_axes(vals)
    except Exception:
        pass
    return f


# ---------------------------------------------------------------- rendering
def _wrap(draw, text, font, max_w):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=font) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def _balanced_wrap(draw, text, font, max_w):
    """Greedy wrap, then narrow the width to even out the lines (same line count)."""
    lines = _wrap(draw, text, font, max_w)
    n = len(lines)
    if n <= 1:
        return lines
    lo, hi = max_w * 0.5, max_w
    best = lines
    for _ in range(14):
        mid = (lo + hi) / 2
        cand = _wrap(draw, text, font, mid)
        if len(cand) <= n:
            best, hi = cand, mid
        else:
            lo = mid
    return best


def render_card(headline, section, date_label, out_path):
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 27, H], fill=GREEN)
    d.rectangle([28, 0, 37, H], fill=ORANGE)

    left, right = 100, 1100
    max_w = right - left

    # Wordmark
    wm = _font(SERIF, 50, 600, opsz=40)
    d.ellipse([left, 70, left + 26, 96], fill=ORANGE)
    d.text((left + 44, 83), "Posted Weekly", font=wm, fill=GREEN_DARK, anchor="lm")

    # Section label and date, top right
    lab = _font(SANS, 24, 700)
    label = SECTION_LABEL.get(section, section.upper())
    top_right = label + ("   \u00b7   " + date_label if date_label else "")
    d.text((right, 83), top_right, font=lab, fill=GREEN, anchor="rm")

    # Headline: largest size that fits in the space between the wordmark and the rule
    top, bottom = 150, 500
    avail_h = bottom - top
    chosen = None
    for size in range(84, 33, -2):
        f = _font(SERIF, size, 600, opsz=72)
        lines = _balanced_wrap(d, headline, f, max_w)
        lh = round(size * 1.12)
        widest = max(d.textlength(l, font=f) for l in lines)
        if len(lines) * lh <= avail_h and widest <= max_w and len(lines) <= 5:
            chosen = (f, lines, lh, size)
            break
    if chosen is None:
        f = _font(SERIF, 34, 600, opsz=72)
        lines = _wrap(d, headline, f, max_w)
        chosen = (f, lines, round(34 * 1.12), 34)
    f, lines, lh, size = chosen
    block_h = len(lines) * lh
    y = top + (avail_h - block_h) / 2
    for line in lines:
        d.text((left, y + lh / 2), line, font=f, fill=INK, anchor="lm")
        y += lh

    # Rule and footer
    d.line([left, 528, right, 528], fill=RULE, width=2)
    foot = _font(SANS, 28, 600)
    d.text((left, 570), "postedweekly.com", font=foot, fill=GREEN, anchor="lm")
    small = _font(SANS, 24, 500)
    tagline = {"news": "Real news, no fluff", "bible": "Bible study in the King James Version",
               "articles": "Articles from Posted Weekly"}.get(section, "")
    if tagline:
        d.text((right, 570), tagline, font=small, fill=MUTED, anchor="rm")

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    for q in (88, 84, 80, 76, 72, 66, 60):
        img.save(out_path, "JPEG", quality=q, optimize=True, progressive=True)
        if os.path.getsize(out_path) < 200 * 1024:
            break
    return out_path


# ---------------------------------------------------------------- page discovery
def _read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def article_pages():
    """Return [(path, section)] for every article page."""
    out = []
    for p in sorted(glob.glob(os.path.join(SITE, "news", "*.html"))):
        name = os.path.basename(p)
        if re.match(r"\d{4}-\d{2}-\d{2}-.+\.html$", name):
            out.append((p, "news"))
    for p in sorted(glob.glob(os.path.join(SITE, "bible", "*.html"))):
        name = os.path.basename(p)
        if name == "index.html" or name.endswith("-guide.html"):
            continue
        out.append((p, "bible"))
    for sub in ("special", "discovery"):
        for p in sorted(glob.glob(os.path.join(SITE, "bible", sub, "*.html"))):
            name = os.path.basename(p)
            if name == "index.html" or name.endswith("-guide.html"):
                continue
            page = _read(p)
            if 'http-equiv="refresh"' in page or 'name="robots" content="noindex"' in page:
                continue
            out.append((p, "bible"))
    for p in sorted(glob.glob(os.path.join(SITE, "blog", "*.html"))):
        name = os.path.basename(p)
        if name == "index.html":
            continue
        page = _read(p)
        if 'http-equiv="refresh"' in page or "<article" not in page:
            continue
        out.append((p, "articles"))
    return out


def _strip(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def page_info(path, section, page):
    ld_headline = None
    for m in re.finditer(r'<script type="application/ld\+json">\s*(.*?)\s*</script>', page, re.S):
        try:
            data = json.loads(m.group(1))
        except Exception:
            continue
        items = data if isinstance(data, list) else data.get("@graph", [data]) if isinstance(data, dict) else []
        for it in items:
            if isinstance(it, dict) and it.get("@type") in ("NewsArticle", "Article", "BlogPosting") and it.get("headline"):
                ld_headline = it["headline"]
                break
        if ld_headline:
            break
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", page, re.S)
    headline = ld_headline or (_strip(h1.group(1)) if h1 else "")
    if not headline:
        t = re.search(r"<title>(.*?)</title>", page, re.S)
        headline = _strip(t.group(1)) if t else ""
        headline = re.sub(r"\s*\|\s*Posted Weekly.*$", "", headline)
    headline = re.sub(r"\s+", " ", html.unescape(headline)).strip()

    iso = None
    m = re.search(r'<time[^>]*datetime="(\d{4}-\d{2}-\d{2})', page)
    if m:
        iso = m.group(1)
    if not iso:
        m = re.search(r'"datePublished":\s*"(\d{4}-\d{2}-\d{2})', page)
        if m:
            iso = m.group(1)
    if not iso and section == "news":
        m = re.match(r"(\d{4}-\d{2}-\d{2})", os.path.basename(path))
        iso = m.group(1) if m else None
    date_label = ""
    if iso:
        dt = datetime.date.fromisoformat(iso)
        date_label = f"{dt.strftime('%B')} {dt.day}, {dt.year}"
    return headline, date_label


def image_rel(path, section):
    slug = os.path.splitext(os.path.basename(path))[0]
    parent = os.path.basename(os.path.dirname(path))
    if section == "bible" and parent in ("special", "discovery"):
        slug = f"{parent}-{slug}"
    return f"og/{section}/{slug}.jpg"


# ---------------------------------------------------------------- meta updates
def _set_meta(page, attr, name, value):
    pat = re.compile(r'<meta ' + attr + r'="' + re.escape(name) + r'" content="[^"]*">')
    tag = f'<meta {attr}="{name}" content="{html.escape(value, quote=True)}">'
    if pat.search(page):
        return pat.sub(lambda _: tag, page, count=1)
    anchor = None
    if name == "og:image:alt":
        anchor = (re.search(r'<meta property="og:image:height" content="[^"]*">\n', page)
                  or re.search(r'<meta property="og:image" content="[^"]*">\n', page))
    anchor = anchor or (re.search(r'<meta name="twitter:image" content="[^"]*">\n', page)
              or re.search(r'<meta property="og:image" content="[^"]*">\n', page)
              or re.search(r'<meta property="og:url" content="[^"]*">\n', page))
    if not anchor:
        return page
    return page[:anchor.end()] + tag + "\n" + page[anchor.end():]


ARTICLE_TYPES = ("NewsArticle", "Article", "BlogPosting", "ReportageNewsArticle")


def _update_ld(page, img_url):
    def fix(m):
        raw = m.group(1)
        try:
            data = json.loads(raw)
        except Exception:
            return m.group(0)
        changed = False

        def visit(obj):
            nonlocal changed
            if isinstance(obj, list):
                for o in obj:
                    visit(o)
            elif isinstance(obj, dict):
                t = obj.get("@type")
                types = t if isinstance(t, list) else [t]
                if any(x in ARTICLE_TYPES for x in types) and obj.get("headline"):
                    if obj.get("image") != img_url:
                        new = {}
                        placed = False
                        for k, v in obj.items():
                            if k == "image":
                                new["image"] = img_url
                                placed = True
                            else:
                                new[k] = v
                                if k == "description" and "image" not in obj:
                                    new["image"] = img_url
                                    placed = True
                        if not placed:
                            new["image"] = img_url
                        obj.clear()
                        obj.update(new)
                        changed = True
                if "@graph" in obj:
                    visit(obj["@graph"])
        visit(data)
        if not changed:
            return m.group(0)
        indent = 2 if "\n" in raw.strip() else None
        body = json.dumps(data, indent=indent, ensure_ascii=False)
        return m.group(0).replace(raw, body, 1)
    return re.sub(r'<script type="application/ld\+json">\s*(.*?)\s*</script>', fix, page, flags=re.S)


def update_meta(page, img_url, headline):
    alt = f"{headline} | Posted Weekly"
    page = _set_meta(page, "property", "og:image", img_url)
    page = _set_meta(page, "property", "og:image:width", str(W))
    page = _set_meta(page, "property", "og:image:height", str(H))
    page = _set_meta(page, "property", "og:image:alt", alt)
    page = _set_meta(page, "name", "twitter:card", "summary_large_image")
    page = _set_meta(page, "name", "twitter:image", img_url)
    page = _set_meta(page, "name", "twitter:image:alt", alt)
    return _update_ld(page, img_url)


# ---------------------------------------------------------------- driver
def process(path, section, force=False, check=False, quiet=False):
    page = _read(path)
    headline, date_label = page_info(path, section, page)
    rel = image_rel(path, section)
    out = os.path.join(SITE, rel)
    need_img = force or not os.path.exists(out)
    if not need_img:
        import tempfile
        fd, tmp = tempfile.mkstemp(suffix=".jpg")
        os.close(fd)
        try:
            render_card(headline, section, date_label, tmp)
            with open(tmp, "rb") as a, open(out, "rb") as b:
                need_img = a.read() != b.read()
        finally:
            os.remove(tmp)
    img_url = f"{BASE}/{rel}"
    new_page = update_meta(page, img_url, headline)
    status = []
    if need_img:
        status.append("image")
    if new_page != page:
        status.append("meta")
    if check:
        return status, headline
    if need_img:
        render_card(headline, section, date_label, out)
    if new_page != page:
        with open(path, "w", encoding="utf-8") as f:
            f.write(new_page)
    if not quiet:
        print(("updated " if status else "ok      ") + os.path.relpath(path, SITE) + (" (" + ", ".join(status) + ")" if status else ""))
    return status, headline


def update_all(force=False, check=False, quiet=False):
    stale = 0
    for path, section in article_pages():
        status, _ = process(path, section, force=force, check=check, quiet=quiet)
        stale += bool(status)
    return stale


def update_paths(paths, quiet=True):
    """Update specific pages (used by builders). Non-article paths are ignored."""
    known = {os.path.abspath(p): s for p, s in article_pages()}
    for p in paths:
        s = known.get(os.path.abspath(p))
        if s:
            process(p, s, quiet=quiet)


def refresh_after_build():
    """Called by the site builders after they write pages. Never raises, so a
    preview-image problem cannot break the daily news or Bible builds."""
    try:
        stale = 0
        for path, section in article_pages():
            status, _ = process(path, section, quiet=True)
            stale += bool(status)
        print(f"preview images: {stale} article page(s) updated" if stale else "preview images: up to date")
    except Exception as exc:  # noqa: BLE001
        print(f"preview images not updated: {exc}")
    # Search-engine improvements (seo_enhance.py): robots hints, breadcrumbs, topic
    # pages, related coverage, sitemap lastmod and the Google News sitemap.
    try:
        import seo_enhance
        seo_enhance.run()
    except Exception as exc:  # noqa: BLE001
        print(f"seo improvements not applied: {exc}")


def main():
    args = sys.argv[1:]
    force = "--force" in args
    check = "--check" in args
    files = [a for a in args if not a.startswith("--")]
    if files:
        update_paths(files, quiet=False)
        return
    stale = update_all(force=force, check=check)
    if not check:
        try:
            import seo_enhance
            seo_enhance.run()
        except Exception as exc:  # noqa: BLE001
            print(f"seo improvements not applied: {exc}")
    if check:
        print(f"{stale} article page(s) not up to date")
        sys.exit(1 if stale else 0)


if __name__ == "__main__":
    main()
