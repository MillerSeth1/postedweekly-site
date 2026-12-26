"""Word help from Strong's Concordance for Posted Weekly Bible studies.

Dictionary data: Open Scriptures Strong's dictionaries (Hebrew and Greek),
whose definitions are James Strong's public-domain dictionaries.
Tagged KJV: CrossWire / eBible.org KJV with Strong's numbers, public domain
in the United States, saved as OSIS text under bible/data/strongs/tagged/.
"""
import html
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "strongs")
E = html.escape

_DICT = None
_TAGGED = None


def _load_dict():
    global _DICT
    if _DICT is None:
        heb = json.load(open(os.path.join(DATA, "strongs-hebrew.json"), encoding="utf-8"))
        gr = json.load(open(os.path.join(DATA, "strongs-greek.json"), encoding="utf-8"))
        _DICT = {}
        for src, prefix in ((heb, "H"), (gr, "G")):
            for key, entry in src.items():
                num = prefix + str(int(re.sub(r"\D", "", key)))
                _DICT[num] = entry
    return _DICT


def normalize_strongs(code):
    code = code.strip().upper()
    m = re.fullmatch(r"([HG])0*(\d+)", code)
    if not m:
        raise ValueError(f"bad Strong's number: {code}")
    return f"{m.group(1)}{int(m.group(2))}"


def dictionary_entry(code):
    num = normalize_strongs(code)
    entry = _load_dict().get(num)
    if not entry:
        raise SystemExit(f"Strong's number {code} is not in the saved dictionaries")
    lemma = entry.get("lemma") or ""
    translit = entry.get("xlit") or entry.get("translit") or ""
    definition = (entry.get("strongs_def") or "").strip()
    return {
        "strongs": num,
        "lemma": lemma,
        "translit": translit,
        "definition": definition,
    }


def _load_tagged():
    global _TAGGED
    if _TAGGED is None:
        _TAGGED = {}
        folder = os.path.join(DATA, "tagged")
        wre = re.compile(r'<w(?:\s+lemma="([^"]*)")?>(.*?)</w>', re.S)
        for name in os.listdir(folder):
            if not name.endswith(".osis.txt"):
                continue
            book = name[:-len(".osis.txt")]
            for line in open(os.path.join(folder, name), encoding="utf-8"):
                m = re.match(r"(.+? \d+:\d+):\s*(.*)", line)
                if not m:
                    continue
                ref = m.group(1)
                tokens = []
                for lm, word in wre.findall(m.group(2)):
                    nums = [normalize_strongs(n) for n in re.findall(r"strong:([GH]\d+)", lm or "")]
                    tokens.append((word, nums))
                _TAGGED[ref] = tokens
    return _TAGGED


def tagged_numbers(ref, word):
    """Strong's numbers attached to this English word in this verse."""
    tokens = _load_tagged().get(ref)
    if tokens is None:
        return None
    found = []
    target = word.lower()
    for tok, nums in tokens:
        if tok.lower() == target:
            found.append(tuple(nums))
    return found


def verify_entry(entry):
    ref = entry["ref"]
    strongs = normalize_strongs(entry["strongs"])
    check_word = entry.get("tagged_word") or entry["word"]
    found = tagged_numbers(ref, check_word)
    if found is None:
        raise SystemExit(f"word help: no tagged text for {ref}")
    if not found:
        raise SystemExit(f"word help: '{check_word}' is not a tagged word in {ref}")
    numbers = {n for group in found for n in group}
    if numbers != {strongs}:
        raise SystemExit(
            f"word help: '{check_word}' in {ref} is tagged {sorted(numbers)}, not {strongs}"
        )
    if len(set(found)) != 1:
        raise SystemExit(f"word help: '{check_word}' in {ref} has mixed tags {found}")
    return True


def prepared(study):
    items = study.get("word_help") or []
    out = []
    for raw in items:
        verify_entry(raw)
        info = dictionary_entry(raw["strongs"])
        item = dict(raw)
        item.update(info)
        item["id"] = raw.get("id") or re.sub(r"[^a-z0-9]+", "-", raw["word"].lower()).strip("-")
        item["match"] = raw.get("match") or [raw["word"]]
        out.append(item)
    if items and not (5 <= len(items) <= 10):
        raise SystemExit(f"{study.get('slug')}: word_help should have 5-10 words, found {len(items)}")
    return out


def box_html(study, heading_id="word-help-title"):
    items = prepared(study)
    if not items:
        return ""
    rows = []
    for it in items:
        plain = ""
        if it.get("plain"):
            plain = f'<p class="wh-plain"><span>In plain English:</span> {E(it["plain"])}</p>'
        rows.append(f"""      <li class="wh-item" id="wh-{E(it['id'])}">
        <p class="wh-word"><a href="#wh-{E(it['id'])}">{E(it['word'])}</a> <span class="wh-ref">{E(it['ref'])}</span></p>
        <p class="wh-strongs"><span class="wh-num">{E(it['strongs'])}</span> <span class="wh-lemma" lang="{"he" if it["strongs"].startswith("H") else "el"}">{E(it['lemma'])}</span> <span class="wh-translit">{E(it['translit'])}</span></p>
        <p class="wh-def">{E(it['definition'])}</p>
        {plain}
      </li>""")
    return f"""  <section class="word-help" aria-labelledby="{heading_id}">
    <h2 id="{heading_id}">Word help (Strong's Concordance)</h2>
    <p class="wh-note">Older or important words in this passage, with the Strong's number and Strong's own short definition.</p>
    <ul class="wh-list">
{chr(10).join(rows)}
    </ul>
    <p class="wh-credit">Definitions from James Strong's Exhaustive Concordance (public domain), via the <a href="https://github.com/openscriptures/strongs" rel="noopener" target="_blank">Open Scriptures Strong's dictionary</a> (CC BY-SA).</p>
  </section>"""


