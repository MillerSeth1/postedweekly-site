# Discover the Bible: style guide and publishing steps

Discover the Bible is a separate weekly topic study from Posted Weekly. It is
not part of "Through the Bible", and it is not one of the standalone
verse-by-verse studies. The verse-by-verse studies stay the teaching itself.
This section uses the Connect, Discover, Multiply questions for personal
reflection or a group.

Added Dec 25, 2026, at Seth's request.

## Where it lives

- Index: `/bible/discovery/` (`bible/discovery/index.html`)
- Each study: `/bible/discovery/<slug>.html`
- Printable guide: `/bible/discovery/<slug>-guide.html`
- Study data: `bible/discovery/data/<slug>.json`
- Index of studies: `bible/discovery/studies.json`
- Feed: `bible/discovery/feed.xml`. The same items are also listed in `bible/feed.xml`.
- Builder: `bible/build_discovery.py`
- Email builder: `bible/build_discovery_email.py` (builds only; it does not send)

On `/bible/`, a separate card titled "Discover the Bible" sits below the
Through the Bible studies and the standalone studies. Its line reads:
"A weekly topic study for personal reflection or a group, using Connect, Discover, Multiply."
Through the Bible stays the main feature at the top of `/bible/`.

## Rules

All rules in `bible/STYLE.md` apply here too:

- Christian perspective only, including the teaching on creation, sexuality, marriage, and divorce.
- Accuracy: state only what Scripture says or what historic Christian teaching holds, and keep the two distinct.
- Quote Scripture only in the exact King James Version. Pull the text from `https://bible-api.com/<passage>?translation=kjv` and check it against a second public-domain KJV text.
- Original writing. Do not copy a commentary, sermon, or study guide.
- No politics, no invented quotes, no sales pitch.
- Gracious, reverent tone.

Discover the Bible is self-discovery. The page asks the bookmark questions.
It does not teach the passage verse by verse, and it does not answer the
questions for the reader.

## Page order

1. The topic title and passage reference, for example "The Birth of Christ: Luke 2:1–20 (KJV)".
2. A one-paragraph intro of 2 to 4 sentences on why this topic matters.
3. **Connect**, with the bookmark questions word for word:
   - What are you thankful for?
   - What is a stress or need in your life?
   - What is a stress or need in your community?
   - How can this group help?
   After the first study (`number` greater than 1), also show: "After the first week, also ask: Who did you discuss last week's passage with? How did it go? How did you do with last week's \"I will\" statement?"
4. **Discover**:
   - Read the passage out loud.
   - The full KJV passage, visible and not collapsed. Choose a short passage, about 5 to 15 verses. A passage of about 20 verses is fine when the topic needs it.
   - Retell the passage in your own words.
   - What does this passage say about God?
   - What does this passage say about people?
5. **Multiply**:
   - What must you do to obey this passage? Use "I will" statements.
   - Who can you share this week's passage with?
   - The share buttons.
6. An optional short "Leader's note" of 3 to 5 sentences. Give context for a group leader. Do not answer the questions.
7. A first-person closing prayer.
8. The Send a question box, the share rows, and the sign-up box with Bible checked.

Each of Connect, Discover, and Multiply is a teal-outlined box, adapted to the site palette.

The printable guide is one page, in the same three-box layout, with the passage reference and blank lines under each prompt. The full passage is printed on the study page. It is left off the guide when it would push the guide past one page.

## Study data

```json
{
  "slug": "birth-of-christ-luke-02-01-20",
  "number": 1,
  "topic": "The Birth of Christ",
  "passage": "Luke 2:1–20",
  "title": "The Birth of Christ: Luke 2:1–20 (KJV)",
  "seo_title": "The Birth of Christ: Luke 2:1–20 (KJV) | Discover the Bible",
  "description": "160 characters or fewer",
  "date": "2026-12-25",
  "intro": "One paragraph, 2 to 4 sentences.",
  "verses": [{"verse": 1, "text": "Exact KJV text"}],
  "leader_note": "Optional. 3 to 5 sentences.",
  "prayer": "First-person prayer."
}
```

