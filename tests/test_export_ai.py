"""scripts/export_ai.py: the data export for the maxims-for-ai repo (SPEC 3.4). Run after python3 build.py."""
import csv, json, os, re, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import export_ai  # noqa: E402

AI_REPO = "https://github.com/42maxims/maxims-for-ai"


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


class Export(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = cls.tmp.name
        subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "export_ai.py"), "--out", cls.out,
                        "--commit", "0" * 40, "--allow-dirty"], check=True, capture_output=True)
        with open(os.path.join(cls.out, "data", "maxims.json"), encoding="utf-8") as f:
            cls.doc = json.load(f)
        cls.D = json.loads(read("data", "maxims.json"))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_every_maxim_and_quote_is_exported(self):
        self.assertEqual(sorted(m["id"] for m in self.doc["maxims"]), sorted(c["slug"] for c in self.D["concepts"]))
        self.assertEqual(len(self.doc["maxims"]), len(self.D["concepts"]))
        self.assertEqual(sum(m["quote_count"] for m in self.doc["maxims"]), len(self.D["quotes"]))
        ids = [q["id"] for m in self.doc["maxims"] for q in m["quotes"]]
        self.assertEqual(len(ids), len(set(ids)), "quote ids must be unique")

    def test_scores_match_the_site(self):
        scores = json.loads(read("data", "generated", "scores.json"))
        for m in self.doc["maxims"]:
            self.assertEqual(m["moral_rank"], scores[m["id"]]["moral_rank"], m["id"])
        self.assertEqual([m["rank"] for m in self.doc["maxims"]], list(range(1, len(self.doc["maxims"]) + 1)))

    def test_the_42_matches_llms_txt(self):
        txt = read("llms.txt")
        block = txt.split("## The 42\n", 1)[1].split("\n## ", 1)[0]
        site42 = re.findall(r"/maxims/([a-z0-9-]+)/", block)
        ours = [m["id"] for m in sorted((m for m in self.doc["maxims"] if m["in_the_42"]), key=lambda m: m["list_position"])]
        self.assertEqual(ours, site42)

    def test_quote_fields_and_licences(self):
        for m in self.doc["maxims"]:
            for q in m["quotes"]:
                for k in ("text", "thinker", "work", "source_url", "translation", "licence", "licence_note", "verification"):
                    self.assertIn(k, q)
                self.assertIn(q["licence"], export_ai.LICENCE_NOTE)
        self.assertEqual(export_ai.licence_of({"translation": "Sefaria / Mishnah Yomit by Dr. Joshua Kulp (CC BY)"}), "cc-by")
        self.assertEqual(export_ai.licence_of({"translation": "William Davidson Edition English translation, CC BY-NC (via Sefaria)"}), "cc-by-nc")
        self.assertEqual(export_ai.licence_of({"translation": "King James Version (public domain)"}), "public-domain")
        self.assertEqual(export_ai.licence_of({}), "unstated")

    def test_csv_markdown_and_lean_copy(self):
        with open(os.path.join(self.out, "data", "maxims.csv"), encoding="utf-8") as f:
            self.assertEqual(len(list(csv.DictReader(f))), len(self.D["concepts"]))
        with open(os.path.join(self.out, "data", "quotes.csv"), encoding="utf-8") as f:
            self.assertEqual(len(list(csv.DictReader(f))), len(self.D["quotes"]))
        for c in self.D["concepts"]:
            self.assertTrue(os.path.exists(os.path.join(self.out, "data", "maxims", c["slug"] + ".md")), c["slug"])
        with open(os.path.join(self.out, "lean", "theorems.json"), "rb") as f, open(os.path.join(ROOT, "lean", "theorems.json"), "rb") as g:
            self.assertEqual(f.read(), g.read())

    def test_deterministic(self):
        with tempfile.TemporaryDirectory() as t2:
            subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "export_ai.py"), "--out", t2, "--commit", "0" * 40,
                            "--allow-dirty"], check=True, capture_output=True)
            for rel in ("data/maxims.json", "data/maxims.csv", "data/quotes.csv", "data/export.json"):
                with open(os.path.join(self.out, rel), encoding="utf-8") as a, open(os.path.join(t2, rel), encoding="utf-8") as b:
                    self.assertEqual(a.read(), b.read(), rel)


class SiteLinks(unittest.TestCase):
    def test_footer_method_and_llms_link_the_ai_repo(self):
        self.assertIn(f'<a href="{AI_REPO}">For AI builders</a>', read("index.html"))
        self.assertIn(f'<a href="{AI_REPO}">For AI builders</a>', read("maxims", "golden-rule", "index.html"))
        self.assertIn(AI_REPO, read("method", "index.html"))
        self.assertIn(f"[For AI builders]({AI_REPO})", read("llms.txt"))


if __name__ == "__main__":
    unittest.main()
