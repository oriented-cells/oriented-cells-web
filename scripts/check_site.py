#!/usr/bin/env python3
"""Deterministic anti-drift, link, IP-firewall, Privacy-firewall, and HTTP 200 gate.

Supports both monorepo mode and standalone exported web repository mode.
Pure Python standard library (zero external dependencies, zero RNG).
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
from html.parser import HTMLParser
from pathlib import Path
from typing import Dict, List, Set, Tuple

REQUIRED_DEMO_PAGES = [
    "demo-k02.html",
    "demo-k13.html",
    "demo-k16.html",
    "demo-k04.html",
    "demo-k07.html",
]

REQUIRED_HTML_PAGES = [
    "index.html",
    "principles.html",
    "tools.html",
    "demos.html",
    "research.html",
    "progress.html",
    "support.html",
    "404.html",
] + REQUIRED_DEMO_PAGES

REQUIRED_DEMO_FILES = [
    "k02_argyrodite_demo.html",
    "k13_metabolic_sl_demo.html",
    "k16_wash_trading_demo.html",
    "k16_public_demo_cert.lean",
    "k04_lean_fasttrack_demo.html",
    "k07_microct_anisotropy_demo.html",
]

REQUIRED_HTTP_PATHS = (
    [
        "/",
        "/index.html",
        "/principles.html",
        "/tools.html",
        "/demos.html",
        "/research.html",
        "/progress.html",
        "/support.html",
        "/404.html",
        "/data/metrics.json",
        "/data/links.json",
        "/data/demos.json",
        "/data/progress.json",
        "/data/findings.json",
        "/assets/style.css",
        "/assets/app.js",
        "/assets/theme-init.js",
        "/assets/favicon.svg",
        "/favicon.ico",
    ]
    + [f"/{page}" for page in REQUIRED_DEMO_PAGES]
    + [f"/demos/{name}" for name in REQUIRED_DEMO_FILES]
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

# Explicit project-dedicated contact address approved by founder (all other webmail remains blocked).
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
    ]


def _build_forbidden_zone3_literals() -> List[Tuple[str, str]]:
    """Internal Zone-3/4 construction recipes & private module/tool names forbidden on public pages (AGENTS.md §9.4)."""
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
    ]


def _build_forbidden_zone3_regexes() -> List[Tuple[str, re.Pattern[str]]]:
    """Regex guards for internal wave task IDs and Zone-3/4 discovery IDs constructed from fragments."""
    return [
        ("z3_task_id", re.compile(r"\b" + "z" + r"(?:17[2-9]|18[0-9]|19[0-8])\b", re.IGNORECASE)),
        ("z3_obj_priv", re.compile(r"\b" + "obj-" + r"(?:0[89]|1[124])\b", re.IGNORECASE)),
    ]


def _build_anti_stale_rules() -> List[Tuple[str, Tuple[str, ...], str, str]]:
    """Construct anti-stale / deprecated-provider checks from fragments so this script stays self-clean."""
    deprecated_mor_url = "polar" + ".sh"
    deprecated_ch_key = "polar_" + "sponsorship"
    deprecated_monthly = "polar " + "monthly"
    deprecated_funding = "polar" + ":"
    donation_files = (
        "web:support.html",
        "web:data/links.json",
        "web:assets/app.js",
        "pub:templates/org-dot-github/FUNDING.yml",
        "pub:templates/org-dot-github/profile/README.md",
        "pub:vize-teze-uvod.md",
    )
    return [
        ("stale_deprecated_donation_mor_url", donation_files, deprecated_mor_url, "deprecated voluntary-donation provider URL"),
        ("stale_deprecated_donation_key", donation_files, deprecated_ch_key, "deprecated voluntary-donation channel key"),
        ("stale_deprecated_donation_tier", ("web:support.html",), deprecated_monthly, "deprecated voluntary-donation monthly tier"),
        ("stale_deprecated_funding_key", ("pub:templates/org-dot-github/FUNDING.yml",), deprecated_funding, "deprecated FUNDING.yml provider key"),
        (
            "stale_prelaunch_repos_en",
            ("web:support.html",),
            "finalizing our " + "open-source repositories",
            "pre-launch repositories banner on live support page",
        ),
        (
            "stale_prelaunch_repos_cz",
            ("web:support.html",),
            "nejprve dotahujeme " + "veřejné open-source repozitáře",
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
            "pro budoucí " + "sekci /principles",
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
    """Collects metrics slots, language blocks, IDs, links, SVGs, and CSP violations."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: Set[str] = set()
        self.lang_counts: Dict[str, int] = {"en": 0, "cz": 0}
        self.metric_slots: List[Tuple[str, str]] = []
        self.links: List[Tuple[str, str]] = []
        self.external_urls: List[str] = []
        self.csp_violations: List[str] = []
        self.svg_lang_counts: Dict[str, int] = {"en": 0, "cz": 0}
        self.theme_buttons: Set[str] = set()
        self.script_srcs: Set[str] = set()
        self.stylesheets: Set[str] = set()
        self.has_viewport = False

        self._metric_stack: List[Tuple[int, str, List[str]]] = []
        self._depth = 0
        self._in_script_no_src = False

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, str | None]]) -> None:
        self._depth += 1
        attr_map = {k.lower(): (v or "") for k, v in attrs}

        if "id" in attr_map and attr_map["id"]:
            self.ids.add(attr_map["id"])

        lang = attr_map.get("data-lang", "")
        if lang in self.lang_counts:
            self.lang_counts[lang] += 1
        if tag == "svg" and lang in self.svg_lang_counts:
            self.svg_lang_counts[lang] += 1

        for key in attr_map:
            if key.startswith("on"):
                self.csp_violations.append(f"inline event handler <{tag} {key}=...>")
            if key == "style":
                self.csp_violations.append(f"inline style attribute on <{tag}>")

        if tag == "style":
            self.csp_violations.append("inline <style> tag")

        if tag == "meta" and attr_map.get("name", "").lower() == "viewport":
            if "width=device-width" in attr_map.get("content", "").lower():
                self.has_viewport = True

        if tag == "link" and attr_map.get("rel", "").lower() == "stylesheet":
            href_val = attr_map.get("href", "").strip()
            if href_val:
                self.stylesheets.add(href_val)

        if tag == "script":
            src_val = attr_map.get("src", "").strip()
            if not src_val:
                self._in_script_no_src = True
                self.csp_violations.append("inline <script> block without src")
            else:
                self.script_srcs.add(src_val)

        if tag == "button" and "data-set-theme" in attr_map:
            self.theme_buttons.add(attr_map["data-set-theme"])

        for ref_attr in ("href", "src", "action", "poster"):
            val = attr_map.get(ref_attr, "").strip()
            if not val:
                continue
            low = val.lower()
            if low.startswith(("http://", "https://", "//")):
                self.external_urls.append(f"<{tag} {ref_attr}={val}>")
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

    def handle_endtag(self, tag: str) -> None:
        if tag == "script":
            self._in_script_no_src = False
        while self._metric_stack and self._metric_stack[-1][0] == self._depth:
            _, key, buf = self._metric_stack.pop()
            text = " ".join("".join(buf).split())
            self.metric_slots.append((key, text))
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

    # Exact arithmetic invariants (0 silent rounding or mismatch)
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
        "demos_count": str(c["demos_count"]),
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
    """Validate URLs in data/links.json strictly in both staging and live modes."""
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


