#!/usr/bin/env python3
"""Build the Posted Weekly News edition pages.

Usage: python3 news/build_news.py news/data/2026-12-23.json
Reads one edition data file, writes news/<date>.html, and (if the date is the
newest in news/editions.json) rewrites news/index.html with the same edition.
Then updates news/editions.json.
"""
import html, json, os, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
BASE = "https://postedweekly.com"
BEATS = [
    ("us-world", "U.S. &amp; World"),
    ("economy", "Economy"),
    ("defense-aviation", "Defense &amp; Aviation"),
    ("science-tech", "Science &amp; Tech"),
    ("arizona-southwest", "Arizona &amp; Southwest"),
]
BEAT_NAMES = dict(BEATS)
E = html.escape

GA = ('<script async src="https://www.googletagmanager.com/gtag/js?id=G-X2KCDVCK8C"></script>'
      "<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}"
      "gtag('js',new Date());gtag('config','G-X2KCDVCK8C');</script>")

NAV = """<header class="top"><div class="wrap">
  <a class="logo" href="/">Posted Weekly</a>
  <nav aria-label="Primary">
    <a href="/news/" aria-current="page">News</a>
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

SCRIPT = """<script>
(function(){
  var bar=document.querySelector(".news-filters"); if(!bar) return;
  bar.hidden=false;
  var btns=[].slice.call(bar.querySelectorAll(".filter"));
  var items=[].slice.call(document.querySelectorAll(".news-feed [data-beat]"));
  var empty=document.getElementById("news-empty");
  var count=document.getElementById("news-count");
  var valid=["all","us-world","economy","defense-aviation","science-tech","arizona-southwest"];
  function apply(b){
    if(valid.indexOf(b)<0) b="all";
    var shown=0;
    items.forEach(function(el){ var show=b==="all"||el.getAttribute("data-beat")===b; el.hidden=!show; if(show) shown++; });
    btns.forEach(function(x){ x.setAttribute("aria-pressed", x.getAttribute("data-filter")===b?"true":"false"); });
    if(empty) empty.hidden=shown>0;
    if(count) count.textContent=shown+(shown===1?" story":" stories");
  }
  btns.forEach(function(x){ x.addEventListener("click", function(){
    var b=x.getAttribute("data-filter");
    if(history.replaceState) history.replaceState(null,"", b==="all"?location.pathname:"#"+b); else location.hash=b==="all"?"":b;
    apply(b);
  }); });
  window.addEventListener("hashchange", function(){ apply((location.hash||"").replace("#","")); });
  apply((location.hash||"").replace("#","")||"all");
})();
</script>"""


def long_date(d):
    dt = datetime.date.fromisoformat(d)
    return f"{dt.strftime('%A')}, {dt.strftime('%B')} {dt.day}, {dt.year}"


def short_date(d):
    dt = datetime.date.fromisoformat(d)
    return f"{dt.strftime('%b')} {dt.day}, {dt.year}"


def beat_pill(beat):
    return f'<span class="beat beat-{beat}">{BEAT_NAMES[beat]}</span>'


def major_item(s):
    return f"""      <li class="brief">
        <a class="brief-link" href="{E(s['url'])}" target="_blank" rel="noopener">{E(s['title'])}</a>
        <p class="brief-sum">{E(s['summary'])}</p>
        <p class="news-meta">{beat_pill(s['beat'])}<span>{E(s['source'])}</span><span class="dot" aria-hidden="true">&middot;</span><time datetime="{s['date']}">{short_date(s['date'])}</time></p>
      </li>"""


def story_card(s, lead=False):
    cls = "news-card news-lead" if lead else "news-card"
    h = "h2" if lead else "h3"
    return f"""      <article class="{cls}" data-beat="{s['beat']}">
        <p class="news-meta">{beat_pill(s['beat'])}<time datetime="{s['date']}">{short_date(s['date'])}</time></p>
        <{h} class="news-title"><a href="{E(s['url'])}" target="_blank" rel="noopener">{E(s['title'])}</a></{h}>
        <p class="news-sum">{E(s['summary'])}</p>
        <p class="news-src"><span>Source: {E(s['source'])}</span> <a href="{E(s['url'])}" target="_blank" rel="noopener">Read the original <span aria-hidden="true">&nearr;</span></a></p>
      </article>"""


def archive(editions, current):
    rows = []
    for e in sorted(editions, key=lambda x: x["date"], reverse=True):
        label = long_date(e["date"]).split(", ", 1)[1]
        n = e.get("underreported_count", 0) + e.get("major_count", 0)
        cur = ' <span class="cur">(this edition)</span>' if e["date"] == current else ""
        href = "/" + e["file"]
        rows.append(f'      <li><a href="{href}">{label}</a>{cur}<span class="arch-n">{n} stories</span></li>')
    return "\n".join(rows)


def render(ed, editions, canonical_path):
    d = ed["date"]
    title = f"News: {long_date(d).split(', ', 1)[1]} | Posted Weekly"
    desc = ("Posted Weekly News: real news, no fluff. Underreported stories first, major headlines kept brief, "
            "and zero celebrity or lifestyle clickbait.")
    canon = BASE + canonical_path
    major = "\n".join(major_item(s) for s in ed["major"])
    ups = ed["underreported"]
    lead = story_card(ups[0], lead=True)
    rest = "\n".join(story_card(s) for s in ups[1:])
    pills = ['<button type="button" class="filter" data-filter="all" aria-pressed="true">All</button>']
    for k, name in BEATS:
        pills.append(f'<button type="button" class="filter" data-filter="{k}" aria-pressed="false">{name}</button>')
    ld = {
        "@context": "https://schema.org", "@type": "CollectionPage",
        "name": title.replace(" | Posted Weekly", ""), "url": canon,
        "datePublished": d, "isAccessibleForFree": True,
        "publisher": {"@type": "Organization", "name": "Posted Weekly", "url": BASE + "/"},
        "hasPart": [{"@type": "NewsArticle", "headline": s["title"], "url": s["url"], "datePublished": s["date"]}
                    for s in ups + ed["major"]],
    }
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
<meta property="og:type" content="website">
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
</head>
<body class="news-page">
<a class="skip" href="#main">Skip to content</a>
{NAV}
<main id="main">
<div class="wrap">
  <div class="news-mast">
    <div class="news-mast-row">
      <h1 class="news-name">News</h1>
      <p class="news-edition"><time datetime="{d}">{long_date(d)}</time> edition</p>
    </div>
    <p class="news-standard">Real news, no fluff. Underreported stories first, major headlines kept brief, and zero celebrity or lifestyle clickbait.</p>
  </div>

  <section class="brief-strip" aria-labelledby="brief-title">
    <h2 id="brief-title" class="brief-head">Major headlines <span>&mdash; in brief</span></h2>
    <ol class="brief-list">
{major}
    </ol>
  </section>

  <section class="news-feed" aria-labelledby="under-title">
    <div class="news-feed-head">
      <div>
        <p class="eyebrow">Front and center</p>
        <h2 id="under-title">Underreported stories</h2>
        <p class="section-intro">Developments worth knowing that got less attention than they deserve, across five beats. Each summary links to the original reporting.</p>
      </div>
      <p class="news-count" id="news-count" aria-live="polite">{len(ups)} stories</p>
    </div>
    <div class="filters news-filters" role="group" aria-label="Filter stories by beat" hidden>
      {' '.join(pills)}
    </div>
{lead}
    <div class="news-grid">
{rest}
    </div>
    <p class="news-empty" id="news-empty" hidden>No stories in this beat in today's edition.</p>
  </section>

  <section class="news-archive" aria-labelledby="archive-title">
    <h2 id="archive-title">Past editions</h2>
    <ul class="archive-list">
{archive(editions, d)}
    </ul>
  </section>
</div>
</main>
{FOOTER}
{SCRIPT}
</body>
</html>
"""


