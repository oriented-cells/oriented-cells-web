"""AI-agent/SEO files, content anti-drift parity, and local HTTP 200 smoke gate."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Dict, List

from _check_firewalls import (
    CZ_HTML_PAGES,
    DEFAULT_SITE_URL,
    EN_HTML_PAGES,
    REQUIRED_AI_SEO_FILES,
    REQUIRED_DEMO_FILES,
    REQUIRED_DEMO_PAGES,
    REQUIRED_HTTP_PATHS,
    _format_cz,
    _format_en,
)

def check_ai_agent_files(
    web_root: Path,
    metrics_data: Dict[str, object],
    links_mode: str,
    links_data: Dict[str, object],
    errors: List[str],
) -> bool:
    """Verify llms.txt, llms-full.txt, cz/llms.txt, robots.txt, and sitemap.xml."""
    ok = True
    expected_site_url = (
        str(links_data.get("site_url", "")).strip().rstrip("/")
        if links_mode == "live" and str(links_data.get("site_url", "")).strip().startswith("https://")
        else DEFAULT_SITE_URL
    )
    placeholder_re = re.compile(r"<(?:org-handle|project-domain|project-domain-or-workers-dev|kofi-handle|sponsor-handle)>")

    for rel in REQUIRED_AI_SEO_FILES:
        p = web_root / rel
        if not p.is_file():
            errors.append(f"AI_AGENT_FILES: missing '{rel}'")
            ok = False
            continue
        txt = p.read_text(encoding="utf-8")
        if len(txt.strip()) < 60:
            errors.append(f"AI_AGENT_FILES: '{rel}' unexpectedly empty/short")
            ok = False
        if placeholder_re.search(txt):
            errors.append(f"AI_AGENT_FILES: '{rel}' contains angle-bracket placeholder")
            ok = False
        if expected_site_url not in txt:
            errors.append(f"AI_AGENT_FILES: '{rel}' missing expected site_url '{expected_site_url}'")
            ok = False

    # Validate llms.txt required content against live metrics.json
    metrics_dict = metrics_data if isinstance(metrics_data, dict) else {}
    counts_ai = metrics_dict.get("counts", {}) if isinstance(metrics_dict.get("counts"), dict) else {}
    m3_s = str(counts_ai.get("theorems_m3_libs", 637))
    res_en_s = _format_en(int(counts_ai.get("theorems_research", 4371)))
    res_cz_s = _format_cz(int(counts_ai.get("theorems_research", 4371)))
    tot_en_s = _format_en(int(counts_ai.get("theorems_total", 5008)))
    tot_cz_s = _format_cz(int(counts_ai.get("theorems_total", 5008)))
    mods_s = str(counts_ai.get("modules_total", 161))

    llms_path = web_root / "llms.txt"
    if llms_path.is_file():
        llms_txt = llms_path.read_text(encoding="utf-8")
        for tok in (m3_s, res_en_s, tot_en_s, mods_s, "OrientedCells Research", "Not medical advice", "Not investment advice", "data/papers.json"):
            if tok not in llms_txt:
                errors.append(f"AI_AGENT_FILES: llms.txt missing required token '{tok}'")
                ok = False

    cz_llms_path = web_root / "cz" / "llms.txt"
    if cz_llms_path.is_file():
        cz_llms = cz_llms_path.read_text(encoding="utf-8")
        for tok in (m3_s, res_cz_s, tot_cz_s, mods_s, "OrientedCells Research", "Není lékařská rada", "/cz/"):
            if tok not in cz_llms:
                errors.append(f"AI_AGENT_FILES: cz/llms.txt missing required token '{tok}'")
                ok = False

    robots_path = web_root / "robots.txt"
    if robots_path.is_file():
        rtxt = robots_path.read_text(encoding="utf-8")
        if "Allow: /" not in rtxt or f"Sitemap: {expected_site_url}/sitemap.xml" not in rtxt:
            errors.append("AI_AGENT_FILES: robots.txt missing 'Allow: /' or matching Sitemap URL")
            ok = False

    sitemap_path = web_root / "sitemap.xml"
    if sitemap_path.is_file():
        import xml.etree.ElementTree as ET  # noqa: PLC0415

        try:
            root = ET.fromstring(sitemap_path.read_text(encoding="utf-8"))
            ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9", "xh": "http://www.w3.org/1999/xhtml"}
            urls = root.findall("sm:url", ns)
            expected_url_count = len(EN_HTML_PAGES) + len(CZ_HTML_PAGES)
            if len(urls) != expected_url_count:
                errors.append(f"AI_AGENT_FILES: sitemap.xml expected {expected_url_count} <url> entries, found {len(urls)}")
                ok = False
            sync_date = str(metrics_dict.get("sync_date", ""))
            for u in urls:
                loc = u.findtext("sm:loc", default="", namespaces=ns)
                lastmod = u.findtext("sm:lastmod", default="", namespaces=ns)
                if not loc.startswith(expected_site_url):
                    errors.append(f"AI_AGENT_FILES: sitemap.xml loc '{loc}' outside '{expected_site_url}'")
                    ok = False
                if sync_date and lastmod != sync_date:
                    errors.append(f"AI_AGENT_FILES: sitemap.xml lastmod '{lastmod}' != '{sync_date}'")
                    ok = False
                hl_set = {el.attrib.get("hreflang", "") for el in u.findall("xh:link", ns)}
                if not {"en", "cs", "x-default"}.issubset(hl_set):
                    errors.append(f"AI_AGENT_FILES: sitemap.xml entry '{loc}' missing hreflang en/cs/x-default")
                    ok = False
        except ET.ParseError as exc:
            errors.append(f"AI_AGENT_FILES: invalid XML in sitemap.xml: {exc}")
            ok = False

    return ok


def _read_required_text(path: Path, label: str, fail) -> str:
    if not path.is_file():
        fail(f"missing required file '{label}'")
        return ""
    return path.read_text(encoding="utf-8")


def check_content_anti_drift(
    web_root: Path,
    audit_root: Path,
    is_monorepo: bool,
    metrics_data: Dict[str, object] | None,
    errors: List[str],
) -> Dict[str, object]:
    checks = 0
    drift = 0
    build_site_check = "N/A"

    def fail(msg: str) -> None:
        nonlocal drift
        drift += 1
        errors.append(f"CONTENT_DRIFT: {msg}")

    if not isinstance(metrics_data, dict) or not metrics_data:
        fail("missing or empty metrics_data (data/metrics.json)")
        return {"content_checks": 1, "content_drift": drift, "build_site_check": build_site_check}

    # (a) MT-22/23 card + Zone 3 manuscript labels on research.html
    checks += 1
    research_html = _read_required_text(web_root / "research.html", "research.html", fail)
    research_cz = _read_required_text(web_root / "cz" / "research.html", "cz/research.html", fail)
    if research_html and research_cz:
        mt22_match = re.search(r'<div class="card" id="mt22">.*?</div>\s*</div>', research_html, re.DOTALL)
        mt22_block = mt22_match.group(0) if mt22_match else ""
        if not mt22_block or not all(t in mt22_block for t in ("ETG", "UDCP", "Erasure-Mask", "EMCP", "Zero-Mathlib", "paper-etg-emcp.html")):
            fail("research.html#mt22 missing required title keywords or paper-etg-emcp.html link")
        if research_html.count("Zone 3 Preprint Draft — Held for Gradual Release") < 2:
            fail("research.html must explicitly mark Manuscripts #1 & #2 as 'Zone 3 Preprint Draft — Held for Gradual Release'")
        if 'id="papers"' not in research_html or 'id="papers"' not in research_cz:
            fail("research.html and cz/research.html must include #papers section")

    # (b) Tool & library version parity
    checks += 1
    k02_ver = str(metrics_data.get("k02_version", ""))
    k12_ver = str(metrics_data.get("k12_version", ""))
    k13_ver = str(metrics_data.get("k13_version", ""))
    k16_ver = str(metrics_data.get("k16_version", ""))
    exact_rank_ver = str(metrics_data.get("exact_rank_cert_version", ""))
    cubical_ver = str(metrics_data.get("cubical_dec_version", ""))
    toric_ver = str(metrics_data.get("toric_loop_cert_version", ""))
    grid_cycle_ver = str(metrics_data.get("grid_cycle_cert_version", ""))
    thermo_balance_ver = str(metrics_data.get("thermo_balance_cert_version", ""))
    tools_html = _read_required_text(web_root / "tools.html", "tools.html", fail)
    demos_html = _read_required_text(web_root / "demos.html", "demos.html", fail)

    if tools_html:
        for label, ver, expected_ver, snippet in (
            ("K-02", k02_ver, "1.1.1", f'IonicLoop-XRay <code>v<span data-metric="k02_version">{k02_ver}</span></code>'),
            ("K-12", k12_ver, "1.1.0", f'ETG-PortAudit <code>v<span data-metric="k12_version">{k12_ver}</span></code>'),
            ("K-13", k13_ver, "1.6.1", f'RAF-CRNT-Audit <code>v<span data-metric="k13_version">{k13_ver}</span></code>'),
            ("K-16", k16_ver, "1.1.0", f'CycleLedger-Cert <code>v<span data-metric="k16_version">{k16_ver}</span></code>'),
            ("ExactRankCert", exact_rank_ver, "0.2.0", f'ExactRankCert <code>v<span data-metric="exact_rank_cert_version">{exact_rank_ver}</span></code>'),
            ("CubicalDEC", cubical_ver, "0.2.0", f'CubicalDEC <code>v<span data-metric="cubical_dec_version">{cubical_ver}</span></code>'),
            ("ToricLoopCert", toric_ver, "0.1.0", f'ToricLoopCert <code>v<span data-metric="toric_loop_cert_version">{toric_ver}</span></code>'),
            ("GridCycleCert", grid_cycle_ver, "0.1.0", f'GridCycleCert <code>v<span data-metric="grid_cycle_cert_version">{grid_cycle_ver}</span></code>'),
            ("ThermoBalanceCert", thermo_balance_ver, "0.1.0", f'ThermoBalanceCert <code>v<span data-metric="thermo_balance_cert_version">{thermo_balance_ver}</span></code>'),
        ):
            if ver != expected_ver or snippet not in tools_html:
                fail(f"tools.html {label} version mismatch (got '{ver}', expected '{expected_ver}')")

    if demos_html:
        for req_demo in REQUIRED_DEMO_FILES:
            if f'href="demos/{req_demo}"' not in demos_html:
                fail(f"demos.html missing direct link to demos/{req_demo}")
        for req_demo_page in REQUIRED_DEMO_PAGES:
            if f'href="{req_demo_page}"' not in demos_html:
                fail(f"demos.html missing primary link to '{req_demo_page}'")

    # (c) Single-source generator parity in monorepo mode
    if is_monorepo:
        import subprocess  # noqa: PLC0415

        checks += 1
        site_builder = audit_root / "scripts" / "build_site.py"
        if not site_builder.is_file():
            fail("Monorepo missing scripts/build_site.py")
            build_site_check = "FAIL"
        else:
            b_proc = subprocess.run(
                [sys.executable, "-B", "-W", "error", str(site_builder), "--check"],
                capture_output=True,
                text=True,
                check=False,
            )
            if b_proc.returncode != 0:
                build_site_check = "FAIL"
                detail = (b_proc.stderr or b_proc.stdout).strip()
                fail(f"build_site.py --check failed (rc={b_proc.returncode}): {detail}")
            else:
                build_site_check = "PASS"

        # build_site.py --check already verifies all 10 generated demo-k*.html + cz/demo-k*.html pages
        # via build_demo_pages.render_demo_page; verify presence of build_demo_pages.py without a duplicate subprocess.
        demo_builder = audit_root / "scripts" / "build_demo_pages.py"
        if not demo_builder.is_file():
            fail("Monorepo missing scripts/build_demo_pages.py")

    # (d) Exact metrics 5008 (637 + 4371) / 161 + Identity + 4th AI path + Principles + Support
    checks += 1
    counts = metrics_data.get("counts", {})
    tot_thms = counts.get("theorems_total") if isinstance(counts, dict) else None
    tot_mods = counts.get("modules_total") if isinstance(counts, dict) else None
    m3_thms = counts.get("theorems_m3_libs") if isinstance(counts, dict) else None
    res_thms = counts.get("theorems_research") if isinstance(counts, dict) else None

    if tot_thms != 5008 or tot_mods != 161 or m3_thms != 637 or res_thms != 4371:
        fail(
            f"metrics.json expected 5008 (637+4371) theorems / 161 modules (31fb1b7), "
            f"got {tot_thms} ({m3_thms}+{res_thms}) / {tot_mods}"
        )

    principles_en = _read_required_text(web_root / "principles.html", "principles.html", fail)
    principles_cz = _read_required_text(web_root / "cz" / "principles.html", "cz/principles.html", fail)
    index_en = _read_required_text(web_root / "index.html", "index.html", fail)
    index_cz = _read_required_text(web_root / "cz" / "index.html", "cz/index.html", fail)
    support_en = _read_required_text(web_root / "support.html", "support.html", fail)
    support_cz = _read_required_text(web_root / "cz" / "support.html", "cz/support.html", fail)

    if principles_en and principles_cz:
        if 'id="principle-8"' not in principles_en or "Principle 8" not in principles_en or "Princip 8" not in principles_cz:
            fail("principles pages missing Principle 8 / Princip 8")
        if "I_eff" not in principles_en or "NOT MEDICAL ADVICE" not in principles_en or "NEN\u00cd L\u00c9KA\u0158SK\u00c1 RADA" not in principles_cz:
            fail("principles pages missing I_eff or mandatory NOT MEDICAL ADVICE disclaimer")
    if index_en and index_cz:
        if 'id="entry-paths"' not in index_en or 'id="ai-agents"' not in index_en or 'id="ai-agents"' not in index_cz:
            fail("index pages missing #entry-paths or 4th AI-agent entry panel (#ai-agents)")
        if index_en.count("path-card") < 3 or index_cz.count("path-card") < 3:
            fail("index pages expected 3 human entry path cards + AI panel")
    if index_en and support_en and support_cz:
        if "OrientedCells Research" not in index_en or 'id="identity"' not in support_en or 'id="identity"' not in support_cz:
            fail("index/support pages missing pseudonymous verification-first identity block (OrientedCells Research)")
    if support_en:
        for req_slot in ("micro_donation", "github_sponsors", "major_sponsor_contact", "github_org"):
            if f'data-link-slot="{req_slot}"' not in support_en:
                fail(f"support.html missing required Live Switch slot '{req_slot}'")
        if 'id="cognitive-load"' not in support_en or 'id="physical-transfer"' not in support_en:
            fail("support.html missing #cognitive-load or #physical-transfer")

    if is_monorepo:
        checks += 1
        tot_en = _format_en(int(tot_thms or 0))
        tot_cz = _format_cz(int(tot_thms or 0))
        p_md = _read_required_text(audit_root / "principy-stabilnich-systemu.md", "principy-stabilnich-systemu.md", fail)
        v_md = _read_required_text(audit_root / "vize-teze-uvod.md", "vize-teze-uvod.md", fail)
        org_md = _read_required_text(audit_root / "templates" / "org-dot-github" / "profile" / "README.md", "templates/org-dot-github/profile/README.md", fail)
        pub_readme = _read_required_text(audit_root / "README.md", "README.md", fail)
        if p_md and (tot_cz not in p_md or str(tot_mods) not in p_md):
            fail(f"principy-stabilnich-systemu.md out of sync with {tot_cz} / {tot_mods}")
        if v_md and (tot_cz not in v_md or str(tot_mods) not in v_md):
            fail(f"vize-teze-uvod.md out of sync with {tot_cz} / {tot_mods}")
        if pub_readme and (tot_cz not in pub_readme or str(tot_mods) not in pub_readme):
            fail(f"branch README.md out of sync with {tot_cz} / {tot_mods}")
        res_en = _format_en(int(res_thms or 0))
        m3_str = str(m3_thms or 488)
        if org_md and (tot_en not in org_md or tot_cz not in org_md or str(tot_mods) not in org_md or m3_str not in org_md or res_en not in org_md):
            fail(f"org-dot-github/profile/README.md out of sync with {tot_en} / {tot_mods} / {m3_str} / {res_en}")

    return {"content_checks": checks, "content_drift": drift, "build_site_check": build_site_check}


def check_local_http(web_root: Path, errors: List[str]) -> int:
    import functools  # noqa: PLC0415
    import http.server  # noqa: PLC0415
    import threading  # noqa: PLC0415
    import urllib.request  # noqa: PLC0415

    class _QuietStaticHandler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return

    handler = functools.partial(_QuietStaticHandler, directory=str(web_root))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    ok_count = 0

    try:
        for req_path in REQUIRED_HTTP_PATHS:
            url = f"http://127.0.0.1:{port}{req_path}"
            try:
                with urllib.request.urlopen(url, timeout=5) as resp:
                    status = resp.status
                    body = resp.read()
                    if status != 200:
                        errors.append(f"HTTP {status} for {req_path} (expected 200)")
                        continue
                    if not body:
                        errors.append(f"Empty HTTP body for {req_path}")
                        continue
                    if req_path.endswith(".json"):
                        json.loads(body.decode("utf-8"))
                    ok_count += 1
            except Exception as exc:  # noqa: BLE001
                errors.append(f"HTTP error for {req_path}: {exc}")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    return ok_count
