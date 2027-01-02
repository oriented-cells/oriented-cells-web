/* OrientedCells Built-In Web Speech API Reader
 * Pure vanilla JS, zero external dependencies, strict CSP compatible:
 *   - 0 external URLs, 0 dynamic code execution, 0 raw HTML parsing, 0 browser cookies, 0 inline styles.
 *   - Two zero-maintenance modes:
 *       1. Summary: reads auto-generated <base>/data/audio-summaries.json.
 *       2. Full Page: extracts live readable blocks from <main> in reading order.
 *   - Speed presets: 0.75x, 1.0x, 1.25x, 1.5x, 2.0x, 2.5x, 3.0x (localStorage).
 *   - Chunked utterances (<= 220 chars) preventing Chrome 15-second synthesis cutoff.
 *   - Active paragraph highlight (.reader-speaking), smooth scroll, click-to-jump,
 *     and safe pagehide/beforeunload speechSynthesis.cancel() cleanup.
 */

(function () {
  "use strict";

  var RATE_STORAGE_KEY = "oriented_cells_reader_rate";
  var VOICE_STORAGE_KEY = "oriented_cells_reader_voice";
  var SPEED_VALUES = ["0.75", "1", "1.25", "1.5", "2", "2.5", "3"];
  var MAX_CHUNK_CHARS = 220;
  var SPEECH_WATCHDOG_MS = 2500;
  var COMPACT_MAX_WIDTH = 720;
  var IN_APP_BROWSER_RE = /(?:FBAN|FBAV|Messenger|Instagram|Line\/|TikTok|LinkedInApp|Snapchat|MicroMessenger|;\s*wv\))/i;

  var ICON_PREV = "\u23ee\ufe0e";
  var ICON_PLAY = "\u25b6\ufe0e";
  var ICON_PAUSE = "\u23f8\ufe0e";
  var ICON_STOP = "\u23f9\ufe0e";
  var ICON_NEXT = "\u23ed\ufe0e";
  var ICON_SETTINGS = "\u2699\ufe0e";
  var ICON_CLOSE = "\u2715";

  var I18N = {
    en: {
      toggleOpen: "Listen to this page",
      toggleClose: "Hide reader",
      modeLabel: "Reading mode",
      modeSummary: "Summary",
      modeFull: "Full Page",
      play: "Play",
      pause: "Pause",
      resume: "Resume",
      stop: "Stop",
      prev: "Previous",
      next: "Next",
      settingsLabel: "Settings",
      settingsOpen: "Open reader settings",
      settingsClose: "Hide reader settings",
      speedLabel: "Speed",
      voiceLabel: "Voice",
      voiceAuto: "System default (EN)",
      voiceNone: "Default browser voice",
      showText: "Show summary text",
      hideText: "Hide summary text",
      clickHint: "Tip: while open in Full Page mode, click any paragraph on the page to jump there.",
      ready: "Ready",
      loading: "Loading summary...",
      speaking: "Reading",
      paused: "Paused",
      finished: "Finished",
      emptyFull: "No readable text blocks found on this page.",
      summaryError: "Could not load summary JSON — switch to Full Page mode to read directly from the page.",
      unsupported: "This page includes a built-in audio reader (0.75×–3.0×), but in-app browsers (such as Messenger) do not support speech output. Open this page in Chrome, Safari, Edge, or Firefox (menu ⋮ / ⋯ → Open in browser), or copy the link below.",
      stubWarning: "This browser did not start audio playback (common in Messenger or in-app browsers). Open this page in Chrome, Safari, Edge, or Firefox (menu ⋮ / ⋯ → Open in browser), or copy the link below.",
      copyLink: "Copy link",
      linkCopied: "Link copied!",
      copyFallbackHint: "Copy URL manually:",
      readSummaryBtn: "Read text summary",
      speechError: "Your browser could not start speech output for this voice. Try another voice, open in Chrome/Safari/Edge/Firefox, or read the text below.",
      approxMin: "min",
      decimalSep: ".",
    },
    cz: {
      toggleOpen: "Poslechnout stránku",
      toggleClose: "Skrýt čtečku",
      modeLabel: "Režim čtení",
      modeSummary: "Souhrn",
      modeFull: "Celá stránka",
      play: "Přehrát",
      pause: "Pozastavit",
      resume: "Pokračovat",
      stop: "Zastavit",
      prev: "Předchozí",
      next: "Další",
      settingsLabel: "Nastavení",
      settingsOpen: "Otevřít nastavení čtečky",
      settingsClose: "Skrýt nastavení čtečky",
      speedLabel: "Rychlost",
      voiceLabel: "Hlas",
      voiceAuto: "Výchozí hlas systému (CZ)",
      voiceNone: "Výchozí hlas prohlížeče",
      showText: "Zobrazit text souhrnu",
      hideText: "Skrýt text souhrnu",
      clickHint: "Tip: v režimu Celá stránka můžete kliknutím na libovolný odstavec přeskočit čtení rovnou na něj.",
      ready: "Připraveno",
      loading: "Načítám souhrn...",
      speaking: "Čtu",
      paused: "Pozastaveno",
      finished: "Dočteno",
      emptyFull: "Na této stránce nebyly nalezeny čitelné bloky textu.",
      summaryError: "Souhrn se nepodařilo načíst — přepněte na režim Celá stránka.",
      unsupported: "Tato stránka má vestavěný audio přehrávač (0,75×–3,0×), ale vestavěný prohlížeč (např. Messenger) čtení nahlas nepodporuje. Otevřete stránku v Chrome, Safari, Edge nebo Firefoxu (menu ⋮ / ⋯ → Otevřít v prohlížeči), případně zkopírujte odkaz.",
      stubWarning: "Tento prohlížeč nespustil hlasové přehrávání (typické pro Messenger nebo vestavěné prohlížeče). Otevřete stránku v Chrome, Safari, Edge nebo Firefoxu (menu ⋮ / ⋯ → Otevřít v prohlížeči), případně zkopírujte odkaz.",
      copyLink: "Zkopírovat odkaz",
      linkCopied: "Odkaz zkopírován!",
      copyFallbackHint: "Zkopírujte adresu ručně:",
      readSummaryBtn: "Přečíst textový souhrn",
      speechError: "Prohlížeč nespustil hlasový výstup pro zvolený hlas. Zkuste jiný hlas, otevřete stránku v Chrome/Safari/Edge/Firefoxu nebo si přečtěte text níže.",
      approxMin: "min",
      decimalSep: ",",
    },
  };

  function isCompactViewport() {
    try {
      if (typeof window.matchMedia === "function") {
        return window.matchMedia("(max-width: " + COMPACT_MAX_WIDTH + "px)").matches;
      }
      return window.innerWidth <= COMPACT_MAX_WIDTH;
    } catch (_err) {
      return false;
    }
  }

  function getBasePath() {
    var raw = document.documentElement.getAttribute("data-base-path") || ".";
    return raw.replace(/\/+$/, "") || ".";
  }

  function hasSpeechApi() {
    return (
      typeof window !== "undefined" &&
      Boolean(window.speechSynthesis) &&
      typeof window.speechSynthesis.speak === "function" &&
      typeof window.SpeechSynthesisUtterance === "function"
    );
  }

  function isInAppBrowser() {
    try {
      var ua = (typeof navigator !== "undefined" && navigator.userAgent) ? String(navigator.userAgent) : "";
      return IN_APP_BROWSER_RE.test(ua);
    } catch (_err) {
      return false;
    }
  }

  function copyCurrentUrl(onSuccess, onManualFallback) {
    var href = String(window.location.href || "");
    if (
      typeof navigator !== "undefined" &&
      navigator.clipboard &&
      typeof navigator.clipboard.writeText === "function"
    ) {
      navigator.clipboard.writeText(href).then(
        function () {
          onSuccess();
        },
        function () {
          copyCurrentUrlLegacy(href, onSuccess, onManualFallback);
        }
      );
      return;
    }
    copyCurrentUrlLegacy(href, onSuccess, onManualFallback);
  }

  function copyCurrentUrlLegacy(href, onSuccess, onManualFallback) {
    var ta = null;
    try {
      ta = document.createElement("textarea");
      ta.value = href;
      ta.setAttribute("readonly", "true");
      ta.className = "sr-only";
      document.body.appendChild(ta);
      ta.select();
      var copied = typeof document.execCommand === "function" && document.execCommand("copy");
      document.body.removeChild(ta);
      ta = null;
      if (copied) {
        onSuccess();
        return;
      }
    } catch (_err) {
      if (ta && ta.parentNode) {
        ta.parentNode.removeChild(ta);
      }
    }
    onManualFallback(href);
  }

  function safeStorageGet(key, fallback) {
    try {
      var val = window.localStorage.getItem(key);
      return val !== null ? val : fallback;
    } catch (_err) {
      return fallback;
    }
  }

  function safeStorageSet(key, val) {
    try {
      window.localStorage.setItem(key, val);
    } catch (_err) {
      /* localStorage unavailable in strict privacy mode */
    }
  }

  function formatSpeedLabel(valStr, decimalSep) {
    var num = parseFloat(valStr);
    var formatted = valStr.indexOf(".") >= 0 ? valStr : num.toFixed(1);
    if (decimalSep === ",") {
      formatted = formatted.replace(".", ",");
    }
    return formatted + "\u00d7";
  }

  function normalizeSpeechText(raw) {
    if (!raw) {
      return "";
    }
    var cleaned = String(raw)
      .replace(/[\u2190\u2191\u2192\u2193\u2194\u2197\u21b3\u25b6]/g, " ")
      .replace(/\s*\u00b7\s*/g, ", ")
      .replace(/\s*\|\s*/g, ", ")
      .replace(/\s+/g, " ")
      .trim();
    return cleaned;
  }

  function chunkSpeechText(text, maxLen) {
    var limit = maxLen || MAX_CHUNK_CHARS;
    var norm = normalizeSpeechText(text);
    if (!norm) {
      return [];
    }
    if (norm.length <= limit) {
      return [norm];
    }

    var sentences = norm.split(/(?<=[.!?;])\s+/);
    if (sentences.length === 1) {
      sentences = norm.match(/[^.!?;]+[.!?;]*\s*/g) || [norm];
    }

    var chunks = [];
    var current = "";

    function pushSubchunks(segment) {
      var trimmed = segment.trim();
      if (!trimmed) {
        return;
      }
      if (trimmed.length <= limit) {
        chunks.push(trimmed);
        return;
      }
      var parts = trimmed.split(/(?<=[,\u2014:\u2013])\s+/);
      var buf = "";
      for (var j = 0; j < parts.length; j += 1) {
        var piece = parts[j].trim();
        if (!piece) {
          continue;
        }
        if (piece.length > limit) {
          if (buf) {
            chunks.push(buf);
            buf = "";
          }
          var words = piece.split(/\s+/);
          var wbuf = "";
          for (var k = 0; k < words.length; k += 1) {
            var nextW = wbuf ? wbuf + " " + words[k] : words[k];
            if (nextW.length > limit && wbuf) {
              chunks.push(wbuf);
              wbuf = words[k];
            } else {
              wbuf = nextW;
            }
          }
          if (wbuf) {
            chunks.push(wbuf);
          }
        } else {
          var combined = buf ? buf + " " + piece : piece;
          if (combined.length > limit && buf) {
            chunks.push(buf);
            buf = piece;
          } else {
            buf = combined;
          }
        }
      }
      if (buf) {
        chunks.push(buf);
      }
    }

    for (var i = 0; i < sentences.length; i += 1) {
      var s = sentences[i].trim();
      if (!s) {
        continue;
      }
      if (s.length > limit) {
        if (current) {
          chunks.push(current);
          current = "";
        }
        pushSubchunks(s);
      } else {
        var candidate = current ? current + " " + s : s;
        if (candidate.length > limit && current) {
          chunks.push(current);
          current = s;
        } else {
          current = candidate;
        }
      }
    }
    if (current) {
      chunks.push(current);
    }
    return chunks;
  }

  function isInsideClosedDetails(el) {
    var parent = el.parentElement;
    while (parent) {
      if (parent.tagName && parent.tagName.toLowerCase() === "details" && !parent.open) {
        return true;
      }
      parent = parent.parentElement;
    }
    return false;
  }

  function isOnlyControls(el) {
    var controls = el.querySelectorAll("a.btn, a.path-chip, button, select, input");
    if (!controls.length) {
      return false;
    }
    var clone = el.cloneNode(true);
    var cNodes = clone.querySelectorAll("a.btn, a.path-chip, button, select, input");
    for (var i = 0; i < cNodes.length; i += 1) {
      if (cNodes[i].parentNode) {
        cNodes[i].parentNode.removeChild(cNodes[i]);
      }
    }
    return normalizeSpeechText(clone.textContent).length < 3;
  }

  function extractFullPageBlocks(mainEl) {
    if (!mainEl) {
      return [];
    }
    var skipSelector = [
      "nav",
      "footer",
      "svg",
      "pre",
      ".bibtex-block",
      "[aria-hidden='true']",
      "[data-reader-skip]",
      "[data-reader-root]",
      ".is-hidden",
      ".actions",
      ".demo-actions",
      ".path-links",
      ".header-controls",
      ".lang-switch",
      ".theme-switch",
      ".breadcrumb",
    ].join(", ");

    var candidates = mainEl.querySelectorAll("h1, h2, h3, p, li, figcaption, blockquote");
    var items = [];
    for (var i = 0; i < candidates.length; i += 1) {
      var el = candidates[i];
      if (el.closest(skipSelector)) {
        continue;
      }
      if (isInsideClosedDetails(el)) {
        continue;
      }
      if (el.querySelector("h1, h2, h3, p, li, blockquote")) {
        continue;
      }
      if (isOnlyControls(el)) {
        continue;
      }
      var text = normalizeSpeechText(el.textContent);
      if (text.length < 2) {
        continue;
      }
      items.push({ text: text, element: el });
    }
    return items;
  }

  function clearNode(node) {
    while (node.firstChild) {
      node.removeChild(node.firstChild);
    }
  }

  function elCreate(tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) {
      node.className = cls;
    }
    if (typeof text === "string") {
      node.textContent = text;
    }
    return node;
  }

  function initReader() {
    var root = document.querySelector("[data-reader-root]");
    if (!root) {
      return;
    }
    var toggleBtn = root.querySelector("[data-reader-toggle]");
    var panel = root.querySelector("[data-reader-panel]");
    var mainEl = document.getElementById("main");
    if (!toggleBtn || !panel) {
      return;
    }

    var langAttr = (root.getAttribute("data-reader-lang") || document.documentElement.lang || "en").toLowerCase();
    var lang = langAttr.indexOf("cs") === 0 || langAttr === "cz" ? "cz" : "en";
    var speechLangPrefix = lang === "cz" ? "cs" : "en";
    var t = I18N[lang];
    var pageId = root.getAttribute("data-page-id") || "index.html";
    var readerBar = root.querySelector(".reader-bar");
    var speechSupported = hasSpeechApi();
    var inAppBrowser = isInAppBrowser();

    var storedRate = safeStorageGet(RATE_STORAGE_KEY, "1");
    if (SPEED_VALUES.indexOf(storedRate) === -1) {
      storedRate = "1";
    }
    var storedVoiceUri = safeStorageGet(VOICE_STORAGE_KEY + "_" + lang, "");

    var state = {
      open: false,
      drawerOpen: false,
      scrolledPastTop: false,
      docked: false,
      mode: "summary",
      rateStr: storedRate,
      voiceUri: storedVoiceUri,
      voices: [],
      summaryCache: null,
      summaryLoaded: false,
      summaryFailed: false,
      items: [],
      itemIndex: 0,
      chunkIndex: 0,
      activeChunks: [],
      status: "idle",
      utterStarted: false,
      pausedBeforeStart: false,
      sessionToken: 0,
      activeHighlightEl: null,
      previewOpen: !speechSupported || inAppBrowser,
      uiBuilt: false,
      stubDetected: false,
      watchdogTimer: null,
      copyResetTimer: null,
    };

    var ui = {};
    var sentinel = elCreate("div", "reader-sentinel");
    sentinel.setAttribute("aria-hidden", "true");
    if (root.parentNode) {
      root.parentNode.insertBefore(sentinel, root);
    }

    function syncDockState() {
      var shouldDock =
        state.open &&
        (state.status === "speaking" || state.status === "paused" || state.scrolledPastTop);
      var enteringDock = shouldDock && !state.docked;
      if (enteringDock && !(state.mode === "summary" && state.previewOpen && !isAudioAvailable())) {
        state.drawerOpen = false;
      }
      state.docked = shouldDock;
      root.classList.toggle("reader-is-open", state.open);
      root.classList.toggle("reader-docked", shouldDock);
      root.classList.toggle("reader-drawer-open", state.open && state.drawerOpen);
      if (document.body) {
        document.body.classList.toggle("reader-dock-active", shouldDock);
      }
      if (ui.drawer) {
        var showDrawer = state.open && state.drawerOpen;
        ui.drawer.classList.toggle("is-hidden", !showDrawer);
        ui.drawer.hidden = !showDrawer;
      }
      if (ui.settingsToggleBtn) {
        var expanded = state.open && state.drawerOpen;
        ui.settingsToggleBtn.setAttribute("aria-expanded", expanded ? "true" : "false");
        ui.settingsToggleBtn.setAttribute("aria-label", expanded ? t.settingsClose : t.settingsOpen);
        ui.settingsToggleBtn.title = expanded ? t.settingsClose : t.settingsOpen;
      }
    }

    function checkScrolledPastTop() {
      try {
        var rect = sentinel.getBoundingClientRect();
        var passed = rect.bottom < 0;
        if (passed !== state.scrolledPastTop) {
          state.scrolledPastTop = passed;
          if (state.open) {
            syncDockState();
          }
        }
      } catch (_err) {
        /* ignore geometry errors */
      }
    }

    var ioActive = false;
    if (typeof window.IntersectionObserver === "function") {
      try {
        var obs = new window.IntersectionObserver(
          function (entries) {
            if (!entries || !entries.length) {
              return;
            }
            var entry = entries[entries.length - 1];
            var passed = !entry.isIntersecting && entry.boundingClientRect.top < 0;
            if (passed !== state.scrolledPastTop) {
              state.scrolledPastTop = passed;
              if (state.open) {
                syncDockState();
              }
            }
          },
          { threshold: 0 }
        );
        obs.observe(sentinel);
        ioActive = true;
      } catch (_err) {
        /* fallback to scroll listener below */
      }
    }
    if (!ioActive) {
      window.addEventListener("scroll", checkScrolledPastTop, { passive: true });
    }
    window.addEventListener("resize", checkScrolledPastTop, { passive: true });

    function isAudioAvailable() {
      return speechSupported && !state.stubDetected;
    }

    function clearWatchdog() {
      if (state.watchdogTimer !== null) {
        window.clearTimeout(state.watchdogTimer);
        state.watchdogTimer = null;
      }
    }

    function showBrowserNotice(reason) {
      if (!readerBar) {
        return;
      }
      var msg = reason === "stub" ? t.stubWarning : t.unsupported;
      if (!ui.browserNotice) {
        var box = elCreate("div", "reader-browser-notice");
        box.setAttribute("role", "status");
        box.setAttribute("aria-live", "polite");
        box.setAttribute("data-reader-browser-notice", "true");

        var msgEl = elCreate("p", "reader-notice-text", msg);
        box.appendChild(msgEl);

        var actions = elCreate("div", "reader-notice-actions");

        var copyBtn = elCreate("button", "reader-ctrl-btn reader-ctrl-primary", t.copyLink);
        copyBtn.type = "button";
        copyBtn.setAttribute("data-reader-copy-link", "true");

        var copyFeedback = elCreate("span", "reader-copy-feedback is-hidden", "");
        copyFeedback.setAttribute("data-reader-copy-feedback", "true");

        var manualInput = elCreate("input", "reader-copy-url is-hidden");
        manualInput.type = "text";
        manualInput.name = "reader-copy-url";
        manualInput.readOnly = true;
        manualInput.setAttribute("aria-label", t.copyFallbackHint);

        copyBtn.addEventListener("click", function () {
          copyCurrentUrl(
            function () {
              copyBtn.textContent = t.linkCopied;
              copyFeedback.textContent = t.linkCopied;
              copyFeedback.classList.remove("is-hidden");
              manualInput.classList.add("is-hidden");
              if (state.copyResetTimer !== null) {
                window.clearTimeout(state.copyResetTimer);
              }
              state.copyResetTimer = window.setTimeout(function () {
                copyBtn.textContent = t.copyLink;
                state.copyResetTimer = null;
              }, 2500);
            },
            function (href) {
              manualInput.value = href;
              manualInput.classList.remove("is-hidden");
              manualInput.focus();
              manualInput.select();
              copyFeedback.textContent = t.copyFallbackHint;
              copyFeedback.classList.remove("is-hidden");
            }
          );
        });

        var readSummaryBtn = elCreate("button", "reader-ctrl-btn", t.readSummaryBtn);
        readSummaryBtn.type = "button";
        readSummaryBtn.setAttribute("data-reader-open-summary", "true");
        readSummaryBtn.addEventListener("click", function () {
          state.mode = "summary";
          state.previewOpen = true;
          state.drawerOpen = true;
          if (!state.open) {
            openReader(true);
          } else {
            loadSummaryData();
            updateControlsUi();
          }
        });

        actions.appendChild(copyBtn);
        actions.appendChild(readSummaryBtn);
        actions.appendChild(copyFeedback);
        box.appendChild(actions);
        box.appendChild(manualInput);

        if (panel && panel.parentNode === readerBar) {
          readerBar.insertBefore(box, panel);
        } else {
          readerBar.appendChild(box);
        }
        ui.browserNotice = box;
        ui.browserNoticeText = msgEl;
      } else {
        ui.browserNoticeText.textContent = msg;
        ui.browserNotice.classList.remove("is-hidden");
      }
      ui.browserNotice.setAttribute("data-reader-notice-reason", reason || "unsupported");
    }

    function clearHighlight() {
      if (state.activeHighlightEl) {
        state.activeHighlightEl.classList.remove("reader-speaking");
        state.activeHighlightEl = null;
      }
    }

    function applyHighlight(el) {
      clearHighlight();
      if (!el) {
        return;
      }
      el.classList.add("reader-speaking");
      state.activeHighlightEl = el;
      if (typeof el.scrollIntoView === "function") {
        try {
          el.scrollIntoView({ behavior: "smooth", block: "nearest" });
        } catch (_err) {
          el.scrollIntoView(false);
        }
      }
    }

    function updateMainJumpState() {
      if (!mainEl) {
        return;
      }
      var active = state.open && state.mode === "full" && isAudioAvailable();
      if (active) {
        mainEl.setAttribute("data-reader-full-active", "true");
      } else {
        mainEl.removeAttribute("data-reader-full-active");
      }
    }

    function setStatusMessage(msg, isWarn) {
      if (!ui.statusText) {
        return;
      }
      ui.statusText.textContent = msg;
      ui.statusText.classList.toggle("reader-status-warn", Boolean(isWarn));
    }

    function updateControlsUi() {
      if (!state.uiBuilt) {
        syncDockState();
        return;
      }
      var audioOk = isAudioAvailable();
      var total = state.items.length;
      var shownIdx = total > 0 ? Math.min(state.itemIndex + 1, total) : 0;
      ui.progress.textContent = shownIdx + "/" + total;

      var playLabel = t.play;
      var playIcon = ICON_PLAY;
      if (state.status === "speaking") {
        playLabel = t.pause;
        playIcon = ICON_PAUSE;
      } else if (state.status === "paused") {
        playLabel = t.resume;
        playIcon = ICON_PLAY;
      }
      ui.playBtn.textContent = playIcon;
      ui.playBtn.setAttribute("aria-label", playLabel);
      ui.playBtn.title = playLabel;
      ui.playBtn.setAttribute("data-reader-state", state.status);

      ui.playBtn.disabled = !audioOk || total === 0;
      ui.stopBtn.disabled = !audioOk || state.status === "idle";
      ui.prevBtn.disabled = !audioOk || total === 0 || state.itemIndex <= 0;
      ui.nextBtn.disabled = !audioOk || total === 0 || state.itemIndex >= total - 1;

      ui.modeSummaryBtn.setAttribute("aria-pressed", state.mode === "summary" ? "true" : "false");
      ui.modeSummaryBtn.classList.toggle("reader-mode-active", state.mode === "summary");
      ui.modeFullBtn.setAttribute("aria-pressed", state.mode === "full" ? "true" : "false");
      ui.modeFullBtn.classList.toggle("reader-mode-active", state.mode === "full");

      ui.clickHint.classList.toggle("is-hidden", state.mode !== "full" || !audioOk);
      ui.previewToggleBtn.classList.toggle("is-hidden", state.mode !== "summary");
      ui.previewToggleBtn.textContent = state.previewOpen ? t.hideText : t.showText;
      ui.previewToggleBtn.setAttribute("aria-expanded", state.previewOpen ? "true" : "false");

      var showPreview = state.mode === "summary" && state.previewOpen && total > 0;
      ui.previewBox.classList.toggle("is-hidden", !showPreview);
      syncDockState();
      updateMainJumpState();
    }

    function cancelSpeechQuietly() {
      clearWatchdog();
      state.sessionToken += 1;
      if (speechSupported) {
        try {
          window.speechSynthesis.cancel();
        } catch (_err) {
          /* ignore browser speechSynthesis cancel quirks */
        }
      }
      state.status = "idle";
      state.utterStarted = false;
      state.pausedBeforeStart = false;
      state.activeChunks = [];
      state.chunkIndex = 0;
      clearHighlight();
    }

    function stopReading() {
      cancelSpeechQuietly();
      if (state.uiBuilt) {
        var audioOk = isAudioAvailable();
        setStatusMessage(audioOk ? t.ready : (state.stubDetected ? t.stubWarning : t.unsupported), !audioOk);
        updateControlsUi();
      }
    }

    function findSelectedVoice() {
      if (!state.voices.length) {
        return null;
      }
      if (state.voiceUri) {
        for (var i = 0; i < state.voices.length; i += 1) {
          if (state.voices[i].voiceURI === state.voiceUri) {
            return state.voices[i];
          }
        }
      }
      return state.voices[0] || null;
    }

    function populateVoices() {
      if (!speechSupported || !ui.voiceSelect) {
        return;
      }
      var all = [];
      try {
        all = window.speechSynthesis.getVoices() || [];
      } catch (_err) {
        all = [];
      }
      var matching = [];
      for (var i = 0; i < all.length; i += 1) {
        var v = all[i];
        var vLang = (v.lang || "").toLowerCase();
        if (vLang === speechLangPrefix || vLang.indexOf(speechLangPrefix + "-") === 0 || vLang.indexOf(speechLangPrefix + "_") === 0) {
          matching.push(v);
        }
      }
      matching.sort(function (a, b) {
        var aLocal = a.localService ? 1 : 0;
        var bLocal = b.localService ? 1 : 0;
        if (aLocal !== bLocal) {
          return bLocal - aLocal;
        }
        var aNat = /natural|neural|google|microsoft|zuzana|jakub|vlasta|antonin/i.test(a.name || "") ? 1 : 0;
        var bNat = /natural|neural|google|microsoft|zuzana|jakub|vlasta|antonin/i.test(b.name || "") ? 1 : 0;
        if (aNat !== bNat) {
          return bNat - aNat;
        }
        return (a.name || "").localeCompare(b.name || "");
      });

      state.voices = matching;
      clearNode(ui.voiceSelect);

      var defaultOpt = elCreate("option", "", matching.length ? t.voiceAuto : t.voiceNone);
      defaultOpt.value = "";
      ui.voiceSelect.appendChild(defaultOpt);

      var matchedStored = false;
      for (var j = 0; j < matching.length; j += 1) {
        var voice = matching[j];
        var label = voice.name + (voice.lang ? " (" + voice.lang + ")" : "");
        var opt = elCreate("option", "", label);
        opt.value = voice.voiceURI;
        if (voice.voiceURI === state.voiceUri) {
          matchedStored = true;
        }
        ui.voiceSelect.appendChild(opt);
      }
      ui.voiceSelect.value = matchedStored ? state.voiceUri : "";
    }

    function speakCurrentChunk(token) {
      if (token !== state.sessionToken) {
        return;
      }
      if (state.itemIndex >= state.items.length) {
        state.status = "idle";
        state.itemIndex = 0;
        clearHighlight();
        setStatusMessage(t.finished, false);
        updateControlsUi();
        return;
      }

      var item = state.items[state.itemIndex];
      if (state.chunkIndex === 0) {
        state.activeChunks = chunkSpeechText(item.text, MAX_CHUNK_CHARS);
        if (!state.activeChunks.length) {
          state.itemIndex += 1;
          speakCurrentChunk(token);
          return;
        }
        applyHighlight(item.element);
      }

      if (state.chunkIndex >= state.activeChunks.length) {
        state.itemIndex += 1;
        state.chunkIndex = 0;
        speakCurrentChunk(token);
        return;
      }

      var chunk = state.activeChunks[state.chunkIndex];
      var utter = new window.SpeechSynthesisUtterance(chunk);
      utter.lang = lang === "cz" ? "cs-CZ" : "en-US";
      var chosenVoice = findSelectedVoice();
      if (chosenVoice) {
        utter.voice = chosenVoice;
        if (chosenVoice.lang) {
          utter.lang = chosenVoice.lang;
        }
      }

      var rateNum = parseFloat(state.rateStr);
      if (!(rateNum >= 0.5 && rateNum <= 4.0)) {
        rateNum = 1.0;
      }
      try {
        utter.rate = rateNum;
      } catch (_err) {
        try {
          utter.rate = Math.min(rateNum, 2.0);
        } catch (_err2) {
          utter.rate = 1.0;
        }
      }

      var started = false;
      state.utterStarted = false;
      state.pausedBeforeStart = false;

      utter.onstart = function () {
        if (token !== state.sessionToken) {
          return;
        }
        started = true;
        state.utterStarted = true;
        clearWatchdog();
      };

      utter.onend = function () {
        if (token !== state.sessionToken) {
          return;
        }
        clearWatchdog();
        state.chunkIndex += 1;
        speakCurrentChunk(token);
      };

      utter.onerror = function (ev) {
        if (token !== state.sessionToken) {
          return;
        }
        clearWatchdog();
        var errCode = ev && ev.error ? String(ev.error) : "";
        if (errCode === "canceled" || errCode === "interrupted") {
          return;
        }
        state.status = "idle";
        clearHighlight();
        setStatusMessage(t.speechError, true);
        if (inAppBrowser) {
          showBrowserNotice("stub");
        }
        if (state.mode === "summary") {
          state.previewOpen = true;
        }
        updateControlsUi();
      };

      state.status = "speaking";
      setStatusMessage(t.speaking + " (" + (state.itemIndex + 1) + " / " + state.items.length + ")", false);
      updateControlsUi();

      clearWatchdog();
      state.watchdogTimer = window.setTimeout(function () {
        state.watchdogTimer = null;
        if (token !== state.sessionToken || started) {
          return;
        }
        var actuallySpeaking = false;
        try {
          actuallySpeaking = Boolean(window.speechSynthesis && window.speechSynthesis.speaking);
        } catch (_err) {
          actuallySpeaking = false;
        }
        if (actuallySpeaking) {
          return;
        }
        cancelSpeechQuietly();
        state.stubDetected = true;
        showBrowserNotice("stub");
        setStatusMessage(t.stubWarning, true);
        if (state.mode === "summary") {
          state.previewOpen = true;
        }
        updateControlsUi();
      }, SPEECH_WATCHDOG_MS);

      try {
        window.speechSynthesis.speak(utter);
      } catch (_err) {
        clearWatchdog();
        state.status = "idle";
        state.stubDetected = true;
        clearHighlight();
        showBrowserNotice("stub");
        setStatusMessage(t.stubWarning, true);
        updateControlsUi();
      }
    }

    function startReadingAt(index) {
      if (!isAudioAvailable()) {
        showBrowserNotice(state.stubDetected ? "stub" : "unsupported");
        setStatusMessage(state.stubDetected ? t.stubWarning : t.unsupported, true);
        state.previewOpen = true;
        updateControlsUi();
        return;
      }
      if (!state.items.length) {
        setStatusMessage(state.mode === "full" ? t.emptyFull : t.summaryError, true);
        updateControlsUi();
        return;
      }
      var bounded = Math.max(0, Math.min(index, state.items.length - 1));
      cancelSpeechQuietly();
      state.itemIndex = bounded;
      state.chunkIndex = 0;
      var token = state.sessionToken;
      speakCurrentChunk(token);
    }

    function handlePlayPause() {
      if (!isAudioAvailable()) {
        showBrowserNotice(state.stubDetected ? "stub" : "unsupported");
        setStatusMessage(state.stubDetected ? t.stubWarning : t.unsupported, true);
        updateControlsUi();
        return;
      }
      if (state.status === "speaking") {
        clearWatchdog();
        if (!state.utterStarted) {
          state.sessionToken += 1;
          try {
            window.speechSynthesis.cancel();
          } catch (_err) {
            /* ignore browser speechSynthesis cancel quirks */
          }
          state.status = "paused";
          state.pausedBeforeStart = true;
          setStatusMessage(t.paused, false);
          updateControlsUi();
          return;
        }
        try {
          window.speechSynthesis.pause();
          state.status = "paused";
          state.pausedBeforeStart = false;
          setStatusMessage(t.paused, false);
          updateControlsUi();
        } catch (_err) {
          stopReading();
        }
        return;
      }
      if (state.status === "paused") {
        if (state.pausedBeforeStart) {
          state.pausedBeforeStart = false;
          speakCurrentChunk(state.sessionToken);
          return;
        }
        try {
          var synthIdle = !window.speechSynthesis.paused && !window.speechSynthesis.speaking;
          if (synthIdle) {
            speakCurrentChunk(state.sessionToken);
            return;
          }
          window.speechSynthesis.resume();
          state.status = "speaking";
          setStatusMessage(t.speaking + " (" + (state.itemIndex + 1) + " / " + state.items.length + ")", false);
          updateControlsUi();
          return;
        } catch (_err) {
          startReadingAt(state.itemIndex);
          return;
        }
      }
      startReadingAt(state.itemIndex);
    }

    function renderSummaryPreview(entry) {
      clearNode(ui.previewBox);
      if (!entry || !Array.isArray(entry.paragraphs)) {
        return;
      }
      var metaLine = elCreate(
        "p",
        "reader-preview-meta",
        entry.title +
          (entry.approx_minutes ? " (" + String(entry.approx_minutes).replace(".", t.decimalSep) + " " + t.approxMin + ")" : "")
      );
      ui.previewBox.appendChild(metaLine);

      for (var i = 0; i < entry.paragraphs.length; i += 1) {
        (function (idx, paraText) {
          var p = elCreate("p", "reader-preview-para", paraText);
          p.setAttribute("data-reader-para-idx", String(idx));
          p.addEventListener("click", function () {
            if (isAudioAvailable()) {
              startReadingAt(idx);
            }
          });
          ui.previewBox.appendChild(p);
          if (state.items[idx]) {
            state.items[idx].element = p;
          }
        })(i, entry.paragraphs[i]);
      }
    }

    function prepareSummaryItems() {
      state.items = [];
      state.itemIndex = 0;
      if (state.summaryCache && state.summaryCache.pages && state.summaryCache.pages[pageId]) {
        var entry = state.summaryCache.pages[pageId][lang];
        if (entry && Array.isArray(entry.paragraphs) && entry.paragraphs.length) {
          for (var i = 0; i < entry.paragraphs.length; i += 1) {
            state.items.push({ text: entry.paragraphs[i], element: null });
          }
          renderSummaryPreview(entry);
          setStatusMessage(isAudioAvailable() ? t.ready : (state.stubDetected ? t.stubWarning : t.unsupported), !isAudioAvailable());
          updateControlsUi();
          return;
        }
      }
      clearNode(ui.previewBox);
      setStatusMessage(t.summaryError, true);
      updateControlsUi();
    }

    function loadSummaryData() {
      if (state.summaryLoaded) {
        prepareSummaryItems();
        return;
      }
      if (typeof window.fetch !== "function" || window.location.protocol.indexOf("http") !== 0) {
        state.summaryLoaded = true;
        state.summaryFailed = true;
        prepareSummaryItems();
        return;
      }
      setStatusMessage(t.loading, false);
      updateControlsUi();
      window
        .fetch(getBasePath() + "/data/audio-summaries.json", { cache: "no-cache" })
        .then(function (resp) {
          return resp.ok ? resp.json() : null;
        })
        .then(function (payload) {
          state.summaryLoaded = true;
          state.summaryCache = payload;
          state.summaryFailed = !payload;
          if (state.mode === "summary") {
            prepareSummaryItems();
          }
        })
        .catch(function () {
          state.summaryLoaded = true;
          state.summaryFailed = true;
          if (state.mode === "summary") {
            prepareSummaryItems();
          }
        });
    }

    function prepareFullPageItems() {
      state.items = extractFullPageBlocks(mainEl);
      state.itemIndex = 0;
      if (!state.items.length) {
        setStatusMessage(t.emptyFull, true);
      } else {
        setStatusMessage(isAudioAvailable() ? t.ready : (state.stubDetected ? t.stubWarning : t.unsupported), !isAudioAvailable());
      }
      updateControlsUi();
    }

    function switchMode(newMode) {
      if (newMode !== "summary" && newMode !== "full") {
        return;
      }
      cancelSpeechQuietly();
      state.mode = newMode;
      if (newMode === "summary") {
        loadSummaryData();
      } else {
        prepareFullPageItems();
      }
    }

    function buildPanelUi() {
      if (state.uiBuilt) {
        return;
      }
      clearNode(panel);

      var primary = elCreate("div", "reader-primary");

      var primaryTop = elCreate("div", "reader-primary-top");

      var modeGroup = elCreate("div", "reader-mode-group");
      modeGroup.setAttribute("role", "group");
      modeGroup.setAttribute("aria-label", t.modeLabel);

      ui.modeSummaryBtn = elCreate("button", "reader-mode-btn", t.modeSummary);
      ui.modeSummaryBtn.type = "button";
      ui.modeSummaryBtn.setAttribute("data-reader-mode", "summary");
      ui.modeSummaryBtn.addEventListener("click", function () {
        switchMode("summary");
      });

      ui.modeFullBtn = elCreate("button", "reader-mode-btn", t.modeFull);
      ui.modeFullBtn.type = "button";
      ui.modeFullBtn.setAttribute("data-reader-mode", "full");
      ui.modeFullBtn.addEventListener("click", function () {
        switchMode("full");
      });

      modeGroup.appendChild(ui.modeSummaryBtn);
      modeGroup.appendChild(ui.modeFullBtn);
      primaryTop.appendChild(modeGroup);

      ui.statusText = elCreate("span", "reader-status", isAudioAvailable() ? t.ready : (state.stubDetected ? t.stubWarning : t.unsupported));
      ui.statusText.setAttribute("role", "status");
      ui.statusText.setAttribute("aria-live", "polite");
      primaryTop.appendChild(ui.statusText);

      var primaryControls = elCreate("div", "reader-primary-controls");

      var transport = elCreate("div", "reader-transport");

      ui.prevBtn = elCreate("button", "reader-ctrl-btn reader-icon-btn", ICON_PREV);
      ui.prevBtn.type = "button";
      ui.prevBtn.setAttribute("data-reader-action", "prev");
      ui.prevBtn.setAttribute("aria-label", t.prev);
      ui.prevBtn.title = t.prev;
      ui.prevBtn.addEventListener("click", function () {
        if (state.itemIndex > 0) {
          startReadingAt(state.itemIndex - 1);
        }
      });

      ui.playBtn = elCreate("button", "reader-ctrl-btn reader-ctrl-primary reader-icon-btn reader-play-btn", ICON_PLAY);
      ui.playBtn.type = "button";
      ui.playBtn.setAttribute("data-reader-action", "play");
      ui.playBtn.setAttribute("aria-label", t.play);
      ui.playBtn.title = t.play;
      ui.playBtn.addEventListener("click", handlePlayPause);

      ui.stopBtn = elCreate("button", "reader-ctrl-btn reader-icon-btn", ICON_STOP);
      ui.stopBtn.type = "button";
      ui.stopBtn.setAttribute("data-reader-action", "stop");
      ui.stopBtn.setAttribute("aria-label", t.stop);
      ui.stopBtn.title = t.stop;
      ui.stopBtn.addEventListener("click", stopReading);

      ui.nextBtn = elCreate("button", "reader-ctrl-btn reader-icon-btn", ICON_NEXT);
      ui.nextBtn.type = "button";
      ui.nextBtn.setAttribute("data-reader-action", "next");
      ui.nextBtn.setAttribute("aria-label", t.next);
      ui.nextBtn.title = t.next;
      ui.nextBtn.addEventListener("click", function () {
        if (state.itemIndex < state.items.length - 1) {
          startReadingAt(state.itemIndex + 1);
        }
      });

      transport.appendChild(ui.prevBtn);
      transport.appendChild(ui.playBtn);
      transport.appendChild(ui.stopBtn);
      transport.appendChild(ui.nextBtn);
      primaryControls.appendChild(transport);

      ui.progress = elCreate("span", "reader-progress", "0/0");
      ui.progress.setAttribute("data-reader-progress", "true");
      primaryControls.appendChild(ui.progress);

      ui.speedSelect = elCreate("select", "reader-select reader-speed-select");
      ui.speedSelect.id = "reader-speed-select";
      ui.speedSelect.name = "reader-speed";
      ui.speedSelect.setAttribute("data-reader-rate", "true");
      ui.speedSelect.setAttribute("aria-label", t.speedLabel);
      ui.speedSelect.title = t.speedLabel;
      for (var i = 0; i < SPEED_VALUES.length; i += 1) {
        var opt = elCreate("option", "", formatSpeedLabel(SPEED_VALUES[i], t.decimalSep));
        opt.value = SPEED_VALUES[i];
        ui.speedSelect.appendChild(opt);
      }
      ui.speedSelect.value = state.rateStr;
      ui.speedSelect.addEventListener("change", function () {
        var chosen = ui.speedSelect.value;
        if (SPEED_VALUES.indexOf(chosen) !== -1) {
          state.rateStr = chosen;
          safeStorageSet(RATE_STORAGE_KEY, chosen);
          if (state.status === "speaking") {
            startReadingAt(state.itemIndex);
          }
        }
      });
      primaryControls.appendChild(ui.speedSelect);

      ui.settingsToggleBtn = elCreate("button", "reader-ctrl-btn reader-icon-btn reader-drawer-toggle", ICON_SETTINGS);
      ui.settingsToggleBtn.type = "button";
      ui.settingsToggleBtn.setAttribute("data-reader-settings-toggle", "true");
      ui.settingsToggleBtn.setAttribute("aria-expanded", "false");
      ui.settingsToggleBtn.setAttribute("aria-label", t.settingsOpen);
      ui.settingsToggleBtn.title = t.settingsLabel;
      ui.settingsToggleBtn.addEventListener("click", function () {
        state.drawerOpen = !state.drawerOpen;
        syncDockState();
      });
      primaryControls.appendChild(ui.settingsToggleBtn);

      ui.closeBtn = elCreate("button", "reader-ctrl-btn reader-icon-btn reader-close-btn", ICON_CLOSE);
      ui.closeBtn.type = "button";
      ui.closeBtn.setAttribute("data-reader-close", "true");
      ui.closeBtn.setAttribute("aria-label", t.toggleClose);
      ui.closeBtn.title = t.toggleClose;
      ui.closeBtn.addEventListener("click", function () {
        closeReader(true);
      });
      primaryControls.appendChild(ui.closeBtn);

      primary.appendChild(primaryTop);
      primary.appendChild(primaryControls);

      var drawer = elCreate("div", "reader-drawer is-hidden");
      drawer.setAttribute("data-reader-drawer", "true");
      drawer.hidden = true;
      ui.drawer = drawer;

      var settings = elCreate("div", "reader-settings");

      var voiceLabel = elCreate("label", "reader-field");
      voiceLabel.appendChild(elCreate("span", "reader-field-label", t.voiceLabel));
      ui.voiceSelect = elCreate("select", "reader-select reader-voice-select");
      ui.voiceSelect.id = "reader-voice-select";
      ui.voiceSelect.name = "reader-voice";
      ui.voiceSelect.setAttribute("data-reader-voice", "true");
      ui.voiceSelect.setAttribute("aria-label", t.voiceLabel);
      ui.voiceSelect.addEventListener("change", function () {
        state.voiceUri = ui.voiceSelect.value;
        safeStorageSet(VOICE_STORAGE_KEY + "_" + lang, state.voiceUri);
        if (state.status === "speaking") {
          startReadingAt(state.itemIndex);
        }
      });
      voiceLabel.appendChild(ui.voiceSelect);
      settings.appendChild(voiceLabel);

      ui.previewToggleBtn = elCreate("button", "reader-ctrl-btn", t.showText);
      ui.previewToggleBtn.type = "button";
      ui.previewToggleBtn.setAttribute("data-reader-preview-toggle", "true");
      ui.previewToggleBtn.addEventListener("click", function () {
        state.previewOpen = !state.previewOpen;
        if (state.previewOpen) {
          state.drawerOpen = true;
        }
        updateControlsUi();
      });
      settings.appendChild(ui.previewToggleBtn);

      ui.clickHint = elCreate("span", "reader-click-hint is-hidden", t.clickHint);

      ui.previewBox = elCreate("div", "reader-preview is-hidden");
      ui.previewBox.setAttribute("data-reader-preview", "true");

      drawer.appendChild(settings);
      drawer.appendChild(ui.clickHint);
      drawer.appendChild(ui.previewBox);

      panel.appendChild(primary);
      panel.appendChild(drawer);

      state.uiBuilt = true;
      populateVoices();
      if (speechSupported) {
        try {
          window.speechSynthesis.addEventListener("voiceschanged", populateVoices);
        } catch (_err) {
          window.speechSynthesis.onvoiceschanged = populateVoices;
        }
      }
    }

    function openReader(forceDrawerOpen) {
      state.open = true;
      state.drawerOpen = Boolean(forceDrawerOpen) || (!isCompactViewport() && !state.scrolledPastTop);
      toggleBtn.setAttribute("aria-expanded", "true");
      var labelSpan = toggleBtn.querySelector("[data-reader-toggle-label]");
      if (labelSpan) {
        labelSpan.textContent = t.toggleClose;
      }
      panel.classList.remove("is-hidden");
      panel.hidden = false;
      buildPanelUi();
      checkScrolledPastTop();
      syncDockState();
      if (state.mode === "summary") {
        loadSummaryData();
      } else {
        prepareFullPageItems();
      }
      updateMainJumpState();
    }

    function closeReader(restoreFocus) {
      state.open = false;
      state.drawerOpen = false;
      toggleBtn.setAttribute("aria-expanded", "false");
      var labelSpan = toggleBtn.querySelector("[data-reader-toggle-label]");
      if (labelSpan) {
        labelSpan.textContent = t.toggleOpen;
      }
      panel.classList.add("is-hidden");
      panel.hidden = true;
      stopReading();
      syncDockState();
      updateMainJumpState();
      if (restoreFocus && typeof toggleBtn.focus === "function") {
        try {
          toggleBtn.focus({ preventScroll: true });
        } catch (_err) {
          /* ignore focus quirks */
        }
      }
    }

    toggleBtn.addEventListener("click", function () {
      if (state.open) {
        closeReader(false);
      } else {
        openReader(!isAudioAvailable() && state.previewOpen);
      }
    });

    if (mainEl) {
      mainEl.addEventListener("click", function (ev) {
        if (!state.open || state.mode !== "full" || !isAudioAvailable()) {
          return;
        }
        var target = ev.target;
        if (!target || typeof target.closest !== "function") {
          return;
        }
        if (target.closest("a, button, summary, input, select, label, [data-reader-root], [data-reader-skip]")) {
          return;
        }
        var block = target.closest("h1, h2, h3, p, li, figcaption, blockquote");
        if (!block) {
          return;
        }
        state.items = extractFullPageBlocks(mainEl);
        for (var i = 0; i < state.items.length; i += 1) {
          if (state.items[i].element === block) {
            startReadingAt(i);
            return;
          }
        }
      });
    }

    if (!speechSupported) {
      showBrowserNotice("unsupported");
    } else if (inAppBrowser) {
      showBrowserNotice("inapp");
    }

    window.addEventListener("pagehide", stopReading);
    window.addEventListener("beforeunload", stopReading);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initReader);
  } else {
    initReader();
  }
})();
