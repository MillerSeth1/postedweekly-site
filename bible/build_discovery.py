#!/usr/bin/env python3
"""Build the Posted Weekly Discover the Bible pages.

Discover the Bible is a separate weekly topic study. It is not part of
"Through the Bible" and it is not one of the standalone verse-by-verse studies.

Usage:
  python3 bible/build_discovery.py bible/discovery/data/<slug>.json   add or rebuild one study
  python3 bible/build_discovery.py --all                              rebuild every Discovery study

Reads   bible/discovery/data/<slug>.json
Writes  bible/discovery/<slug>.html
        bible/discovery/<slug>-guide.html   printable one-page guide
        bible/discovery/index.html
        bible/discovery/studies.json
        bible/discovery/feed.xml
        bible/index.html and bible/feed.xml, by rebuilding the verse-by-verse
        index through build_bible.py so the Discovery card and feed items stay
        in place
        sitemap.xml, adding any missing Discovery URLs

See bible/discovery/STYLE.md.
"""
import glob
import html
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
DISC = os.path.join(HERE, "discovery")
DATA = os.path.join(DISC, "data")
BASE = "https://postedweekly.com"
E = html.escape

sys.path.insert(0, HERE)
sys.path.insert(0, SITE)
import build_bible as bb  # noqa: E402
import word_help  # noqa: E402
from share import share_row, share_script  # noqa: E402
from build_news import signup_box, signup_bar, SIGNUP_SCRIPT  # noqa: E402

CONNECT = [
    "What are you thankful for?",
    "What is a stress or need in your life?",
    "What is a stress or need in your community?",
    "How can this group help?",
]
CONNECT_LATER = [
    "Who did you discuss last week's passage with?",
    "How did it go?",
    "How did you do with last week's \"I will\" statement?",
]
DISCOVER_AFTER = [
    "Retell the passage in your own words.",
    "What does this passage say about God?",
    "What does this passage say about people?",
]
MULTIPLY = [
    "What must you do to obey this passage? Use \"I will\" statements.",
    "Who can you share this week's passage with?",
]

DISC_CSS = """<style>

.dbs-kicker{font-family:var(--sans);font-size:12.5px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:#1A6B73;margin:0 0 8px}
.dbs-intro{font-family:var(--serif);font-size:20px;line-height:1.6;margin:0 0 28px;color:#232623}
.dbs-box{border:2px solid #1A6B73;border-radius:14px;background:var(--card);padding:22px 24px 18px;margin:0 0 22px;box-shadow:var(--shadow-sm)}
.dbs-box h2{font-family:var(--sans);font-size:15px;font-weight:700;letter-spacing:.16em;text-transform:uppercase;color:#1A6B73;margin:0 0 12px}
.dbs-box ol,.dbs-box ul{margin:0;padding-left:24px}
.dbs-box li{margin:0 0 10px;font-size:18px;line-height:1.55}
.dbs-later{margin:14px 0 0;padding-top:12px;border-top:1px solid var(--line)}
.dbs-later-label{margin:0 0 8px;font-family:var(--sans);font-size:14px;font-weight:600;color:var(--green-dark)}
.dbs-read{margin:0 0 12px;font-size:18px;line-height:1.55;font-weight:600}
.dbs-passage{margin:0 0 16px;padding:14px 18px 8px;background:#F4FAFA;border-left:4px solid #1A6B73;border-radius:0 10px 10px 0}
.dbs-passage p{margin:0 0 6px;font-family:var(--serif);font-size:18px;line-height:1.55}
.dbs-passage .bible-vn{font-family:var(--sans);font-size:12px;font-weight:700;color:#1A6B73;padding-right:5px}
.dbs-passage-ref{margin:0 0 8px;font-family:var(--sans);font-size:12.5px;font-weight:700;letter-spacing:.06em;color:#1A6B73}
.dbs-share{margin-top:8px}
.dbs-leader{margin:8px 0 28px;padding:18px 22px;background:var(--paper-2, #F3EFE7);border-radius:12px}
.dbs-leader h2{font-family:var(--serif);font-size:24px;margin:0 0 8px;color:var(--green-dark)}
.dbs-leader p{margin:0;font-size:17px;line-height:1.6}
.dbs-print{margin:0 0 22px}
.bible-discovery{margin-top:8px;padding:22px 24px;border:2px solid #1A6B73;border-radius:14px;background:var(--card)}
.bible-discovery h2{color:#1A6B73}
.bible-discovery .dbs-card-line{margin:0 0 14px;font-size:17px;line-height:1.55}
@media (max-width:720px){
  .dbs-box{padding:18px 16px 14px}
  .dbs-intro{font-size:18.5px}
  .dbs-passage p,.dbs-box li{font-size:17px}
  .bible-discovery{padding:18px 16px}
}
</style>"""