def check_links_json(web_root: Path, errors: List[str]) -> Tuple[str, str]:
    """Validate single Live Switch data/links.json schema and strict live-mode readiness."""
    links_path = web_root / "data" / "links.json"
    if not links_path.is_file():
        errors.append("Missing data/links.json")
        return "missing", ""

    try:
        data = json.loads(links_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"Invalid JSON in data/links.json: {exc}")
        return "invalid", ""

    if not isinstance(data, dict):
        errors.append("data/links.json root must be a JSON object")
        return "invalid", ""

    for field in ("schema_version", "launch_mode", "site_url", "github_org_url", "contact_email", "channels"):
        if field not in data:
            errors.append(f"data/links.json missing required top-level field '{field}'")

    launch_mode = str(data.get("launch_mode", ""))
    if launch_mode not in {"staging", "live"}:
        errors.append(f"data/links.json launch_mode must be 'staging' or 'live', got '{launch_mode}'")

    channels = data.get("channels")
    required_channels = (
        "micro_donation",
        "github_sponsors",
        "major_sponsor_contact",
    )
    handle_channels = {"micro_donation", "github_sponsors"}
    deprecated_ch = "polar_" + "sponsorship"
    if not isinstance(channels, dict):
        errors.append("data/links.json 'channels' must be an object")
        return launch_mode or "invalid", ""
    if deprecated_ch in channels:
        errors.append(f"data/links.json must not include deprecated donation channel '{deprecated_ch}'")

    live_mode = launch_mode == "live"

    # Validate non-empty URLs strictly in BOTH staging and live modes (blocks http://, javascript:, https://)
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
                    errors.append(
                        f"data/links.json live channel '{ch_name}' is enabled but url is empty"
                    )
            elif url:
                errors.append(
                    f"data/links.json live disabled channel '{ch_name}' must have empty url='', got '{url}'"
                )

            if ch_name == "major_sponsor_contact":
                ch_email = str(ch.get("email", "")).strip()
                if ch_email:
                    validated = _validate_project_email(ch_email, "channels.major_sponsor_contact.email", errors)
                    if allowed_live_email and validated and validated != allowed_live_email:
                        errors.append(
                            "data/links.json channels.major_sponsor_contact.email must match contact_email"
                        )
                    elif validated and not allowed_live_email:
                        allowed_live_email = validated

        if active_donation_channels < 1 and not allowed_live_email:
            major_ch = channels.get("major_sponsor_contact")
            has_contact = isinstance(major_ch, dict) and bool(major_ch.get("enabled")) and bool(str(major_ch.get("url", "")).strip())
            if not has_contact:
                errors.append(
                    "data/links.json in 'live' mode requires at least one enabled contact or support channel"
                )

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

    return launch_mode, allowed_live_email


def check_html_and_assets(web_root: Path, metric_values: Dict[str, str], errors: List[str]) -> Dict[str, int]:
    inspectors: Dict[str, SiteHTMLInspector] = {}
    total_metric_slots = 0
    metric_drift = 0
    total_html_links = 0

    for page in REQUIRED_HTML_PAGES:
        path = web_root / page
        if not path.is_file():
            errors.append(f"Missing required HTML page: {page}")
            continue
        inspector = SiteHTMLInspector()
        inspector.feed(path.read_text(encoding="utf-8"))
        inspector.close()
        inspectors[page] = inspector

        if inspector.lang_counts["en"] == 0 or inspector.lang_counts["cz"] == 0:
            errors.append(f"{page}: missing EN or CZ bilingual blocks ({inspector.lang_counts})")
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

        for ext in inspector.external_urls:
            errors.append(f"{page}: forbidden external resource URL {ext}")
        for csp in inspector.csp_violations:
            errors.append(f"{page}: CSP violation: {csp}")
        if not inspector.has_viewport:
            errors.append(f"{page}: missing responsive <meta name='viewport' content='width=device-width, ...'>")
        if "assets/style.css" not in inspector.stylesheets:
            errors.append(f"{page}: missing <link rel='stylesheet' href='assets/style.css'>")
        if inspector.theme_buttons != {"system", "light", "dark"}:
            errors.append(
                f"{page}: expected 3-state theme switcher (system/light/dark), found {sorted(inspector.theme_buttons)}"
            )
        if "assets/theme-init.js" not in inspector.script_srcs:
            errors.append(f"{page}: missing external FOUC-guard <script src='assets/theme-init.js'>")
        if "assets/app.js" not in inspector.script_srcs:
            errors.append(f"{page}: missing external <script src='assets/app.js'>")

        if page != "404.html":
            nav_targets = {tgt for attr, tgt in inspector.links if attr == "href"}
            for req_nav in ("index.html", "principles.html", "tools.html", "demos.html", "research.html", "progress.html", "support.html"):
                if req_nav not in nav_targets:
                    errors.append(f"{page}: missing top/footer navigation link to '{req_nav}'")

        if page == "principles.html":
            if inspector.svg_lang_counts["en"] < 2 or inspector.svg_lang_counts["cz"] < 2:
                errors.append(
                    "principles.html: expected >= 2 inline SVG diagrams (Principle 1 & Principle 8) "
                    f"for both en & cz, found {inspector.svg_lang_counts}"
                )

    # Verify every internal link and anchor target across all parsed pages (cached per unique target)
    web_root_str = str(web_root)
    target_is_file_cache: Dict[str, bool] = {}
    for page, inspector in inspectors.items():
        for ref_attr, raw_target in inspector.links:
            total_html_links += 1
            target_file, _, frag = raw_target.partition("#")
            if not target_file:
                if frag and frag not in inspector.ids:
                    errors.append(f"{page}: broken same-page anchor '#{frag}'")
                continue
            exists_ok = target_is_file_cache.get(target_file)
            if exists_ok is None:
                exists_ok = os.path.isfile(os.path.normpath(os.path.join(web_root_str, target_file)))
                target_is_file_cache[target_file] = exists_ok
            if not exists_ok:
                errors.append(f"{page}: broken relative {ref_attr}='{raw_target}'")
                continue
            if frag and target_file in inspectors and frag not in inspectors[target_file].ids:
                errors.append(f"{page}: broken anchor '{raw_target}' (missing id='{frag}' in {target_file})")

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
            for marker in ("@media (prefers-color-scheme: dark)", ':root[data-theme="dark"]', ':root[data-theme="light"]'):
                if marker not in content:
                    errors.append(f"assets/style.css missing theme rule '{marker}'")
        if asset_rel == "assets/app.js":
            for marker in ("oriented_cells_theme", "prefers-color-scheme: dark"):
                if marker not in content:
                    errors.append(f"assets/app.js missing theme controller token '{marker}'")

    return {
        "metric_slots": total_metric_slots,
        "metric_drift": metric_drift,
        "html_links": total_html_links,
    }


