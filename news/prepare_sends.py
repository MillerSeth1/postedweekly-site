#!/usr/bin/env python3
"""List who still needs today's morning brief, one Resend payload per subscriber.

Usage:
    python3 news/prepare_sends.py [YYYY-MM-DD] [--only EMAIL]

Reads  news-email/YYYY-MM-DD.{html,txt,meta.json} (from news/build_email.py),
       /workspace/sgl-legado/blog-service/news-subscribers.csv (status=active only),
       /workspace/sgl-legado/blog-service/news-email/send-log.csv (skips anyone
       already logged as sent/delivered for that date, so reruns never double-send).
Writes news-email/YYYY-MM-DD.sends.json: a list of ready-to-use send-email payloads,
       ONE recipient each (never a shared To/CC). Prints the count and recipients.
"""
import csv
import json
import os
import sys

OUT = "/workspace/sgl-legado/blog-service/news-email"
SUBS = "/workspace/sgl-legado/blog-service/news-subscribers.csv"
LOG = os.path.join(OUT, "send-log.csv")
DONE = {"sent", "delivered", "queued", "scheduled"}


def main():
    argv = sys.argv[1:]
    only = None
    if "--only" in argv:
        i = argv.index("--only")
        only = argv[i + 1].strip().lower()
        del argv[i:i + 2]
    if argv:
        date = argv[0]
    else:
        date = json.load(open("/workspace/sgl-legado/postedweekly-site/news/editions.json"))["latest"]
    meta = json.load(open(os.path.join(OUT, f"{date}.meta.json"), encoding="utf-8"))
    html = open(meta["html"], encoding="utf-8").read()
    text = open(meta["text"], encoding="utf-8").read()

    already = set()
    if os.path.exists(LOG):
        with open(LOG, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["date"] == date and r["status"].strip().lower() in DONE:
                    already.add(r["email"].strip().lower())

    payloads, skipped = [], []
    seen = set()
    with open(SUBS, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            email = r["email"].strip().lower()
            if r.get("status", "").strip().lower() != "active" or email in seen:
                continue
            seen.add(email)
            if only and email != only:
                continue
            if email in already:
                skipped.append(email)
                continue
            payloads.append({
                "to": [email],
                "from": "Posted Weekly <hello@postedweekly.com>",
                "replyTo": ["sgllegado@gmail.com"],
                "subject": meta["subject"],
                "html": html,
                "text": text,
                "headers": {"List-Unsubscribe": "<mailto:sgllegado@gmail.com?subject=unsubscribe>"},
                "tags": [{"name": "campaign", "value": "morning-brief"}, {"name": "edition", "value": date}],
                "idempotencyKey": f"morning-brief-{date}-{email}",
            })
    path = os.path.join(OUT, f"{date}.sends.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payloads, f, indent=2, ensure_ascii=False)
    print(json.dumps({"date": date, "subject": meta["subject"], "to_send": [p["to"][0] for p in payloads],
                      "already_sent": skipped, "payload_file": path}, indent=2))


if __name__ == "__main__":
    main()
