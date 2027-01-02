#!/usr/bin/env python3
"""Search-engine improvements for postedweekly.com (added Jan. 1, 2027).

Runs after the site builders and after og_preview.py, and can be run by hand:
  python3 seo_enhance.py          apply every improvement (safe to run again)
  python3 seo_enhance.py --check  report pages that are not up to date (exit 1)

What it does, without changing any article wording:
  * robots meta "index, follow, max-image-preview:large, max-snippet:-1,
    max-video-preview:-1" on every indexable page (lets Google show large
    preview images in Search, Discover and Google News).
  * News articles: removes empty <h2></h2> section headings, turns the
    "Back to News" line into a visible breadcrumb (Home > News > Topic >
    edition), links the beat label to its topic page, adds BreadcrumbList
    structured data, and adds a "Related coverage" list that links earlier and
    later stories on the same subject (same beat, shared names/keywords).
  * Bible studies and Articles: BreadcrumbList structured data.
  * NewsArticle structured data: adds inLanguage, and width/height on the
    publisher logo.
  * Topic pages /news/topic/<beat>/ listing every story in that beat, linked
    from the news pages, plus news/topics/ (all topics).
  * sitemap.xml: adds the topic pages, keeps lastmod current for the homepage,
    section pages and news articles (from news/article_times.json).
  * news-sitemap.xml: Google News sitemap with news:news tags for articles
    published in the last 48 hours; robots.txt lists both sitemaps.

Pages marked noindex, redirect pages and 404 are left alone. The script only
reads news/data/*.json for headlines and beats; it never builds article pages,
so an unpublished draft in the data files is never published by it.
"""
import collections
import datetime
import math
import glob
import html
import json
import os
import re
import sys

SITE = os.path.dirname(os.path.abspath(__file__))
if SITE not in sys.path:
    sys.path.insert(0, SITE)
from follow_cta import add_follow  # noqa: E402
BASE = "https://postedweekly.com"
AZ = datetime.timezone(datetime.timedelta(hours=-7), "MST")
E = html.escape

BEATS = [
    ("national", "National"),
    ("economy", "Economy"),
    ("defense-aviation", "Defense & Aviation"),
    ("science-tech", "Science & Tech"),
    ("arizona-southwest", "Arizona & Southwest"),
]
BEAT_NAMES = dict(BEATS)
BEAT_DESC = {
    "national": "National U.S. news from Posted Weekly: government, Congress, courts, immigration and stories that affect people across the country.",
    "economy": "Economy news from Posted Weekly: prices, jobs, taxes, interest rates, benefits and the cost of living for Americans.",
    "defense-aviation": "Defense and aviation news from Posted Weekly: the military, national security, airlines, airports and the FAA.",
    "science-tech": "Science and technology news from Posted Weekly: health, research, energy, technology and the environment.",
    "arizona-southwest": "Arizona and Southwest news from Posted Weekly: state government, local communities, water, weather and the regional economy.",
}

ROBOTS_TAG = ('<meta name="robots" content="index, follow, max-image-preview:large, '
              'max-snippet:-1, max-video-preview:-1">')

STOP = set("""a an the and or but of to in on at for from by with as is are was were be been being it its
this that these those than then so not no new says say said after before over under into about more most
least up down out off again will would can could may might must has have had do does did his her their our
your my he she they we you i us who whom which what when where why how all any each few other some such
only own same too very just also still now here there one two three first last next year years day days
week weeks month u s us's amid vs via per""".split())


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def write_if_changed(p, text, check=False):
    old = read(p) if os.path.exists(p) else None
    if old == text:
        return False
    if not check:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
    return True


def skip_page(page):
    return ('name="robots" content="noindex"' in page or 'http-equiv="refresh"' in page)


def add_robots(page):
    if 'name="robots"' in page or skip_page(page):
        return page
    m = re.search(r'<meta name="viewport"[^>]*>\n', page)
    if not m:
        return page
    return page[:m.end()] + ROBOTS_TAG + "\n" + page[m.end():]


def ld_block(obj, marker):
    return (f'<script type="application/ld+json" id="{marker}">\n'
            + json.dumps(obj, indent=2, ensure_ascii=False) + "\n</script>\n")