def load_studies():
    studies = []
    for path in sorted(glob.glob(os.path.join(DATA, "*.json"))):
        s = json.load(open(path, encoding="utf-8"))
        s["_data"] = os.path.relpath(path, SITE)
        studies.append(s)
    studies.sort(key=lambda s: (int(s["number"]), s["date"], s["slug"]))
    return studies


def passage_html(s):
    lines = []
    book = s["passage"].split()[0]
    chapter = s["passage"].split()[1].split(":")[0].split("–")[0]
    for v in s["verses"]:
        ref = f"{book} {chapter}:{int(v['verse'])}"
        body = word_help.link_verse_text(v["text"], ref, s) if s.get("word_help") else E(v["text"])
        lines.append(f'        <p class="bible-verse"><sup class="bible-vn">{int(v["verse"])}</sup>{body}</p>')
    return chr(10).join(lines)


def li(items):
    return "\n".join(f"        <li>{E(x)}</li>" for x in items)


def connect_html(s):
    later = ""
    if int(s["number"]) > 1:
        later = f"""      <div class="dbs-later">
        <p class="dbs-later-label">After the first week, also ask:</p>
        <ol>
{li(CONNECT_LATER)}
        </ol>
      </div>"""
    return f"""    <section class="dbs-box" aria-labelledby="connect-title">
      <h2 id="connect-title">Connect</h2>
      <ol>
{li(CONNECT)}
      </ol>
{later}
    </section>"""


def page_shell(title, desc, canon, ld, body, extra_css=""):
    head = bb.head(title, desc, canon, ld, "article" if ld.get("@type") == "Article" else "website")
    head = head.replace(
        '<link rel="alternate" type="application/rss+xml" title="Posted Weekly Bible Study" href="https://postedweekly.com/bible/feed.xml">',
        '<link rel="alternate" type="application/rss+xml" title="Posted Weekly Discover the Bible" href="https://postedweekly.com/bible/discovery/feed.xml">',
        1,
    )
    head = head.replace('<link rel="stylesheet" href="/styles.css">', '<link rel="stylesheet" href="/styles.css">\n' + bb.PAGE_CSS + "\n" + DISC_CSS + extra_css, 1)
    return head + body


