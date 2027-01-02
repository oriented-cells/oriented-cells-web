"""JSON schema, metrics, links, papers, progress, findings, and demos SHA-256 gates."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Tuple

from _check_firewalls import (
    DEDICATED_PROJECT_EMAILS,
    DEFAULT_SITE_URL,
    PERSONAL_WEBMAIL_DOMAINS,
    REQUIRED_DEMO_FILES,
    REQUIRED_PAPER_FILES,
    _format_cz,
    _format_en,
)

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
        "k12_version",
        "k13_version",
        "k16_version",
        "exact_rank_cert_version",
        "cubical_dec_version",
        "toric_loop_cert_version",
        "grid_cycle_cert_version",
        "thermo_balance_cert_version",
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
        + c["m3_grid_cycle_cert"]
        + c["m3_thermo_balance_cert"]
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
    live_mit_lean = c.get("live_mit_lean_repos", 0)
    if c.get("live_github_repos") != live_mit_lean + c.get("live_mit_python_repos", 0):
        errors.append("metrics.json arithmetic mismatch: live_github_repos != live_mit_lean_repos + live_mit_python_repos")
    if live_mit_lean > c.get("lean_m3_packages", 0):
        errors.append("metrics.json arithmetic mismatch: live_mit_lean_repos > lean_m3_packages")
    if c.get("papers_count") != 5:
        errors.append(f"metrics.json expects papers_count == 5, got {c.get('papers_count')}")

    expected_values = {
        "sync_commit": data["sync_commit"],
        "sync_date": data["sync_date"],
        "k02_version": data["k02_version"],
        "k12_version": data["k12_version"],
        "k13_version": data["k13_version"],
        "k16_version": data["k16_version"],
        "exact_rank_cert_version": data["exact_rank_cert_version"],
        "cubical_dec_version": data["cubical_dec_version"],
        "toric_loop_cert_version": data["toric_loop_cert_version"],
        "grid_cycle_cert_version": data["grid_cycle_cert_version"],
        "thermo_balance_cert_version": data["thermo_balance_cert_version"],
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
        "m3_grid_cycle_cert": str(c["m3_grid_cycle_cert"]),
        "m3_thermo_balance_cert": str(c["m3_thermo_balance_cert"]),
        "m3_tamper_rejected": str(c["m3_tamper_rejected"]),
        "python_a3_packages": str(c["python_a3_packages"]),
        "lean_m3_packages": str(c["lean_m3_packages"]),
        "live_mit_lean_repos": str(c["live_mit_lean_repos"]),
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
    import urllib.parse  # noqa: PLC0415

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


def check_papers_gate(
    web_root: Path,
    audit_root: Path,
    is_monorepo: bool,
    metrics_data: Dict[str, object],
    errors: List[str],
) -> Tuple[bool, int]:
    """Validate data/papers.json, 6 downloadable files in papers/ (SHA-256), 5+5 HTML pages, and 0 Zone-3 manuscript export."""
    import hashlib  # noqa: PLC0415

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
    if not isinstance(papers, list) or len(papers) != 5 or pdata.get("papers_count") != 5:
        errors.append(f"PAPERS_GATE: expected 5 papers in data/papers.json, got {len(papers) if isinstance(papers, list) else type(papers).__name__}")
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
                import datetime  # noqa: PLC0415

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
    if not isinstance(items, list) or len(items) != 15 or fdata.get("findings_count") != 15:
        errors.append("data/findings.json expected 15 findings")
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
    import hashlib  # noqa: PLC0415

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
