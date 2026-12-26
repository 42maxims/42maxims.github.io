"""Daily maxim outside the site: daily.json, feed.xml, widget.js, /embed/, /anywhere/. Run after python3 build.py."""
import datetime, glob, html, json, os, re, subprocess, unittest
import xml.etree.ElementTree as ET
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import build
from validate import check_daily

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = datetime.date
SITE = "https://42maxims.com"


def rd(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


DAILY = json.loads(rd("daily.json"))


class DailyJsonTests(unittest.TestCase):
    def test_validator_passes(self):
        self.assertEqual(check_daily(ROOT), [])

    def test_same_list_as_motd_page(self):
        self.assertEqual([m["slug"] for m in DAILY["maxims"]], [e["slug"] for e in build.MOTD])
        for m, e in zip(DAILY["maxims"], build.MOTD):
            self.assertEqual(m["maxim"], e["maxim"])
            self.assertEqual(m["quote"]["text"], e["text"])
            self.assertEqual(m["quote"]["thinker"], e["who"])
            self.assertEqual(m["url"], f"{SITE}/maxims/{e['slug']}/")

    def test_schedule_matches_motd_rule_and_spans_years(self):
        days = DAILY["schedule"]["days"]
        for k, i in days.items():
            self.assertEqual(build.MOTD[i]["slug"], build.MOTD[build.motd_index(D.fromisoformat(k), len(build.MOTD))]["slug"])
        start = D.fromisoformat(DAILY["schedule"]["from"])
        end = D.fromisoformat(DAILY["schedule"]["through"])
        self.assertLessEqual(start, build.DAILY_FROM - datetime.timedelta(days=300))
        self.assertGreaterEqual(end, build.DAILY_FROM + datetime.timedelta(days=1000))  # years of runway without rebuilds
        self.assertIn(build.DAILY_FROM.isoformat(), days)

    def test_no_build_timestamp(self):
        # Output must not depend on when the build ran, or CI's "committed output matches build" fails the next day.
        self.assertNotRegex(rd("daily.json"), r"generated|built_at|updated")


class FeedTests(unittest.TestCase):
    def setUp(self):
        self.ch = ET.fromstring(rd("feed.xml")).find("channel")
        self.items = self.ch.findall("item")

    def test_rss_shape(self):
        root = ET.fromstring(rd("feed.xml"))
        self.assertEqual(root.tag, "rss")
        self.assertEqual(root.get("version"), "2.0")
        self.assertEqual(self.ch.find("link").text, SITE + "/maxim-of-the-day/")

    def test_items_are_daily_entries_newest_first_no_future(self):
        dates = []
        for it in self.items:
            day = D.fromisoformat(it.find("title").text[:10])
            dates.append(day)
            e = build.MOTD[build.motd_index(day, len(build.MOTD))]
            self.assertEqual(it.find("title").text, f"{day.isoformat()}: {e['maxim']}")
            self.assertEqual(it.find("link").text, f"{SITE}/maxims/{e['slug']}/")
            self.assertIn(e["text"], html.unescape(it.find("description").text))
            self.assertTrue(it.find("pubDate").text.endswith("+0000"))
        self.assertEqual(dates, sorted(dates, reverse=True))
        self.assertEqual(len(set(dates)), len(dates))
        self.assertEqual(dates[0], build.DAILY_FROM)
        self.assertGreaterEqual(len(dates), 360)

    def test_autodiscovery_on_every_site_page(self):
        n = 0
        for f in glob.glob(os.path.join(ROOT, "**", "*.html"), recursive=True):
            rel = os.path.relpath(f, ROOT)
            if rel.startswith(".git") or rel == "embed/index.html":
                continue
            with open(f, encoding="utf-8") as fh:
                self.assertIn('rel="alternate" type="application/rss+xml"', fh.read(), rel)
            n += 1
        self.assertGreater(n, 100)


class WidgetTests(unittest.TestCase):
    def test_widget_is_standalone_and_private(self):
        js = rd("widget.js")
        self.assertIn("/daily.json", js)
        self.assertIn("schedule", js)
        self.assertIn("toISOString", js)  # UTC day
        self.assertIn("attachShadow", js)
        self.assertIn("prefers-color-scheme:dark", js)
        for bad in ("document.cookie", "localStorage", "sessionStorage", "document.write", "eval("):
            self.assertNotIn(bad, js)
        srcs = re.findall(r"https?://[^\"'\s)]+", js)
        self.assertEqual([s for s in srcs if not s.startswith(SITE)], [], "no third-party URLs")
        self.assertLess(len(js), 8000)

    def test_embed_page(self):
        h = rd("embed/index.html")
        self.assertIn('fetch("/daily.json")', h)
        self.assertIn('content="noindex,follow"', h)
        self.assertNotIn("cloudflareinsights", h)
        self.assertIn("prefers-color-scheme:dark", h)
        self.assertIn("theme", h)
        self.assertIn("maxim-of-the-day/", h)  # fallback link without JS

    def test_anywhere_page_and_footer_links(self):
        h = rd("anywhere/index.html")
        for s in ("widget.js", "/embed/", "/feed.xml", "/daily.json", "&lt;script"):
            self.assertIn(s, h)
        self.assertIn("https://42maxims.com/anywhere/", rd("sitemap.xml"))
        for p in ("index.html", "about/index.html", "maxims/mastery/index.html", "voices/seneca/index.html"):
            self.assertIn('anywhere/">Use 42 Maxims anywhere</a>', rd(p), p)
            self.assertIn('feed.xml">RSS</a>', rd(p), p)

    def test_footer_links_the_x_profile_in_every_language(self):
        link = '<a href="https://x.com/42maxims" rel="me">X (@42maxims)</a>'
        pages = ["index.html", "about/index.html", "maxims/mastery/index.html", "404.html"]
        pages += [f"{l}/{p}" for l in ("es", "fr", "de", "pt", "ru", "zh", "ja", "hi", "ar") for p in ("index.html", "maxims/mastery/index.html")]
        for p in pages:
            foot = re.search(r"<footer>(.*?)</footer>", rd(p), re.S).group(1)
            self.assertEqual(foot.count(link), 1, p)
            self.assertLess(foot.index('feed.xml">RSS</a>'), foot.index(link), p)


NODE = subprocess.run(["node", "--version"], capture_output=True).returncode == 0 if os.environ.get("PATH") else False


@unittest.skipUnless(NODE, "node not installed")
class WidgetRuntimeTests(unittest.TestCase):
    """Runs the shared picker in node: schedule first, rotation rule as fallback."""
    def test_picker(self):
        js = rd("widget.js")
        shared = js[js.index("(function(){\nfunction utcToday"):js.index("window.Maxims42Daily={utcToday:utcToday,pick:pick,render:render};})();") + len("window.Maxims42Daily={utcToday:utcToday,pick:pick,render:render};})();")]
        script = ("global.window={};" + shared + "var d=" + json.dumps(DAILY) + ";"
                  "var out=[];for (const day of ['2026-12-15','2027-06-01','2035-01-01']) out.push(window.Maxims42Daily.pick(d,day).slug);"
                  "console.log(JSON.stringify(out));")
        r = subprocess.run(["node", "-e", script], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        got = json.loads(r.stdout)
        n = len(build.MOTD)
        for day, slug in zip([D(2026, 12, 15), D(2027, 6, 1), D(2035, 1, 1)], got):
            self.assertEqual(slug, build.MOTD[build.motd_index(day, n)]["slug"])


if __name__ == "__main__":
    unittest.main()
