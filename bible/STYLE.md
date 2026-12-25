# Posted Weekly Bible study: style guide and weekly publishing steps

The Bible section lives at https://postedweekly.com/bible/. Seth Miller asked for a
Christian Bible section inside postedweekly.com with a weekly in-depth study that
walks through a passage or book, using the King James Version (KJV).

## Content rules

- **Series.** The first series is "The Gospel of John." Week 1 is John 1:1–18,
  "In the beginning was the Word."
- **Translation.** Quote scripture only from the KJV, which is public domain in
  the U.S. Pull the exact verse text from a reliable public-domain source, such as
  `https://bible-api.com/john+1:19-34?translation=kjv`, and double-check it against
  a second public-domain KJV text (for example the scrollmapper KJV JSON on
  GitHub). Keep the KJV wording and punctuation exactly, including italics-free
  plain text; collapse line breaks inside a verse into single spaces. Never quote
  the NIV, ESV, NKJV, or any other copyrighted translation, not even a phrase.
- **Original writing.** Write about 1,200–1,800 words of original commentary
  (count the intro, the walk-through, and "What this means for us today"; do not
  count the passage text, cross-reference list, questions, or prayer). Use a warm,
  reverent, clear voice that is faithful to the text and broadly Christian, not
  tied to one denomination. Do not copy or closely paraphrase any commentary,
  sermon, or study guide. Write it fresh from the passage itself.
- **Leave out** politics, invented quotes, and invented historical claims.
  Historical or language notes (for example the Greek *logos*, or *skenoo* behind
  "dwelt") are fine when they are accurate. Where a phrase can be read more than
  one way, say so plainly rather than picking a side as if it were certain.
- **No sales pitches or pricing** anywhere in the Bible section.
- **Images.** No AI illustrations. A cover photo is optional. If one is used, it
  must be a real CC0 or public-domain photograph (Unsplash, Pexels, or Wikimedia
  public domain), saved as a 1200×750 WebP in `assets/covers/`, and credited in
  the study's `cover` field.

## Required structure of each study

1. Title, plus the series and week label (for example "The Gospel of John · Week 2").
2. The passage reference with the full KJV text in a readable block, one verse per line with verse numbers.
3. An intro on the setting: who wrote, to whom, why, and where this passage sits in the book.
4. A verse-by-verse or section-by-section walk-through with clear subheads.
5. Cross-references to other KJV verses, quoted briefly.
6. "What this means for us today."
7. 4–6 reflection or discussion questions for personal or small-group use.
8. A short closing prayer.
9. "Next week: <next passage>."

## SEO requirements

- SEO-friendly title (the `seo_title` field), for example
  "John 1:19–34 Bible Study (KJV): ... | Posted Weekly".
- Meta description of 160 characters or fewer.
- Canonical URL `https://postedweekly.com/bible/<slug>.html`.
- Article JSON-LD (the generator writes it).

## Design

Match the site: `styles.css` (see the "Bible study section" block), Newsreader
headlines, Plus Jakarta Sans body text, warm paper #FAF8F4, white cards, forest
green #1F5143, terracotta #B8613F. The top nav is News, Bible, Articles, Golf,
Aviation, Small Business.

## Files

- `bible/build_bible.py`: generator.
- `bible/data/<slug>.json`: one data file per study.
- `bible/<slug>.html`: generated study page.
- `bible/index.html`: generated index (series header, newest study featured, earlier studies listed).
- `bible/studies.json`: generated list of studies.

Slug format: `john-<start chapter>-<start verse>-<end verse>` with two-digit
numbers, for example `john-01-19-34` for John 1:19–34 and `john-02-01-12` for
John 2:1–12. If a passage crosses chapters, use
`john-<start ch>-<start v>-<end ch>-<end v>`.

### Study data format (`bible/data/<slug>.json`)

```
slug, series, week, date (YYYY-MM-DD),
title, short_title, seo_title, description (<=160 chars), deck,
passage (e.g. "John 1:19–34"), translation ("King James Version"),
verses: [{n, text}],
intro: {heading, paragraphs[]},
sections: [{heading, paragraphs[]}],
cross_references: [{ref, text}],
today: {heading: "What this means for us today", paragraphs[]},
questions: [4 to 6 strings],
prayer: string,
next: {passage, note},
cover (optional): {src, alt, credit}
```

Use `bible/data/john-01-01-18.json` as the model.

## Series plan: The Gospel of John

Sections of roughly 12–25 verses, split at natural breaks in the story.

