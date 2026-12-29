"""Translated mirrors of the main pages: /es/, /fr/, /de/, /pt/, /ru/, /zh/, /ja/, /hi/ and /ar/ (SPEC §3.5). Stdlib only; called
from build.py.

English stays canonical at the site root. Translations of our own writing live in data/i18n/: ui.json (interface strings),
<lang>.json (maxim lines, summaries, stories, theme titles and intros, tradition names) and bible.json (public-domain Bible
translations shown beside the verified KJV text). Quotes are never machine-translated: every quote is shown in its verified
English wording, labelled as such, and scripts/validate.py checks that translated stories only quote that wording or the
published public-domain verse text.

LANGUAGES is the single source of truth for the language list: build.py, scripts/validate.py, scripts/fetch_bible_pd.py,
scripts/subset_fonts.py and the tests read it from here. Its order is the order of the language menu."""
import hashlib, json, os, re

ROOT = os.path.dirname(os.path.abspath(__file__))
# key (URL prefix and data file name): <html lang>/hreflang/inLanguage code, og:locale, endonym shown in the language menu.
LANGUAGES = [
    ("en", "en", "en_GB", "English"),
    ("es", "es", "es_ES", "Español"),
    ("fr", "fr", "fr_FR", "Français"),
    ("de", "de", "de_DE", "Deutsch"),
    ("pt", "pt", "pt_BR", "Português"),   # Brazilian Portuguese
    ("ru", "ru", "ru_RU", "Русский"),
    ("zh", "zh-Hans", "zh_CN", "中文"),
    ("ja", "ja", "ja_JP", "日本語"),
    ("hi", "hi", "hi_IN", "हिन्दी"),
    ("ar", "ar", "ar_AR", "العربية"),
]
ALL_LANGS = [k for k, *_ in LANGUAGES]           # English first, then the translations, in menu order
LANGS = ALL_LANGS[1:]                            # URL prefixes /es/, /fr/, ...
HREFLANG = {k: code for k, code, _, _ in LANGUAGES}   # <html lang>, hreflang and inLanguage
OG_LOCALE = {k: loc for k, _, loc, _ in LANGUAGES}
ENDONYM = {k: name for k, _, _, name in LANGUAGES}
RTL = {"ar"}                                     # <html dir="rtl">; English inside these pages is marked dir="ltr"
NO_SPACE = {"zh", "ja"}                          # no spaces between words
# Lists written by the code (tradition voices, parent traditions). zh/ja: "A、B和C" / "A、BとC". ar: "A، B، وC" (comma-separated,
# و joined to the last item; written "و X" with a space when the item is not in Arabic script, e.g. a Latin-script name).
# Other languages: "A, B <and> C" with the ui.json "and" word.
LIST_SEP = {"zh": "、", "ja": "、", "ar": "، "}
LAST_JOIN = {"zh": "和", "ja": "と"}
# Quotation marks the code puts around names it quotes (tradition notes). Data text uses only “ ”, « », 「 」 and 『 』.
QUOTE_MARKS = {"es": ("«", "»"), "fr": ("« ", " »"), "de": ("„", "“"), "pt": ("«", "»"), "ru": ("«", "»"),
               "zh": ("“", "”"), "ja": ("「", "」"), "hi": ("“", "”"), "ar": ("«", "»")}
# Self-hosted font subsets (scripts/subset_fonts.py writes them; SPEC §3.5). lang -> (CSS family name, file under fonts/).
# A missing file only drops its @font-face rule (system fallbacks still apply), so the build never fails on fonts.
FONTS = {"ja": ("42M Noto Serif JP", "noto-serif-jp.woff2"),
         "hi": ("42M Noto Serif Devanagari", "noto-serif-devanagari.woff2"),
         "ar": ("42M Noto Naskh Arabic", "noto-naskh-arabic.woff2")}


def font_face_css():
    """@font-face rules for the font files that exist, with a content hash for cache busting. The faces are only named in
    html:lang(...) rules, so browsers download a file only on pages of its language."""
    out = ""
    for lang, (family, fname) in FONTS.items():
        p = os.path.join(ROOT, "fonts", fname)
        if not os.path.exists(p):
            continue
        h = hashlib.sha256(open(p, "rb").read()).hexdigest()[:10]
        out += (f'@font-face{{font-family:"{family}";src:url("fonts/{fname}?v={h}") format("woff2");'
                f"font-weight:400;font-style:normal;font-display:swap}}\n")
    return out


