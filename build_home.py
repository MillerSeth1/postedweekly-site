#!/usr/bin/env python3
"""Build the Posted Weekly homepage (index.html).

Usage: python3 build_home.py

Pulls together the three sections of the site:
  News      the newest edition in news/editions.json (lead story + other lead articles + brief headlines)
  Bible     the newest verse-by-verse study in bible/studies.json, plus links to the three Bible tabs
  Articles  the four newest articles listed on articles/index.html

The news and Bible builders call build() after they publish, so the homepage
stays current without a manual step. The email sign-up bar and its script are
copied from articles/index.html so the FormSubmit form stays identical.
"""
import datetime, html, json, os, re

SITE = os.path.dirname(os.path.abspath(__file__))
BASE = "https://postedweekly.com"
E = html.escape

GA = ('<script async src="https://www.googletagmanager.com/gtag/js?id=G-X2KCDVCK8C"></script>'
      "<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}"
      "gtag('js',new Date());gtag('config','G-X2KCDVCK8C');</script>")

BEAT_NAMES = {
    "national": "National", "economy": "Economy", "defense-aviation": "Defense &amp; Aviation",
    "science-tech": "Science &amp; Tech", "arizona-southwest": "Arizona &amp; Southwest",
}
CAT_NAMES = {"golf": "Golf", "aviation": "Aviation", "home-health": "Home &amp; Health", "small-business": "Small Business"}


def read(path):
    with open(os.path.join(SITE, path), encoding="utf-8") as f:
        return f.read()


def long_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.strftime('%A')}, {d.strftime('%B')} {d.day}, {d.year}"


def short_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.strftime('%b')} {d.day}, {d.year}"


def beat_label(beat):
    return BEAT_NAMES.get(beat, E(beat.replace("-", " ").title()))


def load_news():
    idx = json.loads(read("news/editions.json"))
    latest = idx["latest"]
    entry = next(e for e in idx["editions"] if e["date"] == latest)
    return json.loads(read(entry["data"]))


def load_bible():
    idx = json.loads(read("bible/studies.json"))
    studies = idx.get("studies", [])
    latest = idx.get("latest")
    cur = next((s for s in studies if s["slug"] == latest), studies[-1] if studies else None)
    data = json.loads(read(cur["data"])) if cur else {}
    return cur, data


def load_articles(limit=4):
    s = read("articles/index.html")
    items = []
    for m in re.finditer(r'<a class="(card|featured)" href="([^"]+)" data-cat="([^"]+)">(.*?)</a>', s, re.S):
        body = m.group(4)
        title = re.search(r"<h[23]>(.*?)</h[23]>", body, re.S)
        if m.group(1) == "featured":
            desc = re.search(r'<span class="excerpt">(.*?)</span>', body, re.S)
        else:
            desc = re.search(r"</h3>\s*<p>(.*?)</p>", body, re.S)
        tm = re.search(r'<time datetime="([^"]+)">(.*?)</time>([^<]*)</', body)
        img = re.search(r'<img src="([^"]+)" alt="([^"]*)"', body)
        items.append({
            "href": m.group(2), "cat": m.group(3),
            "title": title.group(1).strip() if title else "",
            "desc": desc.group(1).strip() if desc else "",
            "date": tm.group(1) if tm else "", "date_text": tm.group(2) if tm else "",
            "read": (tm.group(3).strip(" ·") if tm else ""),
            "img": img.group(1) if img else "", "alt": img.group(2) if img else "",
        })
    items.sort(key=lambda x: x["date"], reverse=True)
    return items[:limit]


def signup_parts():
    s = read("articles/index.html")
    a = s.find('<div class="wrap signup-bar-wrap">')
    b = s.find('<div class="wrap filters"')
    bar = s[a:b].strip()
    scripts = [m.group(0) for m in re.finditer(r"<script>.*?</script>", s, re.S)
               if "brief-signup-form" in m.group(0) and "formsubmit" in m.group(0)]
    if not bar or not scripts:
        raise SystemExit("build_home: could not find the sign-up bar or its script in articles/index.html")
    return bar, scripts[-1]


