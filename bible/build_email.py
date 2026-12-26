#!/usr/bin/env python3
"""Build the Posted Weekly Bible study email for one study.

Usage:
    python3 bible/build_email.py <slug> [--out DIR]

Reads   bible/data/<slug>.json (the same file that builds the web page).
Writes  DIR/<slug>.html, DIR/<slug>.txt and DIR/<slug>.meta.json
        (DIR defaults to /workspace/sgl-legado/blog-service/bible-email, which is
        outside the GitHub Pages site, so the email is never published).
Prints  a JSON summary with the subject line and output paths.
"""
import html
import json
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import word_help
from urllib.parse import quote

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
DEFAULT_OUT = "/workspace/sgl-legado/blog-service/bible-email"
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
E = html.escape

ADDRESS = "SGL Legado, LLC \u00b7 4539 N 22nd St, Ste R, Phoenix, AZ 85016"
FOOT_NOTE = "You're getting this because you asked to receive each new Posted Weekly Bible study. To stop, reply 'unsubscribe'."


def label(s):
    if s.get("standalone"):
        return s.get("label") or f"{s['series']} \u00b7 Week {int(s['week'])}"
    return f"{s['series']} \u00b7 {s['book']}, Study {int(s['study'])}"


def subject_for(s):
    return f"Posted Weekly Bible Study: {s['title'].strip()}"


def excerpt(s, n=3):
    return s["intro"]["paragraphs"][:n]


def button(url, text):
    return f"""<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:0 auto;"><tr>
          <td align="center" bgcolor="{GREEN}" style="background-color:{GREEN};border-radius:999px;">
            <a href="{url}" style="display:inline-block;padding:16px 34px;font-family:{SANS};font-size:18px;line-height:22px;font-weight:700;color:#FFFFFF;text-decoration:none;">{text} &rarr;</a>
          </td></tr></table>"""


def key_verse(s):
    """Return (ref, [(number label, exact KJV text)]) for the study's key verse(s)."""
    kv = s["key_verse"]
    vm = {(v.get("chapter", 1), int(v["n"])): v["text"] for v in s["verses"]}
    multi = len({v.get("chapter", 1) for v in s["verses"]}) > 1
    out = []
    for r in kv["verses"]:
        ch, n = int(r["chapter"]), int(r["n"])
        out.append((f"{ch}:{n}" if multi else f"{n}", vm[(ch, n)]))
    return kv["ref"], out


def key_verse_html(s):
    ref, vs = key_verse(s)
    lines = "\n            ".join(
        f'<p style="margin:0 0 6px 0;font-family:{SERIF};font-style:italic;font-size:20px;line-height:30px;color:{GREEN_DARK};"><sup style="font-family:{SANS};font-style:normal;font-size:11px;font-weight:700;color:{TERRA};padding-right:5px;">{num}</sup>{E(text)}</p>'
        for num, text in vs)
    label_ = "Key verses" if len(vs) > 1 else "Key verse"
    return f"""<div style="font-family:{SANS};font-size:12px;line-height:16px;letter-spacing:1.2px;text-transform:uppercase;color:{TERRA};font-weight:700;margin:0 0 8px 0;">{label_}</div>
            {lines}
            <p style="margin:6px 0 0 0;font-family:{SANS};font-size:14px;line-height:20px;font-weight:600;color:{GREEN};">{E(ref)} (KJV)</p>"""


def read_ahead(s):
    """Daily read-ahead plan for the next passage: list of (label, ref, url)."""
    ra = s.get("read_ahead") or {}
    passage = ra.get("passage") or (s.get("next") or {}).get("passage")
    if not passage:
        return None, []
    d0 = datetime.date.fromisoformat(s["date"])
    out = []
    for i, day in enumerate(ra.get("days") or [{"ref": passage}]):
        if day.get("date"):
            dd = datetime.date.fromisoformat(day["date"])
            lab = f"{dd.strftime('%A, %B')} {dd.day}"
        elif day.get("label"):
            lab = day["label"]
        else:
            lab = f"Day {i + 1}"
        url = "https://www.biblegateway.com/passage/?search=" + quote(day["ref"].replace("\u2013", "-")) + "&version=KJV"
        out.append((lab, day["ref"], url))
    return passage, out


def h2(text):
    return f'<h2 style="margin:0 0 8px 0;font-family:{SERIF};font-size:22px;line-height:28px;font-weight:600;color:{GREEN_DARK};">{text}</h2>'


