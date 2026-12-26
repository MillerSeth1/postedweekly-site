#!/usr/bin/env python3
"""Build the Posted Weekly Discovery Bible Study email for one study.

Usage:
    python3 bible/build_discovery_email.py <slug> [--out DIR]

Reads   bible/discovery/data/<slug>.json
Writes  DIR/<slug>.html, DIR/<slug>.txt and DIR/<slug>.meta.json
        (DIR defaults to /workspace/sgl-legado/blog-service/bible-email/discovery,
        outside the GitHub Pages site, so the email is never published).
This script only builds the email. It does not send it.
"""
import html
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import word_help

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "discovery", "data")
DEFAULT_OUT = "/workspace/sgl-legado/blog-service/bible-email/discovery"
BASE = "https://postedweekly.com"

PAPER = "#FAF8F4"
PAPER2 = "#F3EFE7"
GREEN = "#1F5143"
GREEN_DARK = "#163B30"
TEAL = "#1A6B73"
TERRA = "#B8613F"
INK = "#1E2320"
MUTED = "#5E6661"
LINE = "#E3DDD2"
SERIF = "'Newsreader','Iowan Old Style','Palatino Linotype',Palatino,Georgia,'Times New Roman',serif"
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
E = html.escape

ADDRESS = "SGL Legado, LLC \u00b7 4539 N 22nd St, Ste R, Phoenix, AZ 85016"
FOOT_NOTE = "You're getting this because you asked to receive each new Posted Weekly Bible study. To stop, reply 'unsubscribe'."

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
DISCOVER = [
    "Read the passage out loud.",
    "Retell the passage in your own words.",
    "What does this passage say about God?",
    "What does this passage say about people?",
]
MULTIPLY = [
    "What must you do to obey this passage? Use \"I will\" statements.",
    "Who can you share this week's passage with?",
]


def subject_for(s):
    return f"Discovery Bible Study: {s['title']}"


def button(url, text):
    return (f'<a href="{url}" style="display:inline-block;background-color:{GREEN};color:#FFFFFF;'
            f'font-family:{SANS};font-size:16px;line-height:20px;font-weight:700;text-decoration:none;'
            f'padding:13px 24px;border-radius:999px;">{E(text)}</a>')


def qlist(items):
    return "".join(
        f'<li style="margin:0 0 8px 0;font-family:{SANS};font-size:16px;line-height:24px;color:{INK};">{E(x)}</li>'
        for x in items
    )


def box(title, inner):
    return f"""<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="border:2px solid {TEAL};margin:0 0 16px 0;">
  <tr><td style="padding:16px 18px 8px 18px;">
    <h2 style="margin:0 0 10px 0;font-family:{SANS};font-size:14px;line-height:18px;letter-spacing:1.6px;text-transform:uppercase;color:{TEAL};">{E(title)}</h2>
    {inner}
  </td></tr>
</table>"""


def passage_html(s):
    return "".join(
        f'<p style="margin:0 0 6px 0;font-family:{SERIF};font-size:16px;line-height:24px;color:{INK};"><sup style="font-family:{SANS};font-size:11px;color:{TEAL};font-weight:700;">{int(v["verse"])}</sup> {E(v["text"])}</p>'
        for v in s["verses"]
    )