def render_study(s, studies):

    ordered = sorted(studies, key=lambda x: (x["date"], int(x["number"])))
    pos = [x["slug"] for x in ordered].index(s["slug"])
    prev_s = ordered[pos - 1] if pos > 0 else None
    next_s = ordered[pos + 1] if pos + 1 < len(ordered) else None
    pager = bb.section_pager(
        f"/bible/discovery/{prev_s['slug']}.html" if prev_s else None,
        prev_s.get("topic") or prev_s["title"] if prev_s else "",
        f"/bible/discovery/{next_s['slug']}.html" if next_s else None,
        next_s.get("topic") or next_s["title"] if next_s else "",
        "/bible/discovery/",
    )
    canon = f"{BASE}/bible/discovery/{s['slug']}.html"
    ld = {
        "@context": "https://schema.org", "@type": "Article",
        "headline": s["title"], "description": s["description"],
        "datePublished": s["date"], "dateModified": s.get("modified", s["date"]),
        "mainEntityOfPage": canon, "url": canon, "isAccessibleForFree": True,
        "articleSection": "Discover the Bible",
        "about": {"@type": "Thing", "name": s["passage"]},
        "isPartOf": {"@type": "CreativeWorkSeries", "name": "Discover the Bible", "url": BASE + "/bible/discovery/"},
        "author": {"@type": "Organization", "name": "Posted Weekly", "url": BASE + "/"},
        "publisher": {"@type": "Organization", "name": "Posted Weekly", "url": BASE + "/",
                      "logo": {"@type": "ImageObject", "url": BASE + "/apple-touch-icon.png"}},
        "inLanguage": "en",
    }
    leader = ""
    if s.get("leader_note"):
        leader = f"""    <section class="dbs-leader" aria-labelledby="leader-title">
      <h2 id="leader-title">Leader's note</h2>
      <p>{E(s["leader_note"])}</p>
    </section>"""
    body = f"""
<body class="bible-page bible-study-page dbs-page">
<a class="skip" href="#main">Skip to content</a>
{bb.NAV}
{bb.bible_tabs("discover")}
<main id="main">
<article class="wrap bible-study">
  <p class="bible-crumb"><a href="/bible/">Bible</a> <span aria-hidden="true">&rsaquo;</span> <a href="/bible/discovery/">Discover the Bible</a> <span aria-hidden="true">&rsaquo;</span> <span>{E(s.get("topic") or s["passage"])}</span></p>
  <header class="bible-study-head">
    <p class="bible-label"><span class="beat beat-bible">Discover the Bible</span><time datetime="{s['date']}">{bb.long_date(s['date'])}</time></p>
    <h1>{E(s['title'])}</h1>
  </header>
{share_row(canon, s['title'], "bible", s['slug'], "top", label="Share this study")}
  <p class="dbs-intro">{E(s['intro'])}</p>
{connect_html(s)}
    <section class="dbs-box" aria-labelledby="discover-title">
      <h2 id="discover-title">Discover</h2>
      <p class="dbs-read">Read the passage out loud.</p>
      <div class="dbs-passage">
        <p class="dbs-passage-ref">{E(s['passage'])} (KJV)</p>
{passage_html(s)}
      </div>
{word_help.box_html(s)}
      <ol start="2">
{li(DISCOVER_AFTER)}
      </ol>
    </section>
    <section class="dbs-box" aria-labelledby="multiply-title">
      <h2 id="multiply-title">Multiply</h2>
      <ol>
{li(MULTIPLY)}
      </ol>
      <div class="dbs-share">
{share_row(canon, s['title'], "bible", s['slug'], "multiply", label="Share this passage")}
      </div>
    </section>
{leader}
  <section class="bible-prayer" aria-labelledby="prayer-title">
    <h2 id="prayer-title">Closing prayer</h2>
    <p>{E(s['prayer'])}</p>
  </section>
  <p class="dbs-print bible-print-link"><a class="bible-print-btn" href="/bible/discovery/{s['slug']}-guide.html">Print the study guide</a></p>
{signup_box(compact=True, default="bible", uid="dbs-study")}
{share_row(canon, s['title'], "bible", s['slug'], "bottom", label="Share this study")}
{pager}
{bb.question_box("discovery-" + s['slug'], "dbs-study")}
</article>
</main>
{bb.FOOTER}
{bb.QUESTION_SCRIPT}
{SIGNUP_SCRIPT}
{share_script()}
</body>
</html>
"""
    return page_shell(s["seo_title"], s["description"], canon, ld, body)


