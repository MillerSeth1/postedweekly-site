#!/usr/bin/env python3
"""Append one row to the morning-brief send log.

Usage:
    python3 news/log_send.py YYYY-MM-DD EMAIL RESEND_ID STATUS
    python3 news/log_send.py --update YYYY-MM-DD EMAIL STATUS   # e.g. delivered/bounced

STATUS is the Resend last_event (sent, delivered, bounced, complained, failed...).
Log: /workspace/sgl-legado/blog-service/news-email/send-log.csv (date,email,resend_id,status)
"""
import csv
import os
import sys

LOG = "/workspace/sgl-legado/blog-service/news-email/send-log.csv"
FIELDS = ["date", "email", "resend_id", "status"]


def read():
    if not os.path.exists(LOG):
        return []
    with open(LOG, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(rows):
    with open(LOG, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)


def main(a):
    rows = read()
    if a and a[0] == "--update":
        _, date, email, status = a
        hit = False
        for r in rows:
            if r["date"] == date and r["email"].lower() == email.lower():
                r["status"] = status
                hit = True
        if not hit:
            sys.exit("no matching log row")
    else:
        date, email, rid, status = a
        rows.append({"date": date, "email": email.lower(), "resend_id": rid, "status": status})
    write(rows)
    print(open(LOG).read())


if __name__ == "__main__":
    main(sys.argv[1:])
