"""Declarative web diagrams gate (standalone + monorepo portable).

Verifies ``data/diagrams.json`` schema, 100% EN==CZ structural parity, text-length
overflow ceilings, terminology boundaries, CSP & zero-hex SVG invariants, absence of
unmigrated manual SVG diagrams, and monorepo compiler byte-exact determinism.
"""

from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

from _check_firewalls import CZ_HTML_PAGES, EN_HTML_PAGES, _read_text_cached

REQUIRED_DIAGRAM_IDS = (
    "index-axioms-to-tools",
    "principles-tetrad",
    "principles-open-vs-closed",
    "principles-communication",
    "tools-proof-pipeline",
    "research-blindspots-to-lines",
    "research-traffic-hysteresis-24m",
    "progress-verification-ladder",
    "paper-te-dual-modes-memory",
    "paper-te-smart-senses-gate",
)
REQUIRED_LAYOUTS = ("flow", "cycle", "layers", "compare")
ALLOWED_TONES = {"accent", "teal", "proven", "hyp", "limit", "ip", "muted", "surface"}

HEX_COLOR_RE = re.compile(r"#[0-9a-fA-F]{3,8}\b")
UID_RE = re.compile(r"^[a-z0-9-]+$")
SVG_XSS_RE = re.compile(
    r"<script\b|<foreignObject\b|<iframe\b|<embed\b|<object\b|<style\b|<use\b|<feImage\b|<set\b|<animate\b|\bon[a-z]+\s*=|\bstyle\s*=|(?:java|vb)script:|\bdata\s*:",
    re.IGNORECASE,
)
SVG_COMPACT_XSS_RE = re.compile(
    r"<use|<feImage|<set|<animate|(?:java|vb)script:|data:|style=",
    re.IGNORECASE,
)
SVG_CTRL_WS_RE = re.compile(r"[\x00-\x20]+")
BEZ_FLOAT_RE = re.compile(r"bez-?float", re.IGNORECASE)
INDEX_FORBIDDEN_RE = re.compile(r"\b(?:attractor|atraktor|A3|M3|K-(?:0[1-9]|1[0-7])|MT-22(?:/23)?)\b|\[F11\]", re.IGNORECASE)
FIGURE_RE = re.compile(
    r'<figure\b[^>]*data-diagram-id="([^"]+)"[^>]*>.*?</figure>',
    re.DOTALL | re.IGNORECASE,
)
NARROW_CHARS = set("ilIjtfr1.,:;|!()[]'\" ")
WIDE_CHARS = set("MWGQODÆŒΔΩ→←↑↓≥≤≠—–×")


def _estimate_px(text: str, font_size: float, mono: bool = False, bold: bool = False) -> float:
    if not text:
        return 0.0
    if mono:
        return len(text) * font_size * (0.65 if bold else 0.63)
    total = sum(
        0.40 if ch in NARROW_CHARS else (0.88 if ch in WIDE_CHARS else (0.72 if ch.isupper() else 0.59))
        for ch in text
    )
    return total * font_size * (1.09 if bold else 1.04)


def _check_word_fit(
    val: object,
    max_px: int,
    font_size: float,
    label: str,
    fail,
    mono: bool = False,
    bold: bool = False,
) -> None:
    if not isinstance(val, str):
        return
    for word in val.split():
        w_px = _estimate_px(word, font_size, mono=mono, bold=bold)
        if w_px > max_px:
            fail(f"{label}: unbreakable word '{word[:32]}' est {w_px:.1f}px > {max_px}px box ceiling")


def _check_len(val: object, limit: int, label: str, fail) -> None:
    if not isinstance(val, str) or not val.strip():
        fail(f"{label}: expected non-empty string")
        return
    if len(val.strip()) > limit:
        fail(f"{label}: length {len(val.strip())} > {limit} overflow ceiling ('{val.strip()[:48]}...')")