GUIDE_CSS = """<style>
@page{size:letter;margin:0.4in}
*{box-sizing:border-box}
body{margin:0;background:#F3EFE7;color:#1E2320;font-family:'Plus Jakarta Sans',-apple-system,'Segoe UI',Helvetica,Arial,sans-serif;font-size:12px;line-height:1.35}
.toolbar{max-width:10.2in;margin:14px auto 0;display:flex;gap:12px;align-items:center;justify-content:space-between;font-size:14px}
.toolbar a{color:#1F5143}
.toolbar button{min-height:42px;padding:8px 20px;border:0;border-radius:999px;background:#1F5143;color:#fff;font:inherit;font-weight:700;cursor:pointer}
.sheet{max-width:10.2in;margin:16px auto 28px;background:#fff;border:1px solid #E3DDD2;padding:0.38in 0.4in 0.32in}
.g-kicker{margin:0;font-size:11px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:#1A6B73}
h1{font-family:'Newsreader',Georgia,serif;font-weight:600;font-size:24px;line-height:1.15;margin:3px 0 2px;color:#163B30}
.g-ref{margin:0 0 10px;color:#5E6661;font-size:13px}
.boxes{display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px}
.box{border:2px solid #1A6B73;border-radius:10px;padding:12px 12px 10px;min-height:6.15in}
.box h2{margin:0 0 8px;font-size:13px;letter-spacing:.16em;text-transform:uppercase;color:#1A6B73}
.prompt{margin:0 0 2px;font-weight:600;font-size:12px;line-height:1.3}
.lines{margin:0 0 8px}
.line{border-bottom:1px solid #C9C2B4;height:18px}
.later{margin:6px 0 4px;font-size:11px;font-weight:700;color:#1F5143}
.passage{font-family:'Newsreader',Georgia,serif;font-size:10.4px;line-height:1.28;margin:0 0 8px}
.passage p{margin:0 0 2px}
.passage sup{font-family:'Plus Jakarta Sans',sans-serif;font-size:8px;font-weight:700;color:#1A6B73;padding-right:2px}
.wh-guide{margin:0 0 8px;padding-left:18px;font-size:11px;line-height:1.3}
.wh-guide li{margin:0 0 2px}
.foot{margin:8px 0 0;font-size:11px;color:#5E6661;display:flex;justify-content:space-between}
@media print{
  body{background:#fff}
  .toolbar{display:none!important}
  .sheet{margin:0;border:0;padding:0;max-width:none}
  a{color:inherit;text-decoration:none}
  .boxes{grid-template-columns:1fr 1fr 1fr}
  .box{min-height:0}
}
@media screen and (max-width:800px){
  .boxes{grid-template-columns:1fr}
  .box{min-height:0}
  .sheet{margin:0;border:0;padding:18px 14px}
}
</style>"""


def blank_lines(n):
    return '<div class="lines">' + "".join('<div class="line"></div>' for _ in range(n)) + "</div>"


def prompts(items, lines=2):
    out = []
    for item in items:
        out.append(f'<p class="prompt">{E(item)}</p>{blank_lines(lines)}')
    return "\n".join(out)


def render_guide(s):
    later = ""
    if int(s["number"]) > 1:
        later = '<p class="later">After the first week, also ask:</p>\n' + prompts(CONNECT_LATER, 1)
    passage = "\n".join(
        f'<p><sup>{int(v["verse"])}</sup>{E(v["text"])}</p>' for v in s["verses"]
    )
    return f"""<!doctype html>
<html lang="en">
<head>
{bb.GA}
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Printable guide: {E(s['title'])}</title>
<meta name="description" content="Printable Discover the Bible guide for {E(s['passage'])} (KJV), with Connect, Discover, and Multiply questions and blank lines.">
<meta name="robots" content="noindex">
<link rel="canonical" href="{BASE}/bible/discovery/{s['slug']}-guide.html">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400..700;1,6..72,400..600&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap">
{GUIDE_CSS}
</head>
<body>
<div class="toolbar"><a href="/bible/discovery/{s['slug']}.html">&larr; Back to the study</a><button type="button" onclick="window.print()">Print</button></div>
<main class="sheet">
  <p class="g-kicker">Discover the Bible &middot; Connect · Discover · Multiply</p>
  <h1>{E(s['title'])}</h1>
  <p class="g-ref">{E(s['passage'])} &middot; King James Version &middot; {bb.long_date(s['date'])}</p>
  <p class="g-kicker">Word help (Strong's Concordance)</p>
  {word_help.guide_html(s, limit=5)}
  <div class="boxes">
    <section class="box">
      <h2>Connect</h2>
      {prompts(CONNECT, 3)}
      {later}
    </section>
    <section class="box">
      <h2>Discover</h2>
      <p class="prompt">Read the passage out loud.</p>
      <p class="g-ref">{E(s['passage'])} (KJV)</p>
      {blank_lines(2)}
      {prompts(DISCOVER_AFTER, 3)}
    </section>
    <section class="box">
      <h2>Multiply</h2>
      {prompts(MULTIPLY, 5)}
    </section>
  </div>
  <p class="foot"><span>Posted Weekly &middot; postedweekly.com/bible/discovery/</span><span>King James Version</span></p>
</main>
</body>
</html>
"""


