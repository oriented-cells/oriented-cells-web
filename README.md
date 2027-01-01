# OrientedCells Static Web

Standalone, bilingual (`EN` default <-> `CZ` toggle), AI-manageable (GitOps + CLI/API-first) static website for the **OrientedCells** independent research project.

- **Zero external dependencies:** pure HTML5 + CSS3 + vanilla JS, `0` third-party CDNs, `0` external font requests, `0` trackers, `0` cookies, `0` build step required for local preview.
- **Machine-linked anti-drift layers:** all verified counts live in [data/metrics.json](data/metrics.json), and all public external URLs live in a single Live Switch config [data/links.json](data/links.json) (`"staging"` <-> `"live"`). The pure-stdlib gate [scripts/check_site.py](scripts/check_site.py) verifies both in monorepo mode and standalone repository mode (`0` silent drift).
- **Target deployment platform:** **Cloudflare Workers with Static Assets** ([wrangler.jsonc](wrangler.jsonc), [_headers](_headers), [.assetsignore](.assetsignore), and GitHub Actions workflow `.github/workflows/deploy-cloudflare.yml` exported from `ci/deploy-cloudflare.yml`).

---

## 1. Local Preview

Serve this directory with Python's built-in HTTP server:

```powershell
python -m http.server 8080
```

Then open `http://127.0.0.1:8080/` (`EN` default, `EN | CZ` toggle in the top right, or directly `?lang=cz`).

---

## 2. Automated Verification Gate (One Command)

Run before every commit, preview upload, or production deploy (pure stdlib, `0` dependencies, `0` RNG):

```powershell
python -B -W error scripts/check_site.py
```

The gate checks in a single deterministic run (both standalone and monorepo modes, with in-process path resolution & existence caching):
1. schema and exact arithmetic invariants in [data/metrics.json](data/metrics.json) (`405 + 3032 == 3437`, `17 + 44 + 28 + 18 == 107`),
2. schema, strict placeholder-free live-mode checks, and deprecated donation-provider rejection in [data/links.json](data/links.json), schema (`1.2`), editorial compression/archive policy (`<= 5` recent milestones, `>= 3` verbatim archived, strict daily ISO dates `date_granularity = "YYYY-MM-DD"` with zero quarter/month-only labels), and 1:1 metric/HTML parity of [data/progress.json](data/progress.json) (`progress.html#milestones`, collapsible `<details id="history-archive">`, `#active-tracks`, plus links from `index.html` & `research.html`), schema, mandatory safety disclaimers (`NOT MEDICAL ADVICE` / `NENÍ LÉKAŘSKÁ RADA`), and 1:1 HTML parity of [data/findings.json](data/findings.json) (`progress.html#verified-findings` + links from `demos.html`, `index.html` & `research.html`), `_headers` cache directives for all `/data/*.json` files, plus `SHA-256` verification of all `6` immutable raw demo artifacts in [data/demos.json](data/demos.json) / `demos/*`,
3. **anti-drift & anti-stale parity** of all `data-metric="..."` slots across all **13 HTML pages** (`index.html`, `principles.html`, `tools.html`, `demos.html`, `research.html`, `progress.html`, `support.html`, `404.html`, and the `5` native demo report pages `demo-k02.html`, `demo-k13.html`, `demo-k16.html`, `demo-k04.html`, `demo-k07.html`) plus **content anti-drift (`CONTENT_DRIFT = 0`)** and **anti-stale checks (`STALE_ERRORS = 0`)** blocking outdated pre-launch banners or deprecated voluntary-donation providers, alongside `MT-22/23`, `K-13 v1.6.1`, `K-02 v1.1.1`, `K-16 v1.1.0`, `CubicalDEC v0.2.0` (`Hodge4D`), `ToricLoopCert v0.1.0`, `I_eff`, `#human-learning-sleep` (`NOT MEDICAL ADVICE` / `NENÍ LÉKAŘSKÁ RADA`), `#physical-transfer`, `progress.html` (`#milestones`, `#history-archive`, `#verified-findings`, `#active-tracks`), the 4-zone public framework (`#public-framework`), 8 principles, 3 entry paths, 3 support tiers, and native demo page consistency (`build_demo_pages.py --check` in monorepo mode),
4. bilingual parity (`EN` + `CZ`), `<meta name="viewport">`, `assets/style.css`, 3-state theme switcher (`Auto / Light / Dark`) on all 13 pages, 7-item top navigation including `Progress / Postup` on all 12 navigation pages, inline SVG diagrams on `principles.html`, strict CSP cleanliness (`0` `<style>` tags, `0` inline `style="..."` attributes, `0` inline `<script>` / handlers), and `0` third-party CDNs,
5. all internal HTML/CSS/JS/anchor links and relative Markdown links (`FILE_HREFS = 0`, `BROKEN_LINKS = 0`),
6. strict **IP Firewall (`IP_LEAKS = 0`)**, **Privacy Firewall (`PRIVACY_LEAKS = 0`)**, **Zone-3/4 Firewall (`ZONE3_LEAKS = 0`)**, and **Audio Script Firewall (`AUDIO_FIREWALL = PASS`)** (scanning monorepo `audio/*.md` drafts while ensuring unpublished drafts are never exported publicly),
7. **`HTTP 200`** across all 13 pages, JSON configs (including `/data/progress.json` and `/data/findings.json`), assets, `favicon.ico`, and all `6` mirrored raw demo files (`30/30`) against a temporary `127.0.0.1` server.

