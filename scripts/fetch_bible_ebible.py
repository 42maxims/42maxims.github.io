"""Fetches public-domain Bible translations for Arabic, German and Russian from eBible.org and adds them to data/i18n/bible.json.

Arabic: Van Dyck (Smith–Van Dyck, 1865), eBible.org "arb-vd" (public domain), cross-checked against getbible.net "arabicsv".
German: Lutherbibel 1912, eBible.org "deu1912" (public domain), cross-checked against bibel-online.net "luther_1912".
Russian: Synodal translation (1876), eBible.org "russyn" (public domain), cross-checked against getbible.net "synodal".
Portuguese, Japanese and Hindi have no entries: no edition was found whose public-domain status and exact text could both be
confirmed (SPEC §3.5), so those pages show the verified English only.

Run by hand (network): python3 scripts/fetch_bible_ebible.py. The build never fetches anything. Each entry keeps the whole
verse(s) as printed in the eBible.org text, the localized reference and the eBible.org chapter page the text can be read on.
A verse is left out (English only) when the two sources disagree after normalisation (case, punctuation, Arabic vowel marks).
Where the edition numbers a verse differently from the KJV (psalm titles counted as verses; the Synodal's Greek psalm
numbering), NUMBERING maps the KJV reference to the edition's own."""
import html, io, json, os, re, sys, time, unicodedata, urllib.request, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDITIONS = {
    "ar": {"ebible": "arb-vd", "version": "ترجمة فاندايك (1865)", "check": ("getbible", "arabicsv")},
    "de": {"ebible": "deu1912", "version": "Lutherbibel 1912", "check": ("bibelonline", "luther_1912")},
    "ru": {"ebible": "russyn", "version": "Синодальный перевод (1876)", "check": ("getbible", "synodal")},
}
# book: (USFM code, getbible number, bibel-online slug, Arabic, German, Russian)
BOOKS = {
    "Genesis": ("GEN", 1, "1_mose", "التكوين", "1. Mose", "Бытие"),
    "Exodus": ("EXO", 2, "2_mose", "الخروج", "2. Mose", "Исход"),
    "Leviticus": ("LEV", 3, "3_mose", "اللاويين", "3. Mose", "Левит"),
    "Deuteronomy": ("DEU", 5, "5_mose", "التثنية", "5. Mose", "Второзаконие"),
    "Joshua": ("JOS", 6, "josua", "يشوع", "Josua", "Иисус Навин"),
    "Job": ("JOB", 18, "hiob", "أيوب", "Hiob", "Иов"),
    "Psalms": ("PSA", 19, "psalm", "المزامير", "Psalm", "Псалтирь"),
    "Proverbs": ("PRO", 20, "sprueche", "الأمثال", "Sprüche", "Притчи"),
    "Ecclesiastes": ("ECC", 21, "prediger", "الجامعة", "Prediger", "Екклесиаст"),
    "Micah": ("MIC", 33, "micha", "ميخا", "Micha", "Михей"),
    "Zechariah": ("ZEC", 38, "sacharja", "زكريا", "Sacharja", "Захария"),
    "Matthew": ("MAT", 40, "matthaeus", "متى", "Matthäus", "От Матфея"),
    "Luke": ("LUK", 42, "lukas", "لوقا", "Lukas", "От Луки"),
    "John": ("JOH", 43, "johannes", "يوحنا", "Johannes", "От Иоанна"),
    "Acts": ("ACT", 44, "apostelgeschichte", "أعمال الرسل", "Apostelgeschichte", "Деяния"),
    "Romans": ("ROM", 45, "roemer", "رومية", "Römer", "К Римлянам"),
    "1 Corinthians": ("1CO", 46, "1_korinther", "كورنثوس الأولى", "1. Korinther", "1-е Коринфянам"),
    "2 Corinthians": ("2CO", 47, "2_korinther", "كورنثوس الثانية", "2. Korinther", "2-е Коринфянам"),
    "Galatians": ("GAL", 48, "galater", "غلاطية", "Galater", "К Галатам"),
    "Ephesians": ("EPH", 49, "epheser", "أفسس", "Epheser", "К Ефесянам"),
    "Philippians": ("PHI", 50, "philipper", "فيلبي", "Philipper", "К Филиппийцам"),
    "Colossians": ("COL", 51, "kolosser", "كولوسي", "Kolosser", "К Колоссянам"),
    "1 Thessalonians": ("1TH", 52, "1_thessalonicher", "تسالونيكي الأولى", "1. Thessalonicher", "1-е Фессалоникийцам"),
    "1 Timothy": ("1TI", 54, "1_timotheus", "تيموثاوس الأولى", "1. Timotheus", "1-е Тимофею"),
    "2 Timothy": ("2TI", 55, "2_timotheus", "تيموثاوس الثانية", "2. Timotheus", "2-е Тимофею"),
    "Hebrews": ("HEB", 58, "hebraeer", "العبرانيين", "Hebräer", "К Евреям"),
    "James": ("JAM", 59, "jakobus", "يعقوب", "Jakobus", "Иакова"),
}
LANG_COL = {"ar": 3, "de": 4, "ru": 5}
# KJV reference -> (chapter, first verse, last verse) in the edition's own numbering, where it differs.
# eBible's Luther 1912 already follows the KJV numbering (its own number, where different, is given in brackets and used for the
# reference label); the Synodal keeps its own.
NUMBERING = {
    "ru": {"Ecclesiastes 5:5": (5, 4, 4), "Proverbs 13:20": (13, 21, 21), "Psalms 34:14": (33, 15, 15), "Psalms 46:10": (45, 11, 11), "Psalms 82:3": (81, 3, 3), "Psalms 90:12": (89, 12, 12),
           "Psalms 118:1": (117, 1, 1), "Psalms 118:24": (117, 24, 24)},
}
SKIP = {}  # lang -> {KJV ref: reason}; filled after review of mismatches


