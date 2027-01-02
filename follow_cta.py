"""Static follow and subscribe calls to action. Safe to apply more than once."""
import re

FACEBOOK = "https://www.facebook.com/profile.php?id=61597882386554"
X = "https://x.com/PostedWeekly"
FORM = re.compile(r'<form class="brief-signup-form[^"]*".*?</form>', re.S)
EMAIL = re.compile(r'<input[^>]*type="email"[^>]*id="([^"]+)"[^>]*>')
HOME = re.compile(r"<!-- pw-follow:home -->")
CSS = '<link rel="stylesheet" href="/assets/follow.css">'


def social_links():
    return (
        f'<a class="pw-follow-btn" href="{FACEBOOK}" target="_blank" rel="noopener">Follow on Facebook</a>'
        f'<a class="pw-follow-btn" href="{X}" target="_blank" rel="noopener">Follow on X</a>'
    )


def panel(kind, form):
    tid = f"pw-follow-{kind}-title"
    return f"""<section class="pw-follow pw-follow-{kind}" aria-labelledby="{tid}">
    <div class="pw-follow-intro">
      <h2 id="{tid}">Follow Posted Weekly</h2>
      <p>Get clear, neutral U.S. news every morning, plus breaking news updates.</p>
      <div class="pw-follow-social">{social_links()}</div>
    </div>
    <div class="pw-follow-email">
      <p class="pw-follow-email-title">Get the free morning brief by email</p>
      {form}
    </div>
  </section>"""


def email_target(page):
    for m in FORM.finditer(page):
        form = m.group(0)
        inp = EMAIL.search(form)
        if not inp:
            continue
        # Bible pages preselect Bible studies; send those readers to the
        # homepage form, where the morning news brief is preselected.
        if '<input type="hidden" name="lists" value="bible">' in form:
            continue
        return "#" + inp.group(1)
    return "/#home-bar-signup-email"


def add_follow(page, rel):
    rel = rel.replace("\\", "/")
    if 'http-equiv="refresh"' in page:
        return page
    if '<footer><div class="wrap">' not in page and "<!-- pw-follow:footer -->" not in page:
        return page

    is_article = bool(re.match(r"news/\d{4}-\d{2}-\d{2}-.+\.html$", rel))
    if is_article and "<!-- pw-follow:article -->" not in page:
        src = re.search(r'<aside class="news-sources".*?</aside>', page, re.S)
        box = re.search(
            r'[ \t]*<section class="brief-signup brief-signup-compact" aria-labelledby="article-signup-title">.*?</section>',
            page, re.S)
        if src and box:
            form = FORM.search(box.group(0))
            if form:
                block = "  <!-- pw-follow:article -->" + panel("article", form.group(0)) + "<!-- /pw-follow:article -->"
                # Replace the existing email-only box, which sits right after the sources.
                page = page[:box.start()] + block + page[box.end():]

    if rel == "index.html" and not HOME.search(page) and "</main>" in page:
        form = FORM.search(page)
        if form:
            copied = form.group(0).replace("home-bar-signup-", "pw-home-signup-")
            copied = re.sub(r'\s*<p class="signup-bar-line"[^>]*>.*?</p>', "", copied, count=1, flags=re.S)
            block = ('  <!-- pw-follow:home --><div class="wrap pw-follow-home-wrap">'
                     + panel("home", copied)
                     + '</div><!-- /pw-follow:home -->\n')
            page = page.replace("</main>", block + "</main>", 1)

    if "<!-- pw-follow:footer -->" not in page:
        footer = (
            '<footer><!-- pw-follow:footer --><div class="wrap pw-follow-footer-wrap">'
            '<div class="pw-follow-footer">'
            '<p class="pw-follow-footer-title">Follow Posted Weekly</p>'
            '<div class="pw-follow-social">' + social_links()
            + f'<a class="pw-follow-btn pw-follow-mail" href="{email_target(page)}">Free morning brief by email</a>'
            + '</div></div></div><!-- /pw-follow:footer --><div class="wrap">'
        )
        page = page.replace('<footer><div class="wrap">', footer, 1)

    if CSS not in page:
        styles = '<link rel="stylesheet" href="/styles.css">'
        if styles in page:
            page = page.replace(styles, styles + "\n" + CSS, 1)
        else:
            page = page.replace("</head>", CSS + "\n</head>", 1)
    return page
