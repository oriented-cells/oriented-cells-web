/* OrientedCells Static Site Controller
 * Pure vanilla JS, zero external dependencies, strict CSP compatible (no inline handlers).
 * Responsibilities:
 *   1. Theme switcher: Auto (OS prefers-color-scheme) / Light / Dark with localStorage (0 cookies).
 *   2. Bilingual EN (default) <-> CZ toggle with URL ?lang= and localStorage persistence.
 *   3. Safe hydration of [data-metric] elements from ./data/metrics.json (graceful local-file fallback).
 *   4. Single-file Live Switch from ./data/links.json ("staging" vs. "live" mode).
 */

(function () {
  "use strict";

  var STORAGE_KEY = "oriented_cells_lang";
  var THEME_STORAGE_KEY = "oriented_cells_theme";
  var SUPPORTED = { en: true, cz: true };
  var SUPPORTED_THEMES = { system: true, light: true, dark: true };
  var activeThemeMode = "system";

  function readSavedTheme() {
    try {
      var stored = (window.localStorage.getItem(THEME_STORAGE_KEY) || "").toLowerCase();
      if (SUPPORTED_THEMES[stored]) {
        return stored;
      }
    } catch (_err) {
      /* localStorage unavailable in strict privacy or local-file mode */
    }
    return "system";
  }

  function resolveEffectiveTheme(mode) {
    if (mode === "light" || mode === "dark") {
      return mode;
    }
    if (typeof window.matchMedia === "function") {
      try {
        return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
      } catch (_err) {
        return "light";
      }
    }
    return "light";
  }

  function applyTheme(mode, persist) {
    activeThemeMode = SUPPORTED_THEMES[mode] ? mode : "system";
    var root = document.documentElement;
    if (activeThemeMode === "light" || activeThemeMode === "dark") {
      root.setAttribute("data-theme", activeThemeMode);
    } else {
      root.removeAttribute("data-theme");
    }
    root.setAttribute("data-theme-mode", activeThemeMode);
    root.setAttribute("data-resolved-theme", resolveEffectiveTheme(activeThemeMode));

    var buttons = document.querySelectorAll("[data-set-theme]");
    for (var i = 0; i < buttons.length; i += 1) {
      var btn = buttons[i];
      var isCurrent = btn.getAttribute("data-set-theme") === activeThemeMode;
      btn.setAttribute("aria-pressed", isCurrent ? "true" : "false");
    }

    if (persist) {
      try {
        window.localStorage.setItem(THEME_STORAGE_KEY, activeThemeMode);
      } catch (_err) {
        /* ignore storage errors */
      }
    }
  }

  function bindThemeSwitch() {
    var buttons = document.querySelectorAll("[data-set-theme]");
    for (var i = 0; i < buttons.length; i += 1) {
      buttons[i].addEventListener("click", function (event) {
        var chosen = event.currentTarget.getAttribute("data-set-theme");
        applyTheme(chosen, true);
      });
    }

    if (typeof window.matchMedia === "function") {
      try {
        var media = window.matchMedia("(prefers-color-scheme: dark)");
        var onSystemThemeChange = function () {
          if (activeThemeMode === "system") {
            applyTheme("system", false);
          }
        };
        if (typeof media.addEventListener === "function") {
          media.addEventListener("change", onSystemThemeChange);
        } else if (typeof media.addListener === "function") {
          media.addListener(onSystemThemeChange);
        }
      } catch (_err) {
        /* ignore matchMedia listener issues */
      }
    }

    window.addEventListener("storage", function (event) {
      if (event.key === THEME_STORAGE_KEY) {
        applyTheme(readSavedTheme(), false);
      }
    });
  }

  function updateLocalizedControlLabels(active) {
    var ariaAttr = active === "cz" ? "data-aria-cz" : "data-aria-en";
    var titleAttr = active === "cz" ? "data-title-cz" : "data-title-en";

    var ariaNodes = document.querySelectorAll("[data-aria-en]");
    for (var i = 0; i < ariaNodes.length; i += 1) {
      var nextAria = ariaNodes[i].getAttribute(ariaAttr);
      if (nextAria) {
        ariaNodes[i].setAttribute("aria-label", nextAria);
      }
    }

    var titleNodes = document.querySelectorAll("[data-title-en]");
    for (var j = 0; j < titleNodes.length; j += 1) {
      if (titleNodes[j] === document.body) {
        continue;
      }
      var nextTitle = titleNodes[j].getAttribute(titleAttr);
      if (nextTitle) {
        titleNodes[j].setAttribute("title", nextTitle);
      }
    }
  }

  function readSavedLang() {
    try {
      var params = new URLSearchParams(window.location.search);
      var queryLang = (params.get("lang") || "").toLowerCase();
      if (queryLang === "cs") {
        queryLang = "cz";
      }
      if (SUPPORTED[queryLang]) {
        return queryLang;
      }
    } catch (_err) {
      /* ignore URL parsing issues */
    }
    try {
      var stored = (window.localStorage.getItem(STORAGE_KEY) || "").toLowerCase();
      if (SUPPORTED[stored]) {
        return stored;
      }
    } catch (_err) {
      /* localStorage unavailable in strict privacy mode or local-file mode */
    }
    return "en";
  }

  function applyLanguage(lang, persist) {
    var active = SUPPORTED[lang] ? lang : "en";
    var root = document.documentElement;
    root.setAttribute("data-active-lang", active);
    root.setAttribute("lang", active === "cz" ? "cs" : "en");

    var body = document.body;
    if (body) {
      var titleAttr = active === "cz" ? "data-title-cz" : "data-title-en";
      var nextTitle = body.getAttribute(titleAttr);
      if (nextTitle) {
        document.title = nextTitle;
      }
    }

    var buttons = document.querySelectorAll("[data-set-lang]");
    for (var i = 0; i < buttons.length; i += 1) {
      var btn = buttons[i];
      var isCurrent = btn.getAttribute("data-set-lang") === active;
      btn.setAttribute("aria-pressed", isCurrent ? "true" : "false");
    }

    updateLocalizedControlLabels(active);

    if (persist) {
      try {
        window.localStorage.setItem(STORAGE_KEY, active);
      } catch (_err) {
        /* ignore storage errors */
      }
    }
  }

  function bindLanguageSwitch() {
    var buttons = document.querySelectorAll("[data-set-lang]");
    for (var i = 0; i < buttons.length; i += 1) {
      buttons[i].addEventListener("click", function (event) {
        var target = event.currentTarget;
        var chosen = target.getAttribute("data-set-lang");
        applyLanguage(chosen, true);
      });
    }
  }

  function isSafeExternalHref(url) {
    if (typeof url !== "string") {
      return false;
    }
    var trimmed = url.trim();
    if (!trimmed || trimmed.indexOf("<") !== -1 || trimmed.indexOf(">") !== -1) {
      return false;
    }
    try {
      var parsed = new URL(trimmed);
      return parsed.protocol === "https:" || parsed.protocol === "mailto:";
    } catch (_err) {
      return false;
    }
  }

  function resolveLinkSlot(payload, slot) {
    var channels = payload.channels || {};
    var repos = payload.repos || {};
    if (slot === "github_org") {
      return payload.github_org_url || "";
    }
    if (slot === "contact_email") {
      return payload.contact_email ? "mailto:" + payload.contact_email : "";
    }
    if (slot && slot.indexOf("repo:") === 0) {
      var repoKey = slot.slice(5);
      if (Object.prototype.hasOwnProperty.call(repos, repoKey) && repos[repoKey]) {
        return repos[repoKey];
      }
      return "";
    }
    if (Object.prototype.hasOwnProperty.call(channels, slot)) {
      var ch = channels[slot];
      if (!ch || ch.enabled === false) {
        return "";
      }
      return ch.url || "";
    }
    return "";
  }

  function applyLinksConfig(payload) {
    var isLive = Boolean(payload && payload.launch_mode === "live");
    document.documentElement.setAttribute("data-launch-mode", isLive ? "live" : "staging");

    var rawEmail =
      payload && typeof payload.contact_email === "string"
        ? payload.contact_email.trim()
        : "";
    var hasLiveEmail =
      isLive &&
      Boolean(rawEmail) &&
      rawEmail.indexOf("@") > 0 &&
      rawEmail.indexOf("<") === -1 &&
      rawEmail.indexOf(">") === -1;

    var emailTexts = document.querySelectorAll('[data-link-text="contact_email"]');
    if (hasLiveEmail) {
      for (var t = 0; t < emailTexts.length; t += 1) {
        emailTexts[t].textContent = rawEmail;
      }
    }

    var emailWraps = document.querySelectorAll("[data-contact-email-wrap]");
    for (var w = 0; w < emailWraps.length; w += 1) {
      emailWraps[w].classList.toggle("is-hidden", isLive && !hasLiveEmail);
    }

    var anchors = document.querySelectorAll("[data-link-slot]");
    for (var i = 0; i < anchors.length; i += 1) {
      var el = anchors[i];
      var slot = el.getAttribute("data-link-slot");
      var href = isLive ? resolveLinkSlot(payload, slot) : "";
      if (isLive && isSafeExternalHref(href)) {
        el.setAttribute("href", href);
        el.removeAttribute("aria-disabled");
        el.classList.remove("btn-disabled");
        el.classList.remove("is-hidden");
        if (href.toLowerCase().indexOf("mailto:") !== 0) {
          el.setAttribute("target", "_blank");
          el.setAttribute("rel", "noopener noreferrer");
        }
      } else if (isLive) {
        el.setAttribute("aria-disabled", "true");
        el.classList.add("is-hidden");
      } else {
        el.setAttribute("aria-disabled", "true");
        el.classList.remove("is-hidden");
        if (el.classList.contains("btn") || el.classList.contains("path-chip")) {
          el.classList.add("btn-disabled");
        }
      }
    }

    var channels = (payload && payload.channels) || {};
    var donationKeys = ["micro_donation", "github_sponsors", "polar_sponsorship"];
    var hasActiveDonationChannel = false;
    for (var d = 0; d < donationKeys.length; d += 1) {
      var dCh = channels[donationKeys[d]];
      if (dCh && dCh.enabled === true && isSafeExternalHref(dCh.url || "")) {
        hasActiveDonationChannel = true;
        break;
      }
    }

    var tierCards = document.querySelectorAll(".tier-card");
    var visibleTierCount = 0;
    for (var c = 0; c < tierCards.length; c += 1) {
      var card = tierCards[c];
      if (!isLive) {
        card.classList.remove("is-hidden");
        visibleTierCount += 1;
        continue;
      }
      var visibleCtas = card.querySelectorAll(".tier-actions a:not(.is-hidden)");
      var hideCard = !hasActiveDonationChannel || visibleCtas.length === 0;
      card.classList.toggle("is-hidden", hideCard);
      if (!hideCard) {
        visibleTierCount += 1;
      }
    }

    var tierGrids = document.querySelectorAll("[data-donations-grid]");
    for (var g = 0; g < tierGrids.length; g += 1) {
      tierGrids[g].classList.toggle("is-hidden", isLive && visibleTierCount === 0);
    }

    var pendingNotes = document.querySelectorAll("[data-donations-pending]");
    for (var p = 0; p < pendingNotes.length; p += 1) {
      pendingNotes[p].classList.toggle("is-hidden", !isLive || visibleTierCount > 0);
    }
  }

  function hydrateMetrics() {
    if (typeof window.fetch !== "function") {
      return;
    }
    if (window.location.protocol !== "http:" && window.location.protocol !== "https:") {
      return;
    }
    window
      .fetch("./data/metrics.json", { cache: "no-cache" })
      .then(function (response) {
        return response.ok ? response.json() : null;
      })
      .then(function (payload) {
        if (!payload || !payload.values) {
          return;
        }
        var nodes = document.querySelectorAll("[data-metric]");
        for (var i = 0; i < nodes.length; i += 1) {
          var node = nodes[i];
          var key = node.getAttribute("data-metric");
          if (Object.prototype.hasOwnProperty.call(payload.values, key)) {
            node.textContent = String(payload.values[key]);
          }
        }
      })
      .catch(function () {
        /* Fallback text pre-rendered in HTML is verified identical to metrics.json by check_site.py */
      });
  }

  function hydrateLinks() {
    if (typeof window.fetch !== "function") {
      applyLinksConfig({ launch_mode: "staging" });
      return;
    }
    if (window.location.protocol !== "http:" && window.location.protocol !== "https:") {
      applyLinksConfig({ launch_mode: "staging" });
      return;
    }
    window
      .fetch("./data/links.json", { cache: "no-cache" })
      .then(function (response) {
        return response.ok ? response.json() : null;
      })
      .then(function (payload) {
        applyLinksConfig(payload || { launch_mode: "staging" });
      })
      .catch(function () {
        applyLinksConfig({ launch_mode: "staging" });
      });
  }

  document.addEventListener("DOMContentLoaded", function () {
    applyTheme(readSavedTheme(), false);
    bindThemeSwitch();
    applyLanguage(readSavedLang(), false);
    bindLanguageSwitch();
    hydrateMetrics();
    hydrateLinks();
  });
})();
