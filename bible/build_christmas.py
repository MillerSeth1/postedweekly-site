#!/usr/bin/env python3
"""Build the Posted Weekly Special Articles.

Special Articles are occasional features in the Bible section, with no study
questions. They are separate from Verse by Verse ("Through the Bible") and from
Discover the Bible (/bible/discovery/).

Writes:
  bible/special/the-birth-of-christ.html
  bible/special/index.html
"""
import html
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, SITE)
sys.path.insert(0, os.path.join(SITE, "news"))

import build_bible as bb  # noqa: E402
import word_help  # noqa: E402
from share import share_row, share_script  # noqa: E402
from build_news import signup_box, signup_bar, SIGNUP_SCRIPT  # noqa: E402

E = html.escape
BASE = bb.BASE
SPECIAL = os.path.join(HERE, "special")
URL = BASE + "/bible/special/the-birth-of-christ.html"
COVER = BASE + "/assets/covers/birth-of-christ-why-december-25.webp"

CSS = """<style>
.special-page .special-kicker{display:inline-block;font-family:var(--sans);font-size:12.5px;font-weight:700;letter-spacing:.16em;text-transform:uppercase;color:#8A3B2A;background:#F8E8D8;border:1px solid #E4C3A4;border-radius:999px;padding:5px 12px;margin:0 0 12px}
.special-page h1{font-family:var(--serif);font-weight:600;font-size:clamp(30px,4.4vw,46px);line-height:1.12;margin:0 0 10px;color:#6E2E22}
.special-meta{font-family:var(--sans);font-size:14px;color:var(--muted);margin:0 0 18px}
.special-cover{margin:0 0 22px;border-radius:16px;overflow:hidden;border:1px solid #E4C3A4}
.special-cover img{display:block;width:100%;height:auto}
.special-article{font-family:var(--serif);font-size:19px;line-height:1.7;color:#232623}
.special-article h2{font-family:var(--serif);font-weight:600;font-size:28px;line-height:1.25;margin:34px 0 10px;color:#6E2E22}
.special-article p{margin:0 0 16px}
.special-article blockquote{margin:0 0 18px;padding:14px 18px;background:#FBF3EA;border-left:4px solid #B8613F;border-radius:0 12px 12px 0}
.special-article blockquote p{margin:0;font-style:italic}
.special-tradition{margin:8px 0 18px;padding:12px 16px;background:#FBF3EA;border:1px solid #E4C3A4;border-radius:12px;font-family:var(--sans);font-size:15px;line-height:1.5;color:#6E2E22}
.special-story{margin:0 0 26px;border:1px solid #E4C3A4;border-radius:14px;background:#fff;padding:4px 18px 8px}
.special-story>summary{cursor:pointer;font-family:var(--sans);font-weight:700;font-size:16px;color:#6E2E22;padding:12px 0}
.special-story .bible-verse{margin:0 0 6px;font-family:var(--serif);font-size:18px;line-height:1.6}
.special-note{font-family:var(--sans);font-size:13px;color:var(--muted);margin:8px 0 12px}
.special-back{margin:28px 0 8px;font-family:var(--sans);font-size:15px}
.special-list .bible-card{border-color:#E4C3A4}
.bible-special{margin:0 0 28px;padding:22px 24px 8px;border:2px solid #B8613F;border-radius:14px;background:#FBF6F0}
.bible-special .bible-feed-head h2{color:#6E2E22}
.bible-special .special-card-line{margin:0 0 14px;font-size:17px;line-height:1.55}
</style>"""


def verse_block(verses, chapter, study, book):
    lines = []
    for v in verses:
        ref = f"{book} {chapter}:{int(v['verse'])}"
        body = word_help.link_verse_text(v["text"], ref, study) if study.get("word_help") else E(v["text"])
        lines.append(f'      <p class="bible-verse"><sup class="bible-vn">{int(v["verse"])}</sup>{body}</p>')
    return "\n".join(lines)