def get(url):
    last = None
    for i in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (42maxims-bible-pd/1.0; +https://42maxims.com)"})
            return urllib.request.urlopen(req, timeout=60).read()
        except Exception as e:
            last = e; time.sleep(2 + 3 * i)
    raise last


def ebible_text(eid):
    z = zipfile.ZipFile(io.BytesIO(get(f"https://ebible.org/Scriptures/{eid}_vpl.zip")))
    out = {}
    for line in z.read(f"{eid}_vpl.txt").decode("utf-8-sig").splitlines():
        m = re.match(r"^(\w{3}) (\d+):(\d+) (.*)$", line)
        if m:
            out[(m.group(1), int(m.group(2)), int(m.group(3)))] = m.group(4).strip()
    return out


_cache = {}


def check_chapter(kind, code, book, ch):
    if kind == "getbible":
        key = (kind, code, BOOKS[book][1], ch)
        if key not in _cache:
            _cache[key] = {v["verse"]: v["text"].strip() for v in json.loads(get(f"https://api.getbible.net/v2/{code}/{BOOKS[book][1]}/{ch}.json"))["verses"]}
        return _cache[key]
    else:
        key = (kind, code, book, ch)
        if key not in _cache:
            page = get(f"https://www.bibel-online.net/buch/{code}/{BOOKS[book][2]}/{ch}/").decode("utf-8")
            d = {}
            segs = re.split(r"<sub>(\d+)</sub>\s*<span class=\"vers-hover\">", page)
            for i in range(1, len(segs) - 1, 2):
                body = re.sub(r"<sub>.*?</sub>", "", segs[i + 1], flags=re.S).split("</span>")[0]
                d[int(segs[i])] = " ".join(html.unescape(re.sub(r"<[^>]+>", "", body)).split())
            _cache[key] = d
        return _cache[key]


def norm(t):
    t = unicodedata.normalize("NFKD", t)
    t = "".join(c for c in t if not unicodedata.category(c).startswith("M") and c != "\u0640")
    t = t.replace("ٱ", "ا").replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ى", "ي").replace("ة", "ه")
    t = t.lower().replace("ё", "е")
    return " ".join(re.sub(r"[\W_]+", " ", t).split())


def main():
    path = os.path.join(ROOT, "data", "i18n", "bible.json")
    data = json.load(open(path, encoding="utf-8"))
    refs = sorted(data["verses"])
    report = []
    for lang, ed in EDITIONS.items():
        text = ebible_text(ed["ebible"])
        for ref in refs:
            m = re.match(r"^(.+) (\d+):(\d+)(?:-(\d+))?$", ref)
            book, ch, v1 = m.group(1), int(m.group(2)), int(m.group(3)); v2 = int(m.group(4) or v1)
            data["verses"][ref].pop(lang, None)
            if ref in SKIP.get(lang, {}):
                report.append((lang, ref, "skipped: " + SKIP[lang][ref])); continue
            ech, ev1, ev2 = NUMBERING.get(lang, {}).get(ref, (ch, v1, v2))
            code = BOOKS[book][0]
            parts = [text.get((code, ech, v)) for v in range(ev1, ev2 + 1)]
            if not all(parts):
                report.append((lang, ref, "missing in eBible text")); continue
            own = re.match(r"^\[(\d+):(\d+)\]\s*", parts[0])
            parts = [re.sub(r"^\[\d+:\d+\]\s*", "", x) for x in parts]
            t = " ".join(parts)
            found = []
            for x in parts:
                hit = None
                for c in (ech, ech - 1, ech + 1):
                    if c < 1:
                        continue
                    try:
                        chap = check_chapter(ed["check"][0], ed["check"][1], book, c)
                    except Exception:
                        continue
                    hit = next(((c, n) for n, y in chap.items() if norm(y) == norm(x)), None)
                    if hit:
                        break
                found.append(hit)
            if not all(found):
                report.append((lang, ref, f"sources disagree: {t!r}")); continue
            if lang == "de":   # label with Luther's own numbering, as on bibel-online.net
                lch, lv1, lv2 = found[0][0], found[0][1], found[-1][1]
            else:
                lch, lv1, lv2 = ech, ev1, ev2
            name = BOOKS[book][LANG_COL[lang]]
            local = f"{name} {lch}:{lv1}" + (f"-{lv2}" if lv2 != lv1 else "")
            url = f"https://ebible.org/{ed['ebible']}/{code}{(f'{ech:03d}' if code == 'PSA' else f'{ech:02d}')}.htm"
            data["verses"][ref][lang] = {"text": t, "ref": local, "version": ed["version"], "url": url}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1); f.write("\n")
    for r in report:
        print(*r)
    print({l: sum(1 for v in data["verses"].values() if l in v) for l in EDITIONS})


if __name__ == "__main__":
    main()