def _check_card_bounds(card: object, label: str, fail, inner_w: int = 176) -> None:
    if not isinstance(card, dict):
        fail(f"{label}: expected object")
        return
    if str(card.get("tone", "")) not in ALLOWED_TONES:
        fail(f"{label}: invalid tone '{card.get('tone')}'")
    _check_len(card.get("eyebrow"), 34, f"{label}.eyebrow", fail)
    _check_len(card.get("heading"), 36, f"{label}.heading", fail)
    _check_len(card.get("footer"), 42, f"{label}.footer", fail)
    _check_word_fit(card.get("eyebrow"), inner_w, 11.0, f"{label}.eyebrow", fail, mono=True, bold=True)
    _check_word_fit(card.get("heading"), inner_w, 13.5, f"{label}.heading", fail, bold=True)
    _check_word_fit(card.get("footer"), inner_w, 10.5, f"{label}.footer", fail, mono=True, bold=True)
    lines = card.get("lines")
    if not isinstance(lines, list) or not (1 <= len(lines) <= 4):
        fail(f"{label}.lines: expected 1..4 strings")
    else:
        for i, ln in enumerate(lines):
            _check_len(ln, 44, f"{label}.lines[{i}]", fail)
            _check_word_fit(ln, inner_w, 12.0, f"{label}.lines[{i}]", fail)


