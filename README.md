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

The gate checks in a single deterministic run (both standalone and monorepo modes):
1. schema and exact arithmetic invariants in [data/metrics.json](data/metrics.json),
2. schema and strict placeholder-free live-mode checks in [data/links.json](data/links.json),
3. **anti-drift parity** of all `data-metric="..."` slots across all 6 HTML pages (`index.html`, `principles.html`, `tools.html`, `research.html`, `support.html`, `404.html`) plus **content anti-drift (`CONTENT_DRIFT = 0`)** for `MT-22/23`, `K-13 v1.4.0`, `K-16 v1.0.1`, `CubicalDEC v0.2.0` (`Hodge4D`), `I_eff`, the 4-zone public framework (`#public-framework`), 8 principles, 3 entry paths, and 3 support tiers,
4. bilingual parity (`EN` + `CZ`), inline SVG diagrams for Principle 1 and Principle 8 on `principles.html`, strict CSP cleanliness (`0` inline handlers / inline styles), and `0` third-party CDNs,
5. all internal HTML/CSS/JS/anchor links and relative Markdown links (`FILE_HREFS = 0`, `BROKEN_LINKS = 0`),
6. strict **IP Firewall (`IP_LEAKS = 0`)** and **Privacy Firewall (`PRIVACY_LEAKS = 0`)**,
7. **`HTTP 200`** across all pages, JSON configs, and assets (`12/12`) against a temporary `127.0.0.1` server.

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
| [index.html](index.html) | Overview (`/`) — Hero, verified metrics, **3 adaptive entry paths**, mission, hypothesis, **11-point Rulebook**, and 4 utility pillars. |
| [principles.html](principles.html) | Public guide (`/principles`) — **8 thermodynamic principles** (including `I_eff` with 3 safeguards, 3-layer selective membrane, and Principle 8: Thermodynamics of Communication), 2 `EN/CZ` inline SVG diagrams, and 5-sector map. |
| [tools.html](tools.html) | Tools catalog (`/tools`) — `9x A3` Python (`K-13 v1.4.0` + `CK-18`, `K-16 v1.0.1`, `action.yml` for `K-04`/`K-13`) + `4x M3` zero-Mathlib Lean 4 (`CubicalDEC v0.2.0` `Hodge4D`, `41/41` forged rejections) strictly `AS-IS` under the IP Firewall. |
| [research.html](research.html) | Research core (`/research`) — **4-zone public framework** (`A1–A5`, gradual release separating `369` publicly verifiable `M3` theorems from `2,739` internal core theorems), **`3,108` theorems across `93` modules**, `CubicalDEC v0.2.0` (`41/41` `rc=1`), Manuscripts `#1/#2` + `MT-22/23`, open questions, and honest boundaries. |
| [support.html](support.html) | Support, licensing & feedback (`/support`) — **3 instant support tiers** (`~50 CZK / €2+` micro-donations -> monthly no-SLA -> corporate patronage with MoR invoices), 4 low-pressure `AS-IS` pillars, and 3-layer feedback membrane. |
| [404.html](404.html) | Bilingual error page for `"not_found_handling": "404-page"`. |
| [data/metrics.json](data/metrics.json) | Single source of truth for all displayed counts, theorem totals, and tool versions. |
| [data/links.json](data/links.json) | Single Live Switch (`"staging"` vs. `"live"`) controlling all support CTAs, GitHub org links, and optional domain contact email. |
| [assets/style.css](assets/style.css) / [assets/app.js](assets/app.js) / [assets/favicon.svg](assets/favicon.svg) | Clean zero-CDN laboratory design, `EN/CZ` switch, metrics + Live Switch hydration, and vector favicon. |
| [scripts/check_site.py](scripts/check_site.py) | Standalone & monorepo anti-drift, links, IP & Privacy Firewall, and `HTTP 200` verification gate. |
| [wrangler.jsonc](wrangler.jsonc), [_headers](_headers), [.assetsignore](.assetsignore) | Declarative Cloudflare Workers Static Assets configuration (workflow lives at `ci/deploy-cloudflare.yml` in source and `.github/workflows/deploy-cloudflare.yml` in standalone export). |
