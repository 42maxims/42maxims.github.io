"""Fetches public-domain Bible translations for every KJV quote in data/maxims.json and writes data/i18n/bible.json.

VERSIONS lists, per page language (i18n.LANGS), the candidate public-domain editions in order of preference; the first one that
yields the verse and passes its cross-check is kept. A language with no edition gets no verse (its pages show the English only).
Current editions:
Spanish: Reina-Valera 1909 (Bible Gateway "RVA", cross-checked against getbible.net "valera" = Reina Valera 1909).
French: Louis Segond 1910 (Bible Gateway "LSG", cross-checked against getbible.net "ls1910").
Chinese: Chinese Union Version 1919, simplified characters (Bible Gateway "CUVS").
Run by hand (network): python3 scripts/fetch_bible_pd.py [--refresh]. The build never fetches anything.
Each entry keeps the exact verse text as published (whole verses, even when the English quote is part of a verse) and its URL.
Without --refresh, entries already in bible.json are kept and only languages missing from an entry are fetched (so a verse left
out after a cross-check mismatch is tried again on every run).
Allowed source hosts are checked by scripts/validate.py (BIBLE_HOSTS)."""
import html, json, os, re, sys, time, unicodedata, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from i18n import LANGS, NO_SPACE  # noqa: E402  (the language list lives in i18n.py)

# lang -> candidate editions, tried in order. Each edition: "name" (label shown on the page and stored as "version"),
# "gateway" (Bible Gateway version code the text is fetched from) and "getbible" (getbible.net translation used as an
# independent cross-check, or None when there is no second source). An empty list means no public-domain verse yet.
VERSIONS = {
    "es": [{"name": "Reina-Valera 1909", "gateway": "RVA", "getbible": "valera"}],
    "fr": [{"name": "Louis Segond 1910", "gateway": "LSG", "getbible": "ls1910"}],
    "de": [],
    "pt": [],
    "ru": [],
    "zh": [{"name": "和合本 1919（简体）", "gateway": "CUVS", "getbible": None}],
    "ja": [],
    "hi": [],
    "ar": [],
}
assert set(VERSIONS) == set(LANGS), "VERSIONS needs one entry (possibly an empty list) per language in i18n.LANGS"
REF = re.compile(r"^((?:[1-3] )?[A-Z][a-z]+(?: of [A-Z][a-z]+)?) (\d+):(\d+)(?:[-–](\d+))?\b")
BOOKS = ["Genesis", "Exodus", "Leviticus", "Numbers", "Deuteronomy", "Joshua", "Judges", "Ruth", "1 Samuel", "2 Samuel", "1 Kings",
         "2 Kings", "1 Chronicles", "2 Chronicles", "Ezra", "Nehemiah", "Esther", "Job", "Psalms", "Proverbs", "Ecclesiastes",
         "Song of Solomon", "Isaiah", "Jeremiah", "Lamentations", "Ezekiel", "Daniel", "Hosea", "Joel", "Amos", "Obadiah", "Jonah",
         "Micah", "Nahum", "Habakkuk", "Zephaniah", "Haggai", "Zechariah", "Malachi", "Matthew", "Mark", "Luke", "John", "Acts",
         "Romans", "1 Corinthians", "2 Corinthians", "Galatians", "Ephesians", "Philippians", "Colossians", "1 Thessalonians",
         "2 Thessalonians", "1 Timothy", "2 Timothy", "Titus", "Philemon", "Hebrews", "James", "1 Peter", "2 Peter", "1 John",
         "2 John", "3 John", "Jude", "Revelation"]
CJK = r"[\u3000-\u303f\u3400-\u9fff\uff00-\uffef]"


def kjv_ref(q):
    """(book, chapter, first verse, last verse) of a KJV quote, from the start of its work field; None for other quotes."""
    if not re.search(r"KJV|King James", q.get("work", "") + q.get("translation", "")):
        return None
    m = REF.match(q["work"])
    if not m:
        raise SystemExit(f"cannot read a Bible reference from {q['work']!r}")
    book = {"Psalm": "Psalms"}.get(m.group(1), m.group(1))
    if book not in BOOKS:
        raise SystemExit(f"unknown book {book!r} in {q['work']!r}")
    return book, int(m.group(2)), int(m.group(3)), int(m.group(4) or m.group(3))


