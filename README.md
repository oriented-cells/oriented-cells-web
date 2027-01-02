# OrientedCells Static Web

Standalone, pure single-language (`/` English + `/cz/` Czech, linked via static `<a href>` switches), AI-agent-ready (GitOps + CLI/API-first) static website for **OrientedCells Research**.

- **Zero external dependencies:** pure HTML5 + CSS3 + vanilla JS (including a built-in zero-dependency Web Speech API page & summary reader `assets/reader.js` at `0.75×–3.0×` with `0` MP3s and `0` WASM models), `0` third-party CDNs, `0` external font requests, `0` trackers, `0` cookies, `0` build step required for local preview.
- **Pure single-language HTML + AI Agent Layer:** `35` HTML pages (`17` pure EN pages at `/` + `17` pure CZ pages at `/cz/` + shared bilingual `404.html`), `0` mixed-language DOM nodes, `canonical` + `hreflang` + OpenGraph tags, plus first-class machine-readable files ([llms.txt](llms.txt), [llms-full.txt](llms-full.txt), [cz/llms.txt](cz/llms.txt), [robots.txt](robots.txt), [sitemap.xml](sitemap.xml)) and auto-generated spoken summaries ([data/audio-summaries.json](data/audio-summaries.json)).
- **Machine-linked anti-drift layers & static live link baking:** all verified counts live in [data/metrics.json](data/metrics.json), open working papers in [data/papers.json](data/papers.json), progress in [data/progress.json](data/progress.json), findings in [data/findings.json](data/findings.json), demos in [data/demos.json](data/demos.json), and public external URLs in a single Live Switch config [data/links.json](data/links.json) (`"staging"` <-> `"live"`). In `"live"` mode, real GitHub and repository URLs are baked directly into static `href` attributes (`LIVE_STALE_FALLBACK_HREFS = 0` with JavaScript disabled).
- **Target deployment platform:** **Cloudflare Workers with Static Assets** ([wrangler.jsonc](wrangler.jsonc), [_headers](_headers), [.assetsignore](.assetsignore), and GitHub Actions workflow `.github/workflows/deploy-cloudflare.yml` exported from `ci/deploy-cloudflare.yml`).

---

## 1. Local Preview

Serve this directory with Python's built-in HTTP server:

```powershell
python -m http.server 8080
```

Then open `http://127.0.0.1:8080/` (pure English) or `http://127.0.0.1:8080/cz/` (pure Czech).

---

## 2. Automated Verification Gate (One Command)

Run before every commit, preview upload, or production deploy (pure stdlib, `0` dependencies, `0` RNG):

```powershell
python -B -W error scripts/check_site.py
```