def news_html(ed):
    arts = ed.get("articles", [])
    briefs = ed.get("briefs", [])
    if not arts:
        return ""
    lead = arts[0]
    d = ed["date"]
    out = [f'''<section class="home-sec home-news" aria-labelledby="home-news-title"><div class="wrap">
  <div class="home-sec-head">
    <div><p class="eyebrow">News</p><h2 id="home-news-title">Today&rsquo;s top stories</h2></div>
    <p class="home-sec-meta"><time datetime="{d}">{long_date(d)}</time> edition</p>
    <a class="more-link" href="/news/">All of today&rsquo;s news <span class="arrow" aria-hidden="true">&rarr;</span></a>
  </div>
  <div class="home-news-grid">
    <article class="home-lead" data-beat="{E(lead['beat'])}">
      <p class="news-meta"><span class="beat beat-{E(lead['beat'])}">{beat_label(lead['beat'])}</span><span class="orig-label">Posted Weekly original</span></p>
      <h3 class="home-lead-title"><a href="/news/{E(lead['slug'])}.html">{E(lead['headline'])}</a></h3>
      <p class="home-lead-deck">{E(lead.get('deck', ''))}</p>
      <p class="home-lead-sum">{E(lead.get('summary', ''))}</p>
      <p class="home-lead-foot"><a class="read-full" href="/news/{E(lead['slug'])}.html">Read full article <span aria-hidden="true">&rarr;</span></a></p>
    </article>
    <div class="home-news-side">''']
    for a in arts[1:3]:
        out.append(f'''      <article class="home-side-story" data-beat="{E(a['beat'])}">
        <p class="news-meta"><span class="beat beat-{E(a['beat'])}">{beat_label(a['beat'])}</span></p>
        <h3 class="home-side-title"><a href="/news/{E(a['slug'])}.html">{E(a['headline'])}</a></h3>
        <p class="home-side-deck">{E(a.get('deck', ''))}</p>
      </article>''')
    if briefs:
        out.append('''      <div class="home-briefs">
        <p class="home-briefs-head">Daily U.S. Brief</p>
        <ul>''')
        for b in briefs:
            href = f"/news/{b['slug']}.html" if b.get("slug") else "/news/"
            out.append(f'''          <li><a href="{href}">{E(b.get('headline') or b['title'])}</a></li>''')
        out.append('''        </ul>
      </div>''')
    out.append('''    </div>
  </div>
</div></section>''')
    return "\n".join(out)


def bible_html(cur, data):
    if not cur:
        return ""
    kv = data.get("key_verse") or {}
    kv_html = ""
    if not kv.get("text") and kv.get("verses"):
        want = {(v.get("chapter"), v.get("n")) for v in kv["verses"]}
        kv = dict(kv, text=" ".join(v["text"].strip() for v in data.get("verses", []) if (v.get("chapter"), v.get("n")) in want))
    if kv.get("text"):
        ref = kv.get("ref") or kv.get("reference") or ""
        kv_html = f'''
      <figure class="home-keyverse">
        <figcaption>Key verse</figcaption>
        <blockquote>&ldquo;{E(kv['text'])}&rdquo;</blockquote>
        <p>{E(ref)}{' (KJV)' if ref and 'KJV' not in ref else ''}</p>
      </figure>'''
    label = f"{E(cur.get('book', ''))}, Study {cur.get('study', '')}".strip(", ")
    return f'''<section class="home-sec home-bible" aria-labelledby="home-bible-title"><div class="wrap">
  <div class="home-sec-head">
    <div><p class="eyebrow">Bible &middot; King James Version</p><h2 id="home-bible-title">Latest Bible study</h2></div>
    <a class="more-link" href="/bible/">All Bible studies <span class="arrow" aria-hidden="true">&rarr;</span></a>
  </div>
  <div class="home-bible-grid">
    <article class="home-bible-feature">
      <p class="bible-label"><span class="beat beat-bible">{label}</span><span>{E(cur.get('passage', ''))}</span><span aria-hidden="true">&middot;</span><time datetime="{cur['date']}">{short_date(cur['date'])}</time></p>
      <h3 class="home-bible-title"><a href="/{E(cur['file'])}">{E(cur['title'])}</a></h3>
      <p class="home-bible-deck">{E(data.get('deck', ''))}</p>{kv_html}
      <p class="home-lead-foot"><a class="read-full" href="/{E(cur['file'])}">Read the study <span aria-hidden="true">&rarr;</span></a></p>
    </article>
    <nav class="home-bible-links" aria-label="Bible sections">
      <a href="/bible/"><span class="home-bl-name">Verse by Verse</span><span class="home-bl-desc">Through the Bible, Genesis to Revelation. Sundays and Wednesdays.</span></a>
      <a href="/bible/discovery/"><span class="home-bl-name">Discover the Bible</span><span class="home-bl-desc">Topical Bible studies. Fridays.</span></a>
      <a href="/bible/special/"><span class="home-bl-name">Special Articles</span><span class="home-bl-desc">Seasonal features, such as the birth of Christ.</span></a>
    </nav>
  </div>
</div></section>'''


def articles_html(items):
    if not items:
        return ""
    cards = []
    for a in items:
        cards.append(f'''    <a class="card" href="{E(a['href'])}" data-cat="{E(a['cat'])}">
      <span class="thumb"><img src="{E(a['img'])}" alt="{E(a['alt'])}" width="1200" height="750" loading="lazy" decoding="async"></span>
      <span class="card-body">
        <span class="tag">{CAT_NAMES.get(a['cat'], E(a['cat']))}</span>
        <h3>{a['title']}</h3>
        <p>{a['desc']}</p>
        <p class="meta"><time datetime="{a['date']}">{a['date_text']}</time>{' &middot; ' + a['read'] if a['read'] else ''}</p>
      </span>
    </a>''')
    return '''<section class="home-sec home-articles" aria-labelledby="home-articles-title"><div class="wrap">
  <div class="home-sec-head">
    <div><p class="eyebrow">Articles</p><h2 id="home-articles-title">Recent articles</h2></div>
    <a class="more-link" href="/articles/">All articles <span class="arrow" aria-hidden="true">&rarr;</span></a>
  </div>
  <div class="home-article-grid">
''' + "\n".join(cards) + '''
  </div>
</div></section>'''


