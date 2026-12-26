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
from build_news import signup_box, SIGNUP_SCRIPT, SIGNUP_ENDPOINT  # noqa: E402

GA = ('<script async src="https://www.googletagmanager.com/gtag/js?id=G-X2KCDVCK8C"></script>'
      "<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}"
      "gtag('js',new Date());gtag('config','G-X2KCDVCK8C');</script>")

NAV = """<header class="top"><div class="wrap">
  <a class="logo" href="/">Posted Weekly</a>
  <nav aria-label="Primary">
    <a href="/news/">News</a>
    <a href="/bible/" aria-current="page">Bible</a>
    <a href="/">Articles</a>
  </nav>
</div></header>"""

FOOTER = """<footer><div class="wrap">
  <span class="brand">Posted Weekly</span>
  <span>&copy; 2026 Posted Weekly &middot; <a href="mailto:hello@postedweekly.com">hello@postedweekly.com</a> &middot; <a href="/plans.html">Work with us</a> &middot; <a href="/bible/feed.xml" type="application/rss+xml">RSS</a></span>
</div></footer>"""

SERIES_NAME = "Through the Bible"
SERIES_BLURB = ("An in-depth Bible study from Posted Weekly, published twice a week on Sunday and Wednesday "
                "mornings. Starting at Genesis 1, we work through every book of the Bible in order, from "
                "Genesis to Revelation, reading the full text in the King James Version and then working "
                "through it section by section, with cross-references, personal reflection questions, and a closing prayer.")

