"""The Emerging list continues the overall rank after The 42 (#43, #44, ...) on every home page.
Run after python3 build.py."""
import json, os, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from scoring import evidence, moral_rank  # noqa: E402
ROW = re.compile(r'<td class="n">(\d+)</td><td class="m"><a href="[^"]*?maxims/([^/"]+)/"')


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def home_pages():
    """index.html plus every translated home page /<lang>/index.html that exists."""
    pages = ["index.html"]
    for name in sorted(os.listdir(ROOT)):
        rel = os.path.join(name, "index.html")
        if os.path.isdir(os.path.join(ROOT, name)) and os.path.exists(os.path.join(ROOT, rel)) \
                and re.search(r'<html[^>]* lang="(?!en)', read(rel)) and 'class="n"' in read(rel):
            pages.append(rel)
    return pages


class EmergingNumbering(unittest.TestCase):
    def setUp(self):
        D = json.load(open(os.path.join(ROOT, "data/maxims.json"), encoding="utf-8"))
        TR = D["traditions"]
        quotes_by = {}
        for q in D["quotes"]:
            quotes_by.setdefault(q["concept"], []).append(q)
        E, BD = {}, {}
        for c in D["concepts"]:
            E[c["slug"]], BD[c["slug"]] = evidence(quotes_by.get(c["slug"], []), TR)
        MR, _ = moral_rank(E, [])
        # Same order as build.py: (-Moral Rank, -T, -K), ties keep file order (stable sort). Unrounded scores.
        order = sorted(D["concepts"], key=lambda c: (-MR[c["slug"]], -BD[c["slug"]]["T"], -BD[c["slug"]]["K"]))
        self.overall = {c["slug"]: i for i, c in enumerate(order, 1)}

    def test_translated_home_pages_found(self):
        self.assertGreaterEqual(len(home_pages()), 2, home_pages())

    def test_emerging_continues_after_the_42(self):
        for page in home_pages():
            with self.subTest(page=page):
                tables = re.findall(r"<table>.*?</table>", read(page), re.S)
                self.assertEqual(len(tables), 2, "home page: The 42 table, then the Emerging table")
                main = ROW.findall(tables[0])
                emerging = ROW.findall(tables[1])
                self.assertTrue(emerging)
                self.assertEqual([int(n) for n, _ in main], list(range(1, len(main) + 1)))
                want = list(range(len(main) + 1, len(main) + 1 + len(emerging)))
                self.assertEqual([int(n) for n, _ in emerging], want,
                                 "Emerging must continue the numbering after The 42, not restart")
                self.assertEqual(int(emerging[0][0]), 43)

    def test_numbers_match_overall_rank(self):
        for page in home_pages():
            with self.subTest(page=page):
                for n, slug in ROW.findall(read(page)):
                    self.assertEqual(int(n), self.overall[slug], f"{page}: {slug}")


if __name__ == "__main__":
    unittest.main()