def build():
    ed = load_news()
    cur, bdata = load_bible()
    arts = load_articles()
    bar, signup_script = signup_parts()
    d = ed["date"]
    title = "Posted Weekly | Real U.S. News, KJV Bible Studies &amp; Articles"
    desc = "Real U.S. news every morning with no fluff, verse-by-verse KJV Bible studies, and practical articles on golf, aviation and more. Free to read."
    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "@id": BASE + "/#website",
                "name": "Posted Weekly",
                "url": BASE + "/",
                "description": "Real U.S. news every morning, KJV Bible studies, and practical articles. Free to read.",
                "publisher": {"@id": BASE + "/#organization"},
                "inLanguage": "en-US",
            },
            {
                "@type": "Organization",
                "@id": BASE + "/#organization",
                "name": "Posted Weekly",
                "url": BASE + "/",
                "logo": BASE + "/apple-touch-icon.png",
                "email": "hello@postedweekly.com",
            },
        ],
    }
    page = f'''<!doctype html>
<html lang="en">
<head>
{GA}
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{BASE}/">
<link rel="alternate" type="application/rss+xml" title="Posted Weekly News" href="{BASE}/news/feed.xml">
<link rel="alternate" type="application/rss+xml" title="Posted Weekly Bible Study" href="{BASE}/bible/feed.xml">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta name="theme-color" content="#1E4D40">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Posted Weekly">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{BASE}/">
<meta property="og:image" content="{BASE}/assets/share-default.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{desc}">
<meta name="twitter:image" content="{BASE}/assets/share-default.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400..700;1,6..72,400..600&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap">
<link rel="stylesheet" href="/styles.css">
<script type="application/ld+json">
{json.dumps(ld, indent=2, ensure_ascii=False)}
</script>
</head>
<body class="home-page">
<a class="skip" href="#main">Skip to content</a>
<header class="top"><div class="wrap">
  <a class="logo" href="/" aria-current="page">Posted Weekly</a>
  <nav aria-label="Primary">
    <a href="/news/">News</a>
    <a href="/bible/">Bible</a>
    <a href="/articles/">Articles</a>
  </nav>
</div></header>
<main id="main">
<section class="home-hero"><div class="wrap">
  <p class="home-hero-date"><time datetime="{d}">{long_date(d)}</time></p>
  <h1>Posted Weekly</h1>
  <p class="home-hero-deck">Real U.S. news every morning, verse-by-verse Bible studies in the King James Version, and practical articles on golf, aviation, home and health, and small business. Free to read.</p>
  <ul class="home-pillars">
    <li><a href="/news/"><span class="home-pillar-name">News</span><span class="home-pillar-desc">Original U.S. stories every morning</span></a></li>
    <li><a href="/bible/"><span class="home-pillar-name">Bible</span><span class="home-pillar-desc">KJV studies, verse by verse</span></a></li>
    <li><a href="/articles/"><span class="home-pillar-name">Articles</span><span class="home-pillar-desc">Golf, aviation, home and business</span></a></li>
  </ul>
</div></section>
{bar}

{news_html(ed)}

{bible_html(cur, bdata)}

{articles_html(arts)}
</main>
<footer><div class="wrap">
  <span class="brand">Posted Weekly</span>
  <nav class="footer-nav" aria-label="Footer"><a href="/news/">News</a><a href="/bible/">Bible</a><a href="/articles/">Articles</a><a href="/about/">About</a></nav>
  <span>&copy; 2026 Posted Weekly &middot; <a href="mailto:hello@postedweekly.com">hello@postedweekly.com</a></span>
</div></footer>
{signup_script}
</body>
</html>
'''
    import sys
    if SITE not in sys.path:
        sys.path.insert(0, SITE)
    from follow_cta import add_follow
    page = add_follow(page, "index.html")
    with open(os.path.join(SITE, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    print(f"built index.html (homepage); news edition {d}; bible {cur['slug'] if cur else None}; articles {len(arts)}")


def refresh():
    """Called by the news and Bible builders; never breaks their run."""
    try:
        build()
    except Exception as exc:  # pragma: no cover
        print(f"homepage not rebuilt: {exc}")
    try:
        import seo_enhance
        seo_enhance.run(quiet=True)
    except Exception as exc:  # pragma: no cover
        print(f"seo improvements not applied: {exc}")


if __name__ == "__main__":
    build()
    try:
        import seo_enhance
        seo_enhance.run(quiet=True)
    except Exception as exc:  # pragma: no cover
        print(f"seo improvements not applied: {exc}")