---

## 2A. Public Progress Compression & Lossless Archiving Policy (`progress.html` & `data/progress.json`)

To keep [progress.html](progress.html) calm, scannable, and free of minor patch noise (`editorial_policy.patch_noise = false`):
- **Major breakthroughs only:** publish significant verifiable scientific, formal, or tooling milestones and verified public-data findings (strictly Zone 1–2); do not log minor version bumps or routine maintenance commits.
- **Exact daily dates (`YYYY-MM-DD`):** every milestone in `data/progress.json` and every `.timeline-date` in `progress.html` carries an exact calendar date (`editorial_policy.date_granularity = "YYYY-MM-DD"`, verified against actual `git log` history; coarse quarter `YYYY-Q#` or month-only `YYYY-MM` labels are mechanically rejected by `scripts/check_site.py`).
- **Merge completed substeps:** when a multi-step phase finishes, merge intermediate progress notes into one concise completed milestone.
- **Compact live window (`<= 5` recent milestones):** keep at most `5` newest milestones (`"bucket": "recent"`) visible in `#milestones`.
- **Lossless verbatim archive (`#history-archive`):** older milestones move verbatim (`"bucket": "archived"`) into the pure-HTML5 collapsible `<details id="history-archive">` block right below `#milestones`, preserving the complete step-by-step history.
- **Future archive split (`> 15` archived items):** once the archived list exceeds `15` milestones (`archive_split_threshold = 15`), split older archived milestones onto a dedicated `progress-archive.html` page while keeping `progress.html` compact.

---

## 3. Single-File Live Switch (`data/links.json`) & GitOps Deploy

1. Fill in real `https://...` URLs in [data/links.json](data/links.json) (set `"enabled": false` and `"url": ""` for any channel awaiting approval, e.g. GitHub Sponsors during initial review; leave `"contact_email": ""` if launching on `*.workers.dev` before connecting a custom domain) and set `"launch_mode": "live"`.
2. Re-run `python -B -W error scripts/check_site.py` — in `"live"` mode it enforces zero `<...>` placeholders and valid `https://` URLs for every enabled channel.
3. Configure scoped `CLOUDFLARE_API_TOKEN` (*Account -> Workers Scripts: Edit*, *Account -> Account Settings: Read*, *User -> User Details: Read*) and `CLOUDFLARE_ACCOUNT_ID` in GitHub Repository Secrets:
   - Pull Requests run `scripts/check_site.py` and deploy an isolated **Preview URL** (`wrangler versions upload`).
   - Merges to `main` run `scripts/check_site.py` and publish production assets (`wrangler deploy`), with 1-command rollback (`wrangler rollback`).

---

## Site File Layout

