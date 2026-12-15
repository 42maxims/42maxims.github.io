"""Translated mirrors /es/, /fr/, /zh/ (SPEC §3.5): lang and hreflang, coverage, the quote rule and the language switcher.
Run after python3 build.py."""
import glob, html, json, os, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import validate  # noqa: E402

SITE = "https://42maxims.com"
LANGS = {"es": "es", "fr": "fr", "zh": "zh-Hans"}
D = json.load(open(os.path.join(ROOT, "data/maxims.json"), encoding="utf-8"))
THEMES = json.load(open(os.path.join(ROOT, "data/themes.json"), encoding="utf-8"))
TEXT = {l: json.load(open(os.path.join(ROOT, "data/i18n", f"{l}.json"), encoding="utf-8")) for l in LANGS}
BIBLE = json.load(open(os.path.join(ROOT, "data/i18n/bible.json"), encoding="utf-8"))["verses"]
QUOTES = {q["text"] for q in D["quotes"]}
ALT = re.compile(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)">')


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def html_files(prefix):
    return sorted(os.path.relpath(f, ROOT) for f in glob.glob(os.path.join(ROOT, prefix, "**", "index.html"), recursive=True))


def base_of(rel):
    parts = rel.split("/", 1)
    b = parts[1] if parts[0] in LANGS else rel
    return b[:-len("index.html")]


class Coverage(unittest.TestCase):
    def test_every_maxim_translated_in_every_language(self):
        for l in LANGS:
            for c in D["concepts"]:
                with self.subTest(lang=l, slug=c["slug"]):
                    e = TEXT[l]["maxims"][c["slug"]]
                    self.assertTrue(e["maxim"].strip() and e["summary"].strip())
                    h = read(f"{l}/maxims/{c['slug']}/index.html")
                    self.assertIn(f'<h1 class="maxim">{html.escape(e["maxim"])}</h1>'.replace(" ", ""), h.replace("\u00a0", "").replace(" ", ""))

    def test_themes_and_traditions_translated(self):
        for l in LANGS:
            self.assertEqual(set(TEXT[l]["themes"]), set(THEMES), l)
            self.assertEqual(set(TEXT[l]["traditions"]), set(D["traditions"]), l)

    def test_main_pages_exist(self):
        for l in LANGS:
            for p in ["", "themes/", "traditions/", "method/", "about/", "formal/", "anywhere/", "maxim-of-the-day/"]:
                self.assertTrue(os.path.exists(os.path.join(ROOT, l, p, "index.html")), (l, p))
            for k in THEMES:
                self.assertTrue(os.path.exists(os.path.join(ROOT, l, "themes", k, "index.html")))

    def test_validator_accepts_translations(self):
        errors, _ = validate.validate(ROOT)
        self.assertEqual([e for e in errors if "data/i18n" in e], [])


class LangAndHreflang(unittest.TestCase):
    def test_html_lang_and_canonical(self):
        for l, code in LANGS.items():
            files = html_files(l)
            self.assertGreater(len(files), 100, l)
            for rel in files:
                h = read(rel)
                with self.subTest(page=rel):
                    self.assertIn(f'<html lang="{code}">', h)
                    self.assertIn(f'<link rel="canonical" href="{SITE}/{rel[:-len("index.html")]}">', h)

    def test_hreflang_alternates_are_complete_and_reciprocal(self):
        pages = html_files("es") + html_files("fr") + html_files("zh")
        bases = {base_of(r) for r in pages}
        for b in sorted(bases):
            want = {"en": f"{SITE}/{b}", "es": f"{SITE}/es/{b}", "fr": f"{SITE}/fr/{b}", "zh-Hans": f"{SITE}/zh/{b}",
                    "x-default": f"{SITE}/{b}"}
            for rel in [f"{b}index.html"] + [f"{l}/{b}index.html" for l in LANGS]:
                with self.subTest(page=rel):
                    self.assertEqual(dict(ALT.findall(read(rel))), want)

    def test_english_only_pages_have_no_hreflang(self):
        for rel in ["voices/index.html", "sources/index.html", "voices/confucius/index.html"]:
            self.assertEqual(ALT.findall(read(rel)), [], rel)

    def test_sitemap_lists_translations(self):
        sm = read("sitemap.xml")
        for l in LANGS:
            self.assertIn(f"<loc>{SITE}/{l}/</loc>", sm)
            self.assertIn(f"<loc>{SITE}/{l}/maxims/golden-rule/</loc>", sm)

    def test_translated_note_links_to_english(self):
        for l in LANGS:
            h = read(f"{l}/maxims/golden-rule/index.html")
            self.assertRegex(h, r'<p class="tr-note">[^<]+<a href="/maxims/golden-rule/" hreflang="en" lang="en">')

    def test_cjk_font_fallback(self):
        css = read("style.css")
        self.assertRegex(css, r'html:lang\(zh-Hans\) body\{font-family:[^}]*"Noto Serif SC"[^}]*serif\}')
        self.assertIn('"PingFang SC"', css)