def render_article(s):
    title = s["title"]
    desc = s["description"]
    ld = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": title,
        "description": desc,
        "datePublished": s["date"],
        "inLanguage": "en",
        "image": COVER,
        "articleSection": "Special Articles",
        "author": {"@type": "Organization", "name": "Posted Weekly"},
        "publisher": {"@type": "Organization", "name": "Posted Weekly", "url": BASE + "/"},
        "mainEntityOfPage": URL,
    }
    key = next(v for v in s["luke"] if int(v["verse"]) == 11)
    key_body = word_help.link_verse_text(key["text"], "Luke 2:11", s)
    share_top = share_row(URL, title, "bible", s["slug"], "top", label="Share this article")
    share_bottom = share_row(URL, title, "bible", s["slug"], "bottom", label="Share this article")
    page = f"""<!doctype html>
<html lang="en">
<head>
{bb.GA}
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)} | Posted Weekly</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{URL}">
<link rel="alternate" type="application/rss+xml" title="Posted Weekly Bible Study" href="https://postedweekly.com/bible/feed.xml">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta name="theme-color" content="#8A3B2A">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Posted Weekly">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{URL}">
<meta property="og:image" content="{COVER}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="750">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{E(title)}">
<meta name="twitter:description" content="{E(desc)}">
<meta name="twitter:image" content="{COVER}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400..700;1,6..72,400..600&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap">
<link rel="stylesheet" href="/styles.css">
{bb.PAGE_CSS}
{CSS}
<script type="application/ld+json">
{json.dumps(ld, indent=2, ensure_ascii=False)}
</script>
</head>
<body class="bible-page special-page">
<a class="skip" href="#main">Skip to content</a>
{bb.NAV}
{bb.bible_tabs("special")}
<main id="main">
<article class="wrap special-article">
  <p class="bible-crumb"><a href="/bible/">Bible</a> <span aria-hidden="true">&rsaquo;</span> <a href="/bible/special/">Special Articles</a> <span aria-hidden="true">&rsaquo;</span> <span>Christmas</span></p>
  <p class="special-kicker">Christmas</p>
  <h1>{E(title)}</h1>
  <p class="special-meta"><time datetime="{s['date']}">December 25, 2026</time> &middot; Special Articles &middot; King James Version</p>
  {share_top}
  <figure class="special-cover"><img src="/assets/covers/birth-of-christ-why-december-25.webp" alt="A small nativity scene of Mary, Joseph, and the baby Jesus, photographed against warm golden lights" width="1200" height="750" fetchpriority="high"></figure>

  <aside class="bible-key" aria-label="Key verse">
    <p class="bible-key-label">Key verse</p>
    <blockquote class="bible-key-text">
      <p class="bible-verse"><sup class="bible-vn">2:11</sup>{key_body}</p>
    </blockquote>
    <p class="bible-key-ref">Luke 2:11 (KJV)</p>
  </aside>

  <details class="special-story">
    <summary>The Christmas story (Luke 2:1–20, KJV)</summary>
{verse_block(s['luke'], 2, s, 'Luke')}
    <p class="special-note">Scripture quotations are from the King James Version, which is in the public domain in the United States.</p>
  </details>

{word_help.box_html(s)}

  <p>Christmas is the day Christians remember the birth of Jesus Christ. The Gospels tell that birth as history: a real child, born in Bethlehem, announced by angels, and sought by wise men. Scripture does not give the day of the year on which he was born. The date Christians keep, December 25, comes from the life of the early church, and it is worth knowing both what the Bible says and what history can honestly tell us.</p>

  <h2>The birth in Luke's Gospel</h2>
  <p>Luke sets the birth in the reign of Caesar Augustus, when a decree went out that all the world should be taxed. Joseph went up from Nazareth to Bethlehem, "the city of David," because he was of the house and lineage of David. Mary, his espoused wife, was great with child. While they were there, she brought forth her firstborn son, wrapped him in swaddling clothes, and laid him in a manger, "because there was no room for them in the inn."</p>
  <p>That same night, shepherds were in the field keeping watch over their flock. The angel of the Lord came upon them, and the glory of the Lord shone round about them. The angel said, "Fear not: for, behold, I bring you good tidings of great joy, which shall be to all people. For unto you is born this day in the city of David a Saviour, which is Christ the Lord." The sign was the babe wrapped in swaddling clothes and lying in a manger.</p>
  <blockquote><p>"Glory to God in the highest, and on earth peace, good will toward men." (Luke 2:14, KJV)</p></blockquote>
  <p>A multitude of the heavenly host praised God with those words. The shepherds went with haste to Bethlehem and found Mary, Joseph, and the babe lying in a manger. They made known what they had been told. Mary kept these things and pondered them in her heart. The shepherds returned, glorifying and praising God.</p>

  <h2>The birth in Matthew's Gospel</h2>
  <p>Matthew tells the same birth from Joseph's side, and then tells of visitors who came later. Mary was found with child of the Holy Ghost before she and Joseph came together. Joseph, a just man, was minded to put her away privily. The angel of the Lord appeared to him in a dream and said, "Joseph, thou son of David, fear not to take unto thee Mary thy wife: for that which is conceived in her is of the Holy Ghost. And she shall bring forth a son, and thou shalt call his name JESUS: for he shall save his people from their sins."</p>
  <details class="special-story">
    <summary>Matthew 1:18–25 (KJV)</summary>
{verse_block(s['matthew_1'], 1, s, 'Matthew')}
  </details>
  <p>Matthew says this was done so that the word spoken by the prophet would be fulfilled: "Behold, a virgin shall be with child, and shall bring forth a son, and they shall call his name Emmanuel, which being interpreted is, God with us." Joseph did as the angel commanded. He took Mary as his wife and called the child's name Jesus.</p>
  <p>After Jesus was born in Bethlehem of Judaea, in the days of Herod the king, wise men from the east came to Jerusalem asking, "Where is he that is born King of the Jews? for we have seen his star in the east, and are come to worship him." Herod was troubled, and all Jerusalem with him. The chief priests and scribes answered from the prophet that the Christ would be born in Bethlehem. Herod sent the wise men there. The star went before them and stood over where the young child was. They rejoiced, came into the house, saw the young child with Mary his mother, and worshipped him. They presented gifts of gold, frankincense, and myrrh, and, warned by God in a dream, they went home another way.</p>
  <details class="special-story">
    <summary>Matthew 2:1–12 (KJV)</summary>
{verse_block(s['matthew_2'], 2, s, 'Matthew')}
  </details>
  <p>Matthew does not say the wise men arrived on the night of the birth. Luke's shepherds come to the manger; Matthew's wise men come to a house and see a young child. Both accounts agree that Jesus was born in Bethlehem.</p>

  <h2>Promises fulfilled</h2>
  <p>The birth of Christ is not an unexpected turn in the story of Scripture. Long before Bethlehem, God spoke of the child who would come.</p>
  <p>Isaiah promised a sign:</p>
  <blockquote><p>"Therefore the Lord himself shall give you a sign; Behold, a virgin shall conceive, and bear a son, and shall call his name Immanuel." (Isaiah 7:14, KJV)</p></blockquote>
  <p>Matthew applies that promise to Jesus and explains the name: God with us. The child is not only a messenger from God. In him, God comes to dwell with his people.</p>
  <p>Isaiah also spoke of the child who would reign:</p>
  <blockquote><p>"For unto us a child is born, unto us a son is given: and the government shall be upon his shoulder: and his name shall be called Wonderful, Counsellor, The mighty God, The everlasting Father, The Prince of Peace." (Isaiah 9:6, KJV)</p></blockquote>
  <p>The child born in Bethlehem is the Son given. His names speak of wisdom, divine power, care, and peace.</p>
  <p>Micah named the place:</p>
  <blockquote><p>"But thou, Bethlehem Ephratah, though thou be little among the thousands of Judah, yet out of thee shall he come forth unto me that is to be ruler in Israel; whose goings forth have been from of old, from everlasting." (Micah 5:2, KJV)</p></blockquote>
  <p>Bethlehem was little among the thousands of Judah, yet the ruler would come from there. Matthew records that the scribes pointed Herod to this prophecy. The ruler's goings forth are "from of old, from everlasting," which Christians understand as pointing to the eternal Son, not to a ruler who began to exist only at his birth.</p>

  <h2>Why the birth matters</h2>
  <p>Christians celebrate the birth of Christ because of who he is and why he came.</p>
  <blockquote><p>"And the Word was made flesh, and dwelt among us, (and we beheld his glory, the glory as of the only begotten of the Father,) full of grace and truth." (John 1:14, KJV)</p></blockquote>
  <p>John has already said that the Word was with God, and that the Word was God. Then he says the Word was made flesh. The birth in Bethlehem is the incarnation: the eternal Son of God took on human nature and dwelt among us. The manger holds the one through whom all things were made.</p>
  <blockquote><p>"But when the fulness of the time was come, God sent forth his Son, made of a woman, made under the law, To redeem them that were under the law, that we might receive the adoption of sons." (Galatians 4:4–5, KJV)</p></blockquote>
  <p>Paul ties the sending of the Son to redemption. Jesus was born of a woman, under the law, to redeem those under the law, so that believers might receive adoption as sons. Christmas looks ahead to the cross and the empty tomb. The child was named Jesus because he would save his people from their sins.</p>

  <h2>Why December 25?</h2>
  <p class="special-tradition">Church tradition, not Scripture. The history below is from the life of the early church. The Bible does not give the date of Jesus's birth.</p>
  <p>Scripture does not give the date of Jesus's birth. Luke says the shepherds were keeping watch by night, but he does not name the month or the day. No Gospel gives a calendar date. Christians should not claim that the Bible sets December 25 as the birthday of Christ.</p>
  <p>Early Christians did reason about the date. Some believed that Christ was conceived on March 25, a date traditionally tied to his passion. Counting nine months from March 25 brings the birth to December 25. Augustine, writing in the early fifth century, says that Christ "is believed to have been conceived on the 25th of March, upon which day also he suffered," and that "he was born, according to tradition, upon December the 25th." That is a tradition of the church, not a statement of Scripture.</p>
  <p>By the fourth century, Christians in Rome were celebrating the birth of Christ on December 25. The Chronography of 354, a Roman calendar collection, lists for the eighth day before the Kalends of January, which is December 25, that Christ was born in Bethlehem of Judea. That notice is the earliest firm record of the celebration on that date. It does not prove the day on which Jesus was born.</p>
  <p>Historians also note that December 25 sat near Roman winter festivals. Christians chose to celebrate Christ, "the true Light, which lighteth every man that cometh into the world" (John 1:9, KJV), at that time of year. The meaning of the day is not a Roman festival. It is the birth of the Saviour.</p>

  <h2>What Christmas means for a believer</h2>
  <p>For a Christian, Christmas is a day to remember that God kept his promises. The virgin conceived. The child was born in Bethlehem. The angels announced a Saviour. The Word was made flesh.</p>
  <p>It is also a day to receive that gift personally. The good tidings are of great joy for all people, and they call for a response like that of the shepherds, who went to see, and like that of Mary, who pondered these things in her heart. The one born in Bethlehem came to save his people from their sins and to bring them into God's family. Christmas is joy because God came near, and because the child in the manger is Christ the Lord.</p>

  <h2>A prayer for Christmas</h2>
  <p>Father, thank you that you sent your Son, born in Bethlehem, to be my Saviour. Thank you that the Word was made flesh and dwelt among us, full of grace and truth. Help me to ponder these things in my heart, to glorify and praise you, and to share the good tidings of great joy. Let me trust Jesus Christ, the true Light, and walk in his grace. In his name I pray. Amen.</p>

{signup_box(compact=True, default="bible", uid="special-christmas")}
  {share_bottom}
  <nav class="bible-study-nav" aria-label="Special article navigation">
    <p class="bible-all"><a href="/bible/special/">See all studies</a></p>
  </nav>
</article>
</main>
{bb.FOOTER}
{share_script()}
{SIGNUP_SCRIPT}
</body>
</html>
"""
    return page


