"""Share buttons for Posted Weekly pages (added Dec 25, 2026, at Seth's request).

Used by news/build_news.py (news articles and dated editions) and
bible/build_bible.py (study pages, not the printable guides), and by
blog/add_share_buttons.py for the static blog posts.

share_row() returns one "Share" row. Put it near the top under the headline/deck
and again at the end of the article. share_script() returns the one small
first-party script (/assets/share.js) that powers Copy link, the native Share
button and the GA4 share events. No third-party share scripts, SDKs or pixels.
"""
import html
from urllib.parse import quote

E = html.escape


def q(s):
    return quote(str(s), safe="")


ICONS = {
    "facebook": '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="currentColor" d="M13.5 21v-7.2h2.5l.4-3h-2.9V8.9c0-.9.3-1.5 1.5-1.5h1.5V4.7c-.3 0-1.2-.1-2.2-.1-2.2 0-3.7 1.3-3.7 3.8v2.4H8v3h2.6V21h2.9z"/></svg>',
    "x": '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="currentColor" d="M17.6 3h3l-6.6 7.6L21.8 21h-6.1l-4.8-6.2L5.4 21h-3l7.1-8.1L2.4 3h6.2l4.3 5.7L17.6 3zm-1.1 16.2h1.7L7.6 4.7H5.8l10.7 14.5z"/></svg>',
    "sms": '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round" d="M4 5.5h16v10.5H9.5L5 19.5V16H4z"/></svg>',
    "email": '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><rect x="3.5" y="5.5" width="17" height="13" rx="2" fill="none" stroke="currentColor" stroke-width="1.9"/><path fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round" d="M4.5 7l7.5 6 7.5-6"/></svg>',
    "copy": '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" d="M9.5 14.5l5-5"/><path fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" d="M13 6.5l1.3-1.3a3.5 3.5 0 0 1 5 5L18 11.5M11 17.5l-1.3 1.3a3.5 3.5 0 0 1-5-5L6 12.5"/></svg>',
    "native": '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" d="M12 15V4m0 0L8.5 7.5M12 4l3.5 3.5"/><path fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" d="M7 10H5.5v10h13V10H17"/></svg>',
}


def share_row(url, title, content_type, item_id, position="top", label="Share", email_line=None):
    """One share row.

    url           canonical URL that gets shared (absolute)
    title         headline used as the share text / email subject
    content_type  'news' | 'bible' | 'blog' (GA4 content_type)
    item_id       slug (GA4 item_id)
    position      'top' or 'bottom' (only changes spacing classes)
    """
    if email_line is None:
        email_line = "I thought you might like this from Posted Weekly:"
    fb = "https://www.facebook.com/sharer/sharer.php?u=" + q(url)
    x = "https://x.com/intent/post?text=" + q(title) + "&url=" + q(url)
    sms = "sms:?&body=" + q(title + " " + url)
    mail = "mailto:?subject=" + q(title) + "&body=" + q(email_line + " " + url)
    cls = "share-row share-row-" + position
    return f"""<div class="{cls}" data-share data-share-url="{E(url)}" data-share-title="{E(title)}" data-share-type="{E(content_type)}" data-share-id="{E(item_id)}" role="group" aria-label="{E(label)}">
  <span class="share-label" aria-hidden="true">Share</span>
  <a class="share-btn" data-share-method="facebook" href="{E(fb)}" target="_blank" rel="noopener" aria-label="Share on Facebook">{ICONS["facebook"]}<span>Facebook</span></a>
  <a class="share-btn" data-share-method="x" href="{E(x)}" target="_blank" rel="noopener" aria-label="Share on X">{ICONS["x"]}</a>
  <a class="share-btn share-btn-sms" data-share-method="sms" href="{E(sms)}" aria-label="Share by text message">{ICONS["sms"]}<span>Text</span></a>
  <a class="share-btn" data-share-method="email" href="{E(mail)}" aria-label="Share by email">{ICONS["email"]}<span>Email</span></a>
  <button class="share-btn" type="button" data-share-method="copy" aria-label="Copy link">{ICONS["copy"]}<span>Copy link</span></button>
  <button class="share-btn share-btn-native" type="button" data-share-method="native" aria-label="More sharing options" hidden>{ICONS["native"]}<span>Share&hellip;</span></button>
  <span class="share-status" role="status" aria-live="polite"></span>
</div>"""


def share_script():
    return '<script src="/assets/share.js" defer></script>'