def ref_key(r):
    book, ch, v1, v2 = r
    return f"{book} {ch}:{v1}" + (f"-{v2}" if v2 != v1 else "")


def get(url):
    last = None
    for i in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "42maxims-bible-pd/1.0 (+https://42maxims.com)"})
            return urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
        except Exception as e:  # retry transient errors
            last = e; time.sleep(2 + 3 * i)
    raise last


def clean(t, lang):
    t = re.sub(r"<sup[^>]*>.*?</sup>", "", t, flags=re.S)
    t = re.sub(r'<span class="chapternum">.*?</span>', "", t, flags=re.S)
    t = html.unescape(re.sub(r"<[^>]+>", "", t))
    t = " ".join(t.split())
    if lang in NO_SPACE:
        t = re.sub(rf"(?<={CJK}) | (?={CJK})", "", t)
    return unicodedata.normalize("NFC", t)


# Bible Gateway labels CUVS references with traditional-character book names (and 歌林多 for Corinthians); the zh pages use
# the standard simplified CUV names.
ZH_BOOKS = {"以弗所書": "以弗所书", "使徒行傳": "使徒行传", "傳道書": "传道书", "出埃及記": "出埃及记", "利未記": "利未记", "創世記": "创世记", "加拉太書": "加拉太书", "希伯來書": "希伯来书", "帖撒羅尼迦前書": "帖撒罗尼迦前书", "彌迦書": "弥迦书", "提摩太前書": "提摩太前书", "提摩太後書": "提摩太后书", "撒迦利亞": "撒迦利亚书", "歌林多前書": "哥林多前书", "歌林多後書": "哥林多后书", "歌羅西書": "歌罗西书", "申命記": "申命记", "約伯記": "约伯记", "約書亞記": "约书亚记", "約翰福音": "约翰福音", "羅馬書": "罗马书", "腓立比書": "腓立比书", "詩篇": "诗篇", "雅各書": "雅各书", "馬太福音": "马太福音"}


def zh_book(local):
    m = re.match(r"^(\D+)(.*)$", local)
    return ZH_BOOKS.get(m.group(1), m.group(1)) + m.group(2) if m else local


def gateway(book, ch, v1, v2, lang, ed):
    ver = ed["gateway"]
    ref = ref_key((book, ch, v1, v2))
    url = "https://www.biblegateway.com/passage/?" + urllib.parse.urlencode({"search": ref, "version": ver})
    page = get(url)
    m = re.search(r'<div class="passage-text">(.*?)<div class="passage-scroller', page, re.S)
    if not m:
        raise SystemExit(f"no passage for {ref} {ver}")
    body = re.sub(r"<h[1-6][^>]*>.*?</h[1-6]>", "", m.group(1), flags=re.S)
    body = re.sub(r'<div class="footnotes">.*', "", body, flags=re.S)
    body = re.sub(r'<div class="crossrefs.*', "", body, flags=re.S)
    body = re.sub(r"<sup[^>]*>.*?</sup>", "", body, flags=re.S)
    body = re.sub(r'<span class="chapternum">.*?</span>', "", body, flags=re.S)
    verses = {}
    for cls, inner in re.findall(r'<span[^>]*class="text ([A-Za-z0-9]+-\d+-\d+)"[^>]*>(.*?)</span>', body, re.S):
        n = int(cls.rsplit("-", 1)[1])
        verses.setdefault(n, []).append(clean(inner, lang))
    want = list(range(v1, v2 + 1))
    if sorted(verses) != want:
        raise SystemExit(f"{ref} {ver}: got verses {sorted(verses)}")
    sep = "" if lang in NO_SPACE else " "
    text = sep.join(sep.join(x for x in verses[n] if x) for n in want).strip()
    note = re.match(r"^\((\d+):(\d+)\)", text)       # LSG prints its own verse number when it differs from the KJV's, e.g. (34:15)
    own = (int(note.group(1)), int(note.group(2))) if note else None
    text = re.sub(r"^\(\d+:\d+\)\s*", "", text)
    text = re.sub(r"\s+\(\d+:\d+\)\s*", " ", text)
    text = re.sub(r"\s+-$", "", text)                   # stray dash Bible Gateway leaves where a Selah/Pause note was
    loc = (re.search(r'<a href="/verse/[a-z]+/[^"]+">([^<]+?) in all', page)  # localized reference, e.g. "Proverbes 25:21"
           or re.search(r'class="dropdown-display-text">([^<]+?\d+:\d+(?:-\d+)?)</span>', page))  # passage pages (verse ranges)
    if not loc:
        raise SystemExit(f"{ref} {ver}: no localized reference on the page")
    local = clean(loc.group(1), lang)
    if lang == "zh":
        local = zh_book(local)
    if v2 != v1:  # the page links the first verse only; keep its localized book name and add the range
        local = re.sub(r"\s*\d+:\d+.*$", "", local) + ("" if lang in NO_SPACE else " ") + f"{ch}:{v1}-{v2}"
    return text, local, url, own


