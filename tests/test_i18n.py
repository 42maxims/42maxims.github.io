"""Translated mirrors /<lang>/ (SPEC §3.5): lang, dir and hreflang, coverage, the quote rule, the language switcher, right-to-left
pages and the self-hosted fonts. Run after python3 build.py."""
import glob, html, json, os, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, ROOT)
import validate  # noqa: E402
import i18n  # noqa: E402  (the language list: i18n.LANGUAGES)

SITE = "https://42maxims.com"
LANGS = {l: i18n.HREFLANG[l] for l in i18n.LANGS}   # key -> lang/hreflang code
MENU = ["English", "Español", "Français", "Deutsch", "Português", "Русский", "中文", "日本語", "हिन्दी", "العربية"]
CODES = ["en", "es", "fr", "de", "pt", "ru", "zh-Hans", "ja", "hi", "ar"]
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
            for p in ["", "voices/", "sources/", "themes/", "traditions/", "method/", "about/", "formal/", "anywhere/", "maxim-of-the-day/"]:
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
                    self.assertIn(f'<html lang="{code}"{" dir=\"rtl\"" if l in i18n.RTL else ""}>', h)
                    self.assertIn(f'<link rel="canonical" href="{SITE}/{rel[:-len("index.html")]}">', h)

    def test_hreflang_alternates_are_complete_and_reciprocal(self):
        pages = [r for l in LANGS for r in html_files(l)]
        bases = {base_of(r) for r in pages}
        for b in sorted(bases):
            want = {"en": f"{SITE}/{b}", "x-default": f"{SITE}/{b}", **{code: f"{SITE}/{l}/{b}" for l, code in LANGS.items()}}
            for rel in [f"{b}index.html"] + [f"{l}/{b}index.html" for l in LANGS]:
                with self.subTest(page=rel):
                    self.assertEqual(dict(ALT.findall(read(rel))), want)

    def test_voices_and_sources_have_hreflang(self):
        """The menu pages Voices and Sources (and every voice and source) exist in every language: tests/test_nav_i18n.py."""
        for rel in ["voices/index.html", "sources/index.html", "voices/confucius/index.html", "sources/analects/index.html"]:
            self.assertEqual(len(ALT.findall(read(rel))), len(LANGS) + 2, rel)

    def test_sitemap_lists_translations(self):
        sm = read("sitemap.xml")
        for l in LANGS:
            self.assertIn(f"<loc>{SITE}/{l}/</loc>", sm)
            self.assertIn(f"<loc>{SITE}/{l}/maxims/golden-rule/</loc>", sm)

    def test_translated_note_links_to_english(self):
        for l in LANGS:
            h = read(f"{l}/maxims/golden-rule/index.html")
            self.assertRegex(h, r'<p class="tr-note">[^<]+<a href="/maxims/golden-rule/" hreflang="en">')  # link text is in the page language

    def test_cjk_font_fallback(self):
        css = read("style.css")
        self.assertRegex(css, r'html:lang\(zh-Hans\) body\{font-family:[^}]*"Noto Serif SC"[^}]*serif\}')
        self.assertIn('"PingFang SC"', css)
        self.assertRegex(css, r'html:lang\(ja\) body\{font-family:[^}]*"42M Noto Serif JP","Hiragino Mincho ProN","Yu Mincho"[^}]*serif\}')
        self.assertRegex(css, r'html:lang\(ja\) em,html:lang\(ja\) \.echoes\{font-style:normal\}')
        self.assertRegex(css, r'html:lang\(hi\) body\{font-family:[^}]*"42M Noto Serif Devanagari","Tiro Devanagari Hindi"[^}]*;line-height:1\.8\}')
        self.assertRegex(css, r'html:lang\(ar\) body\{font-family:[^}]*"42M Noto Naskh Arabic",Amiri,"Geeza Pro","Traditional Arabic",Tahoma')
        self.assertIn("html:lang(ar) *{letter-spacing:normal}", css)
        self.assertIn("html:lang(ar) em,html:lang(ar) .echoes{font-style:normal}", css)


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
                self.assertTrue(validate.bible_url_ok(x["url"]), k)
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
                self.assertEqual([x[3] for x in links], MENU)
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
                              r'<span lang="[^"]+">([^<]+)</span></summary><ul>(<li><a [^>]+>[^<]+</a></li>){10}</ul></details><script>([^<]+)</script></nav></header>', h)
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
        self.assertEqual(hrefs, ["/maxims/forgiveness/"] + [f"/{l}/maxims/forgiveness/" for l in i18n.LANGS])
        m = self.SW.search(read("voices/confucius/index.html"))  # menu pages too: the same page in every language
        self.assertEqual(re.findall(r'href="([^"]+)"', m.group(1)), ["/voices/confucius/"] + [f"/{l}/voices/confucius/" for l in i18n.LANGS])
        m = self.SW.search(read("ja/sources/index.html"))
        self.assertEqual(re.findall(r'href="([^"]+)"', m.group(1)), ["/sources/"] + [f"/{l}/sources/" for l in i18n.LANGS])

    def test_menu_order_codes_and_attributes(self):
        """Ten entries in the stated order, each with matching hreflang and lang codes; the list scrolls on short screens."""
        self.assertEqual([e for _, _, _, e in i18n.LANGUAGES], MENU)
        self.assertEqual([c for _, c, _, _ in i18n.LANGUAGES], CODES)
        self.assertEqual([o for _, _, o, _ in i18n.LANGUAGES],
                         ["en_GB", "es_ES", "fr_FR", "de_DE", "pt_BR", "ru_RU", "zh_CN", "ja_JP", "hi_IN", "ar_AR"])
        for rel in ("index.html", "ar/maxims/golden-rule/index.html", "ja/themes/index.html", "hi/index.html"):
            m = self.SW.search(read(rel))
            links = re.findall(r'<a href="[^"]+" hreflang="([^"]+)" lang="([^"]+)"[^>]*>([^<]+)</a>', m.group(1))
            self.assertEqual(links, [(c, c, e) for c, e in zip(CODES, MENU)], rel)
        css = read("style.css")
        self.assertRegex(css, r"\.langs ul\{max-height:[^}]*overflow-y:auto")

    def test_og_locale(self):
        for l, loc in (("", "en_GB"), ("pt/", "pt_BR"), ("ar/", "ar_AR"), ("ja/", "ja_JP")):
            self.assertIn(f'<meta property="og:locale" content="{loc}">', read(f"{l}index.html"))