def check_deploy_configs(web_root: Path, errors: List[str]) -> None:
    wrangler = web_root / "wrangler.jsonc"
    if not wrangler.is_file():
        errors.append("Missing wrangler.jsonc")
    else:
        raw = wrangler.read_text(encoding="utf-8")
        stripped = "\n".join(
            line for line in raw.splitlines() if not line.lstrip().startswith("//")
        )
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
            "X-Content-Type-Options: nosniff",
            "Referrer-Policy:",
            "/data/links.json",
            "/data/demos.json",
            "/data/progress.json",
            "/data/findings.json",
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
        errors.append(
            "Missing deploy workflow (expected ci/deploy-cloudflare.yml or .github/workflows/deploy-cloudflare.yml)"
        )
    else:
        ci_text = ci_path.read_text(encoding="utf-8")
        if "scripts/check_site.py" not in ci_text or "cloudflare/wrangler-action" not in ci_text:
            errors.append(
                f"{ci_path.relative_to(web_root)} must invoke scripts/check_site.py and cloudflare/wrangler-action"
            )
        if "github.event_name == 'workflow_dispatch'" not in ci_text:
            errors.append(
                f"{ci_path.relative_to(web_root)} deploy-production must support workflow_dispatch (AF-46)"
            )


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
                    errors.append(
                        f"{md_path.relative_to(audit_root)}:{line_no}: broken relative MD link '{target}'"
                    )

    return {"md_files": len(md_files), "md_links": total_links, "file_hrefs": file_hrefs}