def main():
    src = sys.argv[1]
    ed = json.load(open(src, encoding="utf-8"))
    d = ed["date"]
    idx_path = os.path.join(HERE, "editions.json")
    index = json.load(open(idx_path, encoding="utf-8")) if os.path.exists(idx_path) else {"latest": None, "editions": []}
    entry = {
        "date": d,
        "file": f"news/{d}.html",
        "data": os.path.relpath(os.path.abspath(src), SITE),
        "underreported_count": len(ed["underreported"]),
        "major_count": len(ed["major"]),
        "headline_count": len(ed["underreported"]) + len(ed["major"]),
    }
    eds = [e for e in index["editions"] if e["date"] != d] + [entry]
    eds.sort(key=lambda x: x["date"])
    index["editions"] = eds
    index["latest"] = eds[-1]["date"]

    with open(os.path.join(HERE, f"{d}.html"), "w", encoding="utf-8") as f:
        f.write(render(ed, eds, f"/news/{d}.html"))
    if index["latest"] == d:
        latest = ed
        with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8") as f:
            f.write(render(latest, eds, "/news/"))
    with open(idx_path, "w", encoding="utf-8") as f:
        json.dump(index, f, indent=2)
        f.write("\n")
    print(f"built news/{d}.html; latest={index['latest']}")


if __name__ == "__main__":
    main()
