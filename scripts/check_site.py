#!/usr/bin/env python3
"""Deterministic anti-drift, terminology, single-language DOM, AI-agent, papers,
IP-firewall, Privacy-firewall, Zone-3/4-firewall, and HTTP 200 gate.

Supports both monorepo mode and standalone exported web repository mode
(staging & live). Pure Python standard library (zero dependencies, zero RNG).

Run with:
    python -B -W error scripts/check_site.py
"""

from __future__ import annotations

import datetime
import functools
import hashlib
import http.server
import json
import os
import re
import subprocess
import sys
import threading
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from typing import Dict, List, Set, Tuple

DEFAULT_SITE_URL = "https://oriented-cells-site.oriented-cells.workers.dev"

REQUIRED_DEMO_PAGES = [
    "demo-k02.html",
    "demo-k13.html",
    "demo-k16.html",
    "demo-k04.html",
    "demo-k07.html",
]

REQUIRED_PAPER_PAGES = [
    "paper-etg-emcp.html",
    "paper-toric-electrolytes.html",
    "paper-metabolic-topology.html",
    "paper-lean4-low-ram.html",
]

CORE_EN_PAGES = [
    "index.html",
    "principles.html",
    "tools.html",
    "demos.html",
    "research.html",
    "progress.html",
    "support.html",
]

EN_HTML_PAGES = CORE_EN_PAGES + REQUIRED_DEMO_PAGES + REQUIRED_PAPER_PAGES
CZ_HTML_PAGES = [f"cz/{p}" for p in EN_HTML_PAGES]
REQUIRED_HTML_PAGES = EN_HTML_PAGES + CZ_HTML_PAGES + ["404.html"]

REQUIRED_DEMO_FILES = [
    "k02_argyrodite_demo.html",
    "k13_metabolic_sl_demo.html",
    "k16_wash_trading_demo.html",
    "k16_public_demo_cert.lean",
    "k04_lean_fasttrack_demo.html",
    "k07_microct_anisotropy_demo.html",
]

REQUIRED_PAPER_FILES = [
    "etg-emcp-separation-2026.tex",
    "etg-emcp-separation-2026.md",
    "toric-electrolytes-2027.md",
    "metabolic-topology-2027.md",
    "lean4-low-ram-2027.md",
]

REQUIRED_AI_SEO_FILES = [
    "llms.txt",
    "llms-full.txt",
    "cz/llms.txt",
    "robots.txt",
    "sitemap.xml",
]

REQUIRED_HTTP_PATHS = (
    ["/", "/cz/"]
    + [f"/{p}" for p in REQUIRED_HTML_PAGES]
    + [
        "/data/metrics.json",
        "/data/links.json",
        "/data/demos.json",
        "/data/progress.json",
        "/data/findings.json",
        "/data/papers.json",
        "/data/audio-summaries.json",
        "/assets/style.css",
        "/assets/app.js",
        "/assets/reader.js",
        "/assets/theme-init.js",
        "/assets/favicon.svg",
        "/favicon.ico",
    ]
    + [f"/{f}" for f in REQUIRED_AI_SEO_FILES]
    + [f"/papers/{f}" for f in REQUIRED_PAPER_FILES]
    + [f"/demos/{f}" for f in REQUIRED_DEMO_FILES]
)

PERSONAL_WEBMAIL_DOMAINS = {
    "gmail.com",
    "googlemail.com",
    "seznam.cz",
    "email.cz",
    "post.cz",
    "centrum.cz",
    "volny.cz",
    "atlas.cz",
    "outlook.com",
    "hotmail.com",
    "live.com",
    "yahoo.com",
    "icloud.com",
    "me.com",
    "proton.me",
    "protonmail.com",
}

DEDICATED_PROJECT_EMAILS = {
    "oriented.cells@" + "gmail.com",
}

TEXT_SUFFIXES = {
    ".md",
    ".html",
    ".css",
    ".js",
    ".json",
    ".jsonc",
    ".yml",
    ".yaml",
    ".cff",
    ".txt",
    ".py",
    ".lean",
    ".tex",
    ".xml",
}
TEXT_NAMES = {"_headers", ".assetsignore"}


def _build_forbidden_literals() -> List[Tuple[str, str]]:
    """Construct forbidden IP-firewall patterns from fragments so this file stays clean."""
    return [
        ("win_user_path_bs", "C:\\" + "Users"),
        ("win_user_path_fs", "C:/" + "Users"),
        ("wsl_mount_path", "/mnt/" + "c/"),
        ("file_uri_scheme", "file" + "://"),
        ("c99_step_fn", "mn_" + "step_cube"),
        ("c99_abl_macro", "MN_" + "ABL_"),
        ("c99_mask_e", "edge_" + "mask"),
        ("c99_struct", "struct " + "mn_"),
        ("c99_neuron_type", "UnifiedQ3" + "SpikeNeuron"),
        ("c99_window_type", "UniversalK4" + "Window"),
        ("c99_sink_cap", "e_sink" + "_cap"),
        ("c99_engram", "p_" + "engram"),
        ("c99_mask_a", "ablation_" + "mask"),
        ("c99_hp_sh", "dc_hp_" + "shift"),
        ("old_latency_en_dash", "52\u2013" + "68"),
        ("old_latency_hyphen", "52-" + "68"),
        ("struct_byte_size_sp", "48 " + "B"),
        ("github_token_classic", "ghp" + "_"),
        ("github_token_fg", "github_" + "pat_"),
        ("pypi_token", "pypi-" + "AgE"),
        ("stripe_live_key", "sk_" + "live_"),
        ("personal_handle", "Prisma" + "Mind"),
    ]


def _build_forbidden_privacy_literals() -> List[Tuple[str, str]]:
    """Personal Czech tax/legal terms forbidden on all public-facing files (Privacy Firewall)."""
    return [
        ("tax_se_diac", "OS" + "V\u010c"),
        ("tax_se_ascii", "os" + "vc"),
        ("tax_pausal_diac", "pau\u0161\u00e1l" + "n\u00ed da\u0148"),
        ("tax_pausal_ascii", "pausal" + "ni dan"),
        ("tax_pausal_regime", "pau\u0161\u00e1l" + "n\u00edm re\u017eimu"),
        ("tax_band1_nom", "1. p\u00e1s" + "mo"),
        ("tax_band1_gen", "1. p\u00e1s" + "ma"),
        ("tax_reg_id", "I\u010c" + "O"),
        ("tax_trade_lic", "\u017eiv" + "nost"),
        ("tax_fs_nom", "Finan\u010dn\u00ed " + "spr\u00e1va"),
        ("tax_fs_gen", "Finan\u010dn\u00ed " + "spr\u00e1vy"),
        ("tax_soc_ins", "\u010cS" + "SZ"),
        ("tax_par2a", "\u00a7 " + "2a"),
        ("tax_adv26_sp", "9 " + "162"),
        ("tax_adv26_cp", "91" + "62"),
        ("priv_kp_ascii", "komunikacni" + "-profily"),
        ("priv_kp_diac", "komunika\u010dn\u00ed" + "-profily"),
        ("priv_kp_id", "KP" + "-0"),
        ("priv_kp17", "KP" + "-17"),
        ("priv_runbook", "launch-day-" + "runbook"),
        ("priv_ai_credits", "ai-kredity-" + "a-tokeny"),
    ]


def _build_standalone_internal_literals() -> List[Tuple[str, str]]:
    """Internal monorepo filenames forbidden in standalone public exports."""
    return [
        ("internal_strategy_doc", "strategie-a-" + "plan"),
        ("internal_feedback_doc", "zpetna-vazba-" + "teorie"),
        ("internal_triage_doc", "ai-triage-" + "protocol"),
        ("internal_websrc", "web-" + "src"),
    ]


def _build_forbidden_zone3_literals() -> List[Tuple[str, str]]:
    """Internal Zone-3/4 construction recipes & private module/tool names forbidden on public pages."""
    return [
        ("z3_opt_mod", "Optical" + "V4Common"),
        ("z3_rt_mod", "RetroTrace" + "Bridges"),
        ("z3_rxn_4g2_mul", "4\u00d7" + "G2"),
        ("z3_rxn_4g2_x", "4x" + "G2"),
        ("z3_rxn_5g2_mul", "5\u00d7" + "G2"),
        ("z3_rxn_5g2_x", "5x" + "G2"),
        ("z3_species_gld", "GL" + "D4"),
        ("z3_species_stat", "STAT" + "3+"),
        ("z3_noncop_osc", "non-coplanar " + "OSC4"),
        ("z3_vwg_en", "OSC4 " + "V-waveguide"),
        ("z3_vwg_cz", "OSC4 " + "V-vlnovod"),
        ("z3_soma", "2q " + "SOMA"),
        ("z3_exhaust_eq", "Q_waste \u2265 " + "3|Q_prod|"),
        ("z3_env2_en", "2-layer adaptive " + "envelopes"),
        ("z3_env2_cz", "2-vrstv\u00e9 adaptivn\u00ed " + "ob\u00e1lky"),
        ("z3_ir_us", "oc_" + "tir"),
        ("z3_ir_hy", "oc-" + "tir"),
        ("z3_hw_probe", "silicon_body" + "_probe"),
        ("z3_twire", "thermo" + "wire"),
        ("z3_sched", "hw_" + "board"),
        ("z3_prof", "hw_" + "xray"),
        ("z3_prof_hid", "_hw_" + "xray_hidden"),
        ("z3_bl_51", "b-" + "51"),
        ("z3_bl_48", "b-" + "48"),
        ("z3_bl_50", "b-" + "50"),
        ("z3_salt3", "salt_" + "3"),
        ("z3_kern_f4", "fused" + "4"),
        ("z3_kern_o67", "opt-" + "67"),
        ("z3_k17", "k-" + "17"),
        ("z3_pgraph", "power" + "graph"),
        ("z3_gcycle", "grid" + "cycle"),
        ("z3_clanek1", "clanek-" + "1-"),
        ("z3_clanek2", "clanek-" + "2-"),
    ]


def _build_forbidden_zone3_regexes() -> List[Tuple[str, re.Pattern[str]]]:
    """Regex guards for internal wave task IDs and Zone-3/4 discovery IDs constructed from fragments."""
    return [
        ("z3_task_id", re.compile(r"\b" + "z" + r"(?:17[2-9]|18[0-9]|19[0-9]|200)\b", re.IGNORECASE)),
        ("z3_obj_priv", re.compile(r"\b" + "obj-" + r"(?:0[89]|1[1246])\b", re.IGNORECASE)),
    ]


def _build_anti_stale_rules() -> List[Tuple[str, Tuple[str, ...], str, str]]:
    """Construct anti-stale / deprecated-provider checks from fragments so this script stays self-clean."""
    deprecated_mor_url = "polar" + ".sh"
    deprecated_ch_key = "polar_" + "sponsorship"
    deprecated_monthly = "polar " + "monthly"
    deprecated_funding = "polar" + ":"
    donation_files = (
        "web:support.html",
        "web:cz/support.html",
        "web:data/links.json",
        "web:assets/app.js",
        "pub:templates/org-dot-github/FUNDING.yml",
        "pub:templates/org-dot-github/profile/README.md",
        "pub:vize-teze-uvod.md",
    )
    return [
        ("stale_deprecated_donation_mor_url", donation_files, deprecated_mor_url, "deprecated voluntary-donation provider URL"),
        ("stale_deprecated_donation_key", donation_files, deprecated_ch_key, "deprecated voluntary-donation channel key"),
        ("stale_deprecated_donation_tier", ("web:support.html", "web:cz/support.html"), deprecated_monthly, "deprecated voluntary-donation monthly tier"),
        ("stale_deprecated_funding_key", ("pub:templates/org-dot-github/FUNDING.yml",), deprecated_funding, "deprecated FUNDING.yml provider key"),
        (
            "stale_prelaunch_repos_en",
            ("web:support.html",),
            "finalizing our " + "open-source repositories",
            "pre-launch repositories banner on live support page",
        ),
        (
            "stale_prelaunch_repos_cz",
            ("web:cz/support.html",),
            "nejprve dotahujeme " + "ve\u0159ejn\u00e9 open-source repozit\u00e1\u0159e",
            "pre-launch Czech repositories banner on live support page",
        ),
        (
            "stale_prelaunch_tools_meta",
            ("web:tools.html",),
            "prepared for " + "release",
            "pre-launch 'prepared for release' phrasing on live tools page",
        ),
        (
            "stale_future_principles_doc",
            ("pub:principy-stabilnich-systemu.md",),
            "pro budouc\u00ed " + "sekci /principles",
            "pre-launch 'future /principles' phrasing in principles guide",
        ),
    ]