def render_index(s):
    title = "Special Articles | Posted Weekly"
    desc = "Occasional features in the Bible section, with no study questions. The first is the Christmas article on the birth of Christ."
    canon = BASE + "/bible/special/"
    ld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "Special Articles",
        "description": desc,
        "url": canon,
    }
    return f"""<!doctype html>
<html lang="en">
<head>
{bb.GA}
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{canon}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/styles.css">
{bb.PAGE_CSS}
{CSS}
<script type="application/ld+json">
{json.dumps(ld, indent=2, ensure_ascii=False)}
</script>
</head>
<body class="bible-page special-page bible-landing">
<a class="skip" href="#main">Skip to content</a>
{bb.NAV}
{bb.bible_tabs("special")}
<main id="main">
<div class="wrap special-list">
  <header class="bible-land-head">
    <h1>Special Articles</h1>
    <p>Occasional articles for special days. No study questions.</p>
  </header>
{signup_bar(uid="special-bar", default="bible")}
  <section class="bible-land" aria-label="Special Articles">
    <div class="bible-land-cards">
{bb.landing_card(
    href="/bible/special/the-birth-of-christ.html",
    title=s["title"],
    ref="Luke 2:1–20",
    date=s["date"],
    desc="What Luke and Matthew say about the birth of Christ, and why Christians celebrate it on December 25.",
    thumb="/assets/covers/birth-of-christ-why-december-25.webp",
    thumb_alt="A small nativity scene of Mary, Joseph, and the baby Jesus, photographed against warm golden lights",
)}
    </div>
  </section>
</div>
</main>
{bb.FOOTER}
{SIGNUP_SCRIPT}
</body>
</html>
"""


def main():
    s = json.load(open(os.path.join(SPECIAL, "the-birth-of-christ.json"), encoding="utf-8"))
    os.makedirs(SPECIAL, exist_ok=True)
    with open(os.path.join(SPECIAL, "the-birth-of-christ.html"), "w", encoding="utf-8") as f:
        f.write(render_article(s))
    print("built bible/special/the-birth-of-christ.html")
    with open(os.path.join(SPECIAL, "index.html"), "w", encoding="utf-8") as f:
        f.write(render_index(s))
    print("built bible/special/index.html")


def refresh_preview_images():
    """Give every article page its own social/search preview image (og_preview.py)."""
    import sys as _sys
    if SITE not in _sys.path:
        _sys.path.insert(0, SITE)
    try:
        import og_preview
        og_preview.refresh_after_build()
    except Exception as exc:
        print(f"preview images not updated: {exc}")


if __name__ == "__main__":
    main()
    refresh_preview_images()