PAGE_CSS = """<style>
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
.bible-format-line{margin:10px 0 0;font-family:var(--sans);font-size:15px;font-weight:600;color:var(--green)}
.dbs-part{margin:38px 0 16px;padding:16px 22px 14px;background:var(--green);border-radius:14px;color:#fff}
.dbs-part-kicker{margin:0 0 2px;font-family:var(--sans);font-size:11.5px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:#F1D9CF}
.dbs-part-title{margin:0;font-family:var(--serif);font-weight:600;font-size:30px;line-height:1.15;color:#fff}
.dbs-part-sub{margin:4px 0 0;font-size:15.5px;color:#E7EFEA}
.dbs-connect-q{margin:0;padding:18px 24px 8px 46px;background:var(--card);border:1px solid var(--line);border-radius:14px}
.dbs-connect-q li{margin:0 0 10px;font-size:17.5px;line-height:1.55}
.dbs-connect-q li::marker{color:var(--terra);font-weight:700}
.dbs-since{margin:14px 0 0;padding:16px 22px 8px;background:var(--green-soft);border-left:4px solid var(--green);border-radius:0 12px 12px 0}
.dbs-since h3{margin:0 0 6px;font-family:var(--sans);font-size:13px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:var(--terra)}
.dbs-since p{margin:0 0 8px}
.dbs-welcome{font-family:var(--serif);font-style:italic;font-size:18.5px;color:var(--green-dark)}
.dbs-since-q{margin:0;padding-left:22px}
.dbs-since-q>li{margin:0 0 10px}
.dbs-prev-iwill{margin:6px 0 0;padding-left:20px}
.dbs-prev-iwill li{margin:0 0 4px;font-style:italic}
.dbs-step{display:flex;flex-direction:column;gap:2px;margin:34px 0 10px}
.dbs-step-label{font-family:var(--sans);font-size:12px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:var(--terra)}
.dbs-step-q{font-family:var(--serif);font-weight:600;font-size:26px;line-height:1.2;color:var(--green-dark)}
.dbs-prompt{color:#3C3F3C}
.dbs-discover details.bible-passage-full{margin:6px 0 26px}
.dbs-sub{font-family:var(--serif);font-weight:600;font-size:22px;margin:26px 0 10px}
.dbs-retell{margin:8px 0 10px;padding:14px 22px 6px;background:var(--card);border:1px solid var(--line);border-left:4px solid var(--terra);border-radius:0 12px 12px 0}
.dbs-retell-label{margin:0 0 6px;font-family:var(--sans);font-size:12.5px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:var(--green)}
.dbs-retell li{margin:0 0 6px;font-family:var(--serif);font-size:18.5px;line-height:1.55}
.dbs-sec-heading{font-family:var(--serif);font-weight:600;font-size:21px;margin:28px 0 10px;color:var(--green-dark)}
.dbs-multiply .share-row{margin:6px 0 22px}
.dbs-iwill{list-style:none;margin:0;padding:0}
.dbs-iwill li{margin:0 0 10px;padding:12px 16px;background:var(--card);border:1px solid var(--line);border-left:4px solid var(--green);border-radius:0 10px 10px 0;font-family:var(--serif);font-size:19px;line-height:1.5}
.dbs-write{margin:16px 0 6px;padding:14px 18px 10px;border:1px dashed var(--green);border-radius:12px}
.dbs-write-label{margin:0 0 6px;font-family:var(--sans);font-size:12.5px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:var(--green)}
.dbs-write-line{margin:0 0 8px;font-family:var(--serif);font-size:20px}
.dbs-blank{display:inline-block;width:min(70%,420px);border-bottom:1px solid var(--muted);height:1em;vertical-align:baseline}
.dbs-heart{margin:22px 0 6px}
.dbs-heart h4{margin:0 0 6px;font-family:var(--sans);font-size:13px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:var(--terra)}
.dbs-heart ol{margin:0;padding-left:24px}
.dbs-heart li{margin:0 0 10px;font-size:17px;line-height:1.6}
.dbs-heart li::marker{color:var(--terra);font-weight:700}
.bible-memory{margin-top:10px}
@media (max-width:720px){
  .dbs-part{padding:14px 18px 12px}
  .dbs-part-title{font-size:27px}
  .dbs-connect-q{padding:16px 16px 6px 38px}
  .dbs-since{padding:14px 16px 6px}
  .dbs-step-q{font-size:23px}
  .dbs-retell{padding:12px 16px 4px}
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


def teaching_sections(s):
    d = s["discover"]
    return list(d["walkthrough"]["sections"]) + list(d["about_god"]["sections"]) + list(d["about_people"]["sections"])


def word_count(s):
    """Teaching words: intro, the 'about God' and 'about people' sections (target 1,200-1,800)."""
    n = sum(len(p.split()) for p in s["intro"]["paragraphs"])
    n += sum(len(p.split()) for sec in teaching_sections(s) for p in sec["paragraphs"])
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


def verse_lines(s, refs, indent="      "):
    return "\n".join(
        f'{indent}<p class="bible-verse"><sup class="bible-vn">{vnum(s, ch, n)}</sup>{E(text)}</p>'
        for ch, n, text in lookup(s, refs))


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
        out.append(f'        <p class="bible-verse"><sup class="bible-vn">{num}</sup>{E(v["text"])}</p>')
    lines = "\n".join(out)
    return f"""  <details class="bible-passage bible-passage-full">
    <summary><span>Read the full passage ({E(s['passage'])}, KJV)</span><span class="bible-chevron" aria-hidden="true"></span></summary>
    <div class="bible-passage-text">
{lines}
    </div>
    <p class="bible-passage-note">Scripture quotations are from the King James Version, which is in the public domain in the United States.</p>
  </details>"""


FORMAT_LINE = "Use this study alone or with a group: Connect, Discover, Multiply."

CONNECT_DEFAULT = [
    "What are you thankful for?",
    "What is a stress or need in your life?",
    "What is a stress or need in your community?",
    "How can this group help? If you are studying alone, who could you ask for help or pray with?",
]


def step_heading(step, question, sid):
    return (f'    <h3 class="dbs-step" id="{sid}"><span class="dbs-step-label">{E(step)}</span>'
            f'<span class="dbs-step-q">{E(question)}</span></h3>')


def part_banner(name, sub, pid):
    return f"""  <div class="dbs-part" id="{pid}">
    <p class="dbs-part-kicker">Discovery Bible Study</p>
    <h2 class="dbs-part-title">{E(name)}</h2>
    <p class="dbs-part-sub">{E(sub)}</p>
  </div>"""


def previous_study(s, studies):
    series, standalone = split(studies)
    ordered = standalone if is_standalone(s) else series
    slugs = [x["slug"] for x in ordered]
    pos = slugs.index(s["slug"])
    return ordered[pos - 1] if pos > 0 else None


def connect_block(s, studies):
    c = s.get("connect") or {}
    qs = c.get("questions") or CONNECT_DEFAULT
    items = "\n".join(f"      <li>{E(q)}</li>" for q in qs)
    prev = previous_study(s, studies)
    if prev and (prev.get("multiply") or {}).get("i_will"):
        prev_label = f"Week {int(prev['week'])}" if is_standalone(prev) else f"{prev['book']}, Study {int(prev['study'])}"
        iw = "\n".join(f"        <li>{E(x)}</li>" for x in prev["multiply"]["i_will"])
        since = f"""    <div class="dbs-since">
      <h3>Since the last study</h3>
      <p>Look back at <a href="/bible/{prev['slug']}.html">{E(prev_label)}, {E(prev['passage'])}</a>.</p>
      <ul class="dbs-since-q">
        <li>How did you do with your "I will" statement from last time? The examples from that study were:
          <ul class="dbs-prev-iwill">
{iw}
          </ul>
        </li>
        <li>Who did you share last study's passage, {E(prev['passage'])}, with? How did it go?</li>
      </ul>
    </div>"""
    else:
        welcome = c.get("welcome") or "Welcome to this study. Come as you are, and ask God to speak to you through his Word."
        since = f"""    <div class="dbs-since">
      <p class="dbs-welcome">{E(welcome)}</p>
    </div>"""
    return f"""{part_banner("Connect", "Begin by sharing with God, and with one another if you are in a group.", "connect")}
  <section class="dbs-connect" aria-labelledby="connect">
    <ol class="dbs-connect-q">
{items}
    </ol>
{since}
  </section>"""


def render_sections(s, sections):
    out = []
    for sec in sections:
        out.append(f'    <h4 class="dbs-sec-heading">{E(sec["heading"])}</h4>')
        out.append(section_verses(s, sec))
        out.append(paras(sec["paragraphs"], "    "))
    return "\n".join(out)


def discover_block(s):
    d = s.get("discover")
    if not d:
        raise SystemExit(f"{s['slug']}: missing discover")
    retell = d["retell"]
    model = "\n".join(f"        <li>{E(x)}</li>" for x in retell["model"])
    if not 3 <= len(retell["model"]) <= 5:
        raise SystemExit(f"{s['slug']}: discover.retell.model must have 3 to 5 sentences")
    if not (d.get("walkthrough") or {}).get("sections"):
        raise SystemExit(f"{s['slug']}: missing discover.walkthrough.sections")
    for part in ("walkthrough", "about_god", "about_people"):
        for sec in d[part]["sections"]:
            if not 1 <= len(sec.get("verses") or []) <= 4:
                raise SystemExit(f"{s['slug']}: section '{sec['heading']}' must quote 1 to 4 verses")
    passage = scripture_block(s).replace("  <details", "    <details", 1)
    passage = "\n".join(("  " + line if line.strip() else line) for line in passage.split("\n"))
    return f"""{part_banner("Discover", "Read, retell, and ask what the passage says about God and about people.", "discover")}
  <div class="bible-body dbs-discover">
{step_heading("Read", "Read the passage out loud", "discover-read")}
    <p class="dbs-prompt">{E(d["read_prompt"])}</p>
{passage}
    <h3 class="dbs-sub">{E(s['intro']['heading'])}</h3>
{paras(s['intro']['paragraphs'])}
{step_heading("Retell", "Retell it in your own words", "discover-retell")}
    <p class="dbs-prompt">{E(retell["prompt"])}</p>
    <div class="dbs-retell">
      <p class="dbs-retell-label">A brief retelling</p>
      <ol>
{model}
      </ol>
    </div>
    <h3 class="dbs-step" id="discover-walk"><span class="dbs-step-label">Discover</span><span class="dbs-step-q">{E(d["walkthrough"].get("heading") or "Walk through the passage")}</span></h3>
    <p class="dbs-prompt">{E(d["walkthrough"]["prompt"])}</p>
{render_sections(s, d["walkthrough"]["sections"])}
{step_heading("Discover", "What does this passage say about God?", "discover-god")}
    <p class="dbs-prompt">{E(d["about_god"]["prompt"])}</p>
{render_sections(s, d["about_god"]["sections"])}
{step_heading("Discover", "What does this passage say about people?", "discover-people")}
    <p class="dbs-prompt">{E(d["about_people"]["prompt"])}</p>
{render_sections(s, d["about_people"]["sections"])}
  </div>"""


def memory_block(s):
    kv = s["key_verse"]
    encourage = (s.get("multiply") or {}).get("memory_encouragement") or "Try to memorize this verse this week."
    return f"""    <div class="bible-memory" aria-labelledby="memory-title">
      <h3 id="memory-title">Memory verse</h3>
      <blockquote class="bible-memory-text">
{verse_lines(s, kv["verses"], "        ")}
      </blockquote>
      <p class="bible-memory-ref">{E(kv["ref"])} (KJV)</p>
      <p class="bible-memory-note">{E(encourage)}</p>
    </div>"""


def multiply_block(s, share_html):
    m = s.get("multiply")
    if not m:
        raise SystemExit(f"{s['slug']}: missing multiply")
    iw = m.get("i_will") or []
    hq = m.get("heart_questions") or []
    if len(iw) != 3:
        raise SystemExit(f"{s['slug']}: multiply.i_will must have 3 statements")
    if not 4 <= len(hq) <= 5:
        raise SystemExit(f"{s['slug']}: multiply.heart_questions must have 4 or 5 questions")
    iws = "\n".join(f"      <li>{E(x)}</li>" for x in iw)
    hqs = "\n".join(f"        <li>{E(q)}</li>" for q in hq)
    share_html = "\n".join("    " + line for line in share_html.split("\n"))
    return f"""{part_banner("Multiply", "Obey what God has shown you, and share it with someone this week.", "multiply")}
  <section class="dbs-multiply" aria-labelledby="multiply">
{step_heading("Obey", "What must you do to obey this passage?", "multiply-obey")}
    <p>{E(m["obey_intro"])}</p>
    <ul class="dbs-iwill">
{iws}
    </ul>
    <div class="dbs-write">
      <p class="dbs-write-label">My "I will" statement</p>
      <p class="dbs-write-line">I will <span class="dbs-blank" aria-hidden="true"></span></p>
    </div>
    <div class="dbs-heart">
      <h4 id="heart-title">Look at your heart</h4>
      <p class="dbs-prompt">{E(m["heart_prompt"])}</p>
      <ol class="bible-heart" aria-labelledby="heart-title">
{hqs}
      </ol>
    </div>
{step_heading("Share", "Who can you share this passage with?", "multiply-share")}
    <p>{E(m["share_prompt"])}</p>
{share_html}
{memory_block(s)}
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
    xrefs = "\n".join(
        f'      <li><span class="bible-xref-ref">{E(x["ref"])}</span> <q>{E(x["text"])}</q></li>'
        for x in s["cross_references"])

    series, standalone = split(studies)
    ordered = standalone if is_standalone(s) else series
    pos = [x["slug"] for x in ordered].index(s["slug"])
    prev_s = ordered[pos - 1] if pos > 0 else None
    nav_links = []
    if prev_s:
        prev_label = f"Week {int(prev_s['week'])}" if is_standalone(prev_s) else f"{prev_s['book']}, Study {int(prev_s['study'])}"
        nav_links.append(f'    <p class="bible-prev"><a href="/bible/{prev_s["slug"]}.html">&larr; Previous: {E(prev_label)}, {E(prev_s["passage"])}</a></p>')
    next_word = "Next week" if is_standalone(s) else "Next"
    nav_links.append('    <p class="bible-prev"><a href="/bible/">All Bible studies</a></p>')

    cover = ""
    if s.get("cover"):
        c = s["cover"]
        cover = (f'  <figure class="bible-cover"><img src="{E(c["src"])}" alt="{E(c["alt"])}" width="1200" height="750" fetchpriority="high">'
                 + (f'<figcaption>{E(c["credit"])}</figcaption>' if c.get("credit") else "") + "</figure>\n")

    page = f"""{head(s["seo_title"], s["description"], canon, ld, "article")}
<body class="bible-page bible-study-page">
<a class="skip" href="#main">Skip to content</a>
{NAV}
<main id="main">
<article class="bible-study">
  <p class="bible-back"><a href="/bible/">&larr; Back to Bible studies</a></p>
  <header class="bible-study-head">
    <p class="bible-label"><span class="beat beat-bible">{label(s)}</span><time datetime="{s['date']}">{long_date(s['date'])}</time><span class="dot" aria-hidden="true">&middot;</span><span>{minutes} min read</span></p>
    <h1>{E(s['title'])}</h1>
    <p class="bible-format-line">{FORMAT_LINE}</p>
    <p class="bible-deck">{E(s['deck'])}</p>
  </header>
{cover}{key_verse_block(s)}
{share_row(canon, s['title'], "bible", s['slug'], "top", label="Share this study")}
{connect_block(s, studies)}
{discover_block(s)}
  <section class="bible-xrefs" aria-labelledby="xref-title">
    <h2 id="xref-title">Cross-references</h2>
    <ul>
{xrefs}
    </ul>
  </section>
{multiply_block(s, share_row(canon, s['title'], "bible", s['slug'], "bottom", label="Share this passage"))}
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
{question_box(s['slug'], "bible-study")}
{share_row(canon, s['title'], "bible", s['slug'], "bottom", label="Share this study")}
  <nav class="bible-study-nav" aria-label="Bible study navigation">
{chr(10).join(nav_links)}
  </nav>
{signup_box(compact=True, default="bible", uid="bible-study")}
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


def render_index(studies):
    canon = f"{BASE}/bible/"
    series, standalone = split(studies)
    newest = series[-1] if series else standalone[0]
    past = list(reversed(series[:-1])) if series else []
    title = "Through the Bible: KJV Bible Study from Genesis to Revelation | Posted Weekly"
    desc = "Twice-weekly in-depth Bible studies from Posted Weekly, working through every book of the Bible from Genesis to Revelation in the King James Version."
    assert len(desc) <= 160
    ld = {
        "@context": "https://schema.org", "@type": "CollectionPage",
        "name": "Posted Weekly Bible Study", "description": desc, "url": canon,
        "isPartOf": {"@type": "WebSite", "name": "Posted Weekly", "url": BASE + "/"},
        "hasPart": [{"@type": "Article", "headline": s["title"], "url": f"{BASE}/bible/{s['slug']}.html"} for s in list(reversed(series)) + standalone],
    }
    if past:
        past_html = "\n".join(card(s) for s in past)
    else:
        past_html = '      <p class="bible-empty">This is the first study in the series. Earlier studies will be listed here as new ones are published on Sunday and Wednesday mornings.</p>'
    standalone_html = ""
    if standalone:
        standalone_html = f"""
  <section class="bible-feed bible-standalone" aria-labelledby="standalone-title">
    <div class="bible-feed-head">
      <h2 id="standalone-title">Standalone studies</h2>
    </div>
    <div class="bible-list">
{chr(10).join(card(s) for s in standalone)}
    </div>
  </section>
