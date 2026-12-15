# 42 Maxims: Product & Build Spec

**Owner:** the project owner (anonymous) · **Maintainer identity:** Max Ims (GitHub `42maxims`) · **Operator:** the maintainer bot, briefing Claude Code
**Repo:** `42maxims/42maxims.github.io` · **Live:** https://42maxims.com · **Status:** v0.2, rewritten to match the site as built (2026-10-14)
**Working name:** 42 Maxims. "42" is the brand and the size of the main list (The 42), not a limit on the catalogue.

Throughout this spec, **[Built]** marks what exists on the live site today and **[Planned]** marks the long-term vision. Where the built site differs from an earlier plan, the built version is described and the plan is kept as [Planned].

---

## 1. What we're building

42 Maxims is a published, sourced collection of the rules for living that humanity keeps rediscovering. Each **maxim** (a short core rule such as "Treat others as you would wish to be treated") gathers **quotes** from philosophers, thinkers, religious and wisdom texts, and popular sayings that express it. Many quotes from different traditions and periods point to the same maxim.

Each quote has:
- its exact wording (never paraphrased; a paraphrase must say so) [Built],
- a translator or translation note where needed [Built],
- a precise source (work, chapter, verse) and a URL where the wording can be read [Built],
- an honest verification label [Built],
- links to its **voice** (who said it) and **source** (which work it is from) [Built],
- a short plain-English explanation of its own [Planned].

The headline view is **The 42**: the 42 highest-ranked maxims by **Moral Rank**, a score that rewards broad, independent agreement across thinkers, traditions and time periods more than a raw count of quotes.

The long-term feel is a mix of Wikipedia (sourced, neutral, readable), Obsidian (backlinks and a local graph on every page) and a published mind map you can explore. Today the site is the sourced, neutral, readable part; the graph is [Planned].

**Why agents do the work:** an earlier attempt to do this by hand in Obsidian took too much manual effort. In this version, agents find, source, verify and cluster quotes, and the project owner stays the editor, approving new maxims, merges and scoring changes through GitHub pull requests.

### Primary user journey (SEO entry)
1. A visitor searches for a quote, e.g. *"what you do not want done to yourself, do not do to others"*.
2. [Built] They land on the **maxim page** that holds it (the Golden Rule), with the seed expression on top, all related expressions below, each with its source, label, voice and work.
3. [Built] From there they move **across** to Voice and Source pages, or **back** to The 42.
4. [Built] Theme and Tradition pages as further entry points (searches like "Buddhist rules for life" or "what religions say about anger").
5. [Planned] Dedicated per-quote pages, a graph view, and "a maxim a week" signup.

---

## 2. Goals & success metrics [Planned targets]

| Goal | Metric | Target (≈3 months after launch) |
|---|---|---|
| Trustworthy | % of published quotes `verified` with a primary-source citation | ≥ 90% (rest clearly labelled) |
| Trustworthy | Misattributions published as genuine | 0 (misattributions are labelled `misattributed`) |
| Findable | Indexed pages in Google Search Console | ≥ 150 |
| Findable | Organic clicks per month | 1,000 (directional) |
| Engaging | % of visits that open a second page | ≥ 25% |
| Audience | Newsletter subscribers | 500 |
| Low-touch | Owner review time per week | ≤ 2 h; PRs reviewable in < 10 min each |
| Pipeline quality | % of agent-proposed quote→maxim links accepted unchanged | ≥ 70% |

**Non-goals for now:** user accounts, comments, in-site submissions (contributions come as GitHub issues/PRs), mobile app. (Translated versions in nine languages exist since Dec 2026, §3.5.)

---

## 3. Pages and features

