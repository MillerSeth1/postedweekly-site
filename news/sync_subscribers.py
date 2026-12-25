#!/usr/bin/env python3
"""Sync the Posted Weekly email subscriber lists (morning news brief and Bible study)
from Gmail notification exports.

The Gmail inbox (sgllegado@gmail.com) is read through the Gmail connector, not by
this script. The routine saves what the connector returns as JSON files and
passes them in here. See /workspace/sgl-legado/blog-service/news-email/README.md
and bible/STYLE.md.

Usage:
    python3 news/sync_subscribers.py --signups FILE [--unsubs FILE] [--dry-run]

FILE may be the connector's raw search_emails result ({"messages": [...]}), a bare
list of message objects, or a list of read_email results. Each message may carry
"subject", "snippet", "body", "from", "date" and "labelIds".

Lists (both use email,subscribed_at,source,status):
    news   /workspace/sgl-legado/blog-service/news-subscribers.csv   daily morning news brief
    bible  /workspace/sgl-legado/blog-service/bible-subscribers.csv  Bible study, Sundays & Wednesdays

--signups : FormSubmit notifications (search: from:formsubmit.co in:anywhere).
            Since Dec 24, 2026 the sign-up box sends a "lists" field, e.g.
            "lists: news,bible". The address is added to each list named there.
            A sign-up with no "lists" field (older notifications) counts as news only.
            Skipped: "Action Required: Activate FormSubmit" emails, subjects
            starting with "TEST", test addresses (example.com, +test, pw-...test...),
            duplicates (case-insensitive). An address already marked unsubscribed
            on a list is NOT re-activated automatically (it is reported instead).
--unsubs  : replies to a brief or a Bible study email. Which list a reply belongs
            to is decided from the subject and the quoted original:
              reply to a "Posted Weekly Bible Study" email  -> Bible list
              reply to a "Posted Weekly Morning Brief" email -> news list
            If the reply says "all" (e.g. "unsubscribe from all", "remove me from
            everything"), the sender is removed from both lists. If the list
            cannot be identified, the sender is removed from whichever list(s)
            they are on and the case is reported under "unsub_list_unknown".

Writes the CSVs in place (unless --dry-run) and prints a JSON summary.
"""
import argparse
import csv
import datetime as dt
import html
import json
import os
import re
import sys

LISTS = {
    "news": "/workspace/sgl-legado/blog-service/news-subscribers.csv",
    "bible": "/workspace/sgl-legado/blog-service/bible-subscribers.csv",
}
FIELDS = ["email", "subscribed_at", "source", "status"]
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
TEST_MARKERS = ("example.com", "example.org", "example.net", "test@", "+test", "pw-news-signup",
                "pw-morning-brief-signup-test", "pw-bible-signup", "pw-signup-test")
QUOTE_START = re.compile(r"^(On .{5,200}wrote:|-{2,}\s*Original Message|From:\s|Sent from my|>)", re.I | re.M)
UNSUB_RE = re.compile(r"\b(unsubscribe|unsub|remove me|remove|stop sending|opt[ -]?out|take me off)\b", re.I)
ALL_RE = re.compile(r"\b(all|everything|both)\b", re.I)
LISTS_FIELD_RE = re.compile(r"\blists\b[\s:|\t]*((?:news|bible)(?:\s*,\s*(?:news|bible))*)", re.I)


def load_messages(path):
    if not path:
        return []
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict):
        for key in ("messages", "emails", "results", "threads"):
            if key in data:
                data = data[key]
                break
        else:
            data = [data]
    out = []
    for m in data:
        if isinstance(m, dict) and "messages" in m and "subject" not in m:  # thread objects
            out.extend(x for x in m["messages"] if isinstance(x, dict))
        elif isinstance(m, dict):
            out.append(m)
    return out


def text_of(m):
    parts = [m.get("subject") or "", m.get("snippet") or "", m.get("body") or ""]
    return html.unescape("\n".join(parts))


def phoenix_iso(value):
    if value:
        try:
            t = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
            if t.tzinfo is None:
                t = t.replace(tzinfo=dt.timezone.utc)
            return t.astimezone(dt.timezone(dt.timedelta(hours=-7))).isoformat(timespec="seconds")
        except ValueError:
            pass
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=-7))).isoformat(timespec="seconds")


def read_csv(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    tmp = path + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDS})
    os.replace(tmp, path)


def sender_email(m):
    frm = m.get("from") or m.get("sender") or ""
    found = EMAIL_RE.findall(frm)
    return found[0].lower() if found else ""