def render_index(studies):
    canon = f"{BASE}/bible/discovery/"
    title = "Discover the Bible: Weekly Topic Studies (KJV) | Posted Weekly"
    desc = "A weekly topic study for personal reflection or a group, using Connect, Discover, Multiply. King James Version."
    newest_first = list(reversed(studies))
    ld = {
        "@context": "https://schema.org", "@type": "CollectionPage",
        "name": "Discover the Bible", "description": desc, "url": canon,
        "isPartOf": {"@type": "WebSite", "name": "Posted Weekly", "url": BASE + "/"},
        "hasPart": [{"@type": "Article", "headline": s["title"], "url": f"{BASE}/bible/discovery/{s['slug']}.html"} for s in newest_first],
    }
    cards = []
    for s in newest_first:
        cards.append(f"""      <article class="bible-card">
        <p class="bible-label"><span class="beat beat-bible">Discover the Bible</span><time datetime="{s['date']}">{bb.long_date(s['date'])}</time></p>
        <h2 class="bible-card-title"><a href="/bible/discovery/{s['slug']}.html">{E(s['title'])}</a></h2>
        <p class="bible-card-passage">{E(s['passage'])} &middot; King James Version</p>
        <p class="bible-card-sum">{E(s['intro'])}</p>
        <p class="bible-card-foot"><a class="read-full" href="/bible/discovery/{s['slug']}.html">Read the study <span aria-hidden="true">&rarr;</span></a> &middot; <a href="/bible/discovery/{s['slug']}-guide.html">Printable guide</a></p>
      </article>""")
    if newest_first:
        cards_html = "\n".join(
            bb.landing_card(
                href=f"/bible/discovery/{s['slug']}.html",
                title=s["title"],
                ref=s["passage"],
                date=s["date"],
                desc=s.get("intro") or s.get("description") or s["title"],
            )
            for s in newest_first
        )
    else:
        cards_html = """      <article class="bible-land-card">
        <p class="bible-land-desc">Coming Friday, January 1: Prayer (Matthew 6:5–15)</p>
      </article>"""
    body = f"""
<body class="bible-page dbs-page bible-landing">
<a class="skip" href="#main">Skip to content</a>
{bb.NAV}
{bb.bible_tabs("discover")}
<main id="main">
<div class="wrap">
  <header class="bible-land-head">
    <h1>Discover the Bible</h1>
    <p>A weekly topic study using Connect · Discover · Multiply. New studies come out Mondays and Fridays.</p>
  </header>
{signup_bar(uid="dbs-bar", default="bible")}
  <section class="bible-land" aria-label="Discover the Bible studies">
    <div class="bible-land-cards">
{cards_html}
    </div>
  </section>
{bb.question_box("discovery-index", "dbs")}
</div>
</main>
{bb.FOOTER}
{SIGNUP_SCRIPT}
{bb.QUESTION_SCRIPT}
</body>
</html>
"""
    return page_shell(title, desc, canon, ld, body)


