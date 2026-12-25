#!/usr/bin/env python3
"""Build the Posted Weekly Bible study pages.

Usage:
  python3 bible/build_bible.py bible/data/<slug>.json     add or rebuild one study
  python3 bible/build_bible.py --all                      rebuild every study and the index

Study data format (bible/data/<slug>.json): see bible/STYLE.md.

Writes bible/<slug>.html for the study, rewrites bible/index.html (series header,
newest study featured, earlier studies listed), and updates bible/studies.json.
Studies are ordered by their "week" number (then date).
"""
import html, json, os, sys, glob, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
BASE = "https://postedweekly.com"
E = html.escape
INDEX_PATH = os.path.join(HERE, "studies.json")

GA = ('<script async src="https://www.googletagmanager.com/gtag/js?id=G-X2KCDVCK8C"></script>'
      "<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}"
      "gtag('js',new Date());gtag('config','G-X2KCDVCK8C');</script>")

NAV = """<header class="top"><div class="wrap">
  <a class="logo" href="/">Posted Weekly</a>
  <nav aria-label="Primary">
    <a href="/news/">News</a>
    <a href="/bible/" aria-current="page">Bible</a>
    <a href="/">Articles</a>
    <a href="/#golf">Golf</a>
    <a href="/#aviation">Aviation</a>
    <a href="/#small-business">Small Business</a>
  </nav>
</div></header>"""

FOOTER = """<footer><div class="wrap">
  <span class="brand">Posted Weekly</span>
  <span>&copy; 2026 Posted Weekly &middot; <a href="mailto:hello@postedweekly.com">hello@postedweekly.com</a> &middot; <a href="/plans.html">Work with us</a></span>
</div></footer>"""

SERIES_BLURB = ("A weekly, in-depth Bible study from Posted Weekly. Each week we walk through a passage "
                "of the Gospel of John, reading the full text in the King James Version and then "
                "working through it section by section, with cross-references, reflection questions, "
                "and a closing prayer.")


def long_date(d):
    dt = datetime.date.fromisoformat(d)
    return f"{dt.strftime('%B')} {dt.day}, {dt.year}"


def head(title, desc, canon, ld, og_type):
    return f"""<!doctype html>
<html lang="en">
<head>
{GA}
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{canon}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta name="theme-color" content="#2f6f5e">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="Posted Weekly">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{BASE}/og-image.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{E(title)}">
<meta name="twitter:description" content="{E(desc)}">
<meta name="twitter:image" content="{BASE}/og-image.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400..700;1,6..72,400..600&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap">
<link rel="stylesheet" href="/styles.css">
<script type="application/ld+json">
{json.dumps(ld, indent=2, ensure_ascii=False)}
</script>
</head>"""


def paras(ps, indent="    "):
    return "\n".join(f"{indent}<p>{E(p)}</p>" for p in ps)


def word_count(s):
    n = sum(len(p.split()) for p in s["intro"]["paragraphs"])
    n += sum(len(p.split()) for sec in s["sections"] for p in sec["paragraphs"])
    n += sum(len(p.split()) for p in s["today"]["paragraphs"])
    return n


def label(s):
    return f"{E(s['series'])} &middot; Week {int(s['week'])}"


def scripture_block(s):
    lines = "\n".join(
        f'      <p class="bible-verse"><sup class="bible-vn">{int(v["n"])}</sup>{E(v["text"])}</p>'
        for v in s["verses"])
    return f"""  <section class="bible-passage" aria-labelledby="passage-title">
    <h2 id="passage-title" class="bible-passage-ref">{E(s['passage'])} <span class="bible-translation">({E(s.get('translation', 'King James Version'))})</span></h2>
    <div class="bible-passage-text">
{lines}
    </div>
    <p class="bible-passage-note">Scripture quotations are from the King James Version, which is in the public domain in the United States.</p>
  </section>"""


