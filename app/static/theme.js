(function (global) {
  var KEY = "pcat-theme";
  var VALID = { auto: 1, light: 1, dark: 1, claude: 1, codex: 1, ios26: 1 };
  var ACCENTS = {
    auto: "#0ed3cf",
    light: "#0ed3cf",
    dark: "#60a5fa",
    claude: "#d97757",
    codex: "#111827",
    ios26: "#007aff"
  };

  function devicePref() {
    var v = global.PCAT_DEVICE_THEME;
    return VALID[v] ? v : null;
  }

  function browserPref() {
    try {
      var v = localStorage.getItem(KEY);
      return VALID[v] ? v : "auto";
    } catch (e) {
      return "auto";
    }
  }

  function getPref() {
    return devicePref() || browserPref();
  }

  function systemDark() {
    return !!(
      global.matchMedia &&
      global.matchMedia("(prefers-color-scheme: dark)").matches
    );
  }

  function resolveDark(pref) {
    if (pref === "dark") return true;
    if (VALID[pref]) return false;
    return systemDark();
  }

  function applyBackground() {
    var bg = global.PCAT_BACKGROUND || {};
    var root = document.documentElement;
    var opacity = Number(bg.opacity);
    if (!Number.isFinite(opacity)) opacity = 35;
    opacity = Math.max(0, Math.min(100, opacity));
    root.classList.toggle("has-custom-background", !!bg.image);
    root.style.setProperty("--pcat-background-image", bg.image ? 'url("' + bg.image + '")' : "none");
    root.style.setProperty("--pcat-background-opacity", String(opacity / 100));
    var componentOpacity = Number(bg.component_opacity);
    if (!Number.isFinite(componentOpacity)) componentOpacity = 88;
    componentOpacity = Math.max(20, Math.min(100, componentOpacity));
    root.style.setProperty("--pcat-surface-alpha", String(componentOpacity / 100));
  }

  function apply(pref) {
    pref = VALID[pref] ? pref : getPref();
    var dark = resolveDark(pref);
    var root = document.documentElement;
    root.classList.toggle("dark", dark);
    root.setAttribute("data-theme", pref);
    root.setAttribute("data-theme-resolved", dark ? "dark" : "light");
    applyBackground();
    try {
      var metas = document.querySelectorAll('meta[name="theme-color"]');
      for (var i = 0; i < metas.length; i++) {
        metas[i].setAttribute("content", dark ? "#0f1419" : (ACCENTS[pref] || ACCENTS.auto));
      }
    } catch (e) {}
    try {
      global.dispatchEvent(
        new CustomEvent("pcat-theme-change", {
          detail: { pref: pref, dark: dark },
        })
      );
    } catch (e) {}
    return dark;
  }

  function setPref(pref) {
    if (!VALID[pref]) pref = "auto";
    try {
      localStorage.setItem(KEY, pref);
    } catch (e) {}
    global.PCAT_DEVICE_THEME = pref === "auto" ? null : pref;
    try {
      global.fetch("/api/v1/theme.json", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ theme: pref }),
      })["catch"](function () {});
    } catch (e) {}
    return apply(pref);
  }

  function cycle() {
    var order = ["auto", "light", "dark", "claude", "codex", "ios26"];
    var cur = getPref();
    var next = order[(order.indexOf(cur) + 1) % order.length];
    setPref(next);
    return next;
  }

  apply(getPref());

  if (global.matchMedia) {
    try {
      var mq = global.matchMedia("(prefers-color-scheme: dark)");
      var onChange = function () {
        if (getPref() === "auto") apply("auto");
      };
      if (mq.addEventListener) mq.addEventListener("change", onChange);
      else if (mq.addListener) mq.addListener(onChange);
    } catch (e) {}
  }

  global.PcatTheme = {
    KEY: KEY,
    getPref: getPref,
    setPref: setPref,
    apply: apply,
    applyBackground: applyBackground,
    cycle: cycle,
    isDark: function () {
      return document.documentElement.classList.contains("dark");
    },
    systemDark: systemDark,
  };
})(window);
