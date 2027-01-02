#!/usr/bin/env python3
"""Deterministic anti-drift, terminology, single-language DOM, AI-agent, papers,
IP-firewall, Privacy-firewall, Zone-3/4-firewall, and HTTP 200 gate.

Supports both monorepo mode and standalone exported web repository mode
(staging & live). Pure Python standard library (zero dependencies, zero RNG).

Run with:
    python -B -W error scripts/check_site.py
"""

from __future__ import annotations

import argparse
import sys
from typing import Dict, List


def parse_args(argv: List[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Deterministic anti-drift, terminology, single-language DOM, AI-agent, "
            "papers, reader, IP/Privacy/Zone-3 firewall, and local HTTP 200 gate."
        ),
    )
    parser.add_argument(
        "--web-root",
        default=None,
        help="Optional site root directory to audit (defaults to parent of scripts/).",
    )
    parser.add_argument(
        "--skip-http",
        action="store_true",
        help="Skip the local 127.0.0.1 HTTP 200 smoke check (reports HTTP_200=SKIP).",
    )
    return parser.parse_args(argv)


def main(argv: List[str] | None = None) -> int:
    args = parse_args(argv)

    import re  # noqa: PLC0415
    from pathlib import Path  # noqa: PLC0415

    script_dir = str(Path(__file__).resolve().parent)
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)

    from _check_content import (  # noqa: PLC0415
        check_ai_agent_files,
        check_content_anti_drift,
        check_local_http,
    )
    from _check_data import (  # noqa: PLC0415
        check_demos_gallery,
        check_findings_json,
        check_links_json,
        check_metrics_json,
        check_papers_gate,
        check_progress_json,
    )
    from _check_diagrams import check_diagrams_gate  # noqa: PLC0415
    from _check_firewalls import (  # noqa: PLC0415
        CZ_HTML_PAGES,
        EN_HTML_PAGES,
        REQUIRED_HTML_PAGES,
        REQUIRED_HTTP_PATHS,
        _collect_public_targets,
        check_anti_stale,
        check_deploy_configs,
        check_ip_firewall,
        check_markdown_links,
        check_privacy_firewall,
        check_zone3_firewall,
    )
    from _check_html import (  # noqa: PLC0415
        check_html_and_assets,
        check_reader_gate,
        check_terminology_and_jargon,
    )

    web_root = (
        Path(args.web_root).expanduser().resolve()
        if args.web_root is not None
        else Path(__file__).resolve().parent.parent
    )
    if not web_root.is_dir():
        print(f"ERROR: --web-root directory not found: '{web_root}'", file=sys.stderr)
        return 2
    is_monorepo = (web_root.parent / ("strategie-a-" + "plan.md")).is_file()
    audit_root = web_root.parent if is_monorepo else web_root

    errors: List[str] = []
    text_cache: Dict[Path, str] = {}

    metrics_data, metric_values = check_metrics_json(web_root, errors)
    links_mode, allowed_live_email, links_data = check_links_json(web_root, errors)
    progress_stats = check_progress_json(web_root, metrics_data, errors)
    findings_stats = check_findings_json(web_root, metrics_data, errors)
    demo_stats = check_demos_gallery(web_root, audit_root, is_monorepo, errors)
    papers_ok, papers_count = check_papers_gate(web_root, audit_root, is_monorepo, metrics_data, errors)
    ai_ok = check_ai_agent_files(web_root, metrics_data, links_mode, links_data, errors)
    html_stats = check_html_and_assets(web_root, metric_values, links_mode, links_data, errors)
    reader_ok = check_reader_gate(web_root, metrics_data, html_stats["inspectors"], errors)
    diagrams_ok, diagrams_count = check_diagrams_gate(
        web_root, audit_root, is_monorepo, metrics_data, errors, text_cache=text_cache
    )
    term_errors = check_terminology_and_jargon(
        web_root, audit_root, is_monorepo, html_stats["inspectors"], errors, text_cache=text_cache
    )
    content_stats = check_content_anti_drift(web_root, audit_root, is_monorepo, metrics_data, errors)
    stale_stats = check_anti_stale(web_root, audit_root, is_monorepo, errors, text_cache=text_cache)
    check_deploy_configs(web_root, errors)
    md_stats = check_markdown_links(audit_root, errors, text_cache=text_cache)
    public_targets = _collect_public_targets(audit_root, web_root, is_monorepo)
    ip_stats = check_ip_firewall(audit_root, web_root, is_monorepo, allowed_live_email, errors, text_cache=text_cache)
    privacy_stats = check_privacy_firewall(
        audit_root, web_root, is_monorepo, errors, public_targets=public_targets, text_cache=text_cache
    )
    zone3_stats = check_zone3_firewall(
        audit_root, web_root, is_monorepo, errors, public_targets=public_targets, text_cache=text_cache
    )

    if is_monorepo:
        audio_dir = audit_root / "audio"
        req_audio = ("README.md", "overview-en.md", "overview-cz.md")
        missing_audio = [n for n in req_audio if not (audio_dir / n).is_file()]
        for mn in missing_audio:
            errors.append(f"AUDIO_FIREWALL: missing required monorepo audio script audio/{mn}")
        audio_err = bool(missing_audio) or any(re.search(r"audio[/\\]", err) is not None for err in errors)
        audio_firewall_status = "FAIL" if audio_err else "PASS"
    else:
        for forbidden_dir in ("audio", "web-" + "src", "reporty-" + "spravcum"):
            if (web_root / forbidden_dir).exists():
                errors.append(f"STANDALONE_EXPORT_LEAK: forbidden monorepo dir '{forbidden_dir}/' present in web root")
        audio_firewall_status = "FAIL" if (web_root / "audio").exists() else "PASS"

    http_field = "SKIP" if args.skip_http else f"{check_local_http(web_root, errors)}/{len(REQUIRED_HTTP_PATHS)}"

    summary = (
        f"CHECK_SITE PASS={len(errors) == 0} | "
        f"MODE={'monorepo' if is_monorepo else 'standalone'} | "
        f"LINKS_MODE={links_mode} | "
        f"PAGES={len(REQUIRED_HTML_PAGES)} ({len(EN_HTML_PAGES)} EN + {len(CZ_HTML_PAGES)} CZ + 404) | "
        f"SINGLE_LANG_DOM={'PASS' if html_stats['single_lang_ok'] else 'FAIL'} | "
        f"HERO_CTA_COUNT={html_stats['hero_cta_max']} | "
        f"LIVE_STALE_FALLBACK_HREFS={html_stats['live_stale_fallback_hrefs']} | "
        f"TERMINOLOGY_ERRORS={term_errors} | "
        f"AI_AGENT_FILES={'PASS' if ai_ok else 'FAIL'} | "
        f"PAPERS_GATE={'PASS' if papers_ok else 'FAIL'} ({papers_count}) | "
        f"DIAGRAMS_GATE={'PASS' if diagrams_ok else 'FAIL'} ({diagrams_count}) | "
        f"READER_GATE={'PASS' if reader_ok else 'FAIL'} | "
        f"BUILD_SITE_CHECK={content_stats['build_site_check']} | "
        f"PROGRESS={progress_stats['tracks']}t/{progress_stats['milestones']}m({progress_stats['recent']}r+{progress_stats['archived']}a) | "
        f"ALL_ISO={progress_stats.get('all_iso', False)} | "
        f"FINDINGS={findings_stats['findings']} | "
        f"DEMOS={demo_stats['demos_verified']} ({demo_stats['demo_files_verified']} files SHA256) | "
        f"HTTP_200={http_field} | "
        f"METRIC_SLOTS={html_stats['metric_slots']} (DRIFT={html_stats['metric_drift']}) | "
        f"CONTENT_CHECKS={content_stats['content_checks']} (CONTENT_DRIFT={content_stats['content_drift']}) | "
        f"STALE_ERRORS={stale_stats['stale_errors']} | "
        f"AUDIO_FIREWALL={audio_firewall_status} | "
        f"HTML_LINKS={html_stats['html_links']} | "
        f"MD_FILES={md_stats['md_files']} | "
        f"MD_LINKS={md_stats['md_links']} | "
        f"FILE_HREFS={md_stats['file_hrefs']} | "
        f"IP_SCANNED={ip_stats['files_scanned']} | "
        f"IP_LEAKS={ip_stats['ip_leaks']} | "
        f"PRIVACY_SCANNED={privacy_stats['privacy_scanned']} | "
        f"PRIVACY_LEAKS={privacy_stats['privacy_leaks']} | "
        f"ZONE3_SCANNED={zone3_stats['zone3_scanned']} | "
        f"ZONE3_LEAKS={zone3_stats['zone3_leaks']} | "
        f"ERRORS={len(errors)}"
    )
    print(summary)

    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