def render_study(s, studies):
    canon = f"{BASE}/bible/{s['slug']}.html"
    wc = word_count(s)
    minutes = max(1, round((wc + sum(len(v['text'].split()) for v in s['verses'])) / 220))
    ld = {
        "@context": "https://schema.org", "@type": "Article",
        "headline": s["title"], "description": s["description"],
        "datePublished": s["date"], "dateModified": s.get("modified", s["date"]),
        "mainEntityOfPage": canon, "url": canon, "isAccessibleForFree": True,
        "articleSection": "Bible",
        "about": {"@type": "Thing", "name": s["passage"]},
        "isPartOf": {"@type": "CreativeWorkSeries", "name": s["series"], "url": BASE + "/bible/"},
        "author": {"@type": "Organization", "name": "Posted Weekly", "url": BASE + "/"},
        "publisher": {"@type": "Organization", "name": "Posted Weekly", "url": BASE + "/",
                      "logo": {"@type": "ImageObject", "url": BASE + "/apple-touch-icon.png"}},
        "inLanguage": "en",
    }
    walk = []
    for sec in s["sections"]:
        walk.append(f'    <h3>{E(sec["heading"])}</h3>')
        walk.append(paras(sec["paragraphs"]))
    xrefs = "\n".join(
        f'      <li><span class="bible-xref-ref">{E(x["ref"])}</span> <q>{E(x["text"])}</q></li>'
        for x in s["cross_references"])
    qs = "\n".join(f"      <li>{E(q)}</li>" for q in s["questions"])

    ordered = sorted(studies, key=lambda x: (int(x["week"]), x["date"]))
    pos = [x["slug"] for x in ordered].index(s["slug"])
    prev_s = ordered[pos - 1] if pos > 0 else None
    nav_links = []
    if prev_s:
        nav_links.append(f'    <p class="bible-prev"><a href="/bible/{prev_s["slug"]}.html">&larr; Previous: Week {int(prev_s["week"])}, {E(prev_s["passage"])}</a></p>')
    nav_links.append('    <p class="bible-prev"><a href="/bible/">All Bible studies</a></p>')

    cover = ""
    if s.get("cover"):
        c = s["cover"]
        cover = (f'  <figure class="bible-cover"><img src="{E(c["src"])}" alt="{E(c["alt"])}" width="1200" height="750" fetchpriority="high">'
                 + (f'<figcaption>{E(c["credit"])}</figcaption>' if c.get("credit") else "") + "</figure>\n")

    return f"""{head(s["seo_title"], s["description"], canon, ld, "article")}
<body class="bible-page bible-study-page">
<a class="skip" href="#main">Skip to content</a>
{NAV}
<main id="main">
<article class="bible-study">
  <p class="bible-back"><a href="/bible/">&larr; Back to Bible studies</a></p>
  <header class="bible-study-head">
    <p class="bible-label"><span class="beat beat-bible">{label(s)}</span><time datetime="{s['date']}">{long_date(s['date'])}</time><span class="dot" aria-hidden="true">&middot;</span><span>{minutes} min read</span></p>
    <h1>{E(s['title'])}</h1>
    <p class="bible-deck">{E(s['deck'])}</p>
  </header>
{cover}{scripture_block(s)}
  <div class="bible-body">
    <h2>{E(s['intro']['heading'])}</h2>
{paras(s['intro']['paragraphs'])}
    <h2>Walking through {E(s['passage'])}</h2>
{chr(10).join(walk)}
  </div>
  <section class="bible-xrefs" aria-labelledby="xref-title">
    <h2 id="xref-title">Cross-references</h2>
    <ul>
{xrefs}
    </ul>
  </section>
  <div class="bible-body">
    <h2>{E(s['today']['heading'])}</h2>
{paras(s['today']['paragraphs'])}
  </div>
  <section class="bible-questions" aria-labelledby="questions-title">
    <h2 id="questions-title">Reflection and discussion questions</h2>
    <p class="bible-questions-note">For personal reflection or a small group.</p>
    <ol>
{qs}
    </ol>
  </section>
  <section class="bible-prayer" aria-labelledby="prayer-title">
    <h2 id="prayer-title">Closing prayer</h2>
    <p>{E(s['prayer'])}</p>
  </section>
  <aside class="bible-next" aria-labelledby="next-title">
    <p class="eyebrow" id="next-title">Next week</p>
    <p class="bible-next-passage">Next week: {E(s['next']['passage'])}</p>
    <p>{E(s['next']['note'])}</p>
  </aside>
  <nav class="bible-study-nav" aria-label="Bible study navigation">
{chr(10).join(nav_links)}
  </nav>
</article>
</main>
{FOOTER}
</body>
</html>
"""


def card(s, featured=False):
    cls = "bible-card bible-featured" if featured else "bible-card"
    h = "h2" if featured else "h3"
    cta = "Read this week's study" if featured else "Read the study"
    return f"""      <article class="{cls}">
        <p class="bible-label"><span class="beat beat-bible">{label(s)}</span><time datetime="{s['date']}">{long_date(s['date'])}</time></p>
        <{h} class="bible-card-title"><a href="/bible/{s['slug']}.html">{E(s['title'])}</a></{h}>
        <p class="bible-card-passage">{E(s['passage'])} &middot; King James Version</p>
        <p class="bible-card-sum">{E(s['deck'])}</p>
        <p class="bible-card-foot"><a class="read-full" href="/bible/{s['slug']}.html">{cta} <span aria-hidden="true">&rarr;</span></a></p>
      </article>"""


