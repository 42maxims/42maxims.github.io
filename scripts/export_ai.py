#!/usr/bin/env python3
"""Export 42 Maxims as the machine-readable data layer of the maxims-for-ai repo.

    python3 scripts/export_ai.py --out ../maxims-for-ai

The site repo is the single source of truth: data/maxims.json (maxims, quotes, traditions), data/voices.json,
data/sources.json, scoring.py (Moral Rank) and lean/theorems.json. This script reads them, applies the same
ranking and "The 42" rule as build.py, and writes into <out>:

    data/maxims.json         every maxim with scores, rank, traditions, quotes and links (one JSON document)
    data/maxims.csv          one row per maxim
    data/quotes.csv          one row per quote
    data/maxims/<slug>.md    one Markdown file per maxim
    data/export.json         manifest: source repo and commit, counts, licence
    lean/theorems.json       byte-for-byte copy of the site's lean/theorems.json

The output is deterministic (no timestamps), so re-running it at the recorded commit reproduces it exactly;
the maxims-for-ai CI checks that. It never touches specs/ or evals/ in <out>. Stdlib only.
"""
import argparse, csv, hashlib, io, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from scoring import evidence, moral_rank  # noqa: E402

SITE_URL = "https://42maxims.com"
SOURCE_REPO = "https://github.com/42maxims/42maxims.github.io"
TOP_N = 42  # same as build.py
ERA_LABEL = {"axial": "Ancient (before 200 BCE)", "classical": "Classical (200 BCE – 600 CE)",
             "medieval": "Medieval (600 – 1500)", "early-modern": "Early modern (1500 – 1800)",
             "modern": "Modern (1800 – 1950)", "contemporary": "Contemporary (1950 – today)"}
LICENCE_NOTE = {
    "public-domain": "The translation (or original text) is in the public domain.",
    "cc0": "The translation is released under CC0.",
    "cc-by": "The translation is under a Creative Commons Attribution licence; keep the translator credit.",
    "cc-by-nc": "The translation is under CC BY-NC; quoted here as a short credited extract. Reuse beyond a short quotation may need permission.",
    "free-distribution": "The translator allows free distribution; copyright stays with the translator.",
    "copyright-short-quotation": "Copyrighted translation or text, quoted as a short credited extract.",
    "project-ai-assisted": "AI-assisted translation made for 42 Maxims, CC BY-SA 4.0.",
    "unstated": "No licence is stated in the source data (original-language text, or a published translation). Treat it as a short quotation and keep the credit.",
}