def check_progress_json(
    web_root: Path,
    metrics_data: Dict[str, object],
    errors: List[str],
) -> Dict[str, int]:
    """Validate data/progress.json (schema 1.1) and 1:1 parity with progress.html, index.html & research.html."""
    progress_path = web_root / "data" / "progress.json"
    if not progress_path.is_file():
        errors.append("Missing data/progress.json")
        return {"tracks": 0, "milestones": 0, "recent": 0, "archived": 0}

    try:
        pdata = json.loads(progress_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"Invalid JSON in data/progress.json: {exc}")
        return {"tracks": 0, "milestones": 0, "recent": 0, "archived": 0}

    if not isinstance(pdata, dict):
        errors.append("data/progress.json root must be a JSON object")
        return {"tracks": 0, "milestones": 0, "recent": 0, "archived": 0}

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
        errors.append(f"data/progress.json disclosure_zone must be 'ZONE_1_2_PUBLIC_ONLY', got '{pdata.get('disclosure_zone')}'")

    if pdata.get("sync_commit") != metrics_data.get("sync_commit"):
        errors.append(
            f"data/progress.json sync_commit '{pdata.get('sync_commit')}' != metrics.json '{metrics_data.get('sync_commit')}'"
        )
    if pdata.get("sync_date") != metrics_data.get("sync_date"):
        errors.append(
            f"data/progress.json sync_date '{pdata.get('sync_date')}' != metrics.json '{metrics_data.get('sync_date')}'"
        )

    policy = pdata.get("editorial_policy")
    max_recent = 5
    if not isinstance(policy, dict):
        errors.append("data/progress.json 'editorial_policy' must be an object")
    else:
        mr = policy.get("max_recent_milestones")
        if not isinstance(mr, int) or not (1 <= mr <= 5):
            errors.append(f"data/progress.json editorial_policy.max_recent_milestones must be 1..5, got {mr!r}")
        else:
            max_recent = mr
        if policy.get("date_granularity") != "YYYY-MM-DD":
            errors.append(
                f"data/progress.json editorial_policy.date_granularity expected 'YYYY-MM-DD', got {policy.get('date_granularity')!r}"
            )
        if policy.get("patch_noise") is not False:
            errors.append("data/progress.json editorial_policy.patch_noise must be false")
        if not str(policy.get("compression_rule", "")).strip():
            errors.append("data/progress.json editorial_policy.compression_rule must be non-empty")

    summary = pdata.get("summary")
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
        "demos_count",
        "physics_probes",
        "complexity_probes",
        "rng_count",
        "sorry_count",
    )
    if not isinstance(summary, dict) or not isinstance(counts, dict):
        errors.append("data/progress.json 'summary' must be an object matching metrics.json counts")
    else:
        for key in shared_keys:
            if summary.get(key) != counts.get(key):
                errors.append(
                    f"data/progress.json summary.{key}={summary.get(key)} != metrics.json counts.{key}={counts.get(key)}"
                )

    tracks = pdata.get("tracks")
    milestones = pdata.get("milestones")
    if not isinstance(tracks, list) or not (5 <= len(tracks) <= 8):
        errors.append(f"data/progress.json expected 5..8 tracks, got {len(tracks) if isinstance(tracks, list) else type(tracks).__name__}")
        tracks = []
    if not isinstance(milestones, list) or not (6 <= len(milestones) <= 20):
        errors.append(f"data/progress.json expected 6..20 milestones, got {len(milestones) if isinstance(milestones, list) else type(milestones).__name__}")
        milestones = []

    recent_ms = [m for m in milestones if isinstance(m, dict) and m.get("bucket") == "recent"]
    archived_ms = [m for m in milestones if isinstance(m, dict) and m.get("bucket") == "archived"]
    if len(recent_ms) + len(archived_ms) != len(milestones):
        errors.append("data/progress.json every milestone must specify bucket='recent' or bucket='archived'")
    if not (1 <= len(recent_ms) <= max_recent):
        errors.append(
            f"data/progress.json recent milestones count {len(recent_ms)} violates 1..{max_recent} compression limit"
        )
    if len(archived_ms) < 3:
        errors.append(f"data/progress.json expected >= 3 verbatim archived milestones, got {len(archived_ms)}")

    progress_html = (web_root / "progress.html").read_text(encoding="utf-8") if (web_root / "progress.html").is_file() else ""
    research_html = (web_root / "research.html").read_text(encoding="utf-8")
    index_html = (web_root / "index.html").read_text(encoding="utf-8")

    ms_sec_match = re.search(r'<section\s+class="section"\s+id="milestones">.*?</section>', progress_html, re.DOTALL)
    ms_sec_html = ms_sec_match.group(0) if ms_sec_match else ""
    arch_match = re.search(r'<details\s+class="archive-disclosure"\s+id="history-archive">.*?</details>', ms_sec_html, re.DOTALL)
    arch_html = arch_match.group(0) if arch_match else ""
    recent_html = ms_sec_html[: arch_match.start()] if arch_match else ms_sec_html

    tracks_match = re.search(r'<section\s+class="section"\s+id="active-tracks">.*?</section>', progress_html, re.DOTALL)
    tracks_html = tracks_match.group(0) if tracks_match else ""

    if not ms_sec_html:
        errors.append('progress.html missing <section class="section" id="milestones">')
    if not arch_html:
        errors.append('progress.html missing collapsible <details class="archive-disclosure" id="history-archive">')
    if not tracks_html:
        errors.append('progress.html missing <section class="section" id="active-tracks">')
    elif 'id="open-vs-protected"' not in tracks_html:
        errors.append("progress.html#active-tracks missing #open-vs-protected callout")

    if isinstance(summary, dict) and progress_html:
        required_tokens = [
            str(pdata.get("sync_commit", "")),
            str(pdata.get("sync_date", "")),
            _format_en(int(summary.get("theorems_total", 0))),
            _format_cz(int(summary.get("theorems_total", 0))),
            _format_en(int(summary.get("theorems_research", 0))),
            _format_cz(int(summary.get("theorems_research", 0))),
            _format_en(int(summary.get("theorems_core", 0))),
            _format_cz(int(summary.get("theorems_core", 0))),
            _format_en(int(summary.get("theorems_math_probes", 0))),
            _format_cz(int(summary.get("theorems_math_probes", 0))),
            str(int(summary.get("theorems_physics", 0))),
            str(int(summary.get("theorems_m3_libs", 0))),
            str(int(summary.get("modules_total", 0))),
            str(int(summary.get("modules_core", 0))),
            str(int(summary.get("modules_math_probes", 0))),
            str(int(summary.get("modules_physics", 0))),
            str(int(summary.get("physics_probes", 0))),
            str(int(summary.get("complexity_probes", 0))),
            str(int(summary.get("m3_tamper_rejected", 0))),
        ]
        for tok in required_tokens:
            if tok and tok not in progress_html:
                errors.append(f"progress.html missing synced metric token '{tok}' from progress.json")

    for tr in tracks:
        if not isinstance(tr, dict):
            errors.append("data/progress.json track entry must be an object")
            continue
        for req_k in ("id", "status_badge", "zone", "title_en", "title_cz", "summary_en", "summary_cz", "metrics"):
            if not tr.get(req_k):
                errors.append(f"data/progress.json track '{tr.get('id', '?')}' missing '{req_k}'")
        tid = str(tr.get("id", ""))
        if tid and f'data-track-id="{tid}"' not in tracks_html:
            errors.append(f"progress.html#active-tracks missing track card data-track-id='{tid}'")
        t_metrics = tr.get("metrics")
        if isinstance(t_metrics, dict) and isinstance(counts, dict):
            for mk, mv in t_metrics.items():
                if mk in counts and counts[mk] != mv:
                    errors.append(
                        f"data/progress.json track '{tid}' metrics.{mk}={mv} != metrics.json counts.{mk}={counts[mk]}"
                    )

    daily_iso_re = re.compile(r"^\d{4}-\d{2}-\d{2}$")
    coarse_quarter_re = re.compile(r"\b20\d{2}-Q[1-4]\b", re.IGNORECASE)
    coarse_month_re = re.compile(r"\b20\d{2}-(?:0[1-9]|1[0-2])(?![-\d])")
    all_iso = True

    raw_progress_json = (web_root / "data" / "progress.json").read_text(encoding="utf-8")
    for label, pat in (("quarter", coarse_quarter_re), ("month-only", coarse_month_re)):
        if pat.search(raw_progress_json):
            all_iso = False
            errors.append(f"data/progress.json contains forbidden coarse {label} date (must use exact YYYY-MM-DD)")
        if ms_sec_html and pat.search(ms_sec_html):
            all_iso = False
            errors.append(f"progress.html#milestones contains forbidden coarse {label} date (must use exact YYYY-MM-DD)")

    if ms_sec_html:
        html_dates = re.findall(r'<span\s+class="timeline-date">\s*([^<]+?)\s*</span>', ms_sec_html)
        if len(html_dates) != len(milestones):
            all_iso = False
            errors.append(
                f"progress.html#milestones has {len(html_dates)} .timeline-date spans, expected {len(milestones)}"
            )
        for hdate in html_dates:
            if not daily_iso_re.match(hdate):
                all_iso = False
                errors.append(f"progress.html .timeline-date '{hdate}' must match strict YYYY-MM-DD")
            else:
                try:
                    datetime.date.fromisoformat(hdate)
                except ValueError:
                    all_iso = False
                    errors.append(f"progress.html .timeline-date '{hdate}' is not a valid calendar date")

    for ms in milestones:
        if not isinstance(ms, dict):
            errors.append("data/progress.json milestone entry must be an object")
            continue
        for req_k in ("id", "bucket", "date", "zone_badge", "title_en", "title_cz", "fact_en", "fact_cz", "summary_en", "summary_cz"):
            if not ms.get(req_k):
                errors.append(f"data/progress.json milestone '{ms.get('id', '?')}' missing '{req_k}'")
        mid = str(ms.get("id", ""))
        bucket = str(ms.get("bucket", ""))
        mdate = str(ms.get("date", ""))
        if not daily_iso_re.match(mdate):
            all_iso = False
            errors.append(f"data/progress.json milestone '{mid}' date '{mdate}' must match strict YYYY-MM-DD")
        else:
            try:
                datetime.date.fromisoformat(mdate)
            except ValueError:
                all_iso = False
                errors.append(f"data/progress.json milestone '{mid}' date '{mdate}' is not a valid calendar date")
        target_slice = recent_html if bucket == "recent" else arch_html
        slice_label = "progress.html#milestones (recent)" if bucket == "recent" else "progress.html#history-archive (archived)"
        if mid and f'data-milestone-id="{mid}"' not in target_slice:
            errors.append(f"{slice_label} missing milestone data-milestone-id='{mid}'")
        if mdate and mdate not in target_slice:
            errors.append(f"{slice_label} missing milestone date '{mdate}'")

    if 'href="progress.html"' not in index_html:
        errors.append("index.html missing link href='progress.html'")
    if 'href="progress.html#milestones"' not in research_html or 'id="research-progress"' not in research_html:
        errors.append("research.html missing compact signpost (#research-progress -> progress.html#milestones)")
    if 'class="progress-timeline"' in research_html or 'class="findings-grid"' in research_html:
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
    """Validate data/findings.json schema, double-gate safety disclaimers, and 1:1 HTML parity on progress.html."""
    findings_path = web_root / "data" / "findings.json"
    if not findings_path.is_file():
        errors.append("Missing data/findings.json")
        return {"findings": 0}

    try:
        fdata = json.loads(findings_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"Invalid JSON in data/findings.json: {exc}")
        return {"findings": 0}

    if not isinstance(fdata, dict):
        errors.append("data/findings.json root must be a JSON object")
        return {"findings": 0}

    for field in (
        "schema_version",
        "project_name",
        "disclosure_zone",
        "safety_policy",
        "sync_commit",
        "sync_date",
        "findings_count",
        "findings",
    ):
        if field not in fdata:
            errors.append(f"data/findings.json missing required top-level field '{field}'")

    if fdata.get("disclosure_zone") != "ZONE_1_2_PUBLIC_ONLY":
        errors.append(
            f"data/findings.json disclosure_zone must be 'ZONE_1_2_PUBLIC_ONLY', got '{fdata.get('disclosure_zone')}'"
        )
    if fdata.get("safety_policy") != "RESPONSIBLE_DISCLOSURE_ZERO_HARM":
        errors.append(
            f"data/findings.json safety_policy must be 'RESPONSIBLE_DISCLOSURE_ZERO_HARM', got '{fdata.get('safety_policy')}'"
        )
    if fdata.get("sync_commit") != metrics_data.get("sync_commit"):
        errors.append(
            f"data/findings.json sync_commit '{fdata.get('sync_commit')}' != metrics.json '{metrics_data.get('sync_commit')}'"
        )
    if fdata.get("sync_date") != metrics_data.get("sync_date"):
        errors.append(
            f"data/findings.json sync_date '{fdata.get('sync_date')}' != metrics.json '{metrics_data.get('sync_date')}'"
        )

    items = fdata.get("findings")
    if not isinstance(items, list) or len(items) != 7 or fdata.get("findings_count") != len(items):
        errors.append(
            f"data/findings.json expected 7 findings matching findings_count, got {len(items) if isinstance(items, list) else type(items).__name__}"
        )
        items = []

    progress_html = (web_root / "progress.html").read_text(encoding="utf-8") if (web_root / "progress.html").is_file() else ""
    research_html = (web_root / "research.html").read_text(encoding="utf-8")
    demos_html = (web_root / "demos.html").read_text(encoding="utf-8")
    index_html = (web_root / "index.html").read_text(encoding="utf-8")

    sec_match = re.search(
        r'<section\s+class="section section-alt"\s+id="verified-findings">.*?</section>',
        progress_html,
        re.DOTALL,
    )
    sec_html = sec_match.group(0) if sec_match else ""
    if not sec_html:
        errors.append('progress.html missing <section class="section section-alt" id="verified-findings">')
    else:
        for req_tok in (
            'id="responsible-disclosure-policy"',
            "NOT MEDICAL ADVICE",
            "NEN\u00cd L\u00c9KA\u0158SK\u00c1 RADA",
            "COMPUTATIONAL HYPOTHESIS \u2014 NOT MEDICAL ADVICE",
            "V\u00ddPO\u010cETN\u00cd HYPOT\u00c9ZA \u2014 NEN\u00cd L\u00c9KA\u0158SK\u00c1 RADA",
        ):
            if req_tok not in sec_html:
                errors.append(f"progress.html#verified-findings missing mandatory safety token '{req_tok}'")

        for item in items:
            if not isinstance(item, dict):
                errors.append("data/findings.json item must be an object")
                continue
            fid = str(item.get("id", ""))
            for req_k in (
                "id",
                "status_badge",
                "zone",
                "title_en",
                "title_cz",
                "fact_en",
                "fact_cz",
                "summary_en",
                "summary_cz",
                "safety_boundary_en",
                "safety_boundary_cz",
            ):
                if not item.get(req_k):
                    errors.append(f"data/findings.json item '{fid or '?'}' missing '{req_k}'")
            if fid and f'data-finding-id="{fid}"' not in sec_html:
                errors.append(f"progress.html#verified-findings missing card data-finding-id='{fid}'")
            if fid in {"non-paralog-metabolic-2ko", "spaced-learning-sleep-confounds"}:
                if "NOT MEDICAL ADVICE" not in str(item.get("safety_boundary_en", "")):
                    errors.append(f"data/findings.json '{fid}' missing NOT MEDICAL ADVICE in safety_boundary_en")
                if "NEN\u00cd L\u00c9KA\u0158SK\u00c1 RADA" not in str(item.get("safety_boundary_cz", "")):
                    errors.append(f"data/findings.json '{fid}' missing NENÍ LÉKAŘSKÁ RADA in safety_boundary_cz")
            if fid == "non-paralog-metabolic-2ko":
                if "COMPUTATIONAL HYPOTHESIS \u2014 NOT MEDICAL ADVICE" not in str(item.get("safety_boundary_en", "")):
                    errors.append("data/findings.json 'non-paralog-metabolic-2ko' missing COMPUTATIONAL HYPOTHESIS disclaimer")
                if "V\u00ddPO\u010cETN\u00cd HYPOT\u00c9ZA \u2014 NEN\u00cd L\u00c9KA\u0158SK\u00c1 RADA" not in str(item.get("safety_boundary_cz", "")):
                    errors.append("data/findings.json 'non-paralog-metabolic-2ko' missing Czech COMPUTATIONAL HYPOTHESIS disclaimer")

    if 'href="progress.html#verified-findings"' not in demos_html:
        errors.append("demos.html missing link href='progress.html#verified-findings'")
    if 'href="progress.html#verified-findings"' not in index_html:
        errors.append("index.html missing link href='progress.html#verified-findings'")
    if 'href="progress.html#verified-findings"' not in research_html:
        errors.append("research.html missing link href='progress.html#verified-findings'")

    return {"findings": len(items)}