def render_index(studies):
    canon = f"{BASE}/bible/"
    ordered = sorted(studies, key=lambda x: (int(x["week"]), x["date"]), reverse=True)
    newest = ordered[0]
    past = ordered[1:]
    series = newest["series"]
    title = "Bible Study: The Gospel of John (KJV) | Posted Weekly"
    desc = "Weekly in-depth Bible studies from Posted Weekly, walking through the Gospel of John in the King James Version with commentary, cross-references, and questions."
    ld = {
        "@context": "https://schema.org", "@type": "CollectionPage",
        "name": "Posted Weekly Bible Study", "description": desc, "url": canon,
        "isPartOf": {"@type": "WebSite", "name": "Posted Weekly", "url": BASE + "/"},
        "hasPart": [{"@type": "Article", "headline": s["title"], "url": f"{BASE}/bible/{s['slug']}.html"} for s in ordered],
    }
    if past:
        past_html = "\n".join(card(s) for s in past)
    else:
        past_html = '      <p class="bible-empty">This is the first study in the series. Earlier studies will be listed here as new ones are published each week.</p>'
    nxt = newest["next"]
    return f"""{head(title, desc, canon, ld, "website")}
<body class="bible-page">
<a class="skip" href="#main">Skip to content</a>
{NAV}
<main id="main">
<div class="wrap">
  <div class="bible-mast">
    <p class="eyebrow">Weekly Bible study &middot; King James Version</p>
    <h1 class="bible-name">Bible</h1>
    <div class="bible-series">
      <p class="bible-series-label">Current series</p>
      <h2 class="bible-series-name">{E(series)}</h2>
      <p class="bible-series-blurb">{E(SERIES_BLURB)}</p>
    </div>
  </div>

  <section class="bible-feed" aria-labelledby="latest-title">
    <div class="bible-feed-head">
      <h2 id="latest-title">This week's study</h2>
    </div>
{card(newest, featured=True)}
    <p class="bible-upcoming">Coming next: {E(nxt['passage'])}. {E(nxt['note'])}</p>
  </section>

  <section class="bible-feed bible-past" aria-labelledby="past-title">
    <div class="bible-feed-head">
      <h2 id="past-title">Earlier studies</h2>
    </div>
    <div class="bible-list">
{past_html}
    </div>
  </section>
</div>
</main>
{FOOTER}
</body>
</html>
"""


def load_all():
    out = []
    for p in sorted(glob.glob(os.path.join(HERE, "data", "*.json"))):
        s = json.load(open(p, encoding="utf-8"))
        s["_data"] = os.path.relpath(p, SITE)
        out.append(s)
    return out


def build(targets):
    studies = load_all()
    if not studies:
        sys.exit("no studies in bible/data/")
    by_slug = {s["slug"]: s for s in studies}
    for t in targets:
        slug = os.path.splitext(os.path.basename(t))[0]
        if slug not in by_slug:
            sys.exit(f"study data not found for {slug}")
    for s in studies:
        if len(s["description"]) > 160:
            print(f"warning: description for {s['slug']} is {len(s['description'])} characters (max 160)")
    plain = [{k: v for k, v in s.items() if k != "_data"} for s in studies]
    for t in targets:
        slug = os.path.splitext(os.path.basename(t))[0]
        with open(os.path.join(HERE, f"{slug}.html"), "w", encoding="utf-8") as f:
            f.write(render_study(by_slug[slug], plain))
        print(f"built bible/{slug}.html")
    with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8") as f:
        f.write(render_index(plain))
    ordered = sorted(studies, key=lambda x: (int(x["week"]), x["date"]))
    index = {
        "series": ordered[-1]["series"],
        "latest": ordered[-1]["slug"],
        "studies": [{
            "slug": s["slug"], "week": int(s["week"]), "series": s["series"], "passage": s["passage"],
            "title": s["title"], "date": s["date"], "file": f"bible/{s['slug']}.html", "data": s["_data"],
            "next": s["next"]["passage"],
        } for s in ordered],
    }
    with open(INDEX_PATH, "w", encoding="utf-8") as f:
        json.dump(index, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(f"built bible/index.html; latest={index['latest']}")


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    if args == ["--all"]:
        build(sorted(glob.glob(os.path.join(HERE, "data", "*.json"))))
    else:
        build(args)


if __name__ == "__main__":
    main()
