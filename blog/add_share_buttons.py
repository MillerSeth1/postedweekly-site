#!/usr/bin/env python3
"""Add (or refresh) share buttons on the static blog posts in blog/.

Usage: python3 blog/add_share_buttons.py

For every blog/<slug>.html except blog/index.html:
  - inserts a "Share" row right under the <h1> and another at the end of the
    article (before the "Keep reading" box, or before the back link);
  - adds <script src="/assets/share.js" defer></script> before </body>;
  - fills in any missing Open Graph / Twitter card tags. If og:image is missing
    or is the old sales og-image.png, it uses the post's cover image, or
    assets/share-default.png when the post has no cover;
  - adds the email sign-up box (the same one the news pages use, from
    news/build_news.py signup_box, with "Morning news brief" checked and
    "Bible study" unchecked) right after the article body, just above the end
    share row and the "Keep reading" box, plus its script before </body>.

Pages that are redirects (a meta refresh, such as the old Christmas article
address) are skipped.

The shared URL is the page's canonical URL. Safe to run again: existing share
rows are replaced, never duplicated. Run it after adding a new blog post.
"""
import glob, html, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
sys.path.insert(0, SITE)
from share import share_row, share_script  # noqa: E402
sys.path.insert(0, os.path.join(SITE, "news"))
from build_news import signup_box, SIGNUP_SCRIPT  # noqa: E402

BASE = "https://postedweekly.com"
E = html.escape
SIGNUP_RE = re.compile(r'\n?[ \t]*<section class="brief-signup[^"]*" aria-labelledby="[^"]*">.*?</section>', re.S)
ROW_RE = re.compile(r'\n?<div class="share-row share-row-(?:top|bottom)" data-share .*?</div>', re.S)


def meta(page, attr, name):
    m = re.search(r'<meta ' + attr + r'="' + re.escape(name) + r'" content="([^"]*)"', page)
    return m.group(1) if m else None


def set_meta(page, attr, name, value):
    pat = re.compile(r'<meta ' + attr + r'="' + re.escape(name) + r'" content="[^"]*">')
    tag = f'<meta {attr}="{name}" content="{E(value, quote=True)}">'
    if pat.search(page):
        return pat.sub(lambda _: tag, page, count=1)
    anchor = re.search(r'<meta name="twitter:image" content="[^"]*">\n', page) or re.search(r'<meta property="og:url" content="[^"]*">\n', page)
    if not anchor:
        anchor = re.search(r'<link rel="canonical" href="[^"]*">\n', page)
    return page[:anchor.end()] + tag + "\n" + page[anchor.end():]


def fix_og(page, slug):
    canon = re.search(r'<link rel="canonical" href="([^"]*)"', page)
    canon = canon.group(1) if canon else f"{BASE}/blog/{slug}.html"
    title = meta(page, "property", "og:title")
    if not title:
        t = re.search(r"<title>(.*?)</title>", page, re.S).group(1)
        title = html.unescape(re.sub(r"\s*\|\s*Posted Weekly\s*$", "", t)).strip()
    desc = meta(page, "property", "og:description") or meta(page, "name", "description") or ""
    desc = html.unescape(desc)
    cover = re.search(r'<figure class="post-cover">\s*<img src="([^"]+)"', page)
    img = meta(page, "property", "og:image")
    if not img or img.endswith("/og-image.png"):
        img = BASE + cover.group(1) if cover else BASE + "/assets/share-default.png"
    page = set_meta(page, "property", "og:type", "article")
    page = set_meta(page, "property", "og:site_name", "Posted Weekly")
    page = set_meta(page, "property", "og:title", html.unescape(title))
    page = set_meta(page, "property", "og:description", desc)
    page = set_meta(page, "property", "og:url", canon)
    page = set_meta(page, "property", "og:image", img)
    try:
        from PIL import Image
        local = img.replace(BASE + "/", "", 1)
        if img.startswith(BASE + "/") and os.path.exists(os.path.join(SITE, local)):
            w, h = Image.open(os.path.join(SITE, local)).size
            page = set_meta(page, "property", "og:image:width", str(w))
            page = set_meta(page, "property", "og:image:height", str(h))
    except ImportError:
        pass
    page = set_meta(page, "name", "twitter:card", "summary_large_image" if img else "summary")
    page = set_meta(page, "name", "twitter:title", html.unescape(title))
    page = set_meta(page, "name", "twitter:description", desc)
    page = set_meta(page, "name", "twitter:image", img)
    return page, canon


def process(path):
    slug = os.path.splitext(os.path.basename(path))[0]
    page = open(path, encoding="utf-8").read()
    orig = page
    if 'http-equiv="refresh"' in page or "<article" not in page:
        print("skipped (redirect) " + os.path.relpath(path, SITE))
        return
    page = SIGNUP_RE.sub("", page)
    page = page.replace("\n" + SIGNUP_SCRIPT, "").replace(SIGNUP_SCRIPT + "\n", "").replace(SIGNUP_SCRIPT, "")
    page = ROW_RE.sub("", page)
    page, canon = fix_og(page, slug)
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", page, re.S)
    title = html.unescape(re.sub(r"<[^>]+>", "", h1.group(1))).strip()
    top = share_row(canon, title, "blog", slug, "top", label="Share this article")
    bottom = share_row(canon, title, "blog", slug, "bottom", label="Share this article")
    page = page[:h1.end()] + "\n" + top + page[h1.end():]
    if '<div class="post-related">' in page:
        i = page.index('<div class="post-related">')
    elif '<p class="post-back">' in page:
        i = page.index('<p class="post-back">')
    else:
        i = page.index("</article>")
    signup = signup_box(compact=True, uid="blog-" + slug, default="news")
    page = page[:i] + signup + "\n" + bottom + "\n" + page[i:]
    if share_script() not in page:
        page = page.replace("</body>", share_script() + "\n</body>", 1)
    if SIGNUP_SCRIPT not in page:
        page = page.replace("</body>", SIGNUP_SCRIPT + "\n</body>", 1)
    if page != orig:
        open(path, "w", encoding="utf-8").write(page)
    print(("updated " if page != orig else "unchanged ") + os.path.relpath(path, SITE))


def main():
    for p in sorted(glob.glob(os.path.join(HERE, "*.html"))):
        if os.path.basename(p) == "index.html":
            continue
        process(p)


def refresh_preview_images():
    """Give every article page its own social/search preview image (og_preview.py)."""
    import sys as _sys
    if SITE not in _sys.path:
        _sys.path.insert(0, SITE)
    try:
        import og_preview
        og_preview.refresh_after_build()
    except Exception as exc:
        print(f"preview images not updated: {exc}")


if __name__ == "__main__":
    main()
    refresh_preview_images()
