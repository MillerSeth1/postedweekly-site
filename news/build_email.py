#!/usr/bin/env python3
"""Build the Posted Weekly morning-brief email for one news edition.

Usage:
    python3 news/build_email.py [YYYY-MM-DD] [--out DIR]

Reads   news/data/YYYY-MM-DD.json (the same file that builds the web edition).
Writes  DIR/YYYY-MM-DD.html, DIR/YYYY-MM-DD.txt and DIR/YYYY-MM-DD.meta.json
        (DIR defaults to /workspace/sgl-legado/blog-service/news-email, which is
        outside the GitHub Pages site, so the email is never published).
Also prints a JSON summary with the subject line and output paths, and a JSON
payload per active subscriber is written by news/prepare_sends.py.

If no date is given, the newest edition in news/data is used.
"""
import datetime as dt
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
DEFAULT_OUT = "/workspace/sgl-legado/blog-service/news-email"
BASE = "https://postedweekly.com"

PAPER = "#FAF8F4"
PAPER2 = "#F3EFE7"
GREEN = "#1F5143"
GREEN_DARK = "#163B30"
GREEN_SOFT = "#E7EFEA"
TERRA = "#B8613F"
INK = "#1E2320"
MUTED = "#5E6661"
LINE = "#E3DDD2"
SERIF = "'Newsreader','Iowan Old Style','Palatino Linotype',Palatino,Georgia,'Times New Roman',serif"
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"

BEATS = {
    "national": "National",
    "economy": "Economy",
    "defense-aviation": "Defense &amp; Aviation",
    "science-tech": "Science &amp; Tech",
    "arizona-southwest": "Arizona &amp; Southwest",
}
E = html.escape

FOOT_NOTE = ("You're getting this because you signed up at postedweekly.com/news. "
             "To unsubscribe, reply 'unsubscribe' and you'll be removed.")
ADDRESS = "SGL Legado, LLC \u00b7 4539 N 22nd St, Ste R, Phoenix, AZ 85016"


def long_date(d):
    x = dt.date.fromisoformat(d)
    return f"{x.strftime('%A')}, {x.strftime('%B')} {x.day}, {x.year}"


ABBR = (r"(?<!\bJan\.)(?<!\bFeb\.)(?<!\bMar\.)(?<!\bApr\.)(?<!\bJun\.)(?<!\bJul\.)(?<!\bAug\.)(?<!\bSep\.)(?<!\bSept\.)"
        r"(?<!\bOct\.)(?<!\bNov\.)(?<!\bDec\.)(?<!\bMr\.)(?<!\bMrs\.)(?<!\bMs\.)(?<!\bDr\.)(?<!\bSt\.)(?<!\bSen\.)"
        r"(?<!\bRep\.)(?<!\bGov\.)(?<!\bGen\.)(?<!\bNo\.)(?<!\bvs\.)(?<!\bU\.S\.)(?<!\bD\.C\.)(?<! [A-Z]\.)")


def sentences(text):
    return [s for s in re.split(ABBR + r"(?<=[.!?])\s+(?=[A-Z0-9\"\u201c])", text.strip()) if s]


def short_deck(a):
    """2-3 sentences: the article summary, extended with the deck if it is only one sentence."""
    s = (a.get("summary") or a.get("deck") or "").strip()
    parts = sentences(s)
    if len(parts) < 2 and a.get("deck") and a["deck"].strip() not in s:
        s = s + " " + a["deck"].strip()
        parts = sentences(s)
    if len(parts) > 3:
        s = " ".join(parts[:3])
    return s


def subject_for(ed, limit=90):
    lead = ed["articles"][0]["headline"].strip()
    prefix = "Posted Weekly Morning Brief: "
    if len(lead) <= limit:
        return prefix + lead
    cut = lead[: limit - 1]
    cut = cut[: cut.rfind(" ")] if " " in cut else cut
    return prefix + cut.rstrip(",;:") + "\u2026"


def button(url, label):
    """A clear, tappable button (bulletproof table cell) for email clients."""
    return f"""<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:4px 0 0 0;"><tr>
              <td style="background-color:{GREEN};border-radius:999px;">
                <a href="{url}" style="display:inline-block;padding:12px 22px;font-family:{SANS};font-size:15px;line-height:20px;font-weight:700;color:#FFFFFF;text-decoration:none;">{label} &rarr;</a>
              </td></tr></table>"""