def getbible(book, ch, v1, v2, ed):
    abbr = ed.get("getbible")
    if not abbr:
        return None
    d = json.loads(get(f"https://api.getbible.net/v2/{abbr}/{BOOKS.index(book) + 1}/{ch}.json"))
    return " ".join(v["text"].strip() for v in d["verses"] if v1 <= v["verse"] <= v2)


def comparable(t):
    """Text for the cross-check: case, accents, the oe ligature, punctuation and LSG verse-number notes such as (34:15) ignored."""
    t = re.sub(r"\(\d+:\d+\)", "", t).replace("œ", "oe").replace("Œ", "Oe")
    t = "".join(ch for ch in unicodedata.normalize("NFKD", t) if not unicodedata.combining(ch))
    return re.sub(r"[^\w]", "", t.lower())


def main():
    D = json.load(open(os.path.join(ROOT, "data/maxims.json"), encoding="utf-8"))
    out_path = os.path.join(ROOT, "data/i18n/bible.json")
    old = json.load(open(out_path, encoding="utf-8")) if os.path.exists(out_path) else {"verses": {}}
    verses, mismatches = {}, []
    for q in D["quotes"]:
        r = kjv_ref(q)
        if not r:
            continue
        key = ref_key(r)
        if key in verses:
            continue
        refresh = "--refresh" in sys.argv or "--recheck" in sys.argv
        prev = dict(old["verses"].get(key, {}))
        # Languages with no edition here (ar, de, ru come from scripts/fetch_bible_ebible.py) keep their entries on --refresh.
        e = {l: x for l, x in prev.items() if not VERSIONS.get(l)} if refresh else prev
        for lang, editions in VERSIONS.items():
            if lang in e:
                continue
            for ed in editions:
                text, local, url, own = gateway(*r, lang, ed)
                book, ch, v1, v2 = r
                alt = getbible(book, own[0], own[1], own[1] + v2 - v1, ed) if own else getbible(*r, ed)
                time.sleep(0.4)
                if alt is not None and comparable(alt) != comparable(text):
                    mismatches.append((key, lang, ed["name"], text, alt))
                    continue  # the two sources disagree on the wording: try the next edition, else English only here
                e[lang] = {"text": text, "ref": local, "version": ed["name"], "url": url}
                break
        verses[key] = e
        print(key, "ok", flush=True)
    eds = "; ".join(f"{l}: " + ", ".join(e["name"] for e in v) for l, v in VERSIONS.items() if v)
    doc = {"_about": (f"Public-domain Bible translations shown beside the verified KJV text on translated pages ({eds}). Whole verses "
                      "as published, fetched by scripts/fetch_bible_pd.py with each URL recorded and cross-checked against "
                      "getbible.net where it has the same edition; Arabic, German and Russian by scripts/fetch_bible_ebible.py from eBible.org. Keyed by the KJV reference at the start of a quote's work field. "
                      "Never edit by hand."),
           "verses": dict(sorted(verses.items()))}
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1); f.write("\n")
    for m in mismatches:
        print("MISMATCH", *m, sep="\n  ")
    print(len(verses), "references,", len(mismatches), "cross-check mismatches")


if __name__ == "__main__":
    main()