def set_marked_block(page, marker, obj):
    block = ld_block(obj, marker)
    pat = re.compile(r'<script type="application/ld\+json" id="' + marker + r'">.*?</script>\n', re.S)
    if pat.search(page):
        return pat.sub(lambda _: block, page, count=1)
    return page.replace("</head>", block + "</head>", 1)


def breadcrumb_ld(items):
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": name, "item": BASE + path}
            for i, (name, path) in enumerate(items)
        ],
    }


# ------------------------------------------------------------ news data
def load_news():
    """Return articles that have a published page: list of dicts."""
    times_path = os.path.join(SITE, "news", "article_times.json")
    times = json.load(open(times_path, encoding="utf-8")) if os.path.exists(times_path) else {}
    out = []
    for src in sorted(glob.glob(os.path.join(SITE, "news", "data", "*.json"))):
        try:
            ed = json.load(open(src, encoding="utf-8"))
        except Exception:
            continue
        items = list(ed.get("articles", []))
        for b in ed.get("briefs", []):
            if b.get("slug") and b.get("sections"):
                bb = dict(b)
                bb.setdefault("headline", b.get("title", ""))
                items.append(bb)
        for a in items:
            slug = a.get("slug")
            if not slug or not os.path.exists(os.path.join(SITE, "news", slug + ".html")):
                continue
            rec = times.get(slug, {})
            pub = rec.get("published") or (a.get("date", ed["date"]) + "T08:00:00-07:00")
            mod = rec.get("modified") or pub
            out.append({
                "slug": slug, "beat": a.get("beat", "national"),
                "headline": a.get("headline") or a.get("title", ""),
                "deck": a.get("deck", ""), "date": a.get("date", ed["date"]),
                "edition": ed["date"], "published": pub, "modified": max(mod, pub),
            })
    out.sort(key=lambda x: x["published"], reverse=True)
    return out


GEN_CAPS = set("""president trump u.s u.s. us united states american americans america congress senate house republican republicans
democrat democrats democratic federal state states government officials official department new news jan feb dec january
february december monday tuesday wednesday thursday friday saturday sunday cnn nbc cbs abc ap reuters associated press
axios fox year years day days all do not mother bombs east middle white secretary act law laws city council mayor county
google the it five some starting eve christmas former higher prices drivers lower-income watch parcel
a an in on at of to for and or but as by with from after before its is are was be this that""".split())
NORM = {"cuban": "cuba", "cubans": "cuba", "iranian": "iran", "iranians": "iran",
        "israeli": "israel", "israelis": "israel"}
# Broad place or institution names only count as a shared subject together with another shared term.
BROAD = {"arizona", "california", "washington", "florida", "texas", "phoenix", "miami", "court", "valley",
         "southern", "eastern", "western", "northern", "river", "security", "travel", "warning", "warnings",
         "airlines", "faa", "court",
         "european", "oregon", "colorado"}
EXTRA_STOP = {"while", "until", "through", "washington", "plan", "face", "law", "laws", "rule", "rules",
              "starting", "today", "since", "show", "data", "months", "rise", "rises", "every", "including",
              "across", "record", "effect", "takes", "customers", "returns", "signed", "let"}


def words(text):
    toks = re.findall(r"[a-z0-9][a-z0-9'\-]*", html.unescape(text).lower())
    out = set()
    for t in toks:
        t = t.strip("'-")
        if len(t) <= 2 or t in STOP or t in EXTRA_STOP or re.match(r"^\d", t):
            continue
        out.add(NORM.get(t, t))
    return out


def entities(a):
    """Capitalized names in the headline and deck (people, places, agencies), lowercased."""
    text = html.unescape(a["headline"] + " . " + a["deck"])
    out = set()
    for m in re.finditer(r"[A-Za-z][A-Za-z’'\-]*", text):
        k = m.group(0).lower().replace("’", "'")
        if not m.group(0)[0].isupper():
            continue
        if k.endswith("'s"):
            k = k[:-2]
        for part in re.split(r"[–\-]", k.strip("'-")):
            p = NORM.get(part, part)
            if p in GEN_CAPS or len(p) < 3:
                continue
            out.add(p)
    return out


