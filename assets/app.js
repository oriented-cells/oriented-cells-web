/* OrientedCells Static Site Controller
 * Pure vanilla JS, zero external dependencies, strict CSP compatible (no inline handlers).
 * Responsibilities:
 *   1. Theme switcher: Auto (OS prefers-color-scheme) / Light / Dark with localStorage (0 cookies).
 *   2. Hash preservation on static EN <-> CZ language links (pure single-language `/` EN and `/cz/` CZ).
 *   3. Safe hydration of [data-metric] elements from <base>/data/metrics.json (graceful local fallback).
 *   4. Live Switch hydration from <base>/data/links.json without clobbering pre-baked live HTML.
 */

(function () {
  "use strict";

  var THEME_STORAGE_KEY = "oriented_cells_theme";
  var SUPPORTED_THEMES = { system: true, light: true, dark: true };
  var activeThemeMode = "system";

  function getBasePath() {
    var raw = document.documentElement.getAttribute("data-base-path") || ".";
    return raw.replace(/\/+$/, "") || ".";
  }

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

  function bindLanguageSwitchHashPreservation() {
    var links = document.querySelectorAll("a[data-lang-switch]");
    for (var i = 0; i < links.length; i += 1) {
      links[i].addEventListener("click", function (event) {
        var hash = window.location.hash;
        if (!hash) {
          return;
        }
        var target = event.currentTarget;
        var href = target.getAttribute("href") || "";
        if (!href || href.indexOf("#") !== -1) {
          return;
        }
        event.preventDefault();
        window.location.assign(href + hash);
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
    var donationKeys = ["micro_donation", "github_sponsors"];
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
      .fetch(getBasePath() + "/data/metrics.json", { cache: "no-cache" })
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
    var preBakedLive = document.documentElement.getAttribute("data-launch-mode") === "live";
    if (typeof window.fetch !== "function") {
      if (!preBakedLive) {
        applyLinksConfig({ launch_mode: "staging" });
      }
      return;
    }
    if (window.location.protocol !== "http:" && window.location.protocol !== "https:") {
      if (!preBakedLive) {
        applyLinksConfig({ launch_mode: "staging" });
      }
      return;
    }
    window
      .fetch(getBasePath() + "/data/links.json", { cache: "no-cache" })
      .then(function (response) {
        return response.ok ? response.json() : null;
      })
      .then(function (payload) {
        if (payload) {
          applyLinksConfig(payload);
        } else if (!preBakedLive) {
          applyLinksConfig({ launch_mode: "staging" });
        }
      })
      .catch(function () {
        if (!preBakedLive) {
          applyLinksConfig({ launch_mode: "staging" });
        }
      });
  }

  document.addEventListener("DOMContentLoaded", function () {
    applyTheme(readSavedTheme(), false);
    bindThemeSwitch();
    bindLanguageSwitchHashPreservation();
    hydrateMetrics();
    hydrateLinks();
  });
})();