def load(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return json.load(f)


def licence_of(q):
    """Classify a quote's licence from its free-text translation note. The raw note is always kept as well."""
    t = (q.get("translation") or "").lower()
    if "ai-assisted" in t:
        return "project-ai-assisted"
    if "cc0" in t:
        return "cc0"
    if "cc by-nc" in t:
        return "cc-by-nc"
    if re.search(r"cc by\b(?!-)", t):
        return "cc-by"
    if "public domain" in t or "public-domain" in t or t.startswith("kjv"):
        return "public-domain"
    if "free distribution" in t:
        return "free-distribution"
    if "copyright" in t:
        return "copyright-short-quotation"
    return "unstated"


def quote_id(q):
    """Stable ID: a hash of maxim, voice and exact wording (independent of the quote's position in the file)."""
    h = hashlib.sha1(f'{q["concept"]}\x1f{q["voice"]}\x1f{q["text"]}'.encode("utf-8")).hexdigest()[:10]
    return f"q-{h}"


def git_commit():
    try:
        return subprocess.run(["git", "-C", ROOT, "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return "unknown"


def git_dirty():
    try:
        out = subprocess.run(["git", "-C", ROOT, "status", "--porcelain", "--", "data/maxims.json", "data/voices.json",
                              "data/sources.json", "scoring.py", "lean/theorems.json", "scripts/export_ai.py"],
                             capture_output=True, text=True, check=True).stdout
        return bool(out.strip())
    except Exception:
        return False


def build_export(commit):
    D, VOICES, SOURCES = load("data", "maxims.json"), load("data", "voices.json"), load("data", "sources.json")
    TR = D["traditions"]
    FORMAL = load("lean", "theorems.json")
    lean_by_maxim = {}
    for t in FORMAL["theorems"]:
        for s in t["maxims"]:
            lean_by_maxim.setdefault(s, []).append(t["name"])
    quotes_by = {}
    for q in D["quotes"]:
        quotes_by.setdefault(q["concept"], []).append(q)
    E, BD = {}, {}
    for c in D["concepts"]:
        E[c["slug"]], BD[c["slug"]] = evidence(quotes_by.get(c["slug"], []), TR)
    MR, _ = moral_rank(E, [])
    # Same ordering and selection as build.py (stable sort on -MR, -T, -K; ties keep data-file order).
    order = sorted(D["concepts"], key=lambda c: (-MR[c["slug"]], -BD[c["slug"]]["T"], -BD[c["slug"]]["K"]))
    qualifying = [c for c in order if BD[c["slug"]]["traditions"] >= 2 and not c.get("hold")]
    main_slugs = [c["slug"] for c in qualifying[:TOP_N]]
    emerging_slugs = [c["slug"] for c in order if c["slug"] not in main_slugs]

    def reason(c):
        if c.get("hold"):
            return "awaiting a stronger second source"
        if BD[c["slug"]]["traditions"] < 2:
            return "awaiting a second tradition"
        return f"ranked just below the top {TOP_N}"

    maxims = []
    for rank, c in enumerate(order, 1):
        s = c["slug"]
        qs = quotes_by.get(s, [])
        in42 = s in main_slugs
        trads = sorted({q["tradition"] for q in qs})
        quotes = []
        for q in qs:
            v, src = VOICES.get(q["voice"], {}), SOURCES.get(q["source_id"], {})
            lic = licence_of(q)
            item = {
                "id": quote_id(q),
                "text": q["text"],
                "thinker": q["thinker"],
                "voice": {"id": q["voice"], "name": v.get("name", q["thinker"]), "url": f"{SITE_URL}/voices/{q['voice']}/"},
                "tradition": {"id": q["tradition"], "name": TR[q["tradition"]]["name"]},
                "period": {"id": q["era"], "label": ERA_LABEL[q["era"]]},
                "work": q["work"],
                "source": {"id": q["source_id"], "title": src.get("title", ""), "url": f"{SITE_URL}/sources/{q['source_id']}/"},
                "source_url": q["source"],
                "translation": q.get("translation", ""),
                "licence": lic,
                "licence_note": LICENCE_NOTE[lic],
                "verification": q["ver"],
                "relation": q["rel"],
                "confidence": q["conf"],
            }
            if q.get("echoes"):
                item["echoes"] = q["echoes"]
            quotes.append(item)
        b = BD[s]
        maxims.append({
            "id": s,
            "maxim": c["maxim"],
            "summary": c["summary"],
            "story": c.get("story", ""),
            "moral_rank": round(MR[s], 1),
            "rank": rank,
            "in_the_42": in42,
            "list": "the-42" if in42 else "emerging",
            "list_position": (main_slugs.index(s) + 1) if in42 else (emerging_slugs.index(s) + 1),
            "emerging_reason": None if in42 else reason(c),
            "on_hold": bool(c.get("hold")),
            "score": {"Q": round(b["Q"], 6), "K": round(b["K"], 6), "T": round(b["T"], 6), "R": b["R"],
                      "E": round(b["E"], 6), "traditions": b["traditions"]},
            "traditions": [{"id": t, "name": TR[t]["name"], "derives_from": TR[t].get("derives_from", [])} for t in trads],
            "quote_count": len(qs),
            "verified_quote_count": sum(1 for q in qs if q["ver"] == "verified"),
            "lean_modelled": s in lean_by_maxim,
            "lean_theorems": lean_by_maxim.get(s, []),
            "links": {"page": f"{SITE_URL}/maxims/{s}/",
                      "formal": f"{SITE_URL}/formal/" if s in lean_by_maxim else None,
                      "spec": f"specs/{s}.md",
                      "further_reading": c.get("links", [])},
            "books": c.get("books", []),
            "quotes": quotes,
        })
    doc = {
        "about": "42 Maxims: rules for life that many traditions rediscover, each with exact sourced quotes, ranked by Moral Rank "
                 "(how widely and independently traditions arrived at the idea: convergence, not truth or moral worth). "
                 "Generated from the site repo by scripts/export_ai.py; do not edit by hand.",
        "licence": "CC BY-SA 4.0 for the project's own writing and data (maxims, summaries, stories, scores). Quotes remain the property "
                   "of their authors and translators; see each quote's translation, licence and licence_note.",
        "source_repo": SOURCE_REPO,
        "source_commit": commit,
        "ranking": {"method": f"{SITE_URL}/method/",
                    "the_42_rule": "The 42 highest-ranked maxims shared by at least 2 traditions and not on hold; ties broken by T, then K, then data-file order.",
                    "formal": f"{SITE_URL}/formal/"},
        "traditions": {k: {"name": v["name"], "derives_from": v.get("derives_from", [])} for k, v in sorted(TR.items())},
        "maxims": maxims,
    }
    return doc


def dump_json(obj):
    return json.dumps(obj, ensure_ascii=False, indent=1) + "\n"


def to_csv(rows, fields):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow(r)
    return buf.getvalue()


def maxim_md(m):
    pos = (f"#{m['list_position']} in The 42" if m["in_the_42"]
           else f"Emerging #{m['list_position']}: {m['emerging_reason']}")
    L = [f"# {m['maxim']}", "",
         f"- **ID:** `{m['id']}`",
         f"- **Moral Rank:** {m['moral_rank']} (overall rank {m['rank']}; {pos})",
         f"- **Traditions ({m['score']['traditions']}):** " + ", ".join(t["name"] for t in m["traditions"]),
         f"- **Quotes:** {m['quote_count']} ({m['verified_quote_count']} verified)",
         f"- **Page:** {m['links']['page']}",
         f"- **AI spec:** [specs/{m['id']}.md](../../specs/{m['id']}.md)"]
    if m["lean_modelled"]:
        L.append("- **Lean theorems:** " + ", ".join(f"`{t}`" for t in m["lean_theorems"]) + f" ({m['links']['formal']})")
    L += ["", "## Summary", "", m["summary"], ""]
    if m["story"]:
        L += ["## Story", "", m["story"], ""]
    L += ["## Quotes", ""]
    for q in m["quotes"]:
        L += [f"> {q['text']}", ">", f"> — {q['thinker']}, {q['work']} · {q['tradition']['name']} · {q['period']['label']}", ""]
        meta = [f"verification: **{q['verification']}**", f"relation: {q['relation']}", f"licence: {q['licence']}"]
        if q["translation"]:
            meta.append(f"translation: {q['translation']}")
        if q["source_url"]:
            meta.append(f"[source]({q['source_url']})")
        L += ["- " + " · ".join(meta) + f" · id `{q['id']}`", ""]
    L += ["---", f"Generated from [42maxims/42maxims.github.io]({SOURCE_REPO}) by `scripts/export_ai.py`; do not edit by hand. "
          "Project text CC BY-SA 4.0; quotes remain the property of their authors and translators."]
    return "\n".join(L).rstrip() + "\n"


def render_files(doc):
    files = {"data/maxims.json": dump_json(doc)}
    mfields = ["id", "maxim", "summary", "moral_rank", "rank", "in_the_42", "list", "list_position", "emerging_reason",
               "traditions", "tradition_count", "quote_count", "verified_quote_count", "Q", "K", "T", "R", "E",
               "lean_modelled", "page_url", "story"]
    files["data/maxims.csv"] = to_csv([{
        "id": m["id"], "maxim": m["maxim"], "summary": m["summary"], "moral_rank": m["moral_rank"], "rank": m["rank"],
        "in_the_42": str(m["in_the_42"]).lower(), "list": m["list"], "list_position": m["list_position"],
        "emerging_reason": m["emerging_reason"] or "", "traditions": ";".join(t["id"] for t in m["traditions"]),
        "tradition_count": m["score"]["traditions"], "quote_count": m["quote_count"], "verified_quote_count": m["verified_quote_count"],
        "Q": m["score"]["Q"], "K": m["score"]["K"], "T": m["score"]["T"], "R": m["score"]["R"], "E": m["score"]["E"],
        "lean_modelled": str(m["lean_modelled"]).lower(), "page_url": m["links"]["page"], "story": m["story"]} for m in doc["maxims"]], mfields)
    qfields = ["quote_id", "maxim_id", "text", "thinker", "voice_id", "tradition_id", "tradition", "period", "work", "source_id",
               "source_title", "source_url", "translation", "licence", "verification", "relation", "confidence", "echoes"]
    files["data/quotes.csv"] = to_csv([{
        "quote_id": q["id"], "maxim_id": m["id"], "text": q["text"], "thinker": q["thinker"], "voice_id": q["voice"]["id"],
        "tradition_id": q["tradition"]["id"], "tradition": q["tradition"]["name"], "period": q["period"]["id"], "work": q["work"],
        "source_id": q["source"]["id"], "source_title": q["source"]["title"], "source_url": q["source_url"],
        "translation": q["translation"], "licence": q["licence"], "verification": q["verification"], "relation": q["relation"],
        "confidence": q["confidence"], "echoes": q.get("echoes", "")} for m in doc["maxims"] for q in m["quotes"]], qfields)
    for m in doc["maxims"]:
        files[f"data/maxims/{m['id']}.md"] = maxim_md(m)
    files["data/export.json"] = dump_json({
        "generator": "scripts/export_ai.py", "source_repo": doc["source_repo"], "source_commit": doc["source_commit"],
        "counts": {"maxims": len(doc["maxims"]), "the_42": sum(m["in_the_42"] for m in doc["maxims"]),
                   "quotes": sum(m["quote_count"] for m in doc["maxims"]), "traditions": len(doc["traditions"]),
                   "lean_modelled_maxims": sum(m["lean_modelled"] for m in doc["maxims"])},
        "regenerate": "In a checkout of 42maxims/42maxims.github.io: python3 scripts/export_ai.py --out <path to maxims-for-ai>"})
    return files


def write_all(out, files, formal_bytes):
    mddir = os.path.join(out, "data", "maxims")
    if os.path.isdir(mddir):  # drop Markdown for maxims renamed or removed on the site
        keep = {os.path.basename(p) for p in files if p.startswith("data/maxims/")}
        for f in os.listdir(mddir):
            if f.endswith(".md") and f not in keep:
                os.remove(os.path.join(mddir, f))
    for rel, txt in files.items():
        p = os.path.join(out, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(txt)
    os.makedirs(os.path.join(out, "lean"), exist_ok=True)
    with open(os.path.join(out, "lean", "theorems.json"), "wb") as f:
        f.write(formal_bytes)
    return len(files) + 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="Export 42 Maxims data for the maxims-for-ai repo.")
    ap.add_argument("--out", required=True, help="path to a maxims-for-ai checkout (or any directory)")
    ap.add_argument("--commit", help="site commit to record (default: git rev-parse HEAD)")
    ap.add_argument("--allow-dirty", action="store_true", help="export even if source files have uncommitted changes")
    a = ap.parse_args(argv)
    if not a.allow_dirty and git_dirty():
        sys.exit("Source files have uncommitted changes; commit them first so the recorded commit is true (or pass --allow-dirty).")
    doc = build_export(a.commit or git_commit())
    with open(os.path.join(ROOT, "lean", "theorems.json"), "rb") as f:
        formal_bytes = f.read()
    n = write_all(a.out, render_files(doc), formal_bytes)
    print(f"wrote {n} files to {a.out}: {len(doc['maxims'])} maxims, {sum(m['quote_count'] for m in doc['maxims'])} quotes")


if __name__ == "__main__":
    main()
