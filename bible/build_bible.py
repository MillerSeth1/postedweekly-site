#!/usr/bin/env python3
"""Build the Posted Weekly Bible study pages.

Usage:
  python3 bible/build_bible.py bible/data/<slug>.json     add or rebuild one study
  python3 bible/build_bible.py --all                      rebuild every study and the index

Study data format (bible/data/<slug>.json): see bible/STYLE.md.

Writes bible/<slug>.html for the study, rewrites bible/index.html (series header,
newest series study featured, earlier series studies listed, and standalone
studies under their own heading), and updates bible/studies.json.

Since Dec 24, 2026 the main series is "Through the Bible" (Genesis to Revelation,
twice weekly on Sunday and Wednesday). Series studies carry
"series": "Through the Bible", "book", and "study" (study number within the book).
A study with "standalone": true (such as the earlier John 1:1-18 study) is not
part of the series and is listed under "Standalone studies".

Every build also rewrites bible/feed.xml (RSS 2.0, one item per study page, newest
first, max 50; printable guides are not included), so the feed needs no manual step.
"""
import html, json, os, sys, glob, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
BASE = "https://postedweekly.com"
E = html.escape
INDEX_PATH = os.path.join(HERE, "studies.json")

# Shared email sign-up box (same FormSubmit endpoint and script as the news pages).
sys.path.insert(0, os.path.join(SITE, "news"))
sys.path.insert(0, SITE)
from share import share_row, share_script  # noqa: E402
import word_help  # noqa: E402
from build_news import signup_box, signup_bar, SIGNUP_SCRIPT, SIGNUP_ENDPOINT  # noqa: E402

GA = ('<script async src="https://www.googletagmanager.com/gtag/js?id=G-X2KCDVCK8C"></script>'
      "<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}"
      "gtag('js',new Date());gtag('config','G-X2KCDVCK8C');</script>")

NAV = """<header class="top"><div class="wrap">
  <a class="logo" href="/">Posted Weekly</a>
  <nav aria-label="Primary">
    <a href="/news/">News</a>
    <a href="/bible/" aria-current="page">Bible</a>
    <a href="/articles/">Articles</a>
  </nav>
</div></header>"""

TAB_CSS = """
.bible-tabs{border-bottom:1px solid var(--line);background:var(--paper,#F7F3EC)}
.bible-tabs-inner{display:flex;flex-wrap:nowrap;gap:4px;overflow-x:auto;-webkit-overflow-scrolling:touch;scrollbar-width:none}
.bible-tabs-inner::-webkit-scrollbar{display:none}
.bible-tabs a{flex:0 0 auto;display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:8px 12px;font-family:var(--sans);font-size:14.5px;font-weight:600;color:var(--muted);text-decoration:none;border-bottom:3px solid transparent;white-space:nowrap}
.bible-tabs a[aria-current="page"]{color:var(--green-dark);border-bottom-color:var(--green)}
@media (max-width:420px){
  .bible-tabs a{font-size:13.5px;padding:8px 8px}
}
"""


def bible_tabs(active):
    """Tab bar under the site nav. active is verse, discover, or special."""
    tabs = [
        ("verse", "/bible/", "Verse by Verse"),
        ("discover", "/bible/discovery/", "Discover the Bible"),
        ("special", "/bible/special/", "Special Articles"),
    ]
    links = []
    for key, href, label in tabs:
        cur = ' aria-current="page"' if key == active else ""
        links.append(f'<a href="{href}"{cur}>{label}</a>')
    return (
        '<nav class="bible-tabs" aria-label="Bible sections"><div class="wrap bible-tabs-inner">'
        + "".join(links)
        + "</div></nav>"
    )


FOOTER = """<footer><div class="wrap">
  <span class="brand">Posted Weekly</span>
  <span>&copy; 2026 Posted Weekly &middot; <a href="mailto:hello@postedweekly.com">hello@postedweekly.com</a> &middot; <a href="/bible/feed.xml" type="application/rss+xml">RSS</a> &middot; <a href="/about/">About</a></span>
</div></footer>"""

SERIES_NAME = "Through the Bible"
SERIES_BLURB = ("An in-depth Bible study from Posted Weekly, published twice a week on Sunday and Wednesday "
                "mornings. Starting at Genesis 1, we work through every book of the Bible in order, from "
                "Genesis to Revelation, reading the full text in the King James Version and then working "
                "through it section by section, with cross-references, personal reflection questions, and a closing prayer.")

