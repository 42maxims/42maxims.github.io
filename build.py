"""Builds the static site from data/maxims.json. Run: python3 build.py (no dependencies)."""
import json, os, html, math, re, datetime, hashlib, shutil, types, unicodedata, email.utils
import i18n
from urllib.parse import quote, unquote
from scoring import evidence, moral_rank, ancestors, VER, REL, W_Q, W_K, W_T, W_R

ROOT = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(ROOT, "data/maxims.json")))
VOICES = json.load(open(os.path.join(ROOT, "data/voices.json")))
SOURCES = json.load(open(os.path.join(ROOT, "data/sources.json")))
THEMES = json.load(open(os.path.join(ROOT, "data/themes.json")))  # theme slug -> {title, intro, maxims}; SPEC §10
FORMAL = json.load(open(os.path.join(ROOT, "lean/theorems.json"), encoding="utf-8"))  # Lean theorem list; SPEC §5.6, /formal/
FORMAL_MAXIMS = {s for t in FORMAL["theorems"] for s in t["maxims"]}  # maxims in the Lean deontic model get a "Formalized in Lean" link
TR = D["traditions"]
COVERED = i18n.covered(D, THEMES, VOICES, SOURCES)  # base paths with a version in every language of i18n.LANGS (SPEC §3.5)
esc = html.escape
TOP_N = 42
ERA_ORDER = ["axial", "classical", "medieval", "early-modern", "modern", "contemporary"]
VER_ORDER = ["verified", "probable", "disputed", "unverified", "misattributed"]
VER_LABEL = {"verified": "Verified", "probable": "Probable", "disputed": "Disputed",
             "unverified": "Unverified", "misattributed": "Misattributed"}
VER_TITLE = {"verified": "Checked against a primary text or reputable translation",
             "probable": "Checked against a reliable secondary source only",
             "disputed": "Credible sources disagree about this attribution",
             "unverified": "No traceable origin yet; scores zero",
             "misattributed": "Attribution known to be wrong; scores zero"}
# Display name for the data field "era": shown as a "period" with explicit dates (SPEC §5.1 buckets).
ERA_LABEL = {"axial": "Ancient (before 200 BCE)", "classical": "Classical (200 BCE – 600 CE)",
             "medieval": "Medieval (600 – 1500)", "early-modern": "Early modern (1500 – 1800)",
             "modern": "Modern (1800 – 1950)", "contemporary": "Contemporary (1950 – today)"}
VOICE_KIND = {"person": "Person", "collective": "Collective", "scripture": "Scripture", "legendary": "Traditional or legendary figure"}
SOURCE_KIND = {"book": "Book", "scripture": "Scripture", "talk": "Talk, video or podcast", "article": "Article or paper",
               "other": "Saying or principle"}
# Sources index: filter groups (plural heading, short button label, anchor id). "video" rows are YouTube references, not source entries.
TYPE_GROUPS = [("book", "Books", "Books", "books"), ("scripture", "Scripture", "Scripture", "scripture"),
               ("talk", "Talks and podcasts", "Talks", "talks"), ("article", "Articles and papers", "Articles", "articles"),
               ("other", "Sayings and principles", "Sayings", "sayings"), ("video", "YouTube videos", "Videos", "videos")]
CONFIDENCE_NOTE = {"thin": "Little is known for certain here; this background is thin and may be revised.",
                   "uncertain": "Authorship, dates or origin are uncertain or disputed; read this background with care."}

CSS = """:root{--bg:#fbf7ef;--card:#fffdf8;--fg:#2e2a25;--muted:#6f655a;--accent:#8a5a2b;--accent-soft:#c9a46a;
--line:#e7ddcc;--chip:#f1e8d8;
--ok-bg:#e3f0de;--ok-fg:#2f6b2a;--warn-bg:#f8ecc9;--warn-fg:#7d5a00;--grey-bg:#ebe7e1;--grey-fg:#5d5750;--bad-bg:#f6dcd7;--bad-fg:#9a2f22}
@media (prefers-color-scheme:dark){:root{--bg:#1f1a16;--card:#29221c;--fg:#ece3d6;--muted:#b3a693;--accent:#e0b07a;--accent-soft:#9c7444;
--line:#3d332a;--chip:#352c24;
--ok-bg:#2a3a26;--ok-fg:#a9d69c;--warn-bg:#41361c;--warn-fg:#ebc970;--grey-bg:#38322c;--grey-fg:#c4bab0;--bad-bg:#4a2823;--bad-fg:#f0a597}}
*{box-sizing:border-box}
html{font-size:18px;-webkit-text-size-adjust:100%}
body{font-family:"Iowan Old Style","Palatino Linotype",Palatino,Charter,"Bitstream Charter",Georgia,serif;
max-width:42rem;margin:0 auto;padding:2rem 1.25rem 3rem;color:var(--fg);background:var(--bg);line-height:1.65;overflow-wrap:break-word}
a{color:var(--accent);text-underline-offset:.15em}a:hover{text-decoration-thickness:2px}
h1,h2,h3{line-height:1.25;font-weight:normal}main h1,h2.big{font-size:1.6rem;margin:2.5rem 0 .5rem}main h1:first-child{margin-top:0}main h2{font-size:1.2rem;margin:2rem 0 .5rem}h2.big{margin:2.5rem 0 .5rem}
header{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:.5rem 1.5rem;
padding-bottom:1rem;margin-bottom:2rem;border-bottom:1px solid var(--line)}
.brand{font-size:1.5rem;line-height:1.25;margin:0;letter-spacing:.02em}.brand a{text-decoration:none;color:inherit}
nav{display:flex;flex-wrap:wrap;gap:.25rem 1.25rem}nav a{text-decoration:none;color:var(--muted)}nav a:hover{color:var(--accent)}
header nav a[aria-current]{color:var(--accent);text-decoration:underline;text-decoration-thickness:2px;text-underline-offset:.4em}
.lede{font-size:1.1rem}.note{color:var(--muted);font-size:.9rem}.sub{color:var(--muted);margin-top:-.25rem}
table{width:100%;border-collapse:collapse;margin:1rem 0}
th{font-weight:normal;font-variant:small-caps;letter-spacing:.05em;color:var(--muted);text-align:left;padding:.4rem .5rem;border-bottom:1px solid var(--line)}
td{padding:.75rem .5rem;border-bottom:1px solid var(--line);vertical-align:top}
td.n{color:var(--muted);width:2.5rem}td.s{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}th.s{text-align:right}
td.m a{text-decoration:none;color:var(--fg);font-size:1.05rem}td.m a:hover{color:var(--accent)}
.chips{display:flex;flex-wrap:wrap;gap:.3rem;margin-top:.35rem}
.chip{font-size:.75rem;background:var(--chip);color:var(--muted);border-radius:1rem;padding:.05rem .55rem;white-space:nowrap}
@media (max-width:37.5em){header{display:block;padding-bottom:.25rem}.brand{margin-bottom:.25rem}
header nav{flex-wrap:nowrap;gap:0;overflow-x:auto;overscroll-behavior-x:contain;scrollbar-width:none;margin-right:-1.25rem;
-webkit-mask-image:linear-gradient(to right,#000 calc(100% - 2.5rem),transparent);mask-image:linear-gradient(to right,#000 calc(100% - 2.5rem),transparent)}
header nav::-webkit-scrollbar{display:none}
header nav a{flex:none;white-space:nowrap;display:flex;align-items:center;min-height:44px;padding:0 .6rem}header nav a:first-child{padding-left:0}header nav a:last-child{padding-right:2.5rem}}
@media (max-width:30rem){html{font-size:17px}header nav{font-size:.95rem;margin-right:-1rem}header{gap:.5rem .65rem}body{padding:1.25rem 1rem 2rem}
table,tbody,tr,td{display:block}tr:first-child{display:none}tr{position:relative;padding:.75rem 0;border-bottom:1px solid var(--line)}
td{border:0;padding:0}td.n{position:absolute;left:0;top:.75rem}td.m{padding-left:2rem}td.s{text-align:left;padding-left:2rem;color:var(--muted);font-size:.9rem}
td.s::before{content:"Moral Rank "}}
.label{font-variant:small-caps;letter-spacing:.08em;color:var(--muted);font-size:.95rem;margin:0}
.maxim,main h1.maxim{font-size:2rem;line-height:1.3;margin:.25rem 0 2rem}
.seed{margin:0 0 1.5rem;padding:1.5rem 1.5rem 1.25rem;background:var(--card);border-left:4px solid var(--accent-soft);border-radius:.25rem}
.seed blockquote{margin:0;font-size:1.35rem;line-height:1.5}
.cite{margin-top:.75rem;font-size:.9rem;color:var(--muted)}.cite em{color:var(--fg)}
.summary{font-size:1.05rem}
.story{margin:2rem 0;padding:0 0 0 1.25rem;border-left:4px solid var(--accent-soft)}.story h2{margin-top:0}.story p{font-size:1.05rem;line-height:1.7;max-width:42rem}
.story-more summary{display:inline-block;cursor:pointer;margin:.25rem 0 1rem;padding:.4rem 1rem;background:var(--card);color:var(--accent);border:1px solid var(--accent-soft);border-radius:1rem;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;font-size:.9rem}
.story-more summary:hover{text-decoration:underline}.story-more summary:focus-visible{outline:2px solid var(--accent);outline-offset:2px}.story-more[open] summary{margin-bottom:1.25rem}
.quotes{list-style:none;padding:0;margin:1rem 0;max-height:36rem;overflow-y:auto;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.quotes li{padding:1.1rem .25rem;border-bottom:1px solid var(--line)}.quotes li:last-child{border-bottom:0}
.quotes blockquote{margin:0 0 .4rem}
.quotes li.fold{padding:0}.fold summary{cursor:pointer;padding:.7rem .25rem;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;font-size:.85rem;color:var(--accent)}
.fold summary:hover{text-decoration:underline}.fold summary:focus-visible{outline:2px solid var(--accent);outline-offset:-2px}
.fold .quotes{margin:0;max-height:none;overflow:visible;border-bottom:0}
.meta{font-size:.85rem;color:var(--muted);display:flex;flex-wrap:wrap;gap:.25rem .6rem;align-items:center}
.pill{display:inline-block;font-size:.72rem;line-height:1.5;padding:.05rem .6rem;border-radius:1rem;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;letter-spacing:.02em;white-space:nowrap;vertical-align:.1em}
.v-verified{background:var(--ok-bg);color:var(--ok-fg)}.v-probable{background:var(--warn-bg);color:var(--warn-fg)}
.v-unverified{background:var(--grey-bg);color:var(--grey-fg)}.v-disputed,.v-misattributed{background:var(--bad-bg);color:var(--bad-fg)}
code,.formula{font-family:ui-monospace,"SF Mono",Menlo,Consolas,monospace;font-size:.88rem}
.echoes{font-size:.85rem;color:var(--muted);font-style:italic;margin:.2rem 0 .3rem}
.formula{display:block;padding:.75rem 1rem;background:var(--card);border-radius:.25rem;overflow-x:auto;margin:1rem 0}
.terms{padding-left:1.2rem}.terms li{margin:.6rem 0}.val{font-family:ui-monospace,"SF Mono",Menlo,Consolas,monospace;font-size:.85rem;color:var(--accent);white-space:nowrap}
dl.legend dt{margin-top:.9rem}dl.legend dd{margin:.2rem 0 0 0;color:var(--muted)}
.profile{margin:0 0 1.5rem;padding:1.25rem 1.5rem;background:var(--card);border-left:4px solid var(--accent-soft);border-radius:.25rem}
.profile h1{margin:.1rem 0 .4rem}.profile p{margin:.5rem 0}.profile ul{margin:.25rem 0;padding-left:1.2rem;font-size:.85rem}
.index{list-style:none;padding:0;margin:1rem 0;border-top:1px solid var(--line)}.index li{padding:.6rem .25rem;border-bottom:1px solid var(--line)}
.index li>a{text-decoration:none;font-size:1.05rem}.index .chips{margin-top:.2rem}
.share{display:flex;flex-wrap:wrap;align-items:center;gap:.4rem .5rem;margin:1rem 0;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;font-size:.8rem;color:var(--muted)}
.share a,.share button{font:inherit;color:var(--accent);background:none;border:1px solid var(--line);border-radius:1rem;padding:.1rem .7rem;text-decoration:none;cursor:pointer}
.share a:hover,.share button:hover{border-color:var(--accent)}.share a:focus-visible,.share button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.share [hidden]{display:none}.copied{color:var(--ok-fg)}
.clip{margin:.6rem 0 .3rem;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;font-size:.85rem;color:var(--muted)}
.clip-row{display:flex;flex-wrap:wrap;align-items:center;gap:.4rem .8rem}
.clip button,.clip a{font:inherit;color:var(--accent)}.clip button{background:var(--card);border:1px solid var(--accent-soft);border-radius:1rem;padding:.2rem .9rem;cursor:pointer}
.clip button:hover,.clip a:hover{border-color:var(--accent)}.clip button:focus-visible,.clip a:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.clip [hidden]{display:none}.clip-note{font-size:.8rem;font-style:italic}
.clip-frame{position:relative;aspect-ratio:16/9;margin:.6rem 0 0;border-radius:.25rem;overflow:hidden;background:#000}.clip-frame iframe{position:absolute;inset:0;width:100%;height:100%;border:0}
.typebar{display:flex;flex-wrap:wrap;gap:.4rem;margin:1rem 0;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;font-size:.85rem}
.typebar a,.typebar button{font:inherit;color:var(--accent);background:var(--chip);border:1px solid var(--line);border-radius:1rem;padding:.25rem .8rem;text-decoration:none;cursor:pointer;line-height:1.4}
.typebar button[aria-pressed="true"]{background:var(--accent);color:var(--bg);border-color:var(--accent)}
.chip-link{color:var(--accent);text-decoration:none;border:1px solid var(--line)}.chip-link:hover{border-color:var(--accent)}
.chan-status{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;font-size:.9rem;color:var(--muted)}
.typebar a:focus-visible,.typebar button:focus-visible,.chip-link:focus-visible{outline:2px solid var(--accent);outline-offset:2px}.typebar[hidden],.type-group[hidden],.index li[hidden],.chan-status[hidden]{display:none}
.type-group{scroll-margin-top:1rem}.vmeta{margin:.3rem 0 0;font-size:.8rem;color:var(--muted)}
.entry{margin:0 0 2rem;padding:0 0 1.75rem;border-bottom:1px solid var(--line)}.entry:last-of-type{border-bottom:0}
main h2.entry-title{margin:2rem 0 .75rem;font-size:1.25rem}.entry-title a{color:var(--accent);text-decoration:none}.entry-title a:hover{text-decoration:underline}
.entry .seed{margin-bottom:.75rem}.entry-foot{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:.4rem 1rem}.entry-foot .chips{margin:0}
.more{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;font-size:.8rem;color:var(--muted);text-decoration:none}.more:hover{color:var(--accent);text-decoration:underline}
.more:focus-visible,.entry-title a:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.books{list-style:none;padding:0;margin:1rem 0;border-top:1px solid var(--line)}.books li{padding:.9rem .25rem;border-bottom:1px solid var(--line)}
.books p{margin:0}.book cite{font-style:italic;font-size:1.05rem}.book a{text-decoration:none}.book a:hover{text-decoration:underline}
.book-where{font-size:.9rem;color:var(--muted)}.books .why{margin:.3rem 0 .4rem}.books .meta a{font-family:system-ui,-apple-system,"Segoe UI",sans-serif}
.books .meta a:focus-visible{outline:2px solid var(--accent);outline-offset:2px}.deeper .label{margin-top:1.25rem}.deeper .links{font-size:.9rem}
footer{margin-top:3rem;padding-top:.75rem;border-top:1px solid var(--line);font-size:.85rem;color:var(--muted);line-height:1.4}
.footer-row{display:block}
.footer-row a,.footer-row .footer-social{white-space:nowrap}
.footer-row+.footer-row{margin-top:.25rem}
.footer-social{display:inline-flex;align-items:center;gap:.15rem;vertical-align:middle}
footer .footer-social a{display:inline-flex;align-items:center;justify-content:center;width:32px;height:28px;border-radius:4px;text-decoration:none}
footer .footer-social a:hover,footer .footer-social a:focus-visible{background:var(--chip)}
footer .footer-social a:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
.footer-social svg{display:block}
.tr-note{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;font-size:.78rem;color:var(--muted);margin:0 0 1.25rem}
.qlang{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;font-size:.72rem;color:var(--muted);margin:.15rem 0 .2rem;letter-spacing:.02em}
.pd{margin:.35rem 0 .25rem;font-size:1rem;line-height:1.6}.pd-src{font-size:.8rem;color:var(--muted)}.seed .pd{font-size:1.1rem}
html:lang(zh-Hans) body{font-family:"Iowan Old Style","Palatino Linotype",Palatino,Charter,Georgia,"Noto Serif SC","Source Han Serif SC","Source Han Serif CN","Songti SC","STSong","SimSun",serif}
header{position:relative}.brand{padding-right:7rem}.langs{position:absolute;top:0;right:0;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;font-size:.85rem;z-index:5}
.langs summary{list-style:none;cursor:pointer;display:flex;align-items:center;gap:.3rem;min-height:44px;padding:0 .2rem;color:var(--muted)}.langs summary::-webkit-details-marker{display:none}.langs summary::before{content:"";width:1em;height:1em;background:currentColor;-webkit-mask:url("data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 24 24%27 fill=%27none%27 stroke=%27black%27 stroke-width=%272%27%3E%3Ccircle cx=%2712%27 cy=%2712%27 r=%2710%27/%3E%3Cpath d=%27M2 12h20M12 2a15 15 0 0 1 0 20M12 2a15 15 0 0 0 0 20%27/%3E%3C/svg%3E") center/contain no-repeat;mask:url("data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 24 24%27 fill=%27none%27 stroke=%27black%27 stroke-width=%272%27%3E%3Ccircle cx=%2712%27 cy=%2712%27 r=%2710%27/%3E%3Cpath d=%27M2 12h20M12 2a15 15 0 0 1 0 20M12 2a15 15 0 0 0 0 20%27/%3E%3C/svg%3E") center/contain no-repeat}.langs summary::after{content:"▾";font-size:.8em}.langs summary:hover,.langs details[open] summary{color:var(--accent)}.langs summary:focus-visible,.langs a:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.langs ul{position:absolute;right:0;top:100%;margin:0;padding:.3rem 0;list-style:none;min-width:8.5rem;background:var(--bg);border:1px solid var(--line);border-radius:6px;box-shadow:0 4px 14px rgba(0,0,0,.12)}.langs li{margin:0}.langs a{display:flex;align-items:center;min-height:40px;padding:0 .9rem;color:var(--fg);text-decoration:none}.langs a:hover{color:var(--accent)}.langs a[aria-current]{color:var(--accent);font-weight:600}
.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
header nav.langs{display:block;overflow:visible;margin:0;font-size:.85rem;-webkit-mask-image:none;mask-image:none}header nav.langs a,header nav.langs a:first-child,header nav.langs a:last-child{display:flex;min-height:40px;padding:0 .9rem;white-space:nowrap;text-decoration:none}header nav.langs a[aria-current]{text-decoration:none}
html:lang(zh-Hans) .share,html:lang(zh-Hans) .story-more summary,html:lang(zh-Hans) .pill,html:lang(zh-Hans) .langs,html:lang(zh-Hans) .tr-note,html:lang(zh-Hans) .qlang,html:lang(zh-Hans) .fold summary{font-family:system-ui,-apple-system,"Segoe UI","PingFang SC","Hiragino Sans GB","Microsoft YaHei","Noto Sans SC","Source Han Sans SC",sans-serif}
html:lang(zh-Hans) .label,html:lang(zh-Hans) th{font-variant:normal;letter-spacing:.02em}
html:lang(zh-Hans) em,html:lang(zh-Hans) .echoes{font-style:normal}html:lang(zh-Hans) .story p,html:lang(zh-Hans) .summary{line-height:1.85}
.langs ul{max-height:min(28rem,calc(100vh - 4rem));overflow-y:auto;overscroll-behavior:contain}
html:lang(ja) body{font-family:"Iowan Old Style","Palatino Linotype",Palatino,Charter,Georgia,"42M Noto Serif JP","Hiragino Mincho ProN","Yu Mincho",YuMincho,"Noto Serif CJK JP","Noto Serif JP",serif}
html:lang(ja) .share,html:lang(ja) .story-more summary,html:lang(ja) .pill,html:lang(ja) .langs,html:lang(ja) .tr-note,html:lang(ja) .qlang,html:lang(ja) .fold summary{font-family:system-ui,-apple-system,"Segoe UI","Hiragino Sans","Hiragino Kaku Gothic ProN","Yu Gothic",YuGothic,Meiryo,"Noto Sans JP","Noto Sans CJK JP",sans-serif}
html:lang(ja) .label,html:lang(ja) th{font-variant:normal;letter-spacing:.02em}
html:lang(ja) em,html:lang(ja) .echoes{font-style:normal}html:lang(ja) .story p,html:lang(ja) .summary{line-height:1.85}
html:lang(hi) body{font-family:"Iowan Old Style","Palatino Linotype",Palatino,Charter,Georgia,"42M Noto Serif Devanagari","Tiro Devanagari Hindi","Kohinoor Devanagari","Noto Serif Devanagari",Mangal,"Nirmala UI",serif;line-height:1.8}
html:lang(hi) .label,html:lang(hi) th{font-variant:normal}html:lang(hi) .story p,html:lang(hi) .summary{line-height:1.9}html:lang(hi) .maxim{line-height:1.45}
html:lang(ar){font-size:19px}html:lang(ar) body{font-family:"Iowan Old Style","Palatino Linotype",Palatino,Charter,Georgia,"42M Noto Naskh Arabic",Amiri,"Geeza Pro","Traditional Arabic",Tahoma,serif;line-height:1.8}
html:lang(ar) *{letter-spacing:normal}html:lang(ar) .label,html:lang(ar) th{font-variant:normal}html:lang(ar) em,html:lang(ar) .echoes{font-style:normal}
html:lang(ar) .maxim{line-height:1.5}html:lang(ar) .story p,html:lang(ar) .summary{line-height:1.9}
[dir=rtl] [lang=en]{unicode-bidi:isolate}[dir=rtl] .formula{direction:ltr;text-align:left}[dir=rtl] .brand a{direction:ltr;unicode-bidi:isolate}[dir=rtl] td.s,[dir=rtl] td.n{unicode-bidi:isolate}
[dir=rtl] .brand{padding-right:0;padding-left:7rem}[dir=rtl] .langs{right:auto;left:0}[dir=rtl] .langs ul{right:auto;left:0}
[dir=rtl] th{text-align:right}[dir=rtl] th.s,[dir=rtl] td.s{text-align:left}
[dir=rtl] .seed,[dir=rtl] .profile{border-left:0;border-right:4px solid var(--accent-soft)}
[dir=rtl] .story{padding:0 1.25rem 0 0;border-left:0;border-right:4px solid var(--accent-soft)}
[dir=rtl] .terms,[dir=rtl] .profile ul{padding-left:0;padding-right:1.2rem}
@media (max-width:37.5em){[dir=rtl] header nav:not(.langs){margin-right:0;margin-left:-1.25rem;-webkit-mask-image:linear-gradient(to left,#000 calc(100% - 2.5rem),transparent);mask-image:linear-gradient(to left,#000 calc(100% - 2.5rem),transparent)}
[dir=rtl] header nav:not(.langs) a:first-child{padding-left:.6rem;padding-right:0}[dir=rtl] header nav:not(.langs) a:last-child{padding-right:.6rem;padding-left:2.5rem}}
@media (max-width:30rem){html:lang(ar){font-size:18px}[dir=rtl] header nav:not(.langs){margin-left:-1rem}
[dir=rtl] td.n{left:auto;right:0}[dir=rtl] td.m{padding-left:0;padding-right:2rem}[dir=rtl] td.s{text-align:right;padding-left:0;padding-right:2rem}}"""