def brief_url(b):
    """Our own article page when the brief carries a full article, else the outside source."""
    if b.get("slug") and b.get("sections"):
        return f"{BASE}/news/{b['slug']}.html"
    return E(b["url"])


def beat(b):
    return BEATS.get(b, E(b.replace("-", " ").title()))


def render_html(ed):
    d = ed["date"]
    edition_url = f"{BASE}/news/{d}.html"
    arts = ed["articles"]
    briefs = ed.get("briefs", [])
    preheader = short_deck(arts[0]) if arts else "Your daily U.S. news from Posted Weekly."

    rows = []
    for i, a in enumerate(arts):
        url = f"{BASE}/news/{a['slug']}.html"
        rows.append(f"""
          <tr><td style="padding:{'28px' if i == 0 else '26px'} 32px 0 32px;">
            <div style="font-family:{SANS};font-size:12px;line-height:16px;letter-spacing:1.2px;text-transform:uppercase;color:{TERRA};font-weight:700;">{beat(a.get('beat',''))}</div>
            <h2 style="margin:6px 0 10px 0;font-family:{SERIF};font-size:25px;line-height:31px;font-weight:600;color:{GREEN_DARK};">
              <a href="{url}" style="color:{GREEN_DARK};text-decoration:none;">{E(a['headline'])}</a></h2>
            <p style="margin:0 0 12px 0;font-family:{SANS};font-size:16px;line-height:25px;color:{INK};">{E(short_deck(a))}</p>
            {button(url, "Read the full article")}
          </td></tr>""")

    brief_rows = []
    for b in briefs:
        if b.get("slug") and b.get("sections"):
            brief_link = button(brief_url(b), "Read the full story")
        else:
            brief_link = f"""<a href="{E(b['url'])}" style="font-family:{SANS};font-size:14px;line-height:20px;color:{GREEN};text-decoration:underline;">Source: {E(b.get('source','original report'))}</a>"""
        brief_rows.append(f"""
            <tr><td style="padding:0 0 18px 0;">
              <div style="font-family:{SANS};font-size:11px;line-height:15px;letter-spacing:1.1px;text-transform:uppercase;color:{TERRA};font-weight:700;">{beat(b.get('beat',''))}</div>
              <div style="margin:3px 0 4px 0;font-family:{SERIF};font-size:19px;line-height:25px;font-weight:600;color:{GREEN_DARK};"><a href="{brief_url(b)}" style="color:{GREEN_DARK};text-decoration:none;">{E(b['title'])}</a></div>
              <p style="margin:0 0 8px 0;font-family:{SANS};font-size:15px;line-height:23px;color:{INK};">{E(b.get('summary',''))}</p>
              {brief_link}
            </td></tr>""")

    brief_block = ""
    if briefs:
        brief_block = f"""
          <tr><td style="padding:32px 32px 0 32px;">
            <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="border-top:2px solid {GREEN};">
              <tr><td style="padding:18px 0 14px 0;font-family:{SERIF};font-size:22px;line-height:28px;font-weight:600;color:{GREEN_DARK};">Daily U.S. Brief</td></tr>
              {''.join(brief_rows)}
            </table>
          </td></tr>"""

    return f"""<!DOCTYPE html>
<html lang="en" xmlns="http://www.w3.org/1999/xhtml">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="x-apple-disable-message-reformatting">
<meta name="color-scheme" content="light">
<meta name="supported-color-schemes" content="light">
<title>{E(subject_for(ed))}</title>
</head>
<body style="margin:0;padding:0;background-color:{PAPER2};-webkit-text-size-adjust:100%;">
<div style="display:none;max-height:0;overflow:hidden;mso-hide:all;font-size:1px;line-height:1px;color:{PAPER2};">{E(preheader)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:{PAPER2};">
  <tr><td align="center" style="padding:24px 8px;">
    <table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0" style="width:100%;max-width:600px;background-color:{PAPER};border:1px solid {LINE};">
      <tr><td style="padding:26px 32px 18px 32px;border-bottom:3px solid {GREEN};">
        <div style="font-family:{SERIF};font-size:30px;line-height:34px;font-weight:600;color:{GREEN_DARK};letter-spacing:-0.3px;">
          <span style="display:inline-block;width:11px;height:11px;border-radius:50%;background-color:{TERRA};margin-right:9px;vertical-align:middle;"></span><a href="{BASE}/news/" style="color:{GREEN_DARK};text-decoration:none;">Posted Weekly</a></div>
        <div style="font-family:{SANS};font-size:13px;line-height:18px;letter-spacing:1.4px;text-transform:uppercase;color:{TERRA};font-weight:700;margin-top:8px;">Morning Brief</div>
        <div style="font-family:{SANS};font-size:14px;line-height:20px;color:{MUTED};margin-top:2px;">{E(long_date(d))}</div>
      </td></tr>
      <tr><td style="padding:22px 32px 0 32px;font-family:{SANS};font-size:15px;line-height:23px;color:{MUTED};">Today's original Posted Weekly articles, written from multiple verified sources, followed by a short Daily U.S. Brief.</td></tr>
      {''.join(rows)}
      {brief_block}
      <tr><td align="center" style="padding:14px 32px 32px 32px;">
        <table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>
          <td style="background-color:{GREEN};border-radius:999px;">
            <a href="{edition_url}" style="display:inline-block;padding:12px 24px;font-family:{SANS};font-size:15px;line-height:20px;font-weight:700;color:#FFFFFF;text-decoration:none;">Read the full edition</a>
          </td></tr></table>
      </td></tr>
      <tr><td style="padding:20px 32px 24px 32px;background-color:{GREEN_SOFT};border-top:1px solid {LINE};font-family:{SANS};font-size:12.5px;line-height:19px;color:{MUTED};">
        {E(FOOT_NOTE).replace('postedweekly.com/news', '<a href="' + BASE + '/news/" style="color:' + GREEN + ';text-decoration:underline;">postedweekly.com/news</a>')}
        <br><a href="mailto:sgllegado@gmail.com?subject=unsubscribe" style="color:{GREEN};text-decoration:underline;">Unsubscribe</a>
        <br><span style="color:{MUTED};">{ADDRESS}</span>
      </td></tr>
    </table>
  </td></tr>
</table>
</body>
</html>
"""