def check_demos_gallery(
    web_root: Path,
    audit_root: Path,
    is_monorepo: bool,
    errors: List[str],
) -> Dict[str, int]:
    """Verify data/demos.json manifest and exact SHA-256 mirror of all 6 demo artifacts."""
    demos_json = web_root / "data" / "demos.json"
    if not demos_json.is_file():
        errors.append("Missing data/demos.json")
        return {"demos_verified": 0, "demo_files_verified": 0}

    try:
        manifest = json.loads(demos_json.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"Invalid JSON in data/demos.json: {exc}")
        return {"demos_verified": 0, "demo_files_verified": 0}

    demos = manifest.get("demos")
    if not isinstance(demos, list) or len(demos) != 5 or manifest.get("demo_count") != 5:
        errors.append(f"data/demos.json expected 5 demos, got {manifest.get('demo_count')}")
        return {"demos_verified": 0, "demo_files_verified": 0}

    seen_files: Dict[str, Tuple[int, str]] = {}
    ext_url_re = re.compile(r"https?://[^\s\"'<>]+", re.IGNORECASE)
    script_re = re.compile(r"<script\b|\bon[a-z]+\s*=", re.IGNORECASE)

    for entry in demos:
        files = entry.get("files", [])
        for fi in files:
            fname = str(fi.get("filename", ""))
            href = str(fi.get("href", ""))
            expected_bytes = int(fi.get("bytes", -1))
            expected_sha = str(fi.get("sha256", ""))
            if href != f"demos/{fname}":
                errors.append(f"data/demos.json invalid href '{href}' for '{fname}'")
            target = web_root / "demos" / fname
            if not target.is_file():
                errors.append(f"Missing mirrored demo artifact: demos/{fname}")
                continue
            raw = target.read_bytes()
            actual_sha = hashlib.sha256(raw).hexdigest()
            if len(raw) != expected_bytes:
                errors.append(f"demos/{fname}: byte size mismatch ({len(raw)} != {expected_bytes})")
            if actual_sha != expected_sha:
                errors.append(f"demos/{fname}: SHA-256 mismatch against data/demos.json")
            seen_files[fname] = (len(raw), actual_sha)

            if fname.endswith(".html"):
                html_txt = raw.decode("utf-8")
                if script_re.search(html_txt):
                    errors.append(f"demos/{fname}: contains forbidden <script> or inline event handler")
                for url in ext_url_re.findall(html_txt):
                    if not url.startswith("http://www.w3.org/2000/svg"):
                        errors.append(f"demos/{fname}: contains forbidden external URL '{url}'")

    for req_file in REQUIRED_DEMO_FILES:
        if req_file not in seen_files:
            errors.append(f"data/demos.json missing required demo artifact '{req_file}'")

    if is_monorepo:
        src_manifest_path = audit_root.parent / "aplikace" / "demo-galerie" / "demos_manifest.json"
        if not src_manifest_path.is_file():
            errors.append("Monorepo source aplikace/demo-galerie/demos_manifest.json missing")
        else:
            src_mf = json.loads(src_manifest_path.read_text(encoding="utf-8"))
            for src_entry in src_mf.get("demos", []):
                for src_fi in src_entry.get("files", []):
                    fname = str(src_fi.get("filename", ""))
                    src_sha = str(src_fi.get("sha256", ""))
                    src_bytes = int(src_fi.get("bytes", -1))
                    if fname not in seen_files:
                        errors.append(f"Mirrored demos/ missing source file '{fname}' from aplikace/demo-galerie")
                    elif seen_files[fname] != (src_bytes, src_sha):
                        errors.append(
                            f"demos/{fname}: SHA-256/size drift against aplikace/demo-galerie/demos_manifest.json"
                        )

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
    # Boundary-aware struct-size regex constructed from fragments (avoids #64748b / SHA-256 hex false positives)
    struct_size_compact_re = re.compile(r"(?<![0-9a-fA-F#])" + "4" + "8" + r"\s*[bB](?![0-9a-fA-F])")
    # Real email detector (excludes placeholder angle-bracket templates like contact@<domain>)
    real_email_re = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
    links_json_resolved = (web_root / "data" / "links.json").resolve()
    scanned = 0
    leaks = 0

    for path in sorted(audit_root.rglob("*")):
        if not path.is_file():
            continue
        if "__pycache__" in path.parts or ".git" in path.parts:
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
        for sub_name in ("templates", "kampane", "audio", "reporty-" + "spravcum"):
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
    """Ensure personal Czech tax/legal status and internal runbooks never leak into public files."""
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
    """Ensure Zone-3/4 internal construction recipes and private core/tool names stay out of public files."""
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
) -> Dict[str, int]:
    """Mechanical content anti-drift gate (AGENTS.md §8 / AF-40):
    (a) MT-22/23 card in research.html matches actual \\title in arxiv_note_etg_emcp_draft.tex,
    (b) k13_version matches across metrics.json, tools.html, and monorepo README.md,
    (c) 8 principles + Principle 8 + 3 adaptive entry paths stay synchronized across web & docs.
    """
    checks = 0
    drift = 0

    def fail(msg: str) -> None:
        nonlocal drift
        drift += 1
        errors.append(f"CONTENT_DRIFT: {msg}")

    # (a) MT-22/23 card vs. immutable TeX draft title
    checks += 1
    research_html = (web_root / "research.html").read_text(encoding="utf-8")
    mt22_match = re.search(r'<div class="card" id="mt22">.*?</div>\s*</div>', research_html, re.DOTALL)
    mt22_block = mt22_match.group(0) if mt22_match else ""
    required_mt22_terms = ("ETG", "UDCP", "Erasure-Mask", "EMCP", "Zero-Mathlib")
    if not mt22_block:
        fail("research.html missing <div class=\"card\" id=\"mt22\"> card")
    else:
        for term in required_mt22_terms:
            if term not in mt22_block:
                fail(f"research.html#mt22 missing required title keyword '{term}'")

    if is_monorepo:
        checks += 1
        tex_path = (
            audit_root.parent
            / "matematika"
            / "sondy"
            / "mt22-etg-asymetrie-a-degenerace"
            / "arxiv_note_etg_emcp_draft.tex"
        )
        if not tex_path.is_file():
            fail(f"Expected immutable MT-22/23 TeX source missing: {tex_path.name}")
        else:
            tex_text = tex_path.read_text(encoding="utf-8")
            tex_title = ""
            start_idx = tex_text.find("\\title{")
            if start_idx != -1:
                depth = 0
                for pos in range(start_idx + len("\\title{"), len(tex_text)):
                    ch = tex_text[pos]
                    if ch == "{":
                        depth += 1
                    elif ch == "}":
                        if depth == 0:
                            tex_title = tex_text[start_idx + len("\\title{") : pos]
                            break
                        depth -= 1
            for term in ("ETG", "UDCP", "Erasure-Mask", "Zero-Mathlib"):
                if term not in tex_title:
                    fail(f"MT-22/23 TeX \\title unexpectedly lacks '{term}'")

    # (b) Tool & library version parity across metrics.json, tools.html, demos.html, and monorepo README.md
    checks += 1
    k02_ver = str(metrics_data.get("k02_version", ""))
    k13_ver = str(metrics_data.get("k13_version", ""))
    k16_ver = str(metrics_data.get("k16_version", ""))
    cubical_ver = str(metrics_data.get("cubical_dec_version", ""))
    toric_ver = str(metrics_data.get("toric_loop_cert_version", ""))
    tools_html = (web_root / "tools.html").read_text(encoding="utf-8")
    demos_html = (web_root / "demos.html").read_text(encoding="utf-8")
    expected_k02_snippet = f'IonicLoop-XRay <code>v<span data-metric="k02_version">{k02_ver}</span></code>'
    expected_tools_snippet = f'RAF-CRNT-Audit <code>v<span data-metric="k13_version">{k13_ver}</span></code>'
    expected_k16_snippet = f'CycleLedger-Cert <code>v<span data-metric="k16_version">{k16_ver}</span></code>'
    expected_cubical_snippet = f'CubicalDEC <code>v<span data-metric="cubical_dec_version">{cubical_ver}</span></code>'
    expected_toric_snippet = f'ToricLoopCert <code>v<span data-metric="toric_loop_cert_version">{toric_ver}</span></code>'
    if k02_ver != "1.1.1" or expected_k02_snippet not in tools_html:
        fail(f"tools.html K-02 version slot out of sync with metrics.json k02_version='{k02_ver}' (expected 1.1.1)")
    if k13_ver != "1.6.1" or expected_tools_snippet not in tools_html:
        fail(f"tools.html K-13 version slot out of sync with metrics.json k13_version='{k13_ver}' (expected 1.6.1)")
    if k16_ver != "1.1.0" or expected_k16_snippet not in tools_html:
        fail(f"tools.html K-16 version slot out of sync with metrics.json k16_version='{k16_ver}' (expected 1.1.0)")
    if cubical_ver != "0.2.0" or expected_cubical_snippet not in tools_html:
        fail(
            f"tools.html CubicalDEC version slot out of sync with metrics.json "
            f"cubical_dec_version='{cubical_ver}' (expected 0.2.0)"
        )
    if toric_ver != "0.1.0" or expected_toric_snippet not in tools_html:
        fail(
            f"tools.html ToricLoopCert version slot out of sync with metrics.json "
            f"toric_loop_cert_version='{toric_ver}' (expected 0.1.0)"
        )
    if "Hodge4D" not in tools_html:
        fail("tools.html missing CubicalDEC v0.2.0 Hodge4D.lean highlight")
    for stale in (
        "RAF-CRNT-Audit <code>v1.2.0</code>",
        "RAF-CRNT-Audit <code>v1.3.0</code>",
        "RAF-CRNT-Audit <code>v1.4.0</code>",
        "CubicalDEC <code>v0.1.0</code>",
        "IonicLoop-XRay <code>v1.0.0</code>",
    ):
        if stale in tools_html:
            fail(f"tools.html still contains stale version string '{stale}'")
    for req_demo in REQUIRED_DEMO_FILES:
        if f'href="demos/{req_demo}"' not in demos_html:
            fail(f"demos.html missing direct link to demos/{req_demo}")
    for req_demo_page in REQUIRED_DEMO_PAGES:
        if f'href="{req_demo_page}"' not in demos_html:
            fail(f"demos.html missing primary link to native demo page '{req_demo_page}'")

    # Verify all 5 native demo-k*.html pages match demos.json manifest (breadcrumb + raw SHA-256 link + body)
    demos_manifest_path = web_root / "data" / "demos.json"
    if demos_manifest_path.is_file():
        checks += 1
        demos_mf = json.loads(demos_manifest_path.read_text(encoding="utf-8"))
        for d_entry in demos_mf.get("demos", []):
            d_id = str(d_entry.get("id", ""))
            page_name = f"demo-{d_id}.html"
            page_path = web_root / page_name
            if not page_path.is_file():
                fail(f"Missing native demo page '{page_name}'")
                continue
            page_txt = page_path.read_text(encoding="utf-8")
            html_art = next((f for f in d_entry.get("files", []) if str(f.get("filename", "")).endswith(".html")), None)
            if 'href="demos.html"' not in page_txt or "demo-report-body" not in page_txt:
                fail(f"{page_name}: missing demos.html breadcrumb or demo-report-body container")
            if html_art is not None:
                raw_href = str(html_art.get("href", ""))
                short_sha = str(html_art.get("sha256", ""))[:12]
                if f'href="{raw_href}"' not in page_txt or short_sha not in page_txt:
                    fail(f"{page_name}: missing raw SHA-256 artifact link '{raw_href}' or digest '{short_sha}'")

    if is_monorepo:
        checks += 1
        builder_script = audit_root / "scripts" / "build_demo_pages.py"
        if not builder_script.is_file():
            fail("Monorepo missing scripts/build_demo_pages.py")
        else:
            b_proc = subprocess.run(
                [sys.executable, "-B", "-W", "error", str(builder_script), "--check"],
                capture_output=True,
                text=True,
                check=False,
            )
            if b_proc.returncode != 0:
                detail = (b_proc.stderr or b_proc.stdout).strip()
                fail(f"build_demo_pages.py --check failed (rc={b_proc.returncode}): {detail}")

    if is_monorepo:
        checks += 1
        pub_readme = (audit_root / "README.md").read_text(encoding="utf-8")
        if f"K-13 v{k13_ver}" not in pub_readme:
            fail(f"monorepo README.md missing 'K-13 v{k13_ver}' matching metrics.json")
        if f"K-02 v{k02_ver}" not in pub_readme:
            fail(f"monorepo README.md missing 'K-02 v{k02_ver}' matching metrics.json")
        if f"K-16 v{k16_ver}" not in pub_readme:
            fail(f"monorepo README.md missing 'K-16 v{k16_ver}' matching metrics.json")
        if f"CubicalDEC v{cubical_ver}" not in pub_readme:
            fail(f"monorepo README.md missing 'CubicalDEC v{cubical_ver}' matching metrics.json")
        if f"ToricLoopCert v{toric_ver}" not in pub_readme:
            fail(f"monorepo README.md missing 'ToricLoopCert v{toric_ver}' matching metrics.json")
        counts_map = metrics_data.get("counts", {})
        if isinstance(counts_map, dict):
            tot_cz = _format_cz(int(counts_map.get("theorems_total", 0)))
            mod_tot = str(int(counts_map.get("modules_total", 0)))
            if tot_cz not in pub_readme or mod_tot not in pub_readme:
                fail(f"monorepo README.md missing theorem/module total '{tot_cz}' / '{mod_tot}' matching metrics.json")

    # (c) Principles (8), B-43 sleep/learning + disclaimer, 4-pillar Zone 1-2 theory, #physical-transfer, 3361/105
    checks += 1
    counts = metrics_data.get("counts", {})
    p_count = counts.get("principles_count") if isinstance(counts, dict) else None
    tot_thms = counts.get("theorems_total") if isinstance(counts, dict) else None
    tot_mods = counts.get("modules_total") if isinstance(counts, dict) else None
    m3_thms = counts.get("theorems_m3_libs") if isinstance(counts, dict) else None
    res_thms = counts.get("theorems_research") if isinstance(counts, dict) else None
    principles_html = (web_root / "principles.html").read_text(encoding="utf-8")
    index_html = (web_root / "index.html").read_text(encoding="utf-8")
    support_html = (web_root / "support.html").read_text(encoding="utf-8")
    if p_count != 8:
        fail(f"metrics.json counts.principles_count expected 8, got {p_count}")
    if tot_thms != 3437 or tot_mods != 107 or m3_thms != 405 or res_thms != 3032:
        fail(
            f"metrics.json expected 3437 (405+3032) theorems / 107 modules (45fabb7), "
            f"got {tot_thms} ({m3_thms}+{res_thms}) / {tot_mods}"
        )
    if 'id="principle-8"' not in principles_html or "Principle 8" not in principles_html or "Princip 8" not in principles_html:
        fail("principles.html missing Principle 8 / Princip 8 section (id='principle-8')")
    if "I_eff" not in principles_html or "H_eff" not in principles_html or "Q_waste" not in principles_html:
        fail("principles.html missing universal intelligence metric I_eff (H_eff / Q_waste)")
    if (
        'id="human-learning-sleep"' not in principles_html
        or "NOT MEDICAL ADVICE" not in principles_html
        or "NEN\u00cd L\u00c9KA\u0158SK\u00c1 RADA" not in principles_html
        or "30.45\u00d7" not in principles_html
        or "+10.08 pp" not in principles_html
    ):
        fail("principles.html missing #human-learning-sleep CK-22 block or mandatory NOT MEDICAL ADVICE / NENÍ LÉKAŘSKÁ RADA disclaimer")
    if (
        'id="public-framework"' not in research_html
        or 'id="theory-pillars"' not in research_html
        or not all(f"<strong>{ax} " in research_html for ax in ("A1", "A2", "A3", "A4", "A5"))
        or "[PROVEN IN MODEL]" not in research_html
        or "[VERIFIED ON PUBLIC DATA]" not in research_html
        or "[WORKING HYPOTHESIS]" not in research_html
        or "[FALSIFIED BOUNDARY]" not in research_html
        or "gradual release" not in research_html.lower()
        or "postupné uvolňování" not in research_html.lower()
        or "publicly verifiable today" not in research_html.lower()
        or "veřejně ověřitelné už dnes" not in research_html.lower()
    ):
        fail("research.html missing 4-zone public framework, 4-pillar Zone 1-2 theory map, or epistemic labels")
    if (
        "Hodge4D" not in research_html
        or f'CubicalDEC v<span data-metric="cubical_dec_version">{cubical_ver}</span>' not in research_html
        or f'ToricLoopCert v<span data-metric="toric_loop_cert_version">{toric_ver}</span>' not in research_html
    ):
        fail("research.html missing CubicalDEC v0.2.0 / Hodge4D or ToricLoopCert v0.1.0 highlight")
    if 'id="entry-paths"' not in index_html or 'class="card path-card' not in index_html:
        fail("index.html missing 3 adaptive entry paths section (id='entry-paths')")
    if index_html.count("path-card") < 3:
        fail("index.html expected 3 adaptive entry path cards")
    if "#11 \u00b7 TAILORED COMMUNICATION" not in index_html:
        fail("index.html missing Rulebook #11")
    for req_slot in ("micro_donation", "github_sponsors", "major_sponsor_contact", "github_org"):
        if f'data-link-slot="{req_slot}"' not in support_html:
            fail(f"support.html missing required Live Switch slot data-link-slot='{req_slot}'")
    if support_html.count("tier-card") < 3:
        fail("support.html expected 3 instant support tier cards")
    if support_html.count("data-donations-pending") != 1:
        fail(f"support.html expected exactly 1 data-donations-pending block, found {support_html.count('data-donations-pending')}")
    if (
        'id="cognitive-load"' not in support_html
        or 'id="physical-transfer"' not in support_html
        or "passive voluntary donations" not in support_html
        or "pasivních dobrovolných darů" not in support_html
    ):
        fail("support.html missing #cognitive-load, #physical-transfer, or passive voluntary donations statement")

    if is_monorepo:
        checks += 1
        p_md = (audit_root / "principy-stabilnich-systemu.md").read_text(encoding="utf-8")
        v_md = (audit_root / "vize-teze-uvod.md").read_text(encoding="utf-8")
        org_md = (audit_root / "templates" / "org-dot-github" / "profile" / "README.md").read_text(encoding="utf-8")
        tot_en = _format_en(int(tot_thms or 0))
        tot_cz = _format_cz(int(tot_thms or 0))
        if "## Princip 8" not in p_md or ("8 obecných principů" not in p_md and "osmi obecným principům" not in p_md):
            fail("principy-stabilnich-systemu.md missing '## Princip 8' or 8-principle count")
        if "I_{\\text{eff}}" not in p_md or "Q_{\\text{waste}}" not in p_md:
            fail("principy-stabilnich-systemu.md missing universal intelligence metric I_eff")
        if tot_cz not in p_md or str(tot_mods) not in p_md:
            fail(f"principy-stabilnich-systemu.md out of sync with {tot_cz} / {tot_mods}")
        if (
            "8 principy" not in v_md
            or "11. **Komunikace na m\u00edru" not in v_md
            or tot_cz not in v_md
            or str(tot_mods) not in v_md
            or "pasivních dobrovolných darů" not in v_md
            or "Přenos do fyzického světa" not in v_md
            or "405` veřejně" not in v_md
            or "interním jádru" not in v_md
        ):
            fail(
                f"vize-teze-uvod.md out of sync with {tot_cz} / {tot_mods} / 405 vs. internal split / physical-transfer / passive support"
            )
        if (
            tot_en not in org_md
            or tot_cz not in org_md
            or str(tot_mods) not in org_md
            or "405" not in org_md
            or "52/52" not in org_md
            or "demos.html" not in org_md
            or "progress.html" not in org_md
            or "progress.html#verified-findings" not in org_md
            or f"CubicalDEC `v{cubical_ver}`" not in org_md
            or f"ToricLoopCert `v{toric_ver}`" not in org_md
            or "Hodge4D.lean" not in org_md
            or "24/24 live NCBI PubMed citations verified" not in org_md
            or "passive voluntary donations" not in org_md
            or "4-Zone Gradual Release" not in org_md
        ):
            fail(
                f"org-dot-github/profile/README.md out of sync with {tot_en} / {tot_mods} / 405 / 52/52 / demos.html / research-progress / ToricLoopCert / CubicalDEC v0.2.0"
            )

    return {"content_checks": checks, "content_drift": drift}