def reflect_html(s):
    r = s["reflect"]
    li = 'margin:0 0 10px 0;font-family:%s;font-size:15.5px;line-height:24px;color:%s;' % (SANS, INK)
    heart = "\n".join(f'              <li style="{li}">{E(q)}</li>' for q in r["heart_questions"])
    practices = "\n".join(f'              <li style="{li}">{E(q)}</li>' for q in r["practices"])
    ref, vs = key_verse(s)
    mem = "\n            ".join(
        f'<p style="margin:0 0 6px 0;font-family:{SERIF};font-style:italic;font-size:19px;line-height:29px;color:{GREEN_DARK};"><sup style="font-family:{SANS};font-style:normal;font-size:11px;font-weight:700;color:{TERRA};padding-right:5px;">{num}</sup>{E(text)}</p>'
        for num, text in vs)
    encourage = r.get("memory_encouragement") or "Try to memorize this verse this week."
    passage, days = read_ahead(s)
    read = ""
    if days:
        items = "\n".join(
            f'              <li style="{li}"><strong style="color:{GREEN};">{E(lab)}:</strong> <a href="{E(url)}" style="color:{GREEN_DARK};">{E(rf)}</a></li>'
            for lab, rf, url in days)
        read = f"""
            <div style="margin:22px 0 0 0;">
            {h2("Read ahead before the next study")}
            <p style="margin:0 0 8px 0;font-family:{SANS};font-size:14px;line-height:21px;color:{MUTED};">Our next study is {E(passage)}. Each reference opens the King James Version.</p>
            <ul style="margin:0;padding:0 0 0 20px;">
{items}
            </ul>
            </div>"""
    return f"""<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:#FFFFFF;border:1px solid {LINE};">
          <tr><td style="padding:20px 22px 18px 22px;">
            {h2(E(r.get("heading") or "Reflect on Your Life"))}
            <h3 style="margin:14px 0 8px 0;font-family:{SANS};font-size:13px;line-height:18px;letter-spacing:1.2px;text-transform:uppercase;color:{TERRA};font-weight:700;">Look at your heart</h3>
            <ol style="margin:0;padding:0 0 0 22px;">
{heart}
            </ol>
            <h3 style="margin:16px 0 8px 0;font-family:{SANS};font-size:13px;line-height:18px;letter-spacing:1.2px;text-transform:uppercase;color:{TERRA};font-weight:700;">Live it this week</h3>
            <ul style="margin:0;padding:0 0 0 22px;">
{practices}
            </ul>
            <h3 style="margin:16px 0 8px 0;font-family:{SANS};font-size:13px;line-height:18px;letter-spacing:1.2px;text-transform:uppercase;color:{TERRA};font-weight:700;">Memory verse</h3>
            <div style="background-color:{GREEN_SOFT};border-left:4px solid {GREEN};padding:14px 18px 12px 18px;">
            {mem}
            <p style="margin:6px 0 0 0;font-family:{SANS};font-size:14px;line-height:20px;font-weight:600;color:{GREEN};">{E(ref)} (KJV)</p>
            </div>
            <p style="margin:8px 0 0 0;font-family:{SANS};font-size:14.5px;line-height:22px;color:{INK};">{E(encourage)}</p>
            <h3 style="margin:18px 0 8px 0;font-family:{SANS};font-size:13px;line-height:18px;letter-spacing:1.2px;text-transform:uppercase;color:{TERRA};font-weight:700;">Prayer</h3>
            <p style="margin:0;font-family:{SERIF};font-style:italic;font-size:17.5px;line-height:27px;color:{INK};">{E(s["prayer"])}</p>{read}
          </td></tr>
        </table>"""