PAGE_CSS = """<style>
.word-help{margin:0 0 30px;padding:18px 20px 8px;background:var(--card);border:1px solid var(--line);border-radius:14px;box-shadow:var(--shadow-sm)}
.word-help h2{font-family:var(--serif);font-weight:600;font-size:26px;margin:0 0 6px;color:var(--green-dark)}
.wh-note{margin:0 0 12px;font-family:var(--sans);font-size:14px;line-height:1.45;color:var(--muted)}
.wh-credit{margin:10px 0 0;font-family:var(--sans);font-size:12px;line-height:1.4;color:var(--muted)}
.wh-list{list-style:none;margin:0;padding:0}
.wh-item{padding:10px 0 12px;border-top:1px solid var(--line)}
.wh-word{margin:0;font-family:var(--serif);font-size:20px;line-height:1.3;color:var(--green-dark)}
.wh-word a{color:inherit;text-decoration:none}
.wh-ref{font-family:var(--sans);font-size:13px;font-weight:600;color:var(--terra);margin-left:6px}
.wh-strongs{margin:3px 0 4px;font-family:var(--sans);font-size:14px;line-height:1.4}
.wh-num{font-weight:700;color:var(--green)}
.wh-lemma{font-size:18px;margin:0 4px}
.wh-translit{font-style:italic;color:var(--muted)}
.wh-def{margin:0;font-size:16px;line-height:1.5}
.wh-plain{margin:4px 0 0;font-size:15px;line-height:1.45;color:var(--muted)}
.wh-plain span{font-family:var(--sans);font-weight:700;font-size:12.5px;letter-spacing:.04em;text-transform:uppercase;color:var(--green)}
a.wh-link{color:inherit;text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:3px;text-decoration-color:var(--terra)}
@media (max-width:720px){
  .word-help{padding:16px 14px 6px}
  .word-help h2{font-size:23px}
  .wh-word{font-size:19px}
}
.bible-standalone{padding-top:8px}
.bible-standalone .bible-feed-head h2{font-size:clamp(21px,2.4vw,26px)}
.bible-standalone .bible-card{padding:18px 20px 16px}
.bible-standalone .bible-card-title{font-size:20px}
.bible-chapter{font-family:var(--sans);font-size:12.5px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:var(--green);margin:18px 0 8px}
.bible-passage-text .bible-chapter:first-child{margin-top:0}
.bible-study-head{padding-bottom:0;border-bottom:0;margin-bottom:18px}
.bible-key{margin:0 0 16px;padding:16px 22px 14px;background:var(--green-soft);border-left:4px solid var(--green);border-radius:0 12px 12px 0}
.bible-key-label{margin:0 0 6px;font-family:var(--sans);font-size:12px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:var(--terra)}
.bible-key-text{margin:0;font-family:var(--serif);font-style:italic;font-size:21px;line-height:1.5;color:var(--green-dark)}
.bible-key-text .bible-vn{font-style:normal}
.bible-key-ref{margin:8px 0 0;font-family:var(--sans);font-size:14px;font-weight:600;color:var(--green)}
details.bible-passage-full{background:var(--card);border:1px solid var(--line);border-radius:12px;margin:0 0 30px;box-shadow:var(--shadow-sm)}
details.bible-passage-full>summary{display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:52px;padding:12px 20px;cursor:pointer;list-style:none;font-family:var(--sans);font-weight:600;font-size:16px;color:var(--green-dark);border-radius:12px}
details.bible-passage-full>summary::-webkit-details-marker{display:none}
details.bible-passage-full>summary:hover{background:var(--paper-2)}
details.bible-passage-full>summary:focus-visible{outline:3px solid var(--ochre);outline-offset:2px}
.bible-chevron{flex:0 0 auto;width:12px;height:12px;border-right:2.5px solid var(--terra);border-bottom:2.5px solid var(--terra);transform:rotate(45deg);transition:transform .18s ease;margin:-4px 4px 0 0}
details.bible-passage-full[open]>summary{border-bottom:1px solid var(--line);border-radius:12px 12px 0 0}
details.bible-passage-full[open]>summary .bible-chevron{transform:rotate(-135deg);margin:4px 4px 0 0}
details.bible-passage-full .bible-passage-text{padding:16px 20px 4px}
details.bible-passage-full .bible-passage-note{margin:8px 20px 0;padding:12px 0 16px;border-top:1px solid var(--line);font-size:13px;color:var(--muted)}
.bible-sec-verses{margin:0 0 18px;padding:12px 18px 10px;background:var(--card);border:1px solid var(--line);border-left:4px solid var(--terra);border-radius:0 10px 10px 0}
.bible-sec-ref{margin:0 0 6px;font-family:var(--sans);font-size:12.5px;font-weight:700;letter-spacing:.06em;color:var(--green)}
.bible-sec-verses p.bible-verse{margin:0 0 4px;font-family:var(--serif);font-size:18px;line-height:1.55;color:#232623}
.bible-body h3+.bible-sec-verses{margin-top:4px}
@media (max-width:720px){
  .bible-key{padding:14px 16px 12px}
  .bible-key-text{font-size:19px}
  details.bible-passage-full>summary{padding:12px 16px;font-size:15.5px}
  details.bible-passage-full .bible-passage-text{padding:14px 16px 4px}
  details.bible-passage-full .bible-passage-note{margin-left:16px;margin-right:16px}
  .bible-sec-verses{padding:10px 14px 8px}
  .bible-sec-verses p.bible-verse{font-size:17px}
}
.bible-reflect{margin:40px 0 8px;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:26px 28px 22px;box-shadow:var(--shadow-sm)}
.bible-reflect h2{font-family:var(--serif);font-weight:600;font-size:28px;margin:0 0 6px;letter-spacing:-.01em;color:var(--green-dark)}
.bible-reflect h3{font-family:var(--sans);font-size:13px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:var(--terra);margin:0 0 10px}
.bible-reflect-part{margin-top:22px}
.bible-reflect ol,.bible-reflect ul{margin:0;padding-left:24px}
.bible-reflect li{margin:0 0 12px;font-size:17px;line-height:1.6;padding-left:4px}
.bible-heart li::marker{color:var(--terra);font-weight:700}
.bible-practices{list-style:none;padding-left:0!important}
.bible-practices li{position:relative;padding-left:30px}
.bible-practices li::before{content:"";position:absolute;left:4px;top:.55em;width:11px;height:11px;border-radius:50%;border:2px solid var(--green);background:var(--green-soft)}
.bible-memory{margin-top:24px;padding:18px 22px 14px;background:var(--green-soft);border-left:4px solid var(--green);border-radius:0 12px 12px 0}
.bible-memory-text{margin:0;font-family:var(--serif);font-style:italic;font-size:21px;line-height:1.5;color:var(--green-dark)}
.bible-memory-text p.bible-verse{margin:0 0 4px}
.bible-memory-text .bible-vn{font-style:normal;font-family:var(--sans);font-size:12px;font-weight:700;color:var(--terra);padding-right:5px;vertical-align:super}
.bible-memory-ref{margin:8px 0 0;font-family:var(--sans);font-size:14px;font-weight:600;color:var(--green)}
.bible-memory-note{margin:8px 0 4px;font-size:15.5px;line-height:1.55;color:var(--ink,#1E2320)}
.bible-group{margin-top:24px;padding-top:18px;border-top:1px solid var(--line)}
.bible-group h3{color:var(--muted);font-size:12px}
.bible-group li{font-size:15.5px;color:var(--muted);margin-bottom:8px}
.bible-group li::marker{color:var(--muted)}
@media (max-width:720px){
  .bible-reflect{padding:22px 18px 18px}
  .bible-reflect h2{font-size:25px}
  .bible-memory{padding:16px 16px 12px}
  .bible-memory-text{font-size:19px}
}
.bible-read-ahead{margin:24px 0 8px;border:1px solid var(--line);border-left:4px solid var(--terra);border-radius:0 14px 14px 0;padding:20px 26px 10px;background:var(--card)}
.bible-read-ahead h2{font-family:var(--serif);font-weight:600;font-size:24px;margin:0 0 6px;letter-spacing:-.01em}
.bible-read-ahead-note{margin:0 0 12px;color:#3C3F3C}
.bible-read-list{list-style:none;margin:0;padding:0}
.bible-read-list li{display:flex;flex-wrap:wrap;gap:4px 14px;align-items:baseline;padding:9px 0;border-top:1px solid var(--line);font-size:17px}
.bible-read-day{flex:0 0 190px;font-family:var(--sans);font-size:14px;font-weight:700;color:var(--green)}
.bible-read-list a{font-family:var(--serif);font-size:19px;color:var(--green-dark);text-decoration:underline;text-underline-offset:3px}
.bible-print-link{margin:22px 0 0}
.bible-print-btn{display:inline-flex;align-items:center;min-height:46px;padding:10px 22px;border:2px solid var(--green);border-radius:999px;font-family:var(--sans);font-weight:700;font-size:15.5px;color:var(--green);text-decoration:none;background:var(--card)}
.bible-print-btn:hover{background:var(--green-soft)}
.bible-print-btn:focus-visible{outline:3px solid var(--ochre);outline-offset:2px}
.bible-ask{margin:32px 0 8px;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:22px 26px 18px;box-shadow:var(--shadow-sm)}
.bible-ask h2{font-family:var(--serif);font-weight:600;font-size:24px;margin:0 0 4px}
.bible-ask-line{margin:0 0 14px;color:#3C3F3C}
.bible-ask-label{display:block;font-family:var(--sans);font-size:14px;font-weight:600;margin:0 0 5px;color:var(--green-dark)}
.bible-ask-label span{font-weight:400;color:var(--muted)}
.bible-ask-input{display:block;width:100%;box-sizing:border-box;font:inherit;font-size:16px;padding:10px 12px;border:1px solid var(--line);border-radius:10px;background:var(--paper);color:inherit}
.bible-ask-input:focus{outline:3px solid var(--ochre);outline-offset:1px}
.bible-ask-input[aria-invalid="true"]{border-color:var(--terra)}
textarea.bible-ask-input{resize:vertical;min-height:96px}
.bible-ask-row{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:12px}
.bible-ask-btn{margin-top:14px;min-height:46px;padding:10px 24px;border:0;border-radius:999px;background:var(--green);color:#fff;font-family:var(--sans);font-weight:700;font-size:15.5px;cursor:pointer}
.bible-ask-btn[disabled]{opacity:.7;cursor:default}
.bible-ask-status{margin:10px 0 0;font-size:15px;min-height:1em}
.bible-ask-status.is-ok{color:var(--green);font-weight:600}
.bible-ask-status.is-error{color:var(--terra);font-weight:600}
.bible-ask-note{margin:10px 0 0;font-size:14px;color:var(--muted)}
.bible-ask-form.is-done textarea,.bible-ask-form.is-done input,.bible-ask-form.is-done .bible-ask-btn{opacity:.6}
@media (max-width:720px){
  .bible-read-ahead,.bible-ask{padding-left:18px;padding-right:18px}
  .bible-read-day{flex-basis:100%}
  .bible-ask-row{grid-template-columns:1fr}
}

.bible-landing .bible-land-head{padding:18px 0 8px}
.bible-landing .bible-land-head h1{font-family:var(--serif);font-weight:600;font-size:clamp(36px,5vw,52px);line-height:1.05;margin:0 0 8px;color:var(--green-dark)}
.bible-landing .bible-land-head p{margin:0 0 14px;font-family:var(--serif);font-size:20px;line-height:1.45;color:#3C3F3C}
.bible-land-jump{display:flex;flex-wrap:wrap;gap:6px 10px;align-items:center;font-family:var(--sans);font-size:15px;font-weight:600;margin:0 0 8px}
.bible-land-jump a{color:var(--green-dark);text-decoration:none;border-bottom:1px solid transparent}
.bible-land-jump a:hover{border-bottom-color:var(--terra)}
.bible-land-jump span{color:var(--muted)}
.bible-land{margin:28px 0 0;padding:22px 0 0;border-top:1px solid var(--line)}
.bible-land h2{font-family:var(--serif);font-weight:600;font-size:clamp(26px,3vw,32px);line-height:1.15;margin:0 0 6px;color:var(--green-dark)}
.bible-land-sub{margin:0 0 14px;font-size:16.5px;line-height:1.5;color:#3C3F3C}
.bible-land-card{display:block;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px 20px 16px;box-shadow:var(--shadow-sm)}
.bible-land-card-photo{display:grid;grid-template-columns:180px 1fr;gap:18px;align-items:center}
.bible-land-thumb{display:block;border-radius:10px;overflow:hidden}
.bible-land-thumb img{display:block;width:100%;height:auto}
.bible-land-meta{display:flex;flex-wrap:wrap;gap:6px 12px;margin:0 0 6px;font-family:var(--sans);font-size:13px;font-weight:600;color:var(--terra)}
.bible-land-meta time{color:var(--muted);font-weight:600}
.bible-land-title{font-family:var(--serif);font-weight:600;font-size:22px;line-height:1.25;margin:0 0 6px}
.bible-land-title a{color:var(--green-dark);text-decoration:none}
.bible-land-desc{margin:0 0 10px;font-size:16.5px;line-height:1.5}
.bible-land-read{margin:0;font-family:var(--sans);font-weight:700;font-size:15px}
.bible-land-read a{color:var(--green);text-decoration:none}
.bible-land-earlier{margin:12px 0 0;padding:0;list-style:none}
.bible-land-earlier li{margin:0 0 6px;font-size:15.5px}
.bible-land-also{margin:12px 0 0;font-size:15.5px;line-height:1.5}
.bible-landing .bible-ask{margin:32px 0 8px;padding:18px 20px 14px}
.bible-landing .bible-ask h2{font-size:22px}
.bible-landing textarea.bible-ask-input{min-height:72px}
@media (max-width:640px){
  .bible-land-card-photo{grid-template-columns:1fr}
  .bible-land-card{padding:16px 16px 14px}
}

.bible-crumb{font-family:var(--sans);font-size:14px;margin:0 0 14px;color:var(--muted)}
.bible-crumb a{color:var(--green-dark);text-decoration:none}
.bible-archive{margin:22px 0 8px}
.bible-archive h2{font-family:var(--serif);font-weight:600;font-size:24px;margin:0 0 8px;color:var(--green-dark)}
.bible-archive h3{font-family:var(--sans);font-size:13px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--terra);margin:14px 0 6px}
.bible-archive ul{margin:0;padding:0;list-style:none}
.bible-archive li{margin:0;border-top:1px solid var(--line)}
.bible-archive a{display:block;padding:10px 0;color:var(--green-dark);text-decoration:none;font-size:16px;line-height:1.4}
.bible-study-nav{margin:22px 0 8px}
.bible-study-nav p{margin:0 0 8px}

.bible-tabs{border-bottom:1px solid var(--line)}
.bible-tabs-inner{display:flex;flex-wrap:nowrap;align-items:stretch;gap:2px;overflow-x:auto;-webkit-overflow-scrolling:touch;scrollbar-width:none}
.bible-tabs-inner::-webkit-scrollbar{display:none}
.bible-tabs a{flex:0 0 auto;display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:0 10px;font-family:var(--sans);font-size:14px;font-weight:650;color:var(--muted);text-decoration:none;border-bottom:3px solid transparent;white-space:nowrap}
.bible-tabs a[aria-current="page"]{color:var(--green-dark);border-bottom-color:var(--green)}
@media (max-width:420px){
  .bible-tabs-inner{gap:0;justify-content:space-between}
  .bible-tabs a{font-size:13px;padding:0 6px}
}
</style>"""

