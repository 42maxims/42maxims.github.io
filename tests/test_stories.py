"""Maxim stories: the optional `story` on a concept is validated (length, quotes only from the dataset, attribution) and rendered."""
import copy, html, json, os, re, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from validate import validate, STORY_MIN_WORDS, STORY_MAX_WORDS, STORY_QUOTE, norm


def load(name):
    with open(os.path.join(ROOT, "data", f"{name}.json"), encoding="utf-8") as f:
        return json.load(f)


D, V, S = load("maxims"), load("voices"), load("sources")
WITH = [c for c in D["concepts"] if c.get("story")]


class StoryData(unittest.TestCase):
    def run_on(self, mutate):
        d = copy.deepcopy(D)
        mutate(d)
        with tempfile.TemporaryDirectory() as tmp:
            os.mkdir(os.path.join(tmp, "data"))
            for name, obj in (("maxims", d), ("voices", V), ("sources", S)):
                with open(os.path.join(tmp, "data", f"{name}.json"), "w", encoding="utf-8") as f:
                    json.dump(obj, f)
            return "\n".join(validate(tmp)[0])

    def concept(self, d, slug="golden-rule"):
        return next(c for c in d["concepts"] if c["slug"] == slug)

    def test_stories_exist_and_are_in_range(self):
        self.assertTrue(WITH, "no stories yet")
        for c in WITH:
            n = len(c["story"].split())
            self.assertTrue(STORY_MIN_WORDS <= n <= STORY_MAX_WORDS, f"{c['slug']}: {n} words")
            self.assertTrue(300 <= n <= 500, f"{c['slug']}: {n} words; stories aim for 300–500")

    def test_every_quotation_is_a_dataset_quote_for_the_same_maxim(self):
        for c in WITH:
            texts = [norm(q["text"]) for q in D["quotes"] if q["concept"] == c["slug"] and q["ver"] in ("verified", "probable")]
            spans = STORY_QUOTE.findall(c["story"])
            self.assertTrue(spans, f"{c['slug']}: a story should quote its sources")
            for span in spans:
                for frag in [norm(f) for f in re.split(r"…|\.\.\.", span) if norm(f)]:
                    self.assertTrue(any(f" {frag} " in f" {t} " for t in texts), f"{c['slug']}: not in the dataset: {span}")

    def test_repo_stories_are_valid(self):
        self.assertEqual(self.run_on(lambda d: None), "")

    def test_too_short_and_too_long(self):
        def short(d): self.concept(d)["story"] = "Be kind to one another. " * 5
        self.assertIn("words; it must be", self.run_on(short))
        def long_(d): self.concept(d)["story"] = "Be kind to one another today. " * 200
        self.assertIn("words; it must be", self.run_on(long_))

    def test_invented_quote_is_rejected(self):
        def bad(d):
            c = self.concept(d)
            c["story"] = c["story"].replace("Confucius gave it", "Confucius also said, “Do good and good will come to you.” He gave it", 1)
        out = self.run_on(bad)
        self.assertIn("no verified or probable quote under this maxim contains those exact words", out)
        self.assertIn("Do good and good will come", out)

    def test_altered_quote_is_rejected(self):
        def bad(d):
            c = self.concept(d)
            self.assertIn("What you do not want done to yourself, do not do to others.", c["story"])
            c["story"] = c["story"].replace("What you do not want done to yourself, do not do to others.", "What you dislike, do not do to others.")
        self.assertIn("exact words", self.run_on(bad))

    def test_quote_from_another_maxim_is_rejected(self):
        def bad(d):
            c = self.concept(d)
            c["story"] += "\n\nAs the Dhammapada says, “hatred does not cease by hatred at any time.”"
        self.assertIn("exact words", self.run_on(bad))

    def test_unattributed_quote_is_rejected(self):
        def bad(d):
            c = self.concept(d)
            c["story"] += "\n\nOne line puts it simply: “Treat your inferiors as you would be treated by your betters.”"
        self.assertIn("does not name who said it", self.run_on(bad))

    def test_straight_quotes_and_html_are_rejected(self):
        def bad(d): self.concept(d)["story"] += ' He said "hello" <b>now</b>.'
        self.assertIn("plain text", self.run_on(bad))

    def test_unverified_quote_cannot_be_quoted(self):
        def bad(d):
            c = self.concept(d)
            for q in d["quotes"]:
                if q["concept"] == c["slug"] and q["thinker"] == "Confucius":
                    q["ver"] = "unverified"
        self.assertIn("exact words", self.run_on(bad))

    def test_story_must_be_a_string(self):
        def bad(d): self.concept(d)["story"] = ["x"]
        self.assertIn("'story' must be a non-empty string", self.run_on(bad))


class StoryPage(unittest.TestCase):
    def page(self, slug):
        with open(os.path.join(ROOT, "maxims", slug, "index.html"), encoding="utf-8") as f:
            return f.read()

    def test_story_is_rendered_on_the_maxim_page(self):
        for c in WITH:
            h = self.page(c["slug"])
            self.assertEqual(h.count('class="story"'), 1)
            self.assertIn("<h2 id=\"story-h\">The story</h2>", h)
            sec = re.findall(r'<section class="story".*?</section>', h, re.S)[0]
            paras = [html.unescape(p) for p in re.findall(r"<p>(.*?)</p>", sec, re.S)]
            self.assertEqual(paras, c["story"].split("\n\n"))

    def test_story_comes_before_related_expressions(self):
        for c in WITH:
            h = self.page(c["slug"])
            if "Related expressions" in h:
                self.assertLess(h.index('class="story"'), h.index("Related expressions"))

    def test_maxims_without_a_story_have_no_story_section(self):
        for c in D["concepts"]:
            if not c.get("story"):
                self.assertNotIn('class="story"', self.page(c["slug"]), c["slug"])


if __name__ == "__main__":
    unittest.main()
