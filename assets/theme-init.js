/* Early theme restore before first paint (strict CSP 'self', 0 cookies, 0 FOUC). */
(function () {
  "use strict";
  try {
    var saved = window.localStorage.getItem("oriented_cells_theme");
    if (saved === "light" || saved === "dark") {
      document.documentElement.setAttribute("data-theme", saved);
    }
  } catch (_err) {
    /* localStorage unavailable in strict privacy or local-file mode */
  }
})();
