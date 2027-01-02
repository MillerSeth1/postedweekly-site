#!/usr/bin/env python3
"""Build the Posted Weekly News edition pages and full original news articles.

Usage: python3 news/build_news.py news/data/2026-12-23.json

Edition data format (news/data/<date>.json):
  date      "YYYY-MM-DD"
  articles  full original Posted Weekly articles:
            slug, beat, headline, deck, summary, date, sections [{heading, paragraphs[]}],
            sources [{name, title, url}]
            optional embeds [{url, credit, caption}] for X posts
  briefs    compact Daily U.S. Brief items: beat, title, summary, date, source, url
            Optional full article for a brief item (required for every brief from
            the Dec 24, 2026 edition on): slug, headline (defaults to title), deck,
            sections [{heading, paragraphs[]}], sources [{name, title, url}].
            When a brief has a slug and sections, its headline and a
            "Read the full story" link on the edition pages go to
            /news/<slug>.html instead of the outside source, and the builder
            writes that article page. Outside sources then appear only in the
            article's Sources box.

Writes news/<slug>.html for every article, news/<date>.html for the edition, and
(if the date is the newest in news/editions.json) rewrites news/index.html with
the same edition. Then updates news/editions.json.
It also rewrites news/feed.xml (RSS 2.0, one item per article page, newest first,
max 50), so the feed needs no manual step.

Older editions that use "underreported" / "major" arrays are still rendered in
the original layout.
"""
import html, json, os, re, sys, datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from share import share_row, share_script  # noqa: E402
from follow_cta import add_follow  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
BASE = "https://postedweekly.com"
BEATS = [
    ("national", "National"),
    ("economy", "Economy"),
    ("defense-aviation", "Defense &amp; Aviation"),
    ("science-tech", "Science &amp; Tech"),
    ("arizona-southwest", "Arizona &amp; Southwest"),
]
BEAT_NAMES = dict(BEATS)
E = html.escape


_LINK_RE = re.compile(r"\[([^\]\n]+?)\]\(((?:https://postedweekly\.com)?/[^\s)]+)\)")


def inline(text):
    """Escape text, turning internal Markdown links [label](/path) into <a> tags."""
    out, pos = [], 0
    for m in _LINK_RE.finditer(text):
        out.append(E(text[pos:m.start()]))
        href = m.group(2)
        if href.startswith("https://postedweekly.com"):
            href = href[len("https://postedweekly.com"):]
        out.append(f'<a href="{E(href)}">{E(m.group(1))}</a>')
        pos = m.end()
    out.append(E(text[pos:]))
    return "".join(out)

GA = ('<script async src="https://www.googletagmanager.com/gtag/js?id=G-X2KCDVCK8C"></script>'
      "<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}"
      "gtag('js',new Date());gtag('config','G-X2KCDVCK8C');</script>")

NAV = """<header class="top"><div class="wrap">
  <a class="logo" href="/">Posted Weekly</a>
  <nav aria-label="Primary">
    <a href="/news/" aria-current="page">News</a>
    <a href="/bible/">Bible</a>
    <a href="/articles/">Articles</a>
  </nav>
</div></header>"""

FOOTER = """<footer><div class="wrap">
  <span class="brand">Posted Weekly</span>
  <span>&copy; 2026 Posted Weekly &middot; <a href="mailto:hello@postedweekly.com">hello@postedweekly.com</a> &middot; <a href="/news/feed.xml" type="application/rss+xml">RSS</a> &middot; <a href="/about/">About</a></span>
</div></footer>"""