### 3.1 Built
1. **The 42** (`/`): a short introduction, then a table of the 42 highest-ranked qualifying maxims. Each row shows rank, maxim, Moral Rank and small chips (quotes, voices, traditions, periods).
   - **Qualifying** means supported by at least two distinct traditions with a quote that scores above zero, and not on hold.
   - **Hold flag:** a maxim can carry `"hold": "<reason>"` in `data/maxims.json`. It is kept out of The 42, and its page shows "On hold for The 42" with the reason (e.g. when the second tradition's quote is too loose a match and a closer source is still being sought).
   - **Emerging:** every other maxim, ranked by score: those that just missed the top 42, those with only one tradition so far, and those on hold. Each Emerging row carries a reason chip ("ranked just below the top 42", "awaiting a second tradition" or "awaiting a stronger second source").
2. **Maxim page** (`/maxims/<slug>/`):
   - the maxim;
   - the **seed** expression at the top: the quote from the oldest time period, then the best-verified one; the concept's `"seed": <index>` overrides the choice;
   - a short warm summary in our own words, and the hold note if any;
   - an optional **story** (heading "Story", after the summary and hold note, before Other voices; the heading and first paragraph show as a teaser and the rest sits in a native "Read the full story" disclosure, with no JavaScript, so the full text stays in the HTML for crawlers while the page stays short on a phone): 300–500 words of plain, warm prose that explains the idea, shows how different traditions arrive at it and ends with a practical takeaway. It is written so that a cut of it can serve as the script for a 45–60 second video. Stories are display-only (they never affect Moral Rank) and are new content that the project owner approves before it merges (DECISIONS.md). Rules are in §4.1;
   - **Other voices** (formerly "Related expressions"): a scrolling list of all other quotes, each with voice, work, tradition, period, relation, verification label and source link. One quote per tradition shows (its strongest); the rest of that tradition fold under a native "More from <tradition> (N)" disclosure (the seed's tradition folds all its others, since the seed already shows it). Display only;
   - **Score**: Moral Rank and the evidence equation with this maxim's numbers filled in, plus a link to the Method page (no long explanation on the maxim page);
   - **Go deeper** (optional): books that teach how to live the maxim (title, author, optional chapter, a 1–2 sentence note in our own words, and a "Read free ↗" link to a public-domain text or "More info ↗" to Open Library), then any plain links. Display only; books never affect Moral Rank.
3. **Voices** (`/voices/` and `/voices/<slug>/`): who said it. Kind (person, collective, scripture, traditional or legendary figure), dates, tradition, period, a 2–3 sentence factual summary, references, a caution note when `confidence` is `thin` or `uncertain`, and every quote by that voice.
4. **Sources** (`/sources/<slug>/` and `/sources/`): which work it is from. One source per book whatever the chapter or translation (each Bible book, each hadith or Pali collection, each Plato dialogue is one source). Same layout as voices, plus a link to the source's voice.
5. **Method** (`/method/`): the Moral Rank equation, a plain-words bullet for each term, the time periods with dates, the verification-label legend, and the translation policy. It links to the formal proofs.
5a. **Formal proofs** (`/formal/`): plain-English summary of the Lean 4 formalization (see section 5.6), with every theorem linked to its source line on GitHub, and a disclaimer that it formalizes logical structure, not moral truth. Maxims in the deontic model carry a small "Formalized in Lean" link under their score.
6. **About** (`/about/`): what the project is, how to contribute, licence.
7. **Themes** (`/themes/` and `/themes/<slug>/`): a small, hand-curated set of topics (anger and conflict, speech, kindness, justice, work, contentment, family and community, worry and calm, humility, hardship and mortality) defined in `data/themes.json` (theme slug → `title`, `intro`, `maxims`). Each page has an intro in our own words, then every listed maxim strongest-supported first with one sample quote (its seed) and full citation. A maxim may sit in several themes; maxim pages link back to their themes. Themes stay honest: a theme is only added when the maxims on it really address it, and intros make no claims the quotes don't support.
8. **Traditions** (`/traditions/` and `/traditions/<slug>/`): every tradition with at least one quote, the maxims it supports (strongest-supported first, with that tradition's strongest quote for each) and its `derives_from` note. Pages for traditions supporting fewer than 2 maxims are `noindex` until they fill out. Tradition names on maxim pages link here.
9. 404 page; light and dark colour schemes; serif reading typography.
10. **Maxim of the Day** (`/maxim-of-the-day/`): one maxim a day, the same for everyone, changing at midnight UTC. Rotation: the maxims not on hold that have a verified quote, sorted by slug; the maxim for a UTC date is the one at index (whole days since 1970-01-01) mod (list length).
11. **Daily maxim outside the site** (see §3.3): `/daily.json`, `/feed.xml` (RSS 2.0), `/widget.js`, `/embed/` and `/anywhere/`, linked from the footer and discoverable through an RSS `<link>` tag on every page.

### 3.3 Daily maxim outside the site [Built]
- **Rotation:** the same as the Maxim of the Day page (§3.1 item 10), so the page, the feeds and the widgets always agree on a given UTC date. It is not limited to The 42: Emerging maxims with a verified quote are included. Adding or removing a maxim changes the list length and so shifts which maxim falls on later dates.
- **`/daily.json`:** `maxims` (the rotation list, in slug order, each with its maxim, page URL and one verified quote with attribution), `rotation` (the rule), and `schedule.days`, a map from UTC date (YYYY-MM-DD) to an index into `maxims`, from one year before to three years after the fixed anchor date `DAILY_FROM` in `build.py`. Clients look up today's UTC date in `schedule.days`; outside the schedule they can fall back to the rule. The file holds no build timestamp, so the committed output does not change from one day to the next and CI's "committed output matches build" check stays valid.
- **`/feed.xml`:** RSS 2.0, one item per day for the year up to `DAILY_FROM`, newest first, each titled with its date and maxim and carrying the quote, attribution and a link to the maxim page. No future-dated items. Every page has an RSS alternate link tag.
- **`/widget.js`:** a standalone script for other sites: `<script src="https://42maxims.com/widget.js" async></script>`. It renders today's maxim, the quote with attribution and links back, inside a shadow root so host styles do not leak in. Optional `data-target="<id>"` and `data-theme="light|dark"`; otherwise it follows `prefers-color-scheme`. It picks the day client-side from `daily.json`.
- **`/embed/`:** the same card as an iframe page (noindex, no analytics), with `?theme=light|dark`.
- **`/anywhere/`:** "Use 42 Maxims anywhere", with copy-paste snippets, the feed URLs and the rotation rule. Linked from the footer.
- No cookies, tracking or third-party requests in the widget or embed. No scheduled rebuild: the schedule covers three years ahead, and every content change rebuilds it.
- Checks: `scripts/validate.py` checks the generated daily files when present; `tests/test_daily_feeds.py`.

### 3.4 Data for AI builders [Built]
- **Separate repo:** [42maxims/maxims-for-ai](https://github.com/42maxims/maxims-for-ai), "an open, evidence-based moral knowledge base and benchmark for AI builders". It has three layers: evidence (maxims, quotes, traditions, provenance), formalisation (the ranking method and `lean/theorems.json`, pointing back to this repo's `lean/`) and application (an AI behaviour spec per maxim and an evaluation benchmark). The site stays people-focused: it links to the repo only from the footer ("For AI builders"), a short section on `/method/` and one line in `llms.txt`.
- **Single source of truth:** this repo. `scripts/export_ai.py --out <maxims-for-ai checkout>` writes `data/maxims.json`, `data/maxims.csv`, `data/quotes.csv`, `data/maxims/<slug>.md`, `data/export.json` and a byte copy of `lean/theorems.json`. It uses `scoring.py` and the same ordering and The 42 rule as `build.py`, adds stable quote IDs (hash of maxim, voice and text) and a licence class derived from each quote's `translation` note, and records the site commit. Output is deterministic; the other repo's CI re-runs the export at the recorded commit and fails on any difference. Hand-written specs and evals live only in the other repo.
- **Sync:** manual, with no tokens: after content changes, run the export into a checkout of maxims-for-ai, then its `scripts/render.py` and `scripts/check.py`, and open a PR there. A weekly read-only workflow in that repo fails when its data falls behind this repo's master.
- Checks: `tests/test_export_ai.py` (counts, scores, The 42, licences, determinism, and the footer, Method and `llms.txt` links).

### 3.5 Translations: ten languages including English [Built]
English is canonical at the site root. Nine translated mirrors of the main pages, built by `i18n.py` (called from `build.py`): `/es/` Spanish, `/fr/` French, `/de/` German, `/pt/` Portuguese (Brazilian), `/ru/` Russian, `/zh/` Simplified Chinese, `/ja/` Japanese, `/hi/` Hindi and `/ar/` Arabic. `i18n.LANGUAGES` is the single list of languages (URL key, `lang`/`hreflang`/`inLanguage` code, `og:locale`, endonym, in menu order); `build.py`, `scripts/validate.py`, `scripts/fetch_bible_pd.py`, `scripts/subset_fonts.py` and the tests read it.
- **Pages covered in every language:** home (The 42 and Emerging), every maxim page, the themes index and every theme page, the traditions index and every tradition page that has quotes, Method, About, Formal proofs (prose translated; theorem statements and Lean assumptions stay in English, marked `lang="en"`), Use 42 Maxims anywhere (intro and headings; snippets unchanged) and Maxim of the Day, plus **the Voices and Sources index pages and one page per voice and per source** (every item of the main nav exists in every language, so a nav link or language-menu choice on a translated page never drops the reader into English or home; names of people and titles of works stay as they are, marked `lang="en"`; summaries, dates, kinds and headings are translated). **English only:** the 404 page, `/embed/`, `daily.json`, `feed.xml`, `widget.js`, `llms.txt` and `llms-full.txt`. Maxim pages in other languages keep the score and folds but show video clips and Go deeper books only on the English page (a line links to it).
- **Data:** `data/i18n/ui.json` (interface strings; every key has all ten columns `en`, `es`, `fr`, `de`, `pt`, `ru`, `zh`, `ja`, `hi`, `ar`, with `{placeholders}`, the same HTML tags as `en` and `one|other` plural forms), `data/i18n/<lang>.json` (`maxims`: slug → `maxim`, `summary`, optional `story`; `themes`: slug → `title`, `intro`; `traditions`: key → name; `voices` and `sources`: slug → `summary`, `dates` and, where the English entry has one, `verification`) and `data/i18n/bible.json` (public-domain Bible text, below). Every concept, theme, tradition, voice and source must be translated in all nine languages (`validate.py` fails otherwise); a story is optional per language until it is translated, and the page then links to the English story.
- **Plurals:** the `one|other` form is used for every language: the first form for exactly 1, the second otherwise. Languages with more plural forms (Russian, Arabic) word the second form so that it reads for any count (e.g. a label before the number). This is a deliberate simplification.
- **Generated wording:** lists the code writes (voices of a tradition, parent traditions) use the language's own separators: "A、B和C" (zh), "A、BとC" (ja), "A، B، وC" (ar: comma-separated, و joined to the last item, or "و X" with a space before a Latin-script name), and "A, B <and> C" otherwise. Names the code quotes use „ “ (de), « » (es, pt, ru, ar), « » with no-break spaces (fr), “ ” (zh, hi) and 「 」 (ja). French spacing rules are applied to French text.
- **Quotes are never translated by us.** Every quote shows its verified English text, marked `lang="en"` and labelled in the page language ("Texto inglés verificado"). For KJV Bible quotes only, the page may also show the whole verse(s) in a published public-domain translation: currently Reina-Valera 1909 (es), Louis Segond 1910 (fr) and the Chinese Union Version 1919 in simplified characters (zh), fetched from Bible Gateway by `scripts/fetch_bible_pd.py` with the URL recorded, and cross-checked for es and fr against getbible.net; a verse where the two disagree is left out (English only). `fetch_bible_pd.py` keeps a list of candidate editions per language (`VERSIONS`); Arabic Van Dyck 1865 (ar), Lutherbibel 1912 (de) and the Synodal translation 1876 (ru) come from eBible.org's public-domain texts via `scripts/fetch_bible_ebible.py`, cross-checked against getbible.net or bibel-online.net; pt, ja and hi have no public-domain edition whose status and text could both be confirmed, so those pages show the verified English only. Allowed source hosts for a verse are Bible Gateway, getbible.net, eBible.org and Wikisource (https). Inside translated text, anything in quotation marks (“ ”, « », 「 」, 『 』) must be word for word from one of that maxim's verified or probable English quotes or from the public-domain verse text of one of its KJV quotes; our own renderings are paraphrase, outside quotation marks. `validate.py` enforces this (Chinese and Japanese are compared without word spaces; word matching keeps combining marks such as Devanagari vowel signs and Arabic diacritics), and also rejects „ ‚ ‘ ‹ › and reversed pairs such as »…«.
- **Head and chrome:** `<html lang>` is `es`, `fr`, `de`, `pt`, `ru`, `zh-Hans`, `ja`, `hi` or `ar`; `og:locale` is `en_GB`, `es_ES`, `fr_FR`, `de_DE`, `pt_BR`, `ru_RU`, `zh_CN`, `ja_JP`, `hi_IN` or `ar_AR`. Every covered page in every language (English included) has `hreflang` alternates for all ten languages and `x-default` (English), and a self-canonical. Each translated page is in the sitemap. A language menu (`<nav class="langs">` holding a native `<details class="langs-menu">` dropdown: a globe and the current language, opening a list of English, Español, Français, Deutsch, Português, Русский, 中文, 日本語, हिन्दी and العربية, each with its `hreflang` and `lang`) sits in the top-right corner of the header of every page except 404 (top-left on Arabic pages). The list opens below the button, never covers it, and scrolls when the screen is too short. Choosing works without JavaScript (the options are plain links); a few lines of inline script close the menu when any option is chosen (choosing the current language only closes it), on a click outside, on Escape and when the page comes back from the back-forward cache. It works from the keyboard, is labelled ("Language" in the page language) and stays on the brand row on mobile; it links to the same page in each language (every page that has the site chrome has a version in every language; `tests/test_nav_i18n.py` fails if a menu target is missing or points at a home page instead). Translated pages carry a small note that they were translated from the English original with AI assistance, linking to the English page.
- **Right to left (Arabic):** Arabic pages are `<html lang="ar" dir="rtl">` (no `dir` elsewhere). The layout is mirrored by `[dir=rtl]` overrides in the stylesheet: header (brand on the right, language menu and its list in the top-left corner), mobile nav scrolling and fade, rank and score columns, quote and story borders, list indents. Every English element inside an Arabic page (quotes, titles of works, notes) carries `lang="en" dir="ltr"` and is bidi-isolated; the score equation is shown left to right; the brand "42 Maxims" is isolated.
- **Fonts:** Chinese pages use system CJK fonts (Noto Serif SC, Source Han Serif SC, Songti SC, SimSun; PingFang SC, Microsoft YaHei for sans text). Japanese, Hindi and Arabic pages use self-hosted subsets of Noto fonts (SIL OFL 1.1, licence in `fonts/OFL.txt`): Noto Serif JP (then Hiragino Mincho ProN, Yu Mincho, Noto Serif CJK JP; Hiragino Sans, Yu Gothic, Meiryo for sans text), Noto Serif Devanagari (then Tiro Devanagari Hindi, Kohinoor Devanagari, Mangal, Nirmala UI; slightly larger line height) and Noto Naskh Arabic (then Amiri, Geeza Pro, Traditional Arabic, Tahoma; slightly larger type). `scripts/subset_fonts.py` (run by hand, needs fontTools and brotli) subsets each font to the characters its language's data uses plus ASCII, punctuation and the core letters of the script, and writes `fonts/*.woff2`; rerun it after translation changes for ja, hi or ar. The `@font-face` rules (regular weight, `font-display:swap`, a content hash in the URL) are only named by `html:lang(...)` rules, so a browser downloads a font only on pages of its language; a missing file just drops its rule. Italics and small caps are turned off for Chinese, Japanese and Arabic, and letter-spacing for Arabic (it breaks joining). No third-party font requests.
- Translations are AI-assisted and reviewed by the maintainers (labelled on every translated page). The daily feed, widget and embed stay English for now.

### 3.2 Planned
- Per-quote pages (`/quotes/<slug>/`) with original text, translation, explanation (80–250 words), siblings.
- Richer tradition pages: a short factual summary per tradition and influence links drawn as a graph.
- Filters on The 42 (tradition, period) and sort options (most references, most traditions).
- Static search (e.g. Pagefind).
- Graph view (`/graph/`): interactive graph of maxims, quotes, voices and traditions; local graphs on maxim pages.
- **Misattributed** page (`/misattributed/`) collecting the `misattributed` quotes with their true origins.
- References beyond quotes: video clips with start/end times, songs, stories.
- Newsletter signup.

---

## 4. Data model

### 4.1 Built: JSON in `data/`
Git is the database and the audit trail. Generated output (`data/generated/`, all HTML) is never hand-edited.

**`data/maxims.json`**
- `traditions`: `{"<key>": {"name": "...", "derives_from": ["<key>", ...]}}`. `derives_from` records historical influence and is used to discount non-independent evidence (§5).
- `concepts` (maxims): `{"slug", "maxim", "summary", "story"?: "<prose>", "links": [...], "books"?: [...], "seed"?: <int>, "hold"?: "<reason>"}`. `links` are plain URL strings; `books` are Go deeper entries `{"title", "author", "voice"?, "source_id"?, "where"?, "why"?, "rel"?: "core|practice|background", "access"?: "free|buy", "url"?, "translation"?, "year"?}` (AGENTS.md, "Go deeper books").
- `quotes`:
```json
{"concept": "golden-rule", "rel": "expresses|similar|partial|contrasts", "conf": 0.95,
 "ver": "verified|probable|disputed|unverified|misattributed",
 "text": "exact wording from the source", "thinker": "Confucius", "voice": "confucius",
 "tradition": "confucianism", "era": "axial",
 "work": "Analects 15.24, tr. James Legge", "source_id": "analects",
 "translation": "optional: translator/licence, or 'AI-assisted translation'",
 "source": "URL where the exact wording can be read, or \"\""}
```

**Stories (`story` on a concept).** Plain text, paragraphs separated by a blank line, no HTML. `scripts/validate.py` enforces: 250–600 words (aim for 300–500); quoted words appear only in “curly quotes” and each quotation must be word for word inside a `verified` or `probable` quote under the same maxim (use … for a gap), with the paragraph naming who said it or the work; straight double quotes are not allowed, so nothing can pass as an unchecked quotation. No invented anecdotes, dates or history: prefer none, and anything factual must be checkable at a primary or reputable source. Bible text is KJV (it is already what the quotes carry). Modern authors: one short attributed line. `build.py` renders it as `<section class="story">` (the first paragraph, then `<details class="story-more">` with a `<summary>` "Read the full story" holding the other paragraphs; a one-paragraph story has no disclosure; styled with the site's colour variables, so it follows light and dark mode); `tests/test_stories.py` covers the rules and the rendering. The validator checks quotations, not truth, so every story needs the owner's read before merge.

**`data/voices.json`**: `{"<slug>": {"name", "kind": "person|collective|text|legendary", "dates", "tradition", "period", "summary", "confidence": "solid|thin|uncertain", "refs": [...]}}`

**`data/sources.json`**: `{"<slug>": {"title", "voice": "<voice slug> or null", "kind": "book|scripture|talk|article|other", "dates", "tradition", "period", "summary", "confidence", "refs": [...]}}`

Tests fail on unknown slugs, missing fields, empty summaries, or voice/source entries nothing uses. Full contributor rules are in AGENTS.md (agents) and CONTRIBUTING.md; `scripts/validate.py` checks the schema with fix-it messages.

### 4.2 Link relation types
| Link | Relation | Meaning | Weight in score | Status |
|---|---|---|---|---|
| Quote→Maxim | `expresses` | States the maxim directly | 1.0 | Built |
| Quote→Maxim | `similar` | A similar idea in its own terms (default for cross-tradition matches) | 0.7 | Built |
| Quote→Maxim | `partial` | Covers one aspect, or a related principle | 0.4 | Built |
| Quote→Maxim | `contrasts` | Disagrees with or complicates the maxim (shown, not scored) | 0 | Built |
| Tradition→Tradition | `derives_from` | Historical influence, used for independence | n/a | Built |
| Maxim↔Maxim | `refines` / `generalises` | One is a more specific form of the other | 1.0 | Planned |
| Maxim↔Maxim | `complements` | Often found together and mutually supporting | 0.7 | Planned |
| Maxim↔Maxim | `tension` | Pulls against it (e.g. justice vs mercy); shown, no rank | 0 | Planned |

### 4.3 Planned richer model
Later fields from the original plan: original-language text with ISO language code, structured translation licence (`public-domain | cc-by | cc-by-sa | fair-dealing-short | own`), sort year, link `rationale` and `status` (proposed/approved), concept aliases and `merged_from` with redirects, Wikidata IDs for voices and traditions, `data/review-log.jsonl` of editorial decisions, and `graph.json`.

---

## 5. Moral Rank: scoring

Moral Rank answers one question: **how widely, independently and reliably has humanity arrived at this idea?** The score measures convergence, not truth or moral worth. It ranks ideas, never traditions or thinkers. Constants live in `scoring.py` and change only with the project owner's approval.

### 5.1 Evidence score E(c) [Built]
For every quote q linked to maxim c:

```
w_q = ver(q) × rel(link) × conf(link)
ver:  verified 1.0 · probable 0.6 · disputed 0.2 · unverified 0 · misattributed 0
rel:  expresses 1.0 · similar 0.7 · partial 0.4 · contrasts 0
```

| Term | Definition | Why |
|---|---|---|
| **Q** = Σ w_q | Weighted quote count | Raw support, with diminishing returns via log |
| **K** = Σ over voices k of max w_q from k | Each thinker counts once, at their strongest quote | Ten quotes from Seneca are still one Seneca |
| **T** = Σ over traditions t of indep(t) × max w_q in t | Weighted count of independent traditions | Diversity of tradition matters most |
| **R** = number of time periods with at least one quote where w_q ≥ 0.3 | Period spread | Agreement across time |

`indep(t) = 0.5` if any ancestor of t (in `derives_from`) also supports c, otherwise 1.0. The discount does not compound; for example, Christianity next to Judaism counts at half weight.

```
E(c) = ln(1+Q) + √K + 3.0·T + 1.5·R
Moral Rank(c) = 100 × E(c) / max E          # top maxim = 100
```

The site shows only this equation (with the maxim's numbers) on each maxim page and links to the Method page for the plain-words explanation.

### 5.2 Time periods [Built]
Each quote is placed in one period by when it was written or first recorded. The data key is `era`; the site shows the period name with its dates.

| `era` key | Shown as |
|---|---|
| `axial` | Ancient (before 200 BCE) |
| `classical` | Classical (200 BCE – 600 CE) |
| `medieval` | Medieval (600 – 1500) |
| `early-modern` | Early modern (1500 – 1800) |
| `modern` | Modern (1800 – 1950) |
| `contemporary` | Contemporary (1950 – today) |

### 5.3 Graph propagation [Planned]
Once Maxim↔Maxim links exist, build an undirected weighted graph (edge weight = rel × conf, `tension` excluded) and run personalised PageRank with the teleport vector set to normalised evidence:

```
e_c   = E(c) / Σ E
r     = (1 − β)·e + β·Wᵀ r        # W row-normalised edge weights
β     = 0.2                         # 80% evidence, 20% from linked maxims
dangling nodes (no links) redistribute via e
MoralRank(c) = 100 × r_c / max(r)
```

`scoring.moral_rank` already implements this; with no links it reduces to 100 × E / max E, which is what the site shows today. Ties are broken by T, then K.

### 5.4 Worked example (unit-test fixture, `tests/test_scoring.py`) [Built]
**Maxim A: Golden Rule**

| Quote | Thinker | Tradition | Period | ver | rel | conf | w_q |
|---|---|---|---|---|---|---|---|
| Analects 15.24 | Confucius | Confucianism | Ancient | 1.0 | expresses 1.0 | 0.95 | 0.95 |
| Talmud, Shabbat 31a | Hillel | Judaism | Classical | 1.0 | expresses 1.0 | 0.95 | 0.95 |
| Matthew 7:12 | Jesus | Christianity (derives_from Judaism) | Classical | 1.0 | expresses 1.0 | 0.95 | 0.95 |
| Luke 6:31 | Jesus | Christianity | Classical | 1.0 | expresses 1.0 | 0.90 | 0.90 |
| Mahabharata, Anushasana Parva 113.8 | Mahabharata (text) | Hinduism | Ancient | 1.0 | similar 0.7 | 0.90 | 0.63 |
| Isocrates, *Nicocles* 61 | Isocrates | Classical Greek | Ancient | 1.0 | similar 0.7 | 0.90 | 0.63 |
| Kant, *Groundwork* | Kant | Enlightenment (derives_from Greek, Christianity) | Early modern | 1.0 | partial 0.4 | 0.80 | 0.32 |

- Q = **5.33**, ln(6.33) = **1.845**
- K = 0.95 + 0.95 + 0.95 (Luke not counted again) + 0.63 + 0.63 + 0.32 = **4.43**, √K = **2.105**
- T = 0.95 + 0.95 + 0.95×0.5 + 0.63 + 0.63 + 0.32×0.5 = **3.795**, 3T = **11.385**
- R = {Ancient, Classical, Early modern} = **3**, 1.5R = **4.5**
- **E(A) = 19.835**

*(Kant explicitly rejected the Golden Rule as a foundation (Groundwork, footnote at 4:430), hence `partial`.)*

**Maxim B: "Time is the only thing truly ours"**, 7 verified Seneca quotes (all `expresses`, conf 0.9): ln(7.3) = 1.988 · √0.9 = 0.949 · 3T = 2.7 · 1.5R = 1.5 → **E(B) = 7.137**, about 2.8× lower than A because it rests on one voice.

**Propagation example [Planned; not yet a test]:** the A and B evidence values above are unit-tested; this part is illustrative. With C "Do no harm" at E = 12.0 and a `complements` link C↔A (conf 0.9), β = 0.2 gives Moral Rank A 100.0, C 71.8, B 30.8.

### 5.6 Formal checks in Lean 4 [Built]
The `lean/` Lake project (Lean and Mathlib `v4.36.0`) formalizes:
- **The ranking procedure** (issue #21): the evidence score, Moral Rank, the order (higher Moral Rank, then higher T, then higher K, then data-file order) and The 42. It proves their documented properties, and proves by counterexample that the `derives_from` discount can make adding a quote lower E. `lean/scripts/check_against_python.py` checks that the Lean model and `scoring.py` agree on the real data.
- **A deontic prototype** of ten person-to-person maxims: conditional derivations from the golden rule (each with an explicit bridging assumption), conflict results where unconditioned readings contradict each other, and consistency results shown by explicit models.

It checks logical structure, not moral truth. Details: `lean/README.md`, DECISIONS.md.

### 5.5 Guardrails
- [Built] A maxim needs at least 2 traditions with a scoring quote, and no hold flag, to enter The 42; others appear under Emerging.
- [Built] Near-duplicate sayings go under the existing maxim as `similar`/`partial` quotes, not new maxims.
- [Planned] Merge PRs show the before/after diff of The 42.

---

## 6. Respectful framing rule (religious & wisdom texts)

1. **Use "similar idea", never "the same".** Write *"Expresses a similar idea to…"*, *"Echoes…"*, *"Resonates with…"*. Never "X is the same as Y" or "all religions teach…".
2. **Use the tradition's own context first**, then mention parallels; add a "How it differs" note where the difference matters.
3. **Use neutral, descriptive voice.** "In the Gospel of Matthew, Jesus says…", "The Qur'an states…". Don't mock or debunk. Use BCE/CE consistently.
4. **Cite scripture exactly**: book, chapter and verse plus the translation; prefer public-domain translations widely accepted by the tradition.
5. **Never rank traditions or thinkers.** Moral Rank scores ideas only.
6. **Default to `similar`** for cross-tradition links; `expresses` needs a reason and the project owner's confirmation.
7. **Disputed authorship** is stated neutrally ("traditionally attributed to X") with the scholarly view (see AGENTS.md, Voices and sources).

---

## 7. Content policy [Built]

- **English first.** Non-English sources use public-domain or credited translations. Where we translate ourselves, the quote's `translation` says "AI-assisted translation" and the site labels it. Spanish, French and Simplified Chinese versions of the site are [Built] (§3.4); quotes in them stay in their verified English wording.
- **Modern and living authors**: short quotations only (one or two sentences), always attributed.
- **Verification labels** (`ver`): `verified` = exact wording seen at a primary text, reputable/public-domain translation, or the author's own book/site/talk; `probable` = reliable secondary source only (counts 0.6); `disputed` = credible sources disagree (0.2); `unverified` = no traceable origin (shown, scores 0); `misattributed` = attribution known to be wrong (shown with the true origin where known, scores 0). Never invent or "fix" wording or citations.
- **Licence:** our own writing and data are CC BY-SA 4.0. Quotes remain the property of their authors and translators.

---

## 8. Agent pipeline

### 8.1 Built (manual, agent-assisted)
Agents (Claude Code, briefed by the maintainer bot) follow the content workflow in AGENTS.md and OPS.md: pick a maxim, find exact wording at a primary or reputable source, fetch the URL to confirm, set `ver`/`rel`/`conf`, add voice and source entries, run `python3 scripts/validate.py && python3 build.py && python3 -m unittest discover -s tests`, and open a small PR. Outside contributors and their agents follow the same rules (CONTRIBUTING.md, PR and issue templates). The project owner approves new maxims, merges and scoring changes.

### 8.2 Planned (automated)
```
[1 Discover] → [2 Ingest & licence check] → [3 Verify attribution] → [4 Explain]
     → [5 Embed & cluster] → [6 LLM review] → [7 Lint & score] → [8 Open PR] → project owner
```
1. **Discover** from the project seed notes and curated lists per tradition. Wikiquote and Quote Investigator are leads only.
2. **Ingest & licence check** from public-domain sources (Wikisource, Project Gutenberg, Sacred-texts with PD check, Perseus, CText, SuttaCentral). Record the licence; modern copyrighted translations only as short credited extracts, flagged for review. KJV caveat: under Crown letters patent in the UK.
3. **Verify attribution** by fuzzy-matching against the primary text and set `ver`.
4. **Explain**: draft per-quote explanations under the framing rule; no invented locators.
5. **Embed & cluster**: propose quote→maxim links by similarity; leftovers seed new clusters.
6. **LLM review**: a sceptical second pass confirms links, sets relation/confidence, drafts new maxims, proposes merges and splits.
7. **Lint & score**: schema, banned phrases, licence, link integrity, duplicates; rebuild scores.
8. **Open PR**: 10–20 quotes per PR, with a summary table, The 42 diff and flagged items. Agents never merge content PRs that need the project owner.

---

## 9. Stack

| Layer | Built | Planned |
|---|---|---|
| Site | Plain Python static generator (`build.py`, no dependencies) writing committed HTML and `style.css` | Possibly a framework later if needed |
| Data | JSON in `data/` (maxims, voices, sources) | Richer fields (§4.3) |
| Scoring | `scoring.py` with unit tests (`tests/`) | Concept links + propagation |
| CI | GitHub Actions: runs tests and checks committed HTML matches `build.py` output | Lint stages from §8.2 |
| Hosting | GitHub Pages user site `42maxims.github.io`, branch `master`, root folder, `.nojekyll`; push to `master` deploys | Custom domain 42maxims.com (live 2026-10-16; `CNAME` file emitted by `build.py`; github.io redirects to it) |
| Search / graph | — | Pagefind; Cytoscape.js or Sigma.js |
| Analytics / newsletter | — | Cookieless analytics; Buttondown or Beehiiv |

**Commits:** all commits use the anonymous project identity `Max Ims <37961849+42maxims@users.noreply.github.com>`. No personal names in commits, files or pages.

Repo layout:
```
build.py  scoring.py  style.css  index.html  404.html
data/{maxims,voices,sources}.json  data/generated/scores.json
maxims/<slug>/  voices/<slug>/  sources/<slug>/  method/  about/   (generated)
tests/  scripts/validate.py  docs/proposals.md
.github/{workflows/ci.yml, pull_request_template.md, ISSUE_TEMPLATE/, copilot-instructions.md}  .cursor/rules/
SPEC.md  ROADMAP.md  DECISIONS.md  OPS.md  AGENTS.md  CLAUDE.md  CONTRIBUTING.md  README.md  LICENSE
```

---

## 10. SEO and AI-search (GEO) approach [partly Built]

- [Built] Static HTML, fast pages, exact citations near the top, dense internal linking between maxims, voices, sources, themes and traditions. Every quote's full, exact text is in the server-rendered HTML of its maxim page (no JavaScript needed; tested).
- [Built] **Intent-based titles**, generated from data and without rank numbers (ranks shift): maxim pages "<maxim> — what N traditions say | 42 Maxims" (N = traditions with a quote that scores above zero; "— quotes and sources" below 2), theme pages "<theme>: what N traditions say | 42 Maxims", tradition pages "<tradition>: N rules for life, with sources | 42 Maxims". When a title would pass 70 characters the " | 42 Maxims" suffix is dropped first. H1s stay the plain maxim. Meta descriptions are generated too: the maxim, how many traditions (naming up to three, strongest first) and how many quotes.
- [Built] **Structured data** (schema.org JSON-LD, tested for well-formedness and honesty; no ratings or reviews, ever):
  - home: `WebSite`; `Dataset` (CC BY-SA 4.0, publisher the anonymous Organization "42 Maxims", `DataDownload`s for the JSON data files, a note that quotes remain the property of their authors and translators); `ItemList` of The 42;
  - maxim pages: `ItemPage` whose `mainEntity` is the maxim (`CreativeWork`) with one `Quotation` per verified or probable quote (`text`, `creditText`, `creator` as `Person` for persons and traditional figures only, `isPartOf` the source as `Book`/`Article`/`CreativeWork`, `citation` = the URL where the wording can be read, `keywords` = tradition and period). Disputed, unverified and misattributed quotes are left out so structured data never asserts an attribution we don't stand behind;
  - voice pages: `ProfilePage` + `Person` (persons and traditional figures), else `WebPage` about a `Thing`; source pages: `WebPage` with the work as `mainEntity`; `sameAs` only for an English Wikipedia ref whose title names the same thing (same core words), so a book never claims to be its author;
  - theme, tradition and index pages: `CollectionPage` + `ItemList`; `BreadcrumbList` everywhere as before.
  - schema.org has no exact property for "tradition", and `dateCreated` needs a real date, so tradition and period go in `keywords` as text.
- [Built] **AI crawlers and llms.txt:** `robots.txt` allows everyone and names the main AI search/assistant crawlers (GPTBot, OAI-SearchBot, ChatGPT-User, ClaudeBot, Claude-SearchBot, Claude-User, PerplexityBot, Perplexity-User, Google-Extended, Applebot-Extended, CCBot) with `Allow: /`. `/llms.txt` (llmstxt.org format) describes the site, how to cite it honestly, and links the data files, key pages, The 42, themes and Emerging; `/llms-full.txt` is every maxim with all its quotes and citations as plain text. Both are generated by `build.py`.
- [Built] Thin pages `noindex` (voices/sources with no quotes, traditions with fewer than 2 maxims); sitemap lists exactly the indexable pages.
- [Planned] Steady weekly batches rather than mass publishing; Method page discloses AI-assisted work with editorial review.
- [Planned] `sameAs` to Wikidata, `DefinedTerm` for maxims, per-quote pages, sitemap `lastmod`, redirects on merges.
- [Planned] Linkable assets: the Misattributed page, The 42, "the Golden Rule across many traditions" maxim pages.

---

## 11. Monetisation [Planned, in priority order]

1. **Newsletter "A maxim a week"**: one maxim with 3–4 quotes from different traditions, generated from the repo, each issue approved by the project owner.
2. **Book and prints**: a "42 Maxims" book (The 42, each with cross-tradition quotes), typographic prints via print-on-demand; check translation licences for print.
3. **App (later)**: maxim of the day, reflection prompts, once the newsletter shows traction.
4. **Ads last, if ever**: none on religious-text pages; affiliate links to good editions as a softer option (needs owner approval; today Go deeper links only public-domain hosts and Open Library, never a shop).

---

## 12. Approvals (the project owner decides; agents never do these on their own)

| Item | Who approves |
|---|---|
| New maxims (concept definitions) | Project owner |
| Merges, splits, renames, deletions of maxims | Project owner |
| `expresses` links across traditions; publishing a `misattributed` entry | Project owner |
| Tradition `derives_from` table and scoring constants | Project owner |
| Domain purchase and DNS | Project owner |
| Any spend (paid services, LLM/embedding budget, newsletter tier, print) | Project owner |
| Quotes added to existing maxims (including outside PRs) | Maintainers review and merge once CI passes |
| Code PRs (site, pipeline) | Maintainers review; project owner for anything touching data policy |
| Contribution licence | CC BY-SA 4.0 inbound = outbound; no DCO or CLA |

---

## 13. Milestones

| # | Milestone | Status |
|---|---|---|
| M0 | Skeleton: static site on GitHub Pages, seed data, scoring module + worked-example test, CI | Done (2026-10-14) |
| M0.1 | "The 42" naming, seed-quote maxim page with Related expressions, plain-words Method page, periods with dates, hold flag | Done (2026-10-14) |
| M0.2 | Voices and Sources: data files, pages, links from maxim pages, nav, tests | Done (2026-10-14) |
| M1 | Tradition pages, filters and sort options on The 42, search, structured data; more maxims reach 2 traditions | Planned |
| M2 | Sourcing: verification checklist, Misattributed page, references beyond quotes | Planned |
| M3 | Clustering: maxim-to-maxim links, graph propagation, merge proposals with The 42 diffs | Planned |
| M4 | Pipeline automation (§8.2) and per-quote explanations | Planned |
| M5 | Launch extras: domain, newsletter, analytics, sitemap, Search Console | Planned |

---

## 14. Questions

**Settled** (see DECISIONS.md): name "42 Maxims"; domain 42maxims.com (live since 2026-10-16); anonymous author ("Max Ims"); GitHub Pages with simple tools; English first with labelled AI-assisted translations; modern and living thinkers with short attributed quotes; scoring weights 3.0·T, 1.5·R, `derives_from` at 0.5; warm, reflective voice; own content CC BY-SA 4.0.

**Open:**
1. Domain purchase timing and budget.
2. Seed set: export of the earlier Obsidian notes; must-include traditions or thinkers.
3. Auto-merge: may fully verified, public-domain quote batches on existing maxims merge automatically?
4. Tensions: a "debates" view for maxims in tension (e.g. justice vs mercy), now or later?
5. LLM/embedding provider and monthly budget cap for the automated pipeline.
6. Newsletter platform and sender name/address (must stay anonymous).
7. Misattributed page: when to launch it.