`number` is the order in this series. The first study is 1, and it does not show the "after the first week" questions.

## Topic plan

Prayer is the first topic. The Birth of Christ is not a Discover the Bible study. It is a Special Article at `/bible/special/the-birth-of-christ.html`, with no study questions. One short KJV passage per topic. Weekly, on Friday.

1. Prayer, Matthew 6:5–15. Coming Friday, January 1, 2027.
2. Forgiveness, Matthew 18:21–35.
3. Faith, Hebrews 11:1–6.
4. Marriage, Genesis 2:18–25 (Ephesians 5:22–33 is the alternate). Teach marriage as Scripture does: the lifelong covenant of one man and one woman.
5. Worry, Matthew 6:25–34.
6. Loving others, 1 Corinthians 13:4–8.
7. Salvation, Ephesians 2:1–10.
8. Obedience, John 14:15–24.
9. Serving, John 13:1–17.
10. Generosity, 2 Corinthians 9:6–11.
11. Temptation, Matthew 4:1–11.
12. Hope, Romans 8:18–28.

After Hope, continue with another short passage on a Christian topic, and add it to this plan.

## Weekly Friday publish commands

Run these from the site repo, `/workspace/sgl-legado/postedweekly-site`. Do not send the email unless Seth has approved that send.

```bash
git pull --rebase --autostash

# 1. Write bible/discovery/data/<slug>.json for the next topic.

# 2. Build the study, the one-page guide, the Discovery index, both feeds,
#    the card on /bible/, and the sitemap entries.
python3 bible/build_discovery.py bible/discovery/data/<slug>.json

# 3. Build the email files. This does not send them.
python3 bible/build_discovery_email.py <slug>

# 4. Check the study and the guide, then publish only the Bible files and the sitemap.
git add bible/ sitemap.xml
git commit -m "Discover the Bible: <topic>, <passage>"
git push origin main
```

Then confirm these return 200:

- `https://postedweekly.com/bible/discovery/`
- `https://postedweekly.com/bible/discovery/<slug>.html`
- `https://postedweekly.com/bible/discovery/<slug>-guide.html`
- `https://postedweekly.com/bible/`

## Word help (Strong's Concordance)

Every Discover the Bible includes a "Word help (Strong's Concordance)" box with 5–10 words from the passage. Put it right after the full passage in Discover, before "Retell the passage in your own words." Link those words in the passage to their entries.

The rules, sources, licenses, and lookup commands are the same as in `bible/STYLE.md`, under "Word help (Strong's Concordance)". Add `word_help` to `bible/discovery/data/<slug>.json`. The printable guide includes a short Word help list and should stay on one page. The email includes 3–5 words.

## Bible tabs, archives, and previous/next links (added Dec 25, 2026)

Every Bible page has a tab bar just under the site nav, with three tabs: Verse by Verse (`/bible/`), Discover the Bible (`/bible/discovery/`), and Special Articles (`/bible/special/`). The active tab is highlighted. Verse by Verse is active on `/bible/` and on the verse-by-verse study pages. Discover the Bible is active on discovery pages. Special Articles is active on special pages.

`/bible/` is the Verse by Verse tab. It shows the latest study, the "Also in Verse by Verse" link, and an "All studies" archive of every published study, grouped by book in canonical order. John 1:1–18 is listed under Other studies.

`/bible/discovery/` lists every published Discover the Bible topic, newest first. Until the first one exists, it shows "Coming Friday, January 1: Prayer (Matthew 6:5–15)".

`/bible/special/` lists every special article, newest first.

Study and article pages have a breadcrumb at the top, such as "Bible › Verse by Verse › Genesis". Near the end they have Previous and Next links through that section, plus "See all studies" back to that tab. Previous or Next is hidden when there is no neighboring page.

The tabs, archives, breadcrumbs, and previous/next links are generated automatically by `bible/build_bible.py`, `bible/build_discovery.py`, and `bible/build_christmas.py`.