| File | Role |
| :--- | :--- |
| [index.html](index.html) | Overview (`/`) — Hero, verified metrics, active progress spotlight (`progress.html` & `progress.html#verified-findings`), **3 adaptive entry paths**, mission, hypothesis, **11-point Rulebook**, and 4 utility pillars. |
| [principles.html](principles.html) | Public guide (`/principles`) — **8 thermodynamic principles** (including `I_eff` with 3 safeguards, 3-layer selective membrane, Principle 8: Thermodynamics of Communication, and `#human-learning-sleep` grounded in `CK-22` with `NOT MEDICAL ADVICE` boundary), 2 `EN/CZ` inline SVG diagrams, and 5-sector map. |
| [tools.html](tools.html) | Tools catalog (`/tools`) — `9x A3` Python (`K-13 v1.6.1`, `K-02 v1.1.1`, `K-16 v1.1.0`, `action.yml` for `K-04`/`K-13`) + `5x M3` zero-Mathlib Lean 4 (`405` `PURE` theorems, `CubicalDEC v0.2.0` `Hodge4D`, `ToricLoopCert v0.1.0`, `52/52` forged rejections) strictly `AS-IS` under the IP Firewall. |
| [demos.html](demos.html) | Live demo gallery (`/demos`) — `5` real, cross-OS reproducible HTML5/SVG demos (`K-02`, `K-13`, `K-16`, `K-04`, `K-07`) linking directly to their native site pages (`demo-k*.html`) plus secondary links to immutable raw `SHA-256` artifacts (`demos/*`) and downloadable `< 0.72 s` `PURE []` Lean 4 proof certificate (`demos/k16_public_demo_cert.lean`). |
| [demo-k02.html](demo-k02.html), [demo-k13.html](demo-k13.html), [demo-k16.html](demo-k16.html), [demo-k04.html](demo-k04.html), [demo-k07.html](demo-k07.html) | Native site pages for all `5` live demo reports — full shared header/footer, bilingual `EN/CZ` hero & breadcrumb back to `demos.html`, full `Auto/Light/Dark` theme including WCAG AA remapped SVG charts, mobile `375×812` scrollable tables (`.table-scroll`) & charts (`.svg-scroll`), strict root CSP (`0` `<style>`, `0` inline `style="..."`), and short `SHA-256` digest linking to untouched raw `demos/*`. |
| [research.html](research.html) | Research core (`/research`) — Compact signpost to `progress.html` (preserving backward-compatible `#research-progress` & `#verified-findings` anchors), **4-zone public framework** (`A1–A5`, 4-pillar Zone 1–2 theory guide, gradual release separating `405` publicly verifiable `M3` theorems from `3,032` internal core theorems), **`3,437` theorems across `107` modules**, `5/5 M3` (`52/52` `rc=1`), Manuscripts `#1/#2` + `MT-22/23`, open questions, and honest boundaries. |
| [progress.html](progress.html) | Breakthroughs, progress & findings (`/progress`) — Compact recent breakthroughs (`<= 5` recent milestones, strict `YYYY-MM-DD` daily dates, zero patch noise), pure-HTML5 lossless collapsible history archive (`<details id="history-archive">`), **7 verified findings & database curation** (`#verified-findings` backed by `data/findings.json` with double-gate Responsible Disclosure & Safety Policy), and **6 active tracks** (`#active-tracks` + `#open-vs-protected`, backed by `data/progress.json` schema `1.2`). |
| [support.html](support.html) | Support, licensing & feedback (`/support`) — low-cognitive-load passive support model, **3 instant support tiers** + clean pre-donation state, 4 low-pressure `AS-IS` pillars, physical-world transfer & independent partnerships (`#physical-transfer`), and 3-layer feedback membrane. |
| [404.html](404.html) | Bilingual error page for `"not_found_handling": "404-page"`. |
| [data/metrics.json](data/metrics.json) / [data/progress.json](data/progress.json) / [data/findings.json](data/findings.json) / [data/demos.json](data/demos.json) | Single sources of truth for all displayed counts, tool versions, structured Zone 1–2 research progress (`6` tracks & `7` milestones), verified public findings (`7` double-gated entries), and `SHA-256`-verified demo manifests. |
| [data/links.json](data/links.json) | Single Live Switch (`"staging"` vs. `"live"`) controlling all support CTAs, live `repo:*` links, GitHub org links, and dedicated project contact email. |
| [assets/style.css](assets/style.css) / [assets/app.js](assets/app.js) / [assets/theme-init.js](assets/theme-init.js) / [assets/favicon.svg](assets/favicon.svg) | Clean zero-CDN laboratory design, `Auto/Light/Dark` FOUC-free theme controller, `EN/CZ` switch, metrics + Live Switch hydration, and vector favicon. |
| [scripts/check_site.py](scripts/check_site.py) | Standalone & monorepo anti-drift, links, IP & Privacy Firewall, and `HTTP 200` verification gate. |
| [wrangler.jsonc](wrangler.jsonc), [_headers](_headers), [.assetsignore](.assetsignore) | Declarative Cloudflare Workers Static Assets configuration (workflow lives at `ci/deploy-cloudflare.yml` in source and `.github/workflows/deploy-cloudflare.yml` in standalone export). |