def with_css(page):
    return page.replace('<link rel="stylesheet" href="/styles.css">', '<link rel="stylesheet" href="/styles.css">\n' + PAGE_CSS, 1)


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
<link rel="alternate" type="application/rss+xml" title="Posted Weekly Bible Study" href="https://postedweekly.com/bible/feed.xml">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta name="theme-color" content="#2f6f5e">
<meta property="og:type" content="{og_type}">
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


def is_standalone(s):
    return bool(s.get("standalone"))


def label(s):
    if is_standalone(s):
        if s.get("label"):
            return E(s["label"])
        return f"{E(s['series'])} &middot; Week {int(s['week'])}"
    return f"{E(s['book'])}, Study {int(s['study'])}"


def series_key(s):
    return (s["date"], int(s.get("study", 0)), s["slug"])


def split(studies):
    series = sorted([s for s in studies if not is_standalone(s)], key=series_key)
    standalone = sorted([s for s in studies if is_standalone(s)], key=lambda x: (x["date"], x["slug"]), reverse=True)
    return series, standalone


def verse_map(s):
    return {(v.get("chapter", 1), int(v["n"])): v["text"] for v in s["verses"]}


def is_multi(s):
    return len({v.get("chapter", 1) for v in s["verses"]}) > 1


def vnum(s, ch, n):
    return f"{ch}:{n}" if is_multi(s) else f"{n}"


def lookup(s, refs):
    vm = verse_map(s)
    out = []
    for r in refs:
        key = (int(r["chapter"]), int(r["n"]))
        if key not in vm:
            raise SystemExit(f"{s['slug']}: verse {key} is not in the passage data")
        out.append((key[0], key[1], vm[key]))
    return out


def verse_ref(s, ch, n):
    book = s.get("book")
    if not book:
        book = "John" if s["slug"].startswith("john") else s["passage"].split()[0]
    return f"{book} {ch}:{n}"


def verse_lines(s, refs, indent="      "):
    lines = []
    for ch, n, text in lookup(s, refs):
        body = word_help.link_verse_text(text, verse_ref(s, ch, n), s) if s.get("word_help") else E(text)
        lines.append(f'{indent}<p class="bible-verse"><sup class="bible-vn">{vnum(s, ch, n)}</sup>{body}</p>')
    return "\n".join(lines)


def key_verse_block(s):
    kv = s.get("key_verse")
    if not kv:
        raise SystemExit(f"{s['slug']}: missing key_verse")
    refs = kv["verses"]
    if not 1 <= len(refs) <= 2:
        raise SystemExit(f"{s['slug']}: key_verse must be one or two verses")
    return f"""  <aside class="bible-key" aria-label="Key verse">
    <p class="bible-key-label">Key verse{"s" if len(refs) > 1 else ""}</p>
    <blockquote class="bible-key-text">
{verse_lines(s, refs, "      ")}
    </blockquote>
    <p class="bible-key-ref">{E(kv["ref"])} (KJV)</p>
  </aside>"""


def scripture_block(s):
    chapters = {v.get("chapter", 1) for v in s["verses"]}
    multi = len(chapters) > 1
    out = []
    current = None
    for v in s["verses"]:
        ch = v.get("chapter", 1)
        if multi and ch != current:
            out.append(f'        <p class="bible-chapter">Chapter {ch}</p>')
            current = ch
        num = f'{ch}:{int(v["n"])}' if multi else f'{int(v["n"])}'
        ref = verse_ref(s, ch, int(v["n"]))
        body = word_help.link_verse_text(v["text"], ref, s) if s.get("word_help") else E(v["text"])
        out.append(f'        <p class="bible-verse"><sup class="bible-vn">{num}</sup>{body}</p>')
    lines = "\n".join(out)
    return f"""  <details class="bible-passage bible-passage-full">
    <summary><span>Read the full passage ({E(s['passage'])}, KJV)</span><span class="bible-chevron" aria-hidden="true"></span></summary>
    <div class="bible-passage-text">
{lines}
    </div>
    <p class="bible-passage-note">Scripture quotations are from the King James Version, which is in the public domain in the United States.</p>
  </details>"""