class QuoteRule(unittest.TestCase):
    def test_quotes_on_translated_pages_are_verified_english_or_public_domain_bible(self):
        pd = {x["text"] for e in BIBLE.values() for x in e.values()}
        for l in LANGS:
            for rel in html_files(l):
                h = read(rel)
                for attrs, inner in re.findall(r"<blockquote([^>]*)>(.*?)</blockquote>", h, re.S):
                    with self.subTest(page=rel):
                        self.assertIn('lang="en"', attrs)
                        t = html.unescape(inner)
                        self.assertTrue(t[0] == "“" and t[-1] == "”")
                        self.assertIn(t[1:-1], QUOTES)
                for inner in re.findall(r'<p class="pd" lang="[^"]+">“(.*?)”<span', h, re.S):
                    self.assertIn(html.unescape(inner), pd, rel)

    def test_validator_rejects_our_own_translation_in_quotes(self):
        errs = []
        validate.check_i18n_text("x", "Proverbios dice: “El que ama a Dios ama a su prójimo”.", "es", ["Love thy neighbour"], [], errs.append)
        self.assertTrue(errs)
        errs = []
        validate.check_i18n_text("x", "Dice: “love thy neighbour” y algo más.", "es", ["Thou shalt love thy neighbour as thyself"], [], errs.append)
        self.assertEqual(errs, [])
        errs = []
        validate.check_i18n_text("x", "孔子说：“己所不欲，勿施于人”。", "zh", ["What you do not want done to yourself, do not do to others."], [], errs.append)
        self.assertTrue(errs)
        errs = []
        validate.check_i18n_text("x", "箴言说：“你的仇敌若饿了，就给他饭吃”。", "zh", [], ["你的仇敌若饿了，就给他饭吃；若渴了，就给他水喝；"], errs.append)
        self.assertEqual(errs, [])

    def test_bible_entries_have_sources(self):
        self.assertGreater(len(BIBLE), 100)
        for k, e in BIBLE.items():
            for l, x in e.items():
                self.assertIn(l, LANGS)
                self.assertTrue(x["url"].startswith("https://www.biblegateway.com/passage/?"), k)
                self.assertTrue(x["text"] and x["ref"] and x["version"])


class Switcher(unittest.TestCase):
    SW = re.compile(r'<nav class="langs" aria-label="[^"]+">(.*?)</nav>')

    def test_every_page_has_switcher(self):
        files = [os.path.relpath(f, ROOT) for f in glob.glob(os.path.join(ROOT, "**", "*.html"), recursive=True)]
        files = [f for f in files if f not in ("embed/index.html", "404.html") and not f.startswith(("lean/", "tests/", "data/"))]
        self.assertGreater(len(files), 400)
        for rel in files:
            m = self.SW.search(read(rel))
            with self.subTest(page=rel):
                self.assertTrue(m)
                links = re.findall(r'<a href="([^"]+)" hreflang="([^"]+)" lang="[^"]+"( aria-current="page")?>([^<]+)</a>', m.group(1))
                self.assertEqual([x[3] for x in links], ["English", "Español", "Français", "中文"])
                lang = rel.split("/")[0] if rel.split("/")[0] in LANGS else "en"
                cur = [x[1] for x in links if x[2]]
                self.assertEqual(cur, [LANGS.get(lang, "en")])

    def test_switcher_is_a_dropdown_menu(self):
        """A native <details> menu (keyboard-usable, no JS) at the end of the header, labelled, showing the current language."""
        for rel, cur in (("index.html", "English"), ("es/index.html", "Español"), ("fr/maxims/courage/index.html", "Français"),
                         ("zh/themes/index.html", "中文"), ("voices/confucius/index.html", "English")):
            h = read(rel)
            with self.subTest(page=rel):
                m = re.search(r'<nav class="langs" aria-label="([^"]+)"><details class="langs-menu"><summary><span class="vh">([^<]+): </span>'
                              r'<span lang="[^"]+">([^<]+)</span></summary><ul>(<li><a [^>]+>[^<]+</a></li>){4}</ul></details><script>([^<]+)</script></nav></header>', h)
                self.assertTrue(m)
                self.assertEqual(m.group(1), m.group(2))
                self.assertEqual(m.group(3), cur)
                self.assertNotRegex(m.group(0), r"\bon[a-z]+=")
                js = m.group(5)  # closes the menu on choosing any option (the current one only closes), outside click, Escape, bfcache
                for needle in ("removeAttribute('open')", "pageshow", "Escape", "aria-current"):
                    self.assertIn(needle, js)
        css = read("style.css")
        self.assertIn(".langs{position:absolute;top:0;right:0", css)
        self.assertIn(".langs summary:focus-visible", css)

    def test_switcher_targets_same_page(self):
        m = self.SW.search(read("fr/maxims/forgiveness/index.html"))
        hrefs = re.findall(r'href="([^"]+)"', m.group(1))
        self.assertEqual(hrefs, ["/maxims/forgiveness/", "/es/maxims/forgiveness/", "/fr/maxims/forgiveness/", "/zh/maxims/forgiveness/"])
        m = self.SW.search(read("voices/confucius/index.html"))  # English only: other languages go to their home page
        self.assertEqual(re.findall(r'href="([^"]+)"', m.group(1)), ["/voices/confucius/", "/es/", "/fr/", "/zh/"])


if __name__ == "__main__":
    unittest.main()


class ScriptTags(unittest.TestCase):
    def test_no_escaped_script_close_tags(self):
        """A literal <\\/script> does not close a script element in HTML."""
        for lang in ("es", "fr", "zh"):
            for dirpath, _, files in os.walk(os.path.join(ROOT, lang)):
                for f in files:
                    if f.endswith(".html"):
                        with open(os.path.join(dirpath, f), encoding="utf-8") as fh:
                            self.assertNotIn("<\\/script>", fh.read(), os.path.join(dirpath, f))  # escaped_script