def render_html(s):
    url = f"{BASE}/bible/{s['slug']}.html"
    subject = subject_for(s)
    intro = "\n".join(
        f'            <p style="margin:0 0 16px 0;font-family:{SANS};font-size:16px;line-height:26px;color:{INK};">{E(p)}</p>'
        for p in excerpt(s))
    return f"""<!DOCTYPE html>
<html lang="en" xmlns="http://www.w3.org/1999/xhtml">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="x-apple-disable-message-reformatting">
<meta name="color-scheme" content="light">
<meta name="supported-color-schemes" content="light">
<title>{E(subject)}</title>
</head>
<body style="margin:0;padding:0;background-color:{PAPER2};-webkit-text-size-adjust:100%;">
<div style="display:none;max-height:0;overflow:hidden;mso-hide:all;font-size:1px;line-height:1px;color:{PAPER2};">{E(label(s))} &middot; {E(s['passage'])} (King James Version)</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:{PAPER2};">
  <tr><td align="center" style="padding:24px 8px;">
    <table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0" style="width:100%;max-width:600px;background-color:{PAPER};border:1px solid {LINE};">
      <tr><td style="padding:26px 32px 18px 32px;border-bottom:3px solid {GREEN};">
        <div style="font-family:{SERIF};font-size:30px;line-height:34px;font-weight:600;color:{GREEN_DARK};letter-spacing:-0.3px;">
          <span style="display:inline-block;width:11px;height:11px;border-radius:50%;background-color:{TERRA};margin-right:9px;vertical-align:middle;"></span><a href="{BASE}/bible/" style="color:{GREEN_DARK};text-decoration:none;">Posted Weekly</a></div>
        <div style="font-family:{SANS};font-size:13px;line-height:18px;letter-spacing:1.4px;text-transform:uppercase;color:{TERRA};font-weight:700;margin-top:8px;">Bible Study</div>
      </td></tr>
      <tr><td style="padding:26px 32px 0 32px;">
        <div style="font-family:{SANS};font-size:12px;line-height:16px;letter-spacing:1.2px;text-transform:uppercase;color:{GREEN};font-weight:700;">{E(label(s))}</div>
        <h1 style="margin:8px 0 10px 0;font-family:{SERIF};font-size:30px;line-height:36px;font-weight:600;color:{GREEN_DARK};"><a href="{url}" style="color:{GREEN_DARK};text-decoration:none;">{E(s['title'])}</a></h1>
        <p style="margin:0;font-family:{SERIF};font-size:18px;line-height:27px;color:{MUTED};">{E(s['deck'])}</p>
      </td></tr>
      <tr><td style="padding:22px 32px 0 32px;">
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:{GREEN_SOFT};border-left:4px solid {GREEN};">
          <tr><td style="padding:20px 22px 14px 22px;">
            {key_verse_html(s)}
          </td></tr>
        </table>
      </td></tr>
      <tr><td style="padding:22px 32px 0 32px;">
        {word_help.email_html(s, 4)}
      </td></tr>
      <tr><td style="padding:26px 32px 0 32px;">
        <h2 style="margin:0 0 12px 0;font-family:{SERIF};font-size:23px;line-height:29px;font-weight:600;color:{GREEN_DARK};">{E(s['intro']['heading'])}</h2>
{intro}
      </td></tr>
      <tr><td align="center" style="padding:8px 32px 28px 32px;">
        {button(url, "Read the full study")}
      </td></tr>
      <tr><td style="padding:0 32px 28px 32px;">
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:#FFFFFF;border:1px solid {LINE};">
          <tr><td style="padding:20px 22px 10px 22px;">
            {reflect_html(s)}
          </td></tr>
        </table>
      </td></tr>
      <tr><td align="center" style="padding:0 32px 30px 32px;">
        {button(url, "Read the full study")}
      </td></tr>
      <tr><td style="padding:20px 32px 24px 32px;background-color:{GREEN_SOFT};border-top:1px solid {LINE};font-family:{SANS};font-size:12.5px;line-height:19px;color:{MUTED};">
        {E(FOOT_NOTE)}<br>
        <a href="{BASE}/bible/" style="color:{GREEN};text-decoration:underline;">postedweekly.com/bible</a><br>
        <span style="color:{MUTED};">{ADDRESS}</span>
      </td></tr>
    </table>
  </td></tr>
</table>
</body>
</html>
"""


def render_text(s):
    url = f"{BASE}/bible/{s['slug']}.html"
    ref, vs = key_verse(s)
    out = ["POSTED WEEKLY - BIBLE STUDY", label(s), "", s["title"], "", f"{s['passage']} (King James Version)", "",
           "KEY VERSE" if len(vs) == 1 else "KEY VERSES", ""]
    for num, text in vs:
        out.append(f"{num} {text}")
    out += [f"({ref}, KJV)"]
    out += [""] + word_help.email_text(s, 4)
    out += ["", s["intro"]["heading"].upper(), ""]
    for p in excerpt(s):
        out += [p, ""]
    r = s["reflect"]
    out += [f"Read the full study: {url}", "", (r.get("heading") or "Reflect on Your Life").upper(), "", "LOOK AT YOUR HEART", ""]
    for i, q in enumerate(r["heart_questions"], 1):
        out.append(f"{i}. {q}")
    out += ["", "LIVE IT THIS WEEK", ""]
    for q in r["practices"]:
        out.append(f"- {q}")
    out += ["", "MEMORY VERSE", ""]
    for num, text in vs:
        out.append(f"{num} {text}")
    out += [f"({ref}, KJV)", r.get("memory_encouragement") or "Try to memorize this verse this week.", "", "PRAYER", "", s["prayer"]]
    passage, days = read_ahead(s)
    if days:
        out += ["", f"READ AHEAD BEFORE THE NEXT STUDY ({passage})", ""]
        for lab, rf, link in days:
            out.append(f"{lab}: {rf} ({link})")
    out += ["", f"Read the full study: {url}", "", "--", FOOT_NOTE, ADDRESS, ""]
    return "\n".join(out)


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    out = DEFAULT_OUT
    if "--out" in argv:
        out = argv[argv.index("--out") + 1]
        args = [a for a in args if a != out]
    if len(args) != 1:
        sys.exit(__doc__)
    slug = args[0].replace(".json", "")
    slug = os.path.basename(slug)
    with open(os.path.join(DATA, f"{slug}.json"), encoding="utf-8") as f:
        s = json.load(f)
    os.makedirs(out, exist_ok=True)
    html_path = os.path.join(out, f"{slug}.html")
    txt_path = os.path.join(out, f"{slug}.txt")
    meta_path = os.path.join(out, f"{slug}.meta.json")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(render_html(s))
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(render_text(s))
    meta = {"slug": slug, "subject": subject_for(s), "html": html_path, "text": txt_path,
            "study_url": f"{BASE}/bible/{slug}.html", "label": label(s),
            "from": "Posted Weekly <hello@postedweekly.com>", "reply_to": "sgllegado@gmail.com"}
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)
    print(json.dumps(meta, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1:])
