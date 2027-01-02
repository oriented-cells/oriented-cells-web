"""Shared constants, text cache, deploy config, markdown link, anti-stale, and firewall checks."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Dict, List, Tuple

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
    "paper-thermodynamic-engineering.html",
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
    "thermodynamic-engineering-2027.md",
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
        "/data/diagrams.json",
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
        ("z3_opt_rc", "Optical" + "RippleCarryV4"),
        ("z3_opt_cmp", "Optical" + "ComparatorV4"),
        ("z3_homeo_eff", "Homeostatic" + "Efference3D"),
        ("z3_disc_flux", "DiscreteFlux" + "AndCausalCone3D"),
        ("z3_auto_tw", "AutocatalyticThermo" + "Wire3D"),
        ("z3_tbal", "Thermo" + "Balance-FDI"),
        ("z3_k18_c99", "oc_" + "k18_"),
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
        ("z3_net", "hw_" + "net"),
        ("z3_net_cortex", "_hw_" + "net_" + "cortex"),
        ("z3_boundary_guard", "_hw_" + "boundary_guard"),
        ("z3_freshness", "_hw_" + "freshness"),
        ("z3_q1_edge", "UniversalQ1" + "Edge"),
        ("z3_prof", "hw_" + "xray"),
        ("z3_prof_hid", "_hw_" + "xray_hidden"),
        ("z3_bl_51", "b-" + "51"),
        ("z3_bl_48", "b-" + "48"),
        ("z3_bl_50", "b-" + "50"),
        ("z3_bl_57", "b-" + "57"),
        ("z3_bl_58", "b-" + "58"),
        ("z3_bl_59", "b-" + "59"),
        ("z3_bl_60", "b-" + "60"),
        ("z3_bl_61", "b-" + "61"),
        ("z3_bl_62", "b-" + "62"),
        ("z3_bl_63", "b-" + "63"),
        ("z3_bl_64", "b-" + "64"),
        ("z3_bl_65", "b-" + "65"),
        ("z3_bl_66", "b-" + "66"),
        ("z3_cavity_fw", "Cavity" + "Flywheel"),
        ("z3_salt3", "salt_" + "3"),
        ("z3_kern_f4", "fused" + "4"),
        ("z3_kern_o67", "opt-" + "67"),
        ("z3_clanek1", "clanek-" + "1-"),
        ("z3_clanek2", "clanek-" + "2-"),
    ]


def _build_forbidden_zone3_regexes() -> List[Tuple[str, re.Pattern[str]]]:
    """Regex guards for internal wave task IDs and Zone-3/4 discovery IDs constructed from fragments."""
    return [
        ("z3_task_id", re.compile(r"\b" + "z" + r"(?:17[2-9]|18[0-9]|19[0-9]|20[0-9]|21[0-9]|22[0-9]|23[0-9]|24[0-9]|25[0-9]|26[0-9]|27[0-9]|28[0-9]|29[0-9]|30[0-9]|31[0-9]|32[0-9])\b", re.IGNORECASE)),
        ("z3_obj_priv", re.compile(r"\b" + "obj-" + r"(?:0[89]|1[124]|23)\b", re.IGNORECASE)),
        ("z3_k17_18", re.compile(r"\b" + "k" + r"-1[78]\b", re.IGNORECASE)),
        ("z3_gcycle_raw", re.compile(r"\b" + "grid" + r"cycle(?!cert)\b", re.IGNORECASE)),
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


def _format_en(n: int) -> str:
    return f"{n:,}"


def _format_cz(n: int) -> str:
    return f"{n:,}".replace(",", " ")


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
                stale_errors += 1
                errors.append(f"ANTI_STALE [{label}] missing target file: {path.relative_to(audit_root)}")
                continue
            checked += 1
            text_low = _read_text_cached(path, text_cache).lower()
            if needle_low in text_low:
                stale_errors += 1
                errors.append(f"ANTI_STALE [{label}] ({reason}) in {path.relative_to(audit_root)}")

    return {"stale_checked": checked, "stale_errors": stale_errors}