SITE_URL = "https://42maxims.com"  # canonical origin; GitHub Pages custom domain (issue #5)
CUSTOM_DOMAIN = SITE_URL.split("//", 1)[1]  # written to CNAME so a deploy never drops the Pages custom domain
SITE_NAME = "42 Maxims"
OG_IMAGE = "og.png"  # 1200x630 social preview at site root; regenerate with tools/make_og.py
OG_ALT = "42 Maxims: a sourced, ranked collection of rules for life"
DEFAULT_DESC = "42 Maxims: the rules for life humanity keeps rediscovering, with sources."
INDEXNOW_KEY = "ce7f27596a055176ddce9e6bfd652aca"  # public IndexNow key (indexnow.org); build writes /<key>.txt, scripts/indexnow.py submits URLs
FEED_LINK = (f'<link rel="alternate" type="application/rss+xml" title="{SITE_NAME}: Maxim of the Day" '
             f'href="{SITE_URL}/feed.xml">')
SITEMAP = []  # canonical paths of indexable pages, collected as pages are written
CF_BEACON_TOKEN = "651193c60bbd4449afee65f5a13cf014"  # Cloudflare Web Analytics JS beacon token; empty = no script
BEACON_TOKEN = re.compile(r"^[0-9a-f]{32}$")
GOOGLE_SITE_VERIFICATION = "KciBKHM1FLesIdzjoS5AjOy1-xuLPMgKGVx2BBv3w9s"  # Search Console HTML-tag token; empty = no tag
YANDEX_SITE_VERIFICATION = "b8e229513ca91bd4"  # Yandex Webmaster HTML-tag token; empty = no tag
VERIFICATION_TOKEN = re.compile(r"^[A-Za-z0-9_-]+$")


def verification_tag():
    """Search Console and Yandex Webmaster verification meta tags; each is omitted when its constant is empty."""
    out = ""
    for const, name, token in (("GOOGLE_SITE_VERIFICATION", "google-site-verification", GOOGLE_SITE_VERIFICATION),
                               ("YANDEX_SITE_VERIFICATION", "yandex-verification", YANDEX_SITE_VERIFICATION)):
        if not token:
            continue
        if not VERIFICATION_TOKEN.match(token):
            raise ValueError(f"{const} must match ^[A-Za-z0-9_-]+$, got {token!r}")
        out += f'<meta name="{name}" content="{token}" />'
    return out


def analytics_snippet():
    """Cloudflare Web Analytics JS beacon, placed just before </body>, or "" when CF_BEACON_TOKEN is empty."""
    if not CF_BEACON_TOKEN:
        return ""
    if not BEACON_TOKEN.match(CF_BEACON_TOKEN):
        raise ValueError(f"CF_BEACON_TOKEN must match ^[0-9a-f]{{32}}$, got {CF_BEACON_TOKEN!r}")
    return (
        "<!-- Cloudflare Web Analytics -->"
        f"<script defer src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{\"token\": \"{CF_BEACON_TOKEN}\"}}'></script>"
        "<!-- End Cloudflare Web Analytics -->"
    )


def blurb(text, n=155):
    """Plain-text meta description: whitespace collapsed, cut at a word boundary with an ellipsis if over n chars."""
    t = " ".join(re.sub(r"<[^>]+>", " ", html.unescape(text)).split())
    if len(t) <= n:
        return t
    cut = t[:n - 1]
    head = cut.rsplit(" ", 1)[0]
    if len(head) < n // 2:  # no word spaces near the end (Japanese, or Chinese past the maxim line): cut at the limit
        head = cut
    return head.rstrip(" ,;:.—-、，。") + "…"


def ld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False).replace("<", "\\u003c") + "</script>"


# ---- Structured data (schema.org JSON-LD) and intent-based titles; SPEC §10. Honest only: no ratings, no invented dates. ----
LICENSE_URL = "https://creativecommons.org/licenses/by-sa/4.0/"
WEBSITE_ID = SITE_URL + "/#website"
PUBLISHER_ID = SITE_URL + "/#publisher"
PUBLISHER = {"@type": "Organization", "@id": PUBLISHER_ID, "name": SITE_NAME, "url": SITE_URL + "/"}  # anonymous project, no people
SOURCE_LD_TYPE = {"book": "Book", "scripture": "Book", "talk": "CreativeWork", "article": "Article", "other": "CreativeWork"}
LD_VER = ("verified", "probable")  # only quotes whose attribution we stand behind go into structured data
DATA_FILES = [("data/maxims.json", "Traditions, maxims and every quote with its citation, verification label and relation"),
              ("data/voices.json", "Voices: the people, communities and texts the quotes come from"),
              ("data/sources.json", "Sources: the books, scriptures, talks and articles the quotes are taken from"),
              ("data/generated/scores.json", "Moral Rank and its evidence terms for every maxim (generated)")]


def ld_page(t, path, name, desc, **extra):
    o = {"@context": "https://schema.org", "@type": t, "@id": f"{SITE_URL}/{path}", "url": f"{SITE_URL}/{path}", "name": name,
         "description": blurb(desc, 300), "inLanguage": "en", "isPartOf": {"@id": WEBSITE_ID}, "publisher": {"@id": PUBLISHER_ID},
         "license": LICENSE_URL}
    o.update(extra)
    return o


