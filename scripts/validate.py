#!/usr/bin/env python3
"""Check data/maxims.json, data/voices.json and data/sources.json for schema mistakes.

Usage:  python3 scripts/validate.py            (exit 1 on errors)
        python3 scripts/validate.py --root DIR (check another checkout)

Every message names the file, the entry and how to fix it. The unit tests run this too
(tests/test_validate.py). Clip fields are checked separately in tests/test_clips.py.
"""
import json, os, re, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from i18n import LANGS as _LANGS, NO_SPACE as _NO_SPACE  # noqa: E402  (the language list lives in i18n.py)
SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
ERAS = ("axial", "classical", "medieval", "early-modern", "modern", "contemporary")
VERS = ("verified", "probable", "disputed", "unverified", "misattributed")
RELS = ("expresses", "similar", "partial", "contrasts")
VOICE_KINDS = ("person", "collective", "scripture", "legendary")
SOURCE_KINDS = ("book", "scripture", "talk", "article", "other")
CONFIDENCE = ("solid", "thin", "uncertain")
Q_REQUIRED = ("concept", "rel", "conf", "ver", "text", "thinker", "voice", "tradition", "era", "work", "source_id", "source")
Q_OPTIONAL = ("translation", "echoes", "clips")
NEEDS_URL = ("verified", "probable")  # unverified / misattributed / disputed may use "" when no source exists
# "Go deeper" books on concepts (display only, never scored). Free = a public-domain text host; buy = an Open Library page.
B_REQUIRED = ("title", "author")
B_OPTIONAL = ("voice", "source_id", "where", "why", "rel", "access", "url", "translation", "year")
B_RELS = ("core", "practice", "background")
B_ACCESS = ("free", "buy")
FREE_HOSTS = ("gutenberg.org", "sacred-texts.com", "wikisource.org", "archive.org", "accesstoinsight.org", "suttacentral.net",
              "sefaria.org", "ctext.org", "biblegateway.com")
BUY_HOSTS = ("openlibrary.org",)
BOOK_LINK_HOSTS = FREE_HOSTS[:3] + BUY_HOSTS  # in `links` these are books: they belong in `books`
BANNED_HOSTS = ("amazon.", "amzn.")  # no shop or affiliate links


def host(url):
    return re.sub(r"^https?://", "", url).split("/")[0].split(":")[0].lower()


def on(url, hosts):
    h = host(url)
    return any(h == d or h.endswith("." + d) for d in hosts)


def banned(url):
    h = host(url)
    return any(h.startswith(b) or ("." + b) in h for b in BANNED_HOSTS)


def check_books(where, books, V, S, err):
    """Errors for a concept's optional `books` list (see AGENTS.md, "Go deeper")."""
    if not isinstance(books, list):
        err(f"{where}: 'books' must be a list of book objects")
        return
    for j, b in enumerate(books):
        w = f"{where} books[{j}]"
        if not isinstance(b, dict):
            err(f"{w}: must be an object with at least 'title' and 'author'")
            continue
        w = f"{w} ('{short(b.get('title', '?'), 40)}')"
        for f in B_REQUIRED:
            if not (isinstance(b.get(f), str) and b[f].strip()):
                err(f"{w}: missing '{f}'")
        extra = [f for f in b if f not in B_REQUIRED + B_OPTIONAL]
        if extra:
            err(f"{w}: unknown field(s) {', '.join(extra)}; allowed optional fields: {', '.join(B_OPTIONAL)}")
        for f in ("where", "why", "translation"):
            if f in b and not (isinstance(b[f], str) and b[f].strip()):
                err(f"{w}: '{f}' must be a non-empty string (or leave it out)")
        if "voice" in b and b["voice"] not in V:
            err(f"{w}: unknown voice '{b['voice']}'; use a slug from data/voices.json or leave it out")
        if "source_id" in b and b["source_id"] not in S:
            err(f"{w}: unknown source_id '{b['source_id']}'; use a slug from data/sources.json or leave it out")
        if "rel" in b and b["rel"] not in B_RELS:
            err(f"{w}: rel '{b['rel']}' must be one of {', '.join(B_RELS)}")
        if "access" in b and b["access"] not in B_ACCESS:
            err(f"{w}: access '{b['access']}' must be one of {', '.join(B_ACCESS)}")
        if "year" in b and (isinstance(b["year"], bool) or not isinstance(b["year"], int)):
            err(f"{w}: year must be a whole number (negative for BCE), or leave it out")
        url = b.get("url")
        if url is None:
            if "access" in b:
                err(f"{w}: 'access' needs a 'url'")
            continue
        if not (isinstance(url, str) and url.startswith("https://")):
            err(f"{w}: url must start with https://")
            continue
        if banned(url):
            err(f"{w}: no Amazon or shop links; use Open Library (openlibrary.org) for modern books")
        elif "access" not in b:
            err(f"{w}: a book with a url needs 'access': \"free\" (public-domain text) or \"buy\" (Open Library page)")
        elif b["access"] == "free" and not on(url, FREE_HOSTS):
            err(f"{w}: a free book must link a public-domain text host ({', '.join(FREE_HOSTS)}), got {host(url)}")
        elif b["access"] == "buy" and not on(url, BUY_HOSTS):
            err(f"{w}: a modern book must link Open Library (openlibrary.org/works/... or openlibrary.org/search?q=...), got {host(url)}")


