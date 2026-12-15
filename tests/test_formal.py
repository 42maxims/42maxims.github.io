"""The Lean 4 formalization (lean/, SPEC §5.6): the theorem list, the /formal/ page and the "Formalized in Lean" links.

Lean itself is checked by the `lean` workflow (lake build, no sorry, axioms audit, comparison with scoring.py).
These tests are stdlib-only and check that the site and the theorem list stay in step with the Lean sources."""
import html, json, os, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from scoring import evidence  # noqa: E402

LEAN = os.path.join(ROOT, "lean")
with open(os.path.join(LEAN, "theorems.json"), encoding="utf-8") as _f:
    F = json.load(_f)
with open(os.path.join(ROOT, "data", "maxims.json"), encoding="utf-8") as _f:
    D = json.load(_f)
SLUGS = {c["slug"] for c in D["concepts"]}
MODELLED = {s for t in F["theorems"] for s in t["maxims"]}
BLOB = "https://github.com/42maxims/42maxims.github.io/blob/master/"


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


def lean_sources():
    for base, dirs, files in os.walk(LEAN):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for f in files:
            if f.endswith(".lean"):
                yield os.path.join(base, f)


def strip_comments(src):
    src = re.sub(r"/-.*?-/", "", src, flags=re.S)
    return re.sub(r"--[^\n]*", "", src)


def line_of(t):
    for n, line in enumerate(read(t["file"]).splitlines(), 1):
        if re.match(rf"theorem {re.escape(t['name'])}\b", line):
            return n
    return None


class TheoremList(unittest.TestCase):
    def test_every_listed_theorem_exists_in_its_file(self):
        self.assertGreaterEqual(len(F["theorems"]), 30)
        names = [t["name"] for t in F["theorems"]]
        self.assertEqual(len(names), len(set(names)), "duplicate theorem names")
        for t in F["theorems"]:
            self.assertTrue(t["file"].startswith("lean/Maxims/") and t["file"].endswith(".lean"), t)
            self.assertIsNotNone(line_of(t), f"{t['name']} not in {t['file']}")

    def test_fields_are_valid(self):
        for t in F["theorems"]:
            self.assertIn(t["kind"], F["kinds"], t["name"])
            self.assertIn(t["group"], ("ranking", "deontic"), t["name"])
            self.assertTrue(t["statement"].strip(), t["name"])
            for a in t["assumptions"]:
                self.assertIn(a, F["assumptions"], t["name"])
            for s in t["maxims"]:
                self.assertIn(s, SLUGS, f"{t['name']}: unknown maxim {s}")
            if t["group"] == "deontic":
                self.assertTrue(t["maxims"], t["name"])
            if t["kind"] == "derivation":
                self.assertTrue(t["assumptions"], f"{t['name']}: a derivation from the golden rule must list its bridging assumptions")

    def test_all_kinds_of_result_are_present(self):
        kinds = {t["kind"] for t in F["theorems"]}
        self.assertTrue({"property", "counterexample", "derivation", "limit", "conflict", "consistency"} <= kinds)

    def test_audit_file_covers_every_theorem(self):
        audit = read("lean", "Audit.lean")
        for t in F["theorems"]:
            self.assertRegex(audit, rf"#print axioms [\w.]+\.{re.escape(t['name'])}\n", t["name"])

    def test_no_sorry_admit_or_axiom_in_lean_sources(self):
        files = list(lean_sources())
        self.assertTrue(files)
        for f in files:
            with open(f, encoding="utf-8") as fh:
                code = strip_comments(fh.read())
            self.assertNotRegex(code, r"\bsorry\b", f)
            self.assertNotRegex(code, r"\badmit\b", f)
            self.assertNotRegex(code, r"(?m)^\s*(?:private\s+|noncomputable\s+)*axiom\b", f)

    def test_toolchain_is_a_pinned_stable_release_matching_mathlib(self):
        tc = read("lean", "lean-toolchain").strip()
        m = re.fullmatch(r"leanprover/lean4:(v\d+\.\d+\.\d+)", tc)
        self.assertTrue(m, f"toolchain must be a stable release, got {tc}")
        self.assertIn(f'rev = "{m.group(1)}"', read("lean", "lakefile.toml"))


class Site(unittest.TestCase):
    page = read("formal", "index.html")

    def test_page_has_the_disclaimer(self):
        p = self.page
        self.assertIn("logical structure", p)
        self.assertIn("They do not prove that any maxim is true", p)
        self.assertIn('id="not-claimed"', p)

    def test_page_lists_every_theorem_with_a_source_link(self):
        for t in F["theorems"]:
            self.assertIn(f'href="{BLOB}{t["file"]}#L{line_of(t)}"><code>{t["name"]}</code></a>', self.page, t["name"])
            self.assertIn(html.escape(t["statement"]), self.page, t["name"])

    def test_page_has_an_anchor_per_modelled_maxim(self):
        for s in MODELLED:
            self.assertIn(f'<section id="{s}" class="formal-maxim"><h3><a href="../maxims/{s}/">', self.page, s)

    def test_modelled_maxims_link_to_their_anchor_and_others_do_not(self):
        self.assertGreaterEqual(len(MODELLED), 8)
        for s in SLUGS:
            h = read("maxims", s, "index.html")
            link = f'<a class="formal-link" href="../../formal/#{s}">Formalized in Lean</a>'
            if s in MODELLED:
                self.assertEqual(h.count(link), 1, s)
            else:
                self.assertNotIn("formal-link", h, s)

    def test_method_llms_and_sitemap_point_to_the_page(self):
        self.assertIn('<a href="../formal/">See the proofs</a>', read("method", "index.html"))
        self.assertIn("https://42maxims.com/formal/", read("llms.txt"))
        self.assertIn("https://42maxims.com/formal/", read("llms-full.txt"))
        self.assertIn("<loc>https://42maxims.com/formal/</loc>", read("sitemap.xml"))


class RealDataCounterexample(unittest.TestCase):
    """The Lean counterexample (adding_quote_can_lower_evidence) also happens on the real data."""

    def test_a_greek_quote_on_golden_rule_lowers_its_score(self):
        qs = [q for q in D["quotes"] if q["concept"] == "golden-rule"]
        trads = {q["tradition"] for q in qs}
        if "stoicism" not in trads or "greek-philosophy" in trads:
            self.skipTest("golden-rule no longer has Stoicism without Greek philosophy")
        before, _ = evidence(qs, D["traditions"])
        probe = {"ver": "verified", "rel": "partial", "conf": 0.35, "thinker": "Probe", "tradition": "greek-philosophy", "era": "axial"}
        after, _ = evidence(qs + [probe], D["traditions"])
        self.assertLess(after, before)


if __name__ == "__main__":
    unittest.main()