The gate checks in a single deterministic run (both standalone and monorepo modes, with in-process path resolution & existence caching):
1. **Exact arithmetic & terminology truth** in [data/metrics.json](data/metrics.json) (`637 + 4371 == 5008`, `27 + 55 + 44 + 35 == 161`, all `12/12` live open MIT GitHub repos = all `7/7` Lean 4 libraries incl. `ExactRankCert v0.2.0` + all `5/5` Python packages incl. `lean-kernel-fasttrack v1.2.2` & `ETG-PortAudit v1.1.0`) and **`TERMINOLOGY_ERRORS = 0`** banning false-friend *"public theorems / veřejných vět"* on totals that include the internal core, banning jargon (`atraktor`/`attractor`, internal catalog codes `A3/M3/K-XX`) on the home pages, and enforcing natural Czech phrasing across `/cz/`,
2. **Schema & artifact integrity:** strict placeholder-free live-mode checks and deprecated donation-provider rejection in [data/links.json](data/links.json); schema (`1.2`), compression/archive policy (`<= 5` recent milestones, strict `YYYY-MM-DD` daily dates), and HTML parity of [data/progress.json](data/progress.json); mandatory safety disclaimers (`NOT MEDICAL ADVICE` / `NENÍ LÉKAŘSKÁ RADA`) and parity of [data/findings.json](data/findings.json); `SHA-256` verification of all `6` immutable raw demo artifacts in [data/demos.json](data/demos.json) / `demos/*`; and **`PAPERS_GATE = PASS (5)`** verifying all `5` Zone 1–2 open working papers (`CC-BY-4.0`, `BibTeX`, `SHA-256` for `papers/etg-emcp-separation-2026.tex` and `5/5` `papers/*.md` files, plus `5+5` EN/CZ HTML paper pages),
3. **Single-language DOM, hero discipline, static live `href` baking & AI/SEO layer:** **`SINGLE_LANG_DOM = PASS`** (`0` Czech elements in EN HTML, `0` English elements in CZ HTML, valid `canonical`, `hreflang`, `og:*`, and `llms.txt` `<link rel="alternate">`), **`HERO_CTA_COUNT <= 2`** on `/` and `/cz/`, **`LIVE_STALE_FALLBACK_HREFS = 0`** (all `github_org` and `repo:*` links carry real `https://github.com/...` URLs directly in static HTML when in `live` mode), and **`AI_AGENT_FILES = PASS`** verifying valid XML in `sitemap.xml` (`34` EN+CZ URLs), `robots.txt`, `llms.txt`, `llms-full.txt`, and `cz/llms.txt`,
4. **Design, declarative diagrams (`DIAGRAMS_GATE = PASS (10)`) & strict CSP cleanliness:** `<meta name="viewport">`, `assets/style.css`, 3-state theme switcher (`Auto / Light / Dark`), pure-HTML5 `<details class="glossary-box">` glossaries, `10` EN+CZ declarative SVG diagrams (`20` SVGs) compiled from [data/diagrams.json](data/diagrams.json) (`flow`/`cycle`/`layers`/`compare`, `100%` EN==CZ parity, `0` inline `style=`, `0` hardcoded hex colors, `0` manual unmigrated SVGs), strict root CSP (`0` `<style>` tags, `0` inline `style="..."` attributes, `0` inline `<script>` / handlers), `_headers` cache rules, and `0` third-party CDNs,
5. **Built-in Web Speech Reader (`READER_GATE = PASS`):** static CSP/security audit of [assets/reader.js](assets/reader.js) (`0` external URLs, `0` dynamic code execution, `0` raw HTML parsing, `0` cookies, `0.75×–3.0×` speeds, in-app WebView/Messenger detection, `2.5 s` silent-stub watchdog, `Copy link` button, `speechSynthesis.cancel()` cleanup), validation of [data/audio-summaries.json](data/audio-summaries.json) (`17` EN + `17` CZ pages, `0` terminology or firewall leaks), and `[data-reader-root]` + `<noscript>` + versioned `reader.js?v=...` presence across all `34` public EN+CZ pages (`404.html` excluded),
6. **Links & Firewalls:** `FILE_HREFS = 0`, `BROKEN_LINKS = 0`, **`IP_LEAKS = 0`**, **`PRIVACY_LEAKS = 0`**, and **`ZONE3_LEAKS = 0`** across all HTML, JSON, Markdown, TeX, and XML files,
7. **`HTTP 200`** across all `35` HTML pages, `5` AI/SEO files, `8` JSON files (including `/data/diagrams.json` and `/data/audio-summaries.json`), `5` assets (including `/assets/reader.js`) + `favicon.ico`, `6` raw demo artifacts, and `6` downloadable paper artifacts (`68/68` paths) against a temporary `127.0.0.1` server.

---

## 2A. Public Progress Compression & Lossless Archiving Policy (`progress.html` & `data/progress.json`)

To keep [progress.html](progress.html) and [cz/progress.html](cz/progress.html) calm, scannable, and free of minor patch noise (`editorial_policy.patch_noise = false`):
- **Major breakthroughs only:** publish significant verifiable scientific, formal, or tooling milestones and verified public-data findings (strictly Zone 1–2); do not log minor version bumps or routine maintenance commits.
- **Exact daily dates (`YYYY-MM-DD`):** every milestone in `data/progress.json` and every `.timeline-date` carries an exact calendar date (`editorial_policy.date_granularity = "YYYY-MM-DD"`, verified against actual git history; coarse quarter `YYYY-Q#` or month-only `YYYY-MM` labels are mechanically rejected by `scripts/check_site.py`).
- **Compact live window (`<= 5` recent milestones):** keep at most `5` newest milestones (`"bucket": "recent"`) visible in `#milestones`, moving older items verbatim into `<details id="history-archive">`.
- **Future archive split (`> 15` archived items):** once archived entries exceed `15`, split older milestones onto a dedicated archive page while keeping `progress.html` compact.