def item_list(name, entries):
    """entries: (name, path) pairs, in the order shown on the page."""
    return {"@type": "ItemList", "name": name, "numberOfItems": len(entries), "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "url": f"{SITE_URL}/{p}"} for i, (n, p) in enumerate(entries)]}


def core_words(x, extra=()):
    """Lower-case, accent-free words of a name or Wikipedia title, ignoring any (parenthetical), subtitle and a few filler words."""
    x = unicodedata.normalize("NFKD", unquote(x).replace("_", " ")).encode("ascii", "ignore").decode().lower()
    x = re.split(r"[:;,]", re.sub(r"\([^)]*\)", " ", x))[0]
    return set(re.findall(r"[a-z0-9]{2,}", x)) - {"the", "of", "an", "and", *extra}


def wiki_same_as(name, refs, extra=()):
    """sameAs: the first English Wikipedia ref whose title names the same thing (same core words), so a page
    about a book never claims to be the same entity as its author, or a prophet the same as the book."""
    want = core_words(name, extra)
    return [r for r in refs if r.startswith("https://en.wikipedia.org/wiki/") and core_words(r.rsplit("/", 1)[1], extra) == want][:1]


def with_same_as(o, name, refs, extra=()):
    s = wiki_same_as(name, refs, extra)
    return dict(o, sameAs=s) if s else o


def person_ld(vslug):
    """schema.org Person for a historical or traditional individual; None for collectives and scriptures."""
    v = VOICES[vslug]
    if v["kind"] not in ("person", "legendary"):
        return None
    return {"@type": "Person", "name": v["name"], "url": f"{SITE_URL}/voices/{vslug}/"}


def source_ld(sid):
    s = SOURCES[sid]
    o = {"@type": SOURCE_LD_TYPE[s["kind"]], "name": s["title"], "url": f"{SITE_URL}/sources/{sid}/"}
    if s["voice"] and person_ld(s["voice"]):
        o["author"] = person_ld(s["voice"])
    return o


def quotation_ld(q):
    o = {"@type": "Quotation", "text": q["text"], "creditText": f'{q["thinker"]}, {q["work"]}', "inLanguage": "en",
         "isPartOf": source_ld(q["source_id"]), "keywords": [TR[q["tradition"]]["name"], ERA_LABEL[q["era"]]]}
    if person_ld(q["voice"]):
        o["creator"] = person_ld(q["voice"])
    if q["source"]:
        o["citation"] = q["source"]
    return o


def best_traditions(qs):
    """Supporting traditions (weight > 0), strongest first, ties by oldest period then name."""
    best = {}
    for q in qs:
        w = VER[q["ver"]] * REL[q["rel"]] * q["conf"]
        if w > 0:
            k = (-w, ERA_ORDER.index(q["era"]))
            best[q["tradition"]] = min(best.get(q["tradition"], k), k)
    return [TR[t]["name"] for t, _ in sorted(best.items(), key=lambda x: (x[1], TR[x[0]]["name"]))]


def fit_title(base):
    """'<base> | 42 Maxims', dropping the brand rather than the words people search for when it runs past 70 characters."""
    full = f"{base} | {SITE_NAME}"
    return full if len(full) <= 70 else base


def plural(n, w):
    return f"{n} {w}{'' if n == 1 else 's'}"


def and_list(xs):
    if not xs:
        return ""
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def fit_desc(make, names, short, n=155):
    """Longest description make(k names) that fits n characters, trying 3, then 2, then 1 example names, then `short`."""
    for k in (3, 2, 1):
        d = make(names[:k])
        if len(d) <= n:
            return d
    return blurb(short, n)


NAV = [("", "Home", ' aria-label="Home"'), ("voices/", "Voices", ""), ("sources/", "Sources", ""), ("themes/", "Themes", ""),
       ("traditions/", "Traditions", ""), ("maxim-of-the-day/", "Daily", ' aria-label="Maxim of the day" title="Maxim of the day"'),
       ("method/", "Method", ""), ("about/", "About", "")]
NAV_SECTION = {"maxims": ""}  # maxim pages belong to the home list of the 42


def nav_section(path):
    """Nav href ('' = Home) for the section a page belongs to, or None (e.g. 404)."""
    if path is None:
        return None
    top = path.split("/")[0]
    return NAV_SECTION.get(top, top + "/" if top else "")


def nav_html(up, path):
    cur = nav_section(path)
    here = ' aria-current="page"' if path == cur else ' aria-current="true"'  # exact page vs. a page inside the section
    links = "".join(f'<a href="{up}{h}"{here if h == cur else ""}{extra}>{label}</a>' for h, label, extra in NAV)
    return f'<nav aria-label="Main">{links}</nav>'


# Installable app (Progressive Web App). Icons are generated by tools/make_icons.py.
PWA_MANIFEST = {
    "id": "/",
    "name": SITE_NAME,
    "short_name": SITE_NAME,
    "description": DEFAULT_DESC,
    "start_url": "/",
    "scope": "/",
    "display": "standalone",
    "background_color": "#fbf7ef",
    "theme_color": "#fbf7ef",
    "lang": "en",
    "icons": [
        {"src": "/icons/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
        {"src": "/icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
        {"src": "/icons/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
    ],
}
PWA_ICONS = ["icons/icon-192.png", "icons/icon-512.png", "icons/icon-maskable-512.png",
             "icons/favicon-16.png", "icons/favicon-32.png", "apple-touch-icon.png", "favicon.ico"]
PWA_HEAD = ('<link rel="manifest" href="/manifest.webmanifest">'
            '<meta name="theme-color" content="#fbf7ef" media="(prefers-color-scheme: light)">'
            '<meta name="theme-color" content="#1f1a16" media="(prefers-color-scheme: dark)">'
            '<link rel="icon" href="/favicon.ico" sizes="48x48">'
            '<link rel="icon" type="image/png" sizes="32x32" href="/icons/favicon-32.png">'
            '<link rel="icon" type="image/png" sizes="16x16" href="/icons/favicon-16.png">'
            '<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">'
            '<meta name="apple-mobile-web-app-capable" content="yes">'
            '<meta name="mobile-web-app-capable" content="yes">'
            '<meta name="apple-mobile-web-app-title" content="42 Maxims">'
            '<meta name="apple-mobile-web-app-status-bar-style" content="default">')
PWA_REGISTER = ("<script>if('serviceWorker' in navigator&&window.top===window.self){window.addEventListener('load',function(){"
                "var sw=navigator.serviceWorker,initial=!sw.controller;"
                "sw.register('/sw.js',{scope:'/',updateViaCache:'none'}).then(function(){return sw.ready})"
                ".then(function(r){if(initial&&r.active)r.active.postMessage({type:'cache-page',url:location.href})})"
                ".catch(function(){});});}</script>")
PWA_WRITTEN = set()


def page(title, body, depth, path=None, desc=None, kind="website", noindex=False, jsonld=(), crumbs=None, crumb=None, lang="en"):
    """path: canonical path ("" = home, "voices/x/"); None means no canonical or sitemap entry (e.g. 404)."""
    up = "../" * depth
    tag = f"<script>{globals().get('CLIP_JS', '')}</script>"  # one bind script per page, however many clips it holds
    if "CLIP_JS" in globals() and body.count(tag) > 1:
        body = body.replace(tag, "") + tag
    desc = blurb(desc or DEFAULT_DESC)
    head = f'<title>{esc(title)}</title><meta name="description" content="{esc(desc)}">' + verification_tag()
    if noindex or path is None:
        head += '<meta name="robots" content="noindex,follow">'
    base = i18n.split_lang(path)[1]
    if path is not None:
        url = f"{SITE_URL}/{path}"
        head += (f'<link rel="canonical" href="{url}">'
                 + (i18n.alternates(SITE_URL, base) if base in COVERED else "") +
                 f'<meta property="og:site_name" content="{SITE_NAME}"><meta property="og:locale" content="{i18n.OG_LOCALE[lang]}">'
                 f'<meta property="og:type" content="{kind}"><meta property="og:title" content="{esc(title)}">'
                 f'<meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{url}">'
                 f'<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{esc(title)}">'
                 f'<meta name="twitter:description" content="{esc(desc)}">'
                 f'<meta property="og:image" content="{SITE_URL}/{OG_IMAGE}"><meta property="og:image:width" content="1200">'
                 f'<meta property="og:image:height" content="630"><meta property="og:image:alt" content="{esc(OG_ALT)}">'
                 f'<meta name="twitter:image" content="{SITE_URL}/{OG_IMAGE}"><meta name="twitter:image:alt" content="{esc(OG_ALT)}">')
        if not noindex:
            SITEMAP.append(path)
            graph = list(jsonld)
            if crumbs is not None:
                items = [(i18n.t(lang, "nav.home"), i18n.prefixed(lang, ""))] + list(crumbs) + [(crumb or title.split(" — ")[0].split(" | ")[0], path)]
                graph.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                    {"@type": "ListItem", "position": n + 1, "name": nm, "item": f"{SITE_URL}/{p}"} for n, (nm, p) in enumerate(items)]})
            head += "".join(ld(g) for g in graph)
    if lang == "en":
        navh, foot_pre = nav_html(up, path), ""
    else:
        cur = nav_section(base)
        navh = i18n.nav(lang, up, base, cur, NAV)
        body = i18n.translated_note(lang, base, SITE_URL) + body
    langs = i18n.switcher(lang, base, COVERED) if path is not None else ""  # 404: no switcher (served at any URL)
    if lang in i18n.RTL:  # right-to-left page: English inside it (quotes, titles, names) is marked left-to-right and isolated
        body = body.replace(' lang="en"', ' lang="en" dir="ltr"')
    if lang != "en":
        rtl = ' dir="rtl"' if lang in i18n.RTL else ""
        return f"""<!doctype html><html lang="{i18n.HREFLANG[lang]}"{rtl}><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light dark">
{PWA_HEAD}
{head}
{FEED_LINK}
<link rel="stylesheet" href="{up}style.css"></head><body>
<header><p class="brand"><a href="{up}{lang}/">42 Maxims</a></p>{navh}{langs}</header>
<main>{body}</main>
<footer>{i18n.footer(lang, up, SITE_URL)}</footer>{PWA_REGISTER}{analytics_snippet()}</body></html>"""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light dark">
{PWA_HEAD}
{head}
{FEED_LINK}
<link rel="stylesheet" href="{up}style.css"></head><body>
<header><p class="brand"><a href="{up}">42 Maxims</a></p>{navh}{langs}</header>
<main>{body}</main>
<footer><div class="footer-row"><a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>. <span>Quotes belong to their authors and translators</span>. <a href="https://github.com/42maxims/42maxims.github.io">Report an error</a></div><div class="footer-row"><a href="{up}anywhere/">Use anywhere</a>&nbsp;· <a href="{up}feed.xml">RSS</a>&nbsp;· <a href="https://github.com/42maxims/maxims-for-ai">For AI builders</a> {i18n.social_links()}</div></footer>{PWA_REGISTER}{analytics_snippet()}</body></html>"""


def write(rel, txt):
    p = os.path.join(ROOT, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w").write(txt)
    if rel.endswith(".html") or rel in ("style.css", "manifest.webmanifest"):
        PWA_WRITTEN.add(rel)


def pill(ver):
    return f'<span class="pill v-{ver}" title="{esc(VER_TITLE[ver])}">{VER_LABEL[ver]}</span>'


def weight(q):
    return VER[q["ver"]] * REL[q["rel"]] * q["conf"]


def strength_key(q, i):
    """Ranks quotes of one tradition: heaviest first, then oldest period, then file order i. Display only, never scored."""
    return (-weight(q), ERA_ORDER.index(q["era"]), i)


def tradition_folds(qs, si):
    """Other voices (Related expressions) as (tradition, visible quote or None, folded quotes), groups ordered by their strongest quote.
    One visible quote per tradition; the rest fold. The seed already shows its tradition, so if that tradition has two or
    more other quotes they all fold; a tradition with a single remaining quote shows it without a fold."""
    groups = {}
    for i, q in enumerate(qs):
        if i != si:
            groups.setdefault(q["tradition"], []).append((strength_key(q, i), q))
    out = []
    for t, g in groups.items():
        g.sort(key=lambda x: x[0])
        ranked = [q for _, q in g]
        if len(ranked) == 1:
            out.append((g[0][0], t, ranked[0], []))
        elif si is not None and t == qs[si]["tradition"]:
            out.append((g[0][0], t, None, ranked))
        else:
            out.append((g[0][0], t, ranked[0], ranked[1:]))
    out.sort(key=lambda x: x[0])
    return [(t, vis, fold) for _, t, vis, fold in out]


def seed_index(c, qs):
    """Oldest era first, then strongest verification, then file order; concept "seed" overrides."""
    s = c.get("seed")
    if isinstance(s, int) and 0 <= s < len(qs):
        return s
    return min(range(len(qs)), key=lambda i: (ERA_ORDER.index(qs[i]["era"]), VER_ORDER.index(qs[i]["ver"]), i))


quotes_by = {}
for q in D["quotes"]:
    quotes_by.setdefault(q["concept"], []).append(q)
E, BD = {}, {}
for c in D["concepts"]:
    E[c["slug"]], BD[c["slug"]] = evidence(quotes_by.get(c["slug"], []), TR)
MR, _ = moral_rank(E, [])
MAX_E = max(E.values()) if E else 0
order = sorted(D["concepts"], key=lambda c: (-MR[c["slug"]], -BD[c["slug"]]["T"], -BD[c["slug"]]["K"]))
write("data/generated/scores.json", json.dumps({s: dict(BD[s], moral_rank=round(MR[s], 1)) for s in MR}, indent=1))


def reason(c):
    if c.get("hold"):
        return "awaiting a stronger second source"
    if BD[c["slug"]]["traditions"] < 2:
        return "awaiting a second tradition"
    return f"ranked just below the top {TOP_N}"


def row(c, i, why=False):
    b = BD[c["slug"]]; qs = quotes_by.get(c["slug"], [])
    thinkers = len({q["thinker"] for q in qs})
    plural = lambda n, w: f"{n} {w}{'' if n == 1 else 's'}"
    return (f'<tr><td class="n">{i}</td><td class="m"><a href="maxims/{c["slug"]}/">{esc(c["maxim"])}</a>'
            f'<div class="chips"><span class="chip">{plural(len(qs), "quote")}</span><span class="chip">{plural(thinkers, "voice")}</span>'
            f'<span class="chip">{plural(b["traditions"], "tradition")}</span><span class="chip">{plural(b["R"], "period")}</span>'
            + (f'<span class="chip why">{reason(c)}</span>' if why else '') + '</div></td>'
            f'<td class="s">{MR[c["slug"]]:.1f}</td></tr>')


def table(cs, why=False, start=1):
    """start: number of the first row, so Emerging continues the overall rank after The 42."""
    return ('<table><tr><th>#</th><th>Maxim</th><th class="s">Moral Rank</th></tr>'
            + "".join(row(c, start + i, why) for i, c in enumerate(cs)) + "</table>")


qualifying = [c for c in order if BD[c["slug"]]["traditions"] >= 2 and not c.get("hold")]
main = qualifying[:TOP_N]
emerging = [c for c in order if c not in main]
body = ('<p class="lede">Some ideas keep turning up, in different centuries and different languages, from people who never met. '
        "This is a slow, careful collection of them: each maxim with its sources, ranked by how widely and independently humanity has arrived at it.</p>"
        "<h1>The 42</h1><p class=\"sub\">The 42 highest-ranked maxims</p>"
        f'<p class="note">Of the maxims collected so far, {len(qualifying)} are shared by at least two independent traditions. '
        f'The {len(main)} highest-ranked of those are listed here; the other {len(qualifying) - len(main)} appear under Emerging, along with ideas still waiting for a second tradition. '
        "The ranking will evolve as new sources are added.</p>"
        + table(main) +
        "<h2 class=\"big\">Emerging</h2><p>Maxims just outside The 42. Some rank just below the top; others are waiting for stronger backing from a second tradition. Each is marked with its reason, and any of them can join as new sources are found.</p>"
        + table(emerging, True, len(main) + 1))
write("index.html", page("42 Maxims — rules for life, with sources", body, 0, "",
                         "Some ideas keep turning up in different centuries and languages. 42 Maxims ranks them by how widely and independently humanity arrived at them, with sources.",
                         jsonld=[{"@context": "https://schema.org", "@type": "WebSite", "@id": WEBSITE_ID, "name": SITE_NAME, "url": SITE_URL + "/",
                                  "description": DEFAULT_DESC, "inLanguage": "en", "publisher": PUBLISHER, "license": LICENSE_URL},
                                 {"@context": "https://schema.org", "@type": "Dataset", "@id": SITE_URL + "/#dataset",
                                  "name": "42 Maxims: sourced quotes behind rules for life",
                                  "description": ("Maxims (short rules for life) that recur across religions, philosophies and periods, each with exact quotes, "
                                                  "their source, translation, tradition, period and a verification label, plus each maxim's Moral Rank. "
                                                  "The licence covers the project's own writing and data; quotes remain the property of their authors and translators."),
                                  "url": SITE_URL + "/", "license": LICENSE_URL, "isAccessibleForFree": True, "inLanguage": "en",
                                  "creator": {"@id": PUBLISHER_ID}, "publisher": {"@id": PUBLISHER_ID},
                                  "keywords": ["maxims", "rules for life", "quotations", "wisdom literature", "comparative religion", "philosophy"],
                                  "measurementTechnique": SITE_URL + "/method/",
                                  "distribution": [{"@type": "DataDownload", "name": f, "description": d, "encodingFormat": "application/json",
                                                    "contentUrl": f"{SITE_URL}/{f}"} for f, d in DATA_FILES]},
                                 dict(item_list("The 42", [(c["maxim"], f"maxims/{c['slug']}/") for c in main]), **{"@context": "https://schema.org"})]))


def voice_link(q, up):
    return f'<a href="{up}voices/{q["voice"]}/">{esc(q["thinker"])}</a>'


def work_link(q, up):
    return f'<a href="{up}sources/{q["source_id"]}/"><em>{esc(q["work"])}</em></a>'


def source_link(q):
    return f'<a href="{esc(q["source"])}">source</a>' if q["source"] else "no source yet"


def echoes(q):
    """Optional note naming the older saying a quote restates, e.g. "Epictetus, Enchiridion 5"."""
    e = q.get("echoes", "").strip()
    return f'<div class="echoes">Echoes {esc(e)}</div>' if e else ""


CLIP_JS = ("(function(){var bs=document.querySelectorAll('.clip-play');for(var i=0;i<bs.length;i++){(function(b){if(b.hasAttribute('data-bound'))return;b.setAttribute('data-bound','1');b.hidden=false;b.addEventListener('click',function(){"
           "var w=b.closest('.clip'),h=w.querySelector('.clip-slot'),f=document.createElement('iframe');f.src=b.getAttribute('data-src');f.title=b.getAttribute('data-title');"
           "f.allow='encrypted-media; picture-in-picture; fullscreen';f.allowFullscreen=true;f.referrerPolicy='strict-origin-when-cross-origin';f.loading='lazy';"
           "h.className='clip-slot clip-frame';h.appendChild(f);b.hidden=true;f.focus();});})(bs[i]);}})();")


def mmss(n):
    return f"{n // 60}:{n % 60:02d}"


CLIP_KINDS = ("verbatim", "paraphrase", "discussed")


def clip_note(q, cl):
    """Short label for clips that are not the exact quoted words (kind defaults to verbatim = no label)."""
    k = cl.get("kind", "verbatim")
    if "start" not in cl:
        if cl.get("note"):
            return esc(cl["note"])
        return f"{esc(q.get('thinker', 'The speaker'))} discusses this idea"
    if k == "paraphrase":
        return "Spoken as a close paraphrase"
    if k == "discussed":
        who = esc(q.get("thinker", "The speaker"))
        return f"{who} discusses this rule (fan upload)"
    return ""


def clip_block(q):
    """Optional click-to-load YouTube clips on a quote. Nothing from YouTube loads until the reader clicks; the
    plain link to the video is the no-JS fallback and the off-ramp to the wider talk."""
    out = ""
    for cl in q.get("clips", []):
        i = cl["id"]
        if "start" not in cl:  # whole-video reference: link only, no embed, no timestamps
            out += (f'<div class="clip"><div class="clip-row">'
                    f'<a href="https://www.youtube.com/watch?v={i}" target="_blank" rel="noopener noreferrer" '
                    f'aria-label="Watch on YouTube: {esc(cl["title"])} (opens in a new tab)">Watch on YouTube: {esc(cl["label"])} ↗</a>'
                    f'<span class="clip-note">{clip_note(q, cl)}</span></div></div>')
            continue
        a, b = cl["start"], cl["end"]
        embed = f"https://www.youtube-nocookie.com/embed/{i}?start={a}&amp;end={b}&amp;rel=0&amp;modestbranding=1&amp;controls=1&amp;playsinline=1"
        title = f'{cl["title"]} ({cl["channel"]})'
        out += (f'<div class="clip"><div class="clip-row">'
                f'<button type="button" class="clip-play" data-src="{embed}" data-title="{esc(title)}" '
                f'aria-label="Play this clip, {mmss(b - a)} long, from {esc(cl["title"])}" hidden>▶ Play clip</button>'
                f'<a href="https://www.youtube.com/watch?v={i}&amp;t={a}" target="_blank" rel="noopener noreferrer" '
                f'aria-label="Watch on YouTube, {mmss(a)} to {mmss(b)} (opens in a new tab)">Watch on YouTube ({mmss(a)}–{mmss(b)}) ↗</a>'
                + (f'<span class="clip-note">{clip_note(q, cl)}</span>' if clip_note(q, cl) else "") + '</div>'
                f'<div class="clip-slot"></div></div>')
    return out + (f"<script>{CLIP_JS}</script>" if "clip-play" in out else "")


def tradition_link(t, up="../../"):
    return f'<a href="{up}traditions/{t}/">{esc(TR[t]["name"])}</a>'


def cite(q, up="../../"):
    return f'— {voice_link(q, up)}, {work_link(q, up)} · {source_link(q)} {pill(q["ver"])}'


def related(q, up="../../"):
    parts = [tradition_link(q["tradition"], up), ERA_LABEL.get(q["era"], q["era"]), f'relation: {q["rel"]}', pill(q["ver"]), source_link(q)]
    if q.get("translation"):
        parts.append(f'Translation: {esc(q["translation"])}')
    return (f'<li><blockquote>“{esc(q["text"])}”</blockquote><div class="cite">— {voice_link(q, up)}, {work_link(q, up)}</div>{echoes(q)}{clip_block(q)}'
            f'<div class="meta">{"".join(f"<span>{p}</span>" for p in parts)}</div></li>')


FORMULA = (f'<code class="formula">E = ln(1+Q) + √K + {W_T:g}·T + {W_R:g}·R'
           "<br>Moral Rank = 100 × E / max E</code>")


def score_terms(b=None, slug=None, qs=()):
    """Plain-words explanation of each term; with b given, show this maxim's values beside each bullet."""
    v = (lambda s: f' <span class="val">{s}</span>') if b else (lambda s: "")
    tdetail = ""
    if b:
        best = {}
        for q in qs:
            best[q["tradition"]] = max(best.get(q["tradition"], 0), weight(q))
        supporting = {t for t, w in best.items() if w > 0}
        items = []
        for t, w in sorted(best.items(), key=lambda x: -x[1]):
            half = bool(ancestors(t, TR) & supporting)
            items.append(f'{esc(TR[t]["name"])} {w:.2f}' + (" × 0.5 (derived)" if half else ""))
        tdetail = f'<br><small class="note">{"; ".join(items)}</small>' if items else ""
    lis = [
        "<strong>Quote weight w</strong> = verification (verified 1.0, probable 0.6, disputed 0.2, unverified 0, misattributed 0) "
        "× relation (expresses 1.0, similar 0.7, partial 0.4, contrasts 0) × our confidence that the quote fits the maxim.",
        "<strong>Q</strong> is the sum of all quote weights. It sits under a logarithm, so each extra quote adds a little less than the last."
        + (v(f"Q = {b['Q']:.2f} → ln(1+Q) = {W_Q * math.log(1 + b['Q']):.2f}") if b else ""),
        "<strong>K</strong> counts each thinker once, at their strongest quote, under a square root: many voices matter, but with diminishing returns."
        + (v(f"K = {b['K']:.2f} → √K = {W_K * math.sqrt(b['K']):.2f}") if b else ""),
        f"<strong>T</strong> adds up the distinct traditions, each counted at its strongest quote, with weight {W_T:g}. "
        "A tradition that grew out of another tradition already supporting the maxim (for example Christianity from Judaism) counts half (0.5)."
        + (v(f"T = {b['T']:.2f} → {W_T:g}·T = {W_T * b['T']:.2f}") + tdetail if b else ""),
        f"<strong>R</strong> is the number of distinct time periods (listed below) with at least one quote weighing 0.3 or more, with weight {W_R:g}."
        + (v(f"R = {b['R']} → {W_R:g}·R = {W_R * b['R']:.2f}") if b else ""),
        "<strong>Moral Rank</strong> divides E by the highest E on the site and scales to 100, so the best-supported maxim scores 100. "
        "Concepts are not linked to one another yet, so nothing propagates between them."
        + (v(f"E = {b['E']:.2f}, max E = {MAX_E:.2f} → {MR[slug]:.1f}") if b else ""),
    ]
    return '<ul class="terms">' + "".join(f"<li>{x}</li>" for x in lis) + "</ul>"


SHARE_JS = ("(function(){var b=document.getElementById('copylink');if(!b)return;var f=document.getElementById('plainlink'),s=document.getElementById('copied');"
            "b.hidden=false;if(f)f.hidden=true;function ok(){s.textContent='Copied';setTimeout(function(){s.textContent=''},2500)}"
            "function old(u){var t=document.createElement('textarea');t.value=u;t.setAttribute('readonly','');t.style.position='fixed';t.style.opacity='0';"
            "document.body.appendChild(t);t.select();try{document.execCommand('copy')&&ok()}catch(e){}document.body.removeChild(t)}"
            "b.addEventListener('click',function(){var u=b.getAttribute('data-url');"
            "if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(u).then(ok,function(){old(u)})}else{old(u)}})})();")


def share_block(text, path):
    """Anonymous share links (no third-party scripts): X, LinkedIn, copy link (plain link without JS)."""
    url = f"{SITE_URL}/{path}"
    u, t = quote(url, safe=""), quote(text, safe="")
    rel = 'target="_blank" rel="noopener noreferrer"'
    return ('<div class="share" role="group" aria-label="Share this maxim"><span class="share-label">Share</span>'
            f'<a href="https://twitter.com/intent/tweet?text={t}&amp;url={u}" {rel} aria-label="Share on X (opens in a new tab)">X</a>'
            f'<a href="https://www.linkedin.com/sharing/share-offsite/?url={u}" {rel} aria-label="Share on LinkedIn (opens in a new tab)">LinkedIn</a>'
            f'<a id="plainlink" href="{url}" aria-label="Link to this maxim">Link</a>'
            f'<button type="button" id="copylink" data-url="{url}" aria-label="Copy link to this maxim" hidden>Copy link</button>'
            f'<span id="copied" class="copied" role="status" aria-live="polite"></span></div><script>{SHARE_JS}</script>')


THEMES_OF = {}
for k, th in THEMES.items():
    for m in th["maxims"]:
        THEMES_OF.setdefault(m, []).append(k)


def maxim_title(c):
    """Intent-based title: what people search for (the rule, and what traditions say about it). No rank: ranks shift."""
    m, n = c["maxim"].rstrip("."), BD[c["slug"]]["traditions"]
    return fit_title(f"{m} — what {n} traditions say" if n >= 2 else f"{m} — quotes and sources")


def maxim_desc(c):
    qs = quotes_by.get(c["slug"], []); names = best_traditions(qs); n = len(names)
    if n < 2:
        return blurb(f'{c["maxim"]} {c["summary"]}')
    tail = f'{plural(len(qs), "quote")}, each cited and labelled.'
    return fit_desc(lambda xs: f'{c["maxim"]} What {n} traditions say, including {and_list(xs)}: {tail}', names,
                    f'{c["maxim"]} What {n} traditions say: {tail}')


BOOK_REL = {"core": "Core text", "practice": "Practice", "background": "Background"}
BOOK_ACCESS = {"free": "Read free", "buy": "More info"}  # "buy" books link Open Library, never a shop


def book_year(y):
    return f"{-y} BCE" if y < 0 else str(y)


def go_deeper(c, up="../../"):
    """'Go deeper' on a maxim page: books that teach how to live the maxim (display only; never scored), then any plain links."""
    items = ""
    for bk in c.get("books", []):
        title = f'<cite>{esc(bk["title"])}</cite>'
        if bk.get("source_id"):
            title = f'<a href="{up}sources/{bk["source_id"]}/">{title}</a>'
        if "year" in bk:
            title += f' ({book_year(bk["year"])})'
        who = f'<a href="{up}voices/{bk["voice"]}/">{esc(bk["author"])}</a>' if bk.get("voice") else esc(bk["author"])
        meta = [f'<span class="chip">{BOOK_REL[bk["rel"]]}</span>'] if bk.get("rel") else []
        if bk.get("translation"):
            meta.append(f'<span>Translation: {esc(bk["translation"])}</span>')
        if bk.get("url"):
            lab = BOOK_ACCESS[bk["access"]]
            meta.append(f'<a href="{esc(bk["url"])}" target="_blank" rel="noopener noreferrer" '
                        f'aria-label="{lab}: {esc(bk["title"])} (opens in a new tab)">{lab} ↗</a>')
        items += (f'<li><p class="book">{title} · {who}</p>'
                  + (f'<p class="book-where">{esc(bk["where"])}</p>' if bk.get("where") else "")
                  + (f'<p class="why">{esc(bk["why"])}</p>' if bk.get("why") else "")
                  + (f'<div class="meta">{"".join(meta)}</div>' if meta else "") + "</li>")
    links = "".join(f'<li><a href="{esc(l["url"])}">{esc(l["label"])}</a></li>' if isinstance(l, dict)
                    else f'<li><a href="{esc(l)}">{esc(l)}</a></li>' for l in c.get("links", []))
    if not (items or links):
        return ""
    return ('<section class="deeper"><h2>Go deeper</h2>' + (f'<ul class="books">{items}</ul>' if items else "")
            + (f'<p class="label">Links</p><ul class="links">{links}</ul>' if links else "") + "</section>")


def book_ld(bk):
    """schema.org Book for a Go deeper entry. Our source page is its url when we have one; the external page is sameAs
    (Open Library search pages are not an identity, so they are left out). Authors are Persons only for person voices."""
    o = {"@type": "Book", "name": bk["title"]}
    if bk.get("source_id"):
        o["url"] = f"{SITE_URL}/sources/{bk['source_id']}/"
    who = person_ld(bk["voice"]) if bk.get("voice") else None
    if who:
        o["author"] = who
    else:
        o["creditText"] = bk["author"]
    if bk.get("url") and "/search" not in bk["url"]:
        o["sameAs"] = bk["url"]
    if bk.get("why"):
        o["description"] = bk["why"]
    return o


def story_block(story):
    """The optional `story` of a concept (SPEC 3.1): plain paragraphs under a small heading; validate.py checks every quotation."""
    paras = [f"<p>{esc(p.strip())}</p>" for p in re.split(r"\n\s*\n", story) if p.strip()]
    # heading + first paragraph as a teaser; the rest sits in a native <details> (no JavaScript, full text stays in the HTML)
    more = (f'<details class="story-more"><summary>Read the full story</summary>{"".join(paras[1:])}</details>' if len(paras) > 1 else "")
    return f'<section class="story" aria-labelledby="story-h"><h2 id="story-h">Story</h2>{paras[0]}{more}</section>'


for c in D["concepts"]:
    b = BD[c["slug"]]; qs = quotes_by.get(c["slug"], [])
    body = f'<p class="label">Maxim</p><h1 class="maxim">{esc(c["maxim"])}</h1>'
    si = None
    if qs:
        si = seed_index(c, qs); s = qs[si]
        tr = f'<br>Translation: {esc(s["translation"])}' if s.get("translation") else ""
        body += (f'<figure class="seed"><blockquote>“{esc(s["text"])}”</blockquote>'
                 f'<figcaption class="cite">{cite(s)}<br>{tradition_link(s["tradition"])} · {ERA_LABEL.get(s["era"], s["era"])}{tr}{echoes(s)}</figcaption>{clip_block(s)}</figure>')
    body += f'<p class="summary">{esc(c["summary"])}</p>'
    if THEMES_OF.get(c["slug"]):
        body += '<p class="note">Themes: ' + ", ".join(f'<a href="../../themes/{k}/">{esc(THEMES[k]["title"])}</a>' for k in THEMES_OF[c["slug"]]) + "</p>"
    body += share_block(c["maxim"], f"maxims/{c['slug']}/")
    if c.get("hold"):
        body += f'<p class="note"><strong>On hold for The 42:</strong> {esc(c["hold"])}</p>'
    if c.get("story"):
        body += story_block(c["story"])
    rest, items = [], ""
    for t, vis, fold in tradition_folds(qs, si):
        if vis:
            rest.append(vis); items += related(vis)
        if fold:
            rest += fold
            items += (f'<li class="fold"><details><summary>More from {esc(TR[t]["name"])} ({len(fold)})</summary>'
                      f'<ul class="quotes">{"".join(related(q) for q in fold)}</ul></details></li>')
    if rest:
        body += f'<h2>Other voices</h2><ul class="quotes">{items}</ul>'
    body += (f'<h2>Score</h2><p>Moral Rank <strong>{MR[c["slug"]]:.1f}</strong> · Evidence E = {b["E"]:.2f}</p>'
             + f'<p class="formula"><code>E = ln(1+{b["Q"]:.2f}) + √{b["K"]:.2f} + 3·{b["T"]:.2f} + 1.5·{b["R"]} = {b["E"]:.2f}</code></p>'
             + '<p class="howto"><small><a href="../../method/">How this is scored</a>'
             + (f' · <a class="formal-link" href="../../formal/#{c["slug"]}">Formalized in Lean</a>' if c["slug"] in FORMAL_MAXIMS else "")
             + '</small></p>')
    body += go_deeper(c)
    path = f"maxims/{c['slug']}/"
    shown = ([qs[si]] if qs else []) + rest  # page order: seed first
    main_ld = {"@type": "CreativeWork", "@id": f"{SITE_URL}/{path}#maxim", "name": c["maxim"], "description": c["summary"],
               "keywords": best_traditions(qs), "hasPart": [quotation_ld(q) for q in shown if q["ver"] in LD_VER]}
    if c.get("books"):
        main_ld["citation"] = [book_ld(bk) for bk in c["books"]]
    ldm = ld_page("ItemPage", path, c["maxim"], c["summary"], mainEntity=main_ld)
    write(f"maxims/{c['slug']}/index.html", page(maxim_title(c), body, 2, path, maxim_desc(c), "article", jsonld=[ldm],
          crumbs=[], crumb=c["maxim"]))

CONCEPT = {c["slug"]: c for c in D["concepts"]}


def voice_label(v):
    """The chip label shown for a voice: the per-voice `label` override, else its kind's label."""
    return v.get("label") or VOICE_KIND[v["kind"]]


def label_slug(x):
    return re.sub(r"[^a-z0-9]+", "-", x.lower()).strip("-")


def profile(e, heading, extra=()):
    """Summary block at the top of a voice or source page."""
    facts = [esc(e["dates"]), esc(TR[e["tradition"]]["name"]), ERA_LABEL[e["period"]], *extra]
    refs = "".join(f'<li><a href="{esc(u)}">{esc(u)}</a></li>' for u in e["refs"])
    note = f'<p class="note">{CONFIDENCE_NOTE[e["confidence"]]}</p>' if e["confidence"] in CONFIDENCE_NOTE else ""
    return (f'<section class="profile"><h1>{esc(heading)}</h1><div class="meta">{"".join(f"<span>{f}</span>" for f in facts)}</div>'
            f'<p>{esc(e["summary"])}</p>{note}' + (f'<p class="label">References</p><ul>{refs}</ul>' if refs else "") + "</section>")


def entry_quote(q, show_voice, show_work):
    """One quote on a voice or source page (depth 2): who/where it is from, verification, locus and its maxim."""
    who = voice_link(q, "../../") if show_voice else esc(q["thinker"])
    where = work_link(q, "../../") if show_work else f'<em>{esc(q["work"])}</em>'
    c = CONCEPT[q["concept"]]
    parts = [pill(q["ver"]), source_link(q), f'Maxim: <a href="../../maxims/{c["slug"]}/">{esc(c["maxim"])}</a>']
    if q.get("translation"):
        parts.append(f'Translation: {esc(q["translation"])}')
    return (f'<li><blockquote>“{esc(q["text"])}”</blockquote><div class="cite">— {who}, {where}</div>{echoes(q)}{clip_block(q)}'
            f'<div class="meta">{"".join(f"<span>{p}</span>" for p in parts)}</div></li>')


def sort_key(name):
    n = name.lower()
    return n[4:] if n.startswith("the ") else n


quotes_by_voice, quotes_by_source = {}, {}
for q in D["quotes"]:
    quotes_by_voice.setdefault(q["voice"], []).append(q)
    quotes_by_source.setdefault(q["source_id"], []).append(q)

for slug, v in VOICES.items():
    qs = quotes_by_voice.get(slug, [])
    works = sorted((k for k, s in SOURCES.items() if s["voice"] == slug), key=lambda k: sort_key(SOURCES[k]["title"]))
    body = '<p class="label">Voice</p>' + profile(v, v["name"], [f'<a class="chip-link" href="../#{label_slug(voice_label(v))}">{voice_label(v)}</a>'])
    if works:
        body += "<h2>Works</h2><ul>" + "".join(f'<li><a href="../../sources/{k}/"><em>{esc(SOURCES[k]["title"])}</em></a></li>' for k in works) + "</ul>"
    if qs:
        body += f'<h2>Quotes ({len(qs)})</h2><ul class="quotes">{"".join(entry_quote(q, False, True) for q in qs)}</ul>'
    else:
        body += '<p class="note">No quotes are credited directly to this voice yet; see the works above.</p>'
    who = person_ld(slug)
    if who:
        who = with_same_as(dict(who, description=v["summary"]), v["name"], v["refs"])
        ldv = [ld_page("ProfilePage", f"voices/{slug}/", v["name"], v["summary"], mainEntity=who)]
    else:  # collectives and scriptures: a page about a text or group, not a Person
        ldv = [ld_page("WebPage", f"voices/{slug}/", v["name"], v["summary"], about={"@type": "Thing", "name": v["name"], "description": v["summary"]})]
    write(f"voices/{slug}/index.html", page(f"{v['name']} — 42 Maxims", body, 2, f"voices/{slug}/", v["summary"],
          "profile", noindex=not (qs or works), jsonld=ldv, crumbs=[("Voices", "voices/")]))

for slug, s in SOURCES.items():
    qs = quotes_by_source.get(slug, [])
    extra = [SOURCE_KIND[s["kind"]]]
    if s["voice"]:
        extra.insert(0, f'<a href="../../voices/{s["voice"]}/">{esc(VOICES[s["voice"]]["name"])}</a>')
    body = '<p class="label">Source</p>' + profile(s, s["title"], extra)
    if s.get("verification"):
        body += f'<p class="note">Verification: {esc(s["verification"])}</p>'
    body += f'<h2>Quotes ({len(qs)})</h2><ul class="quotes">{"".join(entry_quote(q, True, False) for q in qs)}</ul>'
    work = with_same_as(dict(source_ld(slug), description=s["summary"]), s["title"], s["refs"], ("book",))
    lds = [ld_page("WebPage", f"sources/{slug}/", s["title"], s["summary"], mainEntity=work)]
    write(f"sources/{slug}/index.html", page(f"{s['title']} (source) — 42 Maxims", body, 2, f"sources/{slug}/", s["summary"],
          noindex=not qs, jsonld=lds, crumbs=[("Sources", "sources/")]))

VOICES_JS = r"""(function(){
var f=document.getElementById('voice-filter'),j=document.getElementById('voice-jump');if(!f)return;
var S=document.querySelectorAll('.type-group'),B=f.querySelectorAll('button'),A={};
for(var i=0;i<S.length;i++)A[S[i].id]=1;
if(j)j.hidden=true;f.hidden=false;
function cur(){var h=decodeURIComponent(location.hash.slice(1));return A[h]?h:'all';}
function show(){var c=cur();
for(var i=0;i<S.length;i++)S[i].hidden=!(c==='all'||S[i].id===c);
for(i=0;i<B.length;i++)B[i].setAttribute('aria-pressed',B[i].getAttribute('data-go')===c?'true':'false');}
function go(v,scroll){if(location.hash!=='#'+v)location.hash=v;else show();if(scroll)f.scrollIntoView();}
for(i=0;i<B.length;i++)B[i].addEventListener('click',function(){go(this.getAttribute('data-go'),false);});
document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a[data-go]');if(!a)return;e.preventDefault();go(a.getAttribute('data-go'),true);});
window.addEventListener('hashchange',show);show();})();"""


def voices_index():
    """Voices index: one section per displayed chip label (kind label or per-voice override), filter buttons with JS, anchor row without."""
    groups = {}
    for slug, e in sorted(VOICES.items(), key=lambda x: sort_key(x[1]["name"])):
        lab = voice_label(e)
        sl = label_slug(lab)
        chips = [f'<a class="chip chip-link" href="#{sl}" data-go="{sl}">{lab}</a>'] + [
            f'<span class="chip">{x}</span>' for x in (plural(len(quotes_by_voice.get(slug, [])), "quote"), esc(e["dates"]))]
        groups.setdefault(lab, []).append(f'<li><a href="{slug}/">{esc(e["name"])}</a><div class="chips">' + "".join(chips) + "</div></li>")
    order = [l for l in VOICE_KIND.values() if l in groups] + sorted(l for l in groups if l not in VOICE_KIND.values())
    jump = "".join(f'<a href="#{label_slug(l)}">{l} ({len(groups[l])})</a>' for l in order)
    btns = f'<button type="button" data-go="all" aria-pressed="true">All ({len(VOICES)})</button>' + "".join(
        f'<button type="button" data-go="{label_slug(l)}" aria-pressed="false">{l} ({len(groups[l])})</button>' for l in order)
    sections = "".join(f'<section class="type-group" id="{label_slug(l)}"><h2>{l} ({len(groups[l])})</h2><ul class="index">{"".join(groups[l])}</ul></section>'
                       for l in order)
    intro = ("The people, communities and texts behind the quotes, from named thinkers to anonymous sayings. "
             "Where authorship is disputed or a saying is misattributed, the voice page says so.")
    body = (f'<h1>Voices</h1><p>{intro}</p><nav id="voice-jump" class="typebar" aria-label="Jump to a kind of voice">{jump}</nav>'
            f'<div id="voice-filter" class="typebar" role="group" aria-label="Show one kind of voice" hidden>{btns}</div>{sections}<script>{VOICES_JS}</script>')
    write("voices/index.html", page("Voices — 42 Maxims", body, 1, "voices/", intro, crumbs=[]))


voices_index()


def video_rows():
    """One row per distinct YouTube id used on any quote: title, channel, the sources and maxims it is attached to."""
    vids = {}
    for q in D["quotes"]:
        for cl in q.get("clips", []):
            v = vids.setdefault(cl["id"], {"cl": cl, "src": {}, "maxims": {}, "who": set()})
            v["src"][q["source_id"]] = SOURCES[q["source_id"]]["title"]
            v["maxims"][q["concept"]] = CONCEPT[q["concept"]]["maxim"]
            v["who"].add(q["thinker"])
            if "start" in cl and "start" not in v["cl"]:
                v["cl"] = cl
    return vids


# Sources index chips: a video's channel links to the voice page when the channel is a voice's own (matched on normalised name, or the
# small alias table below); otherwise it filters the Videos group by channel (#channel=<slug>; no-JS fallback #channel-<slug> jumps to its first row).
CHANNEL_ALIAS = {"Naval": "naval-ravikant", "Official Alan Watts Org": "alan-watts"}


def _norm(x):
    return re.sub(r"[^a-z0-9]+", " ", x.lower()).strip()


def channel_slug(c):
    return re.sub(r"[^a-z0-9]+", "-", c.lower()).strip("-")


FILTER_JS = r"""(function(){
var f=document.getElementById('type-filter'),j=document.getElementById('type-jump');if(!f)return;
var S=document.querySelectorAll('.type-group'),B=f.querySelectorAll('button'),R=document.querySelectorAll('li[data-channel]'),
st=document.getElementById('chan-status'),A={};
for(var i=0;i<S.length;i++)A[S[i].id]=S[i].getAttribute('data-type');
if(j)j.hidden=true;f.hidden=false;
var C=document.querySelectorAll('a[data-chan]');for(i=0;i<C.length;i++)C[i].setAttribute('href','#channel='+C[i].getAttribute('data-chan'));
function parse(){var h=decodeURIComponent(location.hash.slice(1)),m=/^channel[=-](.+)$/.exec(h);
if(m)return{t:'video',c:m[1]};if(h==='all'||!h)return{t:'all'};if(A[h])return{t:A[h]};return{t:'all'};}
function show(){var p=parse(),name='';
for(var i=0;i<S.length;i++)S[i].hidden=!(p.t==='all'||S[i].getAttribute('data-type')===p.t);
for(i=0;i<R.length;i++){var on=!p.c||R[i].getAttribute('data-channel')===p.c;R[i].hidden=!on;if(on&&p.c)name=R[i].getAttribute('data-channel-name');}
for(i=0;i<B.length;i++)B[i].setAttribute('aria-pressed',(B[i].getAttribute('data-type')===p.t&&!p.c)?'true':'false');
if(st){st.hidden=!p.c;if(p.c)st.children[0].textContent='Showing videos from '+(name||p.c)+'. ';}}
function go(v,scroll){if(location.hash!=='#'+v)location.hash=v;else show();if(scroll)f.scrollIntoView();}
for(i=0;i<B.length;i++)B[i].addEventListener('click',function(){go(this.getAttribute('data-type')==='all'?'all':A2[this.getAttribute('data-type')],false);});
var A2={};for(var k in A)A2[A[k]]=k;
document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a[data-go]');if(!a)return;e.preventDefault();go(a.getAttribute('data-go'),true);});
window.addEventListener('hashchange',function(){show();if(parse().c)f.scrollIntoView();});show();})();"""


def sources_index():
    voice_by_name = {_norm(v["name"]): k for k, v in VOICES.items()}
    groups = {t: [] for t, *_ in TYPE_GROUPS}
    anchor = {t: a for t, h, lab, a in TYPE_GROUPS}
    for slug, e in SOURCES.items():
        tchip = f'<a class="chip chip-link" href="#{anchor[e["kind"]]}" data-go="{anchor[e["kind"]]}">{SOURCE_KIND[e["kind"]]}</a>'
        chips = [tchip] + [f'<span class="chip">{x}</span>' for x in (plural(len(quotes_by_source.get(slug, [])), "quote"), esc(e["dates"]))]
        groups[e["kind"]].append((sort_key(e["title"]), f'<li><a href="{slug}/">{esc(e["title"])}</a><div class="chips">' + "".join(chips) + "</div></li>"))
    seen = set()
    for i, v in sorted(video_rows().items(), key=lambda kv: sort_key(kv[1]["cl"]["title"])):
        cl = v["cl"]
        href = f"https://www.youtube.com/watch?v={i}" + (f'&amp;t={cl["start"]}' if "start" in cl else "")
        srcs = ", ".join(f'<a href="{k}/">{esc(t)}</a>' for k, t in sorted(v["src"].items(), key=lambda x: sort_key(x[1])))
        mx = ", ".join(f'<a href="../maxims/{k}/">{esc(t)}</a>' for k, t in sorted(v["maxims"].items()))
        ch = cl["channel"]
        cs = channel_slug(ch)
        vs = CHANNEL_ALIAS.get(ch) or voice_by_name.get(_norm(ch))
        if vs:
            cchip = f'<a class="chip chip-link" href="../voices/{vs}/">{esc(ch)}</a>'
            rid = ""
        else:
            rid = "" if cs in seen else f' id="channel-{cs}"'
            seen.add(cs)
            cchip = f'<a class="chip chip-link" href="#channel-{cs}" data-chan="{cs}">{esc(ch)}</a>'
        chips = ['<a class="chip chip-link" href="#videos" data-go="videos">Video</a>', cchip] + (['<span class="chip">Timed clip</span>'] if "start" in cl else [])
        groups["video"].append((sort_key(cl["title"]), f'<li{rid} data-channel="{cs}" data-channel-name="{esc(ch)}"><a href="{href}" target="_blank" rel="noopener noreferrer" '
                                f'aria-label="{esc(cl["title"])} on YouTube (opens in a new tab)">{esc(cl["title"])} ↗</a><div class="chips">'
                                + "".join(chips) + f'</div><p class="vmeta">Source: {srcs} · Maxims: {mx}</p></li>'))
    jump = "".join(f'<a href="#{a}">{lab} ({len(groups[t])})</a>' for t, h, lab, a in TYPE_GROUPS)
    btns = f'<button type="button" data-type="all" aria-pressed="true">All ({sum(len(g) for g in groups.values())})</button>' + "".join(
        f'<button type="button" data-type="{t}" aria-pressed="false">{lab} ({len(groups[t])})</button>' for t, h, lab, a in TYPE_GROUPS)
    sections = "".join(
        f'<section class="type-group" id="{a}" data-type="{t}"><h2>{h} ({len(groups[t])})</h2><ul class="index">'
        + "".join(r for _, r in sorted(groups[t])) + "</ul></section>" for t, h, lab, a in TYPE_GROUPS)
    intro = "The books, scriptures, talks and articles the quotes come from, and the YouTube videos linked beside them. Each quote's exact chapter, verse and translation are shown beside it."
    body = (f'<h1>Sources</h1><p>{intro}</p><nav id="type-jump" class="typebar" aria-label="Jump to a type">{jump}</nav>'
            f'<div id="type-filter" class="typebar" role="group" aria-label="Show one type of source" hidden>{btns}</div>'
            f'<p id="chan-status" class="chan-status" role="status" hidden><span></span><a href="#videos" data-go="videos">Show all videos</a></p>{sections}<script>{FILTER_JS}</script>')
    write("sources/index.html", page("Sources — 42 Maxims", body, 1, "sources/", intro, crumbs=[]))


sources_index()


# ---- Theme and tradition landing pages (data/themes.json; traditions from data/maxims.json) ----
def seed_of(slug):
    qs = quotes_by.get(slug, [])
    return qs[seed_index(CONCEPT[slug], qs)] if qs else None


def maxim_card(slug, q, more):
    """One maxim on a theme or tradition page: linked rule, one quote with full citation, counts and a link to the rest."""
    c, b = CONCEPT[slug], BD[slug]
    out = f'<h2 class="entry-title"><a href="../../maxims/{slug}/">{esc(c["maxim"])}</a></h2>'
    if q:
        out += (f'<figure class="seed"><blockquote>“{esc(q["text"])}”</blockquote>'
                f'<figcaption class="cite">{cite(q)}<br>{tradition_link(q["tradition"])} · {ERA_LABEL[q["era"]]}</figcaption></figure>')
    chips = [plural(len(quotes_by.get(slug, [])), "quote"), plural(b["traditions"], "tradition")]
    return (f'<article class="entry">{out}<div class="entry-foot"><div class="chips">{"".join(f'<span class="chip">{x}</span>' for x in chips)}</div>'
            f'<a class="more" href="../../maxims/{slug}/">{more} →</a></div></article>')


def by_rank(slugs):
    return sorted(slugs, key=lambda s: (-MR[s], s))


for k, th in THEMES.items():
    ms = by_rank(th["maxims"])
    trads = sorted({TR[q["tradition"]]["name"] for m in ms for q in quotes_by.get(m, []) if weight(q) > 0})
    names = best_traditions([q for m in ms for q in quotes_by.get(m, [])])
    path = f"themes/{k}/"
    others = "".join(f'<li><a href="../{o}/">{esc(t["title"])}</a></li>' for o, t in THEMES.items() if o != k)
    body = (f'<p class="label">Theme</p><h1>{esc(th["title"])}</h1><p class="lede">{esc(th["intro"])}</p>'
            f'<p class="note">{plural(len(ms), "maxim")} from {plural(len(trads), "tradition")}, strongest-supported first. '
            'Each shows one quote; the maxim page has every source.</p>'
            + "".join(maxim_card(m, seed_of(m), "Every quote for this maxim") for m in ms)
            + f'<h2>Other themes</h2><ul>{others}</ul>')
    desc = fit_desc(lambda xs: f'{th["title"]}: {plural(len(ms), "rule")} for life from {len(trads)} traditions, including {and_list(xs)}, each with exact, sourced quotes.',
                    names, f'{th["title"]}: {plural(len(ms), "rule")} for life from {len(trads)} traditions, each with exact, sourced quotes.')
    ldt = ld_page("CollectionPage", path, th["title"], th["intro"], mainEntity=item_list(th["title"], [(CONCEPT[m]["maxim"], f"maxims/{m}/") for m in ms]))
    write(f"{path}index.html", page(fit_title(f'{th["title"]}: what {len(trads)} traditions say'), body, 2, path, desc,
                                    jsonld=[ldt], crumbs=[("Themes", "themes/")], crumb=th["title"]))

intro = ("The maxims grouped by what they are about, for readers who arrive with a question rather than a quote. "
         "A maxim can sit in more than one theme.")
items = "".join(f'<li><a href="{k}/">{esc(th["title"])}</a><div class="chips"><span class="chip">{plural(len(th["maxims"]), "maxim")}</span></div>'
                f'<p class="vmeta">{", ".join(esc(CONCEPT[m]["maxim"]) for m in by_rank(th["maxims"]))}</p></li>' for k, th in THEMES.items())
write("themes/index.html", page("Themes — 42 Maxims", f'<h1>Themes</h1><p>{intro}</p><ul class="index">{items}</ul>', 1, "themes/", intro,
                                jsonld=[ld_page("CollectionPage", "themes/", "Themes", intro, mainEntity=item_list("Themes", [(th["title"], f"themes/{k}/") for k, th in THEMES.items()]))],
                                crumbs=[]))

quotes_by_tradition = {}
for q in D["quotes"]:
    quotes_by_tradition.setdefault(q["tradition"], []).append(q)
TRAD_MAXIMS = {t: by_rank({q["concept"] for q in qs}) for t, qs in quotes_by_tradition.items()}
TRAD_MIN = 2  # tradition pages with fewer maxims than this are noindex until they fill out (SPEC §10: thin pages)


def tradition_best(t, slug):
    qs = [q for q in quotes_by_tradition[t] if q["concept"] == slug]
    return min(enumerate(qs), key=lambda x: strength_key(x[1], x[0]))[1]


for t, tr in TR.items():
    if t not in quotes_by_tradition:
        continue  # e.g. a tradition only a voice belongs to: no page until it has a quote
    qs, ms = quotes_by_tradition[t], TRAD_MAXIMS[t]
    path = f"traditions/{t}/"
    voices = sorted({q["thinker"] for q in qs}, key=sort_key)
    note = ""
    if tr.get("derives_from"):
        parents = [TR[p]["name"] for p in (tr["derives_from"] if isinstance(tr["derives_from"], list) else [tr["derives_from"]])]
        note = (f'<p class="note">For scoring, {esc(tr["name"])} is treated as having grown out of {esc(and_list(parents))}, so on a maxim that '
                f'{esc(and_list(parents))} also supports it counts at half weight (see <a href="../../method/">Method</a>).</p>')
    lede = (f'Quotes from {tr["name"]} appear under {plural(len(ms), "maxim")} on 42 Maxims: {plural(len(qs), "quote")} '
            f'from {and_list(voices[:6]) if len(voices) <= 6 else ", ".join(voices[:6]) + " and others"}.')
    cards = ""
    for m in ms:
        n = sum(1 for q in qs if q["concept"] == m)
        cards += maxim_card(m, tradition_best(t, m), f"This maxim across every tradition" + (f" ({plural(n, 'quote')} from {tr['name']})" if n > 1 else ""))
    body = (f'<p class="label">Tradition</p><h1>{esc(tr["name"])}</h1><p class="lede">{esc(lede)}</p>{note}'
            '<p class="note">Each maxim shows this tradition\'s strongest quote for it, strongest-supported maxims first. Moral Rank scores ideas, never traditions.</p>'
            + cards + '<p><a href="../">All traditions</a></p>')
    mnames = [CONCEPT[m]["maxim"].rstrip(".") for m in ms]
    desc = fit_desc(lambda xs: f'What {tr["name"]} says on {plural(len(ms), "rule")} for life, such as {and_list([f"“{x}”" for x in xs])}: {plural(len(qs), "quote")}, each cited.',
                    mnames[:2], f'What {tr["name"]} says on {plural(len(ms), "rule")} for life: {plural(len(qs), "quote")}, each cited and labelled.')
    ldr = ld_page("CollectionPage", path, tr["name"], lede, about={"@type": "Thing", "name": tr["name"]},
                  mainEntity=item_list(f'Maxims supported by {tr["name"]}', [(CONCEPT[m]["maxim"], f"maxims/{m}/") for m in ms]))
    write(f"{path}index.html", page(fit_title(f'{tr["name"]}: {plural(len(ms), "rule")} for life, with sources'), body, 2, path, desc,
                                    noindex=len(ms) < TRAD_MIN, jsonld=[ldr], crumbs=[("Traditions", "traditions/")], crumb=tr["name"]))

intro = ("Every tradition the quotes come from, with the maxims each one supports. Many rules for life turn up in several traditions "
         "that never met; that convergence is what Moral Rank measures.")
rows = "".join(f'<li><a href="{t}/">{esc(TR[t]["name"])}</a><div class="chips"><span class="chip">{plural(len(TRAD_MAXIMS.get(t, [])), "maxim")}</span>'
               f'<span class="chip">{plural(len(quotes_by_tradition.get(t, [])), "quote")}</span></div></li>'
               for t in sorted(TRAD_MAXIMS, key=lambda t: (-len(TRAD_MAXIMS[t]), sort_key(TR[t]["name"]))))
write("traditions/index.html", page("Traditions — 42 Maxims", f'<h1>Traditions</h1><p>{intro}</p><ul class="index">{rows}</ul>', 1, "traditions/", intro,
                                    jsonld=[ld_page("CollectionPage", "traditions/", "Traditions", intro, mainEntity=item_list(
                                        "Traditions", [(TR[t]["name"], f"traditions/{t}/") for t in TR if len(TRAD_MAXIMS.get(t, [])) >= TRAD_MIN]))],
                                    crumbs=[]))

legend = "".join(f"<dt>{pill(k)}</dt><dd>{d}</dd>" for k, d in [
    ("verified", "Wording checked against a primary text, a reputable or public-domain translation, or the author's own book, site or recorded talk."),
    ("probable", "Wording found only in a reliable secondary source, such as Wikipedia or Wikiquote with a cited work. Counts at 0.6."),
    ("disputed", "Credible sources disagree about who said it or how. Counts at 0.2."),
    ("unverified", "A popular saying with no traceable origin. Shown, but scores zero."),
    ("misattributed", "The saying is real but the attribution is known to be wrong. We show it because people will look for it, "
                      "record the true origin where known, and give it no weight.")])

PERIODS = "".join(f"<li>{ERA_LABEL[e]}</li>" for e in ERA_ORDER)
write("method/index.html", page("Method — 42 Maxims", f"""<h1>How Moral Rank works</h1>
<p>Moral Rank asks one question: <strong>how widely, independently and reliably has humanity arrived at this idea?</strong></p>
<p>Breadth matters more than volume: each independent tradition adds a lot, each time period adds a good deal, while extra quotes and thinkers add less and less.</p>
{FORMULA}
{score_terms()}
<p>The score measures <em>convergence</em>, not truth or moral worth. We never rank traditions or thinkers, only ideas.
Full details are in <a href="https://github.com/42maxims/42maxims.github.io/blob/master/SPEC.md">the spec</a>.</p>
<h2>Formally checked</h2><p>The scoring and ranking procedure is also written in the proof language Lean 4, and its key properties are machine-checked: every Moral Rank lies between 0 and 100, the order is total and deterministic, The 42 is exactly the top qualifying maxims, and adding a quote cannot lower a score except through the shared-ancestry discount (which can, and that is proved too). A test checks that the Lean model gives the same scores and order as this site's code. <a href="../formal/">See the proofs</a>. This checks the procedure, not the wisdom of any maxim.</p>
<h2>For AI builders</h2><p>The same maxims, quotes, scores and Lean theorems are also published as open, machine-readable data, with behaviour specs and evaluation scenarios for AI systems, in a separate repository: <a href="https://github.com/42maxims/maxims-for-ai">maxims-for-ai</a>. It is generated from this site's data and, like this page, measures convergence, not moral truth.</p>
<h2>Time periods</h2><p>Each quote is placed in one period by when it was written or first recorded:</p><ul>{PERIODS}</ul>
<h2>Verification labels</h2><dl class="legend">{legend}</dl>
<p>Translations of non-English texts are public-domain or credited translations. Where we make our own, they are AI-assisted and labelled as such.</p>""", 1,
 "method/", "How Moral Rank works: each maxim is scored on how many quotes, thinkers, independent traditions and time periods express it, with verification labels explained.",
 crumbs=[]))

# ---- /formal/: the Lean 4 formalization in lean/ (SPEC §5.6); theorem list from lean/theorems.json ----
REPO_BLOB = "https://github.com/42maxims/42maxims.github.io/blob/master/"
FORMAL_KIND = {"property": "Proved", "counterexample": "Counterexample", "derivation": "Conditional derivation",
               "limit": "Does not follow", "conflict": "Conflict (proves False)", "consistency": "Consistent (explicit model)"}


def theorem_line(t):
    """Line of `theorem <name>` in its Lean file, for the GitHub link; fails the build if the theorem is missing."""
    with open(os.path.join(ROOT, t["file"]), encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if re.match(rf"theorem {re.escape(t['name'])}\b", line):
                return n
    raise ValueError(f"lean/theorems.json: theorem {t['name']} not found in {t['file']}")


def formal_item(t):
    asm = "; ".join(FORMAL["assumptions"][a] for a in t["assumptions"])
    return (f'<li><strong>{FORMAL_KIND[t["kind"]]}:</strong> {esc(t["statement"])} '
            f'<a href="{REPO_BLOB}{t["file"]}#L{theorem_line(t)}"><code>{esc(t["name"])}</code></a>'
            + (f'<br><small>Assumes: {esc(asm)}</small>' if asm else "") + "</li>")


def formal_page():
    ranking = [t for t in FORMAL["theorems"] if t["group"] == "ranking"]
    deontic = [t for t in FORMAL["theorems"] if t["group"] == "deontic"]
    used = {a for t in deontic for a in t["assumptions"]}
    sections = "".join(
        f'<section id="{c["slug"]}" class="formal-maxim"><h3><a href="../maxims/{c["slug"]}/">{esc(c["maxim"])}</a></h3>'
        f'<ul>{"".join(formal_item(t) for t in deontic if c["slug"] in t["maxims"])}</ul></section>'
        for c in order if c["slug"] in FORMAL_MAXIMS)
    body = f"""<h1>Formal proofs in Lean 4</h1>
<p class="note"><strong>What this is, and what it is not.</strong> These proofs check <em>logical structure</em>: how the Moral Rank is computed, and what follows from what when a few maxims are written as precise rules. They do not prove that any maxim is true, wise or good. Moral Rank measures how widely traditions agree on an idea, not whether the idea is right.</p>
<p>Lean 4 is a proof assistant: a computer program checks every step of every proof, so a proof either holds or the build fails. Everything here lives in the <a href="https://github.com/42maxims/42maxims.github.io/tree/master/lean">lean/ folder</a> of this site's repository, with a plain-language <a href="{REPO_BLOB}lean/README.md">README</a>. It has two parts: proofs about the ranking procedure, and a small logical model of {len(FORMAL_MAXIMS)} person-to-person maxims. There are no unproved steps (<code>sorry</code>) and no added axioms. The full list is also available as data: <a href="../lean/theorems.json">theorems.json</a>.</p>
<h2 id="ranking">Part A: the ranking procedure</h2>
<p>The evidence score, Moral Rank, the sort order and the choice of The 42 are written in Lean exactly as <a href="../method/">the Method page</a> and the site's code describe them, and these properties are proved for every possible input, not just today's data. The same Lean code also runs on the real data file, and an automatic test checks that it gives the same scores (to the last bit), the same order and the same 42 as the site's Python code.</p>
<ul class="formal">{"".join(formal_item(t) for t in ranking)}</ul>
<h2 id="deontic">Part B: what follows from what</h2>
<p>A few maxims about how we treat each other are written as precise rules in a small model of people, acts and duties. Three kinds of result come out of it:</p>
<ul><li><strong>Conditional derivations.</strong> The golden rule leads to honesty, kindness in speech and doing no harm only together with an extra assumption about what people want, such as "no one wants to be deceived". The golden rule alone does not prove them, and that is proved too.</li>
<li><strong>Conflicts.</strong> Read without conditions, some maxims contradict each other: "always answer truthfully" against "always speak kindly", or "forgive" against "do what is just". Lean proves that no choice can satisfy them all.</li>
<li><strong>Consistency.</strong> With the boundary made explicit, by the site's own wording ("or at least don't lie", "or keep silent") or by a stated priority, the same maxims can all be met. Lean shows this by building a concrete example.</li></ul>
<p>Every maxim is written as a definition, not an axiom, so a bad assumption cannot make the whole system inconsistent. The readings and priorities are our modelling choices: they make the structure visible, they do not settle what is right. Only person-to-person rules are modelled; inner attitudes such as "everything passes" or "be patient" are left out on purpose.</p>
<h3 id="assumptions">Bridging assumptions</h3>
<ul>{"".join(f"<li>{esc(FORMAL['assumptions'][a])}</li>" for a in FORMAL["assumptions"] if a in used)}</ul>
<h3>The maxims in the model</h3>
{sections}
<h2 id="not-claimed">What is not claimed</h2>
<ul><li>That any maxim is true, or that one tradition's version is better than another's.</li>
<li>That a high Moral Rank means a maxim is right: the proofs are about how the score is computed.</li>
<li>That the golden rule alone implies honesty or kindness: it does only with the assumptions listed.</li>
<li>That the priorities used to resolve conflicts are the correct ones: they are one consistent choice, shown to be possible.</li>
<li>That the Lean model and the Python code can never drift apart: the comparison test runs on every change to the scoring code or the data.</li></ul>
<h2 id="check">Check it yourself</h2>
<pre><code>cd lean
lake exe cache get   # download prebuilt Mathlib
lake build           # checks every proof
lake exe scores ../data/maxims.json &gt; /tmp/lean-scores.json
python3 scripts/check_against_python.py /tmp/lean-scores.json</code></pre>"""
    write("formal/index.html", page("Formal proofs in Lean 4 — 42 Maxims", body, 1, "formal/",
          "Lean 4 proofs about how the 42 Maxims ranking works, and a small logical model of person-to-person maxims: derivations, conflicts and consistency. Logical structure, not moral truth.",
          crumbs=[]))


formal_page()

write("about/index.html", page("About — 42 Maxims", """<h1>About</h1>
<p>A maxim is a short, memorable rule for how to live. Each one here gathers the quotes, from many thinkers, traditions and periods, that express the same idea.</p>
<p>42 Maxims gathers the short rules for living that keep reappearing across religions, philosophies, science and popular wisdom, and links every one to its sources.</p>
<p>It is an open project. Anyone can suggest a maxim, a quote or a correction by opening an issue or pull request on
<a href="https://github.com/42maxims/42maxims.github.io">GitHub</a>. The site is in English first; other languages will follow.</p>
<p>You can also write to <a href="mailto:42maxims@gmail.com">42maxims@gmail.com</a> to suggest a new maxim, flag something that looks wrong or unverified, share a source or supporting note, or pass on a recommendation from an AI bot or another place you met a maxim. We review what comes in from time to time and may use it as seed data for the next pass.</p>
<p>Our own writing is licensed CC BY-SA 4.0. Short quotations from modern authors are included with attribution for commentary.</p>""", 1,
 "about/", "A maxim is a short, memorable rule for how to live. 42 Maxims gathers the ones that keep reappearing across traditions and links each to its sources.", crumbs=[]))
# ---- Maxim of the Day: date-seeded (UTC), same formula in Python and in the inline script ----
MOTD_FORMULA = "Math.floor(Date.now()/86400000)%LIST.length"  # JS twin of motd_index(); keep in sync (tests check it)


def motd_index(day, n):
    """Index of the maxim for a UTC date: whole days since 1970-01-01, modulo n."""
    return (day - datetime.date(1970, 1, 1)).days % n


def motd_entries():
    """Indexable maxims (not on hold, with a verified quote), sorted by slug so the cycle is stable. Quote = seed if verified, else first verified."""
    out = []
    for c in sorted(D["concepts"], key=lambda c: c["slug"]):
        qs = quotes_by.get(c["slug"], [])
        if c.get("hold") or not qs:
            continue
        s = qs[seed_index(c, qs)]
        if s["ver"] != "verified":
            ver = [q for q in qs if q["ver"] == "verified"]
            if not ver:
                continue
            s = ver[0]
        out.append({"slug": c["slug"], "maxim": c["maxim"], "text": s["text"], "who": s["thinker"], "voice": s["voice"],
                    "work": s["work"], "source_id": s["source_id"], "period": ERA_LABEL.get(s["era"], s["era"]),
                    "tradition": TR[s["tradition"]]["name"]})
    return out


MOTD = motd_entries()


def motd_card(e, up="../"):
    return (f'<p class="label">Maxim of the day</p><h1 class="maxim"><a id="motd-link" href="{up}maxims/{e["slug"]}/">{esc(e["maxim"])}</a></h1>'
            f'<figure class="seed"><blockquote id="motd-text">“{esc(e["text"])}”</blockquote>'
            f'<figcaption class="cite" id="motd-cite">— <a href="{up}voices/{e["voice"]}/">{esc(e["who"])}</a>, '
            f'<a href="{up}sources/{e["source_id"]}/"><em>{esc(e["work"])}</em></a> {pill("verified")}'
            f'<br>{esc(e["tradition"])} · {e["period"]}</figcaption></figure>'
            f'<p><a id="motd-more" href="{up}maxims/{e["slug"]}/">Read the full maxim, with every source →</a></p>')


motd_js = ("(function(){var LIST=" + json.dumps(MOTD, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c") + ";"
           "var e=LIST[" + MOTD_FORMULA + "];if(!e)return;"
           "var $=function(i){return document.getElementById(i)};var u='../';"
           "$('motd-link').textContent=e.maxim;$('motd-link').href=u+'maxims/'+e.slug+'/';$('motd-more').href=u+'maxims/'+e.slug+'/';"
           "$('motd-text').textContent='\\u201c'+e.text+'\\u201d';"
           "var c=$('motd-cite'),a=c.getElementsByTagName('a');a[0].textContent=e.who;a[0].href=u+'voices/'+e.voice+'/';"
           "a[1].firstChild.textContent=e.work;a[1].href=u+'sources/'+e.source_id+'/';"
           "var t=c.lastChild;t.textContent=e.tradition+' \\u00b7 '+e.period;})();")
body = (motd_card(MOTD[0]) +
        '<p class="note">One maxim a day, the same for everyone: it changes at midnight UTC and cycles through the '
        f'{len(MOTD)} maxims that have a verified quote. <noscript>With JavaScript off, this page shows a fixed maxim; '
        '<a href="../">browse The 42</a> for the full list.</noscript></p>'
        f"<script>{motd_js}</script>")
write("maxim-of-the-day/index.html", page("Maxim of the Day — 42 Maxims", body, 1, "maxim-of-the-day/",
      "One maxim a day, the same for everyone, each with a verified quote and its sources. It changes at midnight UTC.", crumbs=[]))
# ---- Daily maxim outside the site: /daily.json, /feed.xml (RSS), /widget.js, /embed/ and /anywhere/ ----
# Same rotation as /maxim-of-the-day/ (motd_index over MOTD). Everything here is a pure function of the data: no build
# date is written anywhere, so the committed output stays identical however long after the build CI reruns it.
DAILY_PAST_DAYS = 366      # days before DAILY_FROM in daily.json and in feed.xml
DAILY_FUTURE_DAYS = 1096   # days from DAILY_FROM on in daily.json (about 3 years of schedule ahead)
DAILY_FROM = datetime.date(2026, 12, 15)  # fixed anchor for the schedule window; bump it (and rebuild) before it is ~3 years old
DAY = datetime.timedelta(days=1)
FEED_LINK = (f'<link rel="alternate" type="application/rss+xml" title="{SITE_NAME}: Maxim of the Day" '
             f'href="{SITE_URL}/feed.xml">')


def daily_entry(day):
    """The MOTD entry for a UTC date, by the same rule as /maxim-of-the-day/."""
    return MOTD[motd_index(day, len(MOTD))]


def daily_maxim(e):
    return {"slug": e["slug"], "maxim": e["maxim"], "url": f'{SITE_URL}/maxims/{e["slug"]}/',
            "quote": {"text": e["text"], "thinker": e["who"], "work": e["work"], "tradition": e["tradition"],
                      "period": e["period"]}}


def rfc822(day):
    return email.utils.format_datetime(datetime.datetime(day.year, day.month, day.day, tzinfo=datetime.timezone.utc))


def write_daily():
    start, end = DAILY_FROM - DAILY_PAST_DAYS * DAY, DAILY_FROM + DAILY_FUTURE_DAYS * DAY
    days = [start + i * DAY for i in range((end - start).days + 1)]
    doc = {
        "name": f"{SITE_NAME}: maxim of the day",
        "site": SITE_URL + "/",
        "page": SITE_URL + "/maxim-of-the-day/",
        "license": LICENSE_URL,
        "day_boundary": "00:00 UTC",
        "rotation": {
            "rule": "index = (whole days from 1970-01-01 to the UTC date) mod count; the maxim is maxims[index]",
            "epoch": "1970-01-01",
            "count": len(MOTD),
            "list": "maxims not on hold that have at least one verified quote, sorted by slug",
            "same_as": "The rotation of " + SITE_URL + "/maxim-of-the-day/",
        },
        "maxims": [dict(daily_maxim(e), index=i) for i, e in enumerate(MOTD)],
        "schedule": {"from": start.isoformat(), "through": end.isoformat(),
                     "note": "date -> index into maxims, as computed at the last build. Prefer it over the rule: the list "
                             "changes when maxims are added, which shifts the rule's result for every date.",
                     "days": {d.isoformat(): motd_index(d, len(MOTD)) for d in days}},
        "feeds": {"rss": SITE_URL + "/feed.xml", "widget": SITE_URL + "/widget.js", "embed": SITE_URL + "/embed/",
                  "how_to_use": SITE_URL + "/anywhere/"},
    }
    write("daily.json", json.dumps(doc, ensure_ascii=False, indent=1) + "\n")

    fstart, fend = DAILY_FROM - DAILY_PAST_DAYS * DAY, DAILY_FROM  # no future-dated items in RSS
    items = []
    d = fend
    while d >= fstart:  # newest first
        e = daily_entry(d)
        url = f'{SITE_URL}/maxims/{e["slug"]}/'
        desc = (f'<p><strong>{esc(e["maxim"])}</strong></p><blockquote><p>“{esc(e["text"])}”</p></blockquote>'
                f'<p>— {esc(e["who"])}, <em>{esc(e["work"])}</em></p><p><a href="{url}">Read the maxim, with every source</a></p>')
        items.append(f'<item><title>{esc(d.isoformat() + ": " + e["maxim"])}</title><link>{url}</link>'
                     f'<guid isPermaLink="false">{SITE_URL}/maxim-of-the-day/#{d.isoformat()}</guid>'
                     f'<pubDate>{rfc822(d)}</pubDate><description>{esc(desc)}</description></item>')
        d -= DAY
    write("feed.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n<channel>\n'
          f'<title>{SITE_NAME}: Maxim of the Day</title>\n<link>{SITE_URL}/maxim-of-the-day/</link>\n'
          '<description>One maxim a day, the same for everyone, changing at midnight UTC, each with a verified quote and its source. '
          'Items dated after today are the scheduled maxims for the coming days.</description>\n'
          '<language>en</language>\n'
          f'<atom:link href="{SITE_URL}/feed.xml" rel="self" type="application/rss+xml"/>\n'
          + "\n".join(items) + "\n</channel>\n</rss>\n")


DAILY_CSS = """:host{all:initial;display:block}
.m42{--bg:#fffdf8;--fg:#2e2a25;--muted:#6f655a;--accent:#8a5a2b;--line:#e7ddcc;box-sizing:border-box;max-width:36rem;
background:var(--bg);color:var(--fg);border:1px solid var(--line);border-radius:.5rem;padding:1rem 1.15rem;
font:16px/1.55 "Iowan Old Style","Palatino Linotype",Palatino,Charter,Georgia,serif;text-align:left}
.m42 *{box-sizing:border-box}
@media (prefers-color-scheme:dark){.m42{--bg:#29221c;--fg:#ece3d6;--muted:#b3a693;--accent:#e0b07a;--line:#3d332a}
.m42.light{--bg:#fffdf8;--fg:#2e2a25;--muted:#6f655a;--accent:#8a5a2b;--line:#e7ddcc}}
.m42.dark{--bg:#29221c;--fg:#ece3d6;--muted:#b3a693;--accent:#e0b07a;--line:#3d332a}
.m42 p{margin:0 0 .5rem}.m42 .lbl{font:small-caps .8rem/1.4 system-ui,-apple-system,"Segoe UI",sans-serif;letter-spacing:.06em;color:var(--muted)}
.m42 .mx{font-size:1.2rem;margin:.1rem 0 .6rem}.m42 .mx a{color:var(--fg);text-decoration:none}.m42 .mx a:hover{color:var(--accent)}
.m42 blockquote{margin:.4rem 0 .2rem;padding-left:.8rem;border-left:3px solid var(--line)}
.m42 .cite{color:var(--muted);font-size:.9rem;margin-left:.95rem}
.m42 .ft{font:.8rem/1.4 system-ui,-apple-system,"Segoe UI",sans-serif;margin:.8rem 0 0;color:var(--muted)}
.m42 a{color:var(--accent)}.m42 a:focus-visible{outline:2px solid var(--accent);outline-offset:2px}"""

# Shared renderer for widget.js and /embed/: picks the UTC day from daily.json's schedule (falls back to the rotation rule).
DAILY_JS = r"""(function(){
function utcToday(){return new Date().toISOString().slice(0,10)}
function pick(d,day){var s=d.schedule&&d.schedule.days,i=s&&Object.prototype.hasOwnProperty.call(s,day)?s[day]:null;
if(i===null||i===undefined){var n=d.maxims.length,t=Math.floor(Date.parse(day+"T00:00:00Z")/86400000);i=((t%n)+n)%n}
return d.maxims[i]}
function el(tag,cls,text){var e=document.createElement(tag);if(cls)e.className=cls;if(text!=null)e.textContent=text;return e}
function link(href,text){var a=el("a",null,text);a.href=href;a.target="_blank";a.rel="noopener";return a}
function render(root,d,e,day,site){var c=el("div","m42");c.setAttribute("data-date",day);
c.appendChild(el("p","lbl","Maxim of the day \u00b7 "+day));
var h=el("p","mx");h.appendChild(link(e.url,e.maxim));c.appendChild(h);
var q=el("blockquote");q.appendChild(el("span",null,"\u201c"+e.quote.text+"\u201d"));c.appendChild(q);
c.appendChild(el("p","cite","\u2014 "+e.quote.thinker+", "+e.quote.work));
var f=el("p","ft");f.appendChild(link(e.url,"Read the sources \u2192"));f.appendChild(document.createTextNode(" \u00b7 "));
f.appendChild(link(site,"42 Maxims"));c.appendChild(f);root.appendChild(c)}
window.Maxims42Daily={utcToday:utcToday,pick:pick,render:render};})();"""


def widget_js():
    return ("/* 42 Maxims daily widget. https://42maxims.com/anywhere/  No cookies, no tracking, no dependencies.\n"
            "   Usage: <script src=\"https://42maxims.com/widget.js\" async></script>\n"
            "   Optional on the script tag: data-theme=\"light|dark\", data-target=\"<element id>\". */\n"
            + DAILY_JS + "\n"
            + "(function(){var s=document.currentScript;if(!s)return;var site=new URL(s.src).origin;"
            "var host=s.getAttribute('data-target')&&document.getElementById(s.getAttribute('data-target'));"
            "if(!host){host=document.createElement('div');s.parentNode.insertBefore(host,s.nextSibling)}"
            "var root=host.attachShadow?host.attachShadow({mode:'open'}):host;var st=document.createElement('style');"
            "st.textContent=" + json.dumps(DAILY_CSS) + ";root.appendChild(st);"
            "var theme=s.getAttribute('data-theme');"
            "fetch(site+'/daily.json').then(function(r){return r.json()}).then(function(d){"
            "var day=window.Maxims42Daily.utcToday();window.Maxims42Daily.render(root,d,window.Maxims42Daily.pick(d,day),day,site+'/');"
            "var c=root.querySelector('.m42');if(c&&(theme==='light'||theme==='dark'))c.classList.add(theme);"
            "}).catch(function(){var p=document.createElement('p');p.appendChild(document.createTextNode('Maxim of the day: '));"
            "var a=document.createElement('a');a.href=site+'/maxim-of-the-day/';a.textContent='42maxims.com';p.appendChild(a);root.appendChild(p)});})();\n")


def write_widgets():
    write("widget.js", widget_js())
    embed = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light dark"><meta name="robots" content="noindex,follow">
<title>Maxim of the Day — {SITE_NAME}</title><link rel="canonical" href="{SITE_URL}/maxim-of-the-day/">
<style>html,body{{margin:0;padding:0;background:transparent}}#m42{{padding:2px}}</style></head><body>
<div id="m42"><p style="font:16px Georgia,serif;padding:1rem"><a href="{SITE_URL}/maxim-of-the-day/" target="_blank" rel="noopener">Maxim of the day — {SITE_NAME}</a></p></div>
<script>{DAILY_JS}</script>
<script>(function(){{var t=new URLSearchParams(location.search).get("theme");
fetch("/daily.json").then(function(r){{return r.json()}}).then(function(d){{var root=document.getElementById("m42"),day=Maxims42Daily.utcToday();
root.textContent="";var st=document.createElement("style");st.textContent={json.dumps(DAILY_CSS.replace(':host{all:initial;display:block}', ''))};root.appendChild(st);
Maxims42Daily.render(root,d,Maxims42Daily.pick(d,day),day,"{SITE_URL}/");var c=root.querySelector(".m42");
if(c&&(t==="light"||t==="dark"))c.classList.add(t);c&&(c.style.maxWidth="none");}}).catch(function(){{}});}})();</script>
</body></html>"""
    write("embed/index.html", embed)

    snip_js = f'<script src="{SITE_URL}/widget.js" async></script>'
    snip_if = (f'<iframe src="{SITE_URL}/embed/" title="Maxim of the day from {SITE_NAME}" width="100%" height="260" '
               'style="border:0;max-width:36rem" loading="lazy"></iframe>')
    body = f"""<h1>Use 42 Maxims anywhere</h1>
<p class="lede">Show the <a href="../maxim-of-the-day/">maxim of the day</a> on your own site, blog or feed reader. It is the same maxim for everyone and changes at midnight UTC.</p>
<h2>Widget (one script tag)</h2>
<p>Paste this where the maxim should appear:</p>
<pre><code>{esc(snip_js)}</code></pre>
<p>To choose the spot yourself, give an element an id and point the script at it with <code>data-target</code>. Add <code>data-theme="light"</code> or <code>data-theme="dark"</code> to fix the colours; otherwise the widget follows the visitor's light or dark setting.</p>
<pre><code>{esc('<div id="maxim"></div>' + chr(10) + '<script src="' + SITE_URL + '/widget.js" data-target="maxim" data-theme="dark" async></script>')}</code></pre>
<h2>Embed (iframe)</h2>
<p>If your site builder allows iframes but not scripts:</p>
<pre><code>{esc(snip_if)}</code></pre>
<p>Add <code>?theme=light</code> or <code>?theme=dark</code> to the iframe address to fix the colours.</p>
<h2>Feeds</h2>
<ul>
<li><a href="../feed.xml">feed.xml</a>: RSS 2.0 feed of the daily maxims for the past year, newest first. Subscribe in any feed reader.</li>
<li><a href="../daily.json">daily.json</a>: today's maxim and a schedule of dates to maxims, for apps and scripts. Pick the entry for today's UTC date from <code>schedule.days</code>.</li>
</ul>
<h2>How the daily maxim is chosen</h2>
<p class="note">The maxims that are not on hold and have a verified quote are sorted by slug. The maxim for a UTC date is the one at position (days since 1 January 1970) modulo the length of that list, the same rule as the <a href="../maxim-of-the-day/">Maxim of the Day</a> page. Adding a maxim changes the list, so <code>daily.json</code> also carries a schedule fixed at the last build.</p>
<p class="note">The widget and embed load only <code>daily.json</code> from this site. They set no cookies, use no tracking and load nothing from third parties. Our own writing is licensed <a href="{LICENSE_URL}">CC BY-SA 4.0</a>; please keep the link back to the maxim page.</p>"""
    write("anywhere/index.html", page(f"Use {SITE_NAME} anywhere — {SITE_NAME}", body, 1, "anywhere/",
          "Put the 42 Maxims maxim of the day on your site with a widget or iframe, or follow it by RSS or JSON feed.", crumbs=[]))

write_daily()
write_widgets()
i18n.build(types.SimpleNamespace(**globals()))  # /<lang>/ mirrors of the main pages (SPEC §3.5); adds to SITEMAP
write("style.css", CSS + "\n" + i18n.font_face_css())  # @font-face only for font files that exist (fonts/, SPEC §3.5)
write("404.html", page("Not found — 42 Maxims", "<h1>Page not found</h1><p>That page isn't here. <a href='/'>Back to The 42</a>.</p>", 0))
write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
      + "".join(f"<url><loc>{SITE_URL}/{p}</loc></url>\n" for p in sorted(SITEMAP)) + "</urlset>\n")
write("CNAME", CUSTOM_DOMAIN)
if not re.fullmatch(r"[0-9a-f]{32}", INDEXNOW_KEY):
    raise ValueError(f"INDEXNOW_KEY must be 32 lowercase hex characters, got {INDEXNOW_KEY!r}")
write(f"{INDEXNOW_KEY}.txt", INDEXNOW_KEY)  # IndexNow key file: proves we own the host
# ---- robots.txt (AI crawlers welcome, named so the intent is explicit) and llms.txt / llms-full.txt (llmstxt.org) ----
AI_CRAWLERS = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User", "PerplexityBot", "Perplexity-User",
               "Google-Extended", "Applebot-Extended", "CCBot"]
write("robots.txt", "User-agent: *\nAllow: /\n\n# AI search and assistant crawlers are welcome: the content is CC BY-SA 4.0 and built to be cited.\n"
      + "".join(f"User-agent: {b}\n" for b in AI_CRAWLERS) + f"Allow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n")


def md_line(c):
    b = BD[c["slug"]]
    return f'- [{c["maxim"]}]({SITE_URL}/maxims/{c["slug"]}/): {plural(b["traditions"], "tradition")}, {plural(len(quotes_by.get(c["slug"], [])), "quote")}'


ABOUT_MD = ("42 Maxims collects short rules for life that recur across religions, philosophies and periods. Every maxim lists exact quotes, "
            "each with its voice, work and locus (chapter, verse or page), translation, tradition, period and a verification label "
            "(verified, probable, disputed, unverified, misattributed). Maxims are ranked by Moral Rank, which measures how widely and "
            "independently traditions arrived at an idea (convergence, not truth or moral worth); ranks shift as sources are added.")
CITE_MD = ("When citing, link the maxim page and quote the wording exactly as shown there, with its source. Treat `probable` quotes as "
           "checked only against a secondary source, and do not attribute `unverified` or `misattributed` quotes to the people they are popularly credited to. "
           "The project's own writing and data are CC BY-SA 4.0; quotes remain the property of their authors and translators.")
llms = (f"# {SITE_NAME}\n\n> {ABOUT_MD}\n\n{CITE_MD}\n\n## Data\n\n"
        + "".join(f"- [{f}]({SITE_URL}/{f}): {d}\n" for f, d in DATA_FILES)
        + f"- [llms-full.txt]({SITE_URL}/llms-full.txt): every maxim with all its quotes and citations as plain text\n\n## Key pages\n\n"
        f"- [The 42]({SITE_URL}/): the 42 highest-ranked maxims, then Emerging\n- [Method]({SITE_URL}/method/): how Moral Rank and verification labels work\n"
        f"- [Formal proofs]({SITE_URL}/formal/): Lean 4 proofs about the ranking procedure, and a small logical model of {len(FORMAL_MAXIMS)} person-to-person maxims (logical structure, not moral truth; theorem list: {SITE_URL}/lean/theorems.json)\n"
        f"- [For AI builders](https://github.com/42maxims/maxims-for-ai): the same data as JSON, CSV and Markdown with stable IDs, plus AI behaviour specs and evaluation scenarios for every maxim (generated from this site; convergence, not moral truth)\n"
        f"- [Themes]({SITE_URL}/themes/): maxims grouped by topic\n- [Traditions]({SITE_URL}/traditions/): the maxims each tradition supports\n"
        f"- [Voices]({SITE_URL}/voices/) and [Sources]({SITE_URL}/sources/): who said it and which work it is from\n\n## The 42\n\n"
        + "\n".join(md_line(c) for c in main) + "\n\n## Themes\n\n"
        + "\n".join(f'- [{th["title"]}]({SITE_URL}/themes/{k}/)' for k, th in THEMES.items())
        + "\n\n## Optional\n\n" + "\n".join(md_line(c) + " (Emerging)" for c in emerging) + "\n")
write("llms.txt", llms)


def full_quote(q):
    src = f' Read it at: {q["source"]}' if q["source"] else " No source yet."
    tr = f' Translation: {q["translation"]}.' if q.get("translation") else ""
    return (f'- "{q["text"]}" — {q["thinker"]}, {q["work"]}. {TR[q["tradition"]]["name"]}; {ERA_LABEL[q["era"]]}; '
            f'relation: {q["rel"]}; {VER_LABEL[q["ver"]].lower()}.{tr}{src}')


def full_book(bk):
    parts = [f'{bk["title"]}' + (f' ({book_year(bk["year"])})' if "year" in bk else "") + f', {bk["author"]}']
    parts += [bk[k] for k in ("where", "translation") if bk.get(k)]
    return f'- {"; ".join(parts)}.' + (f' {bk["why"]}' if bk.get("why") else "") + (f' {bk["url"]}' if bk.get("url") else "")


full = (f"# {SITE_NAME}: every maxim and quote\n\n> {ABOUT_MD}\n\n{CITE_MD}\n\nMaxims appear in Moral Rank order (The 42 first, then Emerging). "
        f"The ranking procedure is formally checked in Lean 4 ({SITE_URL}/formal/); that checks the procedure, not the truth of any maxim.\n")
for c in main + emerging:
    qs = quotes_by.get(c["slug"], [])
    full += (f'\n## {c["maxim"]}\n\n{SITE_URL}/maxims/{c["slug"]}/ · Moral Rank {MR[c["slug"]]:.1f} · {plural(BD[c["slug"]]["traditions"], "tradition")}'
             + (" · The 42" if c in main else " · Emerging") + f'\n\n{c["summary"]}\n\n' + "\n".join(full_quote(q) for q in qs) + "\n"
             + ("\nGo deeper (further reading, not evidence):\n" + "\n".join(full_book(bk) for bk in c["books"]) + "\n" if c.get("books") else ""))
write("llms-full.txt", full)

# Write the installable-app files last so the cache version covers every generated page and asset.
write("manifest.webmanifest", json.dumps(PWA_MANIFEST, ensure_ascii=False, indent=2) + "\n")
_icon_source = os.path.join(ROOT, "tools", "icons")
if os.path.isdir(_icon_source):  # partial copies used by some build tests contain only source data
    for _icon in PWA_ICONS:
        _dest = os.path.join(ROOT, _icon)
        os.makedirs(os.path.dirname(_dest), exist_ok=True)
        shutil.copyfile(os.path.join(_icon_source, _icon), _dest)

PWA_SW = r'''// Generated by build.py. Same-origin caching only.
const PREFIX = "42maxims-";
const VERSION = "__VERSION__";
const PAGES = PREFIX + "pages-" + VERSION;
const ASSETS = PREFIX + "assets-" + VERSION;
const PRECACHE = ["/style.css", "/manifest.webmanifest", "/icons/icon-192.png", "/icons/icon-512.png", "/icons/icon-maskable-512.png", "/apple-touch-icon.png", "/"];
const LANGS = __LANGS__;

function cacheable(response, kind) {
  if (!response || response.status !== 200 || response.type !== "basic" || response.redirected) return false;
  const type = response.headers.get("content-type") || "";
  return kind === "html" ? type.includes("text/html") : !type.includes("text/html");
}

function keyFor(url) {
  return url.origin + url.pathname + url.search;
}

// Serialize writes so deleting and rewriting keeps the least recently saved entries first.
let writes = Promise.resolve();
function save(name, key, response, limit) {
  const copy = response.clone();
  writes = writes.then(async () => {
    const cache = await caches.open(name);
    await cache.delete(key);
    await cache.put(key, copy);
    const keys = await cache.keys();
    for (let i = 0; i < keys.length - limit; i++) await cache.delete(keys[i]);
  }).catch(() => {}); // Storage may be full or disabled; the network response still works.
  return writes;
}

self.addEventListener("install", event => {
  event.waitUntil((async () => {
    const pages = await caches.open(PAGES);
    const assets = await caches.open(ASSETS);
    await Promise.all(PRECACHE.map(async path => {
      const response = await fetch(new Request(path, {cache: "reload"}));
      const html = path === "/";
      if (!cacheable(response, html ? "html" : "asset")) throw new Error("Could not precache " + path);
      await (html ? pages : assets).put(new URL(path, self.location.origin).href, response);
    }));
    await self.skipWaiting();
  })());
});

self.addEventListener("activate", event => {
  event.waitUntil((async () => {
    const keys = await caches.keys();
    for (const name of keys.filter(k => k.startsWith(PREFIX) && k !== PAGES && k !== ASSETS)) {
      try {
        // Keep previously read pages available as offline fallbacks; online visits always fetch fresh HTML.
        const previous = await caches.open(name);
        const isPages = name.startsWith(PREFIX + "pages-");
        const current = await caches.open(isPages ? PAGES : ASSETS);
        for (const request of await previous.keys()) {
          if (!isPages && !new URL(request.url).pathname.startsWith("/fonts/")) continue;
          if (!(await current.match(request))) {
            const response = await previous.match(request);
            if (response) await current.put(request, response);
          }
        }
        const entries = await current.keys();
        const limit = isPages ? 120 : 80;
        for (let i = entries.length - 1; i >= limit; i--) await current.delete(entries[i]);
      } catch (_) {}
      await caches.delete(name);
    }
    await self.clients.claim();
  })());
});

async function offlinePage(url) {
  try {
    const cache = await caches.open(PAGES);
    const exact = await cache.match(keyFor(url));
    if (exact) return exact;
    const plain = new URL(url.pathname, url.origin);
    const withoutQuery = await cache.match(plain.href);
    if (withoutQuery) return withoutQuery;
    if (plain.pathname.endsWith("/index.html") || !plain.pathname.endsWith("/") && !/\.[^/]+$/.test(plain.pathname)) {
      plain.pathname = plain.pathname.endsWith("/index.html") ? plain.pathname.slice(0, -"index.html".length) : plain.pathname + "/";
      const normalized = await cache.match(plain.href);
      if (normalized) return normalized;
    }
    // Redirect so the fallback page's relative links and stylesheet resolve correctly.
    const lang = url.pathname.split("/")[1];
    const candidates = [];
    if (LANGS.includes(lang)) candidates.push("/" + lang + "/");
    candidates.push("/");
    for (const path of candidates) {
      const home = new URL(path, self.location.origin).href;
      if (await cache.match(home)) return Response.redirect(home, 302);
    }
    const keys = await cache.keys();
    if (keys.length) return Response.redirect(keys[keys.length - 1].url, 302);
  } catch (_) {}
  return new Response("<!doctype html><html lang=\"en\"><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>42 Maxims</title><p>You are offline. Connect to the internet and try again.</p></html>",
    {status: 503, headers: {"Content-Type": "text/html; charset=utf-8"}});
}

function navigation(event, url) {
  let done;
  event.waitUntil(new Promise(resolve => { done = resolve; }));
  event.respondWith((async () => {
    let response;
    try {
      // Bypass stale HTTP cache entries when the network is available.
      response = await fetch(event.request.url, {cache: "no-cache", credentials: "same-origin", redirect: "manual"});
    } catch (_) {
      try {
        return await offlinePage(url);
      } finally {
        done();
      }
    }
    if (cacheable(response, "html")) {
      save(PAGES, keyFor(url), response, 120).then(done, done);
    } else {
      done();
    }
    return response;
  })());
}

function staticAsset(event, url) {
  let done;
  event.waitUntil(new Promise(resolve => { done = resolve; }));
  event.respondWith((async () => {
    try {
      const key = keyFor(url);
      try {
        const cache = await caches.open(ASSETS);
        const cached = await cache.match(key);
        if (cached) return cached;
      } catch (_) {}
      const response = await fetch(event.request);
      if (cacheable(response, "asset")) await save(ASSETS, key, response, 80);
      return response;
    } finally {
      done();
    }
  })());
}

self.addEventListener("fetch", event => {
  const request = event.request;
  if (request.method !== "GET" || request.headers.has("range")) return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname === "/sw.js" || url.pathname === "/widget.js" || url.pathname === "/embed" || url.pathname.startsWith("/embed/")) return;

  if (request.mode === "navigate") {
    const last = url.pathname.split("/").pop();
    if (last.includes(".") && !last.endsWith(".html")) return;
    navigation(event, url);
    return;
  }
  if (url.pathname === "/style.css" || url.pathname.startsWith("/icons/") ||
      url.pathname.startsWith("/fonts/") || url.pathname === "/apple-touch-icon.png" ||
      url.pathname === "/favicon.ico") {
    staticAsset(event, url);
  }
});

// The first page is loaded before the service worker controls it; save it for offline use.
self.addEventListener("message", event => {
  const data = event.data;
  if (!data || data.type !== "cache-page" || typeof data.url !== "string") return;
  event.waitUntil((async () => {
    try {
      const url = new URL(data.url);
      url.hash = "";
      if (url.origin !== self.location.origin || url.pathname.startsWith("/embed")) return;
      const response = await fetch(url.href, {cache: "no-cache"});
      if (cacheable(response, "html")) await save(PAGES, keyFor(url), response, 120);
    } catch (_) {}
  })());
});
'''
PWA_SW = PWA_SW.replace("__LANGS__", json.dumps(i18n.LANGS))
_hash = hashlib.sha256(PWA_SW.encode("utf-8"))
_font_dir = os.path.join(ROOT, "fonts")
_font_files = ["fonts/" + f for f in os.listdir(_font_dir) if f.endswith(".woff2")] if os.path.isdir(_font_dir) else []
for _rel in sorted(PWA_WRITTEN | set(PWA_ICONS) | set(_font_files)):
    _p = os.path.join(ROOT, _rel)
    if os.path.isfile(_p):
        with open(_p, "rb") as _f:
            _hash.update(_rel.encode("utf-8") + bytes([0]) + hashlib.sha256(_f.read()).digest())
write("sw.js", PWA_SW.replace("__VERSION__", _hash.hexdigest()[:12]))

print("built", len(D["concepts"]), "maxims,", len(VOICES), "voices,", len(SOURCES), "sources")