def _wordchars(text, sep):
    """Letters, combining marks and digits kept (Unicode categories L*, M*, N*), every run of anything else replaced by sep.
    Unlike \\W this keeps Devanagari vowel signs, Arabic diacritics and other combining marks inside their words."""
    out, gap = [], False
    for ch in unicodedata.normalize("NFC", text.lower()):
        if unicodedata.category(ch)[0] in "LMN":
            if gap and out:
                out.append(sep)
            out.append(ch); gap = False
        else:
            gap = True
    return "".join(out)


def norm(text):
    return _wordchars(text, " ")


def short(text, n=50):
    text = " ".join(str(text).split())
    return text if len(text) <= n else text[: n - 1] + "…"


# Stories (optional `story` on a concept): 300–500 words of plain prose in our own words that explain a maxim and end with a
# practical takeaway. They are new content awaiting owner approval (DECISIONS.md). Quoted text is only ever a quote from the
# dataset for the same maxim (word for word, in “curly quotes”) and its paragraph names who said it.
STORY_MIN_WORDS, STORY_MAX_WORDS = 250, 600
STORY_VERS = ("verified", "probable")  # never quote an unverified, disputed or misattributed line in a story
STORY_QUOTE = re.compile("\u201c([^\u201d]*)\u201d")


def story_names(q, V, S):
    """Names that count as attributing quote q inside a story paragraph (lowercase, apostrophes and punctuation ignored)."""
    out = set()
    for raw in (q.get("thinker", ""), V.get(q.get("voice"), {}).get("name", ""), S.get(q.get("source_id"), {}).get("title", "")):
        for part in re.split(r"[()]", raw):
            part = re.sub(r"^the\s+", "", part.strip(), flags=re.I)
            if part:
                out.add(norm(part))
                last = norm(part).split(" ")[-1]
                if len(last) >= 5:
                    out.add(last)
    return {n for n in out if n}


def check_story(where, c, qs, V, S, err):
    """Errors for a concept's optional `story` (see SPEC §3.1 and AGENTS.md)."""
    st = c["story"]
    if not (isinstance(st, str) and st.strip()):
        err(f"{where}: 'story' must be a non-empty string (or remove it)")
        return
    if st != st.strip():
        err(f"{where}: 'story' has leading or trailing whitespace")
    if re.search(r"[<>]|\"", st):
        err(f"{where}: 'story' is plain text: no HTML, and no straight double quotes (quote dataset text in “curly quotes” only)")
    n = len(st.split())
    if not STORY_MIN_WORDS <= n <= STORY_MAX_WORDS:
        err(f"{where}: story is {n} words; it must be {STORY_MIN_WORDS}–{STORY_MAX_WORDS} (aim for 300–500)")
    if st.count("\u201c") != st.count("\u201d"):
        err(f"{where}: story has unbalanced “ ” quotation marks")
    pool = [q for q in qs if q.get("ver") in STORY_VERS]
    for para in re.split(r"\n\s*\n", st):
        for span in STORY_QUOTE.findall(para):
            frags = [norm(f) for f in re.split(r"…|\.\.\.", span) if norm(f)]
            label = short(span, 60)
            if not frags:
                err(f"{where}: story has an empty quotation")
                continue
            hits = [q for q in pool if all(f" {f} " in f" {norm(q['text'])} " for f in frags)]
            if not hits:
                err(f"{where}: story quotes “{label}” but no verified or probable quote under this maxim contains those exact words; "
                    "quote only dataset text, word for word (use … for a gap), or remove the quotation marks")
                continue
            p = norm(para)
            if not any(f" {nm} " in f" {p} " for q in hits for nm in story_names(q, V, S)):
                err(f"{where}: story quotes “{label}” but its paragraph does not name who said it "
                    f"({', '.join(sorted({q['thinker'] for q in hits}))}) or the work")