def related(article, pool, exclude, n=4):
    """Stories on the same subject: both headlines name the same specific person, place or agency.

    Returns [] when nothing is clearly related, so no unrelated links are added.
    """
    docs = {o["slug"]: words(o["headline"] + " " + o["deck"]) for o in pool}
    ents = {o["slug"]: entities(o) for o in pool}
    df = collections.Counter(w for d in docs.values() for w in d)
    edf = collections.Counter(w for d in ents.values() for w in d)
    N = max(1, len(pool))

    def idf(w, d):
        return math.log((N + 1) / (d[w] + 0.5))

    mine, me = docs[article["slug"]], ents[article["slug"]]
    heads = {o["slug"]: entities({"headline": o["headline"], "deck": ""}) for o in pool}
    scored = []
    for o in pool:
        if o["slug"] == article["slug"] or o["slug"] in exclude:
            continue
        # A shared name counts only when it is in the headlines of both stories.
        shared_e = {w for w in me & ents[o["slug"]] if edf[w] <= 0.3 * N
                    and w in heads[article["slug"]] and w in heads[o["slug"]]}
        shared_w = {w for w in mine & docs[o["slug"]] if df[w] <= 0.12 * N and idf(w, df) >= 3.0}
        specific_e = shared_e - BROAD
        if specific_e:
            score = 6 * sum(idf(w, edf) for w in shared_e) + sum(idf(w, df) for w in shared_w)
        else:
            continue
        if o["beat"] == article["beat"]:
            score += 0.3
        scored.append((score, o["published"], o))
    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return [o for _, _, o in scored[:n]]


def long_date(d):
    dt = datetime.date.fromisoformat(d)
    return f"{dt.strftime('%B')} {dt.day}, {dt.year}"


def short_date(d):
    dt = datetime.date.fromisoformat(d)
    return f"{dt.strftime('%b')} {dt.day}, {dt.year}"


def beat_pill(beat):
    return f'<span class="beat beat-{beat}">{E(BEAT_NAMES.get(beat, beat))}</span>'


# ------------------------------------------------------------ news articles
def enhance_news_article(path, art, pool, check=False):
    page = orig = read(path)
    if skip_page(page):
        return False
    page = add_robots(page)
    page = re.sub(r"[ \t]*<h2>\s*</h2>\n?", "", page)

    beat = art["beat"]
    topic_path = f"/news/topic/{beat}/"
    topic_name = BEAT_NAMES.get(beat, beat)
    ed = art["edition"]

    # Visible breadcrumb in place of the "Back to News" line.
    crumb = (
        '  <nav class="seo-crumb" aria-label="Breadcrumb"><ol>'
        '<li><a href="/">Home</a></li>'
        '<li><a href="/news/">News</a></li>'
        f'<li><a href="{topic_path}">{E(topic_name)}</a></li>'
        f'<li><a href="/news/{ed}.html">{E(long_date(ed))} edition</a></li>'
        '</ol></nav>'
    )
    crumb_pat = re.compile(r'  <nav class="seo-crumb" aria-label="Breadcrumb">.*?</nav>', re.S)
    if crumb_pat.search(page):
        page = crumb_pat.sub(lambda _: crumb, page, count=1)
    else:
        page = page.replace('  <p class="news-back"><a href="/news/">&larr; Back to News</a></p>', crumb, 1)

    # Beat label links to the topic page (first occurrence, in the article header).
    plain = f'<p class="news-meta">{beat_pill(beat)}'
    linked = f'<p class="news-meta"><a class="beat-link" href="{topic_path}">{beat_pill(beat)}</a>'
    if plain in page:
        page = page.replace(plain, linked, 1)

    # Breadcrumb structured data.
    page = set_marked_block(page, "seo-breadcrumb", breadcrumb_ld([
        ("Home", "/"), ("News", "/news/"), (topic_name, topic_path),
        (art["headline"], f"/news/{art['slug']}.html"),
    ]))

    # NewsArticle extras.
    def fix_ld(m):
        raw = m.group(1)
        try:
            data = json.loads(raw)
        except Exception:
            return m.group(0)
        if not isinstance(data, dict) or data.get("@type") != "NewsArticle":
            return m.group(0)
        data.setdefault("inLanguage", "en-US")
        logo = data.get("publisher", {}).get("logo")
        if isinstance(logo, dict):
            logo.setdefault("width", 180)
            logo.setdefault("height", 180)
        body = json.dumps(data, indent=2, ensure_ascii=False)
        return m.group(0).replace(raw, body, 1)
    page = re.sub(r'<script type="application/ld\+json">\s*(.*?)\s*</script>', fix_ld, page, flags=re.S)

    # Related coverage across editions.
    more_links = set()
    m = re.search(r'<nav class="news-more".*?</nav>', page, re.S)
    if m:
        more_links = {h[len("/news/"):-len(".html")] for h in re.findall(r'href="(/news/[^"]+\.html)"', m.group(0))}
    rel = related(art, pool, more_links)
    rel_pat = re.compile(r'  <nav class="news-more seo-related".*?</nav>\n', re.S)
    page = rel_pat.sub("", page)
    if rel:
        lis = "\n".join(
            f'      <li><a href="/news/{o["slug"]}.html"><span class="news-meta">{beat_pill(o["beat"])}'
            f'<time datetime="{o["date"]}">{short_date(o["date"])}</time></span>'
            f'<span class="more-title">{E(o["headline"])}</span></a></li>'
            for o in rel)
        block = (
            '  <nav class="news-more seo-related" aria-labelledby="related-title">\n'
            '    <h2 id="related-title">Related coverage</h2>\n'
            '    <ul>\n' + lis + '\n    </ul>\n'
            f'    <p class="news-back"><a href="{topic_path}">All {E(topic_name)} news &rarr;</a></p>\n'
            '  </nav>\n'
        )
        anchor = '  <nav class="news-more" aria-labelledby="more-title">'
        if anchor in page:
            page = page.replace(anchor, block + anchor, 1)
    return write_if_changed(path, page, check) if page != orig else False