SCRIPT = """<script>
(function(){
  var bar=document.querySelector(".news-filters"); if(!bar) return;
  bar.hidden=false;
  var btns=[].slice.call(bar.querySelectorAll(".filter"));
  var items=[].slice.call(document.querySelectorAll("[data-beat]"));
  var empty=document.getElementById("news-empty");
  var count=document.getElementById("news-count");
  var groups=[].slice.call(document.querySelectorAll("[data-group]"));
  var valid=["all","national","economy","defense-aviation","science-tech","arizona-southwest"];
  function apply(b){
    if(valid.indexOf(b)<0) b="all";
    var shown=0;
    items.forEach(function(el){ var show=b==="all"||el.getAttribute("data-beat")===b; el.hidden=!show; if(show) shown++; });
    groups.forEach(function(g){
      var any=[].slice.call(g.querySelectorAll("[data-beat]")).some(function(el){ return !el.hidden; });
      g.hidden=!any;
    });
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


# ---------------- Morning brief email sign-up ----------------
# FormSubmit free AJAX endpoint. The random form id (not a secret) keeps the
# inbox address out of the page source. Activated for postedweekly.com on Dec 24, 2026.
SIGNUP_ENDPOINT = "https://formsubmit.co/ajax/74b4c137e1f6a2fa906029097512ca05"


def signup_box(compact=False, uid="brief", default="news"):
    """Email sign-up box with two list checkboxes.

    default="news"  -> "Morning news brief (daily)" pre-checked (news pages)
    default="bible" -> "Bible study (Sundays & Wednesdays)" pre-checked (Bible pages)
    The checked choices are sent to FormSubmit as one field, e.g. "lists: news,bible".
    """
    cls = "brief-signup brief-signup-compact" if compact else "brief-signup"
    tid = f"{uid}-signup-title"
    eid = f"{uid}-signup-email"
    sid = f"{uid}-signup-status"
    news_checked = " checked" if default == "news" else ""
    bible_checked = " checked" if default == "bible" else ""
    if default == "bible":
        eyebrow = "Bible study"
        heading = "Get each Bible study by email"
        line = "New studies in our Through the Bible series arrive Sunday and Wednesday mornings, in the King James Version. You can also get the daily morning news brief. Free to unsubscribe anytime."
    else:
        eyebrow = "Email updates"
        heading = "Get Posted Weekly by email"
        line = "Every morning at 8 AM, our top original U.S. stories and a five-item brief, plus our Bible study on Sunday and Wednesday mornings if you choose it. No celebrity gossip, no clickbait, free to unsubscribe anytime."
    return f"""  <section class="{cls}" aria-labelledby="{tid}">
    <div class="brief-signup-copy">
      <p class="eyebrow">{eyebrow}</p>
      <h2 id="{tid}">{heading}</h2>
      <p class="brief-signup-line">{line}</p>
    </div>
    <form class="brief-signup-form" action="{SIGNUP_ENDPOINT}" method="post" novalidate>
      <label class="brief-signup-label" for="{eid}">Email address</label>
      <div class="brief-signup-row">
        <input class="brief-signup-input" type="email" id="{eid}" name="email" placeholder="you@example.com" autocomplete="email" inputmode="email" required aria-describedby="{sid}">
        <button class="brief-signup-btn" type="submit">Subscribe</button>
      </div>
      <fieldset class="brief-signup-lists">
        <legend>Send me:</legend>
        <label class="brief-signup-check"><input type="checkbox" name="list_news" value="news"{news_checked}> <span>Morning news brief (daily)</span></label>
        <label class="brief-signup-check"><input type="checkbox" name="list_bible" value="bible"{bible_checked}> <span>Bible study (Sundays &amp; Wednesdays)</span></label>
      </fieldset>
      <input type="hidden" name="lists" value="{default}">
      <div class="brief-signup-hp" aria-hidden="true"><label>Leave this field empty <input type="text" name="_honey" tabindex="-1" autocomplete="off"></label></div>
      <p class="brief-signup-status" id="{sid}" role="status" aria-live="polite"></p>
      <noscript><p class="brief-signup-status">Please turn on JavaScript to subscribe, or email <a href="mailto:hello@postedweekly.com">hello@postedweekly.com</a>.</p></noscript>
    </form>
  </section>"""


def signup_bar(uid="bar", default="news"):
    """Slim single-row sign-up bar for landing pages, placed under the page title and intro.

    Same form fields and submit script as signup_box(): the FormSubmit endpoint,
    the list_news / list_bible checkboxes, the hidden "lists" field, the honeypot,
    the at-least-one check and the inline confirmation.
    default="news" pre-checks News; default="bible" pre-checks Bible.
    """
    tid = f"{uid}-signup-title"
    eid = f"{uid}-signup-email"
    sid = f"{uid}-signup-status"
    news_checked = " checked" if default == "news" else ""
    bible_checked = " checked" if default == "bible" else ""
    return f"""  <section class="signup-bar" aria-labelledby="{tid}">
    <form class="brief-signup-form signup-bar-form" action="{SIGNUP_ENDPOINT}" method="post" novalidate>
      <div class="signup-bar-row">
        <p class="signup-bar-line" id="{tid}">Get Posted Weekly free by email</p>
        <label class="signup-bar-label" for="{eid}">Email address</label>
        <input class="brief-signup-input signup-bar-input" type="email" id="{eid}" name="email" placeholder="you@example.com" autocomplete="email" inputmode="email" required aria-describedby="{sid}">
        <button class="brief-signup-btn signup-bar-btn" type="submit">Subscribe</button>
      </div>
      <fieldset class="signup-bar-lists">
        <legend>Send me:</legend>
        <label class="brief-signup-check"><input type="checkbox" name="list_news" value="news"{news_checked}> <span>News</span></label>
        <label class="brief-signup-check"><input type="checkbox" name="list_bible" value="bible"{bible_checked}> <span>Bible</span></label>
      </fieldset>
      <input type="hidden" name="lists" value="{default}">
      <div class="brief-signup-hp" aria-hidden="true"><label>Leave this field empty <input type="text" name="_honey" tabindex="-1" autocomplete="off"></label></div>
      <p class="brief-signup-status" id="{sid}" role="status" aria-live="polite"></p>
      <noscript><p class="brief-signup-status">Please turn on JavaScript to subscribe, or email <a href="mailto:hello@postedweekly.com">hello@postedweekly.com</a>.</p></noscript>
    </form>
  </section>"""


SIGNUP_SCRIPT = """<script>
(function(){
  var ENDPOINT="https://formsubmit.co/ajax/74b4c137e1f6a2fa906029097512ca05";
  var forms=[].slice.call(document.querySelectorAll(".brief-signup-form"));
  var EMAIL_RE=/^[^\\s@]+@[^\\s@]+\\.[^\\s@]{2,}$/;
  function okMessage(lists){
    var news=lists.indexOf("news")>=0, bible=lists.indexOf("bible")>=0;
    if(news && bible) return "You\u2019re in\u2014watch for tomorrow\u2019s morning news brief and the next Bible study on Sunday or Wednesday.";
    if(bible) return "You\u2019re in\u2014watch for the next Bible study on Sunday or Wednesday morning.";
    return "You\u2019re in\u2014watch for tomorrow\u2019s morning news brief.";
  }
  forms.forEach(function(form){
    var input=form.querySelector(".brief-signup-input");
    var btn=form.querySelector(".brief-signup-btn");
    var status=form.querySelector(".brief-signup-status");
    var honey=form.querySelector('input[name="_honey"]');
    var newsBox=form.querySelector('input[name="list_news"]');
    var bibleBox=form.querySelector('input[name="list_bible"]');
    var listsField=form.querySelector('input[name="lists"]');
    function setStatus(msg, kind){ status.textContent=msg; status.className="brief-signup-status"+(kind?" is-"+kind:""); }
    function chosen(){ var l=[]; if(newsBox && newsBox.checked) l.push("news"); if(bibleBox && bibleBox.checked) l.push("bible"); return l; }
    input.addEventListener("input", function(){ input.removeAttribute("aria-invalid"); if(status.classList.contains("is-error")) setStatus(""); });
    [newsBox,bibleBox].forEach(function(b){ if(b) b.addEventListener("change", function(){ if(chosen().length && status.classList.contains("is-error")) setStatus(""); }); });
    form.addEventListener("submit", function(ev){
      ev.preventDefault();
      var email=(input.value||"").trim();
      if(!EMAIL_RE.test(email) || email.length>254){
        input.setAttribute("aria-invalid","true");
        setStatus("Please enter a valid email address.","error");
        input.focus();
        return;
      }
      var lists=chosen();
      if(!lists.length){
        setStatus("Please check at least one option: the morning news brief, the Bible study, or both.","error");
        if(newsBox) newsBox.focus();
        return;
      }
      var listsValue=lists.join(",");
      if(listsField) listsField.value=listsValue;
      var OK=okMessage(lists);
      if(honey && honey.value){ setStatus(OK,"ok"); form.classList.add("is-done"); return; }
      btn.disabled=true; input.disabled=true;
      var label=btn.textContent; btn.textContent="Subscribing\u2026";
      setStatus("");
      var ctrl=window.AbortController?new AbortController():null;
      var timer=ctrl?setTimeout(function(){ ctrl.abort(); },120000):null;
      fetch(ENDPOINT,{
        method:"POST",
        headers:{"Content-Type":"application/json","Accept":"application/json"},
        body:JSON.stringify({
          email:email,
          lists:listsValue,
          _subject:"New Posted Weekly signup ("+listsValue+"): "+email,
          _template:"table",
          _captcha:"false",
          _honey:honey?honey.value:"",
          source:"Posted Weekly email signup",
          page:location.href
        }),
        signal:ctrl?ctrl.signal:undefined
      }).then(function(r){
        return r.json().catch(function(){ return {}; }).then(function(j){
          if(r.ok && String(j.success)==="true") return true;
          throw new Error("submit failed "+r.status);
        });
      }).then(function(){
        form.classList.add("is-done");
        setStatus(OK,"ok");
        if(window.gtag) gtag("event","email_signup",{page_path:location.pathname,lists:listsValue});
      }).catch(function(){
        btn.disabled=false; input.disabled=false; btn.textContent=label;
        setStatus("Sorry, we couldn\u2019t save your email just now. Please try again in a minute.","error");
      }).then(function(){ if(timer) clearTimeout(timer); });
    });
  });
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


def read_time(a):
    words = sum(len(p.split()) for s in a["sections"] for p in s["paragraphs"])
    return f"{max(1, round(words / 230))} min read"


def head(title, desc, canon, ld, og_type="website"):
    return f"""<!doctype html>
<html lang="en">
<head>
{GA}
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{canon}">
<link rel="alternate" type="application/rss+xml" title="Posted Weekly News" href="https://postedweekly.com/news/feed.xml">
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


def archive(editions, current):
    rows = []
    for e in sorted(editions, key=lambda x: x["date"], reverse=True):
        label = long_date(e["date"]).split(", ", 1)[1]
        n = e.get("headline_count", e.get("underreported_count", 0) + e.get("major_count", 0))
        cur = ' <span class="cur">(this edition)</span>' if e["date"] == current else ""
        rows.append(f'      <li><a href="/{e["file"]}">{label}</a>{cur}<span class="arch-n">{n} stories</span></li>')
    return "\n".join(rows)


def filter_pills():
    pills = ['<button type="button" class="filter" data-filter="all" aria-pressed="true">All</button>']
    for k, name in BEATS:
        pills.append(f'<button type="button" class="filter" data-filter="{k}" aria-pressed="false">{name}</button>')
    return " ".join(pills)


# ---------------- Full-article edition layout ----------------

def feature_card(a, lead=False):
    n = len(a["sources"])
    cls = "feature-card feature-lead" if lead else "feature-card"
    h = "h2" if lead else "h3"
    href = f"/news/{a['slug']}.html"
    return f"""      <article class="{cls}" data-beat="{a['beat']}">
        <p class="news-meta">{beat_pill(a['beat'])}<span class="orig-label">Posted Weekly original</span><time datetime="{a['date']}">{short_date(a['date'])}</time><span class="dot" aria-hidden="true">&middot;</span><span>{read_time(a)}</span></p>
        <{h} class="feature-title"><a href="{href}">{E(a['headline'])}</a></{h}>
        <p class="feature-deck">{E(a['deck'])}</p>
        <p class="feature-sum">{E(a['summary'])}</p>
        <p class="feature-foot"><span class="src-count">Based on {n} source{"s" if n != 1 else ""}</span><a class="read-full" href="{href}">Read full article <span aria-hidden="true">&rarr;</span></a></p>
      </article>"""


def brief_has_article(s):
    return bool(s.get("slug") and s.get("sections"))


def brief_as_article(s):
    """Adapt a brief item that carries its own article to the article format."""
    a = dict(s)
    a["headline"] = s.get("headline") or s["title"]
    a["deck"] = s.get("deck") or s.get("summary", "")
    if not a.get("sources"):
        a["sources"] = [{"name": s.get("source", ""), "title": s.get("source", "Original report"), "url": s["url"]}]
    return a


def edition_articles(ed):
    """Lead articles plus brief items that carry their own full article."""
    return list(ed["articles"]) + [brief_as_article(b) for b in ed.get("briefs", []) if brief_has_article(b)]


def brief_card(s):
    if brief_has_article(s):
        href = f"/news/{s['slug']}.html"
        return f"""      <article class="news-card brief-card" data-beat="{s['beat']}">
        <p class="news-meta">{beat_pill(s['beat'])}<span class="orig-label">Posted Weekly original</span><time datetime="{s['date']}">{short_date(s['date'])}</time></p>
        <h3 class="news-title"><a href="{href}">{E(s['title'])}</a></h3>
        <p class="news-sum">{E(s['summary'])}</p>
        <p class="news-src"><a href="{href}">Read the full story <span aria-hidden="true">&rarr;</span></a></p>
      </article>"""
    return f"""      <article class="news-card brief-card" data-beat="{s['beat']}">
        <p class="news-meta">{beat_pill(s['beat'])}<time datetime="{s['date']}">{short_date(s['date'])}</time></p>
        <h3 class="news-title"><a href="{E(s['url'])}" target="_blank" rel="noopener">{E(s['title'])}</a></h3>
        <p class="news-sum">{E(s['summary'])}</p>
        <p class="news-src"><span>Source: {E(s['source'])}</span> <a href="{E(s['url'])}" target="_blank" rel="noopener">Read the original <span aria-hidden="true">&nearr;</span></a></p>
      </article>"""


def edition_share_title(d):
    return f"Posted Weekly News: {long_date(d).split(', ', 1)[1]} edition"


def render_v2(ed, editions, canonical_path):
    d = ed["date"]
    arts, briefs = ed["articles"], ed["briefs"]
    title = f"News: {long_date(d).split(', ', 1)[1]} | Posted Weekly"
    desc = ("Posted Weekly News: original, multi-source U.S. news articles plus a daily U.S. brief. "
            "Real news, no fluff, politically neutral, and zero celebrity or lifestyle clickbait.")
    canon = BASE + canonical_path
    lead = feature_card(arts[0], lead=True)
    rest = "\n".join(feature_card(a) for a in arts[1:])
    brief_html = "\n".join(brief_card(b) for b in briefs)
    total = len(arts) + len(briefs)
    ld = {
        "@context": "https://schema.org", "@type": "CollectionPage",
        "name": title.replace(" | Posted Weekly", ""), "url": canon,
        "datePublished": d, "isAccessibleForFree": True,
        "publisher": {"@type": "Organization", "name": "Posted Weekly", "url": BASE + "/"},
        "hasPart": [{"@type": "NewsArticle", "headline": a["headline"], "url": f"{BASE}/news/{a['slug']}.html", "datePublished": a["date"]} for a in arts]
                   + [{"@type": "NewsArticle", "headline": b["title"], "url": (f"{BASE}/news/{b['slug']}.html" if brief_has_article(b) else b["url"]), "datePublished": b["date"]} for b in briefs],
    }
    return f"""{head(title, desc, canon, ld, "article")}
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
    <p class="news-standard">Real news, no fluff. Original U.S. reporting first, a short daily brief below, and zero celebrity or lifestyle clickbait.</p>
{signup_bar(uid="news-bar", default="news")}
    <div class="news-edition-share-top">
{share_row(canon, edition_share_title(d), "news", d, "top", label="Share this edition")}
    </div>
  </div>

  <div class="filters news-filters news-filters-top" role="group" aria-label="Filter stories by beat" hidden>
    {filter_pills()}
  </div>

  <section class="news-feed feature-feed" aria-labelledby="feature-title" data-group>
    <div class="news-feed-head">
      <div>
        <p class="eyebrow">Front and center</p>
        <h2 id="feature-title">Full original articles</h2>
        <p class="section-intro">Posted Weekly articles written from two or three verified sources, focused on U.S. developments and the angles most coverage misses.</p>
      </div>
      <p class="news-count" id="news-count" aria-live="polite">{total} stories</p>
    </div>
{lead}
    <div class="feature-grid">
{rest}
    </div>
  </section>

  <section class="news-feed brief-feed" aria-labelledby="brief-title" data-group>
    <div class="news-feed-head">
      <div>
        <p class="eyebrow">Also today</p>
        <h2 id="brief-title">Daily U.S. Brief</h2>
        <p class="section-intro">{"Other notable U.S. stories from this edition, in brief. Each item links to our full Posted Weekly article." if briefs and all(brief_has_article(b) for b in briefs) else "Other notable U.S. stories from this edition, in brief. Each item links to the original reporting."}</p>
      </div>
    </div>
    <div class="news-grid brief-grid">
{brief_html}
    </div>
  </section>
  <p class="news-empty" id="news-empty" hidden>No stories in this beat in today's edition.</p>

  <section class="news-archive" aria-labelledby="archive-title">
    <h2 id="archive-title">Past editions</h2>
    <ul class="archive-list">
{archive(editions, d)}
    </ul>
  </section>

  <div class="news-edition-share-bottom">
{share_row(canon, edition_share_title(d), "news", d, "bottom", label="Share this edition")}
  </div>
</div>
</main>
{FOOTER}
{SCRIPT}
{SIGNUP_SCRIPT}
{share_script()}
</body>
</html>
"""


# ---------------- Article timestamps ----------------

AZ = datetime.timezone(datetime.timedelta(hours=-7), "MST")
TIMES_PATH = os.path.join(HERE, "article_times.json")


def _content_sha1(a):
    import hashlib
    content = {k: a.get(k) for k in ("headline", "deck", "summary", "sections", "sources", "title")}
    if a.get("embeds"):
        content["embeds"] = a["embeds"]
    key = json.dumps(content, sort_keys=True, ensure_ascii=False)
    return hashlib.sha1(key.encode("utf-8")).hexdigest()


def _now_iso():
    return datetime.datetime.now(AZ).replace(microsecond=0).isoformat()


def article_times(articles):
    """Return {slug: (published, modified)} as full ISO 8601 timestamps with -07:00.

    Times are kept in news/article_times.json so rebuilds (template changes) never
    change them. A new article is stamped with the current Arizona time when it is
    first built; an article whose text changes later gets a new modified time.
    """
    times = json.load(open(TIMES_PATH, encoding="utf-8")) if os.path.exists(TIMES_PATH) else {}
    changed = False
    for a in articles:
        slug, sha = a["slug"], _content_sha1(a)
        rec = times.get(slug)
        if rec is None:
            now = _now_iso()
            times[slug] = {"published": now, "modified": now, "content_sha1": sha}
            changed = True
        elif rec.get("content_sha1") != sha:
            rec["modified"] = _now_iso()
            rec["content_sha1"] = sha
            changed = True
    if changed:
        with open(TIMES_PATH, "w", encoding="utf-8") as f:
            json.dump(times, f, indent=2, ensure_ascii=False)
            f.write("\n")
    out = {}
    for a in articles:
        rec = times[a["slug"]]
        pub = rec["published"]
        mod = rec.get("modified") or pub
        if mod < pub:
            mod = pub
        out[a["slug"]] = (pub, mod)
    return out


X_POST_RE = re.compile(
    r"https://(?:www\.)?(?:x\.com|twitter\.com)/[A-Za-z0-9_]{1,15}/status/[0-9]+/?(?:\?[^\s#]*)?"
)
X_EMBED_ASSETS = """<style>
.news-article-body .x-embed{box-sizing:border-box;width:100%;max-width:560px;min-width:0;margin:28px auto;overflow-wrap:anywhere}
.news-article-body .x-embed blockquote.twitter-tweet{box-sizing:border-box;max-width:100%;margin:0;padding:16px;border:1px solid #ccd3ce;border-radius:12px;background:#f7f8f6;font-family:var(--sans,sans-serif);font-size:16px;line-height:1.5}
.news-article-body .x-embed .twitter-tweet-rendered,.news-article-body .x-embed iframe{max-width:100%!important}
.news-article-body .x-embed figcaption{margin:8px 0 0;color:#4b514c;font-family:var(--sans,sans-serif);font-size:14px;line-height:1.5;text-align:center;overflow-wrap:anywhere}
.news-article-body .x-embed .x-embed-credit{display:block;font-weight:600}
</style>
"""
X_WIDGETS_SCRIPT = '<script async src="https://platform.twitter.com/widgets.js"></script>'


def render_embeds(a):
    embeds = a.get("embeds") or []
    if not isinstance(embeds, list):
        raise ValueError(f'{a["slug"]}: embeds must be a list')
    out = []
    for i, e in enumerate(embeds):
        if not isinstance(e, dict):
            raise ValueError(f'{a["slug"]}: embeds[{i}] must be an object')
        url, credit, caption = e.get("url"), e.get("credit"), e.get("caption", "")
        if not isinstance(url, str) or not X_POST_RE.fullmatch(url):
            raise ValueError(f'{a["slug"]}: embeds[{i}].url must be an https X post URL')
        if not isinstance(credit, str) or not credit.strip() or not isinstance(caption, str):
            raise ValueError(f'{a["slug"]}: embeds[{i}] needs a credit and a text caption')
        caption_html = f'{E(caption.strip())} ' if caption.strip() else ""
        out.extend([
            '    <figure class="x-embed">',
            f'      <blockquote class="twitter-tweet" data-media-max-width="560"><a href="{E(url)}">{E(credit.strip())}</a></blockquote>',
            f'      <figcaption>{caption_html}<span class="x-embed-credit">{E(credit.strip())}</span></figcaption>',
            '    </figure>',
        ])
    return out


def embed_position(sections):
    """Insert after "What it means for you", otherwise after the first subtitled section."""
    for i, s in enumerate(sections):
        if s["heading"].strip().lower().rstrip(":") == "what it means for you":
            return i
    for i, s in enumerate(sections):
        if s["heading"].strip():
            return i
    return len(sections) - 1


def render_article(a, ed, editions, edition_all=None):
    d = ed["date"]
    canon = f"{BASE}/news/{a['slug']}.html"
    title = f"{a['headline']} | Posted Weekly News"
    src_items = "\n".join(
        f'      <li><a href="{E(s["url"])}" target="_blank" rel="noopener">{E(s["title"])}</a> <span class="src-name">{E(s["name"])}</span></li>'
        for s in a["sources"])
    body = []
    embeds = render_embeds(a)
    embed_at = embed_position(a["sections"])
    for section_index, s in enumerate(a["sections"]):
        if s["heading"].strip():  # some sections have no heading; skip the empty <h2>
            body.append(f'    <h2>{E(s["heading"])}</h2>')
        for p in s["paragraphs"]:
            if p.startswith("Bottom line:"):
                body.append(f'    <p class="bottom-line"><strong>Bottom line:</strong>{inline(p[len("Bottom line:"):])}</p>')
            else:
                body.append(f"    <p>{inline(p)}</p>")
        if embeds and section_index == embed_at:
            body.extend(embeds)
    if embeds and not a["sections"]:
        body.extend(embeds)
    pool = edition_all if edition_all is not None else ed["articles"]
    others = [o for o in pool if o["slug"] != a["slug"]]
    if edition_all is not None:
        # Keep the list manageable: other lead articles first, then brief articles.
        leads = [o for o in ed["articles"] if o["slug"] != a["slug"]]
        rest = [o for o in others if o not in leads]
        others = (leads + rest)[:5]
    more = "\n".join(
        f'      <li><a href="/news/{o["slug"]}.html"><span class="news-meta">{beat_pill(o["beat"])}</span><span class="more-title">{E(o["headline"])}</span></a></li>'
        for o in others)
    pub_ts, mod_ts = article_times([a])[a["slug"]]
    ld = {
        "@context": "https://schema.org", "@type": "NewsArticle",
        "headline": a["headline"], "description": a["deck"],
        "datePublished": pub_ts, "dateModified": mod_ts,
        "mainEntityOfPage": canon, "url": canon, "isAccessibleForFree": True,
        "articleSection": html.unescape(BEAT_NAMES[a["beat"]]),
        "author": {"@type": "Organization", "name": "Posted Weekly", "url": BASE + "/"},
        "publisher": {"@type": "Organization", "name": "Posted Weekly", "url": BASE + "/",
                      "logo": {"@type": "ImageObject", "url": BASE + "/apple-touch-icon.png"}},
        "citation": [s["url"] for s in a["sources"]],
    }
    page_head = head(title, a["deck"], canon, ld, "article").replace(
        "</head>",
        f'<meta property="article:published_time" content="{pub_ts}">\n'
        f'<meta property="article:modified_time" content="{mod_ts}">\n</head>', 1)
    if embeds:
        page_head = page_head.replace("</head>", X_EMBED_ASSETS + "</head>", 1)
    x_script = X_WIDGETS_SCRIPT + "\n" if embeds else ""
    page = f"""{page_head}
<body class="news-page news-article-page">
<a class="skip" href="#main">Skip to content</a>
{NAV}
<main id="main">
<article class="news-article">
  <p class="news-back"><a href="/news/">&larr; Back to News</a></p>
  <header class="news-article-head">
    <p class="news-meta">{beat_pill(a['beat'])}<span class="orig-label">Posted Weekly original</span><time datetime="{a['date']}">{short_date(a['date'])}</time><span class="dot" aria-hidden="true">&middot;</span><span>{read_time(a)}</span></p>
    <h1>{E(a['headline'])}</h1>
    <p class="news-deck">{E(a['deck'])}</p>
    <p class="news-byline">By Posted Weekly &middot; {long_date(d).split(", ", 1)[1]} edition &middot; Based on {len(a['sources'])} sources</p>
{share_row(canon, a['headline'], "news", a['slug'], "top", label="Share this article")}
  </header>
  <div class="news-article-body">
{chr(10).join(body)}
  </div>
  <aside class="news-sources" aria-labelledby="sources-title">
    <h2 id="sources-title">Sources</h2>
    <p class="sources-note">This article was written by Posted Weekly from the reporting and documents below.</p>
    <ol>
{src_items}
    </ol>
  </aside>
{signup_box(compact=True, uid="article")}
{share_row(canon, a['headline'], "news", a['slug'], "bottom", label="Share this article")}
  <nav class="news-more" aria-labelledby="more-title">
    <h2 id="more-title">More from this edition</h2>
    <ul>
{more}
    </ul>
    <p class="news-back"><a href="/news/{d}.html">&larr; Back to the {long_date(d).split(", ", 1)[1]} edition</a></p>
  </nav>
</article>
</main>
{FOOTER}
{SIGNUP_SCRIPT}
{share_script()}
{x_script}</body>
</html>
"""
    return add_follow(page, f"news/{a['slug']}.html")


# ---------------- Legacy layout (underreported / major) ----------------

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


def render_v1(ed, editions, canonical_path):
    d = ed["date"]
    title = f"News: {long_date(d).split(', ', 1)[1]} | Posted Weekly"
    desc = ("Posted Weekly News: real news, no fluff. Underreported stories first, major headlines kept brief, "
            "and zero celebrity or lifestyle clickbait.")
    canon = BASE + canonical_path
    major = "\n".join(major_item(s) for s in ed["major"])
    ups = ed["underreported"]
    lead = story_card(ups[0], lead=True)
    rest = "\n".join(story_card(s) for s in ups[1:])
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "url": canon, "datePublished": d}
    return f"""{head(title, desc, canon, ld, "article")}
<body class="news-page">
<a class="skip" href="#main">Skip to content</a>
{NAV}
<main id="main"><div class="wrap">
  <div class="news-edition-share-top">
{share_row(canon, edition_share_title(d), "news", d, "top", label="Share this edition")}
  </div>
{signup_bar(uid="news-bar", default="news")}
  <section class="brief-strip"><ol class="brief-list">
{major}
  </ol></section>
  <section class="news-feed">
    <div class="filters news-filters" role="group" aria-label="Filter stories by beat" hidden>{filter_pills()}</div>
{lead}
    <div class="news-grid">
{rest}
    </div>
  </section>
  <div class="news-edition-share-bottom">
{share_row(canon, edition_share_title(d), "news", d, "bottom", label="Share this edition")}
  </div>
</div></main>
{FOOTER}
{SCRIPT}
{SIGNUP_SCRIPT}
{share_script()}
</body>
</html>
"""


def update_sitemap(d, articles):
    """Add any missing news URLs (edition page and every article page) to sitemap.xml."""
    path = os.path.join(SITE, "sitemap.xml")
    if not os.path.exists(path):
        return
    xml = open(path, encoding="utf-8").read()
    wanted = [f"{BASE}/news/{d}.html"] + [f"{BASE}/news/{a['slug']}.html" for a in articles]
    add = [u for u in wanted if f"<loc>{u}</loc>" not in xml]
    if not add or "</urlset>" not in xml:
        return
    rows = "".join(f"  <url><loc>{u}</loc><lastmod>{d}</lastmod></url>\n" for u in add)
    xml = xml.replace("</urlset>", rows + "</urlset>", 1)
    open(path, "w", encoding="utf-8").write(xml)


# ---------------- RSS feed ----------------

FEED_MAX_ITEMS = 50
FEED_PATH = os.path.join(HERE, "feed.xml")
BEAT_LABELS = {k: html.unescape(v) for k, v in BEATS}


def rfc822(d, hour, minute=0):
    """RFC 822 date for a YYYY-MM-DD date at a fixed Arizona time (-0700, no DST)."""
    dt = datetime.datetime.combine(datetime.date.fromisoformat(d), datetime.time(hour, minute))
    return dt.strftime("%a, %d %b %Y %H:%M:%S") + " -0700"


def X(text):
    return html.escape(str(text), quote=True)



def rfc822_now():
    """RFC 822 date for the current build time in Arizona (-0700, no DST)."""
    return datetime.datetime.now(AZ).strftime("%a, %d %b %Y %H:%M:%S") + " -0700"


_ABBR = {"a.m.", "p.m.", "u.s.", "mr.", "mrs.", "ms.", "dr.", "st.", "jr.", "sr.", "sen.", "rep.",
         "gov.", "gen.", "lt.", "sgt.", "capt.", "col.", "vs.", "no.", "inc.", "co.", "corp.",
         "jan.", "feb.", "mar.", "apr.", "jun.", "jul.", "aug.", "sep.", "sept.", "oct.", "nov.", "dec."}


def _sentence_ends(text):
    """Indexes just after sentence-ending punctuation, skipping common abbreviations."""
    ends = []
    for m in re.finditer(r"[.!?][\"'\u201d\u2019)]*(?=\s|$)", text):
        start = text.rfind(" ", 0, m.start()) + 1
        word = text[start:m.end()].lower()
        if m.group(0).startswith(".") and (word in _ABBR or re.fullmatch(r"(?:[a-z]\.){2,}", word)):
            continue
        ends.append(m.end())
    return ends


def feed_excerpt(a, low=300, high=420):
    """Clean plain-text excerpt of about 320-420 characters, ending on a sentence where possible."""
    parts = []
    for t in (a.get("deck") or "", a.get("summary") or ""):
        t = " ".join(str(t).split())
        if t and t not in parts:
            parts.append(t)
    for sec in a.get("sections", []):
        for para in sec.get("paragraphs", []):
            t = " ".join(str(para).split())
            if t.startswith("Bottom line:"):
                continue
            if t and t not in parts:
                parts.append(t)
    text = " ".join(parts)
    ends = _sentence_ends(text)
    in_range = [e for e in ends if low <= e <= high]
    if in_range:
        # Prefer the end closest to about 380 characters.
        best = min(in_range, key=lambda e: abs(e - 380))
        return text[:best].strip()
    # No sentence ends inside the target range: finish the current sentence if it
    # ends soon after, so the excerpt still ends on a sentence boundary.
    later = [e for e in ends if e > high]
    if later and later[0] <= high + 80:
        return text[:later[0]].strip()
    clauses = [m.end() for m in re.finditer(r"[;:,](?=\s)", text) if low + 20 <= m.end() <= high]
    if clauses:
        return text[:clauses[-1]].rstrip(" ;:,") + "\u2026"
    if len(text) <= high:
        return text.strip()
    cut = text.rfind(" ", 0, high - 1)
    return text[:cut if cut > low else high - 1].rstrip(" ,;:") + "\u2026"


def _cdata(markup):
    return "<![CDATA[" + markup.replace("]]>", "]]]]><![CDATA[>") + "]]>"


def feed_content_html(a, url):
    """Full clean article body HTML for content:encoded (headings, paragraphs, sources)."""
    out = []
    if a.get("deck"):
        out.append(f"<p><strong>{E(a['deck'])}</strong></p>")
    for sec in a.get("sections", []):
        if sec.get("heading"):
            out.append(f"<h2>{E(sec['heading'])}</h2>")
        for para in sec.get("paragraphs", []):
            if para.startswith("Bottom line:"):
                out.append(f"<p><strong>Bottom line:</strong>{inline(para[len('Bottom line:'):])}</p>")
            else:
                out.append(f"<p>{inline(para)}</p>")
    if a.get("sources"):
        out.append("<h2>Sources</h2>")
        out.append("<p>This article was written by Posted Weekly from the reporting and documents below.</p>")
        out.append("<ul>")
        for src in a["sources"]:
            out.append(f'<li><a href="{E(src["url"])}">{E(src["title"])}</a> ({E(src["name"])})</li>')
        out.append("</ul>")
    out.append(f'<p><a href="{E(url)}">Read this story on Posted Weekly</a></p>')
    return "\n".join(out)


def build_feed():
    """Write news/feed.xml (RSS 2.0) from every edition's article pages, newest first."""
    idx_path = os.path.join(HERE, "editions.json")
    index = json.load(open(idx_path, encoding="utf-8")) if os.path.exists(idx_path) else {"editions": []}
    items = []
    for e in sorted(index["editions"], key=lambda x: x["date"], reverse=True):
        data_path = os.path.join(SITE, e["data"])
        if not os.path.exists(data_path):
            continue
        ed = json.load(open(data_path, encoding="utf-8"))
        if "articles" not in ed:
            continue
        listed = set(e.get("articles", []))
        for pos, a in enumerate(edition_articles(ed)):
            rel = f"news/{a['slug']}.html"
            if listed and rel not in listed:
                continue
            if not os.path.exists(os.path.join(SITE, rel)):
                continue
            items.append((e["date"], pos, a, rel))
    items = items[:FEED_MAX_ITEMS]
    newest = items[0][0] if items else datetime.date.today().isoformat()
    out = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:content="http://purl.org/rss/1.0/modules/content/">',
        "  <channel>",
        "    <title>Posted Weekly News</title>",
        f"    <link>{BASE}/news/</link>",
        "    <description>Original daily news from Posted Weekly: national, economy, defense and aviation, science and tech, and Arizona and Southwest stories, each written in our own words.</description>",
        "    <language>en-us</language>",
        f"    <lastBuildDate>{rfc822_now()}</lastBuildDate>",
        f'    <atom:link href="{BASE}/news/feed.xml" rel="self" type="application/rss+xml"/>',
    ]
    for edate, pos, a, rel in items:
        url = f"{BASE}/{rel}"
        desc = feed_excerpt(a)
        out += [
            "    <item>",
            f"      <title>{X(a['headline'])}</title>",
            f"      <link>{X(url)}</link>",
            f'      <guid isPermaLink="true">{X(url)}</guid>',
            f"      <pubDate>{rfc822(edate, 8)}</pubDate>",
            f"      <description>{X(desc)}</description>",
            f"      <content:encoded>{_cdata(feed_content_html(a, url))}</content:encoded>",
            f"      <category>{X(BEAT_LABELS.get(a['beat'], a['beat']))}</category>",
            "      <dc:creator>Posted Weekly</dc:creator>",
            "    </item>",
        ]
    out += ["  </channel>", "</rss>", ""]
    with open(FEED_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print(f"built news/feed.xml ({len(items)} items)")


def main():
    src = sys.argv[1]
    ed = json.load(open(src, encoding="utf-8"))
    d = ed["date"]
    v2 = "articles" in ed
    render = render_v2 if v2 else render_v1
    idx_path = os.path.join(HERE, "editions.json")
    index = json.load(open(idx_path, encoding="utf-8")) if os.path.exists(idx_path) else {"latest": None, "editions": []}
    entry = {"date": d, "file": f"news/{d}.html", "data": os.path.relpath(os.path.abspath(src), SITE)}
    if v2:
        entry.update({
            "article_count": len(ed["articles"]),
            "brief_count": len(ed["briefs"]),
            "headline_count": len(ed["articles"]) + len(ed["briefs"]),
            "articles": [f"news/{a['slug']}.html" for a in ed["articles"]],
        })
        all_articles = edition_articles(ed)
        brief_articles = all_articles[len(ed["articles"]):]
        if brief_articles:
            entry["articles"] += [f"news/{a['slug']}.html" for a in brief_articles]
            entry["brief_article_count"] = len(brief_articles)
        for a in all_articles:
            with open(os.path.join(HERE, f"{a['slug']}.html"), "w", encoding="utf-8") as f:
                f.write(render_article(a, ed, index["editions"], all_articles if brief_articles else None))
        update_sitemap(d, all_articles)
    else:
        entry.update({
            "underreported_count": len(ed["underreported"]),
            "major_count": len(ed["major"]),
            "headline_count": len(ed["underreported"]) + len(ed["major"]),
        })
    eds = [e for e in index["editions"] if e["date"] != d] + [entry]
    eds.sort(key=lambda x: x["date"])
    index["editions"] = eds
    index["latest"] = eds[-1]["date"]

    with open(os.path.join(HERE, f"{d}.html"), "w", encoding="utf-8") as f:
        f.write(render(ed, eds, f"/news/{d}.html"))
    if index["latest"] == d:
        with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8") as f:
            f.write(render(ed, eds, "/news/"))
    with open(idx_path, "w", encoding="utf-8") as f:
        json.dump(index, f, indent=2)
        f.write("\n")
    build_feed()
    # Add follow calls to action to newly generated edition pages, including older editions.
    for fn in [f"{d}.html"] + (["index.html"] if index["latest"] == d else []):
        fp = os.path.join(HERE, fn)
        with open(fp, encoding="utf-8") as f:
            ep = f.read()
        en = add_follow(ep, "news/" + fn)
        if en != ep:
            with open(fp, "w", encoding="utf-8") as f:
                f.write(en)
    extra = f" and {len(edition_articles(ed))} articles" if v2 else ""
    print(f"built news/{d}.html" + extra + f"; latest={index['latest']}")
    if index["latest"] == d:
        refresh_homepage()


def refresh_homepage():
    """Rebuild the homepage so it shows the newest edition (build_home.py at the site root)."""
    import sys as _sys
    if SITE not in _sys.path:
        _sys.path.insert(0, SITE)
    try:
        import build_home
        build_home.refresh()
    except Exception as exc:
        print(f"homepage not rebuilt: {exc}")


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