def write_index_json(studies):
    index = {
        "series": "Discover the Bible",
        "cadence": "Mondays and Fridays",
        "separate_from": "Through the Bible",
        "latest": studies[-1]["slug"] if studies else None,
        "studies": [{
            "slug": s["slug"],
            "number": int(s["number"]),
            "topic": s["topic"],
            "passage": s["passage"],
            "title": s["title"],
            "description": s["description"],
            "date": s["date"],
            "file": f"bible/discovery/{s['slug']}.html",
            "guide": f"bible/discovery/{s['slug']}-guide.html",
            "data": s["_data"],
        } for s in studies],
    }
    with open(os.path.join(DISC, "studies.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, indent=2, ensure_ascii=False)
        f.write("\n")


def write_feed(studies):
    newest_first = list(reversed(studies))
    newest = newest_first[0]["date"] if newest_first else "2026-12-25"
    out = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:dc="http://purl.org/dc/elements/1.1/">',
        "  <channel>",
        "    <title>Posted Weekly Discover the Bible</title>",
        f"    <link>{BASE}/bible/discovery/</link>",
        "    <description>A weekly topic study from Posted Weekly for personal reflection or a group, using Connect, Discover, Multiply, in the King James Version.</description>",
        "    <language>en-us</language>",
        f"    <lastBuildDate>{bb.rfc822(newest, 8)}</lastBuildDate>",
        f'    <atom:link href="{BASE}/bible/discovery/feed.xml" rel="self" type="application/rss+xml"/>',
    ]
    for s in newest_first:
        url = f"{BASE}/bible/discovery/{s['slug']}.html"
        out += [
            "    <item>",
            f"      <title>{bb.X(s['title'])}</title>",
            f"      <link>{bb.X(url)}</link>",
            f'      <guid isPermaLink="true">{bb.X(url)}</guid>',
            f"      <pubDate>{bb.rfc822(s['date'], 8)}</pubDate>",
            f"      <description>{bb.X(s['description'])}</description>",
            "      <category>Discover the Bible</category>",
            "      <dc:creator>Posted Weekly</dc:creator>",
            "    </item>",
        ]
    out += ["  </channel>", "</rss>", ""]
    with open(os.path.join(DISC, "feed.xml"), "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print(f"built bible/discovery/feed.xml ({len(newest_first)} items)")


def update_sitemap(studies):
    path = os.path.join(SITE, "sitemap.xml")
    xml = open(path, encoding="utf-8").read()
    wanted = [(f"{BASE}/bible/discovery/", studies[-1]["date"] if studies else "2026-12-25")]
    for s in studies:
        wanted.append((f"{BASE}/bible/discovery/{s['slug']}.html", s["date"]))
    add = [(u, d) for u, d in wanted if f"<loc>{u}</loc>" not in xml]
    if not add or "</urlset>" not in xml:
        print("sitemap.xml already lists the Discovery URLs")
        return
    rows = "".join(f"  <url><loc>{u}</loc><lastmod>{d}</lastmod></url>\n" for u, d in add)
    xml = xml.replace("</urlset>", rows + "</urlset>", 1)
    open(path, "w", encoding="utf-8").write(xml)
    print("updated sitemap.xml:", ", ".join(u for u, _ in add))


def build(targets):
    studies = load_studies()
    by_slug = {s["slug"]: s for s in studies}
    if targets == ["--all"]:
        chosen = [s["slug"] for s in studies]
    else:
        chosen = [os.path.splitext(os.path.basename(t))[0] for t in targets]
    for slug in chosen:
        if slug not in by_slug:
            raise SystemExit(f"unknown Discovery study: {slug}")
        s = by_slug[slug]
        with open(os.path.join(DISC, f"{slug}.html"), "w", encoding="utf-8") as f:
            f.write(render_study(s, studies))
        print(f"built bible/discovery/{slug}.html")
        with open(os.path.join(DISC, f"{slug}-guide.html"), "w", encoding="utf-8") as f:
            f.write(render_guide(s))
        print(f"built bible/discovery/{slug}-guide.html")
    with open(os.path.join(DISC, "index.html"), "w", encoding="utf-8") as f:
        f.write(render_index(studies))
    print("built bible/discovery/index.html")
    write_index_json(studies)
    print("built bible/discovery/studies.json")
    write_feed(studies)
    update_sitemap(studies)
    # Rebuild the verse-by-verse index and feed so the Discovery card and items are included.
    bb.build(["--all"] and sorted(glob.glob(os.path.join(HERE, "data", "*.json"))))


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    build(args)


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