def _load(name, default):
    """A data/i18n file; the default when it is missing or broken, so that scripts/validate.py can import the language list
    and report the problem itself (the build runs after validation)."""
    try:
        with open(os.path.join(ROOT, "data", "i18n", name), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


UI = _load("ui.json", {"strings": {}})["strings"]
TEXT = {l: _load(f"{l}.json", {}) for l in LANGS}
BIBLE = _load("bible.json", {"verses": {}})["verses"]
BIBLE_REF = re.compile(r"^((?:[1-3] )?[A-Z][a-z]+(?: of [A-Z][a-z]+)?) (\d+):(\d+)(?:[-–](\d+))?\b")
# Name of the public-domain Bible edition per language, for the note on maxim pages; a language without an entry falls back to
# the version recorded in its bible.json entries, and a language with no entries shows no verse at all.
BIBLE_VERSION = {"es": "Reina-Valera 1909", "fr": "Louis Segond 1910", "zh": "和合本 1919（简体）"}
# Pages that exist in every language (base paths, without the language prefix). Everything else is English only.
STATIC_PAGES = ["", "voices/", "sources/", "themes/", "traditions/", "method/", "about/", "formal/", "anywhere/", "maxim-of-the-day/"]
NAV_TRANSLATED = {"", "voices/", "sources/", "themes/", "traditions/", "maxim-of-the-day/", "method/", "about/"}  # every item of the main nav


def covered(D, THEMES, VOICES=(), SOURCES=()):
    """Every base path that has a version in every language."""
    trads = {q["tradition"] for q in D["quotes"]}
    return set(STATIC_PAGES) | {f"maxims/{c['slug']}/" for c in D["concepts"]} | {f"themes/{k}/" for k in THEMES} \
        | {f"traditions/{t}/" for t in D["traditions"] if t in trads} | {f"voices/{k}/" for k in VOICES} | {f"sources/{k}/" for k in SOURCES}


def split_lang(path):
    """('es', 'maxims/x/') for 'es/maxims/x/'; ('en', path) for an English path."""
    if path is None:
        return "en", None
    head = path.split("/", 1)
    if head[0] in LANGS and len(head) == 2:
        return head[0], head[1]
    return "en", path


def prefixed(lang, base):
    return base if lang == "en" else f"{lang}/{base}"


def fr_typo(s):
    """French spacing: a no-break space before : ; ! ? and inside « », never inside tags or URLs."""
    parts = re.split(r"(<[^>]+>)", s)
    for i in range(0, len(parts), 2):
        p = parts[i]
        p = re.sub(r" ([:;!?»])", "\u00a0\\1", p)
        p = re.sub(r"« ", "«\u00a0", p)
        parts[i] = p
    return "".join(parts)


TYPO = {"fr": fr_typo}  # per-language typography applied to UI strings and translated content


def typo(lang, s):
    f = TYPO.get(lang)
    return f(s) if f and s else s


def t(lang, key, **kw):
    """UI string for a language, with {placeholders} filled in."""
    s = UI[key][lang]
    for k, v in kw.items():
        s = s.replace("{" + k + "}", str(v))
    return typo(lang, s)


def n_(lang, key, n):
    """Plural UI string "one|other": the first form for n == 1, the second otherwise, in every language. Languages with more
    forms (Russian, Arabic) word the "other" string so it reads for any count (a documented simplification; DECISIONS.md)."""
    one, other = t(lang, key).split("|")
    return (one if n == 1 else other).replace("{n}", str(n))


def _ar_join(x):
    """Arabic "and" before the last item: joined to an Arabic word, spaced before anything else (a Latin-script name)."""
    return "و" + x if re.match(r"[\u0600-\u06ff]", x) else "و " + x


def and_list(lang, xs):
    if not xs:
        return ""
    if len(xs) == 1:
        return xs[0]
    if lang in LAST_JOIN:
        return LIST_SEP[lang].join(xs[:-1]) + LAST_JOIN[lang] + xs[-1]
    if lang == "ar":
        return (" " if len(xs) == 2 else LIST_SEP[lang]).join(xs[:-1] + [_ar_join(xs[-1])])
    return ", ".join(xs[:-1]) + f" {t(lang, 'and')} " + xs[-1]


def first_and_others(lang, xs, others):
    """"A, B, C and others": the first items with the list separator, then the translated "and others" string."""
    return LIST_SEP.get(lang, ", ").join(xs) + ("" if lang in NO_SPACE else " ") + others


def tx(lang, kind, key, field=None):
    """Translated content (maxims, themes, traditions) or None when missing."""
    e = TEXT[lang].get(kind, {}).get(key)
    if field is None or e is None:
        return e
    v = e.get(field)
    return typo(lang, v) if v else None


def bible_ref_key(q):
    """KJV reference at the start of a quote's work, the key into data/i18n/bible.json; None for other quotes."""
    if not re.search(r"KJV|King James", q.get("work", "") + q.get("translation", "")):
        return None
    m = BIBLE_REF.match(q["work"])
    if not m:
        return None
    book = {"Psalm": "Psalms"}.get(m.group(1), m.group(1))
    return f"{book} {m.group(2)}:{m.group(3)}" + (f"-{m.group(4)}" if m.group(4) and m.group(4) != m.group(3) else "")


def bible_pd(q, lang):
    k = bible_ref_key(q)
    return BIBLE.get(k, {}).get(lang) if k else None


# ---------------------------------------------------------------- shared chrome (used by build.page for every language)

def alternates(SITE_URL, base):
    out = "".join(f'<link rel="alternate" hreflang="{HREFLANG[l]}" href="{SITE_URL}/{prefixed(l, base)}">' for l in ALL_LANGS)
    return out + f'<link rel="alternate" hreflang="x-default" href="{SITE_URL}/{base}">'


# Closes the language menu whenever an option is chosen (the current language just closes it), on a click outside it, on Escape,
# and when the page is shown again from the back-forward cache, which otherwise restores it still open. Navigation itself is a plain link.
LANGS_JS = ("(function(){var d=document.currentScript.parentNode.querySelector('details');if(!d)return;"
            "function c(){d.removeAttribute('open')}"
            "d.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a');if(!a)return;"
            "if(a.getAttribute('aria-current')==='page'){e.preventDefault();d.querySelector('summary').focus()}c()});"
            "document.addEventListener('click',function(e){if(d.open&&!d.contains(e.target))c()});"
            "document.addEventListener('keydown',function(e){if(e.key==='Escape'&&d.open){c();d.querySelector('summary').focus()}});"
            "window.addEventListener('pageshow',c);window.addEventListener('pagehide',c)})();")


def switcher(lang, base, COVERED):
    """Language menu, top right of the header (top left on right-to-left pages): a native <details> disclosure (keyboard-usable, no JS) listing the same page in
    each language when it exists, else that language's home page. Root-relative URLs."""
    links = []
    for l in ALL_LANGS:
        target = base if base is not None and (base in COVERED or l == lang) else ""  # the current language is this very page
        cur = ' aria-current="page"' if l == lang else ""
        links.append(f'<li><a href="/{prefixed(l, target)}" hreflang="{HREFLANG[l]}" lang="{HREFLANG[l]}"{cur}>{ENDONYM[l]}</a></li>')
    label = t(lang, "langs.aria")
    return (f'<nav class="langs" aria-label="{label}"><details class="langs-menu"><summary><span class="vh">{label}: </span>'
            f'<span lang="{HREFLANG[lang]}">{ENDONYM[lang]}</span></summary><ul>{"".join(links)}</ul></details><script>{LANGS_JS}</script></nav>')


def nav(lang, up, base, cur, NAV):
    """Main nav for a translated page: every item links to that language's version of the page."""
    keys = {"": "nav.home", "voices/": "nav.voices", "sources/": "nav.sources", "themes/": "nav.themes", "traditions/": "nav.traditions",
            "maxim-of-the-day/": "nav.daily", "method/": "nav.method", "about/": "nav.about"}
    here = ' aria-current="page"' if base == cur else ' aria-current="true"'
    out = ""
    for h, _label, _extra in NAV:
        label = t(lang, keys[h])
        extra = ""
        if h == "":
            extra = f' aria-label="{label}"'
        elif h == "maxim-of-the-day/":
            a = t(lang, "nav.daily.aria"); extra = f' aria-label="{a}" title="{a}"'
        if h in NAV_TRANSLATED:
            href = f"{up}{lang}/{h}"
        else:
            href = f"{up}{h}"; extra += ' hreflang="en"'
        out += f'<a href="{href}"{here if h == cur else ""}{extra}>{label}</a>'
    return f'<nav aria-label="{t(lang, "nav.aria")}">{out}</nav>'


def social_links():
    """Shared icon links for the footer in every language; inline SVG, no external assets."""
    icons = (
        ("https://x.com/42maxims", "X (@42maxims)",
         "M18.901 1.153h3.68l-8.04 9.19L24 22.846h-7.406l-5.8-7.584-6.638 7.584H.474l8.6-9.83L0 1.154h7.594l5.243 6.932ZM17.61 20.644h2.039L6.486 3.24H4.298Z"),
        ("https://www.youtube.com/@42maxims", "YouTube (@42maxims)",
         "M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z"),
    )
    links = "".join(
        f'<a href="{url}" rel="me" aria-label="{label}" title="{label}">'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="currentColor" '
        f'role="img" aria-label="{label}" focusable="false"><path d="{path}"/></svg></a>'
        for url, label, path in icons)
    return '<span class="footer-social">' + links + '</span>'


def footer(lang, up, SITE_URL):
    return t(lang, "footer", license="https://creativecommons.org/licenses/by-sa/4.0/", repo="https://github.com/42maxims/42maxims.github.io",
             anywhere=f"{up}{lang}/anywhere/", rss=f"{up}feed.xml", social=social_links())


def translated_note(lang, base, SITE_URL):
    return (f'<p class="tr-note">{t(lang, "tr.note")} <a href="/{base}" hreflang="en">{t(lang, "tr.link")}</a></p>')


# ---------------------------------------------------------------- the translated pages

def build(B):
    """Writes /<lang>/... for every language. B: build.py's globals (a SimpleNamespace)."""
    for lang in LANGS:
        Pages(B, lang).write_all()


class Pages:
    def __init__(self, B, lang):
        self.B, self.L = B, lang

    # ---- small helpers
    def s(self, key, **kw):
        return t(self.L, key, **kw)

    def n(self, key, n):
        return n_(self.L, key, n)

    def maxim(self, slug):
        return tx(self.L, "maxims", slug, "maxim")

    def trad(self, key):
        return tx(self.L, "traditions", key) or self.B.TR[key]["name"]

    def page(self, title, body, depth, base, desc, **kw):
        return self.B.page(title, body, depth + 1, f"{self.L}/{base}", desc, lang=self.L, **kw)

    def pill(self, ver):
        esc = self.B.esc
        return f'<span class="pill v-{ver}" title="{esc(self.s("vert." + ver))}">{esc(self.s("ver." + ver))}</span>'

    def era(self, e):
        return self.s("era." + e)

    def tlink(self, tkey, up):
        return f'<a href="{up}{self.L}/traditions/{tkey}/">{self.B.esc(self.trad(tkey))}</a>'

    def src(self, q):
        return f'<a href="{self.B.esc(q["source"])}">{self.s("src.link")}</a>' if q["source"] else self.s("src.none")

    def who(self, q, up):
        esc = self.B.esc
        return (f'— <a href="{up}{self.L}/voices/{q["voice"]}/">{esc(q["thinker"])}</a>, '
                f'<a href="{up}{self.L}/sources/{q["source_id"]}/"><em lang="en">{esc(q["work"])}</em></a>')

    def quote_text(self, q, cls=""):
        """The verified English text, marked lang=en, then any public-domain Bible translation with its source."""
        esc = self.B.esc
        out = f'<blockquote lang="en"{cls}>“{esc(q["text"])}”</blockquote><p class="qlang">{self.s("q.english")}</p>'
        pd = bible_pd(q, self.L)
        if pd:
            out += (f'<p class="pd" lang="{HREFLANG[self.L]}">“{esc(pd["text"])}”<span class="pd-src"> — {esc(pd["ref"])}, '
                    f'<a href="{esc(pd["url"])}">{esc(pd["version"])}</a> ({self.s("pd.whole")})</span></p>')
        return out

    def related(self, q, up):
        esc = self.B.esc
        parts = [self.tlink(q["tradition"], up), self.era(q["era"]), self.s("rel." + q["rel"]), self.pill(q["ver"]), self.src(q)]
        if q.get("translation"):
            parts.append(self.s("src.translation", t=f'<span lang="en">{esc(q["translation"])}</span>'))
        ech = q.get("echoes", "").strip()
        ech = f'<div class="echoes">{self.s("echoes", e=chr(0) )}</div>'.replace(chr(0), f'<span lang="en">{esc(ech)}</span>') if ech else ""
        return (f'<li>{self.quote_text(q)}<div class="cite">{self.who(q, up)}</div>{ech}'
                f'<div class="meta">{"".join(f"<span>{p}</span>" for p in parts)}</div></li>')

    def table(self, cs, up, why=False, start=1):
        B, esc = self.B, self.B.esc
        rows = ""
        for i, c in enumerate(cs):
            b = B.BD[c["slug"]]; qs = B.quotes_by.get(c["slug"], [])
            chips = [self.n("n.quote", len(qs)), self.n("n.voice", len({q["thinker"] for q in qs})),
                     self.n("n.tradition", b["traditions"]), self.n("n.period", b["R"])]
            if why:
                chips.append(None)
            ch = "".join(f'<span class="chip">{x}</span>' for x in chips if x)
            if why:
                ch += f'<span class="chip why">{self.reason(c)}</span>'
            rows += (f'<tr><td class="n">{start + i}</td><td class="m"><a href="{up}{self.L}/maxims/{c["slug"]}/">{esc(self.maxim(c["slug"]))}</a>'
                     f'<div class="chips">{ch}</div></td><td class="s">{B.MR[c["slug"]]:.1f}</td></tr>')
        return (f'<table><tr><th>{self.s("th.n")}</th><th>{self.s("th.maxim")}</th><th class="s">{self.s("mr")}</th></tr>{rows}</table>')

    def reason(self, c):
        if c.get("hold"):
            return self.s("reason.hold")
        if self.B.BD[c["slug"]]["traditions"] < 2:
            return self.s("reason.second")
        return self.s("reason.below", n=self.B.TOP_N)

    def ldp(self, typ, base, name, desc, **extra):
        B = self.B
        o = B.ld_page(typ, f"{self.L}/{base}", name, desc, inLanguage=HREFLANG[self.L], **extra)
        return o

    def crumbs(self, *items):
        return [(name, f"{self.L}/{p}") for name, p in items]

    # ---- pages
    def write_all(self):
        self.home(); self.maxims(); self.themes(); self.traditions(); self.method(); self.about(); self.formal()
        self.anywhere(); self.motd(); self.voices_index(); self.voice_pages(); self.sources_index(); self.source_pages()

    # ---- voices and sources (menu pages): the two index pages and one page per voice and per source. Names of people and titles of
    # works stay as they are (marked lang="en"); summaries, dates and every label are translated (data/i18n/<lang>.json "voices", "sources").
    def vs(self, kind, slug, field):
        v = tx(self.L, kind, slug, field)
        if v is None:
            raise KeyError(f"data/i18n/{self.L}.json {kind}['{slug}'].{field} is missing")
        return v

    def kind_label(self, lab):
        """Translated chip label of a voice (its kind label, or the per-voice label override)."""
        k = {v: k for k, v in self.B.VOICE_KIND.items()}[lab]
        return self.s("vk." + k)

    def profile(self, kind, slug, e, heading, extra=()):
        esc = self.B.esc
        facts = [esc(self.vs(kind, slug, "dates")), esc(self.trad(e["tradition"])), self.era(e["period"]), *extra]
        refs = "".join(f'<li><a href="{esc(u)}">{esc(u)}</a></li>' for u in e["refs"])
        note = f'<p class="note">{self.s("conf." + e["confidence"])}</p>' if e["confidence"] in ("thin", "uncertain") else ""
        return (f'<section class="profile"><h1><span lang="en">{esc(heading)}</span></h1><div class="meta">{"".join(f"<span>{f}</span>" for f in facts)}</div>'
                f'<p>{esc(self.vs(kind, slug, "summary"))}</p>{note}' + (f'<p class="label">{self.s("refs.h")}</p><ul>{refs}</ul>' if refs else "") + "</section>")

    def entry(self, q, show_voice, show_work):
        """One quote on a voice or source page (/<lang>/voices/x/, depth 3): verified English text, who and where, verification, maxim."""
        B, esc, L = self.B, self.B.esc, self.L
        up = "../../../"
        nm = f'<span lang="en">{esc(q["thinker"])}</span>'
        who = f'<a href="{up}{L}/voices/{q["voice"]}/">{nm}</a>' if show_voice else nm
        wk = f'<em lang="en">{esc(q["work"])}</em>'
        where = f'<a href="{up}{L}/sources/{q["source_id"]}/">{wk}</a>' if show_work else wk
        c = B.CONCEPT[q["concept"]]
        parts = [self.pill(q["ver"]), self.src(q), self.s("entry.maxim", m=f'<a href="{up}{L}/maxims/{c["slug"]}/">{esc(self.maxim(c["slug"]))}</a>')]
        if q.get("translation"):
            parts.append(self.s("src.translation", t=f'<span lang="en">{esc(q["translation"])}</span>'))
        ech = q.get("echoes", "").strip()
        ech = f'<div class="echoes">{self.s("echoes", e=chr(0))}</div>'.replace(chr(0), f'<span lang="en">{esc(ech)}</span>') if ech else ""
        return (f'<li>{self.quote_text(q)}<div class="cite">— {who}, {where}</div>{ech}'
                f'<div class="meta">{"".join(f"<span>{p}</span>" for p in parts)}</div></li>')

    def voice_pages(self):
        B, esc, L = self.B, self.B.esc, self.L
        for slug, v in B.VOICES.items():
            qs = B.quotes_by_voice.get(slug, [])
            works = sorted((k for k, s in B.SOURCES.items() if s["voice"] == slug), key=lambda k: B.sort_key(B.SOURCES[k]["title"]))
            lab = B.voice_label(v)
            kind = f'<a class="chip-link" href="../#{B.label_slug(lab)}">{self.kind_label(lab)}</a>'
            body = f'<p class="label">{self.s("voice.label")}</p>' + self.profile("voices", slug, v, v["name"], [kind])
            if works:
                body += f'<h2>{self.s("voice.works")}</h2><ul>' + "".join(
                    f'<li><a href="../../sources/{k}/"><em lang="en">{esc(B.SOURCES[k]["title"])}</em></a></li>' for k in works) + "</ul>"
            if qs:
                body += f'<h2>{self.s("voice.quotes", n=len(qs))}</h2><ul class="quotes">{"".join(self.entry(q, False, True) for q in qs)}</ul>'
            else:
                body += f'<p class="note">{self.s("voice.noquotes")}</p>'
            summ = self.vs("voices", slug, "summary")
            who = B.person_ld(slug)
            if who:
                ld = [self.ldp("ProfilePage", f"voices/{slug}/", v["name"], summ, mainEntity=B.with_same_as(dict(who, description=summ), v["name"], v["refs"]))]
            else:  # collectives and scriptures: a page about a text or group, not a Person
                ld = [self.ldp("WebPage", f"voices/{slug}/", v["name"], summ, about={"@type": "Thing", "name": v["name"], "description": summ})]
            B.write(f"{L}/voices/{slug}/index.html", self.page(f"{v['name']} — 42 Maxims", body, 2, f"voices/{slug}/", summ, kind="profile",
                                                               noindex=not (qs or works), jsonld=ld, crumbs=self.crumbs((self.s("nav.voices"), "voices/"))))

    def source_pages(self):
        B, esc, L = self.B, self.B.esc, self.L
        for slug, s in B.SOURCES.items():
            qs = B.quotes_by_source.get(slug, [])
            extra = [self.s("sk." + s["kind"])]
            if s["voice"]:
                extra.insert(0, f'<a href="../../voices/{s["voice"]}/"><span lang="en">{esc(B.VOICES[s["voice"]]["name"])}</span></a>')
            body = f'<p class="label">{self.s("source.label")}</p>' + self.profile("sources", slug, s, s["title"], extra)
            if s.get("verification"):
                body += f'<p class="note">{self.s("src.verif", v=esc(self.vs("sources", slug, "verification")))}</p>'
            body += f'<h2>{self.s("voice.quotes", n=len(qs))}</h2><ul class="quotes">{"".join(self.entry(q, True, False) for q in qs)}</ul>'
            summ = self.vs("sources", slug, "summary")
            work = B.with_same_as(dict(B.source_ld(slug), description=summ), s["title"], s["refs"], ("book",))
            B.write(f"{L}/sources/{slug}/index.html", self.page(f"{self.s('src.title', t=s['title'])} — 42 Maxims", body, 2, f"sources/{slug}/", summ,
                                                                noindex=not qs, jsonld=[self.ldp("WebPage", f"sources/{slug}/", s["title"], summ, mainEntity=work)],
                                                                crumbs=self.crumbs((self.s("nav.sources"), "sources/"))))

    def voices_index(self):
        """Voices index: one section per chip label, filter buttons with JS, an anchor row without (as the English page)."""
        B, esc, L = self.B, self.B.esc, self.L
        groups = {}
        for slug, e in sorted(B.VOICES.items(), key=lambda x: B.sort_key(x[1]["name"])):
            lab = B.voice_label(e); sl = B.label_slug(lab)
            chips = [f'<a class="chip chip-link" href="#{sl}" data-go="{sl}">{self.kind_label(lab)}</a>'] + [
                f'<span class="chip">{x}</span>' for x in (self.n("n.quote", len(B.quotes_by_voice.get(slug, []))), esc(self.vs("voices", slug, "dates")))]
            groups.setdefault(lab, []).append(f'<li><a href="{slug}/"><span lang="en">{esc(e["name"])}</span></a><div class="chips">' + "".join(chips) + "</div></li>")
        order = [l for l in B.VOICE_KIND.values() if l in groups] + sorted(l for l in groups if l not in B.VOICE_KIND.values())
        jump = "".join(f'<a href="#{B.label_slug(l)}">{self.kind_label(l)} ({len(groups[l])})</a>' for l in order)
        btns = f'<button type="button" data-go="all" aria-pressed="true">{self.s("all.n", n=len(B.VOICES))}</button>' + "".join(
            f'<button type="button" data-go="{B.label_slug(l)}" aria-pressed="false">{self.kind_label(l)} ({len(groups[l])})</button>' for l in order)
        sections = "".join(f'<section class="type-group" id="{B.label_slug(l)}"><h2>{self.kind_label(l)} ({len(groups[l])})</h2><ul class="index">{"".join(groups[l])}</ul></section>'
                           for l in order)
        intro = self.s("voices.intro")
        body = (f'<h1>{self.s("nav.voices")}</h1><p>{intro}</p><nav id="voice-jump" class="typebar" aria-label="{self.s("voices.jump")}">{jump}</nav>'
                f'<div id="voice-filter" class="typebar" role="group" aria-label="{self.s("voices.filter")}" hidden>{btns}</div>{sections}<script>{B.VOICES_JS}</script>')
        B.write(f"{L}/voices/index.html", self.page(self.s("voices.title"), body, 1, "voices/", intro, crumbs=self.crumbs(),
                                                    jsonld=[self.ldp("CollectionPage", "voices/", self.s("nav.voices"), intro)]))

    def sources_index(self):
        B, esc, L = self.B, self.B.esc, self.L
        voice_by_name = {B._norm(v["name"]): k for k, v in B.VOICES.items()}
        groups = {t: [] for t, *_ in B.TYPE_GROUPS}
        anchor = {t: a for t, h, lab, a in B.TYPE_GROUPS}
        for slug, e in B.SOURCES.items():
            tchip = f'<a class="chip chip-link" href="#{anchor[e["kind"]]}" data-go="{anchor[e["kind"]]}">{self.s("sk." + e["kind"])}</a>'
            chips = [tchip] + [f'<span class="chip">{x}</span>' for x in (self.n("n.quote", len(B.quotes_by_source.get(slug, []))), esc(self.vs("sources", slug, "dates")))]
            groups[e["kind"]].append((B.sort_key(e["title"]), f'<li><a href="{slug}/"><em lang="en">{esc(e["title"])}</em></a><div class="chips">' + "".join(chips) + "</div></li>"))
        seen = set()
        for i, v in sorted(B.video_rows().items(), key=lambda kv: B.sort_key(kv[1]["cl"]["title"])):
            cl = v["cl"]
            href = f"https://www.youtube.com/watch?v={i}" + (f'&amp;t={cl["start"]}' if "start" in cl else "")
            srcs = ", ".join(f'<a href="{k}/"><em lang="en">{esc(t)}</em></a>' for k, t in sorted(v["src"].items(), key=lambda x: B.sort_key(x[1])))
            mx = ", ".join(f'<a href="../maxims/{k}/">{esc(self.maxim(k))}</a>' for k in sorted(v["maxims"]))
            ch = cl["channel"]; cs = B.channel_slug(ch)
            vs = B.CHANNEL_ALIAS.get(ch) or voice_by_name.get(B._norm(ch))
            if vs:
                cchip = f'<a class="chip chip-link" href="../voices/{vs}/"><span lang="en">{esc(ch)}</span></a>'; rid = ""
            else:
                rid = "" if cs in seen else f' id="channel-{cs}"'
                seen.add(cs)
                cchip = f'<a class="chip chip-link" href="#channel-{cs}" data-chan="{cs}"><span lang="en">{esc(ch)}</span></a>'
            chips = [f'<a class="chip chip-link" href="#videos" data-go="videos">{self.s("vid.chip")}</a>', cchip] + ([f'<span class="chip">{self.s("vid.timed")}</span>'] if "start" in cl else [])
            ttl = esc(cl["title"])
            groups["video"].append((B.sort_key(cl["title"]), f'<li{rid} data-channel="{cs}" data-channel-name="{esc(ch)}"><a href="{href}" target="_blank" rel="noopener noreferrer" lang="en" '
                                    f'aria-label="{esc(self.s("vid.aria", t=cl["title"]))}">{ttl} ↗</a><div class="chips">'
                                    + "".join(chips) + f'</div><p class="vmeta">{self.s("vid.meta", s=srcs, m=mx)}</p></li>'))
        jump = "".join(f'<a href="#{a}">{self.s("tgs." + t)} ({len(groups[t])})</a>' for t, h, lab, a in B.TYPE_GROUPS)
        btns = f'<button type="button" data-type="all" aria-pressed="true">{self.s("all.n", n=sum(len(g) for g in groups.values()))}</button>' + "".join(
            f'<button type="button" data-type="{t}" aria-pressed="false">{self.s("tgs." + t)} ({len(groups[t])})</button>' for t, h, lab, a in B.TYPE_GROUPS)
        sections = "".join(
            f'<section class="type-group" id="{a}" data-type="{t}"><h2>{self.s("tg." + t)} ({len(groups[t])})</h2><ul class="index">'
            + "".join(r for _, r in sorted(groups[t])) + "</ul></section>" for t, h, lab, a in B.TYPE_GROUPS)
        pre, post = self.s("vid.showing", c="\0").split("\0")
        old = "'Showing videos from '+(name||p.c)+'. '"
        assert old in B.FILTER_JS
        js = B.FILTER_JS.replace(old, json.dumps(pre, ensure_ascii=False) + "+(name||p.c)+" + json.dumps(post, ensure_ascii=False))
        intro = self.s("sources.intro")
        body = (f'<h1>{self.s("nav.sources")}</h1><p>{intro}</p><nav id="type-jump" class="typebar" aria-label="{self.s("sources.jump")}">{jump}</nav>'
                f'<div id="type-filter" class="typebar" role="group" aria-label="{self.s("sources.filter")}" hidden>{btns}</div>'
                f'<p id="chan-status" class="chan-status" role="status" hidden><span></span><a href="#videos" data-go="videos">{self.s("vid.showall")}</a></p>{sections}<script>{js}</script>')
        B.write(f"{L}/sources/index.html", self.page(self.s("sources.title"), body, 1, "sources/", intro, crumbs=self.crumbs(),
                                                      jsonld=[self.ldp("CollectionPage", "sources/", self.s("nav.sources"), intro)]))

    def home(self):
        B, esc, L = self.B, self.B.esc, self.L
        up = "../"
        body = (f'<p class="lede">{self.s("home.lede")}</p><h1>{self.s("home.h1")}</h1><p class="sub">{self.s("home.sub")}</p>'
                f'<p class="note">{self.s("home.note", q=len(B.qualifying), m=len(B.main), r=len(B.qualifying) - len(B.main))}</p>'
                + self.table(B.main, up) + f'<h2 class="big">{self.s("emerging.h")}</h2><p>{self.s("emerging.p")}</p>'
                + self.table(B.emerging, up, True, len(B.main) + 1))
        lst = B.item_list(self.s("home.h1"), [(self.maxim(c["slug"]), f"{L}/maxims/{c['slug']}/") for c in B.main])
        ldh = self.ldp("CollectionPage", "", self.s("home.title"), self.s("home.desc"), mainEntity=lst)
        B.write(f"{L}/index.html", self.page(self.s("home.title"), body, 0, "", self.s("home.desc"), jsonld=[ldh]))

    def maxims(self):
        B, esc, L = self.B, self.B.esc, self.L
        up = "../../../"
        for c in B.D["concepts"]:
            slug = c["slug"]; b = B.BD[slug]; qs = B.quotes_by.get(slug, [])
            m, summ = self.maxim(slug), tx(L, "maxims", slug, "summary")
            body = f'<p class="label">{self.s("label.maxim")}</p><h1 class="maxim">{esc(m)}</h1>'
            si = None
            if qs:
                si = B.seed_index(c, qs); sq = qs[si]
                trn = f'<span lang="en">{esc(sq.get("translation", ""))}</span>'
                tr = f'<br>{self.s("src.translation", t=trn)}' if sq.get("translation") else ""
                body += (f'<figure class="seed">{self.quote_text(sq)}'
                         f'<figcaption class="cite">{self.who(sq, up)} · {self.src(sq)} {self.pill(sq["ver"])}<br>'
                         f'{self.tlink(sq["tradition"], up)} · {self.era(sq["era"])}{tr}</figcaption></figure>')
            body += f'<p class="summary">{esc(summ)}</p>'
            if B.THEMES_OF.get(slug):
                body += (f'<p class="note">{self.s("label.themes")} '
                         + ", ".join(f'<a href="{up}{L}/themes/{k}/">{esc(tx(L, "themes", k, "title"))}</a>' for k in B.THEMES_OF[slug]) + "</p>")
            body += self.share(m, f"{L}/maxims/{slug}/")
            if c.get("hold"):
                body += f'<p class="note"><strong>{self.s("hold")}</strong> <span lang="en">{esc(c["hold"])}</span></p>'
            story = tx(L, "maxims", slug, "story")
            if story:
                paras = [f"<p>{esc(p.strip())}</p>" for p in re.split(r"\n\s*\n", story) if p.strip()]
                more = (f'<details class="story-more"><summary>{self.s("story.more")}</summary>{"".join(paras[1:])}</details>' if len(paras) > 1 else "")
                body += f'<section class="story" aria-labelledby="story-h"><h2 id="story-h">{self.s("story.h")}</h2>{paras[0]}{more}</section>'
            elif c.get("story"):
                body += f'<p class="note">{self.s("story.en", url=f"/maxims/{slug}/")}</p>'
            rest, items = [], ""
            for tk, vis, fold in B.tradition_folds(qs, si):
                if vis:
                    rest.append(vis); items += self.related(vis, up)
                if fold:
                    rest += fold
                    items += (f'<li class="fold"><details><summary>{self.s("fold", t=esc(self.trad(tk)), n=len(fold))}</summary>'
                              f'<ul class="quotes">{"".join(self.related(q, up) for q in fold)}</ul></details></li>')
            pds = [p for p in (bible_pd(q, L) for q in qs) if p]
            pd_note = (" " + self.s("q.note.bible", version=BIBLE_VERSION.get(L) or pds[0]["version"])) if pds else ""
            if qs and not rest:
                body += f'<p class="note qnote">{self.s("q.note")}{pd_note}</p>'
            if rest:
                body += f'<h2>{self.s("related.h")}</h2><p class="note qnote">{self.s("q.note")}{pd_note}</p><ul class="quotes">{items}</ul>'
            body += (f'<h2>{self.s("score.h")}</h2><p>{self.s("score.line", mr=f"{B.MR[slug]:.1f}", e=format(b["E"], ".2f"))}</p>'
                     f'<p class="formula"><code>E = ln(1+{b["Q"]:.2f}) + √{b["K"]:.2f} + 3·{b["T"]:.2f} + 1.5·{b["R"]} = {b["E"]:.2f}</code></p>'
                     f'<p class="howto"><small><a href="{up}{L}/method/">{self.s("howto")}</a>'
                     + (f' · <a class="formal-link" href="{up}{L}/formal/#{slug}">{self.s("formal.link")}</a>' if slug in B.FORMAL_MAXIMS else "")
                     + "</small></p>")
            if c.get("books") or c.get("links"):
                body += f'<p class="note">{self.s("deeper.en", url=f"/maxims/{slug}/")}</p>'
            n = b["traditions"]
            title = B.fit_title(self.s("maxim.title", m=m.rstrip(".。।"), n=n) if n >= 2 else self.s("maxim.title1", m=m.rstrip(".。।")))
            shown = ([qs[si]] if qs else []) + rest
            main_ld = {"@type": "CreativeWork", "@id": f"{B.SITE_URL}/{L}/maxims/{slug}/#maxim", "name": m, "description": summ,
                       "inLanguage": HREFLANG[L], "translationOfWork": {"@id": f"{B.SITE_URL}/maxims/{slug}/#maxim"},
                       "hasPart": [B.quotation_ld(q) for q in shown if q["ver"] in B.LD_VER]}
            ldm = self.ldp("ItemPage", f"maxims/{slug}/", m, summ, mainEntity=main_ld)
            B.write(f"{L}/maxims/{slug}/index.html", self.page(title, body, 2, f"maxims/{slug}/", f"{m} {summ}", kind="article",
                                                              jsonld=[ldm], crumbs=self.crumbs(), crumb=m))

    def share(self, text, path):
        B, esc = self.B, self.B.esc
        from urllib.parse import quote
        url = f"{B.SITE_URL}/{path}"
        u, tq = quote(url, safe=""), quote(text, safe="")
        rel = 'target="_blank" rel="noopener noreferrer"'
        js = B.SHARE_JS.replace("'Copied'", json.dumps(self.s("share.copied"), ensure_ascii=False).replace('"', "'"))
        return (f'<div class="share" role="group" aria-label="{self.s("share.aria")}"><span class="share-label">{self.s("share.label")}</span>'
                f'<a href="https://twitter.com/intent/tweet?text={tq}&amp;url={u}" {rel} aria-label="{self.s("share.x")}">X</a>'
                f'<a href="https://www.linkedin.com/sharing/share-offsite/?url={u}" {rel} aria-label="{self.s("share.li")}">LinkedIn</a>'
                f'<a id="plainlink" href="{url}" aria-label="{self.s("share.link.aria")}">{self.s("share.link")}</a>'
                f'<button type="button" id="copylink" data-url="{url}" aria-label="{self.s("share.copy.aria")}" hidden>{self.s("share.copy")}</button>'
                f'<span id="copied" class="copied" role="status" aria-live="polite"></span></div><script>{js}</script>')

    def card(self, slug, q, more, up):
        B, esc, L = self.B, self.B.esc, self.L
        b = B.BD[slug]
        out = f'<h2 class="entry-title"><a href="{up}{L}/maxims/{slug}/">{esc(self.maxim(slug))}</a></h2>'
        if q:
            out += (f'<figure class="seed">{self.quote_text(q)}<figcaption class="cite">{self.who(q, up)} · {self.src(q)} {self.pill(q["ver"])}'
                    f'<br>{self.tlink(q["tradition"], up)} · {self.era(q["era"])}</figcaption></figure>')
        chips = [self.n("n.quote", len(B.quotes_by.get(slug, []))), self.n("n.tradition", b["traditions"])]
        return (f'<article class="entry">{out}<div class="entry-foot"><div class="chips">{"".join('<span class="chip">' + x + '</span>' for x in chips)}</div>'
                f'<a class="more" href="{up}{L}/maxims/{slug}/">{more} →</a></div></article>')

    def themes(self):
        B, esc, L = self.B, self.B.esc, self.L
        up = "../../../"
        for k, th in B.THEMES.items():
            title, intro = tx(L, "themes", k, "title"), tx(L, "themes", k, "intro")
            ms = B.by_rank(th["maxims"])
            trads = {q["tradition"] for m in ms for q in B.quotes_by.get(m, []) if B.weight(q) > 0}
            others = "".join(f'<li><a href="../{o}/">{esc(tx(L, "themes", o, "title"))}</a></li>' for o in B.THEMES if o != k)
            body = (f'<p class="label">{self.s("theme.label")}</p><h1>{esc(title)}</h1><p class="lede">{esc(intro)}</p>'
                    f'<p class="note">{self.s("theme.note", maxims=self.n("n.maxim", len(ms)), trads=self.n("n.tradition", len(trads)))}</p>'
                    + "".join(self.card(m, B.seed_of(m), self.s("theme.more"), up) for m in ms)
                    + f'<h2>{self.s("theme.others")}</h2><ul>{others}</ul>')
            desc = self.s("theme.desc", t=title, rules=self.n("n.rule", len(ms)), n=len(trads))
            ldt = self.ldp("CollectionPage", f"themes/{k}/", title, intro,
                           mainEntity=B.item_list(title, [(self.maxim(m), f"{L}/maxims/{m}/") for m in ms]))
            B.write(f"{L}/themes/{k}/index.html", self.page(B.fit_title(self.s("theme.title", t=title, n=len(trads))), body, 2, f"themes/{k}/", desc,
                                                            jsonld=[ldt], crumbs=self.crumbs((self.s("nav.themes"), "themes/")), crumb=title))
        intro = self.s("themes.intro")
        items = "".join(f'<li><a href="{k}/">{esc(tx(L, "themes", k, "title"))}</a><div class="chips"><span class="chip">{self.n("n.maxim", len(th["maxims"]))}</span></div>'
                        f'<p class="vmeta">{"; ".join(esc(self.maxim(m)) for m in B.by_rank(th["maxims"]))}</p></li>' for k, th in B.THEMES.items())
        lst = B.item_list(self.s("nav.themes"), [(tx(L, "themes", k, "title"), f"{L}/themes/{k}/") for k in B.THEMES])
        B.write(f"{L}/themes/index.html", self.page(self.s("themes.title"), f'<h1>{self.s("nav.themes")}</h1><p>{intro}</p><ul class="index">{items}</ul>', 1,
                                                    "themes/", intro, jsonld=[self.ldp("CollectionPage", "themes/", self.s("nav.themes"), intro, mainEntity=lst)],
                                                    crumbs=self.crumbs()))

    def traditions(self):
        B, esc, L = self.B, self.B.esc, self.L
        up = "../../../"
        for tk, tr in B.TR.items():
            if tk not in B.quotes_by_tradition:
                continue
            qs, ms = B.quotes_by_tradition[tk], B.TRAD_MAXIMS[tk]
            name = self.trad(tk)
            voices = sorted({q["thinker"] for q in qs}, key=B.sort_key)
            vs = and_list(L, voices) if len(voices) <= 6 else first_and_others(L, voices[:6], self.s("and.others"))
            note = ""
            if tr.get("derives_from"):
                ps = tr["derives_from"] if isinstance(tr["derives_from"], list) else [tr["derives_from"]]
                q1, q2 = QUOTE_MARKS[L]
                pn = and_list(L, [q1 + self.trad(p) + q2 for p in ps])
                note = f'<p class="note">{self.s("trad.derives", name=esc(name), parents=esc(pn), method=f"{up}{L}/method/")}</p>'
            lede = self.s("trad.lede", name=name, maxims=self.n("n.maxim", len(ms)), quotes=self.n("n.quote", len(qs)), voices=vs)
            cards = ""
            for m in ms:
                k = sum(1 for q in qs if q["concept"] == m)
                cards += self.card(m, B.tradition_best(tk, m), self.s("trad.more") + (self.s("trad.more.n", quotes=self.n("n.quote", k), name=name) if k > 1 else ""), up)
            body = (f'<p class="label">{self.s("trad.label")}</p><h1>{esc(name)}</h1><p class="lede">{esc(lede)}</p>{note}'
                    f'<p class="note">{self.s("trad.note")}</p>' + cards + f'<p><a href="../">{self.s("trad.all")}</a></p>')
            desc = self.s("trad.desc", name=name, rules=self.n("n.rule", len(ms)), quotes=self.n("n.quote", len(qs)))
            ldr = self.ldp("CollectionPage", f"traditions/{tk}/", name, lede, about={"@type": "Thing", "name": name},
                           mainEntity=B.item_list(name, [(self.maxim(m), f"{L}/maxims/{m}/") for m in ms]))
            B.write(f"{L}/traditions/{tk}/index.html", self.page(B.fit_title(self.s("trad.title", name=name, rules=self.n("n.rule", len(ms)))), body, 2,
                                                                 f"traditions/{tk}/", desc, noindex=len(ms) < B.TRAD_MIN, jsonld=[ldr],
                                                                 crumbs=self.crumbs((self.s("nav.traditions"), "traditions/")), crumb=name))
        intro = self.s("trads.intro")
        order = sorted(B.TRAD_MAXIMS, key=lambda k: (-len(B.TRAD_MAXIMS[k]), B.sort_key(B.TR[k]["name"])))
        rows = "".join(f'<li><a href="{k}/">{esc(self.trad(k))}</a><div class="chips"><span class="chip">{self.n("n.maxim", len(B.TRAD_MAXIMS.get(k, [])))}</span>'
                       f'<span class="chip">{self.n("n.quote", len(B.quotes_by_tradition.get(k, [])))}</span></div></li>' for k in order)
        lst = B.item_list(self.s("nav.traditions"), [(self.trad(k), f"{L}/traditions/{k}/") for k in B.TR if len(B.TRAD_MAXIMS.get(k, [])) >= B.TRAD_MIN])
        B.write(f"{L}/traditions/index.html", self.page(self.s("trads.title"), f'<h1>{self.s("nav.traditions")}</h1><p>{intro}</p><ul class="index">{rows}</ul>', 1,
                                                        "traditions/", intro, jsonld=[self.ldp("CollectionPage", "traditions/", self.s("nav.traditions"), intro, mainEntity=lst)],
                                                        crumbs=self.crumbs()))

    def lang_note(self):
        return self.s("about.lang")

    def method(self):
        B, L = self.B, self.L
        terms = '<ul class="terms">' + "".join(f"<li>{self.s('terms.' + k, wt=f'{B.W_T:g}', wr=f'{B.W_R:g}')}</li>" for k in ("w", "q", "k", "t", "r", "mr")) + "</ul>"
        periods = "".join(f"<li>{self.era(e)}</li>" for e in B.ERA_ORDER)
        legend = "".join(f"<dt>{self.pill(k)}</dt><dd>{self.s('legend.' + k)}</dd>" for k in B.VER_ORDER)
        body = self.s("method.body", formula=B.FORMULA, terms=terms, periods=periods, legend=legend, formal="../formal/",
                      spec="https://github.com/42maxims/42maxims.github.io/blob/master/SPEC.md", lang_note=self.lang_note())
        B.write(f"{L}/method/index.html", self.page(self.s("method.title"), body, 1, "method/", self.s("method.desc"), crumbs=self.crumbs()))

    def about(self):
        B, L = self.B, self.L
        body = self.s("about.body", repo="https://github.com/42maxims/42maxims.github.io", lang_note=self.lang_note())
        B.write(f"{L}/about/index.html", self.page(self.s("about.title"), body, 1, "about/", self.s("about.desc"), crumbs=self.crumbs()))

    def formal(self):
        B, esc, L = self.B, self.B.esc, self.L
        F = B.FORMAL

        def item(th):
            asm = "; ".join(F["assumptions"][a] for a in th["assumptions"])
            return (f'<li><strong>{self.s("fk." + th["kind"])}:</strong> <span lang="en">{esc(th["statement"])}</span> '
                    f'<a href="{B.REPO_BLOB}{th["file"]}#L{B.theorem_line(th)}"><code>{esc(th["name"])}</code></a>'
                    + (f'<br><small>{self.s("fk.assumes", a=esc(asm))}</small>' if asm else "") + "</li>")
        ranking = [x for x in F["theorems"] if x["group"] == "ranking"]
        deontic = [x for x in F["theorems"] if x["group"] == "deontic"]
        used = {a for x in deontic for a in x["assumptions"]}
        sections = "".join(
            f'<section id="{c["slug"]}" class="formal-maxim"><h3><a href="../maxims/{c["slug"]}/">{esc(self.maxim(c["slug"]))}</a></h3>'
            f'<ul>{"".join(item(x) for x in deontic if c["slug"] in x["maxims"])}</ul></section>'
            for c in B.order if c["slug"] in B.FORMAL_MAXIMS)
        assumptions = "".join("<li>" + esc(F["assumptions"][a]) + "</li>" for a in F["assumptions"] if a in used)
        body = (self.s("formal.intro", lean="https://github.com/42maxims/42maxims.github.io/tree/master/lean", json="../../lean/theorems.json", n=len(B.FORMAL_MAXIMS))
                + f'<h2 id="ranking">{self.s("formal.h.ranking")}</h2><p>{self.s("formal.p.ranking")}</p>'
                + f'<ul class="formal">{"".join(item(x) for x in ranking)}</ul>'
                + f'<h2 id="deontic">{self.s("formal.h.deontic")}</h2>{self.s("formal.p.deontic")}'
                + f'<h3 id="assumptions">{self.s("formal.h.assump")}</h3><ul lang="en">{assumptions}</ul>'
                + f'<h3>{self.s("formal.h.maxims")}</h3>{sections}'
                + f'<h2 id="not-claimed">{self.s("formal.h.not")}</h2>{self.s("formal.not")}'
                + f'<h2 id="check">{self.s("formal.h.check")}</h2><pre><code>cd lean\nlake exe cache get\nlake build\nlake exe scores ../data/maxims.json &gt; /tmp/lean-scores.json\npython3 scripts/check_against_python.py /tmp/lean-scores.json</code></pre>')
        B.write(f"{L}/formal/index.html", self.page(self.s("formal.title"), body, 1, "formal/", self.s("formal.desc"), crumbs=self.crumbs()))

    def anywhere(self):
        B, esc, L = self.B, self.B.esc, self.L
        S = B.SITE_URL
        snip_js = f'<script src="{S}/widget.js" async></script>'
        snip_js2 = '<div id="maxim"></div>\n<script src="' + S + '/widget.js" data-target="maxim" data-theme="dark" async></script>'
        snip_if = (f'<iframe src="{S}/embed/" title="Maxim of the day from {B.SITE_NAME}" width="100%" height="260" '
                   'style="border:0;max-width:36rem" loading="lazy"></iframe>')
        body = self.s("anywhere.body", motd="../maxim-of-the-day/", en_note=self.s("anywhere.en"), snip_js=esc(snip_js), snip_js2=esc(snip_js2),
                      snip_if=esc(snip_if), rss="../../feed.xml", json="../../daily.json", license=B.LICENSE_URL, en="/anywhere/")
        B.write(f"{L}/anywhere/index.html", self.page(self.s("anywhere.title"), body, 1, "anywhere/", self.s("anywhere.desc"), crumbs=self.crumbs()))

    def motd(self):
        B, esc, L = self.B, self.B.esc, self.L
        up = "../../"
        lst = [dict(e, maxim=self.maxim(e["slug"]), period=self.era(next(k for k, v in B.ERA_LABEL.items() if v == e["period"])),
                    tradition=self.trad(next(k for k, v in B.TR.items() if v["name"] == e["tradition"]))) for e in B.MOTD]
        e = lst[0]
        card = (f'<p class="label">{self.s("nav.daily.aria")}</p><h1 class="maxim"><a id="motd-link" href="{up}{L}/maxims/{e["slug"]}/">{esc(e["maxim"])}</a></h1>'
                f'<figure class="seed"><blockquote id="motd-text" lang="en">“{esc(e["text"])}”</blockquote><p class="qlang">{self.s("q.english")}</p>'
                f'<figcaption class="cite" id="motd-cite">— <a href="{up}{L}/voices/{e["voice"]}/">{esc(e["who"])}</a>, '
                f'<a href="{up}{L}/sources/{e["source_id"]}/"><em lang="en">{esc(e["work"])}</em></a> {self.pill("verified")}'
                f'<br>{esc(e["tradition"])} · {e["period"]}</figcaption></figure>'
                f'<p><a id="motd-more" href="{up}{L}/maxims/{e["slug"]}/">{self.s("motd.more")}</a></p>')
        js = B.motd_js.replace(json.dumps(B.MOTD, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"),
                               json.dumps(lst, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"))
        js = js.replace("var u='../';", f"var u='{up}';").replace("u+'maxims/'", f"u+'{L}/maxims/'").replace("u+'voices/'", f"u+'{L}/voices/'").replace("u+'sources/'", f"u+'{L}/sources/'")
        assert js != B.motd_js
        body = (card + f'<p class="note">{self.s("motd.note", n=len(lst))} <noscript>{self.s("motd.noscript", home="../")}</noscript></p>'
                f"<script>{js}</script>")
        B.write(f"{L}/maxim-of-the-day/index.html", self.page(self.s("motd.title"), body, 1, "maxim-of-the-day/", self.s("motd.desc"), crumbs=self.crumbs()))