class ScriptTags(unittest.TestCase):
    def test_no_escaped_script_close_tags(self):
        """A literal <\\/script> does not close a script element in HTML."""
        for lang in LANGS:
            for dirpath, _, files in os.walk(os.path.join(ROOT, lang)):
                for f in files:
                    if f.endswith(".html"):
                        with open(os.path.join(dirpath, f), encoding="utf-8") as fh:
                            self.assertNotIn("<\\/script>", fh.read(), os.path.join(dirpath, f))  # escaped_script


class RightToLeft(unittest.TestCase):
    def test_arabic_pages_are_rtl(self):
        files = html_files("ar")
        self.assertGreater(len(files), 100)
        for rel in files:
            with self.subTest(page=rel):
                self.assertTrue(read(rel).startswith('<!doctype html><html lang="ar" dir="rtl">'))

    def test_other_pages_are_not_rtl(self):
        files = [os.path.relpath(f, ROOT) for f in glob.glob(os.path.join(ROOT, "**", "*.html"), recursive=True)]
        files = [f for f in files if not f.startswith(("ar/", "lean/", "tests/", "data/"))]
        self.assertGreater(len(files), 1000)
        for rel in files:
            with self.subTest(page=rel):
                self.assertNotIn('dir="rtl"', read(rel))

    def test_english_inside_arabic_pages_is_isolated_ltr(self):
        for rel in ("ar/maxims/golden-rule/index.html", "ar/index.html", "ar/themes/kindness/index.html", "ar/maxim-of-the-day/index.html"):
            h = read(rel)
            body = h[h.index("<main>"):]
            with self.subTest(page=rel):
                self.assertNotRegex(body, r' lang="en"(?! dir="ltr")')  # every English element in the content is marked ltr
        h = read("ar/maxims/golden-rule/index.html")
        self.assertRegex(h, r'<blockquote lang="en" dir="ltr">“')
        css = read("style.css")
        self.assertIn("[dir=rtl] [lang=en]{unicode-bidi:isolate}", css)
        self.assertIn("[dir=rtl] .formula{direction:ltr", css)  # the score equation reads left to right
        self.assertNotIn('dir="ltr"', read("es/maxims/golden-rule/index.html"))

    def test_rtl_layout_is_mirrored(self):
        css = read("style.css")
        for rule in ("[dir=rtl] .langs{right:auto;left:0}", "[dir=rtl] .langs ul{right:auto;left:0}",
                     "[dir=rtl] .brand{padding-right:0;padding-left:7rem}", "[dir=rtl] th{text-align:right}",
                     "[dir=rtl] .seed,[dir=rtl] .profile{border-left:0;border-right:4px solid var(--accent-soft)}",
                     "[dir=rtl] .story{padding:0 1.25rem 0 0;border-left:0;border-right:4px solid var(--accent-soft)}",
                     "[dir=rtl] td.n{left:auto;right:0}"):
            self.assertIn(rule, css)


