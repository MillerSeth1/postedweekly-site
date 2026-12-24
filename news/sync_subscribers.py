#!/usr/bin/env python3
"""Sync the Posted Weekly morning-brief subscriber list from Gmail notification exports.

The Gmail inbox (sgllegado@gmail.com) is read through the Gmail connector, not by
this script. The daily routine saves what the connector returns as JSON files and
passes them in here. See /workspace/sgl-legado/blog-service/news-email/README.md.

Usage:
    python3 news/sync_subscribers.py --signups FILE [--unsubs FILE] [--dry-run]

FILE may be the connector's raw search_emails result ({"messages": [...]}), a bare
list of message objects, or a list of read_email results. Each message may carry
"subject", "snippet", "body", "from", "date" and "labelIds".

--signups : FormSubmit notifications (search: from:formsubmit.co in:anywhere).
            Each real sign-up is appended with source=formsubmit, status=active.
            Skipped: "Action Required: Activate FormSubmit" emails, subjects
            starting with "TEST", any @example.com / test address, duplicates
            (case-insensitive). An address already marked unsubscribed is NOT
            re-activated automatically (it is reported instead).
--unsubs  : replies to a brief (search e.g.
            in:anywhere ("Posted Weekly Morning Brief" OR subject:unsubscribe OR subject:remove) newer_than:7d).
            A message whose sender is on the list and whose own text (quoted
            original removed) or subject asks to unsubscribe/remove sets
            status=unsubscribed.

Writes the CSV in place (unless --dry-run) and prints a JSON summary.
"""
import argparse
import csv
import datetime as dt
import html
import json
import os
import re
import sys

CSV_PATH = "/workspace/sgl-legado/blog-service/news-subscribers.csv"
FIELDS = ["email", "subscribed_at", "source", "status"]
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
TEST_MARKERS = ("example.com", "example.org", "example.net", "test@", "+test", "pw-news-signup", "pw-morning-brief-signup-test")
QUOTE_START = re.compile(r"^(On .{5,200}wrote:|-{2,}\s*Original Message|From:\s|Sent from my|>)", re.I | re.M)
UNSUB_RE = re.compile(r"\b(unsubscribe|unsub|remove me|remove|stop sending|opt[ -]?out|take me off)\b", re.I)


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


def read_csv():
    if not os.path.exists(CSV_PATH):
        return []
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(rows):
    tmp = CSV_PATH + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDS})
    os.replace(tmp, CSV_PATH)


def sender_email(m):
    frm = m.get("from") or m.get("sender") or ""
    found = EMAIL_RE.findall(frm)
    return found[0].lower() if found else ""


def own_text(m):
    """Subject plus the reply body with the quoted original brief cut off."""
    body = html.unescape(m.get("body") or m.get("snippet") or "")
    q = QUOTE_START.search(body)
    if q:
        body = body[: q.start()]
    # Drop quoted lines and the footer sentence if it survived.
    body = "\n".join(l for l in body.splitlines() if not l.lstrip().startswith(">"))
    return (m.get("subject") or "") + "\n" + body


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--signups")
    ap.add_argument("--unsubs")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    rows = read_csv()
    by_email = {r["email"].strip().lower(): r for r in rows}
    summary = {"added": [], "duplicates": [], "skipped_tests": [], "skipped_other": [],
               "previously_unsubscribed": [], "unsubscribed": []}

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
        # Prefer the address in the subject ("New morning brief signup: x@y"), else the email field.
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
        if email in by_email:
            if by_email[email].get("status", "").lower() == "unsubscribed":
                summary["previously_unsubscribed"].append(email)
            else:
                summary["duplicates"].append(email)
            continue
        row = {"email": email, "subscribed_at": phoenix_iso(m.get("date")), "source": "formsubmit", "status": "active"}
        rows.append(row)
        by_email[email] = row
        summary["added"].append(email)

    for m in load_messages(a.unsubs):
        sender = sender_email(m)
        if not sender or sender not in by_email:
            continue
        if UNSUB_RE.search(own_text(m)):
            row = by_email[sender]
            if row.get("status", "").lower() != "unsubscribed":
                row["status"] = "unsubscribed"
                summary["unsubscribed"].append(sender)

    if not a.dry_run:
        write_csv(rows)
    summary["active_total"] = sum(1 for r in rows if r.get("status", "").strip().lower() == "active")
    summary["dry_run"] = a.dry_run
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
