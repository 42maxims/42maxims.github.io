"""Installable app: manifest, icons, service worker and page metadata in every language."""
import glob, json, os, re, struct, sys, unittest
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from i18n import ALL_LANGS, HREFLANG  # noqa: E402


def local(path):
    return os.path.join(ROOT, path.lstrip("/"))


class Head(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.links, self.meta, self.lang = [], [], None
        self.feed(text.split("</head>", 1)[0])

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang")
        elif tag == "link":
            self.links.append(a)
        elif tag == "meta":
            self.meta.append(a)


def png_size(path):
    with open(local(path), "rb") as f:
        data = f.read(26)
    assert data[:8] == b"\x89PNG\r\n\x1a\n", path
    return struct.unpack(">II", data[16:24])


class PWATests(unittest.TestCase):
    def test_manifest(self):
        self.assertTrue(os.path.isfile(local("manifest.webmanifest")))
        with open(local("manifest.webmanifest"), encoding="utf-8") as f:
            m = json.load(f)
        expected = {"id": "/", "name": "42 Maxims", "short_name": "42 Maxims",
                    "start_url": "/", "scope": "/", "display": "standalone"}
        for key, value in expected.items():
            self.assertEqual(m.get(key), value, key)
        self.assertTrue(m.get("description"))
        with open(local("style.css"), encoding="utf-8") as f:
            css = f.read()
        for key in ("background_color", "theme_color"):
            self.assertRegex(m[key], r"^#[0-9a-fA-F]{6}$")
            self.assertIn(m[key], css)
        icons = {(i["sizes"], i["purpose"]): i for i in m["icons"]}
        for size, purpose in (("192x192", "any"), ("512x512", "any"), ("512x512", "maskable")):
            icon = icons[(size, purpose)]
            self.assertEqual(icon["type"], "image/png")
            self.assertEqual(png_size(icon["src"]), tuple(map(int, size.split("x"))))

    def test_icons(self):
        for path, size in (("/apple-touch-icon.png", 180), ("/icons/favicon-16.png", 16),
                           ("/icons/favicon-32.png", 32), ("/icons/icon-192.png", 192),
                           ("/icons/icon-512.png", 512), ("/icons/icon-maskable-512.png", 512)):
            self.assertEqual(png_size(path), (size, size), path)
            with open(local(path), "rb") as a, open(local("tools/icons/" + path.lstrip("/")), "rb") as b:
                self.assertEqual(a.read(), b.read(), path)
        with open(local("favicon.ico"), "rb") as f:
            self.assertEqual(f.read(4), b"\x00\x00\x01\x00")

    def test_every_page_links_app(self):
        langs = set()
        for filename in glob.glob(local("**/*.html"), recursive=True):
            rel = os.path.relpath(filename, ROOT)
            if rel == os.path.join("embed", "index.html") or rel.startswith(".git" + os.sep):
                continue
            with open(filename, encoding="utf-8") as f:
                text = f.read()
            head = Head(text)
            langs.add(head.lang)
            links = [(a.get("rel"), a.get("href")) for a in head.links]
            for link in (("manifest", "/manifest.webmanifest"), ("apple-touch-icon", "/apple-touch-icon.png"),
                         ("icon", "/favicon.ico"), ("icon", "/icons/favicon-32.png"), ("icon", "/icons/favicon-16.png")):
                if link not in links:
                    self.fail(f"{rel}: missing {link}")
            for scheme, color in (("light", "#fbf7ef"), ("dark", "#1f1a16")):
                self.assertIn({"name": "theme-color", "content": color, "media": f"(prefers-color-scheme: {scheme})"},
                              head.meta, rel)
            for name, content in (("apple-mobile-web-app-capable", "yes"), ("apple-mobile-web-app-title", "42 Maxims")):
                self.assertIn({"name": name, "content": content}, head.meta, rel)
            self.assertIn("serviceWorker", text, rel)
            self.assertIn("'/sw.js'", text, rel)
        self.assertEqual(langs, {HREFLANG[l] for l in ALL_LANGS})

    def test_service_worker(self):
        with open(local("sw.js"), encoding="utf-8") as f:
            sw = f.read()
        self.assertRegex(sw, r'const VERSION = "[0-9a-f]{12}";')
        self.assertIn('addEventListener("fetch"', sw)
        self.assertNotIn("__VERSION__", sw)
        self.assertNotRegex(sw, r"https?://")
        paths = json.loads(re.search(r"const PRECACHE = (\[.*?\]);", sw).group(1))
        for path in paths:
            self.assertTrue(os.path.isfile(local(path + "index.html" if path.endswith("/") else path)), path)


if __name__ == "__main__":
    unittest.main()