def validate(root=ROOT):
    """Return (errors, warnings): lists of human-readable strings."""
    errors, warnings = [], []
    data = {}
    for name in ("maxims", "voices", "sources"):
        path = os.path.join(root, "data", f"{name}.json")
        try:
            with open(path, encoding="utf-8") as f:
                data[name] = json.load(f)
        except FileNotFoundError:
            return [f"data/{name}.json: file not found"], []
        except json.JSONDecodeError as e:
            return [f"data/{name}.json: invalid JSON at line {e.lineno}, column {e.colno}: {e.msg}"], []
    D, V, S = data["maxims"], data["voices"], data["sources"]
    err = errors.append

    for key in ("traditions", "concepts", "quotes"):
        if key not in D:
            err(f"data/maxims.json: missing top-level key '{key}'")
    if errors:
        return errors, warnings
    T = D["traditions"]

    # traditions
    for k, t in T.items():
        where = f"data/maxims.json traditions['{k}']"
        if not SLUG.match(k):
            err(f"{where}: key must be kebab-case (a-z, 0-9, hyphens)")
        if not str(t.get("name", "")).strip():
            err(f"{where}: missing 'name'")
        df = t.get("derives_from", [])
        if not isinstance(df, list):
            err(f"{where}: 'derives_from' must be a list of tradition keys")
            continue
        for p in df:
            if p == k:
                err(f"{where}: derives_from lists itself")
            elif p not in T:
                err(f"{where}: derives_from '{p}' is not a tradition key; add it under traditions or fix the spelling")
    def ancestors(k, seen):
        for p in T.get(k, {}).get("derives_from", []) or []:
            if p in seen:
                return True
            if p in T and ancestors(p, seen | {p}):
                return True
        return False
    for k in T:
        if ancestors(k, {k}):
            err(f"data/maxims.json traditions['{k}']: derives_from forms a cycle")

    # concepts
    slugs = {}
    for i, c in enumerate(D["concepts"]):
        s = c.get("slug", "")
        where = f"data/maxims.json concepts[{i}] ('{s}')"
        if not SLUG.match(str(s)):
            err(f"{where}: 'slug' must be kebab-case")
        if s in slugs:
            err(f"{where}: duplicate slug (also concepts[{slugs[s]}])")
        slugs[s] = i
        for f in ("maxim", "summary"):
            if not str(c.get(f, "")).strip():
                err(f"{where}: missing '{f}'")
        for j, l in enumerate(c.get("links", [])):
            url = l if isinstance(l, str) else (l.get("url") if isinstance(l, dict) else None)
            if not (isinstance(url, str) and url.startswith("https://")):
                err(f"{where}: links[{j}] must be an https URL string or {{\"url\": \"https://...\", \"label\": \"...\"}}")
            if isinstance(l, dict) and not str(l.get("label", "")).strip():
                err(f"{where}: links[{j}] object needs a 'label'")
            if isinstance(url, str) and banned(url):
                err(f"{where}: links[{j}]: no Amazon or shop links")
            elif isinstance(url, str) and on(url, BOOK_LINK_HOSTS):
                err(f"{where}: links[{j}] ({host(url)}) is a book; move it to 'books' with title, author, why, access and url")
        if "books" in c:
            check_books(where, c["books"], V, S, err)
        if "hold" in c and not (isinstance(c["hold"], str) and c["hold"].strip()):
            err(f"{where}: 'hold' must be a short reason string (or remove it)")
        if "story" in c:
            check_story(where, c, [q for q in D["quotes"] if q.get("concept") == s], V, S, err)

    # quotes
    per_concept = {}
    seen = {}
    for i, q in enumerate(D["quotes"]):
        where = f"data/maxims.json quotes[{i}] ({q.get('concept', '?')}: \"{short(q.get('text', ''))}\")"
        missing = [f for f in Q_REQUIRED if f not in q]
        if missing:
            err(f"{where}: missing field(s) {', '.join(missing)} (use \"source\": \"\" only for unverified/misattributed quotes with no source)")
        extra = [f for f in q if f not in Q_REQUIRED + Q_OPTIONAL]
        if extra:
            err(f"{where}: unknown field(s) {', '.join(extra)}; allowed optional fields: {', '.join(Q_OPTIONAL)}")
        if "concept" in q and q["concept"] not in slugs:
            err(f"{where}: unknown concept '{q['concept']}'; use an existing concept slug (new concepts need owner approval)")
        if "voice" in q and q["voice"] not in V:
            err(f"{where}: unknown voice '{q['voice']}'; add it to data/voices.json or use an existing slug")
        if "source_id" in q and q["source_id"] not in S:
            err(f"{where}: unknown source_id '{q['source_id']}'; add it to data/sources.json or use an existing slug")
        if "tradition" in q and q["tradition"] not in T:
            err(f"{where}: unknown tradition '{q['tradition']}'; add it under traditions (derives_from needs owner approval)")
        if "rel" in q and q["rel"] not in RELS:
            err(f"{where}: rel '{q['rel']}' must be one of {', '.join(RELS)}")
        if "ver" in q and q["ver"] not in VERS:
            err(f"{where}: ver '{q['ver']}' must be one of {', '.join(VERS)}")
        if "era" in q and q["era"] not in ERAS:
            err(f"{where}: era '{q['era']}' must be one of {', '.join(ERAS)}")
        if "conf" in q:
            c = q["conf"]
            if isinstance(c, bool) or not isinstance(c, (int, float)) or not 0 <= c <= 1:
                err(f"{where}: conf must be a number from 0 to 1, got {c!r}")
        for f in ("text", "thinker", "work"):
            if f in q and not str(q[f]).strip():
                err(f"{where}: '{f}' is empty")
        if "text" in q and q["text"] != q["text"].strip():
            err(f"{where}: 'text' has leading or trailing whitespace")
        if "source" in q:
            src = q["source"]
            if not isinstance(src, str):
                err(f"{where}: 'source' must be a URL string")
            elif q.get("ver") in NEEDS_URL and not src.startswith(("https://", "http://")):
                err(f"{where}: a {q.get('ver')} quote needs a 'source' URL where the exact wording can be read")
            elif src and not src.startswith(("https://", "http://")):
                err(f"{where}: 'source' must start with https:// (or be \"\" for a quote with no traceable source)")
            elif src.startswith("http://"):
                warnings.append(f"{where}: 'source' uses http://; prefer https:// if the site supports it")
        if "echoes" in q and len(str(q["echoes"])) >= 120:
            err(f"{where}: 'echoes' must be under 120 characters")
        if "text" in q and "concept" in q:
            key = (q["concept"], norm(q["text"]))
            if key in per_concept:
                err(f"{where}: duplicate of quotes[{per_concept[key]}] under the same concept")
            per_concept[key] = i
            t = norm(q["text"])
            if t in seen and seen[t][1] != q["concept"]:
                warnings.append(f"{where}: same wording also under '{seen[t][1]}' (quotes[{seen[t][0]}]); fine if intended")
            seen.setdefault(t, (i, q["concept"]))
    for s, i in slugs.items():
        c = D["concepts"][i]
        n = sum(1 for q in D["quotes"] if q.get("concept") == s)
        if "seed" in c and not (isinstance(c["seed"], int) and 0 <= c["seed"] < n):
            err(f"data/maxims.json concepts[{i}] ('{s}'): seed {c['seed']!r} must index one of its {n} quotes")

    # voices and sources
    def common(where, e):
        for f in ("dates", "tradition", "period", "summary", "confidence", "refs"):
            if f not in e:
                err(f"{where}: missing '{f}'")
        if e.get("tradition") not in T:
            err(f"{where}: unknown tradition '{e.get('tradition')}'")
        if e.get("period") not in ERAS:
            err(f"{where}: period must be one of {', '.join(ERAS)}")
        if e.get("confidence") not in CONFIDENCE:
            err(f"{where}: confidence must be one of {', '.join(CONFIDENCE)}")
        if len(str(e.get("summary", "")).strip()) <= 40:
            err(f"{where}: summary must be 2–3 factual sentences (over 40 characters)")
        refs = e.get("refs")
        if not isinstance(refs, list) or not refs:
            err(f"{where}: refs must list at least one https reference (Wikipedia, Britannica, SEP, ...)")
        else:
            for u in refs:
                if not str(u).startswith("https://"):
                    err(f"{where}: ref '{u}' must start with https://")
    for k, v in V.items():
        where = f"data/voices.json['{k}']"
        if not SLUG.match(k):
            err(f"{where}: slug must be kebab-case")
        if not str(v.get("name", "")).strip():
            err(f"{where}: missing 'name'")
        if v.get("kind") not in VOICE_KINDS:
            err(f"{where}: kind '{v.get('kind')}' must be one of {', '.join(VOICE_KINDS)}")
        if "label" in v and v["label"] != "Scripture":
            err(f"{where}: the only supported label override is \"Scripture\"")
        common(where, v)
    for k, s in S.items():
        where = f"data/sources.json['{k}']"
        if not SLUG.match(k):
            err(f"{where}: slug must be kebab-case")
        if not str(s.get("title", "")).strip():
            err(f"{where}: missing 'title'")
        if s.get("kind") not in SOURCE_KINDS:
            err(f"{where}: kind '{s.get('kind')}' must be one of {', '.join(SOURCE_KINDS)}")
        if "voice" not in s:
            err(f"{where}: missing 'voice' (a voice slug, or null)")
        elif s["voice"] is not None and s["voice"] not in V:
            err(f"{where}: unknown voice '{s['voice']}'")
        common(where, s)
    used_v = {q.get("voice") for q in D["quotes"]} | {s.get("voice") for s in S.values()}
    for k in sorted(set(V) - used_v):
        err(f"data/voices.json['{k}']: not used by any quote or source; remove it or link a quote to it")
    used_s = {q.get("source_id") for q in D["quotes"]}
    for k in sorted(set(S) - used_s):
        err(f"data/sources.json['{k}']: not used by any quote; remove it or link a quote to it")
    tp = os.path.join(root, "data", "themes.json")  # optional: theme landing pages (SPEC §10)
    if os.path.exists(tp):
        slugs = {c.get("slug") for c in D["concepts"]}
        for k, th in json.load(open(tp, encoding="utf-8")).items():
            where = f"data/themes.json['{k}']"
            if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", k):
                err(f"{where}: theme slug must be kebab-case")
            for f in ("title", "intro"):
                if not str(th.get(f, "")).strip():
                    err(f"{where}: missing '{f}'")
            ms = th.get("maxims", [])
            if len(ms) < 3:
                err(f"{where}: a theme needs at least 3 maxims, has {len(ms)}")
            if len(set(ms)) != len(ms):
                err(f"{where}: a maxim is listed twice")
            for m in ms:
                if m not in slugs:
                    err(f"{where}: unknown maxim slug '{m}'; use a slug from data/maxims.json concepts")
    check_i18n(root, D, err, warnings.append)
    return errors, warnings


