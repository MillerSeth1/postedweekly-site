#!/usr/bin/env python3
"""Originality check for Posted Weekly News articles.

Usage:
    python3 news/check_originality.py news/data/YYYY-MM-DD.json [--words 8] [--cache DIR]

For every article in the edition (lead articles, plus Daily U.S. Brief items that
carry their own article), the script downloads the text of every cited source and
flags any run of 8 or more consecutive words (case-insensitive, punctuation
stripped) in our headline, deck, summary, subheads or body that also appears in a
source.

Skipped, per the newsroom rules:
  * direct quotes that sit inside quotation marks AND are attributed (a word such
    as "said", "wrote" or "according" within the same sentence or the next one);
  * official names and titles: runs made only of capitalized words (law names,
    agency names, bill titles, people's names with titles), and runs that match a
    listed official name or title.

Exit status is 0 when every article is clean, 1 when anything is flagged, and 2
when a source could not be fetched (treat that as not checked).
"""
import html
import json
import os
import re
import subprocess
import sys
import unicodedata
import urllib.request

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"

ATTRIB = re.compile(r"\b(said|says|say|wrote|writes|according|told|added|noted|stated|testified|argued|announced|explained|warned|urged)\b", re.I)

# Official names and titles that may legitimately appear verbatim.
OFFICIAL = [
    "Personal Responsibility and Work Opportunity Reconciliation Act of 1996",
    "Northeastern Arizona Indian Water Rights Settlement Act",
    "Northeastern Arizona Indian Water Rights Settlement Act of 2025",
    "One Big Beautiful Bill Act",
    "International Emergency Economic Powers Act",
    "Trading With the Enemy Act of 1917",
    "Foreign Narcotics Kingpin Designation Act",
    "Bank Secrecy Act",
    "Colorado River Basin Project Act",
    "Ordering the Reform of the Nuclear Regulatory Commission",
    "Providing for the Closing of Executive Departments and Agencies of the Federal Government on December 24, 2026",
    "Application of the Personal Responsibility and Work Opportunity Reconciliation Act of 1996 to the Refunded Portion of Certain Federal Refundable Tax Credits",
    "U.S. Department of the Treasury",
    "Department of Justice Office of Legal Counsel",
    "Arizona Corporation Commission",
    "Arizona Court of Appeals",
    "Arizona Supreme Court",
    "Colorado River Board of California",
    "Metropolitan Water District of Southern California",
    "Sulphur Springs Valley Electric Cooperative",
    "Internal Revenue Service",
    "Financial Crimes Enforcement Network",
    "Federal Aviation Administration",
    "U.S. Nuclear Regulatory Commission",
    "Office of Personnel Management",
    "U.S. Department of Labor",
    "Bureau of Labor Statistics",
    "Schedule 3-A Federal Public Benefit",
]


def norm_text(s):
    s = unicodedata.normalize("NFKC", html.unescape(s))
    s = s.replace("\u2019", "'").replace("\u2018", "'")
    return s


def words_with_case(s):
    """Return list of (lower_word, original_word)."""
    s = norm_text(s)
    s = s.replace("'", "").replace("\u2019", "")
    toks = re.findall(r"[^\W_]+(?:[.-][^\W_]+)*", s)
    out = []
    for t in toks:
        # split dotted abbreviations like U.S. into us
        t2 = t.replace(".", "")
        out.append((t2.lower(), t2))
    return out


def lower_words(s):
    return [w for w, _ in words_with_case(s)]


def fetch(url, cache=None):
    if cache:
        os.makedirs(cache, exist_ok=True)
        key = re.sub(r"[^A-Za-z0-9]+", "_", url)[-150:]
        path = os.path.join(cache, key + ".html")
        if os.path.exists(path) and os.path.getsize(path) > 500:
            return open(path, encoding="utf-8", errors="replace").read()
    data = None
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*"})
        with urllib.request.urlopen(req, timeout=40) as r:
            data = r.read().decode("utf-8", errors="replace")
    except Exception:
        try:
            p = subprocess.run(["curl", "-sL", "--max-time", "40", "-A", UA, url], capture_output=True, timeout=60)
            if p.returncode == 0 and len(p.stdout) > 500:
                data = p.stdout.decode("utf-8", errors="replace")
        except Exception:
            data = None
    if data and cache:
        open(path, "w", encoding="utf-8").write(data)
    return data


def page_text(raw):
    raw = re.sub(r"(?is)<(script|style|noscript|svg|head)[^>]*>.*?</\1>", " ", raw)
    raw = re.sub(r"(?s)<!--.*?-->", " ", raw)
    raw = re.sub(r"(?s)<[^>]+>", " ", raw)
    return html.unescape(raw)


def sentences(text):
    return re.split(r"(?<=[.!?])\s+", text)


QUOTE_RE = re.compile(r"[\u201c\"]([^\u201d\"]{2,})[\u201d\"]")