---

## 3. Single-File Live Switch (`data/links.json`) & GitOps Deploy

1. Fill in real `https://...` URLs in [data/links.json](data/links.json) (set `"enabled": false` and `"url": ""` for any channel awaiting activation) and set `"launch_mode": "live"`.
2. Export or bake live static URLs so every `<a data-link-slot="github_org|repo:*">` carries its real `https://github.com/...` `href` directly in HTML and all AI/SEO files carry the real `site_url`.
3. Re-run `python -B -W error scripts/check_site.py` — in `"live"` mode it enforces zero `<...>` placeholders, `LIVE_STALE_FALLBACK_HREFS = 0`, and valid `https://` URLs for every enabled channel.
4. Configure scoped `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` in GitHub Repository Secrets:
   - Pull Requests run `scripts/check_site.py` and deploy an isolated **Preview URL** (`wrangler versions upload`).
   - Merges to `main` run `scripts/check_site.py` and publish production assets (`wrangler deploy`), with 1-command rollback (`wrangler rollback`).

---

## Site File Layout

| File / Path | Role |
| :--- | :--- |
| [index.html](index.html) · [cz/index.html](cz/index.html) | Overview (`/` EN, `/cz/` CZ) — Decluttered hero (`2` CTAs: Live Demos + direct GitHub), primary metric **`637`** open MIT Lean 4 theorems in `7/7` live libraries (`+ 4,371` internal = `5,008 / 161`), **`12/12`** live MIT GitHub repos, 3 plain-language human entry paths + **4th AI Agents path**, collapsed `<details class="glossary-box">`, pseudonymous verification-first identity note, and 11-point Rulebook. |
| [principles.html](principles.html) · [cz/principles.html](cz/principles.html) | Public guide (`/principles`) — **8 thermodynamic principles** (`I_eff` with 3 safeguards, selective membrane, Principle 8, `#human-learning-sleep` with `NOT MEDICAL ADVICE`), language-specific inline SVG diagram, and 5-sector map. |
| [tools.html](tools.html) · [cz/tools.html](cz/tools.html) | Tools catalog (`/tools`) — **All `12/12`** live open MIT GitHub repos (all `7/7` zero-Mathlib Lean 4 libraries including `ExactRankCert v0.2.0`, `GridCycleCert v0.1.0` & `ThermoBalanceCert v0.1.0` + all `5/5` zero-dependency Python tools including `ETG-PortAudit v1.1.0`; `637` MIT theorems across `7` libraries) and `4` Dual-License/on-prem tools, strictly `AS-IS`. |
| [demos.html](demos.html) · [cz/demos.html](cz/demos.html) | Live demo gallery (`/demos`) — `5` real, cross-OS reproducible HTML5/SVG demos (`K-02`, `K-13`, `K-16`, `K-04`, `K-07`) linking to native site pages (`demo-k*.html` / `cz/demo-k*.html`), untouched raw `SHA-256` artifacts (`demos/*`), and downloadable `< 0.72 s` Lean 4 proof certificate (`demos/k16_public_demo_cert.lean`). |
| `demo-k{02,13,16,04,07}.html` · `cz/demo-k*.html` | Native single-language site pages for all `5` live demo reports — full shared header/footer, `Auto/Light/Dark` SVG remapping, mobile `.table-scroll`/`.svg-scroll`, strict root CSP, and short `SHA-256` digest. |
| [research.html](research.html) · [cz/research.html](cz/research.html) | Research core (`/research`) — **5 Open Working Papers (`#papers`, incl. Chapter 8 global research comparison `2025–2027`)**, **Quick Citation & Reproducibility for all `12/12` live MIT repos (`#quick-citation`)**, **4-zone public framework (`#public-framework`)**, transparent `637 + 4,371 = 5,008 / 161` split, blind-spots-to-results & two-city `24.03M` traffic falsification diagrams, pseudonymous identity, Zone-3 gradual-release annotations, open questions, and honest boundaries. |
| `paper-{etg-emcp,toric-electrolytes,metabolic-topology,lean4-low-ram,thermodynamic-engineering}.html` · `cz/paper-*.html` | Native single-language pages for **`5` Open Working Papers (Zone 1–2, `CC-BY-4.0`, `OrientedCells Research`)** with full abstracts, key results, declarative EN/CZ SVG diagrams, `BibTeX` blocks, safety boundaries (`NOT MEDICAL ADVICE`), and direct downloads from `papers/`. |
| `papers/` (`*.tex`, `*.md`) · [data/papers.json](data/papers.json) | Downloadable Zone 1–2 paper artifacts — `SHA-256`-verified LaTeX preprint `etg-emcp-separation-2026.tex` (`96/96` theorems) and `5` clean Markdown copies for human and AI agent readers. |
| [progress.html](progress.html) · [cz/progress.html](cz/progress.html) | Breakthroughs, progress & findings (`/progress`) — Verification ladder diagram, compact recent breakthroughs (`<= 5` recent milestones, strict `YYYY-MM-DD` daily dates), pure-HTML5 lossless collapsible archive (`#history-archive`), **15 verified findings & database curation (`#verified-findings`)**, and **6 active tracks (`#active-tracks`)**. |
| [support.html](support.html) · [cz/support.html](cz/support.html) | Support, identity & feedback (`/support`) — **Pseudonymous, verification-first identity & filtered contact (`#identity`)**, low-cognitive-load passive support model (`#cognitive-load`), physical-world transfer (`#physical-transfer`), and 3-layer feedback membrane. |
| [llms.txt](llms.txt) · [llms-full.txt](llms-full.txt) · [cz/llms.txt](cz/llms.txt) · [robots.txt](robots.txt) · [sitemap.xml](sitemap.xml) | Machine-readable AI agent guides (`llmstxt.org` format + complete single-GET Markdown mirror) and SEO crawl/hreflang metadata (`34` EN+CZ URLs). |
| [404.html](404.html) | Bilingual error page linking directly to `/` (EN) and `/cz/` (CZ) for `"not_found_handling": "404-page"`. |
| `data/{metrics,papers,progress,findings,demos,diagrams,audio-summaries,links}.json` | Single sources of truth for metrics, open papers, progress, findings, demo `SHA-256` manifests, declarative EN/CZ web diagrams (`10` diagrams / `4` layouts), auto-generated spoken summaries (`17` EN + `17` CZ), and Live Switch URLs. |
| `assets/{style.css,app.js,reader.js,theme-init.js,favicon.svg}` | Zero-CDN design system, `Auto/Light/Dark` FOUC-free theme controller, built-in compact & docked bottom mini-dock Web Speech API reader (`Summary` + `Full Page`, `0.75×–3.0×`, collapsible settings drawer, in-app browser notice + `2.5 s` stub watchdog + `Copy link`, `0` inline styles), hash-preserving `EN/CZ` links, metrics hydration, and vector favicon. |
| [scripts/check_site.py](scripts/check_site.py) | Standalone & monorepo terminology, single-language DOM, hero CTA, live-href, papers (`5`), `DIAGRAMS_GATE (10)`, AI/SEO, `READER_GATE`, links, IP/Privacy/Zone-3 Firewall, and `HTTP 200` (`68/68`) gate. |
| [wrangler.jsonc](wrangler.jsonc), [_headers](_headers), [.assetsignore](.assetsignore) | Declarative Cloudflare Workers Static Assets configuration (workflow lives at `ci/deploy-cloudflare.yml` in source and `.github/workflows/deploy-cloudflare.yml` in standalone export). |