def link_verse_text(text, ref, study):
    """Link box words in one verse to their Word help entries."""
    items = prepared(study)
    if not items or not text:
        return E(text)
    # Work on raw text, then escape pieces.
    spans = []
    for it in items:
        for phrase in it["match"]:
            check = it.get("tagged_word") or phrase
            found = tagged_numbers(ref, check)
            if not found:
                continue
            numbers = {n for group in found for n in group}
            if numbers != {it["strongs"]} or len(set(found)) != 1:
                continue
            flags = 0 if phrase[:1].isupper() else re.IGNORECASE
            pattern = re.compile(r"(?<![A-Za-z])" + re.escape(phrase) + r"(?![A-Za-z])", flags)
            for m in pattern.finditer(text):
                spans.append((m.start(), m.end(), it["id"]))
    if not spans:
        return E(text)
    spans.sort(key=lambda x: (x[0], -(x[1] - x[0])))
    chosen = []
    last = -1
    for start, end, wid in spans:
        if start < last:
            continue
        chosen.append((start, end, wid))
        last = end
    out = []
    pos = 0
    for start, end, wid in chosen:
        out.append(E(text[pos:start]))
        out.append(f'<a class="wh-link" href="#wh-{E(wid)}">{E(text[start:end])}</a>')
        pos = end
    out.append(E(text[pos:]))
    return "".join(out)


def guide_html(study, limit=None, plain=True):
    items = prepared(study)
    if limit:
        items = items[:limit]
    if not items:
        return ""
    rows = []
    for it in items:
        plain = f' <span class="wh-plain">In plain English: {E(it["plain"])}</span>' if plain and it.get("plain") else ""
        rows.append(
            f'<li><strong>{E(it["word"])}</strong> ({E(it["ref"])}) '
            f'{E(it["strongs"])} {E(it["lemma"])} {E(it["translit"])}: {E(it["definition"])}{plain}</li>'
        )
    return "<ul class=\"wh-guide\">\n" + "\n".join(rows) + "\n</ul>"


CSS = """
.word-help{margin:0 0 30px;padding:18px 20px 8px;background:var(--card);border:1px solid var(--line);border-radius:14px;box-shadow:var(--shadow-sm)}
.word-help h2{font-family:var(--serif);font-weight:600;font-size:26px;margin:0 0 6px;color:var(--green-dark)}
.wh-note{margin:0 0 12px;font-family:var(--sans);font-size:14px;line-height:1.45;color:var(--muted)}
.wh-credit{margin:10px 0 0;font-family:var(--sans);font-size:12px;line-height:1.4;color:var(--muted)}
.wh-list{list-style:none;margin:0;padding:0}
.wh-item{padding:10px 0 12px;border-top:1px solid var(--line)}
.wh-word{margin:0;font-family:var(--serif);font-size:20px;line-height:1.3;color:var(--green-dark)}
.wh-word a{color:inherit;text-decoration:none}
.wh-ref{font-family:var(--sans);font-size:13px;font-weight:600;color:var(--terra);margin-left:6px}
.wh-strongs{margin:3px 0 4px;font-family:var(--sans);font-size:14px;line-height:1.4}
.wh-num{font-weight:700;color:var(--green)}
.wh-lemma{font-size:18px;margin:0 4px}
.wh-translit{font-style:italic;color:var(--muted)}
.wh-def{margin:0;font-size:16px;line-height:1.5}
.wh-plain{margin:4px 0 0;font-size:15px;line-height:1.45;color:var(--muted)}
.wh-plain span{font-family:var(--sans);font-weight:700;font-size:12.5px;letter-spacing:.04em;text-transform:uppercase;color:var(--green)}
a.wh-link{color:inherit;text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:3px;text-decoration-color:var(--terra)}
@media (max-width:720px){
  .word-help{padding:16px 14px 6px}
  .word-help h2{font-size:23px}
  .wh-word{font-size:19px}
}
"""


def email_items(study, limit=4):
    return prepared(study)[:limit]


def email_html(study, limit=4):
    items = email_items(study, limit)
    if not items:
        return ""
    rows = []
    for it in items:
        rows.append(
            '<p style="margin:0 0 8px 0;font-family:Georgia,serif;font-size:15px;line-height:22px;color:#1E2320;">'
            + '<strong>' + E(it['word']) + '</strong> (' + E(it['ref']) + ') '
            + E(it['strongs']) + ' ' + E(it['lemma']) + ' <em>' + E(it['translit']) + '</em>: ' + E(it['definition']) + '</p>'
        )
    heading = '<h2 style="margin:0 0 8px 0;font-family:Georgia,serif;font-size:20px;line-height:26px;color:#163B30;">Word help (Strong' + chr(39) + 's Concordance)</h2>'
    return heading + ''.join(rows)


def email_text(study, limit=4):
    items = email_items(study, limit)
    if not items:
        return []
    out = ['WORD HELP (STRONG' + chr(39) + 'S CONCORDANCE)', '']
    for it in items:
        out.append(it['word'] + ' (' + it['ref'] + ') ' + it['strongs'] + ' ' + it['lemma'] + ' ' + it['translit'] + ': ' + it['definition'])
    out.append('')
    return out