def reflect_block(s):
    """Personal application section: heart questions, practices, memory verse, small-group questions."""
    r = s.get("reflect")
    if not r:
        raise SystemExit(f"{s['slug']}: missing reflect")
    hq = r.get("heart_questions") or []
    pr = r.get("practices") or []
    gq = s.get("group_questions") or []
    if not 4 <= len(hq) <= 5:
        raise SystemExit(f"{s['slug']}: reflect.heart_questions must have 4 or 5 questions")
    if not 2 <= len(pr) <= 3:
        raise SystemExit(f"{s['slug']}: reflect.practices must have 2 or 3 practices")
    if not 2 <= len(gq) <= 3:
        raise SystemExit(f"{s['slug']}: group_questions must have 2 or 3 questions")
    kv = s["key_verse"]
    refs = kv["verses"]
    heart = "\n".join(f"        <li>{E(q)}</li>" for q in hq)
    practices = "\n".join(f"        <li>{E(q)}</li>" for q in pr)
    group = "\n".join(f"        <li>{E(q)}</li>" for q in gq)
    heading = r.get("heading") or "Reflect on Your Life"
    encourage = r.get("memory_encouragement") or "Try to memorize this verse this week."
    return f"""  <section class="bible-reflect" aria-labelledby="reflect-title">
    <h2 id="reflect-title">{E(heading)}</h2>
    <div class="bible-reflect-part">
      <h3 id="heart-title">Look at your heart</h3>
      <ol class="bible-heart" aria-labelledby="heart-title">
{heart}
      </ol>
    </div>
    <div class="bible-reflect-part">
      <h3 id="practices-title">Live it this week</h3>
      <ul class="bible-practices" aria-labelledby="practices-title">
{practices}
      </ul>
    </div>
    <div class="bible-memory" aria-labelledby="memory-title">
      <h3 id="memory-title">Memory verse</h3>
      <blockquote class="bible-memory-text">
{verse_lines(s, refs, "        ")}
      </blockquote>
      <p class="bible-memory-ref">{E(kv["ref"])} (KJV)</p>
      <p class="bible-memory-note">{E(encourage)}</p>
    </div>
    <div class="bible-group">
      <h3 id="group-title">For small groups</h3>
      <ol aria-labelledby="group-title">
{group}
      </ol>
    </div>
  </section>"""


def section_verses(s, sec):
    sv = sec.get("verses")
    if not sv:
        raise SystemExit(f"{s['slug']}: section '{sec['heading']}' has no verses")
    if len(sv) > 4:
        raise SystemExit(f"{s['slug']}: section '{sec['heading']}' quotes {len(sv)} verses (max 4)")
    ref = sec.get("verses_ref") or s["passage"]
    return f"""    <blockquote class="bible-sec-verses">
      <p class="bible-sec-ref">{E(ref)} <span class="bible-translation">(KJV)</span></p>
{verse_lines(s, sv, "      ")}
    </blockquote>"""


# ---------------------------------------------------------------- read-ahead plan
DASHES = "\u2013-"


def parse_ref(ref):
    """'Genesis 2:4-25' -> ('Genesis', 2, 4, 2, 25); 'Genesis 1:1-2:3' -> ('Genesis', 1, 1, 2, 3)."""
    import re
    m = re.match(r"^\s*((?:[1-3]\s)?[A-Za-z ]+?)\s+(\d+):(\d+)(?:\s*[" + DASHES + r"]\s*(?:(\d+):)?(\d+))?\s*$", ref)
    if not m:
        return None
    book, c1, v1, c2, v2 = m.groups()
    c1, v1 = int(c1), int(v1)
    if v2 is None:
        return book, c1, v1, c1, v1
    return book, c1, v1, int(c2) if c2 else c1, int(v2)


def fmt_ref(book, c1, v1, c2, v2):
    if (c1, v1) == (c2, v2):
        return f"{book} {c1}:{v1}"
    if c1 == c2:
        return f"{book} {c1}:{v1}\u2013{v2}"
    return f"{book} {c1}:{v1}\u2013{c2}:{v2}"


def next_study_date(d):
    """Series studies go up Sunday and Wednesday mornings. Return the next publish date after d."""
    wd = d.weekday()  # Mon=0 ... Sun=6
    if wd == 6:
        return d + datetime.timedelta(days=3)
    if wd == 2:
        return d + datetime.timedelta(days=4)
    ahead = [(6 - wd) % 7, (2 - wd) % 7]
    ahead = [a for a in ahead if a] or [7]
    return d + datetime.timedelta(days=min(ahead))


def auto_split(ref, n):
    """Split a passage into n roughly equal daily readings (same-chapter passages only)."""
    pr = parse_ref(ref)
    if not pr:
        return None
    book, c1, v1, c2, v2 = pr
    if c1 != c2:
        return None
    total = v2 - v1 + 1
    n = max(1, min(n, total))
    out, start = [], v1
    for i in range(n):
        size = total // n + (1 if i < total % n else 0)
        out.append(fmt_ref(book, c1, start, c1, start + size - 1))
        start += size
    return out


def read_ahead_plan(s):
    """Return {'passage', 'days': [{'label', 'ref', 'url'}]} or None.

    Uses the study's own read_ahead field when present. Otherwise works it out:
    the next passage comes from the study's next field, and the number of days is
    the number of days from this study's date through the next Sunday/Wednesday
    publish date (Sun->Wed = 3, Wed->Sun = 4).
    """
    ra = s.get("read_ahead") or {}
    passage = ra.get("passage") or (s.get("next") or {}).get("passage")
    if not passage:
        return None
    d0 = datetime.date.fromisoformat(s["date"])
    if ra.get("next_study_date"):
        dn = datetime.date.fromisoformat(ra["next_study_date"])
    elif not is_standalone(s):
        dn = next_study_date(d0)
    else:
        dn = None
    days = ra.get("days")
    if days:
        out = []
        for i, day in enumerate(days):
            if day.get("date"):
                dd = datetime.date.fromisoformat(day["date"])
                label_ = dd.strftime("%A, %B ") + str(dd.day)
            elif day.get("label"):
                label_ = day["label"]
            elif dn:
                dd = d0 + datetime.timedelta(days=i + 1)
                label_ = dd.strftime("%A, %B ") + str(dd.day)
            else:
                label_ = f"Day {i + 1}"
            out.append({"label": label_, "ref": day["ref"]})
    else:
        n = (dn - d0).days if dn else 3
        refs = auto_split(passage, n)
        if not refs:
            refs = [passage]
        out = []
        for i, r in enumerate(refs):
            if dn:
                dd = d0 + datetime.timedelta(days=i + 1)
                label_ = dd.strftime("%A, %B ") + str(dd.day)
            else:
                label_ = f"Day {i + 1}"
            out.append({"label": label_, "ref": r})
    for day in out:
        day["url"] = kjv_reader_url(day["ref"])
    return {"passage": passage, "days": out, "next_date": dn}


def kjv_reader_url(ref):
    from urllib.parse import quote
    return "https://www.biblegateway.com/passage/?search=" + quote(ref.replace("\u2013", "-")) + "&version=KJV"


def read_ahead_block(s):
    plan = read_ahead_plan(s)
    if not plan:
        return ""
    items = "\n".join(
        f'      <li><span class="bible-read-day">{E(d["label"])}</span> <a href="{E(d["url"])}" rel="noopener">{E(d["ref"])}</a></li>'
        for d in plan["days"])
    when = ""
    if plan["next_date"] and not is_standalone(s):
        dn = plan["next_date"]
        when = f" before the next study on {dn.strftime('%A')}, {dn.strftime('%B')} {dn.day}"
    return f"""  <section class="bible-read-ahead" aria-labelledby="read-ahead-title">
    <h2 id="read-ahead-title">Read ahead before the next study</h2>
    <p class="bible-read-ahead-note">Our next study is {E(plan["passage"])}. Read it a little at a time{when}, in the King James Version.</p>
    <ol class="bible-read-list">
{items}
    </ol>
  </section>"""


