#!/usr/bin/env python3
"""Writes the self-hosted font subsets for Japanese, Hindi and Arabic pages (SPEC §3.5) into fonts/.

Hand-run, never by the build: python3 scripts/subset_fonts.py [--cache DIR]
Needs fontTools with brotli (pip install fonttools brotli) and network access the first time; build.py stays stdlib-only and
emits an @font-face rule only for the files that exist. Run it again whenever data/i18n/<lang>.json or ui.json changes for
ja, hi or ar, then rebuild (the stylesheet URL carries a content hash, so browsers pick up the new file).

Each font is subset to the characters that language's pages use: its data/i18n/<lang>.json, its ui.json column and the language
menu, plus printable ASCII, common punctuation and the core letters of its script (so a small wording change still renders),
keeping the OpenType layout features each script needs (all of them for Arabic joining and Devanagari conjuncts). Regular weight only: bold is synthesised.
Source fonts (SIL Open Font License 1.1) come from the official Noto repositories on GitHub; their licence texts are copied to
fonts/OFL.txt."""
import argparse, hashlib, json, os, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from i18n import FONTS, ENDONYM  # noqa: E402  (font family and file names live in i18n.py)

NOTO = "https://github.com/notofonts/notofonts.github.io/raw/main/fonts/"
SOURCES = {
    "ar": {"font": NOTO + "NotoNaskhArabic/hinted/ttf/NotoNaskhArabic-Regular.ttf",
           "licence": "https://github.com/notofonts/arabic/raw/main/OFL.txt", "name": "Noto Naskh Arabic"},
    "hi": {"font": NOTO + "NotoSerifDevanagari/hinted/ttf/NotoSerifDevanagari-Regular.ttf",
           "licence": "https://github.com/notofonts/devanagari/raw/main/OFL.txt", "name": "Noto Serif Devanagari"},
    "ja": {"font": "https://github.com/notofonts/noto-cjk/raw/main/Serif/SubsetOTF/JP/NotoSerifJP-Regular.otf",
           "licence": "https://github.com/notofonts/noto-cjk/raw/main/Serif/LICENSE", "name": "Noto Serif JP"},
}
COMMON = set(range(0x20, 0x7F)) | {ord(c) for c in " «»“”‘’–—…·•→←▾©"} | {0x200C, 0x200D, 0x200E, 0x200F}
SCRIPT = {
    # Arabic letters, harakat, tatweel, Arabic-Indic digits and punctuation (، ؛ ؟), superscript alef
    "ar": set(range(0x0621, 0x063B)) | set(range(0x0640, 0x0653)) | set(range(0x0660, 0x066E)) | {0x060C, 0x061B, 0x061F, 0x0670},
    # the whole Devanagari block plus the dotted circle shown for a stray vowel sign
    "hi": set(range(0x0900, 0x0980)) | {0x25CC},
    # CJK punctuation, hiragana, katakana, fullwidth forms (kanji: only those the data uses)
    "ja": set(range(0x3000, 0x3040)) | set(range(0x3040, 0x30A0)) | set(range(0x30A0, 0x3100)) | set(range(0xFF01, 0xFF5F)),
}


def strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for v in x.values():
            yield from strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from strings(v)


def used_chars(lang):
    base = os.path.join(ROOT, "data", "i18n")
    text = [ENDONYM[lang]]
    p = os.path.join(base, f"{lang}.json")
    if os.path.exists(p):
        text += strings(json.load(open(p, encoding="utf-8")))
    else:
        print(f"  note: data/i18n/{lang}.json not found; subsetting to the common and script sets only")
    ui = json.load(open(os.path.join(base, "ui.json"), encoding="utf-8"))["strings"]
    text += [v.get(lang, "") for v in ui.values()]
    bible = json.load(open(os.path.join(base, "bible.json"), encoding="utf-8"))["verses"]
    text += [x.get(lang, {}).get(f, "") for x in bible.values() for f in ("text", "ref", "version")]
    return {ord(c) for t in text for c in t}


def fetch(url, cache):
    os.makedirs(cache, exist_ok=True)
    path = os.path.join(cache, hashlib.sha256(url.encode()).hexdigest()[:16] + "-" + url.rsplit("/", 1)[1])
    if not os.path.exists(path):
        print("  downloading", url)
        req = urllib.request.Request(url, headers={"User-Agent": "42maxims-subset-fonts/1.0"})
        data = urllib.request.urlopen(req, timeout=120).read()
        with open(path + ".part", "wb") as f:
            f.write(data)
        os.replace(path + ".part", path)
    return path


# OpenType layout features kept. Arabic and Devanagari need all of them (joining forms, conjuncts, mark positioning); Japanese
# keeps only horizontal-text basics, since vertical, ruby and width-variant features pull in hundreds of extra glyphs.
FEATURES = {"ar": ["*"], "hi": ["*"], "ja": ["ccmp", "locl", "kern", "liga"]}


def subset(src, dst, codepoints, features):
    from fontTools import subset as fts
    from fontTools.ttLib import TTFont
    opts = fts.Options()
    opts.layout_features = features
    opts.flavor = "woff2"
    opts.hinting = False              # smaller; modern renderers ignore most hinting anyway
    opts.desubroutinize = True        # compresses better for CFF fonts
    opts.name_IDs = [0, 1, 2, 3, 4, 5, 6, 13, 14]  # keep copyright, names, version, licence and licence URL
    opts.notdef_outline = True
    font = TTFont(src)
    have = set(font.getBestCmap())
    s = fts.Subsetter(opts)
    s.populate(unicodes=sorted(codepoints & have))
    s.subset(font)
    tmp = dst + ".part"
    font.flavor = "woff2"
    font.save(tmp)
    os.replace(tmp, dst)
    return len(codepoints & have), len(codepoints - have)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cache", default=os.path.join(os.path.expanduser("~"), ".cache", "42maxims-fonts"),
                    help="where downloaded source fonts are kept (outside the repo)")
    args = ap.parse_args()
    out = os.path.join(ROOT, "fonts")
    os.makedirs(out, exist_ok=True)
    licences = []
    for lang, (family, fname) in FONTS.items():
        src = SOURCES[lang]
        print(f"{lang}: {src['name']} -> fonts/{fname}")
        cps = used_chars(lang) | COMMON | SCRIPT[lang]
        kept, missing = subset(fetch(src["font"], args.cache), os.path.join(out, fname), cps, FEATURES[lang])
        print(f"  {kept} characters kept ({missing} requested characters not in the font, left to fallbacks), "
              f"{os.path.getsize(os.path.join(out, fname)) / 1024:.1f} KB")
        lic = open(fetch(src["licence"], args.cache), encoding="utf-8").read().strip()
        licences.append(f"{'=' * 72}\nfonts/{fname}: subset of {src['name']} (Regular), {src['font']}\n"
                        f"Licence: {src['licence']}\n{'=' * 72}\n\n{lic}\n")
    with open(os.path.join(out, "OFL.txt"), "w", encoding="utf-8") as f:
        f.write("Fonts in this folder are subsets made by scripts/subset_fonts.py and are licensed under the SIL Open Font License,\n"
                "Version 1.1, as stated below for each font. They are not part of the site's CC BY-SA content licence.\n\n"
                + "\n".join(licences))


if __name__ == "__main__":
    main()