def render_html(s):
    url = f"{BASE}/bible/discovery/{s['slug']}.html"
    subject = subject_for(s)
    later = ""
    if int(s["number"]) > 1:
        later = ('<p style="margin:8px 0;font-family:' + SANS + ';font-size:14px;font-weight:700;color:' + GREEN_DARK + ';">After the first week, also ask:</p>'
                 '<ol>' + qlist(CONNECT_LATER) + '</ol>')
    connect = box("Connect", "<ol style=\"margin:0;padding-left:22px;\">" + qlist(CONNECT) + "</ol>" + later)
    discover = box("Discover",
                   '<p style="margin:0 0 8px 0;font-family:' + SANS + ';font-size:16px;line-height:24px;font-weight:700;color:' + INK + ';">Read the passage out loud.</p>'
                   + f'<p style="margin:0 0 8px 0;font-family:{SANS};font-size:13px;font-weight:700;color:{TEAL};">{E(s["passage"])} (KJV)</p>'
                   + passage_html(s)
                   + '<ol start="2" style="margin:8px 0 0 0;padding-left:22px;">' + qlist(DISCOVER[1:]) + "</ol>")
    multiply = box("Multiply", '<ol style="margin:0;padding-left:22px;">' + qlist(MULTIPLY) + "</ol>")
    return f"""<!DOCTYPE html>
<html lang="en" xmlns="http://www.w3.org/1999/xhtml">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(subject)}</title>
</head>
<body style="margin:0;padding:0;background-color:{PAPER2};">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:{PAPER2};">
  <tr><td align="center" style="padding:24px 8px;">
    <table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0" style="width:100%;max-width:600px;background-color:{PAPER};border:1px solid {LINE};">
      <tr><td style="padding:26px 32px 18px 32px;border-bottom:3px solid {GREEN};">
        <div style="font-family:{SERIF};font-size:30px;line-height:34px;font-weight:600;color:{GREEN_DARK};">
          <span style="display:inline-block;width:11px;height:11px;border-radius:50%;background-color:{TERRA};margin-right:9px;vertical-align:middle;"></span><a href="{BASE}/bible/discovery/" style="color:{GREEN_DARK};text-decoration:none;">Posted Weekly</a></div>
        <div style="font-family:{SANS};font-size:13px;line-height:18px;letter-spacing:1.4px;text-transform:uppercase;color:{TEAL};font-weight:700;margin-top:8px;">Discovery Bible Study</div>
      </td></tr>
      <tr><td style="padding:26px 32px 0 32px;">
        <h1 style="margin:0 0 12px 0;font-family:{SERIF};font-size:30px;line-height:36px;font-weight:600;color:{GREEN_DARK};"><a href="{url}" style="color:{GREEN_DARK};text-decoration:none;">{E(s['title'])}</a></h1>
        <p style="margin:0 0 18px 0;font-family:{SERIF};font-size:18px;line-height:28px;color:{INK};">{E(s['intro'])}</p>
      </td></tr>
      <tr><td style="padding:0 32px 8px 32px;">
        {word_help.email_html(s, 4)}
        {connect}
        {discover}
        {multiply}
      </td></tr>
      <tr><td style="padding:4px 32px 8px 32px;">
        <h2 style="margin:0 0 8px 0;font-family:{SERIF};font-size:22px;color:{GREEN_DARK};">Closing prayer</h2>
        <p style="margin:0 0 18px 0;font-family:{SERIF};font-size:17px;line-height:26px;font-style:italic;color:{INK};">{E(s['prayer'])}</p>
      </td></tr>
      <tr><td align="center" style="padding:4px 32px 28px 32px;">
        {button(url, "Open the study")}
      </td></tr>
      <tr><td style="padding:20px 32px 24px 32px;background-color:#E7EFEA;border-top:1px solid {LINE};font-family:{SANS};font-size:12.5px;line-height:19px;color:{MUTED};">
        {E(FOOT_NOTE)}<br>
        <a href="{BASE}/bible/discovery/" style="color:{GREEN};text-decoration:underline;">postedweekly.com/bible/discovery</a><br>
        <span style="color:{MUTED};">{ADDRESS}</span>
      </td></tr>
    </table>
  </td></tr>
</table>
</body>
</html>
"""


def render_text(s):
    url = f"{BASE}/bible/discovery/{s['slug']}.html"
    out = ["POSTED WEEKLY - DISCOVERY BIBLE STUDY", "", s["title"], "", s["intro"], ""] + word_help.email_text(s, 4) + ["CONNECT", ""]
    for i, q in enumerate(CONNECT, 1):
        out.append(f"{i}. {q}")
    if int(s["number"]) > 1:
        out += ["", "After the first week, also ask:"]
        for q in CONNECT_LATER:
            out.append(f"- {q}")
    out += ["", "DISCOVER", "", "Read the passage out loud.", "", f"{s['passage']} (KJV)", ""]
    for v in s["verses"]:
        out.append(f"{v['verse']} {v['text']}")
    out += ["", "Retell the passage in your own words.", "What does this passage say about God?", "What does this passage say about people?", "", "MULTIPLY", ""]
    for q in MULTIPLY:
        out.append(f"- {q}")
    out += ["", "CLOSING PRAYER", "", s["prayer"], "", f"Open the study: {url}", "", "--", FOOT_NOTE, ADDRESS, ""]
    return "\n".join(out)


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    out = DEFAULT_OUT
    if "--out" in argv:
        out = argv[argv.index("--out") + 1]
        args = [a for a in args if a != out]
    if len(args) != 1:
        sys.exit(__doc__)
    slug = os.path.basename(args[0]).replace(".json", "")
    with open(os.path.join(DATA, f"{slug}.json"), encoding="utf-8") as f:
        s = json.load(f)
    os.makedirs(out, exist_ok=True)
    html_path = os.path.join(out, f"{slug}.html")
    txt_path = os.path.join(out, f"{slug}.txt")
    meta_path = os.path.join(out, f"{slug}.meta.json")
    open(html_path, "w", encoding="utf-8").write(render_html(s))
    open(txt_path, "w", encoding="utf-8").write(render_text(s))
    meta = {"slug": slug, "subject": subject_for(s), "html": html_path, "text": txt_path,
            "study_url": f"{BASE}/bible/discovery/{slug}.html", "label": "Discovery Bible Study",
            "from": "Posted Weekly <hello@postedweekly.com>", "reply_to": "sgllegado@gmail.com"}
    open(meta_path, "w", encoding="utf-8").write(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(meta, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1:])