def check_anti_stale(
    web_root: Path,
    audit_root: Path,
    is_monorepo: bool,
    errors: List[str],
    text_cache: Dict[Path, str] | None = None,
) -> Dict[str, int]:
    """Block deprecated voluntary-donation providers and stale pre-launch copy in live & monorepo modes."""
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
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    return ok_count


def main() -> int:
    web_root = Path(__file__).resolve().parent.parent
    is_monorepo = (web_root.parent / ("strategie-a-" + "plan.md")).is_file()
    audit_root = web_root.parent if is_monorepo else web_root

    errors: List[str] = []
    text_cache: Dict[Path, str] = {}

    metrics_data, metric_values = check_metrics_json(web_root, errors)
    links_mode, allowed_live_email = check_links_json(web_root, errors)
    progress_stats = check_progress_json(web_root, metrics_data, errors)
    findings_stats = check_findings_json(web_root, metrics_data, errors)
    demo_stats = check_demos_gallery(web_root, audit_root, is_monorepo, errors)
    html_stats = check_html_and_assets(web_root, metric_values, errors)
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
        audio_err = bool(missing_audio) or any(
            re.search(r"audio[/\\]", err) is not None for err in errors
        )
        audio_firewall_status = "FAIL" if audio_err else "PASS"
    else:
        if (web_root / "audio").exists():
            errors.append("AUDIO_FIREWALL: unpublished monorepo audio/ scripts must not exist in standalone web")
            audio_firewall_status = "FAIL"
        else:
            audio_firewall_status = "PASS"
    http_ok = check_local_http(web_root, errors)

    summary = (
        f"CHECK_SITE PASS={len(errors) == 0} | "
        f"MODE={'monorepo' if is_monorepo else 'standalone'} | "
        f"LINKS_MODE={links_mode} | "
        f"PAGES={len(REQUIRED_HTML_PAGES)} | "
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
