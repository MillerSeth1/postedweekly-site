# Posted Weekly Bible study: style guide and publishing steps

The Bible section lives at https://postedweekly.com/bible/. Seth Miller asked for a
Christian Bible section inside postedweekly.com with an in-depth study that walks
through a passage or book, using the King James Version (KJV).

**Current plan (changed by Seth on Dec 24, 2026).** The main series is
**"Through the Bible."** It starts at Genesis 1 and works through every book of
the Bible in canonical order, from Genesis to Revelation. New studies go up
**twice a week, on Sunday and Wednesday mornings**. Each series study is labeled
by book and study number within that book, for example "Genesis, Study 1".

**Standalone studies.** The earlier study of John 1:1–18 ("The Gospel of John,
Week 1", published Dec 24, 2026) stays live at
https://postedweekly.com/bible/john-01-01-18.html. It is not part of "Through the
Bible" and is listed on /bible/ under "Standalone studies". Do not delete it. Its
data file carries "standalone": true.

## Christian perspective only

Seth asked on Dec 24, 2026 that the Bible studies be taught from Christian beliefs
only ("It should be from Christian beliefs only."). Every study must follow this
rule, and each study should be reviewed against it before it is published.

- **Scripture is God's Word.** Treat Scripture as the inspired, authoritative Word of God.
- **Interpret Scripture with Scripture.** Let the Bible explain the Bible, and quote
  related passages in the KJV.
- **Historic, orthodox Christian teaching.** Stay within it: the Trinity, the deity of
  Christ, creation by God, sin and redemption through Christ's death and resurrection,
  and salvation by grace through faith. Keep it non-denominational and do not take
  sides on intramural debates, such as baptism mode or end-times charts. Where
  Christians differ, present it gently as "Christians have understood this in more
  than one way" and stick to faithful views.
- **No secular or critical framing.** Never frame the text through secular or critical
  scholarship. That means no documentary hypothesis, no "myth" or "legend" framing,
  no authorship skepticism, no comparisons to ancient Near Eastern myths, and no
  evolutionary reinterpretation. Do not hedge in a way a faithful Christian reader
  would find off, for example by distancing the study from the traditional authorship
  of a book.
- **No other religions' views as teaching.** Never present other religions' views as teaching.
- **Historical and language notes** are fine, such as Hebrew or Greek word meanings
  and customs, when they serve the Christian reading.
- **Creation, sexuality, and marriage.** Teach the traditional biblical view of
  creation, sexuality and marriage. God created mankind male and female (Genesis 1:27).
  Marriage is the lifelong covenant of one man and one woman (Genesis 2:24;
  Matthew 19:4–6). Never affirm or present as acceptable same-sex marriage,
  homosexual relationships, or transgender identity.
- **Divorce.** Teach divorce the way Scripture does: God hates putting away
  (Malachi 2:16), and marriage is meant to be lifelong. Quote Jesus's words in
  Matthew 19:3–9 faithfully, including the exception He states, and do not invent
  stricter or looser rules than the text gives.
- **Tone on these topics.** Be gracious, reverent, and grounded in Scripture. Speak
  the truth in love (Ephesians 4:15). Never mock, demean, or attack people, and never
  use slurs. When a passage touches these topics, explain what the text teaches and
  point to repentance, grace, and redemption in Christ.

## Content rules

- **Translation.** Quote scripture only from the KJV, which is public domain in
  the U.S. Pull the exact verse text from a reliable public-domain source, such as
  `https://bible-api.com/genesis+1:1-2:3?translation=kjv`, and double-check it against
  a second public-domain KJV text (for example the scrollmapper KJV JSON on
  GitHub). Keep the KJV wording and punctuation exactly; collapse line breaks
  inside a verse into single spaces. Never quote the NIV, ESV, NKJV, or any other
  copyrighted translation, not even a phrase.
- **Original writing.** Write about 1,200–1,800 words of original commentary
  (count the intro, the walk-through, and "What this means for us today"; do not
  count the passage text, cross-reference list, questions, or prayer). Use a warm,
  reverent, clear voice that is faithful to the text and broadly Christian, not
  tied to one denomination. Do not copy or closely paraphrase any commentary,
  sermon, or study guide. Write it fresh from the passage itself.
- **Leave out** politics, invented quotes, and invented historical claims.
  Historical or language notes (for example the Hebrew behind a phrase, or the
  Greek *logos*) are fine when they are accurate. Where Christians have read a phrase or passage in more than one faithful way, say
  so gently (see "Christian perspective only" above) rather than picking a side as if
  it were certain.
- **No sales pitches or pricing** anywhere in the Bible section.
- **Images.** No AI illustrations. A cover photo is optional. If one is used, it
  must be a real CC0 or public-domain photograph (Unsplash, Pexels, or Wikimedia
  public domain), saved as a 1200×750 WebP in `assets/covers/`, and credited in
  the study's `cover` field.

## Required structure of each study

The verse-by-verse studies in "Through the Bible" do not use the Connect/Discover/Multiply format. Each study is the teaching itself, in the order below, and keeps its own "For small groups" questions inside "Reflect on Your Life". (Restored Dec 25, 2026 at Seth's request, after the Discover the Bible format was tried and set aside for these studies.)
Discover the Bible is a separate weekly topic section at `/bible/discovery/`. It is not part of "Through the Bible". See `bible/discovery/STYLE.md`.


1. Title, plus the series label by book and study number (for example "Genesis, Study 2").
2. A short key-verse callout just under the title: one or two verses, the reference, and the exact KJV text (from the `key_verse` field). Choose the verse or verses that best capture the passage.
3. The full KJV passage in a collapsed "Read the full passage (<passage>, KJV)" section (`<details>`, closed by default), one verse per line with verse numbers. When a passage crosses a chapter boundary, the generator adds chapter labels and numbers verses as chapter:verse.
4. An intro on the setting: who wrote, to whom, why, and where this passage sits in the book. The intro comes right after the key verse and the collapsed passage.
5. A verse-by-verse or section-by-section walk-through with clear subheads. Each section opens with only the 1–4 verses it discusses, as a compact quoted block with verse numbers and the reference. The generator copies the exact KJV text from the passage `verses` data, so never retype it. If a section covers many verses, quote the most important 2–4 and give the full range in `verses_ref`.

This layout (changed Dec 24, 2026 at Seth's request) keeps readers from scrolling through the whole passage before the teaching starts. The teaching should begin within about one phone screen of the title.
6. Cross-references to other KJV verses, quoted briefly.
7. "What this means for us today."
8. **"Reflect on Your Life"**, the personal application section (added Dec 24, 2026 at Seth's request, so every study helps the reader reflect on their own life and grow as a Christian). It has four parts:
   - **Look at your heart.** 4–5 personal, searching questions in the second person ("you"), tied directly to this passage, for example "Where in your life are you trying to bring order without inviting God in?" These replace the old reflection questions. Keep the tone gracious, never preachy or condemning, and point readers to grace, repentance, and growth in Christ.
   - **Live it this week.** 2–3 concrete, doable practices grounded in the passage, such as resting on the Lord's Day, thanking God for one part of his creation each morning, or reading the next passage ahead.
   - **Memory verse.** The study's key verse, set apart, with a short encouragement to memorize it this week. The generator copies the exact KJV text from the passage data.
   - **For small groups.** 2–3 discussion questions, shown as a separate, smaller list.
9. A short closing prayer, written in the **first person** ("I", "me", "my") so readers can pray it as their own.
10. "Next: <next passage>."
11. **"Read ahead before the next study."** A short box that splits the next passage into daily readings, one per day until the next study: Sunday to Wednesday is 3 days, Wednesday to Sunday is 4. Each day shows its reference, linked to that passage in the KJV on BibleGateway. Use the optional `read_ahead` field to choose the split at natural breaks; otherwise the builder divides the next passage evenly and works out the days from the study date and the Sunday/Wednesday schedule.
12. A **"Print the study guide"** button that opens `bible/<slug>-guide.html`, a print-optimized guide generated by `build_bible.py`.
13. A **"Send a question"** box (see "Reader questions" below), then the email sign-up box.

## SEO requirements

- SEO-friendly title (the `seo_title` field), for example
  "Genesis 1:1–2:3 Bible Study (KJV): In the Beginning God Created | Posted Weekly".
- Meta description of 160 characters or fewer.
- Canonical URL `https://postedweekly.com/bible/<slug>.html`.
- Article JSON-LD (the generator writes it).

## Design

Match the site: `styles.css` (see the "Bible study section" block), Newsreader
headlines, Plus Jakarta Sans body text, warm paper #FAF8F4, white cards, forest
green #1F5143, terracotta #B8613F. The top nav is News, Bible, Articles, Golf,
Aviation, Small Business. Small Bible-only styles (standalone section, chapter
labels) are in the `PAGE_CSS` block in `bible/build_bible.py`, so Bible changes do
not need to touch `styles.css`.

## Files

- `bible/build_bible.py`: generator for the web pages.
- `bible/build_email.py`: builds the email for one study (see "Emailing each study").
- `bible/data/<slug>.json`: one data file per study.
- `bible/<slug>.html`: generated study page.
- `bible/index.html`: generated index (series header, newest series study featured, earlier series studies listed, then "Standalone studies").
- `bible/studies.json`: generated list of studies, with `next` giving the next series passage.

Slug format: `<book>-<start chapter>-<start verse>-<end verse>` with two-digit
numbers, for example `john-01-01-18` for John 1:1–18. If a passage crosses
chapters, use `<book>-<start ch>-<start v>-<end ch>-<end v>`, for example
`genesis-01-01-02-03` for Genesis 1:1–2:3. Book names are lowercase, with numbered
books as `1-samuel`, `2-kings`, and so on.

### Study data format (`bible/data/<slug>.json`)

Series study:
```
slug, series ("Through the Bible"), book, study (number within the book), date (YYYY-MM-DD),
title, short_title, seo_title, description (<=160 chars), deck,
passage (e.g. "Genesis 1:1–2:3"), translation ("King James Version"),
verses: [{chapter, n, text}],
key_verse: {ref (e.g. "Genesis 1:1" or "John 1:1, 14"), verses: [{chapter, n}]} (one or two verses),
intro: {heading, paragraphs[]},
sections: [{heading, verses: [{chapter, n}] (1–4 verses), verses_ref (e.g. "Genesis 1:6–13"), paragraphs[]}],
cross_references: [{ref, text}],
today: {heading: "What this means for us today", paragraphs[]},
reflect: {heading: "Reflect on Your Life", heart_questions: [4 to 5 strings, second person],
          practices: [2 to 3 strings], memory_encouragement: string},
group_questions: [2 to 3 strings],
prayer: string (first person),
next: {passage, note},
read_ahead (optional): {passage, next_study_date (YYYY-MM-DD, optional),
          days: [{date (YYYY-MM-DD) or label, ref}]},
cover (optional): {src, alt, credit}
```

Standalone study: same fields, plus `"standalone": true`, and `week` instead of
`book`/`study`. See `bible/data/genesis-01-01-02-03.json` as the model for series studies.

## Series plan: Through the Bible

General rules for splitting:
- Aim for about 12–25 verses per study, or one natural narrative unit (a single
  story, speech, poem, or law section).
- Keep genealogies and lists together as sensible units rather than cutting them
  in the middle of a family line.
- Keep a psalm together when it is short; split long psalms at stanza breaks.
- Do not split a passage in the middle of a sentence or a conversation.
- Passages marked **Seth's call** below need his decision before they are published.

### Genesis (planned in full)

Genesis has 50 chapters and 1,533 verses. Planned in 75 studies, which is about
37 weeks at two studies a week.

| Study | Passage | Focus |
|---|---|---|
| 1 | Genesis 1:1–2:3 | The creation week, ending with the seventh day (published Dec 24, 2026; 34 verses, kept whole as one unit) |
| 2 | Genesis 2:4–25 | The garden of Eden; man and woman |
| 3 | Genesis 3:1–24 | The fall and its consequences |
| 4 | Genesis 4:1–26 | Cain and Abel; Cain's line; Seth (26 verses, one narrative) |
| 5 | Genesis 5:1–32 | The generations from Adam to Noah (genealogy, kept together) |
| 6 | Genesis 6:1–22 | The wickedness of man; Noah and the ark |
| 7 | Genesis 7:1–24 | The flood |
| 8 | Genesis 8:1–22 | The waters recede; Noah's offering |
| 9 | Genesis 9:1–17 | God's covenant with Noah |
| 10 | Genesis 9:18–29 | Noah and his sons. **Seth's call:** includes Noah's drunkenness and Canaan's curse; decide how fully to treat it. |
| 11 | Genesis 10:1–32 | The nations descended from Noah's sons (genealogy, kept together) |
| 12 | Genesis 11:1–9 | The tower of Babel |
| 13 | Genesis 11:10–32 | From Shem to Abram (genealogy, kept together) |
| 14 | Genesis 12:1–20 | God's call to Abram; Abram in Egypt |
| 15 | Genesis 13:1–18 | Abram and Lot separate |
| 16 | Genesis 14:1–24 | Abram rescues Lot; Melchizedek |
| 17 | Genesis 15:1–21 | God's covenant with Abram |
| 18 | Genesis 16:1–16 | Hagar and Ishmael |
| 19 | Genesis 17:1–27 | The covenant of circumcision |
| 20 | Genesis 18:1–15 | Three visitors; the promise of a son |
| 21 | Genesis 18:16–33 | Abraham pleads for Sodom |
| 22 | Genesis 19:1–29 | The destruction of Sodom and Gomorrah. **Seth's call:** includes the men of Sodom's assault and Lot offering his daughters; decide how to handle it for a general audience. |
| 23 | Genesis 19:30–38 | Lot and his daughters. **Seth's call:** sensitive content; decide whether to publish it as its own study or join it to Study 22, and how to treat it. |
| 24 | Genesis 20:1–18 | Abraham and Abimelech |
| 25 | Genesis 21:1–21 | Isaac is born; Hagar and Ishmael sent away |
| 26 | Genesis 21:22–34 | Abraham's covenant with Abimelech |
| 27 | Genesis 22:1–24 | God tests Abraham; the ram in the thicket |
| 28 | Genesis 23:1–20 | Sarah's death and burial |
| 29 | Genesis 24:1–27 | Abraham's servant seeks a wife for Isaac |
| 30 | Genesis 24:28–49 | The servant at Rebekah's home |
| 31 | Genesis 24:50–67 | Rebekah goes with the servant; Isaac and Rebekah |
| 32 | Genesis 25:1–18 | Abraham's death; the generations of Ishmael (genealogy) |
| 33 | Genesis 25:19–34 | Jacob and Esau; Esau sells his birthright |
| 34 | Genesis 26:1–16 | Isaac and Abimelech |
| 35 | Genesis 26:17–35 | Isaac's wells; the covenant at Beer-sheba |
| 36 | Genesis 27:1–29 | Jacob obtains Isaac's blessing |
| 37 | Genesis 27:30–46 | Esau's grief; Jacob sent away |
| 38 | Genesis 28:1–22 | Jacob's dream at Beth-el |
| 39 | Genesis 29:1–30 | Jacob meets Rachel; Leah and Rachel |
| 40 | Genesis 29:31–30:24 | Jacob's children are born |
| 41 | Genesis 30:25–43 | Jacob's flocks increase |
| 42 | Genesis 31:1–21 | Jacob leaves Laban |
| 43 | Genesis 31:22–42 | Laban pursues Jacob |
| 44 | Genesis 31:43–55 | The covenant between Jacob and Laban |
| 45 | Genesis 32:1–21 | Jacob prepares to meet Esau |
| 46 | Genesis 32:22–32 | Jacob wrestles at Peniel |
| 47 | Genesis 33:1–20 | Jacob and Esau meet |
| 48 | Genesis 34:1–31 | Dinah and Shechem. **Seth's call:** includes assault and revenge; decide how to treat it. |
| 49 | Genesis 35:1–15 | Jacob returns to Beth-el |
| 50 | Genesis 35:16–29 | Rachel's death; Isaac's death; the sons of Jacob |
| 51 | Genesis 36:1–19 | The generations of Esau (genealogy) |
| 52 | Genesis 36:20–43 | The chiefs of Edom and its kings (genealogy and list) |
| 53 | Genesis 37:1–17 | Joseph's dreams |
| 54 | Genesis 37:18–36 | Joseph sold into Egypt |
| 55 | Genesis 38:1–30 | Judah and Tamar. **Seth's call:** sensitive content; decide how to treat it. |
| 56 | Genesis 39:1–23 | Joseph in Potiphar's house and in prison |
| 57 | Genesis 40:1–23 | Joseph interprets the prisoners' dreams |
| 58 | Genesis 41:1–36 | Pharaoh's dreams |
| 59 | Genesis 41:37–57 | Joseph made ruler over Egypt |
| 60 | Genesis 42:1–24 | Joseph's brothers come to Egypt |
| 61 | Genesis 42:25–38 | The brothers return to Canaan |
| 62 | Genesis 43:1–15 | The brothers return with Benjamin |
| 63 | Genesis 43:16–34 | The brothers dine with Joseph |
| 64 | Genesis 44:1–17 | The silver cup |
| 65 | Genesis 44:18–34 | Judah pleads for Benjamin |
| 66 | Genesis 45:1–15 | Joseph makes himself known |
| 67 | Genesis 45:16–28 | Jacob hears that Joseph is alive |
| 68 | Genesis 46:1–27 | Jacob goes to Egypt; the family listed (genealogy) |
| 69 | Genesis 46:28–47:12 | Jacob meets Joseph and Pharaoh |
| 70 | Genesis 47:13–31 | The famine; Jacob's request |
| 71 | Genesis 48:1–22 | Jacob blesses Ephraim and Manasseh |
| 72 | Genesis 49:1–18 | Jacob blesses his sons, Reuben to Judah |
| 73 | Genesis 49:19–33 | Jacob blesses his sons, Zebulun to Benjamin; Jacob's death |
| 74 | Genesis 50:1–14 | Jacob buried in Canaan |
| 75 | Genesis 50:15–26 | Joseph reassures his brothers; Joseph's death |

### Exodus (outline)

Split Exodus into natural units of about 12–25 verses:
- Exodus 1–4: Israel in Egypt, the birth and call of Moses, the burning bush.
- Exodus 5–11: Moses before Pharaoh, the plagues.
- Exodus 12–15: the Passover, the exodus, crossing the Red Sea, the song of Moses.
- Exodus 16–18: manna and quail, water from the rock, Jethro.
- Exodus 19–24: Sinai, the Ten Commandments, the covenant.
- Exodus 25–31: instructions for the tabernacle (keep each piece of furniture as a unit).
- Exodus 32–34: the golden calf and the covenant renewed.
- Exodus 35–40: the tabernacle built and filled with God's glory.

### Leviticus (outline)

- Leviticus 1–7: the offerings. **Seth's call:** these chapters are detailed ritual law; decide whether to keep the usual pace or combine chapters.
- Leviticus 8–10: the priests ordained; Nadab and Abihu.
- Leviticus 11–15: clean and unclean laws.
- Leviticus 16–17: the Day of Atonement.
- Leviticus 18–20: holiness in daily life. **Seth's call:** chapter 18 includes sexual laws; decide how to treat it.
- Leviticus 21–27: priests, feasts, vows, and blessings and curses.

### The rest of the Bible (outline and rule for extending the plan)

Before starting each new book, add a detailed table for that book to this file,
following the general rules above, and flag any passage that needs Seth's call.
Suggested approach by kind of book:

- **Numbers:** narrative units (census lists kept together as genealogies/lists), the wilderness journeys, Balaam.
- **Deuteronomy:** Moses' speeches, the law repeated, blessings and curses, Moses' death.
- **Joshua, Judges, Ruth, 1–2 Samuel, 1–2 Kings, 1–2 Chronicles, Ezra, Nehemiah, Esther:** split by story or episode. **Seth's call:** Judges 19–21 and similar violent passages need his decision on treatment.
- **Job:** prologue, the dialogues by speaker, the LORD's answer, epilogue.
- **Psalms:** one psalm per study when it is about 12–25 verses; short psalms grouped (two or three together, up to about 25 verses); long psalms such as Psalm 119 split by sections.
- **Proverbs:** chapters 1–9 by discourse; chapters 10–31 by chapter or theme, grouping short sayings.
- **Ecclesiastes, Song of Solomon:** by section. **Seth's call:** ask how he wants Song of Solomon handled.
- **Isaiah through Malachi:** by oracle or section, keeping poems together.
- **Matthew, Mark, Luke, John, Acts:** by episode, parable, or discourse. **Seth's call:** John 7:53–8:11 (the woman taken in adultery) needs a decision on placement.
- **Romans through Jude:** by paragraph or argument unit.
- **Revelation:** by vision or scene.

Canonical order of books: Genesis, Exodus, Leviticus, Numbers, Deuteronomy,
Joshua, Judges, Ruth, 1 Samuel, 2 Samuel, 1 Kings, 2 Kings, 1 Chronicles,
2 Chronicles, Ezra, Nehemiah, Esther, Job, Psalms, Proverbs, Ecclesiastes,
Song of Solomon, Isaiah, Jeremiah, Lamentations, Ezekiel, Daniel, Hosea, Joel,
Amos, Obadiah, Jonah, Micah, Nahum, Habakkuk, Zephaniah, Haggai, Zechariah,
Malachi, Matthew, Mark, Luke, John, Acts, Romans, 1 Corinthians, 2 Corinthians,
Galatians, Ephesians, Philippians, Colossians, 1 Thessalonians, 2 Thessalonians,
1 Timothy, 2 Timothy, Titus, Philemon, Hebrews, James, 1 Peter, 2 Peter, 1 John,
2 John, 3 John, Jude, Revelation.

## Publishing the next study (twice-weekly routine: Sunday and Wednesday mornings)

Run everything from the repo root, `/workspace/sgl-legado/postedweekly-site`.

1. See what is next:
   ```
   python3 -c "import json;d=json.load(open('bible/studies.json'));print(d['latest'], d['next'])"
   ```
   Look up that passage in the series plan above. If it is marked **Seth's call**,
   stop and ask Seth before writing it.
2. Get the exact KJV text (example for Genesis, Study 2) and check it against a second public-domain KJV source:
   ```
   curl -s 'https://bible-api.com/genesis+2:4-25?translation=kjv' | python3 -c "import json,sys;d=json.load(sys.stdin);[print(f\"{v['chapter']}:{v['verse']}\",' '.join(v['text'].split())) for v in d['verses']]"
   ```
3. Copy the previous series study's data file as a starting template and rewrite every
   field for the new passage (do not reuse the old commentary):
   ```
   cp bible/data/genesis-01-01-02-03.json bible/data/genesis-02-04-25.json
   ```
   Then edit `bible/data/genesis-02-04-25.json`: slug, book, study, date, titles,
   description, deck, passage, verses, key_verse, intro, sections, cross_references, today,
   reflect, group_questions, prayer, next, and read_ahead. Keep `series` as "Through the Bible". Do not add
   `standalone`.
4. Check the commentary word count (target 1,200–1,800) and the description length:
   ```
   python3 -c "import json;s=json.load(open('bible/data/genesis-02-04-25.json'));w=sum(len(p.split()) for p in s['intro']['paragraphs'])+sum(len(p.split()) for x in s['sections'] for p in x['paragraphs'])+sum(len(p.split()) for p in s['today']['paragraphs']);print('words',w,'desc',len(s['description']),'heart questions',len(s['reflect']['heart_questions']),'practices',len(s['reflect']['practices']),'group',len(s['group_questions']))"
   ```
5. Build the study page, the index, and studies.json:
   ```
   python3 bible/build_bible.py bible/data/genesis-02-04-25.json
   ```
   To rebuild every study page (for example after a generator change):
   ```
   python3 bible/build_bible.py --all
   ```
6. Add the new study URL to `sitemap.xml` before `</urlset>`, and update the
   `lastmod` of `https://postedweekly.com/bible/` to the new study's date:
   ```
   <url><loc>https://postedweekly.com/bible/genesis-02-04-25.html</loc><lastmod>YYYY-MM-DD</lastmod></url>
   ```
7. Check the pages locally at 1280px and 390px for overflow and console errors,
   and confirm every quoted verse matches the KJV source.
8. Commit only the Bible files and sitemap, then push. Another worker may be
   editing `news/`, so never stage `news/` with Bible changes:
   ```
   git pull --rebase --autostash
   git add bible/ sitemap.xml
   git commit -m "Bible: Through the Bible, Genesis, Study 2 (Genesis 2:4-25)"
   git push origin main
   ```
   If the push is rejected, run `git pull --rebase --autostash` and push again.
   Never force-push.
9. After the GitHub Pages deploy, confirm the live pages return HTTP 200:
   ```
   curl -s -o /dev/null -w "%{http_code}\n" https://postedweekly.com/bible/
   curl -s -o /dev/null -w "%{http_code}\n" https://postedweekly.com/bible/genesis-02-04-25.html
   ```

## Emailing each study

Seth approved (Dec 24, 2026) emailing each Bible study to his own address,
`seth.andrew.miller1@gmail.com`, when it is published. Send only after the study
page is live.

1. Build the email. Output goes outside the site:
   ```
   python3 bible/build_email.py genesis-02-04-25
   ```
   This writes `/workspace/sgl-legado/blog-service/bible-email/<slug>.html`,
   `.txt`, and `.meta.json` (which holds the subject,
   `Posted Weekly Bible Study: <study title>`). The body has the series/book label,
   title, passage reference, the key verse (not the full passage, since Dec 24, 2026), a 2–3 paragraph excerpt of the
   intro, a "Read the full study" button linking to our page, the "Reflect on Your Life"
   section (heart questions, practices, memory verse, and prayer), the read-ahead plan,
   and the footer "SGL Legado, LLC · 4539 N 22nd St, Ste R, Phoenix, AZ 85016".
2. Check the recipient list,
   `/workspace/sgl-legado/blog-service/bible-subscribers.csv`
   (`email,subscribed_at,source,status`). Send only to rows with `status` = `active`.
   For now it contains only Seth's address. Do not add anyone else without Seth's approval.
3. Check that this study has not already been sent:
   ```
   grep genesis-02-04-25 /workspace/sgl-legado/blog-service/bible-email/send-log.csv
   ```
   If a row exists for that slug and recipient, do not send again.
4. Check Resend usage, then send through the Resend connector `user-Resend--sgl-legado`,
   one email per recipient:
   - from: `Posted Weekly <hello@postedweekly.com>`
   - replyTo: `sgllegado@gmail.com`
   - to: the recipient
   - subject, html, and text from the built files
5. After a minute or two, confirm delivery with get-email on the Resend id.
6. Check where it landed with the Gmail connector `user-Gmail` (signed in as
   seth.andrew.miller1@gmail.com): search `from:hello@postedweekly.com`, including
   spam. If it landed in Spam, move it to the inbox with unmark_email_spam.
7. Log the send to `/workspace/sgl-legado/blog-service/bible-email/send-log.csv`
   (`slug,date,email,resend_id,status,placement`).


## Two email lists: morning news brief and Bible study (added Dec 24, 2026)

The sign-up box (built by news/build_news.py, and reused by bible/build_bible.py)
now has two checkboxes:
- "Morning news brief (daily)", checked by default on news pages
- "Bible study (Sundays & Wednesdays)", checked by default on /bible/ and every Bible study page

At least one must be checked. The honeypot and inline confirmation are unchanged;
the confirmation text says which list or lists the reader picked. The choices are
sent to FormSubmit as one field, for example `lists: news,bible`, and the
notification subject reads "New Posted Weekly signup (news,bible): <email>".

Lists (both outside the site):
- news:  /workspace/sgl-legado/blog-service/news-subscribers.csv
- bible: /workspace/sgl-legado/blog-service/bible-subscribers.csv
Both use the columns email,subscribed_at,source,status. Only status=active rows are sent.

news/sync_subscribers.py now updates both lists:
- Sign-ups: the address goes to each list named in the `lists` field. A
  notification with no `lists` field (older sign-ups) counts as news only.
  Test addresses (subjects starting with TEST, example.com/.org/.net, "+test",
  "pw-signup-test", and similar) are skipped. Someone who unsubscribed earlier
  is reported under previously_unsubscribed and not re-activated automatically.
- Unsubscribes are per list. A reply to a "Posted Weekly Bible Study" email
  removes the sender from the Bible list only; a reply to a "Posted Weekly
  Morning Brief" email removes them from the news list only. The list is read
  from the reply subject, then the quoted original. If the reply says "all"
  (for example "unsubscribe from all" or "remove me from everything"), the
  sender is removed from both lists. If the list cannot be identified, the
  sender is removed from whichever list(s) they are on and reported under
  unsub_list_unknown.

Suggested unsubscribe search (includeSpamTrash true):
  in:anywhere newer_than:7d (subject:"Morning Brief" OR subject:"Bible Study" OR subject:unsubscribe OR subject:remove) -from:formsubmit.co
Read each reply in full so the quoted original can be used to tell the lists apart.

Sign-up box on Bible pages: bible/build_bible.py imports signup_box from news/build_news.py and calls it with default="bible".

## Accuracy rule (Seth, Dec 24, 2026)
State only what Scripture says or what historic Christian teaching holds, and say which is which. Never present tradition as if the text itself says it (for example, Genesis does not name its author; say Christians have long received it as the work of Moses). When citing a verse as support, make sure it actually says what you claim, and quote it in exact KJV wording.

## Printable study guide (added Dec 24, 2026)

`python3 bible/build_bible.py --all` (or a single data file) also writes
`bible/<slug>-guide.html` for each study. Each study page links to it with a
"Print the study guide" button. The guide is real HTML, not a PDF. It holds the
title and reference, the key verse, the full KJV passage in a compact two-column
layout, the heart questions, the practices, the small-group questions, the memory
verse, the prayer, the read-ahead plan, and blank lines for notes, with
"postedweekly.com/bible" at the bottom. Print CSS (`@media print`) removes the
on-screen toolbar, and the guide has no site nav or footer. It is meant to fit
about 1–2 printed Letter pages; check it with a print preview (for example
Chrome's print to PDF) and tighten the guide CSS if a study runs longer. Guide
pages carry `noindex` and are not listed in the sitemap.

## Reader questions: "Send a question" box (added Dec 24, 2026)

Each study page (near the end) and `/bible/` have a small "Send a question" form:
a required question box, an optional first name, and an optional email "if you'd
like a reply". It submits through FormSubmit AJAX to sgllegado@gmail.com, the same
endpoint as the sign-up box, with `_subject` "Bible study question" and a `study`
field holding the study slug (or `bible-index` from `/bible/`). It has a honeypot
and an inline thank-you. The form notes that good questions may be answered in a
future study without using the person's name.

Twice-weekly routine (Sunday and Wednesday mornings), before writing the next study:
1. Check sgllegado@gmail.com, **including Spam**, for messages with the subject
   "Bible study question". Ignore obvious spam and anything marked as a test.
2. If a good question fits the next passage, answer it in that study in a short
   **"You asked"** note, placed where it fits best (for example just before
   "Reflect on Your Life"). Never name the person or include their email.
   Follow every rule in this file, including "Christian perspective only" and the accuracy rule.
3. **Never send a reply email to the asker.** If a question seems to deserve a
   personal reply, mention it to Seth instead and let him decide.

## RSS feed (added Dec 24, 2026)

`bible/feed.xml` (https://postedweekly.com/bible/feed.xml) is the RSS 2.0 feed of the Bible studies,
titled "Posted Weekly Bible Study". It lists one item per study page, newest first, up to the 50 most
recent, and leaves out the printable guide pages. `bible/build_bible.py` rewrites it on every build
(one study or `--all`), so the twice-weekly routine needs no manual feed step: just build the study as usual.
Every Bible page, the guide pages, and the homepage carry a
`<link rel="alternate" type="application/rss+xml">` tag for it, and the footer of the Bible pages has an "RSS" link.
The news feed is `news/feed.xml`, rewritten by `news/build_news.py` the same way.

## Share buttons and share previews (added Dec 25, 2026)

Seth asked for share buttons on every Bible study. `bible/build_bible.py` adds them automatically, so the
twice-weekly routine needs no extra step: just build the study as usual.

- Every study page gets a "Share" row under the headline/deck and again near the end (after the
  "Print the study guide" button). The printable guide pages (`<slug>-guide.html`) do not get share buttons.
- Buttons: Facebook, X, Text (phones and touch screens only), Email, Copy link (copies the canonical URL
  and shows "Link copied"), and Share… (only where the browser supports `navigator.share`).
- The markup comes from `share.py` at the site root; the behavior is in `/assets/share.js`. No third-party
  share scripts, SDKs or tracking pixels.
- Each click sends a GA4 event: `gtag('event','share',{method:'facebook'|'x'|'sms'|'email'|'copy'|'native', content_type:'bible', item_id:<study slug>})`.
- Share previews: study pages use `og:type=article`, `og:site_name` "Posted Weekly", and the default share
  image `https://postedweekly.com/assets/share-default.png` (1200x630), with `twitter:card` `summary_large_image`.

## Word help (Strong's Concordance) (added Dec 25, 2026)

Every study includes a "Word help (Strong's Concordance)" box with 5–10 words from the passage. Pick old or unclear KJV words and key theological words. Put the box right after the key verse and the collapsed full passage, before the intro and the walk-through.

Each entry shows:
- the KJV word as it appears, with its verse reference
- the Strong's number (H#### or G####), the original word, and its transliteration
- Strong's own short definition, quoted from the saved dictionary and not rewritten
- an optional one-line note labeled "In plain English", written by us and kept separate from Strong's text

Wherever a section's inline verses contain one of the box's words, that word links to its entry in the box. The printable guide includes the same Word help list. The email includes a short version of 3–5 words.

Store the entries in the study JSON as `word_help`. The builder looks up the original word, transliteration, and definition, and checks the Strong's number against the tagged KJV for that exact verse and word. If the tagging is missing or ambiguous, the build stops. Leave that word out rather than guess.

Example entry:

```json
{"id": "firmament", "word": "firmament", "ref": "Genesis 1:6", "strongs": "H7549", "plain": "The expanse God made on the second day and called Heaven."}
```

If the displayed KJV phrase is not the tagged token, set `tagged_word` to the tagged token and `match` to the phrase to link. Example: "without form" is tagged on "form"; "swaddling clothes" is tagged on "clothes".

### Sources and licenses

- **Strong's definitions.** James Strong, *Exhaustive Concordance* dictionaries (Hebrew 1894, Greek 1890), public domain. Machine-readable source: Open Scriptures Strong's dictionaries, https://github.com/openscriptures/strongs. The JSON files carry this notice: "Copyright 2009/2010, Open Scriptures. CC-BY-SA." The underlying Strong's definitions are public domain. We quote `strongs_def` only. We do not use copyrighted lexicons such as BDAG or HALOT, and we do not paraphrase modern dictionaries. Saved as `bible/data/strongs/strongs-hebrew.json` and `bible/data/strongs/strongs-greek.json`.
- **KJV words tagged with Strong's numbers.** CrossWire Bible Society / eBible.org KJV (1769) with Strong's numbers, module `engKJV2006eb`, distributed in the Debian package `sword-text-kjv`. The module states: "This work is not copyrighted. It is in the Public Domain." The module notes that the KJV is public domain outside the United Kingdom, where a royal printing patent still applies. Saved as OSIS text in `bible/data/strongs/tagged/Genesis.osis.txt`, `John.osis.txt`, and `Luke.osis.txt`. Add another book's tagged text there before writing Word help for that book.

### Lookup commands

```bash
python3 bible/strongs_lookup.py --number H7549
python3 bible/strongs_lookup.py Genesis 1:6 firmament
python3 bible/strongs_lookup.py Luke 2:7 clothes
python3 bible/strongs_lookup.py John 1:1 Word
```

## Special Articles (added Dec 25, 2026)

The Bible section has three separate parts, in this order on `/bible/`:

1. Special Articles: occasional features with no study questions.
2. Verse by Verse: the "Through the Bible" series, Genesis to Revelation, Sundays and Wednesdays.
3. Discover the Bible: Bible study: Connect · Discover · Multiply, Fridays. The URL stays `/bible/discovery/`.

Special Articles have no study questions of any kind. Do not add Connect, Discover, or Multiply questions, "Reflect on Your Life" questions, small-group questions, or a read-ahead plan. Use this section only for special occasions when Seth asks.

The first Special Article is the Christmas article:

- Page: `/bible/special/the-birth-of-christ.html`
- Index: `/bible/special/`
- Builder: `python3 bible/build_christmas.py`
- Data: `bible/special/the-birth-of-christ.json`

It keeps the Strong's Word help box. It is not a Bible study.

## Bible tabs, archives, and previous/next links (added Dec 25, 2026)

Every Bible page has a tab bar just under the site nav, with three tabs: Verse by Verse (`/bible/`), Discover the Bible (`/bible/discovery/`), and Special Articles (`/bible/special/`). The active tab is highlighted. Verse by Verse is active on `/bible/` and on the verse-by-verse study pages. Discover the Bible is active on discovery pages. Special Articles is active on special pages.

`/bible/` is the Verse by Verse tab. It shows the latest study, the "Also in Verse by Verse" link, and an "All studies" archive of every published study, grouped by book in canonical order. John 1:1–18 is listed under Other studies.

`/bible/discovery/` lists every published Discover the Bible topic, newest first. Until the first one exists, it shows "Coming Friday, January 1: Prayer (Matthew 6:5–15)".

`/bible/special/` lists every special article, newest first.

Study and article pages have a breadcrumb at the top, such as "Bible › Verse by Verse › Genesis". Near the end they have Previous and Next links through that section, plus "See all studies" back to that tab. Previous or Next is hidden when there is no neighboring page.

The tabs, archives, breadcrumbs, and previous/next links are generated automatically by `bible/build_bible.py`, `bible/build_discovery.py`, and `bible/build_christmas.py`.