def _build_forbidden_privacy_regexes() -> List[Tuple[str, re.Pattern[str]]]:
    """Regex guards for internal profile IDs constructed from fragments."""
    return [
        ("priv_kp_prefix", re.compile(r"\b" + "kp" + r"-\w*", re.IGNORECASE)),
    ]


def _read_text_cached(path: Path, text_cache: Dict[Path, str] | None) -> str:
    if text_cache is not None and path in text_cache:
        return text_cache[path]
    content = path.read_text(encoding="utf-8")
    if text_cache is not None:
        text_cache[path] = content
    return content


class SiteHTMLInspector(HTMLParser):
    """Collects metrics slots, single-language checks, SEO tags, hero CTAs, link slots, SVGs, and CSP violations."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.html_lang = ""
        self.data_base_path = ""
        self.data_launch_mode = ""
        self.ids: Set[str] = set()
        self.lang_counts: Dict[str, int] = {"en": 0, "cz": 0}
        self.metric_slots: List[Tuple[str, str]] = []
        self.links: List[Tuple[str, str]] = []
        self.external_resource_urls: List[str] = []
        self.external_anchor_urls: List[str] = []
        self.external_seo_urls: List[str] = []
        self.csp_violations: List[str] = []
        self.svg_diagram_count = 0
        self.theme_buttons: Set[str] = set()
        self.lang_switch_links: Dict[str, str] = {}
        self.script_srcs: Set[str] = set()
        self.stylesheets: Set[str] = set()
        self.has_viewport = False
        self.canonical_hrefs: List[str] = []
        self.hreflangs: Dict[str, str] = {}
        self.llms_alt_hrefs: List[str] = []
        self.og_props: Dict[str, str] = {}
        self.hero_cta_count = 0
        self.link_slots: List[Tuple[str, str, Set[str]]] = []
        self.metric_values_text: List[str] = []
        self.visible_text_parts: List[str] = []
        self.has_glossary = False
        self.has_reader_root = False
        self.reader_page_id = ""
        self.reader_lang = ""

        self._metric_stack: List[Tuple[int, str, List[str]]] = []
        self._metric_card_val_stack: List[Tuple[int, List[str]]] = []
        self._depth = 0
        self._in_hero_depth = 0
        self._in_hero_actions_depth = 0
        self._in_non_visible = 0

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, str | None]]) -> None:
        self._depth += 1
        tl = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        cls_tokens = set(attr_map.get("class", "").split())

        if tl == "html":
            self.html_lang = attr_map.get("lang", "").lower()
            self.data_base_path = attr_map.get("data-base-path", "")
            self.data_launch_mode = attr_map.get("data-launch-mode", "")

        if tl in {"script", "style", "head"}:
            self._in_non_visible += 1

        if "id" in attr_map and attr_map["id"]:
            self.ids.add(attr_map["id"])

        lang = attr_map.get("data-lang", "")
        if lang in self.lang_counts:
            self.lang_counts[lang] += 1

        if tl == "svg" and "diagram-svg" in cls_tokens:
            self.svg_diagram_count += 1

        if tl == "details" and "glossary-box" in cls_tokens:
            self.has_glossary = True

        if "data-reader-root" in attr_map:
            self.has_reader_root = True
            self.reader_page_id = attr_map.get("data-page-id", "")
            self.reader_lang = attr_map.get("data-reader-lang", "")

        if tl == "section" and "hero" in cls_tokens and self._in_hero_depth == 0:
            self._in_hero_depth = self._depth
        if self._in_hero_depth > 0 and tl == "div" and "actions" in cls_tokens and self._in_hero_actions_depth == 0:
            self._in_hero_actions_depth = self._depth
        if self._in_hero_actions_depth > 0 and tl == "a":
            self.hero_cta_count += 1

        if "metric-value" in cls_tokens:
            self._metric_card_val_stack.append((self._depth, []))

        for key in attr_map:
            if key.startswith("on"):
                self.csp_violations.append(f"inline event handler <{tl} {key}=...>")
            if key == "style":
                self.csp_violations.append(f"inline style attribute on <{tl}>")

        if tl == "style":
            self.csp_violations.append("inline <style> tag")

        if tl == "meta":
            if attr_map.get("name", "").lower() == "viewport" and "width=device-width" in attr_map.get("content", "").lower():
                self.has_viewport = True
            prop = attr_map.get("property", "").lower()
            if prop.startswith("og:"):
                self.og_props[prop] = attr_map.get("content", "")

        if tl == "link":
            rel_val = attr_map.get("rel", "").lower()
            href_val = attr_map.get("href", "").strip()
            if rel_val == "stylesheet" and href_val:
                self.stylesheets.add(href_val)
            elif rel_val == "canonical" and href_val:
                self.canonical_hrefs.append(href_val)
            elif rel_val == "alternate" and href_val:
                hl = attr_map.get("hreflang", "").lower()
                if hl:
                    self.hreflangs[hl] = href_val
                if attr_map.get("type", "").lower() == "text/plain" and "llms.txt" in href_val:
                    self.llms_alt_hrefs.append(href_val)

        if tl == "script":
            src_val = attr_map.get("src", "").strip()
            if not src_val:
                self.csp_violations.append("inline <script> block without src")
            else:
                self.script_srcs.add(src_val)

        if tl == "button" and "data-set-theme" in attr_map:
            self.theme_buttons.add(attr_map["data-set-theme"])

        if tl == "a" and "data-lang-switch" in attr_map:
            self.lang_switch_links[attr_map["data-lang-switch"].lower()] = attr_map.get("href", "").strip()

        if tl == "a" and "data-link-slot" in attr_map:
            self.link_slots.append((attr_map["data-link-slot"].strip(), attr_map.get("href", "").strip(), cls_tokens))

        for ref_attr in ("href", "src", "action", "poster"):
            val = attr_map.get(ref_attr, "").strip()
            if not val:
                continue
            low = val.lower()
            if low.startswith(("http://", "https://", "//")):
                if tl == "a" and ref_attr == "href":
                    self.external_anchor_urls.append(val)
                elif tl == "link" and ref_attr == "href" and attr_map.get("rel", "").lower() in {"canonical", "alternate"}:
                    self.external_seo_urls.append(val)
                else:
                    self.external_resource_urls.append(f"<{tl} {ref_attr}={val}>")
            elif not low.startswith(("mailto:", "tel:", "data:")):
                self.links.append((ref_attr, val))

        if "data-metric" in attr_map:
            self._metric_stack.append((self._depth, attr_map["data-metric"], []))

    def handle_startendtag(self, tag: str, attrs: List[Tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_data(self, data: str) -> None:
        if self._metric_stack:
            for _, _, buf in self._metric_stack:
                buf.append(data)
        if self._metric_card_val_stack:
            for _, buf in self._metric_card_val_stack:
                buf.append(data)
        if self._in_non_visible == 0:
            self.visible_text_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        tl = tag.lower()
        if tl in {"script", "style", "head"}:
            self._in_non_visible = max(0, self._in_non_visible - 1)
        if self._in_hero_actions_depth == self._depth:
            self._in_hero_actions_depth = 0
        if self._in_hero_depth == self._depth:
            self._in_hero_depth = 0
        while self._metric_stack and self._metric_stack[-1][0] == self._depth:
            _, key, buf = self._metric_stack.pop()
            text = " ".join("".join(buf).split())
            self.metric_slots.append((key, text))
        while self._metric_card_val_stack and self._metric_card_val_stack[-1][0] == self._depth:
            _, buf = self._metric_card_val_stack.pop()
            self.metric_values_text.append(" ".join("".join(buf).split()))
        self._depth = max(0, self._depth - 1)


def _format_en(n: int) -> str:
    return f"{n:,}"


def _format_cz(n: int) -> str:
    return f"{n:,}".replace(",", " ")


def check_metrics_json(web_root: Path, errors: List[str]) -> Tuple[Dict[str, object], Dict[str, str]]:
    metrics_path = web_root / "data" / "metrics.json"
    if not metrics_path.is_file():
        errors.append("Missing data/metrics.json")
        return {}, {}

    try:
        data = json.loads(metrics_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"Invalid JSON in data/metrics.json: {exc}")
        return {}, {}

    for field in (
        "schema_version",
        "project_name",
        "sync_commit",
        "sync_date",
        "k02_version",
        "k13_version",
        "k16_version",
        "cubical_dec_version",
        "toric_loop_cert_version",
        "counts",
        "values",
    ):
        if field not in data:
            errors.append(f"data/metrics.json missing required top-level field '{field}'")
    if errors:
        return {}, {}

    c = data["counts"]
    v = data["values"]

    if c["theorems_core"] + c["theorems_math_probes"] + c["theorems_physics"] != c["theorems_research"]:
        errors.append("metrics.json arithmetic mismatch: core + math_probes + physics != theorems_research")
    if c["theorems_research"] + c["theorems_m3_libs"] != c["theorems_total"]:
        errors.append("metrics.json arithmetic mismatch: theorems_research + theorems_m3_libs != theorems_total")
    m3_sum = (
        c["m3_exact_rank_cert"]
        + c["m3_exact_knot_z"]
        + c["m3_cubical_dec"]
        + c["m3_period_schur_z"]
        + c["m3_toric_loop_cert"]
    )
    if m3_sum != c["theorems_m3_libs"]:
        errors.append(f"metrics.json arithmetic mismatch: sum(m3 libs)={m3_sum} != {c['theorems_m3_libs']}")
    mod_sum = c["modules_core"] + c["modules_math_probes"] + c["modules_m3_libs"] + c["modules_physics"]
    if mod_sum != c["modules_total"]:
        errors.append(f"metrics.json arithmetic mismatch: sum(modules)={mod_sum} != {c['modules_total']}")
    if c["rng_count"] != 0 or c["sorry_count"] != 0:
        errors.append("metrics.json expects rng_count == 0 and sorry_count == 0")
    if c.get("principles_count") != 8:
        errors.append(f"metrics.json expects principles_count == 8, got {c.get('principles_count')}")
    if c.get("live_github_repos") != c.get("lean_m3_packages", 0) + c.get("live_mit_python_repos", 0):
        errors.append("metrics.json arithmetic mismatch: live_github_repos != lean_m3_packages + live_mit_python_repos")
    if c.get("papers_count") != 4:
        errors.append(f"metrics.json expects papers_count == 4, got {c.get('papers_count')}")

    expected_values = {
        "sync_commit": data["sync_commit"],
        "sync_date": data["sync_date"],
        "k02_version": data["k02_version"],
        "k13_version": data["k13_version"],
        "k16_version": data["k16_version"],
        "cubical_dec_version": data["cubical_dec_version"],
        "toric_loop_cert_version": data["toric_loop_cert_version"],
        "principles_count": str(c["principles_count"]),
        "theorems_total_en": _format_en(c["theorems_total"]),
        "theorems_total_cz": _format_cz(c["theorems_total"]),
        "theorems_research_en": _format_en(c["theorems_research"]),
        "theorems_research_cz": _format_cz(c["theorems_research"]),
        "theorems_core_en": _format_en(c["theorems_core"]),
        "theorems_core_cz": _format_cz(c["theorems_core"]),
        "theorems_math_probes_en": _format_en(c["theorems_math_probes"]),
        "theorems_math_probes_cz": _format_cz(c["theorems_math_probes"]),
        "theorems_physics": str(c["theorems_physics"]),
        "theorems_m3_libs": str(c["theorems_m3_libs"]),
        "modules_total": str(c["modules_total"]),
        "modules_core": str(c["modules_core"]),
        "modules_math_probes": str(c["modules_math_probes"]),
        "modules_m3_libs": str(c["modules_m3_libs"]),
        "modules_physics": str(c["modules_physics"]),
        "m3_exact_rank_cert": str(c["m3_exact_rank_cert"]),
        "m3_exact_knot_z": str(c["m3_exact_knot_z"]),
        "m3_cubical_dec": str(c["m3_cubical_dec"]),
        "m3_period_schur_z": str(c["m3_period_schur_z"]),
        "m3_toric_loop_cert": str(c["m3_toric_loop_cert"]),
        "m3_tamper_rejected": str(c["m3_tamper_rejected"]),
        "python_a3_packages": str(c["python_a3_packages"]),
        "lean_m3_packages": str(c["lean_m3_packages"]),
        "mit_export_ready_packages": str(c["mit_export_ready_packages"]),
        "live_github_repos": str(c["live_github_repos"]),
        "live_mit_python_repos": str(c["live_mit_python_repos"]),
        "demos_count": str(c["demos_count"]),
        "papers_count": str(c["papers_count"]),
        "manuscripts_completed": str(c["manuscripts_completed"]),
        "core_scripts": str(c["core_scripts"]),
        "physics_probes": str(c["physics_probes"]),
        "complexity_probes": str(c["complexity_probes"]),
        "rng_count": str(c["rng_count"]),
        "sorry_count": str(c["sorry_count"]),
        "bigg_models": str(c["bigg_models"]),
        "bigg_fba_blind_pools_en": _format_en(c["bigg_fba_blind_pools"]),
        "bigg_fba_blind_pools_cz": _format_cz(c["bigg_fba_blind_pools"]),
        "bigg_sl_candidates": str(c["bigg_sl_candidates"]),
        "spike_channels_en": _format_en(c["spike_channels"]),
        "spike_channels_cz": _format_cz(c["spike_channels"]),
    }

    for k, expected in expected_values.items():
        actual = v.get(k)
        if actual != expected:
            errors.append(f"metrics.json value drift for '{k}': expected '{expected}', got '{actual}'")

    return data, {str(k): str(val) for k, val in v.items()}


def _has_angle_placeholder(obj: object) -> bool:
    if isinstance(obj, str):
        return "<" in obj or ">" in obj
    if isinstance(obj, dict):
        return any(_has_angle_placeholder(v) for v in obj.values())
    if isinstance(obj, list):
        return any(_has_angle_placeholder(v) for v in obj)
    return False


def _validate_project_email(addr: str, field_name: str, errors: List[str]) -> str:
    email_re = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
    cleaned = addr.strip()
    if not cleaned:
        return ""
    if not email_re.match(cleaned):
        errors.append(f"data/links.json invalid email format in '{field_name}': '{cleaned}'")
        return ""
    lowered = cleaned.lower()
    if lowered in DEDICATED_PROJECT_EMAILS:
        return lowered
    domain = lowered.rsplit("@", 1)[1]
    if domain in PERSONAL_WEBMAIL_DOMAINS:
        errors.append(
            f"data/links.json '{field_name}' must use a dedicated project address, not personal webmail '{domain}'"
        )
        return ""
    return lowered


def _validate_links_url(
    val: str,
    field_name: str,
    allow_mailto: bool,
    require_path_handle: bool,
    live_mode: bool,
    errors: List[str],
) -> None:
    cleaned = val.strip()
    if not cleaned:
        return
    if any(ch.isspace() for ch in cleaned):
        errors.append(f"data/links.json '{field_name}' must not contain whitespace: '{cleaned}'")
        return
    parsed = urllib.parse.urlparse(cleaned)
    scheme = parsed.scheme.lower()
    if allow_mailto and scheme == "mailto":
        if not parsed.path.strip():
            errors.append(f"data/links.json '{field_name}' mailto: URL missing address")
        elif live_mode:
            _validate_project_email(parsed.path, field_name, errors)
        return
    if scheme != "https" or not parsed.netloc or not parsed.hostname:
        errors.append(
            f"data/links.json '{field_name}' must be a valid https:// URL with non-empty host, got '{cleaned}'"
        )
        return
    if live_mode and require_path_handle:
        segments = [seg for seg in parsed.path.split("/") if seg]
        if not segments:
            errors.append(
                f"data/links.json live '{field_name}' missing account handle in URL path: '{cleaned}'"
            )
        elif parsed.hostname.lower() == "github.com" and segments[0].lower() == "sponsors" and len(segments) < 2:
            errors.append(
                f"data/links.json live '{field_name}' missing sponsor handle after /sponsors/: '{cleaned}'"
            )


def check_links_json(web_root: Path, errors: List[str]) -> Tuple[str, str, Dict[str, object]]:
    """Validate single Live Switch data/links.json schema and return (mode, email, payload)."""
    links_path = web_root / "data" / "links.json"
    if not links_path.is_file():
        errors.append("Missing data/links.json")
        return "missing", "", {}

    try:
        data = json.loads(links_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"Invalid JSON in data/links.json: {exc}")
        return "invalid", "", {}

    if not isinstance(data, dict):
        errors.append("data/links.json root must be a JSON object")
        return "invalid", "", {}

    for field in ("schema_version", "launch_mode", "site_url", "github_org_url", "contact_email", "channels"):
        if field not in data:
            errors.append(f"data/links.json missing required top-level field '{field}'")

    launch_mode = str(data.get("launch_mode", ""))
    if launch_mode not in {"staging", "live"}:
        errors.append(f"data/links.json launch_mode must be 'staging' or 'live', got '{launch_mode}'")

    channels = data.get("channels")
    required_channels = ("micro_donation", "github_sponsors", "major_sponsor_contact")
    handle_channels = {"micro_donation", "github_sponsors"}
    deprecated_ch = "polar_" + "sponsorship"
    if not isinstance(channels, dict):
        errors.append("data/links.json 'channels' must be an object")
        return launch_mode or "invalid", "", data
    if deprecated_ch in channels:
        errors.append(f"data/links.json must not include deprecated donation channel '{deprecated_ch}'")

    live_mode = launch_mode == "live"

    for url_field in ("site_url", "github_org_url"):
        val = str(data.get(url_field, "")).strip()
        if val:
            _validate_links_url(
                val,
                url_field,
                allow_mailto=False,
                require_path_handle=(url_field == "github_org_url"),
                live_mode=live_mode,
                errors=errors,
            )
        elif live_mode:
            errors.append(f"data/links.json live '{url_field}' must be a non-empty https:// URL")

    for ch_name in required_channels:
        ch = channels.get(ch_name)
        if not isinstance(ch, dict):
            errors.append(f"data/links.json missing channel object '{ch_name}'")
            continue
        if not isinstance(ch.get("enabled"), bool):
            errors.append(f"data/links.json channel '{ch_name}' missing boolean 'enabled'")
        if not isinstance(ch.get("provider"), str) or not ch["provider"].strip():
            errors.append(f"data/links.json channel '{ch_name}' missing non-empty string 'provider'")
        if not isinstance(ch.get("url"), str):
            errors.append(f"data/links.json channel '{ch_name}' missing string 'url'")
            continue
        ch_url = ch["url"].strip()
        if ch_url:
            _validate_links_url(
                ch_url,
                f"channels.{ch_name}.url",
                allow_mailto=(ch_name == "major_sponsor_contact"),
                require_path_handle=(ch_name in handle_channels and bool(ch.get("enabled"))),
                live_mode=live_mode,
                errors=errors,
            )

    allowed_live_email = ""
    if live_mode:
        if _has_angle_placeholder(data):
            errors.append("data/links.json in 'live' mode must not contain any '<...>' placeholder")

        contact_email = str(data.get("contact_email", "")).strip()
        if contact_email:
            allowed_live_email = _validate_project_email(contact_email, "contact_email", errors)

        active_donation_channels = 0
        for ch_name in required_channels:
            ch = channels.get(ch_name)
            if not isinstance(ch, dict):
                continue
            enabled = bool(ch.get("enabled"))
            url = str(ch.get("url", "")).strip()
            if enabled:
                if ch_name in handle_channels:
                    active_donation_channels += 1
                if not url:
                    errors.append(f"data/links.json live channel '{ch_name}' is enabled but url is empty")
            elif url:
                errors.append(f"data/links.json live disabled channel '{ch_name}' must have empty url='', got '{url}'")

            if ch_name == "major_sponsor_contact":
                ch_email = str(ch.get("email", "")).strip()
                if ch_email:
                    validated = _validate_project_email(ch_email, "channels.major_sponsor_contact.email", errors)
                    if allowed_live_email and validated and validated != allowed_live_email:
                        errors.append("data/links.json channels.major_sponsor_contact.email must match contact_email")
                    elif validated and not allowed_live_email:
                        allowed_live_email = validated

        if active_donation_channels < 1 and not allowed_live_email:
            major_ch = channels.get("major_sponsor_contact")
            has_contact = isinstance(major_ch, dict) and bool(major_ch.get("enabled")) and bool(str(major_ch.get("url", "")).strip())
            if not has_contact:
                errors.append("data/links.json in 'live' mode requires at least one enabled contact or support channel")

    repos = data.get("repos")
    if repos is not None:
        if not isinstance(repos, dict):
            errors.append("data/links.json 'repos' must be an object when provided")
        else:
            for repo_key, repo_url in repos.items():
                if not isinstance(repo_url, str):
                    errors.append(f"data/links.json repos.{repo_key} must be a string")
                    continue
                if repo_url.strip():
                    _validate_links_url(
                        repo_url,
                        f"repos.{repo_key}",
                        allow_mailto=False,
                        require_path_handle=True,
                        live_mode=live_mode,
                        errors=errors,
                    )

    return launch_mode, allowed_live_email, data


def _build_allowed_live_urls(links_data: Dict[str, object]) -> Set[str]:
    allowed: Set[str] = set()
    for key in ("site_url", "github_org_url"):
        val = str(links_data.get(key, "")).strip()
        if val.startswith("https://"):
            allowed.add(val)
    repos = links_data.get("repos", {})
    if isinstance(repos, dict):
        for val in repos.values():
            if isinstance(val, str) and val.strip().startswith("https://"):
                allowed.add(val.strip())
    channels = links_data.get("channels", {})
    if isinstance(channels, dict):
        for ch in channels.values():
            if isinstance(ch, dict) and ch.get("enabled") is True:
                u = str(ch.get("url", "")).strip()
                if u.startswith("https://"):
                    allowed.add(u)
    return allowed


def check_html_and_assets(
    web_root: Path,
    metric_values: Dict[str, str],
    links_mode: str,
    links_data: Dict[str, object],
    errors: List[str],
) -> Dict[str, object]:
    inspectors: Dict[str, SiteHTMLInspector] = {}
    total_metric_slots = 0
    metric_drift = 0
    total_html_links = 0
    single_lang_ok = True
    hero_cta_max = 0
    live_stale_fallback_hrefs = 0

    live_mode = links_mode == "live"
    allowed_site_url = (
        str(links_data.get("site_url", "")).strip().rstrip("/")
        if live_mode and str(links_data.get("site_url", "")).strip().startswith("https://")
        else DEFAULT_SITE_URL
    )
    allowed_anchor_urls = _build_allowed_live_urls(links_data) if live_mode else set()

    for page in REQUIRED_HTML_PAGES:
        path = web_root / page
        if not path.is_file():
            errors.append(f"Missing required HTML page: {page}")
            single_lang_ok = False
            continue
        inspector = SiteHTMLInspector()
        inspector.feed(path.read_text(encoding="utf-8"))
        inspector.close()
        inspectors[page] = inspector

        is_cz = page.startswith("cz/")
        is_404 = page == "404.html"

        if not is_404:
            expected_lang = "cs" if is_cz else "en"
            expected_base = ".." if is_cz else "."
            if inspector.html_lang != expected_lang:
                single_lang_ok = False
                errors.append(f"{page}: expected <html lang='{expected_lang}'>, got '{inspector.html_lang}'")
            if inspector.data_base_path != expected_base:
                single_lang_ok = False
                errors.append(f"{page}: expected data-base-path='{expected_base}', got '{inspector.data_base_path}'")
            if inspector.lang_counts["en"] != 0 or inspector.lang_counts["cz"] != 0:
                single_lang_ok = False
                errors.append(f"{page}: SINGLE_LANG_DOM violation — mixed data-lang attributes remain ({inspector.lang_counts})")
            if len(inspector.canonical_hrefs) != 1:
                single_lang_ok = False
                errors.append(f"{page}: expected exactly 1 <link rel='canonical'>, found {len(inspector.canonical_hrefs)}")
            for req_hl in ("en", "cs", "x-default"):
                if req_hl not in inspector.hreflangs:
                    single_lang_ok = False
                    errors.append(f"{page}: missing <link rel='alternate' hreflang='{req_hl}'>")
            if not inspector.llms_alt_hrefs:
                single_lang_ok = False
                errors.append(f"{page}: missing <link rel='alternate' type='text/plain' href='.../llms.txt'>")
            for req_og in ("og:title", "og:description", "og:type", "og:url", "og:locale"):
                if not inspector.og_props.get(req_og):
                    single_lang_ok = False
                    errors.append(f"{page}: missing OpenGraph meta '{req_og}'")
            expected_locale = "cs_CZ" if is_cz else "en_US"
            if inspector.og_props.get("og:locale") != expected_locale:
                single_lang_ok = False
                errors.append(f"{page}: expected og:locale='{expected_locale}', got '{inspector.og_props.get('og:locale')}'")
            if set(inspector.lang_switch_links.keys()) != {"en", "cz"}:
                single_lang_ok = False
                errors.append(f"{page}: missing static EN|CZ <a data-lang-switch> links ({inspector.lang_switch_links})")

        if not inspector.metric_slots:
            errors.append(f"{page}: expected at least one data-metric slot")

        for key, fallback_text in inspector.metric_slots:
            total_metric_slots += 1
            if key not in metric_values:
                metric_drift += 1
                errors.append(f"{page}: unknown data-metric key '{key}'")
            elif fallback_text != metric_values[key]:
                metric_drift += 1
                errors.append(
                    f"{page}: anti-drift mismatch on data-metric='{key}': "
                    f"HTML='{fallback_text}' vs metrics.json='{metric_values[key]}'"
                )

        for ext in inspector.external_resource_urls:
            errors.append(f"{page}: forbidden external resource URL {ext}")
        for seo_u in inspector.external_seo_urls:
            if not seo_u.startswith(allowed_site_url + "/") and seo_u != allowed_site_url:
                errors.append(f"{page}: SEO link '{seo_u}' does not match allowed site_url '{allowed_site_url}'")
        for ext_a in inspector.external_anchor_urls:
            if not live_mode:
                errors.append(f"{page}: forbidden external anchor URL in staging mode '{ext_a}'")
            elif ext_a not in allowed_anchor_urls:
                errors.append(f"{page}: unwhitelisted external anchor URL in live mode '{ext_a}'")

        if live_mode:
            if not is_404 and inspector.data_launch_mode != "live":
                errors.append(f"{page}: live mode requires pre-baked data-launch-mode='live' on <html>")
            for slot, href, cls_tokens in inspector.link_slots:
                if slot == "github_org" or slot.startswith("repo:"):
                    expected_url = (
                        str(links_data.get("github_org_url", "")).strip()
                        if slot == "github_org"
                        else str((links_data.get("repos") or {}).get(slot[5:], "")).strip()
                    )
                    if (
                        "support.html" in href
                        or href.startswith("#")
                        or not href.startswith("https://github.com/")
                        or (expected_url and href != expected_url)
                    ):
                        live_stale_fallback_hrefs += 1
                        errors.append(
                            f"{page}: LIVE_STALE_FALLBACK_HREF on slot '{slot}': href='{href}' (expected '{expected_url}')"
                        )
                    if "is-hidden" in cls_tokens or "btn-disabled" in cls_tokens:
                        live_stale_fallback_hrefs += 1
                        errors.append(f"{page}: live active slot '{slot}' must not be hidden/disabled")

        for csp in inspector.csp_violations:
            errors.append(f"{page}: CSP violation: {csp}")
        if not inspector.has_viewport:
            errors.append(f"{page}: missing responsive <meta name='viewport' content='width=device-width, ...'>")
        expected_css = "../assets/style.css" if is_cz else "assets/style.css"
        expected_init = "../assets/theme-init.js" if is_cz else "assets/theme-init.js"
        expected_app = "../assets/app.js" if is_cz else "assets/app.js"
        css_paths = {s.split("?", 1)[0] for s in inspector.stylesheets}
        script_paths = {s.split("?", 1)[0] for s in inspector.script_srcs}
        if expected_css not in css_paths:
            errors.append(f"{page}: missing <link rel='stylesheet' href='{expected_css}'>")
        if inspector.theme_buttons != {"system", "light", "dark"}:
            errors.append(
                f"{page}: expected 3-state theme switcher (system/light/dark), found {sorted(inspector.theme_buttons)}"
            )
        if expected_init not in script_paths:
            errors.append(f"{page}: missing external FOUC-guard <script src='{expected_init}'>")
        if expected_app not in script_paths:
            errors.append(f"{page}: missing external <script src='{expected_app}'>")

        if not is_404:
            nav_targets = {tgt for attr, tgt in inspector.links if attr == "href"}
            for req_nav in ("index.html", "principles.html", "tools.html", "demos.html", "research.html", "progress.html", "support.html", "llms.txt"):
                if req_nav not in nav_targets:
                    errors.append(f"{page}: missing top/footer link to '{req_nav}'")

        if page in {"index.html", "cz/index.html"}:
            hero_cta_max = max(hero_cta_max, inspector.hero_cta_count)
            if inspector.hero_cta_count < 1 or inspector.hero_cta_count > 2:
                errors.append(f"{page}: HERO_CTA_COUNT={inspector.hero_cta_count} violates 1..2 limit (rho < 0.35)")
            if len(inspector.metric_values_text) < 4:
                errors.append(f"{page}: expected 4 hero metric cards, found {len(inspector.metric_values_text)}")
            else:
                if inspector.metric_values_text[0] != "405":
                    errors.append(f"{page}: primary metric card #1 must be '405', got '{inspector.metric_values_text[0]}'")
                if inspector.metric_values_text[2] != "9":
                    errors.append(f"{page}: tools metric card #3 must be '9', got '{inspector.metric_values_text[2]}'")

        if page in {
            "index.html",
            "cz/index.html",
            "principles.html",
            "cz/principles.html",
            "tools.html",
            "cz/tools.html",
            "demos.html",
            "cz/demos.html",
            "research.html",
            "cz/research.html",
            "progress.html",
            "cz/progress.html",
        }:
            if not inspector.has_glossary:
                errors.append(f"{page}: missing collapsible <details class='glossary-box'> plain-language glossary")

        if page in {"principles.html", "cz/principles.html"}:
            if inspector.svg_diagram_count < 2:
                errors.append(f"{page}: expected >= 2 inline SVG diagrams, found {inspector.svg_diagram_count}")

    # Verify every internal link and anchor target relative to each page's directory
    target_is_file_cache: Dict[str, bool] = {}
    for page, inspector in inspectors.items():
        page_dir = (web_root / page).parent
        for ref_attr, raw_target in inspector.links:
            total_html_links += 1
            target_file, _, frag = raw_target.partition("#")
            target_file, _, _query = target_file.partition("?")
            if not target_file:
                if frag and frag not in inspector.ids:
                    errors.append(f"{page}: broken same-page anchor '#{frag}'")
                continue
            resolved_path = os.path.normpath(os.path.join(str(page_dir), target_file))
            exists_ok = target_is_file_cache.get(resolved_path)
            if exists_ok is None:
                exists_ok = os.path.isfile(resolved_path)
                target_is_file_cache[resolved_path] = exists_ok
            if not exists_ok:
                errors.append(f"{page}: broken relative {ref_attr}='{raw_target}'")
                continue
            try:
                rel_target = Path(resolved_path).relative_to(web_root).as_posix()
            except ValueError:
                rel_target = ""
            if frag and rel_target in inspectors and frag not in inspectors[rel_target].ids:
                errors.append(f"{page}: broken anchor '{raw_target}' (missing id='{frag}' in {rel_target})")

    # Check CSS and JS for external URLs and theme support invariants
    external_re = re.compile(r"https?://|//fonts\.|//cdn\.", re.IGNORECASE)
    for asset_rel in ("assets/style.css", "assets/app.js", "assets/theme-init.js"):
        asset_path = web_root / asset_rel
        if not asset_path.is_file():
            errors.append(f"Missing required asset: {asset_rel}")
            continue
        content = asset_path.read_text(encoding="utf-8")
        if external_re.search(content):
            errors.append(f"{asset_rel}: contains external URL reference")
        if asset_rel == "assets/theme-init.js" and asset_path.stat().st_size >= 500:
            errors.append(f"assets/theme-init.js too large ({asset_path.stat().st_size} B >= 500 B)")
        if asset_rel == "assets/style.css":
            for marker in ("@media (prefers-color-scheme: dark)", ':root[data-theme="dark"]', ':root[data-theme="light"]', ".glossary-box", ".ai-path-card"):
                if marker not in content:
                    errors.append(f"assets/style.css missing required rule '{marker}'")
        if asset_rel == "assets/app.js":
            for marker in ("oriented_cells_theme", "prefers-color-scheme: dark", "data-base-path"):
                if marker not in content:
                    errors.append(f"assets/app.js missing controller token '{marker}'")

    return {
        "inspectors": inspectors,
        "metric_slots": total_metric_slots,
        "metric_drift": metric_drift,
        "html_links": total_html_links,
        "single_lang_ok": single_lang_ok,
        "hero_cta_max": hero_cta_max,
        "live_stale_fallback_hrefs": live_stale_fallback_hrefs,
    }


def check_terminology_and_jargon(
    web_root: Path,
    audit_root: Path,
    is_monorepo: bool,
    inspectors: Dict[str, SiteHTMLInspector],
    errors: List[str],
    text_cache: Dict[Path, str] | None = None,
) -> int:
    """Permanent terminology & jargon gate (TERMINOLOGY_ERRORS = 0):
    1. Bans calling total/internal theorem counts 'public theorems' / 'veřejných vět'
       across HTML pages, llms*.txt, .github profile README, and audio/*.md.
    2. Bans 'atraktor'/'attractor' and internal catalog codes A3/M3/K-XX/MT-22/[F11]
       on index.html & cz/index.html visible text.
    3. Bans awkward 'bez-float*' across all Czech web pages, cz/llms.txt, audio/overview-cz.md,
       progress.json, and findings.json.
    """
    term_errors = 0

    def fail(msg: str) -> None:
        nonlocal term_errors
        term_errors += 1
        errors.append(f"TERMINOLOGY_ERROR: {msg}")

    internal_nums = r"(?:3[,\s]?(?:497|092|437|032)|1[,\s]?(?:360|374|330)|358|342)"
    false_friend_en_a = re.compile(
        rf"\b{internal_nums}\b[^.\n]{{0,35}}\bpublic\s+(?:`?PURE`?\s+)?(?:Lean\s*4\s+)?theorems\b",
        re.IGNORECASE,
    )
    false_friend_en_b = re.compile(
        rf"\bpublic\s+(?:`?PURE`?\s+)?(?:Lean\s*4\s+)?theorems\b[^.\n]{{0,35}}\b(?:{internal_nums}|109\s+modules|107\s+modules)\b",
        re.IGNORECASE,
    )
    false_friend_cz_a = re.compile(
        rf"\b{internal_nums}\b[^.\n]{{0,35}}\bve\u0159ejn\u00fdch\s+(?:`?PURE`?\s+)?(?:Lean\s*4\s+)?v\u011bt\b",
        re.IGNORECASE,
    )
    false_friend_cz_b = re.compile(
        rf"\bve\u0159ejn\u00fdch\s+(?:`?PURE`?\s+)?(?:Lean\s*4\s+)?v\u011bt\b[^.\n]{{0,35}}\b(?:{internal_nums}|109\s+modul|107\s+modul)\b",
        re.IGNORECASE,
    )
    false_friend_hdr = re.compile(
        r"(?:Public|Ve\u0159ejn\u00e9)\s+(?:<code>)?PURE(?:</code>)?\s+(?:Theorems|v\u011bty)",
        re.IGNORECASE,
    )
    bez_float_re = re.compile(r"bez-?float", re.IGNORECASE)
    attractor_re = re.compile(r"\b(?:attractor|atraktor)\w*", re.IGNORECASE)
    index_jargon_re = re.compile(r"\b(?:A3|M3|K-(?:0[1-9]|1[0-7])|MT-22(?:/23)?)\b|\[F11\]")

    # 1. Check all generated HTML pages (visible text for false friends)
    for page, inspector in inspectors.items():
        vis = " ".join(inspector.visible_text_parts)
        raw = _read_text_cached(web_root / page, text_cache)
        for label, pat in (
            ("false_friend_en_num_pub", false_friend_en_a),
            ("false_friend_en_pub_num", false_friend_en_b),
            ("false_friend_cz_num_pub", false_friend_cz_a),
            ("false_friend_cz_pub_num", false_friend_cz_b),
        ):
            if pat.search(vis):
                fail(f"[{label}] internal/total theorem count labeled public in {page}")
        if page in {"research.html", "cz/research.html"} and false_friend_hdr.search(raw):
            fail(f"[false_friend_table_header] table header must not call internal core 'Public/Veřejné PURE' in {page}")
        if page in {"index.html", "cz/index.html"}:
            m_att = attractor_re.search(vis)
            if m_att:
                fail(f"[index_attractor] forbidden '{m_att.group(0)}' on {page}")
            m_jar = index_jargon_re.search(vis)
            if m_jar:
                fail(f"[index_catalog_code] forbidden internal code '{m_jar.group(0)}' on {page}")
        if page.startswith("cz/"):
            if bez_float_re.search(vis):
                fail(f"[cz_bez_float] awkward 'bez-float' found in {page}")

    # 2. Check llms*.txt, progress.json, findings.json, and monorepo profile README / audio scripts
    prose_targets: List[Tuple[Path, bool]] = [
        (web_root / "llms.txt", False),
        (web_root / "llms-full.txt", False),
        (web_root / "cz" / "llms.txt", True),
        (web_root / "data" / "progress.json", True),
        (web_root / "data" / "findings.json", True),
        (web_root / "data" / "audio-summaries.json", True),
    ]
    if is_monorepo:
        prose_targets.extend(
            [
                (audit_root / "templates" / "org-dot-github" / "profile" / "README.md", False),
                (audit_root / "audio" / "overview-en.md", False),
                (audit_root / "audio" / "overview-cz.md", True),
            ]
        )

    for path, check_cz_bez_float in prose_targets:
        if not path.is_file():
            continue
        text = _read_text_cached(path, text_cache)
        rel = path.relative_to(audit_root).as_posix()
        for label, pat in (
            ("false_friend_en_num_pub", false_friend_en_a),
            ("false_friend_en_pub_num", false_friend_en_b),
            ("false_friend_cz_num_pub", false_friend_cz_a),
            ("false_friend_cz_pub_num", false_friend_cz_b),
        ):
            if pat.search(text):
                fail(f"[{label}] internal/total theorem count labeled public in {rel}")
        if check_cz_bez_float and bez_float_re.search(text):
            fail(f"[cz_bez_float] awkward 'bez-float' found in {rel}")

    return term_errors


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

    # Validate llms.txt required content
    llms_path = web_root / "llms.txt"
    if llms_path.is_file():
        llms_txt = llms_path.read_text(encoding="utf-8")
        for tok in ("405", "3,092", "3,497", "109", "OrientedCells Research", "Not medical advice", "Not investment advice", "data/papers.json"):
            if tok not in llms_txt:
                errors.append(f"AI_AGENT_FILES: llms.txt missing required token '{tok}'")
                ok = False

    cz_llms_path = web_root / "cz" / "llms.txt"
    if cz_llms_path.is_file():
        cz_llms = cz_llms_path.read_text(encoding="utf-8")
        for tok in ("405", "3 092", "3 497", "109", "OrientedCells Research", "Není lékařská rada", "/cz/"):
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
        try:
            root = ET.fromstring(sitemap_path.read_text(encoding="utf-8"))
            ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9", "xh": "http://www.w3.org/1999/xhtml"}
            urls = root.findall("sm:url", ns)
            expected_url_count = len(EN_HTML_PAGES) + len(CZ_HTML_PAGES)
            if len(urls) != expected_url_count:
                errors.append(f"AI_AGENT_FILES: sitemap.xml expected {expected_url_count} <url> entries, found {len(urls)}")
                ok = False
            sync_date = str(metrics_data.get("sync_date", ""))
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


def check_papers_gate(
    web_root: Path,
    audit_root: Path,
    is_monorepo: bool,
    metrics_data: Dict[str, object],
    errors: List[str],
) -> Tuple[bool, int]:
    """Validate data/papers.json, 5 downloadable files in papers/ (SHA-256), 4+4 HTML pages, and 0 Zone-3 manuscript export."""
    ok = True
    papers_json = web_root / "data" / "papers.json"
    if not papers_json.is_file():
        errors.append("PAPERS_GATE: missing data/papers.json")
        return False, 0

    try:
        pdata = json.loads(papers_json.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"PAPERS_GATE: invalid JSON in data/papers.json: {exc}")
        return False, 0

    if pdata.get("disclosure_zone") != "ZONE_1_2_PUBLIC_ONLY":
        errors.append("PAPERS_GATE: data/papers.json disclosure_zone must be ZONE_1_2_PUBLIC_ONLY")
        ok = False
    if pdata.get("sync_commit") != metrics_data.get("sync_commit"):
        errors.append(f"PAPERS_GATE: data/papers.json sync_commit '{pdata.get('sync_commit')}' != metrics.json")
        ok = False

    papers = pdata.get("papers")
    if not isinstance(papers, list) or len(papers) != 4 or pdata.get("papers_count") != 4:
        errors.append(f"PAPERS_GATE: expected 4 papers in data/papers.json, got {len(papers) if isinstance(papers, list) else type(papers).__name__}")
        return False, 0

    seen_files: Dict[str, str] = {}
    for p in papers:
        pid = str(p.get("id", ""))
        if p.get("author") != "OrientedCells Research":
            errors.append(f"PAPERS_GATE: paper '{pid}' author must be 'OrientedCells Research'")
            ok = False
        if p.get("license") != "CC-BY-4.0":
            errors.append(f"PAPERS_GATE: paper '{pid}' license must be 'CC-BY-4.0'")
            ok = False
        if not str(p.get("bibtex", "")).strip().startswith("@misc{"):
            errors.append(f"PAPERS_GATE: paper '{pid}' missing BibTeX entry")
            ok = False
        for pg_key in ("page_en", "page_cz"):
            pg_rel = str(p.get(pg_key, ""))
            pg_path = web_root / pg_rel
            if not pg_path.is_file():
                errors.append(f"PAPERS_GATE: missing paper HTML page '{pg_rel}'")
                ok = False
            else:
                pg_txt = pg_path.read_text(encoding="utf-8")
                for tok in ("CC-BY-4.0", "OrientedCells Research", "bibtex-block"):
                    if tok not in pg_txt:
                        errors.append(f"PAPERS_GATE: '{pg_rel}' missing '{tok}'")
                        ok = False
                if pid == "metabolic-topology-2027":
                    req_med = "NOT MEDICAL ADVICE" if pg_key == "page_en" else "NEN\u00cd L\u00c9KA\u0158SK\u00c1 RADA"
                    if req_med not in pg_txt:
                        errors.append(f"PAPERS_GATE: '{pg_rel}' missing mandatory '{req_med}'")
                        ok = False
        for fi in p.get("files", []):
            fname = str(fi.get("filename", ""))
            fhref = str(fi.get("href", ""))
            exp_bytes = int(fi.get("bytes", -1))
            exp_sha = str(fi.get("sha256", ""))
            fpath = web_root / "papers" / fname
            if fhref != f"papers/{fname}" or not fpath.is_file():
                errors.append(f"PAPERS_GATE: missing or invalid paper artifact '{fhref}'")
                ok = False
                continue
            raw = fpath.read_bytes()
            sha = hashlib.sha256(raw).hexdigest()
            if len(raw) != exp_bytes or sha != exp_sha:
                errors.append(f"PAPERS_GATE: SHA-256/byte drift on papers/{fname}")
                ok = False
            seen_files[fname] = sha

    for req_f in REQUIRED_PAPER_FILES:
        if req_f not in seen_files:
            errors.append(f"PAPERS_GATE: data/papers.json missing required artifact '{req_f}'")
            ok = False

    # Verify exact 1:1 SHA-256 mirror of MT-22/23 TeX against read-only source in monorepo mode
    if is_monorepo:
        src_tex = (
            audit_root.parent
            / "matematika"
            / "sondy"
            / "mt22-etg-asymetrie-a-degenerace"
            / "arxiv_note_etg_emcp_draft.tex"
        )
        if not src_tex.is_file():
            errors.append("PAPERS_GATE: missing read-only source arxiv_note_etg_emcp_draft.tex")
            ok = False
        else:
            src_sha = hashlib.sha256(src_tex.read_bytes()).hexdigest()
            if seen_files.get("etg-emcp-separation-2026.tex") != src_sha:
                errors.append("PAPERS_GATE: papers/etg-emcp-separation-2026.tex SHA-256 differs from read-only source")
                ok = False

    # Verify Zone-3 manuscripts (spec/clanek-1, clanek-2) are NEVER placed in papers/
    papers_dir = web_root / "papers"
    if papers_dir.is_dir():
        for fp in papers_dir.iterdir():
            if "clanek" in fp.name.lower():
                errors.append(f"PAPERS_GATE: forbidden Zone-3 manuscript in papers/: {fp.name}")
                ok = False

    return ok, len(papers)


def check_deploy_configs(web_root: Path, errors: List[str]) -> None:
    wrangler = web_root / "wrangler.jsonc"
    if not wrangler.is_file():
        errors.append("Missing wrangler.jsonc")
    else:
        raw = wrangler.read_text(encoding="utf-8")
        stripped = "\n".join(line for line in raw.splitlines() if not line.lstrip().startswith("//"))
        try:
            cfg = json.loads(stripped)
            if "account_id" in cfg:
                errors.append("wrangler.jsonc must not hardcode account_id")
            assets = cfg.get("assets", {})
            if assets.get("directory") != ".":
                errors.append("wrangler.jsonc assets.directory must be '.'")
            if assets.get("not_found_handling") != "404-page":
                errors.append("wrangler.jsonc assets.not_found_handling must be '404-page'")
        except json.JSONDecodeError as exc:
            errors.append(f"Invalid JSONC in wrangler.jsonc: {exc}")

    headers_path = web_root / "_headers"
    if not headers_path.is_file():
        errors.append("Missing _headers")
    else:
        h_text = headers_path.read_text(encoding="utf-8")
        for token in (
            "Content-Security-Policy:",
            "style-src 'self'",
            "X-Content-Type-Options: nosniff",
            "Referrer-Policy:",
            "/data/links.json",
            "/data/demos.json",
            "/data/progress.json",
            "/data/findings.json",
            "/data/papers.json",
            "/data/audio-summaries.json",
            "/papers/*",
            "/llms.txt",
            "/llms-full.txt",
            "/cz/llms.txt",
            "/sitemap.xml",
            "/robots.txt",
            "/demos/*",
            "! Content-Security-Policy",
        ):
            if token not in h_text:
                errors.append(f"_headers missing '{token}'")
        if "interest-cohort" in h_text:
            errors.append("_headers must not contain deprecated 'interest-cohort' directive")

    ignore_path = web_root / ".assetsignore"
    if not ignore_path.is_file():
        errors.append("Missing .assetsignore")
    else:
        ig_lines = {ln.strip() for ln in ignore_path.read_text(encoding="utf-8").splitlines()}
        for required in ("README.md", "wrangler.jsonc", "scripts/", "ci/", ".github/", ".git/"):
            if required not in ig_lines:
                errors.append(f".assetsignore missing exclusion '{required}'")

    ci_candidates = [
        web_root / "ci" / "deploy-cloudflare.yml",
        web_root / ".github" / "workflows" / "deploy-cloudflare.yml",
    ]
    ci_path = next((p for p in ci_candidates if p.is_file()), None)
    if ci_path is None:
        errors.append("Missing deploy workflow (expected ci/deploy-cloudflare.yml or .github/workflows/deploy-cloudflare.yml)")
    else:
        ci_text = ci_path.read_text(encoding="utf-8")
        if "scripts/check_site.py" not in ci_text or "cloudflare/wrangler-action" not in ci_text:
            errors.append(f"{ci_path.relative_to(web_root)} must invoke scripts/check_site.py and cloudflare/wrangler-action")
        if "github.event_name == 'workflow_dispatch'" not in ci_text:
            errors.append(f"{ci_path.relative_to(web_root)} deploy-production must support workflow_dispatch")


def check_markdown_links(
    audit_root: Path,
    errors: List[str],
    text_cache: Dict[Path, str] | None = None,
) -> Dict[str, int]:
    md_files = sorted(audit_root.rglob("*.md"))
    link_re = re.compile(r"(?<!!)\[[^\]]+\]\(([^)\s]+)\)")
    file_uri_token = "file" + "://"
    total_links = 0
    file_hrefs = 0
    exists_cache: Dict[str, bool] = {}

    for md_path in md_files:
        text = _read_text_cached(md_path, text_cache)
        if file_uri_token in text.lower():
            file_hrefs += 1
            errors.append(f"{md_path.relative_to(audit_root)}: contains forbidden local file URI")

        parent_str = str(md_path.parent)
        in_fence = False
        for line_no, line in enumerate(text.splitlines(), start=1):
            if line.lstrip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            for match in link_re.finditer(line):
                target = match.group(1)
                low = target.lower()
                if low.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                if target.startswith("<") or "<" in target:
                    continue
                total_links += 1
                rel_part = target.split("#", 1)[0]
                if not rel_part:
                    continue
                norm_key = os.path.normpath(os.path.join(parent_str, rel_part))
                exists_ok = exists_cache.get(norm_key)
                if exists_ok is None:
                    exists_ok = os.path.exists(norm_key)
                    exists_cache[norm_key] = exists_ok
                if not exists_ok:
                    errors.append(f"{md_path.relative_to(audit_root)}:{line_no}: broken relative MD link '{target}'")

    return {"md_files": len(md_files), "md_links": total_links, "file_hrefs": file_hrefs}


def check_progress_json(
    web_root: Path,
    metrics_data: Dict[str, object],
    errors: List[str],
) -> Dict[str, object]:
    progress_path = web_root / "data" / "progress.json"
    if not progress_path.is_file():
        errors.append("Missing data/progress.json")
        return {"tracks": 0, "milestones": 0, "recent": 0, "archived": 0, "all_iso": False}

    try:
        pdata = json.loads(progress_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"Invalid JSON in data/progress.json: {exc}")
        return {"tracks": 0, "milestones": 0, "recent": 0, "archived": 0, "all_iso": False}

    for field in (
        "schema_version",
        "project_name",
        "disclosure_zone",
        "sync_commit",
        "sync_date",
        "editorial_policy",
        "summary",
        "tracks",
        "milestones",
    ):
        if field not in pdata:
            errors.append(f"data/progress.json missing required top-level field '{field}'")

    if pdata.get("schema_version") != "1.2":
        errors.append(f"data/progress.json schema_version expected '1.2', got '{pdata.get('schema_version')}'")
    if pdata.get("disclosure_zone") != "ZONE_1_2_PUBLIC_ONLY":
        errors.append("data/progress.json disclosure_zone must be ZONE_1_2_PUBLIC_ONLY")
    if pdata.get("sync_commit") != metrics_data.get("sync_commit"):
        errors.append(f"data/progress.json sync_commit '{pdata.get('sync_commit')}' != metrics.json '{metrics_data.get('sync_commit')}'")
    if pdata.get("sync_date") != metrics_data.get("sync_date"):
        errors.append(f"data/progress.json sync_date '{pdata.get('sync_date')}' != metrics.json '{metrics_data.get('sync_date')}'")

    policy = pdata.get("editorial_policy", {})
    max_recent = int(policy.get("max_recent_milestones", 5)) if isinstance(policy, dict) else 5
    if not isinstance(policy, dict) or policy.get("date_granularity") != "YYYY-MM-DD" or policy.get("patch_noise") is not False:
        errors.append("data/progress.json invalid editorial_policy")

    summary = pdata.get("summary", {})
    counts = metrics_data.get("counts", {})
    shared_keys = (
        "theorems_total",
        "theorems_research",
        "theorems_core",
        "theorems_math_probes",
        "theorems_physics",
        "theorems_m3_libs",
        "modules_total",
        "modules_core",
        "modules_math_probes",
        "modules_m3_libs",
        "modules_physics",
        "m3_tamper_rejected",
        "python_a3_packages",
        "lean_m3_packages",
        "mit_export_ready_packages",
        "live_github_repos",
        "demos_count",
        "papers_count",
        "physics_probes",
        "complexity_probes",
        "rng_count",
        "sorry_count",
    )
    if isinstance(summary, dict) and isinstance(counts, dict):
        for key in shared_keys:
            if summary.get(key) != counts.get(key):
                errors.append(f"data/progress.json summary.{key}={summary.get(key)} != metrics.json counts.{key}={counts.get(key)}")

    tracks = pdata.get("tracks", [])
    milestones = pdata.get("milestones", [])
    recent_ms = [m for m in milestones if isinstance(m, dict) and m.get("bucket") == "recent"]
    archived_ms = [m for m in milestones if isinstance(m, dict) and m.get("bucket") == "archived"]
    if not (1 <= len(recent_ms) <= max_recent) or len(archived_ms) < 3:
        errors.append(f"data/progress.json recent={len(recent_ms)} / archived={len(archived_ms)} violates bounds")

    progress_en = (web_root / "progress.html").read_text(encoding="utf-8") if (web_root / "progress.html").is_file() else ""
    progress_cz = (web_root / "cz" / "progress.html").read_text(encoding="utf-8") if (web_root / "cz" / "progress.html").is_file() else ""
    research_en = (web_root / "research.html").read_text(encoding="utf-8") if (web_root / "research.html").is_file() else ""
    index_en = (web_root / "index.html").read_text(encoding="utf-8") if (web_root / "index.html").is_file() else ""

    daily_iso_re = re.compile(r"^\d{4}-\d{2}-\d{2}$")
    coarse_quarter_re = re.compile(r"\b20\d{2}-Q[1-4]\b", re.IGNORECASE)
    coarse_month_re = re.compile(r"\b20\d{2}-(?:0[1-9]|1[0-2])(?![-\d])")
    all_iso = True
    raw_progress_json = progress_path.read_text(encoding="utf-8")
    for label, pat in (("quarter", coarse_quarter_re), ("month-only", coarse_month_re)):
        if pat.search(raw_progress_json):
            all_iso = False
            errors.append(f"data/progress.json contains forbidden coarse {label} date")

    for p_label, p_html in (("progress.html", progress_en), ("cz/progress.html", progress_cz)):
        ms_sec_match = re.search(r'<section\s+class="section"\s+id="milestones">.*?</section>', p_html, re.DOTALL)
        ms_sec_html = ms_sec_match.group(0) if ms_sec_match else ""
        arch_match = re.search(r'<details\s+class="archive-disclosure"\s+id="history-archive">.*?</details>', ms_sec_html, re.DOTALL)
        arch_html = arch_match.group(0) if arch_match else ""
        recent_html = ms_sec_html[: arch_match.start()] if arch_match else ms_sec_html
        tracks_match = re.search(r'<section\s+class="section"\s+id="active-tracks">.*?</section>', p_html, re.DOTALL)
        tracks_html = tracks_match.group(0) if tracks_match else ""

        if not ms_sec_html or not arch_html or not tracks_html or 'id="open-vs-protected"' not in tracks_html:
            errors.append(f"{p_label}: missing #milestones, #history-archive, #active-tracks, or #open-vs-protected")
            continue

        for label, pat in (("quarter", coarse_quarter_re), ("month-only", coarse_month_re)):
            if pat.search(ms_sec_html):
                all_iso = False
                errors.append(f"{p_label}#milestones contains forbidden coarse {label} date")

        html_dates = re.findall(r'<span\s+class="timeline-date">\s*([^<]+?)\s*</span>', ms_sec_html)
        if len(html_dates) != len(milestones):
            all_iso = False
            errors.append(f"{p_label}#milestones has {len(html_dates)} .timeline-date spans, expected {len(milestones)}")
        for hdate in html_dates:
            if not daily_iso_re.match(hdate):
                all_iso = False
                errors.append(f"{p_label} .timeline-date '{hdate}' must match YYYY-MM-DD")
            else:
                try:
                    datetime.date.fromisoformat(hdate)
                except ValueError:
                    all_iso = False
                    errors.append(f"{p_label} .timeline-date '{hdate}' invalid calendar date")

        for tr in tracks:
            tid = str(tr.get("id", ""))
            if tid and f'data-track-id="{tid}"' not in tracks_html:
                errors.append(f"{p_label}#active-tracks missing track data-track-id='{tid}'")

        for ms in milestones:
            mid = str(ms.get("id", ""))
            bucket = str(ms.get("bucket", ""))
            mdate = str(ms.get("date", ""))
            if not daily_iso_re.match(mdate):
                all_iso = False
                errors.append(f"data/progress.json milestone '{mid}' date '{mdate}' must match YYYY-MM-DD")
            target_slice = recent_html if bucket == "recent" else arch_html
            if mid and f'data-milestone-id="{mid}"' not in target_slice:
                errors.append(f"{p_label} missing milestone '{mid}' in bucket '{bucket}'")

    if 'href="progress.html"' not in index_en:
        errors.append("index.html missing link href='progress.html'")
    if 'href="progress.html#milestones"' not in research_en or 'id="research-progress"' not in research_en:
        errors.append("research.html missing compact signpost (#research-progress -> progress.html#milestones)")
    if 'class="progress-timeline"' in research_en or 'class="findings-grid"' in research_en:
        errors.append("research.html must stay lightened without duplicated progress-timeline or findings-grid")

    return {
        "tracks": len(tracks),
        "milestones": len(milestones),
        "recent": len(recent_ms),
        "archived": len(archived_ms),
        "all_iso": all_iso,
    }


def check_findings_json(
    web_root: Path,
    metrics_data: Dict[str, object],
    errors: List[str],
) -> Dict[str, int]:
    findings_path = web_root / "data" / "findings.json"
    if not findings_path.is_file():
        errors.append("Missing data/findings.json")
        return {"findings": 0}

    try:
        fdata = json.loads(findings_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"Invalid JSON in data/findings.json: {exc}")
        return {"findings": 0}

    if fdata.get("disclosure_zone") != "ZONE_1_2_PUBLIC_ONLY" or fdata.get("safety_policy") != "RESPONSIBLE_DISCLOSURE_ZERO_HARM":
        errors.append("data/findings.json invalid disclosure_zone or safety_policy")
    if fdata.get("sync_commit") != metrics_data.get("sync_commit"):
        errors.append(f"data/findings.json sync_commit '{fdata.get('sync_commit')}' != metrics.json")

    items = fdata.get("findings")
    if not isinstance(items, list) or len(items) != 7 or fdata.get("findings_count") != 7:
        errors.append("data/findings.json expected 7 findings")
        return {"findings": 0}

    for p_label, req_tokens in (
        ("progress.html", ('id="responsible-disclosure-policy"', "NOT MEDICAL ADVICE", "COMPUTATIONAL HYPOTHESIS \u2014 NOT MEDICAL ADVICE")),
        ("cz/progress.html", ('id="responsible-disclosure-policy"', "NEN\u00cd L\u00c9KA\u0158SK\u00c1 RADA", "V\u00ddPO\u010cETN\u00cd HYPOT\u00c9ZA \u2014 NEN\u00cd L\u00c9KA\u0158SK\u00c1 RADA")),
    ):
        p_path = web_root / p_label
        p_html = p_path.read_text(encoding="utf-8") if p_path.is_file() else ""
        sec_match = re.search(r'<section\s+class="section section-alt"\s+id="verified-findings">.*?</section>', p_html, re.DOTALL)
        sec_html = sec_match.group(0) if sec_match else ""
        if not sec_html:
            errors.append(f"{p_label} missing #verified-findings section")
            continue
        for tok in req_tokens:
            if tok not in sec_html:
                errors.append(f"{p_label}#verified-findings missing mandatory safety token '{tok}'")
        for item in items:
            fid = str(item.get("id", ""))
            if fid and f'data-finding-id="{fid}"' not in sec_html:
                errors.append(f"{p_label}#verified-findings missing card data-finding-id='{fid}'")

    return {"findings": len(items)}


def check_demos_gallery(
    web_root: Path,
    audit_root: Path,
    is_monorepo: bool,
    errors: List[str],
) -> Dict[str, int]:
    demos_json = web_root / "data" / "demos.json"
    if not demos_json.is_file():
        errors.append("Missing data/demos.json")
        return {"demos_verified": 0, "demo_files_verified": 0}

    manifest = json.loads(demos_json.read_text(encoding="utf-8"))
    demos = manifest.get("demos", [])
    if len(demos) != 5 or manifest.get("demo_count") != 5:
        errors.append(f"data/demos.json expected 5 demos, got {manifest.get('demo_count')}")
        return {"demos_verified": 0, "demo_files_verified": 0}

    seen_files: Dict[str, Tuple[int, str]] = {}
    ext_url_re = re.compile(r"https?://[^\s\"'<>]+", re.IGNORECASE)
    script_re = re.compile(r"<script\b|\bon[a-z]+\s*=", re.IGNORECASE)

    for entry in demos:
        for fi in entry.get("files", []):
            fname = str(fi.get("filename", ""))
            href = str(fi.get("href", ""))
            expected_bytes = int(fi.get("bytes", -1))
            expected_sha = str(fi.get("sha256", ""))
            if href != f"demos/{fname}":
                errors.append(f"data/demos.json invalid href '{href}'")
            target = web_root / "demos" / fname
            if not target.is_file():
                errors.append(f"Missing mirrored demo artifact: demos/{fname}")
                continue
            raw = target.read_bytes()
            actual_sha = hashlib.sha256(raw).hexdigest()
            if len(raw) != expected_bytes or actual_sha != expected_sha:
                errors.append(f"demos/{fname}: byte/SHA-256 mismatch against data/demos.json")
            seen_files[fname] = (len(raw), actual_sha)

            if fname.endswith(".html"):
                html_txt = raw.decode("utf-8")
                if script_re.search(html_txt):
                    errors.append(f"demos/{fname}: contains forbidden <script> or inline handler")
                for url in ext_url_re.findall(html_txt):
                    if not url.startswith("http://www.w3.org/2000/svg"):
                        errors.append(f"demos/{fname}: contains forbidden external URL '{url}'")

    for req_file in REQUIRED_DEMO_FILES:
        if req_file not in seen_files:
            errors.append(f"data/demos.json missing required demo artifact '{req_file}'")

    if is_monorepo:
        src_manifest_path = audit_root.parent / "aplikace" / "demo-galerie" / "demos_manifest.json"
        if src_manifest_path.is_file():
            src_mf = json.loads(src_manifest_path.read_text(encoding="utf-8"))
            for src_entry in src_mf.get("demos", []):
                for src_fi in src_entry.get("files", []):
                    fname = str(src_fi.get("filename", ""))
                    if seen_files.get(fname) != (int(src_fi.get("bytes", -1)), str(src_fi.get("sha256", ""))):
                        errors.append(f"demos/{fname}: SHA-256/size drift against aplikace/demo-galerie/demos_manifest.json")

    return {"demos_verified": len(demos), "demo_files_verified": len(seen_files)}


def check_ip_firewall(
    audit_root: Path,
    web_root: Path,
    is_monorepo: bool,
    allowed_live_email: str,
    errors: List[str],
    text_cache: Dict[Path, str] | None = None,
) -> Dict[str, int]:
    forbidden = _build_forbidden_literals()
    struct_size_compact_re = re.compile(r"(?<![0-9a-fA-F#])" + "4" + "8" + r"\s*[bB](?![0-9a-fA-F])")
    real_email_re = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
    links_json_resolved = (web_root / "data" / "links.json").resolve()
    scanned = 0
    leaks = 0

    for path in sorted(audit_root.rglob("*")):
        if not path.is_file() or "__pycache__" in path.parts or ".git" in path.parts:
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES and path.name not in TEXT_NAMES:
            continue
        scanned += 1
        rel = path.relative_to(audit_root)
        text = _read_text_cached(path, text_cache)
        text_low = text.lower()

        for label, needle in forbidden:
            if needle.lower() in text_low:
                leaks += 1
                errors.append(f"IP_LEAK [{label}] in {rel}")
        if struct_size_compact_re.search(text):
            leaks += 1
            errors.append(f"IP_LEAK [struct_byte_size_compact] in {rel}")

        is_live_links_file = (not is_monorepo) and path.resolve() == links_json_resolved
        for email_match in real_email_re.finditer(text):
            addr = email_match.group(0).lower()
            if addr.endswith(("@example.com", "@example.org")):
                continue
            if addr in DEDICATED_PROJECT_EMAILS and (not is_monorepo):
                continue
            if is_live_links_file and allowed_live_email and addr == allowed_live_email:
                continue
            leaks += 1
            errors.append(f"IP_LEAK [email:{addr}] in {rel}")

    return {"files_scanned": scanned, "ip_leaks": leaks}


def _collect_public_targets(audit_root: Path, web_root: Path, is_monorepo: bool) -> List[Path]:
    public_targets: List[Path] = []
    for path in sorted(web_root.rglob("*")):
        if not path.is_file() or "__pycache__" in path.parts or ".git" in path.parts:
            continue
        if path.suffix.lower() in TEXT_SUFFIXES or path.name in TEXT_NAMES:
            public_targets.append(path)

    if is_monorepo:
        for rel_name in ("vize-teze-uvod.md", "principy-stabilnich-systemu.md", "kanaly-a-uvedeni-do-sveta.md"):
            cand = audit_root / rel_name
            if cand.is_file():
                public_targets.append(cand)
        for sub_name in ("templates", "kampane", "audio", "reporty-" + "spravcum", "web-" + "src"):
            sub_dir = audit_root / sub_name
            if sub_dir.is_dir():
                for path in sorted(sub_dir.rglob("*")):
                    if path.is_file() and (path.suffix.lower() in TEXT_SUFFIXES or path.name in TEXT_NAMES):
                        public_targets.append(path)
    return sorted(set(public_targets))


def check_privacy_firewall(
    audit_root: Path,
    web_root: Path,
    is_monorepo: bool,
    errors: List[str],
    public_targets: List[Path] | None = None,
    text_cache: Dict[Path, str] | None = None,
) -> Dict[str, int]:
    forbidden = _build_forbidden_privacy_literals()
    forbidden_res = _build_forbidden_privacy_regexes()
    if not is_monorepo:
        forbidden.extend(_build_standalone_internal_literals())
    targets = public_targets if public_targets is not None else _collect_public_targets(audit_root, web_root, is_monorepo)

    scanned = 0
    leaks = 0
    for path in targets:
        scanned += 1
        rel = path.relative_to(audit_root)
        text = _read_text_cached(path, text_cache)
        text_low = text.lower()
        for label, needle in forbidden:
            if needle.lower() in text_low:
                leaks += 1
                errors.append(f"PRIVACY_LEAK [{label}] in {rel}")
        for label, pattern in forbidden_res:
            if pattern.search(text):
                leaks += 1
                errors.append(f"PRIVACY_LEAK [{label}] in {rel}")

    return {"privacy_scanned": scanned, "privacy_leaks": leaks}


def check_zone3_firewall(
    audit_root: Path,
    web_root: Path,
    is_monorepo: bool,
    errors: List[str],
    public_targets: List[Path] | None = None,
    text_cache: Dict[Path, str] | None = None,
) -> Dict[str, int]:
    forbidden = _build_forbidden_zone3_literals()
    forbidden_res = _build_forbidden_zone3_regexes()
    targets = public_targets if public_targets is not None else _collect_public_targets(audit_root, web_root, is_monorepo)

    scanned = 0
    leaks = 0
    for path in targets:
        scanned += 1
        rel = path.relative_to(audit_root)
        text = _read_text_cached(path, text_cache)
        text_low = text.lower()
        for label, needle in forbidden:
            if needle.lower() in text_low:
                leaks += 1
                errors.append(f"ZONE3_LEAK [{label}] in {rel}")
        for label, pattern in forbidden_res:
            if pattern.search(text):
                leaks += 1
                errors.append(f"ZONE3_LEAK [{label}] in {rel}")

    return {"zone3_scanned": scanned, "zone3_leaks": leaks}


def check_content_anti_drift(
    web_root: Path,
    audit_root: Path,
    is_monorepo: bool,
    metrics_data: Dict[str, object],
    errors: List[str],
) -> Dict[str, object]:
    checks = 0
    drift = 0
    build_site_check = "N/A"

    def fail(msg: str) -> None:
        nonlocal drift
        drift += 1
        errors.append(f"CONTENT_DRIFT: {msg}")

    # (a) MT-22/23 card + Zone 3 manuscript labels on research.html
    checks += 1
    research_html = (web_root / "research.html").read_text(encoding="utf-8")
    research_cz = (web_root / "cz" / "research.html").read_text(encoding="utf-8")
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
    k13_ver = str(metrics_data.get("k13_version", ""))
    k16_ver = str(metrics_data.get("k16_version", ""))
    cubical_ver = str(metrics_data.get("cubical_dec_version", ""))
    toric_ver = str(metrics_data.get("toric_loop_cert_version", ""))
    tools_html = (web_root / "tools.html").read_text(encoding="utf-8")
    demos_html = (web_root / "demos.html").read_text(encoding="utf-8")

    for label, ver, expected_ver, snippet in (
        ("K-02", k02_ver, "1.1.1", f'IonicLoop-XRay <code>v<span data-metric="k02_version">{k02_ver}</span></code>'),
        ("K-13", k13_ver, "1.6.1", f'RAF-CRNT-Audit <code>v<span data-metric="k13_version">{k13_ver}</span></code>'),
        ("K-16", k16_ver, "1.1.0", f'CycleLedger-Cert <code>v<span data-metric="k16_version">{k16_ver}</span></code>'),
        ("CubicalDEC", cubical_ver, "0.2.0", f'CubicalDEC <code>v<span data-metric="cubical_dec_version">{cubical_ver}</span></code>'),
        ("ToricLoopCert", toric_ver, "0.1.0", f'ToricLoopCert <code>v<span data-metric="toric_loop_cert_version">{toric_ver}</span></code>'),
    ):
        if ver != expected_ver or snippet not in tools_html:
            fail(f"tools.html {label} version mismatch (got '{ver}', expected '{expected_ver}')")

    for req_demo in REQUIRED_DEMO_FILES:
        if f'href="demos/{req_demo}"' not in demos_html:
            fail(f"demos.html missing direct link to demos/{req_demo}")
    for req_demo_page in REQUIRED_DEMO_PAGES:
        if f'href="{req_demo_page}"' not in demos_html:
            fail(f"demos.html missing primary link to '{req_demo_page}'")

    # (c) Single-source generator parity in monorepo mode
    if is_monorepo:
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

        checks += 1
        demo_builder = audit_root / "scripts" / "build_demo_pages.py"
        if demo_builder.is_file():
            d_proc = subprocess.run(
                [sys.executable, "-B", "-W", "error", str(demo_builder), "--check"],
                capture_output=True,
                text=True,
                check=False,
            )
            if d_proc.returncode != 0:
                fail(f"build_demo_pages.py --check failed (rc={d_proc.returncode})")

    # (d) Exact metrics 3497 (405 + 3092) / 109 + Identity + 4th AI path + Principles + Support
    checks += 1
    counts = metrics_data.get("counts", {})
    tot_thms = counts.get("theorems_total") if isinstance(counts, dict) else None
    tot_mods = counts.get("modules_total") if isinstance(counts, dict) else None
    m3_thms = counts.get("theorems_m3_libs") if isinstance(counts, dict) else None
    res_thms = counts.get("theorems_research") if isinstance(counts, dict) else None

    if tot_thms != 3497 or tot_mods != 109 or m3_thms != 405 or res_thms != 3092:
        fail(
            f"metrics.json expected 3497 (405+3092) theorems / 109 modules (4ad6d2b), "
            f"got {tot_thms} ({m3_thms}+{res_thms}) / {tot_mods}"
        )

    principles_en = (web_root / "principles.html").read_text(encoding="utf-8")
    principles_cz = (web_root / "cz" / "principles.html").read_text(encoding="utf-8")
    index_en = (web_root / "index.html").read_text(encoding="utf-8")
    index_cz = (web_root / "cz" / "index.html").read_text(encoding="utf-8")
    support_en = (web_root / "support.html").read_text(encoding="utf-8")
    support_cz = (web_root / "cz" / "support.html").read_text(encoding="utf-8")

    if 'id="principle-8"' not in principles_en or "Principle 8" not in principles_en or "Princip 8" not in principles_cz:
        fail("principles pages missing Principle 8 / Princip 8")
    if "I_eff" not in principles_en or "NOT MEDICAL ADVICE" not in principles_en or "NEN\u00cd L\u00c9KA\u0158SK\u00c1 RADA" not in principles_cz:
        fail("principles pages missing I_eff or mandatory NOT MEDICAL ADVICE disclaimer")
    if 'id="entry-paths"' not in index_en or 'id="ai-agents"' not in index_en or 'id="ai-agents"' not in index_cz:
        fail("index pages missing #entry-paths or 4th AI-agent entry panel (#ai-agents)")
    if index_en.count("path-card") < 3 or index_cz.count("path-card") < 3:
        fail("index pages expected 3 human entry path cards + AI panel")
    if "OrientedCells Research" not in index_en or 'id="identity"' not in support_en or 'id="identity"' not in support_cz:
        fail("index/support pages missing pseudonymous verification-first identity block (OrientedCells Research)")
    for req_slot in ("micro_donation", "github_sponsors", "major_sponsor_contact", "github_org"):
        if f'data-link-slot="{req_slot}"' not in support_en:
            fail(f"support.html missing required Live Switch slot '{req_slot}'")
    if 'id="cognitive-load"' not in support_en or 'id="physical-transfer"' not in support_en:
        fail("support.html missing #cognitive-load or #physical-transfer")

    if is_monorepo:
        checks += 1
        tot_en = _format_en(int(tot_thms or 0))
        tot_cz = _format_cz(int(tot_thms or 0))
        p_md = (audit_root / "principy-stabilnich-systemu.md").read_text(encoding="utf-8")
        v_md = (audit_root / "vize-teze-uvod.md").read_text(encoding="utf-8")
        org_md = (audit_root / "templates" / "org-dot-github" / "profile" / "README.md").read_text(encoding="utf-8")
        pub_readme = (audit_root / "README.md").read_text(encoding="utf-8")
        if tot_cz not in p_md or str(tot_mods) not in p_md:
            fail(f"principy-stabilnich-systemu.md out of sync with {tot_cz} / {tot_mods}")
        if tot_cz not in v_md or str(tot_mods) not in v_md:
            fail(f"vize-teze-uvod.md out of sync with {tot_cz} / {tot_mods}")
        if tot_cz not in pub_readme or str(tot_mods) not in pub_readme:
            fail(f"branch README.md out of sync with {tot_cz} / {tot_mods}")
        if tot_en not in org_md or tot_cz not in org_md or str(tot_mods) not in org_md or "405" not in org_md or "3,092" not in org_md:
            fail(f"org-dot-github/profile/README.md out of sync with {tot_en} / {tot_mods} / 405 / 3,092")

    return {"content_checks": checks, "content_drift": drift, "build_site_check": build_site_check}


def check_anti_stale(
    web_root: Path,
    audit_root: Path,
    is_monorepo: bool,
    errors: List[str],
    text_cache: Dict[Path, str] | None = None,
) -> Dict[str, int]:
    rules = _build_anti_stale_rules()
    checked = 0
    stale_errors = 0

    for label, target_specs, needle, reason in rules:
        needle_low = needle.lower()
        for spec in target_specs:
            scope, rel = spec.split(":", 1)
            if scope == "pub":
                if not is_monorepo:
                    continue
                path = audit_root / rel
            else:
                path = web_root / rel
            if not path.is_file():
                continue
            checked += 1
            text_low = _read_text_cached(path, text_cache).lower()
            if needle_low in text_low:
                stale_errors += 1
                errors.append(f"ANTI_STALE [{label}] ({reason}) in {path.relative_to(audit_root)}")

    return {"stale_checked": checked, "stale_errors": stale_errors}


class _QuietStaticHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return


def check_local_http(web_root: Path, errors: List[str]) -> int:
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


def check_reader_gate(
    web_root: Path,
    metrics_data: Dict[str, object],
    inspectors: Dict[str, SiteHTMLInspector],
    errors: List[str],
) -> bool:
    """Verify zero-dependency Web Speech reader assets/reader.js, data/audio-summaries.json,
    and 32-page [data-reader-root] / reader.js?v= wiring (READER_GATE = PASS)."""
    before_count = len(errors)

    def fail(msg: str) -> None:
        errors.append(f"READER_GATE: {msg}")

    # 1. Static security & CSP audit of assets/reader.js
    reader_js = web_root / "assets" / "reader.js"
    if not reader_js.is_file():
        fail("Missing assets/reader.js")
    else:
        js_txt = reader_js.read_text(encoding="utf-8")
        if re.search(r"https?://|//fonts\.|//cdn\.", js_txt, re.IGNORECASE):
            fail("assets/reader.js contains forbidden external URL")
        unsafe_patterns = (
            ("eval_call", re.compile(r"\b" + "ev" + r"al\s*\(")),
            ("new_function", re.compile(r"\bnew\s+" + "Func" + r"tion\b")),
            ("inner_html", re.compile(r"\b" + "inner" + r"HTML\b")),
            ("outer_html", re.compile(r"\b" + "outer" + r"HTML\b")),
            ("insert_adj_html", re.compile(r"\b" + "insertAdjacent" + r"HTML\b")),
            ("doc_write", re.compile(r"\bdocument\." + "wri" + r"te\s*\(")),
            ("doc_cookie", re.compile(r"\bdocument\." + "cook" + r"ie\b")),
        )
        for label, pat in unsafe_patterns:
            if pat.search(js_txt):
                fail(f"assets/reader.js violates CSP/security rule [{label}]")
        for tok in (
            "speechSynthesis",
            ".cancel(",
            "0.75",
            '"3"',
            "3.0",
            "oriented_cells_reader_rate",
            "audio-summaries.json",
            "reader-speaking",
            "pagehide",
        ):
            if tok not in js_txt:
                fail(f"assets/reader.js missing required token '{tok}'")

    # 2. CSS support tokens
    css_path = web_root / "assets" / "style.css"
    if css_path.is_file():
        css_txt = css_path.read_text(encoding="utf-8")
        for marker in (".reader-bar-wrap", ".reader-panel", ".reader-speaking"):
            if marker not in css_txt:
                fail(f"assets/style.css missing reader rule '{marker}'")

    # 3. Validate data/audio-summaries.json
    summaries_path = web_root / "data" / "audio-summaries.json"
    if not summaries_path.is_file():
        fail("Missing data/audio-summaries.json")
    else:
        try:
            sdata = json.loads(summaries_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            fail(f"Invalid JSON in data/audio-summaries.json: {exc}")
            sdata = {}
        if sdata.get("schema_version") != "1.0" or sdata.get("disclosure_zone") != "ZONE_1_2_PUBLIC_ONLY":
            fail("data/audio-summaries.json invalid schema_version or disclosure_zone")
        if sdata.get("sync_commit") != metrics_data.get("sync_commit"):
            fail(f"data/audio-summaries.json sync_commit '{sdata.get('sync_commit')}' != metrics.json")
        if sdata.get("sync_date") != metrics_data.get("sync_date"):
            fail(f"data/audio-summaries.json sync_date '{sdata.get('sync_date')}' != metrics.json")
        if sdata.get("speed_presets") != [0.75, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0]:
            fail(f"data/audio-summaries.json unexpected speed_presets: {sdata.get('speed_presets')}")

        pages_map = sdata.get("pages")
        if not isinstance(pages_map, dict) or sdata.get("pages_count") != len(EN_HTML_PAGES):
            fail(f"data/audio-summaries.json expected {len(EN_HTML_PAGES)} pages")
        else:
            missing_pages = set(EN_HTML_PAGES) - set(pages_map.keys())
            if missing_pages:
                fail(f"data/audio-summaries.json missing pages: {sorted(missing_pages)}")
            for page_key in EN_HTML_PAGES:
                entry_pair = pages_map.get(page_key)
                if not isinstance(entry_pair, dict):
                    fail(f"data/audio-summaries.json[{page_key}] must be object")
                    continue
                for lang_code in ("en", "cz"):
                    item = entry_pair.get(lang_code)
                    if not isinstance(item, dict):
                        fail(f"data/audio-summaries.json[{page_key}][{lang_code}] missing")
                        continue
                    paras = item.get("paragraphs")
                    min_paras = 10 if page_key == "index.html" else 3
                    if not isinstance(paras, list) or len(paras) < min_paras or not all(isinstance(p, str) and len(p.strip()) >= 12 for p in paras):
                        fail(f"data/audio-summaries.json[{page_key}][{lang_code}] expected >= {min_paras} non-empty paragraphs")
                        continue
                    joined_low = " ".join(paras).lower()
                    if page_key in {"paper-metabolic-topology.html", "demo-k13.html", "principles.html", "progress.html"}:
                        if lang_code == "en" and "not medical advice" not in joined_low:
                            fail(f"data/audio-summaries.json[{page_key}][en] missing 'not medical advice'")
                        if lang_code == "cz" and "lékařsk" not in joined_low:
                            fail(f"data/audio-summaries.json[{page_key}][cz] missing Czech medical disclaimer")
                    if page_key == "demo-k16.html":
                        if lang_code == "en" and "not investment advice" not in joined_low:
                            fail("data/audio-summaries.json[demo-k16.html][en] missing 'not investment advice'")
                        if lang_code == "cz" and "investiční" not in joined_low:
                            fail("data/audio-summaries.json[demo-k16.html][cz] missing Czech investment disclaimer")

    # 4. Verify all 32 public EN+CZ HTML pages wire reader.js?v= and [data-reader-root]
    ver_re = re.compile(r"\?v=[0-9a-f]{8}$")
    for page in EN_HTML_PAGES + CZ_HTML_PAGES:
        insp = inspectors.get(page)
        if insp is None:
            continue
        is_cz = page.startswith("cz/")
        base_page = page[3:] if is_cz else page
        expected_lang = "cz" if is_cz else "en"
        expected_src_base = "../assets/reader.js" if is_cz else "assets/reader.js"
        matching_srcs = [s for s in insp.script_srcs if s.split("?", 1)[0] == expected_src_base]
        if not matching_srcs:
            fail(f"{page}: missing <script src='{expected_src_base}?v=...' defer>")
        elif not any(ver_re.search(s) for s in matching_srcs):
            fail(f"{page}: reader.js script missing deterministic ?v=<8-hex> cache-bust ({matching_srcs})")
        if not insp.has_reader_root:
            fail(f"{page}: missing collapsed [data-reader-root] mount")
        else:
            if insp.reader_page_id != base_page:
                fail(f"{page}: data-page-id='{insp.reader_page_id}' != '{base_page}'")
            if insp.reader_lang != expected_lang:
                fail(f"{page}: data-reader-lang='{insp.reader_lang}' != '{expected_lang}'")

    insp_404 = inspectors.get("404.html")
    if insp_404 is not None and insp_404.has_reader_root:
        fail("404.html must not mount [data-reader-root]")

    return len(errors) == before_count


def main() -> int:
    web_root = Path(__file__).resolve().parent.parent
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

    http_ok = check_local_http(web_root, errors)

    summary = (
        f"CHECK_SITE PASS={len(errors) == 0} | "
        f"MODE={'monorepo' if is_monorepo else 'standalone'} | "
        f"LINKS_MODE={links_mode} | "
        f"PAGES={len(REQUIRED_HTML_PAGES)} (16 EN + 16 CZ + 404) | "
        f"SINGLE_LANG_DOM={'PASS' if html_stats['single_lang_ok'] else 'FAIL'} | "
        f"HERO_CTA_COUNT={html_stats['hero_cta_max']} | "
        f"LIVE_STALE_FALLBACK_HREFS={html_stats['live_stale_fallback_hrefs']} | "
        f"TERMINOLOGY_ERRORS={term_errors} | "
        f"AI_AGENT_FILES={'PASS' if ai_ok else 'FAIL'} | "
        f"PAPERS_GATE={'PASS' if papers_ok else 'FAIL'} ({papers_count}) | "
        f"READER_GATE={'PASS' if reader_ok else 'FAIL'} | "
        f"BUILD_SITE_CHECK={content_stats['build_site_check']} | "
        f"PROGRESS={progress_stats['tracks']}t/{progress_stats['milestones']}m({progress_stats['recent']}r+{progress_stats['archived']}a) | "
        f"ALL_ISO={progress_stats.get('all_iso', False)} | "
        f"FINDINGS={findings_stats['findings']} | "
        f"DEMOS={demo_stats['demos_verified']} ({demo_stats['demo_files_verified']} files SHA256) | "
        f"HTTP_200={http_ok}/{len(REQUIRED_HTTP_PATHS)} | "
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