def render_text(ed):
    d = ed["date"]
    out = ["POSTED WEEKLY - MORNING BRIEF", long_date(d), ""]
    out += ["Today's original Posted Weekly articles, written from multiple verified sources, followed by a short Daily U.S. Brief.", ""]
    for n, a in enumerate(ed["articles"], 1):
        out += [f"{n}. {a['headline']}", short_deck(a), f"Read the full article: {BASE}/news/{a['slug']}.html", ""]
    if ed.get("briefs"):
        out += ["DAILY U.S. BRIEF", ""]
        for b in ed["briefs"]:
            if b.get("slug") and b.get("sections"):
                out += [f"- {b['title']}", f"  {b.get('summary','')}", f"  Read the full story: {BASE}/news/{b['slug']}.html", ""]
            else:
                out += [f"- {b['title']}", f"  {b.get('summary','')}", f"  Source: {b.get('source','original report')} - {b['url']}", ""]
    out += [f"Read the full edition: {BASE}/news/{d}.html", "", "--",
            FOOT_NOTE, ADDRESS.replace("\u00b7", "\u00b7"), ""]
    return "\n".join(out)


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    out = DEFAULT_OUT
    if "--out" in argv:
        out = argv[argv.index("--out") + 1]
        args = [a for a in args if a != out]
    if args:
        date = args[0]
    else:
        dates = sorted(f[:-5] for f in os.listdir(DATA) if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.json", f))
        date = dates[-1]
    with open(os.path.join(DATA, f"{date}.json"), encoding="utf-8") as f:
        ed = json.load(f)
    if "articles" not in ed:
        sys.exit(f"{date}: legacy edition format without 'articles'; email builder supports v2 editions only")
    os.makedirs(out, exist_ok=True)
    html_path = os.path.join(out, f"{date}.html")
    txt_path = os.path.join(out, f"{date}.txt")
    meta_path = os.path.join(out, f"{date}.meta.json")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(render_html(ed))
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(render_text(ed))
    meta = {"date": date, "subject": subject_for(ed), "html": html_path, "text": txt_path,
            "edition_url": f"{BASE}/news/{date}.html", "articles": len(ed["articles"]),
            "briefs": len(ed.get("briefs", []))}
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)
    print(json.dumps(meta, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1:])