class Fonts(unittest.TestCase):
    FACE = re.compile(r'@font-face\{font-family:"([^"]+)";src:url\("fonts/([^"?]+)\?v=[0-9a-f]{10}"\) format\("woff2"\);'
                      r'font-weight:400;font-style:normal;font-display:swap\}')

    def test_font_files_exist_and_faces_point_to_them(self):
        css = read("style.css")
        faces = dict(self.FACE.findall(css))
        self.assertEqual(faces, {fam: f for fam, f in i18n.FONTS.values()})
        for fam, f in faces.items():
            p = os.path.join(ROOT, "fonts", f)
            self.assertTrue(os.path.exists(p), f)
            with open(p, "rb") as fh:
                self.assertEqual(fh.read(4), b"wOF2", f)
        self.assertTrue(os.path.exists(os.path.join(ROOT, "fonts", "OFL.txt")))
        self.assertNotRegex(css, r"url\([\"']?(https?:)?//")  # self-hosted: no third-party font requests

    def test_faces_are_only_used_on_their_language(self):
        css = read("style.css")
        for lang, (fam, _) in i18n.FONTS.items():
            uses = [m.start() for m in re.finditer(re.escape(f'"{fam}"'), css)]
            self.assertGreaterEqual(len(uses), 2, fam)  # the @font-face rule and at least one font-family use
            for pos in uses:
                rule = css[css.rfind("}", 0, pos) + 1:pos].strip()
                if rule.startswith("@font-face"):
                    continue
                with self.subTest(font=fam, rule=rule[:60]):
                    self.assertTrue(all(sel.strip().startswith(f"html:lang({lang})") for sel in rule.split("{")[0].split(",")))


class Formatting(unittest.TestCase):
    def test_lists(self):
        self.assertEqual(i18n.and_list("ja", ["A", "B", "C"]), "A、BとC")
        self.assertEqual(i18n.and_list("zh", ["A", "B", "C"]), "A、B和C")
        self.assertEqual(i18n.and_list("ar", ["أ", "ب", "ج"]), "أ، ب، وج")
        self.assertEqual(i18n.and_list("ar", ["أ", "ب"]), "أ وب")
        self.assertEqual(i18n.and_list("ar", ["أ", "Confucius"]), "أ و Confucius")
        self.assertEqual(i18n.and_list("de", ["A"]), "A")
        self.assertEqual(i18n.first_and_others("ja", ["A", "B"], "など"), "A、Bなど")
        self.assertEqual(i18n.first_and_others("ar", ["A", "B"], "x"), "A، B x")
        self.assertEqual(i18n.first_and_others("ru", ["A", "B"], "x"), "A, B x")

    def test_quote_marks_and_plurals(self):
        self.assertEqual(set(i18n.QUOTE_MARKS), set(i18n.LANGS))
        self.assertEqual(i18n.QUOTE_MARKS["de"], ("„", "“"))
        self.assertEqual(i18n.QUOTE_MARKS["ja"], ("「", "」"))
        for l in i18n.ALL_LANGS:
            self.assertTrue(i18n.n_(l, "n.quote", 1) and i18n.n_(l, "n.quote", 2))

    def test_validator_word_forms_keep_combining_marks(self):
        self.assertEqual(validate.norm("सत्य बोलो।"), "सत्य बोलो")
        self.assertEqual(validate.norm("بِسْمِ اللَّهِ"), "بِسْمِ اللَّهِ")
        errs = []
        validate.check_i18n_text("x", "कहा गया है: “सत्य बोलो”।", "hi", [], ["सत्यं वद। सत्य बोलो धर्म का आचरण करो।"], errs.append)
        self.assertEqual(errs, [])
        errs = []
        validate.check_i18n_text("x", "聖書には「隣人を愛せよ」とある。", "ja", [], ["自分を愛するように、あなたの隣人を愛せよ。"], errs.append)
        self.assertEqual(errs, [])
        errs = []
        validate.check_i18n_text("x", "聖書には「隣人を大切に」とある。", "ja", [], ["自分を愛するように、あなたの隣人を愛せよ。"], errs.append)
        self.assertTrue(errs)
        errs = []
        validate.check_i18n_text("x", "Er sagte »liebe deinen Nächsten« dazu.", "de", [], [], errs.append)
        self.assertTrue(errs)  # reversed guillemets would escape the quote check

    def test_bible_hosts(self):
        for u in ("https://www.biblegateway.com/passage/?search=x", "https://api.getbible.net/v2/x.json", "https://ebible.org/x",
                  "https://ja.wikisource.org/wiki/x"):
            self.assertTrue(validate.bible_url_ok(u), u)
        for u in ("http://www.biblegateway.com/x", "https://example.com/x", "https://biblegateway.com.evil.org/x"):
            self.assertFalse(validate.bible_url_ok(u), u)


if __name__ == "__main__":
    unittest.main()