def _check_layout_parity(did: str, layout: str, en: Dict[str, object], cz: Dict[str, object], fail) -> None:
    if set(en.keys()) != set(cz.keys()):
        fail(f"{did}: EN/CZ keys mismatch ({sorted(en.keys())} vs {sorted(cz.keys())})")
        return
    for lc, blk in (("en", en), ("cz", cz)):
        _check_len(blk.get("title"), 90, f"{did}.{lc}.title", fail)
        _check_len(blk.get("desc"), 340, f"{did}.{lc}.desc", fail)
        _check_len(blk.get("caption"), 260, f"{did}.{lc}.caption", fail)

    if layout in {"flow", "cycle"}:
        en_s, cz_s = en.get("steps"), cz.get("steps")
        if not (isinstance(en_s, list) and isinstance(cz_s, list) and len(en_s) == len(cz_s) and 3 <= len(en_s) <= 4):
            fail(f"{did}: EN/CZ steps count mismatch or out of 3..4 bounds")
        else:
            step_inner_w = (900 - 26 - (len(en_s) - 1) * 22) // len(en_s) - 24
            for i, (se, sc) in enumerate(zip(en_s, cz_s)):
                _check_card_bounds(se, f"{did}.en.steps[{i}]", fail, inner_w=step_inner_w)
                _check_card_bounds(sc, f"{did}.cz.steps[{i}]", fail, inner_w=step_inner_w)
                if isinstance(se, dict) and isinstance(sc, dict):
                    if se.get("tone") != sc.get("tone") or len(se.get("lines", [])) != len(sc.get("lines", [])):
                        fail(f"{did}.steps[{i}]: EN/CZ tone or line-count mismatch")
        if layout == "cycle":
            for lc, blk in (("en", en), ("cz", cz)):
                fb = blk.get("feedback")
                if not isinstance(fb, dict):
                    fail(f"{did}.{lc}: cycle layout missing feedback")
                else:
                    _check_len(fb.get("title"), 74, f"{did}.{lc}.feedback.title", fail)
                    _check_len(fb.get("sub"), 118, f"{did}.{lc}.feedback.sub", fail)
                    _check_word_fit(fb.get("title"), 644, 12.0, f"{did}.{lc}.feedback.title", fail, bold=True)
                    _check_word_fit(fb.get("sub"), 644, 10.5, f"{did}.{lc}.feedback.sub", fail, mono=True)
        elif "banner" in en:
            for lc, blk in (("en", en), ("cz", cz)):
                bn = blk.get("banner")
                if isinstance(bn, dict):
                    _check_len(bn.get("title"), 74, f"{did}.{lc}.banner.title", fail)
                    _check_len(bn.get("sub"), 128, f"{did}.{lc}.banner.sub", fail)
                    _check_word_fit(bn.get("title"), 834, 12.0, f"{did}.{lc}.banner.title", fail, bold=True)
                    _check_word_fit(bn.get("sub"), 834, 11.0, f"{did}.{lc}.banner.sub", fail)

    elif layout == "layers":
        for side in ("left", "right"):
            _check_card_bounds(en.get(side), f"{did}.en.{side}", fail, inner_w=176)
            _check_card_bounds(cz.get(side), f"{did}.cz.{side}", fail, inner_w=176)
        ce, cc = en.get("center"), cz.get("center")
        if not (isinstance(ce, dict) and isinstance(cc, dict)):
            fail(f"{did}: layers missing center object")
        else:
            _check_len(ce.get("eyebrow"), 48, f"{did}.en.center.eyebrow", fail)
            _check_len(cc.get("eyebrow"), 48, f"{did}.cz.center.eyebrow", fail)
            le, lc_list = ce.get("layers"), cc.get("layers")
            if not (isinstance(le, list) and isinstance(lc_list, list) and len(le) == len(lc_list) and 2 <= len(le) <= 4):
                fail(f"{did}: EN/CZ nested layers count mismatch")
            else:
                for i, (re_i, rc_i) in enumerate(zip(le, lc_list)):
                    for tag, row in (("en", re_i), ("cz", rc_i)):
                        if not isinstance(row, dict) or str(row.get("tone", "")) not in ALLOWED_TONES:
                            fail(f"{did}.{tag}.center.layers[{i}]: invalid row or tone")
                            continue
                        _check_len(row.get("label"), 40, f"{did}.{tag}.layers[{i}].label", fail)
                        _check_len(row.get("detail"), 78, f"{did}.{tag}.layers[{i}].detail", fail)
                        _check_word_fit(row.get("label"), 376, 12.0, f"{did}.{tag}.layers[{i}].label", fail)
                        _check_word_fit(row.get("detail"), 376, 12.0, f"{did}.{tag}.layers[{i}].detail", fail)
        if "feedback" in en:
            for lc, blk in (("en", en), ("cz", cz)):
                fb = blk.get("feedback")
                if isinstance(fb, dict):
                    _check_len(fb.get("title"), 74, f"{did}.{lc}.feedback.title", fail)
                    _check_len(fb.get("sub"), 118, f"{did}.{lc}.feedback.sub", fail)
                    _check_word_fit(fb.get("title"), 644, 12.0, f"{did}.{lc}.feedback.title", fail, bold=True)
                    _check_word_fit(fb.get("sub"), 644, 10.5, f"{did}.{lc}.feedback.sub", fail, mono=True)

    elif layout == "compare":
        ce, cc = en.get("columns"), cz.get("columns")
        if not (isinstance(ce, list) and isinstance(cc, list) and len(ce) == 2 and len(cc) == 2):
            fail(f"{did}: compare layout requires exactly 2 EN and 2 CZ columns")
        else:
            for i, (col_e, col_c) in enumerate(zip(ce, cc)):
                for lc, col in (("en", col_e), ("cz", col_c)):
                    if not isinstance(col, dict) or str(col.get("tone", "")) not in ALLOWED_TONES:
                        fail(f"{did}.{lc}.columns[{i}]: invalid column or tone")
                        continue
                    _check_len(col.get("eyebrow"), 40, f"{did}.{lc}.columns[{i}].eyebrow", fail)
                    _check_len(col.get("heading"), 44, f"{did}.{lc}.columns[{i}].heading", fail)
                    _check_len(col.get("footer"), 48, f"{did}.{lc}.columns[{i}].footer", fail)
                    _check_word_fit(col.get("eyebrow"), 398, 11.0, f"{did}.{lc}.columns[{i}].eyebrow", fail, mono=True, bold=True)
                    _check_word_fit(col.get("heading"), 398, 14.0, f"{did}.{lc}.columns[{i}].heading", fail, bold=True)
                    _check_word_fit(col.get("footer"), 398, 10.5, f"{did}.{lc}.columns[{i}].footer", fail, mono=True, bold=True)
                    items = col.get("items")
                    if not isinstance(items, list) or not (2 <= len(items) <= 5):
                        fail(f"{did}.{lc}.columns[{i}].items: expected 2..5 items")
                    else:
                        for j, it in enumerate(items):
                            _check_len(it.get("label") if isinstance(it, dict) else "", 34, f"{did}.{lc}.col[{i}].item[{j}].label", fail)
                            _check_len(it.get("detail") if isinstance(it, dict) else "", 78, f"{did}.{lc}.col[{i}].item[{j}].detail", fail)
                            if isinstance(it, dict):
                                _check_word_fit(it.get("label"), 374, 12.0, f"{did}.{lc}.col[{i}].item[{j}].label", fail)
                                _check_word_fit(it.get("detail"), 374, 12.0, f"{did}.{lc}.col[{i}].item[{j}].detail", fail)
                if isinstance(col_e, dict) and isinstance(col_c, dict):
                    if col_e.get("tone") != col_c.get("tone") or len(col_e.get("items", [])) != len(col_c.get("items", [])):
                        fail(f"{did}.columns[{i}]: EN/CZ tone or items count mismatch")
        if "bridge" in en:
            for lc, blk in (("en", en), ("cz", cz)):
                br = blk.get("bridge")
                if isinstance(br, dict):
                    _check_len(br.get("title"), 74, f"{did}.{lc}.bridge.title", fail)
                    _check_len(br.get("sub"), 128, f"{did}.{lc}.bridge.sub", fail)
                    _check_word_fit(br.get("title"), 834, 12.0, f"{did}.{lc}.bridge.title", fail, bold=True)
                    _check_word_fit(br.get("sub"), 834, 11.0, f"{did}.{lc}.bridge.sub", fail)


