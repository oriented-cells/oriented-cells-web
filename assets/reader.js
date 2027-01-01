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
      prev: "Prev",
      next: "Next",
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
      unsupported: "Browser speech synthesis is unavailable here. You can read the synchronized text summary below.",
      speechError: "Your browser could not start speech output for this voice. Try another voice or read the text below.",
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
      unsupported: "Syntéza řeči prohlížeče zde není dostupná. Níže si můžete přečíst synchronizovaný textový souhrn.",
      speechError: "Prohlížeč nespustil hlasový výstup pro zvolený hlas. Zkuste jiný hlas nebo textový souhrn níže.",
      approxMin: "min",
      decimalSep: ",",
    },
  };

  function getBasePath() {
    var raw = document.documentElement.getAttribute("data-base-path") || ".";
    return raw.replace(/\/+$/, "") || ".";
  }

  function hasSpeechApi() {
    return (
      typeof window !== "undefined" &&
      "speechSynthesis" in window &&
      window.speechSynthesis !== null &&
      typeof window.SpeechSynthesisUtterance === "function"
    );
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
    var speechSupported = hasSpeechApi();

    var storedRate = safeStorageGet(RATE_STORAGE_KEY, "1");
    if (SPEED_VALUES.indexOf(storedRate) === -1) {
      storedRate = "1";
    }
    var storedVoiceUri = safeStorageGet(VOICE_STORAGE_KEY + "_" + lang, "");

    var state = {
      open: false,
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
      sessionToken: 0,
      activeHighlightEl: null,
      previewOpen: !speechSupported,
      uiBuilt: false,
    };

    var ui = {};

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
      var active = state.open && state.mode === "full" && speechSupported;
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
        return;
      }
      var total = state.items.length;
      var shownIdx = total > 0 ? Math.min(state.itemIndex + 1, total) : 0;
      ui.progress.textContent = shownIdx + " / " + total;

      if (state.status === "speaking") {
        ui.playBtn.textContent = t.pause;
      } else if (state.status === "paused") {
        ui.playBtn.textContent = t.resume;
      } else {
        ui.playBtn.textContent = t.play;
      }

      ui.playBtn.disabled = !speechSupported || total === 0;
      ui.stopBtn.disabled = !speechSupported || state.status === "idle";
      ui.prevBtn.disabled = !speechSupported || total === 0 || state.itemIndex <= 0;
      ui.nextBtn.disabled = !speechSupported || total === 0 || state.itemIndex >= total - 1;

      ui.modeSummaryBtn.setAttribute("aria-pressed", state.mode === "summary" ? "true" : "false");
      ui.modeSummaryBtn.classList.toggle("reader-mode-active", state.mode === "summary");
      ui.modeFullBtn.setAttribute("aria-pressed", state.mode === "full" ? "true" : "false");
      ui.modeFullBtn.classList.toggle("reader-mode-active", state.mode === "full");

      ui.clickHint.classList.toggle("is-hidden", state.mode !== "full" || !speechSupported);
      ui.previewToggleBtn.classList.toggle("is-hidden", state.mode !== "summary");
      ui.previewToggleBtn.textContent = state.previewOpen ? t.hideText : t.showText;
      ui.previewToggleBtn.setAttribute("aria-expanded", state.previewOpen ? "true" : "false");

      var showPreview = state.mode === "summary" && state.previewOpen && total > 0;
      ui.previewBox.classList.toggle("is-hidden", !showPreview);
      updateMainJumpState();
    }

    function cancelSpeechQuietly() {
      state.sessionToken += 1;
      if (speechSupported) {
        try {
          window.speechSynthesis.cancel();
        } catch (_err) {
          /* ignore browser speechSynthesis cancel quirks */
        }
      }
      state.status = "idle";
      state.activeChunks = [];
      state.chunkIndex = 0;
      clearHighlight();
    }

    function stopReading() {
      cancelSpeechQuietly();
      if (state.uiBuilt) {
        setStatusMessage(speechSupported ? t.ready : t.unsupported, !speechSupported);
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

      utter.onend = function () {
        if (token !== state.sessionToken) {
          return;
        }
        state.chunkIndex += 1;
        speakCurrentChunk(token);
      };

      utter.onerror = function (ev) {
        if (token !== state.sessionToken) {
          return;
        }
        var errCode = ev && ev.error ? String(ev.error) : "";
        if (errCode === "canceled" || errCode === "interrupted") {
          return;
        }
        state.status = "idle";
        clearHighlight();
        setStatusMessage(t.speechError, true);
        if (state.mode === "summary") {
          state.previewOpen = true;
        }
        updateControlsUi();
      };

      state.status = "speaking";
      setStatusMessage(t.speaking + " (" + (state.itemIndex + 1) + " / " + state.items.length + ")", false);
      updateControlsUi();

      try {
        window.speechSynthesis.speak(utter);
      } catch (_err) {
        state.status = "idle";
        clearHighlight();
        setStatusMessage(t.speechError, true);
        updateControlsUi();
      }
    }

    function startReadingAt(index) {
      if (!speechSupported) {
        setStatusMessage(t.unsupported, true);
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
      if (!speechSupported) {
        return;
      }
      if (state.status === "speaking") {
        try {
          window.speechSynthesis.pause();
          state.status = "paused";
          setStatusMessage(t.paused, false);
          updateControlsUi();
        } catch (_err) {
          stopReading();
        }
        return;
      }
      if (state.status === "paused") {
        try {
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
            if (speechSupported) {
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
          setStatusMessage(speechSupported ? t.ready : t.unsupported, !speechSupported);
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
        setStatusMessage(speechSupported ? t.ready : t.unsupported, !speechSupported);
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

      var rowTop = elCreate("div", "reader-row");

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
      rowTop.appendChild(modeGroup);

      var transport = elCreate("div", "reader-transport");

      ui.playBtn = elCreate("button", "reader-ctrl-btn reader-ctrl-primary", t.play);
      ui.playBtn.type = "button";
      ui.playBtn.setAttribute("data-reader-action", "play");
      ui.playBtn.addEventListener("click", handlePlayPause);

      ui.stopBtn = elCreate("button", "reader-ctrl-btn", t.stop);
      ui.stopBtn.type = "button";
      ui.stopBtn.setAttribute("data-reader-action", "stop");
      ui.stopBtn.addEventListener("click", stopReading);

      ui.prevBtn = elCreate("button", "reader-ctrl-btn", t.prev);
      ui.prevBtn.type = "button";
      ui.prevBtn.setAttribute("data-reader-action", "prev");
      ui.prevBtn.addEventListener("click", function () {
        if (state.itemIndex > 0) {
          startReadingAt(state.itemIndex - 1);
        }
      });

      ui.nextBtn = elCreate("button", "reader-ctrl-btn", t.next);
      ui.nextBtn.type = "button";
      ui.nextBtn.setAttribute("data-reader-action", "next");
      ui.nextBtn.addEventListener("click", function () {
        if (state.itemIndex < state.items.length - 1) {
          startReadingAt(state.itemIndex + 1);
        }
      });

      ui.progress = elCreate("span", "reader-progress", "0 / 0");
      ui.progress.setAttribute("data-reader-progress", "true");

      transport.appendChild(ui.playBtn);
      transport.appendChild(ui.stopBtn);
      transport.appendChild(ui.prevBtn);
      transport.appendChild(ui.nextBtn);
      transport.appendChild(ui.progress);
      rowTop.appendChild(transport);

      var settings = elCreate("div", "reader-settings");

      var speedLabel = elCreate("label", "reader-field");
      speedLabel.appendChild(elCreate("span", "reader-field-label", t.speedLabel));
      ui.speedSelect = elCreate("select", "reader-select");
      ui.speedSelect.setAttribute("data-reader-rate", "true");
      ui.speedSelect.setAttribute("aria-label", t.speedLabel);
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
      speedLabel.appendChild(ui.speedSelect);
      settings.appendChild(speedLabel);

      var voiceLabel = elCreate("label", "reader-field");
      voiceLabel.appendChild(elCreate("span", "reader-field-label", t.voiceLabel));
      ui.voiceSelect = elCreate("select", "reader-select reader-voice-select");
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
        updateControlsUi();
      });
      settings.appendChild(ui.previewToggleBtn);

      var rowMeta = elCreate("div", "reader-meta-row");
      ui.statusText = elCreate("span", "reader-status", speechSupported ? t.ready : t.unsupported);
      ui.statusText.setAttribute("role", "status");
      ui.statusText.setAttribute("aria-live", "polite");
      ui.clickHint = elCreate("span", "reader-click-hint is-hidden", t.clickHint);
      rowMeta.appendChild(ui.statusText);
      rowMeta.appendChild(ui.clickHint);

      ui.previewBox = elCreate("div", "reader-preview is-hidden");
      ui.previewBox.setAttribute("data-reader-preview", "true");

      panel.appendChild(rowTop);
      panel.appendChild(settings);
      panel.appendChild(rowMeta);
      panel.appendChild(ui.previewBox);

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

    toggleBtn.addEventListener("click", function () {
      state.open = !state.open;
      toggleBtn.setAttribute("aria-expanded", state.open ? "true" : "false");
      var labelSpan = toggleBtn.querySelector("[data-reader-toggle-label]");
      if (labelSpan) {
        labelSpan.textContent = state.open ? t.toggleClose : t.toggleOpen;
      }
      panel.classList.toggle("is-hidden", !state.open);
      panel.hidden = !state.open;

      if (state.open) {
        buildPanelUi();
        if (state.mode === "summary") {
          loadSummaryData();
        } else {
          prepareFullPageItems();
        }
      } else {
        stopReading();
      }
      updateMainJumpState();
    });

    if (mainEl) {
      mainEl.addEventListener("click", function (ev) {
        if (!state.open || state.mode !== "full" || !speechSupported) {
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

    window.addEventListener("pagehide", stopReading);
    window.addEventListener("beforeunload", stopReading);
  }

  document.addEventListener("DOMContentLoaded", initReader);
})();