# ---------------------------------------------------------------- question form
QUESTION_SCRIPT = """<script>
(function(){
  var ENDPOINT="https://formsubmit.co/ajax/74b4c137e1f6a2fa906029097512ca05";
  var forms=[].slice.call(document.querySelectorAll(".bible-ask-form"));
  var EMAIL_RE=/^[^\\s@]+@[^\\s@]+\\.[^\\s@]{2,}$/;
  var OK="Thank you for your question. We read every one.";
  forms.forEach(function(form){
    var q=form.querySelector("textarea[name='question']");
    var email=form.querySelector("input[name='email']");
    var name=form.querySelector("input[name='first_name']");
    var btn=form.querySelector(".bible-ask-btn");
    var status=form.querySelector(".bible-ask-status");
    var honey=form.querySelector("input[name='_honey']");
    function setStatus(msg, kind){ status.textContent=msg; status.className="bible-ask-status"+(kind?" is-"+kind:""); }
    q.addEventListener("input", function(){ q.removeAttribute("aria-invalid"); if(status.classList.contains("is-error")) setStatus(""); });
    form.addEventListener("submit", function(ev){
      ev.preventDefault();
      var question=(q.value||"").trim();
      var em=(email.value||"").trim();
      if(!question){ q.setAttribute("aria-invalid","true"); setStatus("Please write your question before sending.","error"); q.focus(); return; }
      if(em && (!EMAIL_RE.test(em) || em.length>254)){ email.setAttribute("aria-invalid","true"); setStatus("Please check the email address, or leave it blank.","error"); email.focus(); return; }
      if(honey && honey.value){ setStatus(OK,"ok"); form.classList.add("is-done"); return; }
      btn.disabled=true;
      var label=btn.textContent; btn.textContent="Sending\u2026";
      setStatus("");
      var ctrl=window.AbortController?new AbortController():null;
      var timer=ctrl?setTimeout(function(){ ctrl.abort(); },120000):null;
      fetch(ENDPOINT,{
        method:"POST",
        headers:{"Content-Type":"application/json","Accept":"application/json"},
        body:JSON.stringify({
          question:question,
          first_name:(name.value||"").trim(),
          email:em,
          study:form.getAttribute("data-study")||"",
          _subject:"Bible study question",
          _template:"table",
          _captcha:"false",
          _honey:honey?honey.value:"",
          page:location.href
        }),
        signal:ctrl?ctrl.signal:undefined
      }).then(function(r){
        return r.json().catch(function(){ return {}; }).then(function(j){
          if(r.ok && String(j.success)==="true") return true;
          throw new Error("submit failed "+r.status);
        });
      }).then(function(){
        if(timer) clearTimeout(timer);
        setStatus(OK,"ok"); form.classList.add("is-done");
      }).catch(function(){
        if(timer) clearTimeout(timer);
        btn.disabled=false; btn.textContent=label;
        setStatus("Sorry, your question could not be sent. Please try again in a moment.","error");
      });
    });
  });
})();
</script>"""


def question_box(study_slug, uid):
    return f"""  <section class="bible-ask" aria-labelledby="{uid}-ask-title">
    <h2 id="{uid}-ask-title">Send a question</h2>
    <p class="bible-ask-line">Have a question about the Bible or this study? Send it to us.</p>
    <form class="bible-ask-form" data-study="{E(study_slug)}" action="{SIGNUP_ENDPOINT}" method="post" novalidate>
      <label class="bible-ask-label" for="{uid}-ask-question">Your question</label>
      <textarea class="bible-ask-input" id="{uid}-ask-question" name="question" rows="4" maxlength="3000" required></textarea>
      <div class="bible-ask-row">
        <div>
          <label class="bible-ask-label" for="{uid}-ask-name">First name <span>(optional)</span></label>
          <input class="bible-ask-input" type="text" id="{uid}-ask-name" name="first_name" autocomplete="given-name" maxlength="80">
        </div>
        <div>
          <label class="bible-ask-label" for="{uid}-ask-email">Email <span>(optional, if you'd like a reply)</span></label>
          <input class="bible-ask-input" type="email" id="{uid}-ask-email" name="email" autocomplete="email" inputmode="email" maxlength="254">
        </div>
      </div>
      <div class="brief-signup-hp" aria-hidden="true"><label>Leave this field empty <input type="text" name="_honey" tabindex="-1" autocomplete="off"></label></div>
      <button class="bible-ask-btn" type="submit">Send question</button>
      <p class="bible-ask-status" role="status" aria-live="polite"></p>
      <noscript><p class="bible-ask-status">Please turn on JavaScript to send a question.</p></noscript>
    </form>
    <p class="bible-ask-note">Good questions may be answered in a future study, without using your name.</p>
  </section>"""


def print_button(s):
    return f"""  <p class="bible-print-link"><a class="bible-print-btn" href="/bible/{s['slug']}-guide.html">Print the study guide</a></p>"""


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
        "isPartOf": {"@type": "CreativeWorkSeries", "name": ("Standalone studies" if is_standalone(s) else s["series"]), "url": BASE + "/bible/"},
        "author": {"@type": "Organization", "name": "Posted Weekly", "url": BASE + "/"},
        "publisher": {"@type": "Organization", "name": "Posted Weekly", "url": BASE + "/",
                      "logo": {"@type": "ImageObject", "url": BASE + "/apple-touch-icon.png"}},
        "inLanguage": "en",
    }
    walk = []
    for sec in s["sections"]:
        walk.append(f'    <h3>{E(sec["heading"])}</h3>')
        walk.append(section_verses(s, sec))
        walk.append(paras(sec["paragraphs"]))
    xrefs = "\n".join(
        f'      <li><span class="bible-xref-ref">{E(x["ref"])}</span> <q>{E(x["text"])}</q></li>'
        for x in s["cross_references"])

    series, standalone = split(studies)
    ordered = standalone if is_standalone(s) else series
    pos = [x["slug"] for x in ordered].index(s["slug"])
    prev_s = ordered[pos - 1] if pos > 0 else None
    next_s = ordered[pos + 1] if pos + 1 < len(ordered) else None
    next_word = "Next week" if is_standalone(s) else "Next"
    def _lab(item):
        if is_standalone(item):
            return item["passage"]
        return f"{item['book']}, Study {int(item['study'])}"
    pager = section_pager(
        f"/bible/{prev_s['slug']}.html" if prev_s else None,
        _lab(prev_s) if prev_s else "",
        f"/bible/{next_s['slug']}.html" if next_s else None,
        _lab(next_s) if next_s else "",
        "/bible/#all-studies",
    )

    cover = ""
    if s.get("cover"):
        c = s["cover"]
        cover = (f'  <figure class="bible-cover"><img src="{E(c["src"])}" alt="{E(c["alt"])}" width="1200" height="750" fetchpriority="high">'
                 + (f'<figcaption>{E(c["credit"])}</figcaption>' if c.get("credit") else "") + "</figure>\n")

    page = f"""{head(s["seo_title"], s["description"], canon, ld, "article")}
<body class="bible-page bible-study-page">
<a class="skip" href="#main">Skip to content</a>
{NAV}
{bible_tabs("verse")}
<main id="main">
<article class="bible-study">
  <p class="bible-crumb"><a href="/bible/">Bible</a> <span aria-hidden="true">&rsaquo;</span> <a href="/bible/">Verse by Verse</a> <span aria-hidden="true">&rsaquo;</span> <span>{E(s.get("book") or s["passage"].split()[0])}</span></p>
  <header class="bible-study-head">
    <p class="bible-label"><span class="beat beat-bible">{label(s)}</span><time datetime="{s['date']}">{long_date(s['date'])}</time><span class="dot" aria-hidden="true">&middot;</span><span>{minutes} min read</span></p>
    <h1>{E(s['title'])}</h1>
    <p class="bible-deck">{E(s['deck'])}</p>
{share_row(canon, s['title'], "bible", s['slug'], "top", label="Share this study")}
  </header>
{cover}{key_verse_block(s)}
{scripture_block(s)}
{word_help.box_html(s)}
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
{reflect_block(s)}
  <section class="bible-prayer" aria-labelledby="prayer-title">
    <h2 id="prayer-title">Closing prayer</h2>
    <p>{E(s['prayer'])}</p>
  </section>
  <aside class="bible-next" aria-labelledby="next-title">
    <p class="eyebrow" id="next-title">{next_word}</p>
    <p class="bible-next-passage">{next_word}: {E(s['next']['passage'])}</p>
    <p>{E(s['next']['note'])}</p>
  </aside>
{read_ahead_block(s)}
{print_button(s)}
{signup_box(compact=True, default="bible", uid="bible-study")}
{share_row(canon, s['title'], "bible", s['slug'], "bottom", label="Share this study")}
{pager}
{question_box(s['slug'], "bible-study")}
</article>
</main>
{FOOTER}
{QUESTION_SCRIPT}
{SIGNUP_SCRIPT}
{share_script()}
</body>
</html>
"""
    return with_css(page)