def check_diagrams_gate(
    web_root: Path,
    audit_root: Path,
    is_monorepo: bool,
    metrics_data: Dict[str, object],
    errors: List[str],
    text_cache: Dict[Path, str] | None = None,
) -> Tuple[bool, int]:
    """Validate declarative data/diagrams.json, embedded SVGs, CSP/zero-hex, and monorepo determinism."""
    before_count = len(errors)

    def fail(msg: str) -> None:
        errors.append(f"DIAGRAMS_GATE: {msg}")

    manifest_path = web_root / "data" / "diagrams.json"
    if not manifest_path.is_file():
        fail("Missing data/diagrams.json")
        return False, 0

    try:
        data = json.loads(_read_text_cached(manifest_path, text_cache))
    except json.JSONDecodeError as exc:
        fail(f"Invalid JSON in data/diagrams.json: {exc}")
        return False, 0

    if data.get("schema_version") != "1.0" or data.get("disclosure_zone") != "ZONE_1_2_PUBLIC_ONLY":
        fail("data/diagrams.json invalid schema_version or disclosure_zone")
    if data.get("sync_commit") != metrics_data.get("sync_commit"):
        fail(f"data/diagrams.json sync_commit '{data.get('sync_commit')}' != metrics.json")
    if data.get("sync_date") != metrics_data.get("sync_date"):
        fail(f"data/diagrams.json sync_date '{data.get('sync_date')}' != metrics.json")
    if tuple(data.get("supported_layouts") or ()) != REQUIRED_LAYOUTS:
        fail(f"data/diagrams.json supported_layouts must equal {list(REQUIRED_LAYOUTS)}")

    diagrams = data.get("diagrams")
    if not isinstance(diagrams, list) or len(diagrams) < len(REQUIRED_DIAGRAM_IDS):
        fail(f"data/diagrams.json expected >= {len(REQUIRED_DIAGRAM_IDS)} diagrams")
        return False, 0

    seen_ids: Dict[str, str] = {}
    seen_layouts = set()
    for entry in diagrams:
        if not isinstance(entry, dict):
            fail("diagram entry must be JSON object")
            continue
        did = str(entry.get("id", "")).strip()
        page = str(entry.get("page", "")).strip()
        layout = str(entry.get("layout", "")).strip()
        if not did or did in seen_ids or UID_RE.fullmatch(did) is None:
            fail(f"missing, invalid, or duplicate diagram id '{did}'")
            continue
        seen_ids[did] = page
        if layout not in REQUIRED_LAYOUTS:
            fail(f"{did}: unsupported layout '{layout}'")
            continue
        seen_layouts.add(layout)
        if page not in EN_HTML_PAGES:
            fail(f"{did}: target page '{page}' not in public EN pages")

        en_blk, cz_blk = entry.get("en"), entry.get("cz")
        if not (isinstance(en_blk, dict) and isinstance(cz_blk, dict)):
            fail(f"{did}: missing 'en' or 'cz' object")
            continue
        _check_layout_parity(did, layout, en_blk, cz_blk, fail)

        cz_dump = json.dumps(cz_blk, ensure_ascii=False)
        if BEZ_FLOAT_RE.search(cz_dump):
            fail(f"{did}.cz: forbidden awkward 'bez-float' terminology")
        if page == "index.html":
            for lc, blk in (("en", en_blk), ("cz", cz_blk)):
                m_forb = INDEX_FORBIDDEN_RE.search(json.dumps(blk, ensure_ascii=False))
                if m_forb:
                    fail(f"{did}.{lc}: forbidden index.html jargon '{m_forb.group(0)}'")

        # Verify EN + CZ HTML pages embed CSP-clean semantic <figure> with 0 inline styles & 0 hex colors
        for lc, rel_page in (("en", page), ("cz", f"cz/{page}")):
            p_path = web_root / rel_page
            if not p_path.is_file():
                fail(f"missing target page '{rel_page}' for diagram '{did}'")
                continue
            html_txt = _read_text_cached(p_path, text_cache)
            marker = f'data-diagram-id="{did}"'
            if marker not in html_txt:
                fail(f"{rel_page}: missing compiled diagram '{did}'")
                continue
            for m_fig in FIGURE_RE.finditer(html_txt):
                if m_fig.group(1) != did:
                    continue
                fig = m_fig.group(0)
                for req_tok in (
                    'class="diagram-svg dg-svg"',
                    f'id="dg-{did}-{lc}-title"',
                    f'id="dg-{did}-{lc}-desc"',
                    '<figcaption class="diagram-caption">',
                ):
                    if req_tok not in fig:
                        fail(f"{rel_page}[{did}]: missing required element '{req_tok}'")
                if "style=" in fig.lower():
                    fail(f"{rel_page}[{did}]: forbidden inline style= inside diagram")
                decoded_fig = html.unescape(fig)
                compact_fig = SVG_CTRL_WS_RE.sub("", decoded_fig)
                if (
                    SVG_XSS_RE.search(fig)
                    or SVG_XSS_RE.search(decoded_fig)
                    or SVG_COMPACT_XSS_RE.search(fig)
                    or SVG_COMPACT_XSS_RE.search(decoded_fig)
                    or SVG_COMPACT_XSS_RE.search(compact_fig)
                ):
                    fail(
                        f"{rel_page}[{did}]: forbidden XSS pattern "
                        f"(<script/<foreignObject/<iframe/<embed/<object/<style/<use/<feImage/<set/<animate/on*/style=/java|vbscript:/data:) inside diagram"
                    )
                if HEX_COLOR_RE.search(fig):
                    fail(f"{rel_page}[{did}]: forbidden hardcoded hex color inside diagram SVG")

    missing_ids = [rid for rid in REQUIRED_DIAGRAM_IDS if rid not in seen_ids]
    if missing_ids:
        fail(f"missing required diagrams: {missing_ids}")
    missing_layouts = [ly for ly in REQUIRED_LAYOUTS if ly not in seen_layouts]
    if missing_layouts:
        fail(f"missing required layout coverage: {missing_layouts}")

    # Ensure zero unmigrated manual <svg class="diagram-svg" outside declarative <figure data-diagram-id=...>
    for rel_page in EN_HTML_PAGES + CZ_HTML_PAGES:
        p_path = web_root / rel_page
        if not p_path.is_file():
            continue
        stripped = FIGURE_RE.sub("", _read_text_cached(p_path, text_cache))
        if 'class="diagram-svg' in stripped:
            fail(f"{rel_page}: unmigrated manual <svg class='diagram-svg'> found outside declarative diagrams.json")

    # Monorepo deterministic compiler verification (fast in-process check, zero extra subprocess)
    if is_monorepo:
        scripts_dir = audit_root / "scripts"
        if not (scripts_dir / "build_diagrams.py").is_file():
            fail("Monorepo missing scripts/build_diagrams.py")
        else:
            if str(scripts_dir) not in sys.path:
                sys.path.insert(0, str(scripts_dir))
            import build_diagrams  # noqa: PLC0415

            ok_det, det_errs, _ = build_diagrams.verify_diagrams_idempotent(web_root)
            if not ok_det:
                for de in det_errs:
                    fail(f"build_diagrams --check: {de}")

    return len(errors) == before_count, len(seen_ids)