def split_quote(m):
    """Return (own reply text, quoted original text)."""
    body = html.unescape(m.get("body") or m.get("snippet") or "")
    q = QUOTE_START.search(body)
    own, quoted = (body[: q.start()], body[q.start():]) if q else (body, "")
    own = "\n".join(l for l in own.splitlines() if not l.lstrip().startswith(">"))
    return own, quoted


def signup_lists(blob):
    """Lists chosen in a FormSubmit notification; no 'lists' field means news only."""
    m = LISTS_FIELD_RE.search(blob)
    if not m:
        return ["news"], False
    chosen = []
    for part in m.group(1).lower().split(","):
        part = part.strip()
        if part in LISTS and part not in chosen:
            chosen.append(part)
    return chosen, True


def reply_list(m):
    """Which list a reply belongs to: 'bible', 'news', or None if unclear."""
    subject = (m.get("subject") or "").lower()
    _, quoted = split_quote(m)
    for text in (subject, quoted.lower(), html.unescape(m.get("snippet") or "").lower()):
        b = "bible study" in text
        n = "morning brief" in text or "morning news brief" in text
        if b and not n:
            return "bible"
        if n and not b:
            return "news"
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--signups")
    ap.add_argument("--unsubs")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    rows = {k: read_csv(p) for k, p in LISTS.items()}
    by_email = {k: {r["email"].strip().lower(): r for r in rows[k]} for k in LISTS}
    summary = {"added": {"news": [], "bible": []}, "duplicates": {"news": [], "bible": []},
               "skipped_tests": [], "skipped_other": [],
               "previously_unsubscribed": {"news": [], "bible": []},
               "unsubscribed": {"news": [], "bible": []}, "unsub_list_unknown": []}

    for m in load_messages(a.signups):
        subject = (m.get("subject") or "").strip()
        if subject.lower().startswith("action required"):
            summary["skipped_other"].append({"subject": subject, "reason": "activation email"})
            continue
        if subject.upper().startswith("TEST"):
            summary["skipped_tests"].append(subject)
            continue
        blob = text_of(m)
        if "formsubmit" not in (m.get("from") or "").lower() and "submitted your form" not in blob.lower():
            summary["skipped_other"].append({"subject": subject, "reason": "not a FormSubmit notification"})
            continue
        # Prefer the address in the subject ("New Posted Weekly signup (news,bible): x@y"), else the email field.
        cands = EMAIL_RE.findall(subject) or EMAIL_RE.findall(blob)
        cands = [c for c in cands if c.lower() not in ("sgllegado@gmail.com", "hello@postedweekly.com")
                 and "formsubmit" not in c.lower()]
        if not cands:
            summary["skipped_other"].append({"subject": subject, "reason": "no email found"})
            continue
        email = cands[0].strip().lower()
        if any(t in email for t in TEST_MARKERS):
            summary["skipped_tests"].append(email)
            continue
        chosen, has_field = signup_lists(blob)
        if has_field and not chosen:
            summary["skipped_other"].append({"subject": subject, "reason": "empty lists field"})
            continue
        for lst in chosen:
            if email in by_email[lst]:
                if by_email[lst][email].get("status", "").lower() == "unsubscribed":
                    summary["previously_unsubscribed"][lst].append(email)
                else:
                    summary["duplicates"][lst].append(email)
                continue
            row = {"email": email, "subscribed_at": phoenix_iso(m.get("date")), "source": "formsubmit", "status": "active"}
            rows[lst].append(row)
            by_email[lst][email] = row
            summary["added"][lst].append(email)

    for m in load_messages(a.unsubs):
        sender = sender_email(m)
        if not sender:
            continue
        own, _ = split_quote(m)
        own_all = (m.get("subject") or "") + "\n" + own
        if not UNSUB_RE.search(own_all):
            continue
        if ALL_RE.search(own):
            targets = ["news", "bible"]
        else:
            lst = reply_list(m)
            if lst:
                targets = [lst]
            else:
                targets = [k for k in LISTS if sender in by_email[k]]
                if targets:
                    summary["unsub_list_unknown"].append({"email": sender, "subject": m.get("subject"), "removed_from": targets})
        for lst in targets:
            row = by_email[lst].get(sender)
            if row and row.get("status", "").lower() != "unsubscribed":
                row["status"] = "unsubscribed"
                summary["unsubscribed"][lst].append(sender)

    if not a.dry_run:
        for k, p in LISTS.items():
            write_csv(p, rows[k])
    summary["active_total"] = {k: sum(1 for r in rows[k] if r.get("status", "").strip().lower() == "active") for k in LISTS}
    summary["dry_run"] = a.dry_run
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