# ---- Translations (data/i18n/, SPEC §3.5): our own writing in every language of i18n.LANGS. Quotes are never translated by us, so any
# quotation inside translated text must be the verified English wording of one of that maxim's quotes, or the published
# public-domain Bible translation of one of its KJV quotes (data/i18n/bible.json, fetched by scripts/fetch_bible_pd.py).
I18N_LANGS = tuple(_LANGS)
# Hosts a public-domain Bible text in data/i18n/bible.json may come from (https only); scripts/fetch_bible_pd.py records the URL.
BIBLE_HOSTS = ("www.biblegateway.com", "biblegateway.com", "getbible.net", "api.getbible.net", "ebible.org", "www.ebible.org",
               "wikisource.org", "ja.wikisource.org")  # any <lang>.wikisource.org is accepted too
I18N_SPAN = re.compile("\u201c([^\u201d]*)\u201d|\u00ab([^\u00bb]*)\u00bb|\u300c([^\u300d]*)\u300d|\u300e([^\u300f]*)\u300f")
I18N_PAIRS = (("\u201c", "\u201d"), ("\u00ab", "\u00bb"), ("\u300c", "\u300d"), ("\u300e", "\u300f"))
I18N_TAG = re.compile(r"</?([a-z0-9]+)")
I18N_PH = re.compile(r"\{([a-z_]+)\}")
BIBLE_REF = re.compile(r"^((?:[1-3] )?[A-Z][a-z]+(?: of [A-Z][a-z]+)?) (\d+):(\d+)(?:[-–](\d+))?\b")


