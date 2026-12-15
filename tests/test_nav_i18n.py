"""Every language works across the menu bar: on a /<lang>/ page each nav, brand and footer link stays in <lang> and exists, every page's
language menu leads to the same page in each language (never to a home page instead), and every such page carries complete hreflang
alternates. Catches a menu item that is English only (it would drop a reader out of their language) or a menu page missing in a language.
Run after python3 build.py."""
import json, os, posixpath, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import i18n  # noqa: E402

LANGS = list(i18n.LANGS)
SITE = "https://42maxims.com"
HEADER = re.compile(r"<header>(.*?)</header>", re.S)
MAIN_NAV = re.compile(r'<nav aria-label="[^"]*">(.*?)</nav>', re.S)
SWITCHER = re.compile(r'<nav class="langs"[^>]*>(.*?)</nav>', re.S)
FOOTER = re.compile(r"<footer>(.*?)</footer>", re.S)
HREF = re.compile(r'<a ([^>]*?)href="([^"#]*)"([^>]*)>')
ALT = re.compile(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)">')
OUTSIDE = ("http", "mailto:", "data:", "javascript:")


def pages():
    """(url path like /es/voices/x/, html) for every generated page that carries the site chrome."""
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("tests", "tools", "data", "__pycache__", "scripts", "docs", "share", "node_modules")]
        for f in files:
            if f != "index.html":
                continue
            rel = os.path.relpath(os.path.join(base, f), ROOT)
            url = "/" + rel[:-len("index.html")]
            if url in ("/embed/",) or url.startswith("/lean/"):
                continue
            h = open(os.path.join(base, f), encoding="utf-8").read()
            if SWITCHER.search(h):
                yield url, h


def lang_of(url):
    first = url.strip("/").split("/")[0]
    return first if first in LANGS else "en"


def strip_lang(url):
    return "/" + url.strip("/").split("/", 1)[1] + "/" if lang_of(url) != "en" and "/" in url.strip("/") else ("/" if lang_of(url) != "en" else url)


def resolve(url, href):
    t = posixpath.normpath(posixpath.join(url, href))
    return t + "/" if href.endswith("/") or href in (".", "") else t


def exists(url):
    p = os.path.join(ROOT, url.lstrip("/"))
    return os.path.exists(os.path.join(p, "index.html")) if url.endswith("/") else os.path.exists(p)


ALL = list(pages())


