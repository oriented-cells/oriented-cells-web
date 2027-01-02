"""HTML/DOM single-language, asset, terminology/jargon, and Web Speech reader gates."""

from __future__ import annotations

import json
import os
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import Dict, List, Set, Tuple

from _check_firewalls import (
    CZ_HTML_PAGES,
    DEFAULT_SITE_URL,
    EN_HTML_PAGES,
    REQUIRED_HTML_PAGES,
    _read_text_cached,
)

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
        self.has_reader_noscript = False
        self.reader_page_id = ""
        self.reader_lang = ""

        self._metric_stack: List[Tuple[int, str, List[str]]] = []
        self._metric_card_val_stack: List[Tuple[int, List[str]]] = []
        self._depth = 0
        self._in_hero_depth = 0
        self._in_hero_actions_depth = 0
        self._in_reader_root_depth = 0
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
            if self._in_reader_root_depth == 0:
                self._in_reader_root_depth = self._depth

        if self._in_reader_root_depth > 0 and tl == "noscript":
            self.has_reader_noscript = True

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
        if self._in_reader_root_depth == self._depth:
            self._in_reader_root_depth = 0
        while self._metric_stack and self._metric_stack[-1][0] == self._depth:
            _, key, buf = self._metric_stack.pop()
            text = " ".join("".join(buf).split())
            self.metric_slots.append((key, text))
        while self._metric_card_val_stack and self._metric_card_val_stack[-1][0] == self._depth:
            _, buf = self._metric_card_val_stack.pop()
            self.metric_values_text.append(" ".join("".join(buf).split()))
        self._depth = max(0, self._depth - 1)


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
                expected_m3 = metric_values.get("theorems_m3_libs", "488")
                expected_live_repos = metric_values.get("live_github_repos", "9")
                if inspector.metric_values_text[0] != expected_m3:
                    errors.append(f"{page}: primary metric card #1 must be '{expected_m3}', got '{inspector.metric_values_text[0]}'")
                if inspector.metric_values_text[2] != expected_live_repos:
                    errors.append(f"{page}: tools metric card #3 must be '{expected_live_repos}', got '{inspector.metric_values_text[2]}'")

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

    # Verify every internal link and anchor target relative to each page's directory (AF48-10 symlink-safe)
    from pathlib import Path  # noqa: PLC0415

    web_root_resolved = web_root.resolve()
    target_is_file_cache: Dict[Path, bool] = {}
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
            resolved_path = (page_dir / target_file).resolve()
            exists_ok = target_is_file_cache.get(resolved_path)
            if exists_ok is None:
                exists_ok = resolved_path.is_file()
                target_is_file_cache[resolved_path] = exists_ok
            if not exists_ok:
                errors.append(f"{page}: broken relative {ref_attr}='{raw_target}'")
                continue
            try:
                rel_target = resolved_path.relative_to(web_root_resolved).as_posix()
            except ValueError:
                errors.append(f"{page}: relative {ref_attr}='{raw_target}' escapes web root")
                continue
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

    internal_nums = r"(?:5[,\s]?008|4[,\s]?(?:908|822|760|696|613|539|429|372|371|271|201|185|123|064|063)|3[,\s]?(?:980|943|833|776|713|635|576|957|552|662|257|500|095|497|092|437|032)|1[,\s]?(?:994|948|895|853|817|773|736|730|720|709|705|697|642|601|570|508|469|465|414|363|360|374|330)|647|603|581|561|541|502|486|470|438|422|406|390|374|358|342)"
    false_friend_en_a = re.compile(
        rf"\b{internal_nums}\b[^.\n]{{0,35}}\bpublic\s+(?:`?PURE`?\s+)?(?:Lean\s*4\s+)?theorems\b",
        re.IGNORECASE,
    )
    false_friend_en_b = re.compile(
        rf"\bpublic\s+(?:`?PURE`?\s+)?(?:Lean\s*4\s+)?theorems\b[^.\n]{{0,35}}\b(?:{internal_nums}|161\s+modules|156\s+modules|152\s+modules|150\s+modules|147\s+modules|144\s+modules|142\s+modules|139\s+modules|137\s+modules|129\s+modules|126\s+modules|124\s+modules|117\s+modules|113\s+modules|110\s+modules|109\s+modules|107\s+modules)\b",
        re.IGNORECASE,
    )
    false_friend_cz_a = re.compile(
        rf"\b{internal_nums}\b[^.\n]{{0,35}}\bve\u0159ejn\u00fdch\s+(?:`?PURE`?\s+)?(?:Lean\s*4\s+)?v\u011bt\b",
        re.IGNORECASE,
    )
    false_friend_cz_b = re.compile(
        rf"\bve\u0159ejn\u00fdch\s+(?:`?PURE`?\s+)?(?:Lean\s*4\s+)?v\u011bt\b[^.\n]{{0,35}}\b(?:{internal_nums}|161\s+modul|156\s+modul|152\s+modul|150\s+modul|147\s+modul|144\s+modul|142\s+modul|139\s+modul|137\s+modul|129\s+modul|126\s+modul|124\s+modul|117\s+modul|113\s+modul|110\s+modul|109\s+modul|107\s+modul)\b",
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
            "document.readyState",
            "Messenger",
            "Instagram",
            "2500",
            "onstart",
            "utterStarted",
            "pausedBeforeStart",
            "Copy link",
            "Zkopírovat odkaz",
            "Link copied!",
            "Odkaz zkopírován!",
            "navigator.clipboard",
            "data-reader-browser-notice",
            "data-reader-copy-link",
            "data-reader-settings-toggle",
            "data-reader-close",
            "reader-docked",
            "Chrome, Safari, Edge",
        ):
            if tok not in js_txt:
                fail(f"assets/reader.js missing required token '{tok}'")

    # 2. CSS support tokens
    css_path = web_root / "assets" / "style.css"
    if css_path.is_file():
        css_txt = css_path.read_text(encoding="utf-8")
        for marker in (
            ".reader-sentinel",
            ".reader-bar-wrap",
            ".reader-docked",
            ".reader-panel",
            ".reader-speaking",
            ".reader-browser-notice",
            ".reader-noscript",
            ".sr-only",
            ".dg-figure",
            ".dg-svg",
        ):
            if marker not in css_txt:
                fail(f"assets/style.css missing reader/diagram rule '{marker}'")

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
            if not insp.has_reader_noscript:
                fail(f"{page}: missing <noscript> audio reader notice inside [data-reader-root]")

    insp_404 = inspectors.get("404.html")
    if insp_404 is not None and insp_404.has_reader_root:
        fail("404.html must not mount [data-reader-root]")

    return len(errors) == before_count