def bible_key(q):
    if not re.search(r"KJV|King James", q.get("work", "") + q.get("translation", "")):
        return None
    m = BIBLE_REF.match(q.get("work", ""))
    if not m:
        return None
    book = {"Psalm": "Psalms"}.get(m.group(1), m.group(1))
    return f"{book} {m.group(2)}:{m.group(3)}" + (f"-{m.group(4)}" if m.group(4) and m.group(4) != m.group(3) else "")


def bible_url_ok(url):
    m = re.match(r"^https://([^/?#]+)/", url)
    h = m.group(1).lower() if m else ""
    return h in BIBLE_HOSTS or h.endswith(".wikisource.org")


def squash(text):
    """Comparable form for languages written without spaces (Chinese, Japanese): only letters, marks and digits kept."""
    return _wordchars(text, "")


def span_ok(span, lang, english, pd):
    """True when a quoted span is word for word (… for gaps) in a verified English quote or a public-domain verse."""
    raw = [f for f in re.split(r"…|\.\.\.", span) if norm(f)]
    if not raw:
        return False
    frags = [norm(f) for f in raw]
    if any(all(f" {f} " in f" {norm(t)} " for f in frags) for t in english):
        return True
    if lang in _NO_SPACE:
        return any(all(squash(f) in squash(t) for f in raw) for t in pd)
    return any(all(f" {f} " in f" {norm(t)} " for f in frags) for t in pd)