# ------------------------------------------------------------ other pages
def enhance_generic(path, check=False):
    page = read(path)
    if skip_page(page):
        return False
    new = add_robots(page)
    rel = os.path.relpath(path, SITE).replace(os.sep, "/")
    crumbs = None
    if rel.startswith("bible/") and rel.endswith(".html") and not rel.endswith("-guide.html") \
            and not rel.endswith("index.html") and "<article" in page:
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", page, re.S)
        title = html.unescape(re.sub(r"<[^>]+>", "", h1.group(1))).strip() if h1 else ""
        crumbs = [("Home", "/"), ("Bible", "/bible/")]
        if rel.startswith("bible/discovery/"):
            crumbs.append(("Discover the Bible", "/bible/discovery/"))
        elif rel.startswith("bible/special/"):
            crumbs.append(("Special Articles", "/bible/special/"))
        crumbs.append((title, "/" + rel))
    elif rel.startswith("blog/") and rel.endswith(".html") and not rel.endswith("index.html") and "<article" in page:
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", page, re.S)
        title = html.unescape(re.sub(r"<[^>]+>", "", h1.group(1))).strip() if h1 else ""
        crumbs = [("Home", "/"), ("Articles", "/articles/"), (title, "/" + rel)]
    elif re.match(r"news/\d{4}-\d{2}-\d{2}\.html$", rel):
        d = rel[5:15]
        crumbs = [("Home", "/"), ("News", "/news/"), (long_date(d) + " edition", "/" + rel)]
    if crumbs:
        new = set_marked_block(new, "seo-breadcrumb", breadcrumb_ld(crumbs))
    if rel in ("news/index.html",) or re.match(r"news/\d{4}-\d{2}-\d{2}\.html$", rel):
        new = add_topic_nav(new)
    return write_if_changed(path, new, check)


def topic_nav_html():
    links = " ".join(f'<a href="/news/topic/{k}/">{E(v)}</a>' for k, v in BEATS)
    return ('  <nav class="seo-topics" aria-label="News topics"><span>Topics:</span> '
            + links + ' <a href="/news/topics/">All topics</a></nav>\n')