class MenuPagesInEveryLanguage(unittest.TestCase):
    def test_pages_found(self):
        self.assertGreater(len(ALL), 2500)
        self.assertEqual({lang_of(u) for u, _ in ALL}, {"en", *LANGS})

    def test_nav_links_stay_in_the_language_and_exist(self):
        """Nav, brand and footer on /<lang>/ pages: no link may leave the language (the feed is the one language-free file)."""
        n = 0
        for url, h in ALL:
            lang = lang_of(url)
            if lang == "en":
                continue
            hd = HEADER.search(h).group(1)
            nav = MAIN_NAV.search(hd).group(1)
            links = [m.group(2) for m in HREF.finditer(nav)] + [m.group(1) for m in re.finditer(r'<p class="brand"><a href="([^"]*)"', hd)]
            links += [m.group(2) for m in HREF.finditer(FOOTER.search(h).group(1)) if not m.group(2).startswith(OUTSIDE) and not m.group(2).endswith("feed.xml")]
            self.assertEqual(len([m for m in HREF.finditer(nav)]), 8, url)  # Home, Voices, Sources, Themes, Traditions, Daily, Method, About
            for href in links:
                if href.startswith(OUTSIDE):
                    continue
                t = resolve(url, href)
                n += 1
                with self.subTest(page=url, href=href):
                    self.assertEqual(lang_of(t), lang, f"{url}: nav/footer link {href} -> {t} leaves /{lang}/")
                    self.assertTrue(exists(t), f"{url}: {href} -> {t} does not exist")
        self.assertGreater(n, 10000)

    def test_menu_pages_exist_in_every_language(self):
        main = ["", "voices/", "sources/", "themes/", "traditions/", "maxim-of-the-day/", "method/", "about/"]
        for l in LANGS:
            for p in main:
                self.assertTrue(exists(f"/{l}/{p}"), (l, p))
        V = json.load(open(os.path.join(ROOT, "data/voices.json"), encoding="utf-8"))
        S = json.load(open(os.path.join(ROOT, "data/sources.json"), encoding="utf-8"))
        for l in LANGS:
            for k in V:
                self.assertTrue(exists(f"/{l}/voices/{k}/"), (l, k))
            for k in S:
                self.assertTrue(exists(f"/{l}/sources/{k}/"), (l, k))

    def test_menu_pages_are_translated(self):
        """The Voices and Sources pages carry translated text (not the English intro, filter labels or headings) in every language but English."""
        for l in LANGS:
            for p in ("voices/", "sources/"):
                en = open(os.path.join(ROOT, p, "index.html"), encoding="utf-8").read()
                h = open(os.path.join(ROOT, l, p, "index.html"), encoding="utf-8").read()
                intro = lambda x: re.search(r"</h1><p>(.*?)</p>", x).group(1)
                self.assertNotEqual(intro(h), intro(en), (l, p))
                for needle in ("Jump to a", "Show one", ">All (", "Quotes (", "1 quote", " quotes<"):
                    if l == "fr" and "Source" in needle:  # French also says Source
                        continue
                    self.assertNotIn(needle, h, (l, p, needle))
        for l in LANGS:  # a voice page and a source page: labels, headings and summary are translated
            for p in ("voices/confucius/", "sources/analects/"):
                h = open(os.path.join(ROOT, l, p, "index.html"), encoding="utf-8").read()
                for needle in ('class="label">Voice<', 'class="label">Source<', "<h2>Works<", "<h2>Quotes (", "References</p>", "Maxim: <a"):
                    if l == "fr" and "Source" in needle:  # French also says Source
                        continue
                    self.assertNotIn(needle, h, (l, p, needle))

    def test_links_inside_translated_pages_stay_in_the_language(self):
        """Every internal link in the body of a /<lang>/ page goes to /<lang>/ too, except the link to this page's English original, links marked
        hreflang=en on purpose, and data files such as the feed. Quote, voice, source, maxim, theme and tradition links therefore never drop a reader into English."""
        for url, h in ALL:
            lang = lang_of(url)
            if lang == "en":
                continue
            body = h.split("</header>", 1)[1].split("<footer>", 1)[0]
            body = re.sub(r'<p class="tr-note">.*?</p>', "", body, flags=re.S)
            for m in HREF.finditer(body):
                attrs, href = m.group(1) + m.group(3), m.group(2)
                if href.startswith(OUTSIDE) or href.endswith("feed.xml") or 'hreflang="en"' in attrs:
                    continue
                t = resolve(url, href)
                if t == strip_lang(url) or re.search(r"\.[a-z]+$", t):  # this page's own English original; a data file (feed, JSON)
                    continue
                with self.subTest(page=url, href=href):
                    self.assertEqual(lang_of(t), lang, f"{url}: {href} -> {t}")


class LanguageMenuTargets(unittest.TestCase):
    def test_every_dropdown_target_exists_and_is_the_same_page(self):
        n = 0
        for url, h in ALL:
            base = strip_lang(url)
            links = re.findall(r'<a href="([^"]+)" hreflang="([^"]+)"', SWITCHER.search(h).group(1))
            self.assertEqual(len(links), len(i18n.ALL_LANGS), url)
            for (target, code), l in zip(links, i18n.ALL_LANGS):
                want = base if l == "en" else f"/{l}{base}"
                n += 1
                with self.subTest(page=url, to=l):
                    self.assertEqual(target, want, f"{url}: the {l} option must lead to the same page")
                    self.assertTrue(exists(target), f"{url}: {target} does not exist")
                    self.assertEqual(code, i18n.HREFLANG[l])
        self.assertGreater(n, 25000)

    def test_every_menu_page_has_complete_hreflang(self):
        for url, h in ALL:
            base = strip_lang(url)
            want = {"en": f"{SITE}{base}", "x-default": f"{SITE}{base}", **{i18n.HREFLANG[l]: f"{SITE}/{l}{base}" for l in LANGS}}
            with self.subTest(page=url):
                self.assertEqual(dict(ALT.findall(h)), want)


if __name__ == "__main__":
    unittest.main()