def check_i18n_text(where, text, lang, english, pd, err):
    if not isinstance(text, str) or not text.strip():
        err(f"{where}: must be a non-empty string")
        return
    if text != text.strip():
        err(f"{where}: has leading or trailing whitespace")
    if re.search(r"[<>\"‘„‚‹›]", text):
        err(f"{where}: plain text only: no HTML, no straight double quotes and no ‘ „ ‚ ‹ › (quote only with “ ”, « », 「 」, 『 』)")
    for a, b in I18N_PAIRS:
        depth = 0
        for ch in text:
            depth += (ch == a) - (ch == b)
            if depth < 0:
                break
        if depth != 0:  # also catches reversed pairs such as »…«, which would escape the quote check below
            err(f"{where}: unbalanced {a} {b} quotation marks (each quotation must open with {a} and close with {b})")
    for m in I18N_SPAN.finditer(text):
        span = next(g for g in m.groups() if g is not None)
        if not span_ok(span, lang, english, pd):
            err(f"{where}: quotes “{short(span, 60)}”, which is neither the verified English text of one of this maxim's "
                "quotes nor the public-domain Bible translation of one (data/i18n/bible.json). Never put our own translation "
                "inside quotation marks: paraphrase without them, or quote the English word for word")


def check_i18n(root, D, err, warn):
    base = os.path.join(root, "data", "i18n")
    if not os.path.isdir(base):
        return
    def load(name):
        try:
            with open(os.path.join(base, name), encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            err(f"data/i18n/{name}: file not found"); return None
        except json.JSONDecodeError as e:
            err(f"data/i18n/{name}: invalid JSON at line {e.lineno}, column {e.colno}: {e.msg}"); return None
    ui, bible = load("ui.json"), load("bible.json")
    if ui is not None:
        for k, v in ui.get("strings", {}).items():
            for lang in ("en",) + I18N_LANGS:  # every key needs all columns
                if not isinstance(v.get(lang), str) or not v[lang].strip():
                    err(f"data/i18n/ui.json['{k}']: missing '{lang}' text")
            if all(isinstance(v.get(l), str) for l in ("en",) + I18N_LANGS):
                for lang in I18N_LANGS:
                    if set(I18N_PH.findall(v[lang])) != set(I18N_PH.findall(v["en"])):
                        err(f"data/i18n/ui.json['{k}']['{lang}']: placeholders {sorted(set(I18N_PH.findall(v[lang])))} differ from en {sorted(set(I18N_PH.findall(v['en'])))}")
                    if sorted(I18N_TAG.findall(v[lang])) != sorted(I18N_TAG.findall(v["en"])):
                        err(f"data/i18n/ui.json['{k}']['{lang}']: HTML tags differ from the en column")
                    if v[lang].count("|") != v["en"].count("|"):
                        err(f"data/i18n/ui.json['{k}']['{lang}']: plural forms (one|other) differ from en")
    verses = (bible or {}).get("verses", {})
    for key, e in verses.items():
        for lang, x in e.items():
            if lang not in I18N_LANGS or not all(isinstance(x.get(f), str) and x[f] for f in ("text", "ref", "version", "url")):
                err(f"data/i18n/bible.json['{key}']['{lang}']: needs text, ref, version and url")
            elif not bible_url_ok(x["url"]):
                err(f"data/i18n/bible.json['{key}']['{lang}']: url must be the https page the text was fetched from, on "
                    f"{', '.join(BIBLE_HOSTS)}")
    concepts = {c["slug"]: c for c in D.get("concepts", []) if isinstance(c, dict) and "slug" in c}
    themes_path = os.path.join(root, "data", "themes.json")
    themes = json.load(open(themes_path, encoding="utf-8")) if os.path.exists(themes_path) else {}
    for lang in I18N_LANGS:
        T = load(f"{lang}.json")
        if T is None:
            continue
        f = f"data/i18n/{lang}.json"
        M = T.get("maxims", {})
        for s in sorted(set(M) - set(concepts)):
            err(f"{f} maxims['{s}']: no concept with that slug in data/maxims.json")
        for s, c in concepts.items():
            e = M.get(s)
            if not isinstance(e, dict):
                err(f"{f}: maxim '{s}' is not translated (needs maxim and summary)")
                continue
            qs = [q for q in D["quotes"] if q.get("concept") == s]
            english = [q["text"] for q in qs if q.get("ver") in STORY_VERS]
            pd = [verses[k][lang]["text"] for k in {bible_key(q) for q in qs if q.get("ver") in STORY_VERS} if k and lang in verses.get(k, {})]
            for field in ("maxim", "summary"):
                check_i18n_text(f"{f} maxims['{s}'].{field}", e.get(field), lang, english, pd, err)
            if "story" in e:
                check_i18n_text(f"{f} maxims['{s}'].story", e["story"], lang, english, pd, err)
                if not c.get("story"):
                    err(f"{f} maxims['{s}'].story: the English concept has no story to translate")
                elif isinstance(e["story"], str):
                    n_en = len([p for p in re.split(r"\n\s*\n", c["story"]) if p.strip()])
                    n_tr = len([p for p in re.split(r"\n\s*\n", e["story"]) if p.strip()])
                    if n_en != n_tr:
                        warn(f"{f} maxims['{s}'].story: {n_tr} paragraphs, English has {n_en}")
            unknown = set(e) - {"maxim", "summary", "story"}
            if unknown:
                err(f"{f} maxims['{s}']: unknown field(s) {', '.join(sorted(unknown))}")
        for k in themes:
            e = T.get("themes", {}).get(k)
            if not isinstance(e, dict):
                err(f"{f}: theme '{k}' is not translated (needs title and intro)")
                continue
            for field in ("title", "intro"):
                check_i18n_text(f"{f} themes['{k}'].{field}", e.get(field), lang, [], [], err)
        for k in D.get("traditions", {}):
            v = T.get("traditions", {}).get(k)
            if not isinstance(v, str) or not v.strip():
                err(f"{f}: tradition '{k}' has no translated name")
        for kind, fname in (("voices", "voices.json"), ("sources", "sources.json")):  # the Voices and Sources pages (menu bar) exist in every language
            path = os.path.join(root, "data", fname)
            ents = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
            have = T.get(kind, {})
            for k in sorted(set(have) - set(ents)):
                err(f"{f} {kind}['{k}']: no entry with that slug in data/{fname}")
            for k, ent in ents.items():
                e = have.get(k)
                if not isinstance(e, dict):
                    err(f"{f}: {kind[:-1]} '{k}' is not translated (needs summary and dates)")
                    continue
                fields = ["summary", "dates"] + (["verification"] if ent.get("verification") else [])
                for field in fields:
                    check_i18n_text(f"{f} {kind}['{k}'].{field}", e.get(field), lang, [], [], err)
                unknown = set(e) - set(fields)
                if unknown:
                    err(f"{f} {kind}['{k}']: unknown field(s) {', '.join(sorted(unknown))}")


def check_daily(root):
    """Generated daily-maxim files (build.py): daily.json schedule, feed.xml, widget.js, embed and anywhere pages.
    Skipped before the first build. Run build.py first for a full check."""
    import datetime
    import xml.etree.ElementTree as ET
    errors = []
    dj = os.path.join(root, "daily.json")
    if not os.path.exists(dj):
        return errors
    try:
        with open(dj, encoding="utf-8") as f:
            d = json.load(f)
        maxims, days = d["maxims"], d["schedule"]["days"]
        n = len(maxims)
        if not n or d["rotation"]["count"] != n:
            errors.append("daily.json: rotation.count must equal the number of maxims")
        if [m.get("index") for m in maxims] != list(range(n)):
            errors.append("daily.json: maxims must carry index 0..n-1 in list order")
        if [m["slug"] for m in maxims] != sorted(m["slug"] for m in maxims):
            errors.append("daily.json: maxims must be sorted by slug (same order as the Maxim of the Day list)")
        keys = sorted(days)
        if not keys:
            errors.append("daily.json: schedule.days is empty")
        else:
            first, last = datetime.date.fromisoformat(keys[0]), datetime.date.fromisoformat(keys[-1])
            if (last - first).days + 1 != len(keys):
                errors.append("daily.json: schedule.days must cover every date from schedule.from to schedule.through")
            if d["schedule"]["from"] != keys[0] or d["schedule"]["through"] != keys[-1]:
                errors.append("daily.json: schedule.from/through must match the first and last dates in schedule.days")
        for k, i in days.items():
            day = datetime.date.fromisoformat(k)
            if not isinstance(i, int) or not 0 <= i < n:
                errors.append(f"daily.json: schedule index for {k} is out of range")
            elif i != (day - datetime.date(1970, 1, 1)).days % n:
                errors.append(f"daily.json: schedule index for {k} does not follow the Maxim of the Day rule")
        for m in maxims:
            for f in ("slug", "maxim", "url", "quote"):
                if not m.get(f):
                    errors.append(f"daily.json: maxim {m.get('slug')} is missing '{f}'")
            if not os.path.isdir(os.path.join(root, "maxims", m.get("slug", ""))):
                errors.append(f"daily.json: maxim {m.get('slug')} has no page under maxims/")
    except (ValueError, KeyError, TypeError) as e:
        errors.append(f"daily.json: cannot read it ({e!r}); rerun python3 build.py")
    fx = os.path.join(root, "feed.xml")
    try:
        ch = ET.parse(fx).getroot().find("channel")
        items = ch.findall("item")
        if not items:
            errors.append("feed.xml: no items")
        for it in items:
            for f in ("title", "link", "guid", "pubDate", "description"):
                if it.find(f) is None:
                    errors.append(f"feed.xml: an item is missing <{f}>")
                    break
    except (OSError, ET.ParseError) as e:
        errors.append(f"feed.xml: missing or not well-formed XML ({e}); rerun python3 build.py")
    for rel in ("widget.js", "embed/index.html", "anywhere/index.html"):
        if not os.path.exists(os.path.join(root, rel)):
            errors.append(f"{rel}: missing; rerun python3 build.py")
    wj = os.path.join(root, "widget.js")
    if os.path.exists(wj):
        with open(wj, encoding="utf-8") as f:
            js = f.read()
        for bad in ("document.cookie", "localStorage", "document.write"):
            if bad in js:
                errors.append(f"widget.js: must not use {bad}")
    return errors


def main(argv):
    root = ROOT
    if len(argv) > 2 and argv[1] == "--root":
        root = argv[2]
    errors, warnings = validate(root)
    errors = errors + check_daily(root)
    for w in warnings:
        print("warning:", w)
    for e in errors:
        print("error:", e)
    if errors:
        print(f"\n{len(errors)} error(s). Fix them, then run: python3 build.py && python3 -m unittest discover -s tests")
        return 1
    print(f"data OK ({len(warnings)} warning(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