def card(s, featured=False):
    cls = "bible-card bible-featured" if featured else "bible-card"
    h = "h2" if featured else "h3"
    cta = "Read the latest study" if featured else "Read the study"
    return f"""      <article class="{cls}">
        <p class="bible-label"><span class="beat beat-bible">{label(s)}</span><time datetime="{s['date']}">{long_date(s['date'])}</time></p>
        <{h} class="bible-card-title"><a href="/bible/{s['slug']}.html">{E(s['title'])}</a></{h}>
        <p class="bible-card-passage">{E(s['passage'])} &middot; King James Version</p>
        <p class="bible-card-sum">{E(s['deck'])}</p>
        <p class="bible-card-foot"><a class="read-full" href="/bible/{s['slug']}.html">{cta} <span aria-hidden="true">&rarr;</span></a></p>
      </article>"""



def discovery_studies():
    """Discovery Bible Study entries, if that separate section has been built."""
    path = os.path.join(HERE, "discovery", "studies.json")
    if not os.path.exists(path):
        return []
    data = json.load(open(path, encoding="utf-8"))
    return list(data.get("studies", []))


def special_section():
    """Special Articles section on /bible/."""
    path = os.path.join(HERE, "special", "the-birth-of-christ.html")
    if not os.path.exists(path):
        return ""
    return landing_section(
        "special",
        "Special Articles",
        "Occasional articles for special days. No study questions.",
        "",
        landing_card(
            href="/bible/special/the-birth-of-christ.html",
            title="The Birth of Christ: What Scripture Says and Why We Celebrate on December 25",
            ref="Luke 2:1–20",
            date="2026-12-25",
            desc="What Luke and Matthew say about the birth of Christ, and why Christians celebrate it on December 25.",
            thumb="/assets/covers/birth-of-christ-why-december-25.webp",
            thumb_alt="A small nativity scene of Mary, Joseph, and the baby Jesus, photographed against warm golden lights",
        ),
    )


def discovery_section():
    """Discover the Bible section on /bible/."""
    studies = discovery_studies()
    if not studies:
        card_html = """      <article class="bible-land-card">
        <p class="bible-land-desc">First study: Prayer (Matthew 6:5–15), Friday, January 1.</p>
      </article>"""
    else:
        latest = sorted(studies, key=lambda s: (s["date"], int(s["number"])))[-1]
        card_html = landing_card(
            href=f"/bible/discovery/{latest['slug']}.html",
            title=latest["title"],
            ref=latest["passage"],
            date=latest["date"],
            desc=latest.get("description") or latest["title"],
        )
    return landing_section(
        "discover",
        "Discover the Bible",
        "A weekly topic study using Connect · Discover · Multiply. New studies Fridays.",
        "",
        card_html,
    )


def landing_card(href, title, ref, date, desc, thumb=None, thumb_alt=""):
    thumb_html = ""
    cls = "bible-land-card"
    if thumb:
        cls += " bible-land-card-photo"
        thumb_html = (
            f'<a class="bible-land-thumb" href="{href}">'
            f'<img src="{thumb}" alt="{E(thumb_alt)}" width="1200" height="750" loading="lazy" decoding="async"></a>'
        )
    return f"""      <article class="{cls}">
        {thumb_html}
        <div class="bible-land-body">
          <p class="bible-land-meta"><span>{E(ref)}</span><time datetime="{date}">{long_date(date)}</time></p>
          <h3 class="bible-land-title"><a href="{href}">{E(title)}</a></h3>
          <p class="bible-land-desc">{E(desc)}</p>
          <p class="bible-land-read"><a href="{href}">Read <span aria-hidden="true">&rarr;</span></a></p>
        </div>
      </article>"""


def landing_section(anchor, heading, subtitle, extra, card_html):
    return f"""
  <section class="bible-land" id="{anchor}" aria-labelledby="{anchor}-title">
    <h2 id="{anchor}-title">{heading}</h2>
    <p class="bible-land-sub">{subtitle}</p>
    <div class="bible-land-cards">
{card_html}
    </div>
{extra}  </section>
"""



BOOK_ORDER = [
    "Genesis", "Exodus", "Leviticus", "Numbers", "Deuteronomy", "Joshua", "Judges", "Ruth",
    "1 Samuel", "2 Samuel", "1 Kings", "2 Kings", "1 Chronicles", "2 Chronicles", "Ezra",
    "Nehemiah", "Esther", "Job", "Psalms", "Proverbs", "Ecclesiastes", "Song of Solomon",
    "Isaiah", "Jeremiah", "Lamentations", "Ezekiel", "Daniel", "Hosea", "Joel", "Amos",
    "Obadiah", "Jonah", "Micah", "Nahum", "Habakkuk", "Zephaniah", "Haggai", "Zechariah",
    "Malachi", "Matthew", "Mark", "Luke", "John", "Acts", "Romans", "1 Corinthians",
    "2 Corinthians", "Galatians", "Ephesians", "Philippians", "Colossians",
    "1 Thessalonians", "2 Thessalonians", "1 Timothy", "2 Timothy", "Titus", "Philemon",
    "Hebrews", "James", "1 Peter", "2 Peter", "1 John", "2 John", "3 John", "Jude", "Revelation",
]


def short_title(title):
    return title.split(":", 1)[0].strip()


def archive_html():
    """All published Verse by Verse studies, grouped by book, from bible/studies.json."""
    if not os.path.exists(INDEX_PATH):
        return ""
    data = json.load(open(INDEX_PATH, encoding="utf-8"))
    series = list(data.get("studies", []))
    other = list(data.get("standalone", []))
    groups = {}
    for s in series:
        groups.setdefault(s.get("book") or "Other", []).append(s)
    books = sorted(groups, key=lambda b: BOOK_ORDER.index(b) if b in BOOK_ORDER else 999)
    parts = ['  <section class="bible-archive" id="all-studies" aria-labelledby="all-studies-title">',
             '    <h2 id="all-studies-title">All studies</h2>']
    for book in books:
        items = sorted(groups[book], key=lambda s: int(s.get("study") or 0))
        parts.append(f'    <h3>{E(book)}</h3>')
        parts.append('    <ul>')
        for i, s in enumerate(items, 1):
            n = int(s.get("study") or i)
            parts.append(
                f'      <li><a href="/bible/{s["slug"]}.html">Study {n} · {E(s["passage"])} · {E(short_title(s["title"]))}</a></li>'
            )
        parts.append('    </ul>')
    if other:
        parts.append('    <h3>Other studies</h3>')
        parts.append('    <ul>')
        for s in other:
            parts.append(
                f'      <li><a href="/bible/{s["slug"]}.html">{E(s["passage"])} · {E(short_title(s["title"]))}</a></li>'
            )
        parts.append('    </ul>')
    parts.append('  </section>')
    return chr(10).join(parts) + chr(10)


def section_pager(prev_href, prev_label, next_href, next_label, all_href, all_label="See all studies"):
    bits = []
    if prev_href:
        bits.append(f'    <p class="bible-prev"><a href="{prev_href}">&larr; Previous: {E(prev_label)}</a></p>')
    if next_href:
        bits.append(f'    <p class="bible-next-link"><a href="{next_href}">Next: {E(next_label)} &rarr;</a></p>')
    bits.append(f'    <p class="bible-all"><a href="{all_href}">{all_label}</a></p>')
    return '  <nav class="bible-study-nav" aria-label="Study navigation">\n' + chr(10).join(bits) + '\n  </nav>'