def add_topic_nav(page):
    nav = topic_nav_html()
    pat = re.compile(r'  <nav class="seo-topics".*?</nav>\n', re.S)
    if pat.search(page):
        return pat.sub(lambda _: nav, page, count=1)
    anchor = '  <section class="news-archive"'
    if anchor in page:
        return page.replace(anchor, nav + anchor, 1)
    return page


# ------------------------------------------------------------ topic pages
def page_shell(title, desc, canon, ld_list, body, body_class="news-page"):
    lds = "\n".join('<script type="application/ld+json">\n' + json.dumps(o, indent=2, ensure_ascii=False) + "\n</script>"
                    for o in ld_list)
    return f"""<!doctype html>
<html lang="en">
<head>
<script async src="https://www.googletagmanager.com/gtag/js?id=G-X2KCDVCK8C"></script><script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','G-X2KCDVCK8C');</script>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{ROBOTS_TAG}
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{canon}">
<link rel="alternate" type="application/rss+xml" title="Posted Weekly News" href="https://postedweekly.com/news/feed.xml">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta name="theme-color" content="#2f6f5e">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Posted Weekly">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{BASE}/assets/share-default.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Posted Weekly: news, Bible studies, and articles">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{E(title)}">
<meta name="twitter:description" content="{E(desc)}">
<meta name="twitter:image" content="{BASE}/assets/share-default.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400..700;1,6..72,400..600&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap">
<link rel="stylesheet" href="/styles.css">
{lds}
</head>
<body class="{body_class}">
<a class="skip" href="#main">Skip to content</a>
<header class="top"><div class="wrap">
  <a class="logo" href="/">Posted Weekly</a>
  <nav aria-label="Primary">
    <a href="/news/" aria-current="page">News</a>
    <a href="/bible/">Bible</a>
    <a href="/articles/">Articles</a>
  </nav>
</div></header>
<main id="main">
<div class="wrap seo-topic-page">
{body}
</div>
</main>
<footer><div class="wrap">
  <span class="brand">Posted Weekly</span>
  <span>&copy; 2026 Posted Weekly &middot; <a href="mailto:hello@postedweekly.com">hello@postedweekly.com</a> &middot; <a href="/news/feed.xml" type="application/rss+xml">RSS</a> &middot; <a href="/about/">About</a></span>
</div></footer>
</body>
</html>
"""


def story_list(items):
    return "\n".join(
        f'      <li><a href="/news/{o["slug"]}.html"><span class="news-meta">{beat_pill(o["beat"])}'
        f'<time datetime="{o["date"]}">{short_date(o["date"])}</time></span>'
        f'<span class="more-title">{E(o["headline"])}</span>'
        + (f'<span class="seo-deck">{E(o["deck"])}</span>' if o["deck"] else "")
        + '</a></li>'
        for o in items)