"""
    nxt = newest["next"]
    page = f"""{head(title, desc, canon, ld, "website")}
<body class="bible-page">
<a class="skip" href="#main">Skip to content</a>
{NAV}
<main id="main">
<div class="wrap">
  <div class="bible-mast">
    <p class="eyebrow">Bible study &middot; Sunday and Wednesday &middot; King James Version</p>
    <h1 class="bible-name">Bible</h1>
    <div class="bible-series">
      <p class="bible-series-label">Current series</p>
      <h2 class="bible-series-name">{E(SERIES_NAME)}</h2>
      <p class="bible-series-blurb">{E(SERIES_BLURB)}</p>
    </div>
  </div>

  <section class="bible-feed" aria-labelledby="latest-title">
    <div class="bible-feed-head">
      <h2 id="latest-title">Latest study</h2>
    </div>
{card(newest, featured=True)}
    <p class="bible-upcoming">Next: {E(nxt['passage'])}. {E(nxt['note'])}</p>
  </section>

  <section class="bible-feed bible-past" aria-labelledby="past-title">
    <div class="bible-feed-head">
      <h2 id="past-title">Earlier studies</h2>
    </div>
    <div class="bible-list">
{past_html}
    </div>
  </section>
{standalone_html}{question_box("bible-index", "bible")}
{signup_box(default="bible", uid="bible")}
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
@page{size:letter;margin:0.38in}
*{box-sizing:border-box}
body{margin:0;background:#F3EFE7;color:#1E2320;font-family:'Plus Jakarta Sans',-apple-system,'Segoe UI',Helvetica,Arial,sans-serif;font-size:15px;line-height:1.45}
.guide{max-width:8in;margin:24px auto;background:#fff;padding:0.55in 0.6in;border:1px solid #E3DDD2}
.toolbar{max-width:8in;margin:16px auto 0;display:flex;gap:12px;align-items:center;justify-content:space-between;font-size:14px}
.toolbar a{color:#1F5143}
.toolbar button{min-height:42px;padding:8px 20px;border:0;border-radius:999px;background:#1F5143;color:#fff;font:inherit;font-weight:700;cursor:pointer}
.g-label{font-size:11px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:#1F5143;margin:0}
h1{font-family:'Newsreader',Georgia,serif;font-weight:600;font-size:25px;line-height:1.15;margin:4px 0 2px;color:#163B30}
.g-ref{margin:0 0 10px;color:#5E6661;font-size:13.5px}
h2{font-family:'Plus Jakarta Sans',sans-serif;font-size:11px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:#B8613F;margin:7px 0 3px}
.g-key{background:#E7EFEA;border-left:3px solid #1F5143;padding:7px 12px 6px;margin:0 0 8px}
.g-key p{margin:0;font-family:'Newsreader',Georgia,serif;font-style:italic;font-size:16px;line-height:1.4;color:#163B30}
.g-key .g-kref{font-family:'Plus Jakarta Sans',sans-serif;font-style:normal;font-size:12px;font-weight:600;color:#1F5143;margin-top:2px}
.g-passage{columns:2;column-gap:22px;font-family:'Newsreader',Georgia,serif;font-size:9.8px;line-height:1.24;text-align:left}
.g-passage p{margin:0 0 2px;break-inside:avoid}
.g-passage .ch{font-family:'Plus Jakarta Sans',sans-serif;font-size:10.5px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:#1F5143;margin:4px 0 2px}
sup{font-size:8.5px;font-weight:700;color:#B8613F;padding-right:3px;font-family:'Plus Jakarta Sans',sans-serif;font-style:normal}
ol,ul{margin:0;padding-left:20px}
li{margin:0 0 2px}
.g-two{display:grid;grid-template-columns:1fr 1fr;gap:0 24px}
.guide{font-size:14px;line-height:1.38}
.g-practices{list-style:none;padding-left:0}
.g-practices li{padding-left:16px;position:relative}
.g-practices li::before{content:"";position:absolute;left:0;top:.42em;width:8px;height:8px;border:1.5px solid #1F5143;border-radius:50%}
.g-small{font-size:12.5px}
.g-prayer{font-family:'Newsreader',Georgia,serif;font-style:italic;font-size:15px;margin:0}
.g-notes .line{border-bottom:1px solid #CFC8BA;height:18px}
.g-read{font-size:13px;margin:0}
.g-foot{margin-top:12px;padding-top:6px;border-top:1px solid #E3DDD2;font-size:11.5px;color:#5E6661;display:flex;justify-content:space-between;gap:10px}
.g-box{border:1.5px solid #1F5143;border-radius:8px;padding:2px 10px 5px;margin:5px 0}
.g-box-title{font-family:'Newsreader',Georgia,serif;font-size:17px;letter-spacing:.04em;color:#163B30;text-transform:none;margin:4px 0 2px}
.g-iwill-line{display:flex;align-items:flex-end;gap:6px;margin:4px 0 0;font-family:'Newsreader',Georgia,serif;font-size:14px}
.g-iwill-line .line{flex:1;border-bottom:1px solid #CFC8BA;height:18px}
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


def render_guide(s):
    """Printable guide in the Connect / Discover / Multiply bookmark layout."""
    kv = s["key_verse"]
    c = s.get("connect") or {}
    d = s["discover"]
    m = s["multiply"]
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
    connect = "\n".join(f"      <li>{E(q)}</li>" for q in (c.get("questions") or CONNECT_DEFAULT))
    retell = "\n".join('      <div class="line"></div>' for _ in range(2))
    walk = "\n".join(f"      <li>{E(sec['heading'])}</li>" for sec in d["walkthrough"]["sections"])
    heart = "\n".join(f"      <li>{E(q)}</li>" for q in m["heart_questions"])
    iwill = "\n".join(f"      <li>{E(x)}</li>" for x in m["i_will"])
    blanks = "\n".join('      <p class="g-iwill-line">I will <span class="line"></span></p>' for _ in range(2))
    plan = read_ahead_plan(s)
    read = ""
    if plan:
        read = ('  <h2>Read ahead before the next study</h2>\n  <p class="g-read">'
                + " &middot; ".join(f'{E(x["label"])}: {E(x["ref"])}' for x in plan["days"]) + "</p>\n")
    notes = "\n".join('    <div class="line"></div>' for _ in range(2))
    title = f"Study Guide: {s['title']}"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E('Printable study guide for ' + s['passage'] + ' (KJV) in the Connect, Discover, Multiply format, with the key verse, passage, questions, I will statements, and prayer.')}">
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
  <p class="g-ref">{E(s['passage'])} &middot; King James Version &middot; {long_date(s['date'])} &middot; {FORMAT_LINE}</p>
  <h2>Key verse{"s" if len(kv["verses"]) > 1 else ""}</h2>
  <div class="g-key">
{key}
    <p class="g-kref">{E(kv["ref"])} (KJV)</p>
  </div>
  <div class="g-box">
    <h2 class="g-box-title">Connect</h2>
    <ol>
{connect}
    </ol>
  </div>
  <div class="g-box">
    <h2 class="g-box-title">Discover</h2>
    <h2>Read the passage out loud ({E(s['passage'])}, KJV)</h2>
    <div class="g-passage">
{chr(10).join(passage)}
    </div>
    <div class="g-two">
      <div>
        <h2>Retell it in your own words</h2>
        <div class="g-notes">
{retell}
        </div>
      </div>
      <div>
        <h2>Walk through the passage</h2>
        <ol class="g-small">
{walk}
        </ol>
      </div>
    </div>
    <div class="g-two">
      <div>
        <h2>What does this passage say about God?</h2>
        <div class="g-notes"><div class="line"></div><div class="line"></div></div>
      </div>
      <div>
        <h2>What does this passage say about people?</h2>
        <div class="g-notes"><div class="line"></div><div class="line"></div></div>
      </div>
    </div>
  </div>
  <div class="g-box">
    <h2 class="g-box-title">Multiply</h2>
    <h2>What must you do to obey this passage? Use "I will" statements</h2>
    <ul class="g-practices">
{iwill}
    </ul>
{blanks}
    <h2>Look at your heart</h2>
    <ol class="g-small">
{heart}
    </ol>
    <div class="g-two">
      <div>
        <h2>Who can you share this passage with?</h2>
        <p class="g-iwill-line"><span class="line"></span></p>
      </div>
      <div>
        <h2>Memory verse</h2>
        <div class="g-key">
{key}
          <p class="g-kref">{E(kv["ref"])} (KJV)</p>
        </div>
      </div>
    </div>
  </div>
  <h2>Prayer</h2>
  <p class="g-prayer">{E(s['prayer'])}</p>
{read}  <p class="g-foot"><span>postedweekly.com/bible</span><span>Scripture quotations are from the King James Version (public domain).</span></p>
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
    for s in studies:
        url = f"{BASE}/bible/{s['slug']}.html"
        desc = s.get("deck") or s.get("description", "")
        cat = s.get("book") or s.get("series", "Bible study")
        out += [
            "    <item>",
            f"      <title>{X(s['title'])}</title>",
            f"      <link>{X(url)}</link>",
            f'      <guid isPermaLink="true">{X(url)}</guid>',
            f"      <pubDate>{rfc822(s['date'], 7)}</pubDate>",
            f"      <description>{X(desc)}</description>",
            f"      <category>{X(cat)}</category>",
            "      <dc:creator>Posted Weekly</dc:creator>",
            "    </item>",
        ]
    out += ["  </channel>", "</rss>", ""]
    with open(FEED_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print(f"built bible/feed.xml ({len(studies)} items)")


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
    with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8") as f:
        f.write(render_index(plain))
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
    print(f"built bible/index.html; latest={index['latest']}")
    build_feed(plain)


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