def render_index(studies):
    canon = f"{BASE}/bible/"
    series, standalone = split(studies)
    newest = series[-1] if series else standalone[0]
    past = list(reversed(series[:-1])) if series else []
    title = "Bible: Verse by Verse, Discover the Bible, and Special Articles (KJV) | Posted Weekly"
    desc = "Scripture-centered studies in the King James Version: Verse by Verse, Discover the Bible, and Special Articles."
    ld = {
        "@context": "https://schema.org", "@type": "CollectionPage",
        "name": "Posted Weekly Bible", "description": desc, "url": canon,
        "isPartOf": {"@type": "WebSite", "name": "Posted Weekly", "url": BASE + "/"},
        "hasPart": [{"@type": "Article", "headline": s["title"], "url": f"{BASE}/bible/{s['slug']}.html"} for s in list(reversed(series)) + standalone],
    }
    latest_card = landing_card(
        href=f"/bible/{newest['slug']}.html",
        title=newest["title"],
        ref=newest["passage"],
        date=newest["date"],
        desc="The Bible opens with God, and with a world he calls into being by his word.",
    )
    earlier = ""
    if past:
        links = "\n".join(
            f'        <li><a href="/bible/{s["slug"]}.html">{E(s["title"])}</a> <span>{E(s["passage"])}</span></li>'
            for s in past
        )
        earlier = f"""    <ul class="bible-land-earlier">
{links}
    </ul>
"""
    also = ""
    if standalone:
        items = " ".join(
            f'<a href="/bible/{s["slug"]}.html">{E(s["title"])}</a>'
            for s in standalone
        )
        also = f'    <p class="bible-land-also">Also in Verse by Verse: {items}</p>\n'
    verse = landing_section(
        "verse-by-verse",
        "Verse by Verse",
        "Through the Bible, Genesis to Revelation. New studies Sundays and Wednesdays.",
        earlier + also,
        latest_card,
    )
    page = f"""{head(title, desc, canon, ld, "website")}
<body class="bible-page bible-landing">
<a class="skip" href="#main">Skip to content</a>
{NAV}
{bible_tabs("verse")}
<main id="main">
<div class="wrap">
  <header class="bible-land-head">
    <h1>Bible</h1>
    <p>Scripture-centered studies in the King James Version.</p>
  </header>
{signup_bar(uid="bible-bar", default="bible")}
{verse}
{archive_html()}  <p class="bible-land-also"><a href="/bible/discovery/">Also: Discover the Bible, Mondays and Fridays &rarr;</a></p>
{question_box("bible-index", "bible")}
</div>
</main>
{FOOTER}
{SIGNUP_SCRIPT}
{QUESTION_SCRIPT}
</body>
</html>
"""
    return with_css(page)


GUIDE_CSS = """
@page{size:letter;margin:0.32in}
*{box-sizing:border-box}
body{margin:0;background:#F3EFE7;color:#1E2320;font-family:'Plus Jakarta Sans',-apple-system,'Segoe UI',Helvetica,Arial,sans-serif;font-size:15px;line-height:1.45}
.guide{max-width:8in;margin:24px auto;background:#fff;padding:0.55in 0.6in;border:1px solid #E3DDD2}
.toolbar{max-width:8in;margin:16px auto 0;display:flex;gap:12px;align-items:center;justify-content:space-between;font-size:14px}
.toolbar a{color:#1F5143}
.toolbar button{min-height:42px;padding:8px 20px;border:0;border-radius:999px;background:#1F5143;color:#fff;font:inherit;font-weight:700;cursor:pointer}
.g-label{font-size:11px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:#1F5143;margin:0}
h1{font-family:'Newsreader',Georgia,serif;font-weight:600;font-size:25px;line-height:1.15;margin:4px 0 2px;color:#163B30}
.g-ref{margin:0 0 10px;color:#5E6661;font-size:13.5px}
h2{font-family:'Plus Jakarta Sans',sans-serif;font-size:11.5px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:#B8613F;margin:9px 0 4px}
.g-key{background:#E7EFEA;border-left:3px solid #1F5143;padding:7px 12px 6px;margin:0 0 8px}
.g-key p{margin:0;font-family:'Newsreader',Georgia,serif;font-style:italic;font-size:16px;line-height:1.4;color:#163B30}
.g-key .g-kref{font-family:'Plus Jakarta Sans',sans-serif;font-style:normal;font-size:12px;font-weight:600;color:#1F5143;margin-top:2px}
.g-passage{columns:2;column-gap:22px;font-family:'Newsreader',Georgia,serif;font-size:11.6px;line-height:1.32;text-align:left}
.g-passage p{margin:0 0 2px;break-inside:avoid}
.g-passage .ch{font-family:'Plus Jakarta Sans',sans-serif;font-size:10.5px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:#1F5143;margin:4px 0 2px}
sup{font-size:8.5px;font-weight:700;color:#B8613F;padding-right:3px;font-family:'Plus Jakarta Sans',sans-serif;font-style:normal}
ol,ul{margin:0;padding-left:20px}
li{margin:0 0 3px}
.g-two{display:grid;grid-template-columns:1fr 1fr;gap:0 24px}
.g-practices{list-style:none;padding-left:0}
.g-practices li{padding-left:16px;position:relative}
.g-practices li::before{content:"";position:absolute;left:0;top:.42em;width:8px;height:8px;border:1.5px solid #1F5143;border-radius:50%}
.g-small{font-size:13.5px}
.g-prayer{font-family:'Newsreader',Georgia,serif;font-style:italic;font-size:15px;margin:0}
.g-notes .line{border-bottom:1px solid #CFC8BA;height:12px}
.g-read{font-size:13px;margin:0}
.wh-guide{margin:0;padding-left:16px;font-size:10px;line-height:1.25;columns:2;column-gap:18px}
.wh-guide li{margin:0 0 2px;break-inside:avoid}
.g-foot{margin-top:2px;padding-top:2px;border-top:1px solid #E3DDD2;font-size:11.5px;color:#5E6661;display:flex;justify-content:space-between;gap:10px}
@media print{
  body{background:#fff;font-size:10.5pt}
  .guide{max-width:none;margin:0;padding:0;border:0}
  .toolbar{display:none!important}
  a{color:inherit;text-decoration:none}
}
@media (max-width:640px){
  .guide{margin:0;padding:22px 18px;border:0}
  .g-passage{columns:1}
  .g-two{grid-template-columns:1fr}
}
"""


def word_help_guide(s):
    block = word_help.guide_html(s, plain=False)
    if not block:
        return ""
    return "  <h2>Word help (Strong's Concordance)</h2>" + chr(10) + "  " + block + chr(10)


def render_guide(s):
    r = s["reflect"]
    kv = s["key_verse"]
    chapters = {v.get("chapter", 1) for v in s["verses"]}
    multi = len(chapters) > 1
    passage = []
    current = None
    for v in s["verses"]:
        ch = v.get("chapter", 1)
        if multi and ch != current:
            passage.append(f'      <p class="ch">Chapter {ch}</p>')
            current = ch
        num = f'{ch}:{int(v["n"])}' if multi else f'{int(v["n"])}'
        passage.append(f'      <p><sup>{num}</sup>{E(v["text"])}</p>')
    key = "\n".join(
        f'    <p><sup>{vnum(s, ch, n)}</sup>{E(text)}</p>' for ch, n, text in lookup(s, kv["verses"]))
    heart = "\n".join(f"      <li>{E(q)}</li>" for q in r["heart_questions"])
    group = "\n".join(f"      <li>{E(q)}</li>" for q in s["group_questions"])
    practices = "\n".join(f"      <li>{E(q)}</li>" for q in r["practices"])
    plan = read_ahead_plan(s)
    read = ""
    if plan:
        read = ('  <h2>Read ahead before the next study</h2>\n  <p class="g-read">'
                + " &middot; ".join(f'{E(d["label"])}: {E(d["ref"])}' for d in plan["days"]) + "</p>\n")
    notes = "\n".join('    <div class="line"></div>' for _ in range(3))
    title = f"Study Guide: {s['title']}"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E('Printable study guide for ' + s['passage'] + ' (KJV), with the key verse, passage, reflection questions, practices, and prayer.')}">