def strip_attributed_quotes(text):
    """Remove quoted spans that are attributed; keep unattributed quotes."""
    sents = sentences(text)
    out = []
    for i, s in enumerate(sents):
        neigh = s + " " + (sents[i + 1] if i + 1 < len(sents) else "") + " " + (sents[i - 1] if i > 0 else "")
        if QUOTE_RE.search(s) and ATTRIB.search(neigh):
            s = QUOTE_RE.sub(" ", s)
        out.append(s)
    return " ".join(out)


def is_official(run_orig, official_ngrams, n):
    caps = [w for w in run_orig if w[:1].isupper()]
    if len(caps) == len(run_orig):
        return True
    return tuple(w.lower() for w in run_orig) in official_ngrams


def official_set(n):
    s = set()
    for name in OFFICIAL:
        ws = lower_words(name)
        for i in range(0, max(0, len(ws) - n + 1)):
            s.add(tuple(ws[i:i + n]))
        if len(ws) < n:
            s.add(tuple(ws))
    return s


def article_fields(a):
    parts = [("headline", a.get("headline") or a.get("title") or ""), ("deck", a.get("deck", "")), ("summary", a.get("summary", ""))]
    for s in a.get("sections", []):
        parts.append(("subhead", s.get("heading", "")))
        for p in s.get("paragraphs", []):
            parts.append(("body", p))
    for e in a.get("embeds") or []:
        if isinstance(e, dict) and isinstance(e.get("caption"), str):
            parts.append(("embed caption", e["caption"]))
    return parts


def check_article(a, n, cache):
    sources = a.get("sources") or ([{"name": a.get("source", ""), "url": a["url"]}] if a.get("url") else [])
    src_ngrams = {}
    failures = []
    for s in sources:
        raw = fetch(s["url"], cache)
        if not raw:
            failures.append(s["url"])
            continue
        ws = lower_words(page_text(raw))
        grams = set(tuple(ws[i:i + n]) for i in range(len(ws) - n + 1))
        # also index a version where dotted abbreviations are kept split
        src_ngrams[s["url"]] = grams
    official = official_set(n)
    flags = []
    skipped = []
    for field, text in article_fields(a):
        clean = strip_attributed_quotes(text) if field in ("body", "deck", "summary") else text
        toks = words_with_case(clean)
        i = 0
        while i <= len(toks) - n:
            gram = tuple(t[0] for t in toks[i:i + n])
            hits = [u for u, g in src_ngrams.items() if gram in g]
            if hits:
                # extend the run as far as it keeps matching
                j = i + n
                while j < len(toks):
                    g2 = tuple(t[0] for t in toks[j - n + 1:j + 1])
                    if any(g2 in src_ngrams[u] for u in hits):
                        j += 1
                    else:
                        break
                run = toks[i:j]
                entry = {"field": field, "text": " ".join(t[1] for t in run), "words": len(run), "sources": hits}
                if is_official([t[1] for t in run], official, n) or all(is_official([t[1] for t in toks[k:k + n]], official, n) for k in range(i, j - n + 1)):
                    skipped.append(entry)
                else:
                    flags.append(entry)
                i = j - n + 1
            else:
                i += 1
    return flags, skipped, failures, len(sources)


def main(argv):
    n = 8
    cache = None
    args = []
    i = 0
    while i < len(argv):
        if argv[i] == "--words":
            n = int(argv[i + 1]); i += 2
        elif argv[i] == "--cache":
            cache = argv[i + 1]; i += 2
        else:
            args.append(argv[i]); i += 1
    if not args:
        sys.exit(__doc__)
    ed = json.load(open(args[0], encoding="utf-8"))
    items = [(a.get("slug"), a) for a in ed.get("articles", [])]
    for b in ed.get("briefs", []):
        if b.get("slug") and b.get("sections"):
            items.append((b["slug"], b))
    total_flags = 0
    total_fail = 0
    report = []
    for slug, a in items:
        flags, skipped, failures, nsrc = check_article(a, n, cache)
        status = "CLEAN" if not flags and not failures else ("FLAGGED" if flags else "SOURCE FETCH FAILED")
        print(f"{status}: {slug} ({nsrc} sources, {len(flags)} flagged, {len(skipped)} official-name runs skipped)")
        for f in flags:
            print(f"   - [{f['field']}] {f['words']} words: \"{f['text']}\"  <- {', '.join(f['sources'])}")
        for u in failures:
            print(f"   ! could not fetch {u}")
        total_flags += len(flags)
        total_fail += len(failures)
        report.append({"slug": slug, "status": status, "flags": flags, "failures": failures})
    print(f"\n{len(items)} articles checked; {total_flags} flagged runs; {total_fail} source fetch failures.")
    sys.exit(1 if total_flags else (2 if total_fail else 0))


if __name__ == "__main__":
    main(sys.argv[1:])