def build_topic_pages(pool, check=False):
    changed = []
    for key, name in BEATS:
        items = [a for a in pool if a["beat"] == key]
        path = f"/news/topic/{key}/"
        canon = BASE + path
        title = f"{name} News | Posted Weekly"
        desc = BEAT_DESC[key]
        others = " ".join(f'<a href="/news/topic/{k}/">{E(v)}</a>' for k, v in BEATS if k != key)
        body = (
            '  <nav class="seo-crumb" aria-label="Breadcrumb"><ol><li><a href="/">Home</a></li>'
            f'<li><a href="/news/">News</a></li><li><span aria-current="page">{E(name)}</span></li></ol></nav>\n'
            f'  <h1>{E(name)} news</h1>\n'
            f'  <p class="seo-topic-intro">{E(desc)} <a href="/news/">See today\'s edition</a>.</p>\n'
            f'  <p class="seo-topic-count">{len(items)} stories, newest first</p>\n'
            '  <ul class="seo-topic-list">\n' + story_list(items) + '\n  </ul>\n'
            f'  <nav class="seo-topics" aria-label="Other news topics"><span>Other topics:</span> {others}</nav>'
        )
        ld = {
            "@context": "https://schema.org", "@type": "CollectionPage",
            "name": f"{name} news", "description": desc, "url": canon, "inLanguage": "en-US",
            "isAccessibleForFree": True,
            "publisher": {"@type": "Organization", "name": "Posted Weekly", "url": BASE + "/"},
            "mainEntity": {"@type": "ItemList", "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "url": f"{BASE}/news/{a['slug']}.html", "name": a["headline"]}
                for i, a in enumerate(items)]},
        }
        crumb = breadcrumb_ld([("Home", "/"), ("News", "/news/"), (name, path)])
        out = os.path.join(SITE, "news", "topic", key, "index.html")
        if write_if_changed(out, add_follow(page_shell(title, desc, canon, [ld, crumb], body), os.path.relpath(out, SITE)), check):
            changed.append(os.path.relpath(out, SITE))
    # All topics
    canon = BASE + "/news/topics/"
    lis = "\n".join(
        f'      <li><a href="/news/topic/{k}/"><span class="news-meta">{beat_pill(k)}</span>'
        f'<span class="more-title">{E(v)} news</span>'
        f'<span class="seo-deck">{sum(1 for a in pool if a["beat"] == k)} stories</span></a></li>'
        for k, v in BEATS)
    body = (
        '  <nav class="seo-crumb" aria-label="Breadcrumb"><ol><li><a href="/">Home</a></li>'
        '<li><a href="/news/">News</a></li><li><span aria-current="page">Topics</span></li></ol></nav>\n'
        '  <h1>News topics</h1>\n'
        '  <p class="seo-topic-intro">Browse Posted Weekly news by topic. <a href="/news/">See today\'s edition</a>.</p>\n'
        '  <ul class="seo-topic-list">\n' + lis + '\n  </ul>'
    )
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": "News topics",
          "url": canon, "inLanguage": "en-US",
          "publisher": {"@type": "Organization", "name": "Posted Weekly", "url": BASE + "/"}}
    crumb = breadcrumb_ld([("Home", "/"), ("News", "/news/"), ("Topics", "/news/topics/")])
    out = os.path.join(SITE, "news", "topics", "index.html")
    if write_if_changed(out, add_follow(page_shell("News Topics | Posted Weekly",
                                        "Browse Posted Weekly news by topic: National, Economy, Defense & Aviation, Science & Tech, and Arizona & Southwest.",
                                        canon, [ld, crumb], body), os.path.relpath(out, SITE)), check):
        changed.append(os.path.relpath(out, SITE))
    return changed


# ------------------------------------------------------------ sitemaps
def update_sitemap(pool, check=False):
    path = os.path.join(SITE, "sitemap.xml")
    xml = read(path)
    times_path = os.path.join(SITE, "news", "article_times.json")
    latest = max((a["edition"] for a in pool), default=None)
    mods = {}
    for a in pool:
        mods[f"{BASE}/news/{a['slug']}.html"] = a["modified"][:10]
    if latest:
        for u in (f"{BASE}/", f"{BASE}/news/"):
            mods[u] = latest

    def fix(m):
        loc, lm = m.group(1), m.group(2)
        new = mods.get(loc)
        if new and new > lm:
            lm = new
        return f"<loc>{loc}</loc><lastmod>{lm}</lastmod>"
    xml = re.sub(r"<loc>([^<]+)</loc><lastmod>([^<]+)</lastmod>", fix, xml)
    add = []
    topics = [(f"{BASE}/news/topics/", None)] + [(f"{BASE}/news/topic/{k}/", k) for k, _ in BEATS]
    for u, k in topics:
        if f"<loc>{u}</loc>" in xml:
            continue
        ds = [a["modified"][:10] for a in pool if k is None or a["beat"] == k]
        add.append(f"  <url><loc>{u}</loc><lastmod>{max(ds) if ds else latest}</lastmod></url>\n")
    if add:
        xml = xml.replace("</urlset>", "".join(add) + "</urlset>", 1)
    # refresh topic lastmod
    def fixt(m):
        loc, lm = m.group(1), m.group(2)
        k = None
        if loc == f"{BASE}/news/topics/":
            ds = [a["modified"][:10] for a in pool]
        elif loc.startswith(f"{BASE}/news/topic/"):
            k = loc[len(f"{BASE}/news/topic/"):].strip("/")
            ds = [a["modified"][:10] for a in pool if a["beat"] == k]
        else:
            return m.group(0)
        return f"<loc>{loc}</loc><lastmod>{max(ds) if ds else lm}</lastmod>"
    xml = re.sub(r"<loc>([^<]+)</loc><lastmod>([^<]+)</lastmod>", fixt, xml)
    return write_if_changed(path, xml, check)