<meta name="robots" content="noindex">
<link rel="canonical" href="{BASE}/bible/{s['slug']}.html">
<link rel="alternate" type="application/rss+xml" title="Posted Weekly Bible Study" href="https://postedweekly.com/bible/feed.xml">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400..700;1,6..72,400..600&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap">
<style>{GUIDE_CSS}</style>
{GA}
</head>
<body class="guide-page">
<div class="toolbar">
  <a href="/bible/{s['slug']}.html">&larr; Back to the study</a>
  <button type="button" onclick="window.print()">Print</button>
</div>
<main class="guide">
  <p class="g-label">Posted Weekly Bible Study &middot; {E(label(s))} &middot; Study guide</p>
  <h1>{E(s['title'])}</h1>
  <p class="g-ref">{E(s['passage'])} &middot; King James Version &middot; {long_date(s['date'])}</p>
  <h2>Key verse{"s" if len(kv["verses"]) > 1 else ""}</h2>
  <div class="g-key">
{key}
    <p class="g-kref">{E(kv["ref"])} (KJV)</p>
  </div>
  <h2>The passage: {E(s['passage'])} (KJV)</h2>
  <div class="g-passage">
{chr(10).join(passage)}
  </div>
{word_help_guide(s)}
  <h2>Look at your heart</h2>
  <ol>
{heart}
  </ol>
  <div class="g-two">
    <div>
      <h2>Live it this week</h2>
      <ul class="g-practices">
{practices}
      </ul>
    </div>
    <div>
      <h2>For small groups</h2>
      <ol class="g-small">
{group}
      </ol>
    </div>
  </div>
  <h2>Memory verse</h2>
  <div class="g-key">
{key}
    <p class="g-kref">{E(kv["ref"])} (KJV)</p>
  </div>
  <h2>Prayer</h2>
  <p class="g-prayer">{E(s['prayer'])}</p>
{read}  <h2>Notes</h2>
  <div class="g-notes">
{notes}
  </div>
  <p class="g-foot"><span>postedweekly.com/bible</span><span>Scripture quotations are from the King James Version (public domain).</span></p>
</main>
</body>
</html>
"""


# ---------------- RSS feed ----------------

FEED_MAX_ITEMS = 50
FEED_PATH = os.path.join(HERE, "feed.xml")


def rfc822(d, hour, minute=0):
    """RFC 822 date for a YYYY-MM-DD date at a fixed Arizona time (-0700, no DST)."""
    dt = datetime.datetime.combine(datetime.date.fromisoformat(d), datetime.time(hour, minute))
    return dt.strftime("%a, %d %b %Y %H:%M:%S") + " -0700"


def X(text):
    return html.escape(str(text), quote=True)


def build_feed(studies):
    """Write bible/feed.xml (RSS 2.0) with one item per study page (not the printable guides)."""
    studies = [s for s in studies if os.path.exists(os.path.join(HERE, f"{s['slug']}.html"))]
    studies.sort(key=lambda s: (s["date"], int(s.get("study", s.get("week", 0)) or 0), s["slug"]), reverse=True)
    studies = studies[:FEED_MAX_ITEMS]
    newest = studies[0]["date"] if studies else datetime.date.today().isoformat()
    out = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:dc="http://purl.org/dc/elements/1.1/">',
        "  <channel>",
        "    <title>Posted Weekly Bible Study</title>",
        f"    <link>{BASE}/bible/</link>",
        "    <description>In-depth Bible studies from Posted Weekly in the King James Version, published twice a week on Sunday and Wednesday mornings as we work through the Bible from Genesis to Revelation.</description>",
        "    <language>en-us</language>",
        f"    <lastBuildDate>{rfc822(newest, 7)}</lastBuildDate>",
        f'    <atom:link href="{BASE}/bible/feed.xml" rel="self" type="application/rss+xml"/>',
    ]
    entries = []  # (sort date, sort hour, original order, item lines)
    for s in studies:
        url = f"{BASE}/bible/{s['slug']}.html"
        desc = s.get("deck") or s.get("description", "")
        cat = s.get("book") or s.get("series", "Bible study")
        entries.append((s["date"], 7, [
            "    <item>",
            f"      <title>{X(s['title'])}</title>",
            f"      <link>{X(url)}</link>",
            f'      <guid isPermaLink="true">{X(url)}</guid>',
            f"      <pubDate>{rfc822(s['date'], 7)}</pubDate>",
            f"      <description>{X(desc)}</description>",
            f"      <category>{X(cat)}</category>",
            "      <dc:creator>Posted Weekly</dc:creator>",
            "    </item>",
        ]))
    special = os.path.join(HERE, "special", "the-birth-of-christ.html")
    if os.path.exists(special):
        entries.append(("2026-12-25", 8, [
            "    <item>",
            "      <title>The Birth of Christ: What Scripture Says and Why We Celebrate on December 25</title>",
            f"      <link>{BASE}/bible/special/the-birth-of-christ.html</link>",
            f'      <guid isPermaLink="true">{BASE}/bible/special/the-birth-of-christ.html</guid>',
            "      <pubDate>Fri, 25 Dec 2026 08:00:00 -0700</pubDate>",
            "      <description>What Luke and Matthew say about the birth of Christ, the prophecies it fulfilled, why the incarnation matters, and why Christians celebrate it on December 25.</description>",
            "      <category>Special Articles</category>",
            "      <dc:creator>Posted Weekly</dc:creator>",
            "    </item>",
        ]))
    disc = sorted(discovery_studies(), key=lambda s: (s["date"], int(s["number"])), reverse=True)
    for s in disc:
        url = f"{BASE}/bible/discovery/{s['slug']}.html"
        entries.append((s["date"], 8, [
            "    <item>",
            f"      <title>{X(s['title'])}</title>",
            f"      <link>{X(url)}</link>",
            f'      <guid isPermaLink="true">{X(url)}</guid>',
            f"      <pubDate>{rfc822(s['date'], 8)}</pubDate>",
            f"      <description>{X(s.get('description') or s['title'])}</description>",
            "      <category>Discover the Bible</category>",
            "      <dc:creator>Posted Weekly</dc:creator>",
            "    </item>",
        ]))
    # Newest first across studies, Special Articles, and Discover the Bible.
    # sorted() is stable, so items published at the same time keep their earlier order.
    entries = sorted(enumerate(entries), key=lambda x: (x[1][0], x[1][1], -x[0]), reverse=True)
    for _, (_, _, lines) in entries:
        out += lines
    out += ["  </channel>", "</rss>", ""]
    with open(FEED_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print(f"built bible/feed.xml ({len(studies)} studies, {len(disc)} discovery)")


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
        with open(os.path.join(HERE, f"{slug}-guide.html"), "w", encoding="utf-8") as f:
            f.write(render_guide(by_slug[slug]))
        print(f"built bible/{slug}-guide.html")
    series, standalone = split(studies)
    latest = series[-1] if series else None
    index = {
        "series": SERIES_NAME,
        "cadence": "Twice weekly, Sunday and Wednesday mornings",
        "latest": latest["slug"] if latest else None,
        "next": latest["next"]["passage"] if latest else None,
        "studies": [{
            "slug": s["slug"], "book": s["book"], "study": int(s["study"]), "series": s["series"], "passage": s["passage"],
            "title": s["title"], "date": s["date"], "file": f"bible/{s['slug']}.html", "data": s["_data"],
            "next": s["next"]["passage"],
        } for s in series],
        "standalone": [{
            "slug": s["slug"], "series": s["series"], "passage": s["passage"],
            "title": s["title"], "date": s["date"], "file": f"bible/{s['slug']}.html", "data": s["_data"],
        } for s in standalone],
    }
    with open(INDEX_PATH, "w", encoding="utf-8") as f:
        json.dump(index, f, indent=2, ensure_ascii=False)
        f.write("\n")
    with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8") as f:
        f.write(render_index(plain))
    print(f"built bible/index.html; latest={index['latest']}")
    build_feed(plain)
    refresh_homepage()


def refresh_homepage():
    """Rebuild the homepage so it shows the newest Bible study (build_home.py at the site root)."""
    if SITE not in sys.path:
        sys.path.insert(0, SITE)
    try:
        import build_home
        build_home.refresh()
    except Exception as exc:
        print(f"homepage not rebuilt: {exc}")


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    if args == ["--all"]:
        build(sorted(glob.glob(os.path.join(HERE, "data", "*.json"))))
    else:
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