| Week | Passage | Focus |
|---|---|---|
| 1 | John 1:1–18 | In the beginning was the Word (published Dec 24, 2026) |
| 2 | John 1:19–34 | The record of John: "Behold the Lamb of God" |
| 3 | John 1:35–51 | The first disciples; Philip and Nathanael |
| 4 | John 2:1–12 | The wedding at Cana |
| 5 | John 2:13–25 | Jesus in the temple |
| 6 | John 3:1–21 | Jesus and Nicodemus: born again |
| 7 | John 3:22–36 | John the Baptist's final witness |
| 8 | John 4:1–26 | The woman of Samaria (26 verses; kept together as one conversation) |
| 9 | John 4:27–54 | The Samaritans believe; the nobleman's son |
| 10 | John 5:1–18 | Healing at the pool of Bethesda |
| 11 | John 5:19–30 | The Son gives life |
| 12 | John 5:31–47 | Witnesses to Jesus |
| 13 | John 6:1–21 | Feeding the five thousand; walking on the sea |
| 14 | John 6:22–40 | The bread of life |
| 15 | John 6:41–59 | "I am that bread of life" |
| 16 | John 6:60–71 | Many turn back; Peter's confession |
| 17 | John 7:1–24 | Jesus at the feast of tabernacles |
| 18 | John 7:25–52 | Division about Jesus; rivers of living water |
| 19 | John 8:12–30 | "I am the light of the world" |
| 20 | John 8:31–59 | The truth shall make you free; "Before Abraham was, I am" |

Note: John 7:53–8:11 (the woman taken in adultery) falls between weeks 18 and 19.
Decide before week 18 whether to give it its own study or attach it to week 18 or
19, and keep the plan consistent afterward. Continue the plan chapter by chapter
through John 21 in sections of about 12–25 verses, and extend this table as the
series goes on.

## Publishing next week's study (weekly routine)

Run everything from the repo root, `/workspace/sgl-legado/postedweekly-site`.

1. See what is next:
   ```
   python3 -c "import json;d=json.load(open('bible/studies.json'));print(d['latest'], d['studies'][-1]['next'])"
   ```
   Look up that passage in the series plan above.
2. Get the exact KJV text (example for week 2) and check it against a second public-domain KJV source:
   ```
   curl -s 'https://bible-api.com/john+1:19-34?translation=kjv' | python3 -c "import json,sys;d=json.load(sys.stdin);[print(v['verse'],' '.join(v['text'].split())) for v in d['verses']]"
   ```
3. Copy the previous study's data file as a starting template and rewrite every
   field for the new passage (do not reuse the old commentary):
   ```
   cp bible/data/john-01-01-18.json bible/data/john-01-19-34.json
   ```
   Then edit `bible/data/john-01-19-34.json`: slug, week, date, titles,
   description, deck, passage, verses, intro, sections, cross_references, today,
   questions, prayer, and next.
4. Check the commentary word count (target 1,200–1,800) and the description length:
   ```
   python3 -c "import json;s=json.load(open('bible/data/john-01-19-34.json'));w=sum(len(p.split()) for p in s['intro']['paragraphs'])+sum(len(p.split()) for x in s['sections'] for p in x['paragraphs'])+sum(len(p.split()) for p in s['today']['paragraphs']);print('words',w,'desc',len(s['description']),'questions',len(s['questions']))"
   ```
5. Build the study page, the index, and studies.json:
   ```
   python3 bible/build_bible.py bible/data/john-01-19-34.json
   ```
   To rebuild every study page (for example after a generator change):
   ```
   python3 bible/build_bible.py --all
   ```
6. Add the new study URL to `sitemap.xml` before `</urlset>`, and update the
   `lastmod` of `https://postedweekly.com/bible/` to the new study's date:
   ```
   <url><loc>https://postedweekly.com/bible/john-01-19-34.html</loc><lastmod>YYYY-MM-DD</lastmod></url>
   ```
7. Check the pages locally at 1280px and 390px for overflow and console errors,
   and confirm every quoted verse matches the KJV source.
8. Commit only the Bible files and sitemap, then push. Another worker may be
   editing `news/`, so never stage `news/` with Bible changes:
   ```
   git pull --rebase --autostash
   git add bible/ sitemap.xml
   git commit -m "Bible: Week 2 study, John 1:19-34"
   git push origin main
   ```
   If the push is rejected, run `git pull --rebase --autostash` and push again.
   Never force-push.
9. After the GitHub Pages deploy, confirm the live pages return HTTP 200:
   ```
   curl -s -o /dev/null -w "%{http_code}\n" https://postedweekly.com/bible/
   curl -s -o /dev/null -w "%{http_code}\n" https://postedweekly.com/bible/john-01-19-34.html
   ```