def build_news_sitemap(pool, check=False, now=None):
    now = now or datetime.datetime.now(AZ)
    cutoff = now - datetime.timedelta(hours=48)
    rows = []
    for a in pool:
        try:
            pub = datetime.datetime.fromisoformat(a["published"])
        except ValueError:
            continue
        if pub.tzinfo is None:
            pub = pub.replace(tzinfo=AZ)
        if pub < cutoff or pub > now + datetime.timedelta(hours=1):
            continue
        rows.append(
            "  <url>\n"
            f"    <loc>{BASE}/news/{a['slug']}.html</loc>\n"
            "    <news:news>\n"
            "      <news:publication>\n"
            "        <news:name>Posted Weekly</news:name>\n"
            "        <news:language>en</news:language>\n"
            "      </news:publication>\n"
            f"      <news:publication_date>{pub.isoformat()}</news:publication_date>\n"
            f"      <news:title>{E(a['headline'])}</news:title>\n"
            "    </news:news>\n"
            "  </url>\n")
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
           '        xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">\n'
           + "".join(rows) + "</urlset>\n")
    return write_if_changed(os.path.join(SITE, "news-sitemap.xml"), xml, check), len(rows)


def update_robots(check=False):
    path = os.path.join(SITE, "robots.txt")
    txt = read(path) if os.path.exists(path) else "User-agent: *\nAllow: /\n"
    line = f"Sitemap: {BASE}/news-sitemap.xml"
    if line not in txt:
        if not txt.endswith("\n"):
            txt += "\n"
        txt += line + "\n"
    return write_if_changed(path, txt, check)


# ------------------------------------------------------------ driver
def all_html():
    out = []
    for p in glob.glob(os.path.join(SITE, "**", "*.html"), recursive=True):
        rel = os.path.relpath(p, SITE)
        if rel.startswith(".") or "/topic/" in rel or rel.startswith("news/topics/"):
            continue
        out.append(p)
    return sorted(out)


def run(check=False, quiet=False):
    pool = load_news()
    by_slug = {a["slug"]: a for a in pool}
    changed = []
    for p in all_html():
        rel = os.path.relpath(p, SITE).replace(os.sep, "/")
        m = re.match(r"news/(\d{4}-\d{2}-\d{2}-.+)\.html$", rel)
        if m and m.group(1) in by_slug:
            if enhance_news_article(p, by_slug[m.group(1)], pool, check):
                changed.append(rel)
        elif m:
            if enhance_generic(p, check):
                changed.append(rel)
        else:
            if enhance_generic(p, check):
                changed.append(rel)
    changed += build_topic_pages(pool, check)
    for path in sorted(glob.glob(os.path.join(SITE, "**", "*.html"), recursive=True)):
        rel = os.path.relpath(path, SITE).replace(os.sep, "/")
        if rel.startswith("."):
            continue
        page = read(path)
        new = add_follow(page, rel)
        if new != page:
            write_if_changed(path, new, check)
            if rel not in changed:
                changed.append(rel)
    if update_sitemap(pool, check):
        changed.append("sitemap.xml")
    ns, n = build_news_sitemap(pool, check)
    if ns:
        changed.append("news-sitemap.xml")
    if update_robots(check):
        changed.append("robots.txt")
    if not quiet:
        verb = "need updating" if check else "updated"
        print(f"seo: {len(changed)} file(s) {verb}; news sitemap lists {n} article(s) from the last 48 hours")
        for c in changed:
            print("  " + c)
    return changed


def refresh_after_build():
    """Called by the builders (through og_preview.py). Never raises."""
    try:
        run(quiet=False)
    except Exception as exc:  # noqa: BLE001
        print(f"seo improvements not applied: {exc}")


if __name__ == "__main__":
    res = run(check="--check" in sys.argv[1:])
    if "--check" in sys.argv[1:] and res:
        sys.exit(1)
