/*
 * Position the shared JupyterLite iframe over the placeholder of the
 * currently visible JupyterLite tab.
 *
 * Each documented object (function, method, class, module) has one shared
 * iframe so that all example blocks of that object run in the same kernel and
 * share state.  Sphinx inline tabs keep inactive tab contents hidden; the
 * iframe is kept outside of the tab contents and positioned over the active
 * placeholder, so hiding and showing tabs does not reload the iframe.
 *
 * Each placeholder records the index of the first cell of its example block.
 * Clicking a JupyterLite tab scrolls the console of a same-origin iframe to
 * that cell (a cross-origin iframe cannot be scrolled from here).
 *
 * Until the code cells have been mounted, the shared iframe is covered by a
 * loading overlay showing the current phase, the number and total size of the
 * kernel packages (from the deployment's xeus_env.json, when available), and
 * the elapsed time.
 */
(function () {
  function update() {
    const displayed = [];
    document.querySelectorAll(".jupyterlite-shared-iframe-container").forEach(
      function (container) {
        const group = container.dataset.jupyterliteGroup;
        const placeholders = document.querySelectorAll(
          '.jupyterlite-iframe-placeholder[data-jupyterlite-group="' + group + '"]'
        );
        let rect = null;
        let shown = null;
        for (const placeholder of placeholders) {
          const r = placeholder.getBoundingClientRect();
          if (r.width > 0 && r.height > 0) {
            rect = r;
            shown = placeholder;
            break;
          }
        }
        if (!rect) {
          container.style.display = "none";
          return;
        }
        // The iframe is not inside the tab set, so while the pointer is over
        // the REPL the tab set is not hovered; mark the tab set whose
        // placeholder the iframe covers so that its tab labels stay visible
        // (custom-tabs.css).
        const tabSet = shown.closest(".tab-set");
        if (tabSet) {
          displayed.push(tabSet);
        }
        // While the kernel environment is still installing, cover the
        // iframe with a loading indicator so the click gives immediate
        // feedback.  A cross-origin iframe cannot be inspected; its loading
        // indicator is removed when the iframe document has loaded.
        if (container.dataset.jupyterliteReady !== "true") {
          showLoading(container);
        }
        container.style.display = "block";
        container.style.position = "fixed";
        container.style.left = rect.left + "px";
        container.style.top = rect.top + "px";
        container.style.width = rect.width + "px";
        container.style.height = rect.height + "px";
        container.style.zIndex = "10";
      }
    );
    document.querySelectorAll(".jupyterlite-displayed").forEach(
      function (tabSet) {
        if (!displayed.includes(tabSet)) {
          tabSet.classList.remove("jupyterlite-displayed");
        }
      }
    );
    displayed.forEach(function (tabSet) {
      tabSet.classList.add("jupyterlite-displayed");
    });
  }

  function scheduleUpdate() {
    window.requestAnimationFrame(update);
  }

  let loadingTimer = null;
  const environmentInfoCache = {};
  let syncedTheme = null;

  function iframeIsSameOrigin(iframe) {
    try {
      const url = new URL(iframe.src, window.location.href);
      return url.origin === window.location.origin;
    } catch (e) {
      return false;
    }
  }

  // The Sage documentation uses the furo theme, which stores its mode
  // ("auto", "light", or "dark") as ``data-theme`` on the body.  Resolve it
  // to one of the light/dark themes shipped with JupyterLite.
  function currentThemeName() {
    const mode = document.body && document.body.dataset.theme;
    if (mode === "dark") {
      return "JupyterLab Dark";
    }
    if (mode === "light") {
      return "JupyterLab Light";
    }
    if (window.matchMedia
        && window.matchMedia("(prefers-color-scheme: dark)").matches) {
      return "JupyterLab Dark";
    }
    return "JupyterLab Light";
  }

  // Switch the theme of a JupyterLite document.  JupyterLab sets the theme
  // by loading the theme extension's stylesheet and recording the theme on
  // the body; do the same here.  This function must be self-contained: its
  // source is also embedded into cross-origin iframes (bridgePythonCode).
  function applyThemeToDocument(doc, theme) {
    if (!doc || !doc.body || !theme) {
      return false;
    }
    const dark = /dark|night|black/i.test(theme);
    const links = Array.prototype.filter.call(
      doc.querySelectorAll('link[rel="stylesheet"]'),
      function (link) {
        return /theme-(light|dark)/.test(link.href)
          && /-extension\/index\.css([?#]|$)/.test(link.href);
      }
    );
    const updateBody = function () {
      doc.body.dataset.jpThemeLight = dark ? "false" : "true";
      doc.body.dataset.jpThemeName = theme;
      doc.body.style.colorScheme = dark ? "dark" : "light";
    };
    if (!links.length) {
      // The theme stylesheet has not been loaded yet; try again later.
      return false;
    }
    doc.__jupyterliteThemeTarget = theme;
    const currentLink = links[0];
    const targetHref = currentLink.href.replace(
      /theme-(light|dark)(-high-contrast)?-extension/,
      dark ? "theme-dark-extension" : "theme-light-extension");
    if (targetHref === currentLink.href) {
      if (!currentLink.sheet) {
        // The stylesheet is still loading.
        return true;
      }
      links.forEach(function (link) {
        if (link !== currentLink) {
          link.remove();
        }
      });
      updateBody();
      return true;
    }
    for (let i = 0; i < links.length; i++) {
      if (links[i].href === targetHref) {
        // A switch to the target theme is already in progress.
        return true;
      }
    }
    const link = doc.createElement("link");
    link.rel = "stylesheet";
    link.type = "text/css";
    link.href = targetHref;
    link.addEventListener("load", function () {
      if (!link.parentNode || doc.__jupyterliteThemeTarget !== theme) {
        return;
      }
      Array.prototype.forEach.call(
        doc.querySelectorAll('link[rel="stylesheet"]'),
        function (other) {
          if (other !== link
              && /theme-(light|dark)/.test(other.href)
              && /-extension\/index\.css([?#]|$)/.test(other.href)) {
            other.remove();
          }
        });
      updateBody();
    });
    link.addEventListener("error", function () {
      link.remove();
    });
    doc.body.appendChild(link);
    return true;
  }

  function applyThemeToSameOriginIframe(iframe, theme) {
    if (!iframeIsSameOrigin(iframe)) {
      return false;
    }
    let doc = null;
    try {
      doc = iframe.contentDocument;
    } catch (e) {
      return false;
    }
    if (!doc || !doc.body) {
      return false;
    }
    try {
      return applyThemeToDocument(doc, theme);
    } catch (e) {
      return false;
    }
  }

  function applyThemeToIframe(iframe, theme) {
    if (iframeIsSameOrigin(iframe)) {
      return applyThemeToSameOriginIframe(iframe, theme);
    }
    try {
      iframe.contentWindow.postMessage(
        { type: "jupyterlite-theme", theme: theme }, "*");
      return true;
    } catch (e) {
      return false;
    }
  }

  function syncTheme() {
    const theme = currentThemeName();
    if (theme === syncedTheme) {
      return;
    }
    syncedTheme = theme;
    document.querySelectorAll(".jupyterlite-shared-iframe-container").forEach(
      function (container) {
        const iframe = container.querySelector("iframe");
        if (!iframe || !iframe.dataset.jupyterliteBridgePrepared) {
          return;
        }
        applyThemeToIframe(iframe, theme);
      }
    );
  }

  function ensureThemeApplied(container) {
    const iframe = container.querySelector("iframe");
    if (!iframe || !iframe.dataset.jupyterliteBridgePrepared) {
      return;
    }
    if (iframeIsSameOrigin(iframe)) {
      applyThemeToSameOriginIframe(iframe, currentThemeName());
    }
  }

  // Python code that runs a small script in a cross-origin REPLite page.
  // The page cannot be accessed from here, and JupyterLite does not expose
  // its theme manager unless ``exposeAppInBrowser`` is configured, so the
  // script listens for the theme messages from this page and switches the
  // theme stylesheet itself.
  function bridgePythonCode() {
    const script = (
      "(function () {\n" +
      "  var applyTheme = " + applyThemeToDocument.toString() + ";\n" +
      "  window.addEventListener('message', function (event) {\n" +
      "    var data = event.data;\n" +
      "    if (data && data.type === 'jupyterlite-theme'\n" +
      "        && typeof data.theme === 'string') {\n" +
      "      applyTheme(document, data.theme);\n" +
      "    }\n" +
      "  });\n" +
      "  try {\n" +
      "    window.parent.postMessage({type: 'jupyterlite-ready'}, '*');\n" +
      "    window.parent.postMessage(" +
      "{type: 'jupyterlite-theme-request'}, '*');\n" +
      "  } catch (e) {}\n" +
      "})();"
    );
    return (
      "try:\n" +
      "    from IPython.display import Javascript as _JupyterLiteJavascript\n" +
      "    display(_JupyterLiteJavascript(" +
      JSON.stringify(script) + "))\n" +
      "except Exception:\n" +
      "    pass\n"
    );
  }

  function prepareIframe(iframe) {
    if (iframe.dataset.jupyterliteBridgePrepared) {
      return;
    }
    let url;
    try {
      url = new URL(iframe.src, window.location.href);
    } catch (e) {
      return;
    }
    const sameOrigin = iframeIsSameOrigin(iframe);
    const theme = currentThemeName();
    // REPLite applies the ``theme`` query parameter before rendering.  A
    // same-origin iframe is kept in sync by applyThemeToDocument, which can
    // access its document directly.
    url.searchParams.set("theme", theme);
    if (!sameOrigin) {
      const codes = url.searchParams.getAll("code");
      if (codes.length) {
        // A cross-origin iframe cannot be inspected from this page.  Prepend
        // an invisible Javascript display to the first cell so that the REPL
        // installs the theme listener and posts a message to the parent when
        // the kernel starts executing the cells.
        codes[0] = bridgePythonCode() + codes[0];
        url.searchParams.delete("code");
        codes.forEach(function (code) {
          url.searchParams.append("code", code);
        });
        iframe.dataset.jupyterliteReadySignal = "true";
      }
    }
    if (iframe.src !== url.href) {
      iframe.src = url.href;
    }
    iframe.dataset.jupyterliteBridgePrepared = "true";
  }

  function frameDocument(container) {
    const iframe = container.querySelector("iframe");
    if (!iframe) {
      return null;
    }
    try {
      return iframe.contentDocument || null;
    } catch (e) {
      return null;
    }
  }

  function consolePresent(container) {
    const doc = frameDocument(container);
    return !!(doc && doc.querySelector(".jp-CodeConsole-content"));
  }

  function frameReady(container) {
    const doc = frameDocument(container);
    if (!doc) {
      return false;
    }
    const content = doc.querySelector(".jp-CodeConsole-content");
    if (!content) {
      return false;
    }
    const cells = content.querySelectorAll(".jp-Console-cell");
    const expected = parseInt(
      container.dataset.jupyterliteCellCount || "0", 10);
    if (expected > 0 && cells.length < expected) {
      return false;
    }
    return cells.length > 0;
  }

  function formatBytes(bytes) {
    if (!(bytes > 0)) {
      return "";
    }
    if (bytes < 1e6) {
      return Math.round(bytes / 1e3) + " KB";
    }
    return (bytes / 1e6).toFixed(1) + " MB";
  }

  function formatElapsed(seconds) {
    if (seconds < 60) {
      return seconds + " s";
    }
    const minutes = Math.floor(seconds / 60);
    const remainder = seconds % 60;
    return minutes + " min " + (remainder < 10 ? "0" : "") + remainder + " s";
  }

  function fetchEnvironmentInfo(container) {
    const iframe = container.querySelector("iframe");
    if (!iframe) {
      return Promise.resolve(null);
    }
    let base;
    let kernel;
    try {
      const url = new URL(iframe.src, window.location.href);
      base = new URL("../", url).href;
      kernel = url.searchParams.get("kernel");
    } catch (e) {
      return Promise.resolve(null);
    }
    const key = base + "|" + (kernel || "");
    if (key in environmentInfoCache) {
      return environmentInfoCache[key];
    }
    const promise = (async function () {
      try {
        let envName = null;
        const kernelsResponse = await window.fetch(
          base + "xeus/kernels.json", { credentials: "same-origin" });
        if (kernelsResponse.ok) {
          const kernels = await kernelsResponse.json();
          const entry = (Array.isArray(kernels) ? kernels : []).find(
            function (item) {
              return !kernel || item.kernel === kernel;
            });
          if (entry && entry.env_name) {
            envName = entry.env_name;
          }
        }
        if (!envName) {
          return null;
        }
        const envResponse = await window.fetch(
          base + "xeus/" + encodeURIComponent(envName) + "/xeus_env.json",
          { credentials: "same-origin" });
        if (!envResponse.ok) {
          return null;
        }
        const env = await envResponse.json();
        const lock = env && env.lock;
        if (!lock) {
          return null;
        }
        let count = 0;
        let bytes = 0;
        [lock.packages, lock.pipPackages].forEach(function (packages) {
          if (!packages) {
            return;
          }
          Object.keys(packages).forEach(function (name) {
            count += 1;
            const size = packages[name] && packages[name].size;
            if (typeof size === "number") {
              bytes += size;
            }
          });
        });
        if (!count) {
          return null;
        }
        return { count: count, bytes: bytes };
      } catch (e) {
        return null;
      }
    })();
    environmentInfoCache[key] = promise;
    return promise;
  }

  function updateLoadingText(container) {
    if (!container.classList.contains("jupyterlite-loading")) {
      return;
    }
    const indicator = container._jupyterliteLoadingIndicator;
    if (!indicator) {
      return;
    }
    const packagePhase = consolePresent(container) ||
      !!container._jupyterliteCrossOriginLoaded;
    const info = container._jupyterliteLoadingInfo;
    let phaseText;
    if (packagePhase) {
      if (info && info.count) {
        let size = formatBytes(info.bytes);
        phaseText = "Downloading and unpacking " + info.count + " packages" +
          (size ? " (" + size + ")" : "") + "\u2026";
      } else {
        phaseText = "Downloading and unpacking kernel packages\u2026";
      }
    } else {
      phaseText = "Loading JupyterLite\u2026";
    }
    if (container._jupyterliteLoadingPhaseText !== phaseText) {
      container._jupyterliteLoadingPhaseText = phaseText;
      indicator.phase.textContent = phaseText;
    }
    const elapsed = Math.max(0, Math.floor(
      (Date.now() - container._jupyterliteLoadingStart) / 1000));
    if (container._jupyterliteLoadingElapsed !== elapsed) {
      container._jupyterliteLoadingElapsed = elapsed;
      indicator.elapsed.textContent =
        "Elapsed " + formatElapsed(elapsed);
    }
  }

  function markReady(container) {
    container.dataset.jupyterliteReady = "true";
    container.classList.remove("jupyterlite-loading");
    container.removeAttribute("aria-busy");
    if (container._jupyterliteReadyFallbackTimer) {
      window.clearTimeout(container._jupyterliteReadyFallbackTimer);
      delete container._jupyterliteReadyFallbackTimer;
    }
    if (loadingTimer && !document.querySelector(
        ".jupyterlite-shared-iframe-container.jupyterlite-loading")) {
      window.clearInterval(loadingTimer);
      loadingTimer = null;
    }
    ensureThemeApplied(container);
  }

  function checkLoading() {
    document.querySelectorAll(
      ".jupyterlite-shared-iframe-container.jupyterlite-loading"
    ).forEach(function (container) {
      ensureThemeApplied(container);
      if (frameReady(container)) {
        markReady(container);
      } else {
        updateLoadingText(container);
      }
    });
    if (loadingTimer && !document.querySelector(
        ".jupyterlite-shared-iframe-container.jupyterlite-loading")) {
      window.clearInterval(loadingTimer);
      loadingTimer = null;
    }
  }

  function prepareLoadingListener(container) {
    if (container._jupyterliteLoadListener) {
      return;
    }
    container._jupyterliteLoadListener = true;
    const iframe = container.querySelector("iframe");
    if (!iframe) {
      return;
    }
    if (iframeIsSameOrigin(iframe)) {
      iframe.addEventListener("load", function () {
        ensureThemeApplied(container);
        checkLoading();
      });
    } else {
      iframe.addEventListener("load", function () {
        container._jupyterliteCrossOriginLoaded = true;
        if (iframe.dataset.jupyterliteReadySignal) {
          updateLoadingText(container);
        } else {
          // No ready signal could be injected; reveal the iframe once its
          // document has loaded as a fallback.
          markReady(container);
        }
      });
    }
  }

  function onJupyterLiteMessage(event) {
    const data = event.data;
    if (!data || typeof data !== "object") {
      return;
    }
    if (data.type === "jupyterlite-ready") {
      document.querySelectorAll(
        ".jupyterlite-shared-iframe-container"
      ).forEach(function (container) {
        const iframe = container.querySelector("iframe");
        if (iframe && event.source === iframe.contentWindow) {
          markReady(container);
          applyThemeToIframe(iframe, currentThemeName());
        }
      });
    } else if (data.type === "jupyterlite-theme-request") {
      document.querySelectorAll(
        ".jupyterlite-shared-iframe-container"
      ).forEach(function (container) {
        const iframe = container.querySelector("iframe");
        if (iframe && event.source === iframe.contentWindow) {
          applyThemeToIframe(iframe, currentThemeName());
        }
      });
    }
  }

  function showLoading(container) {
    if (!container._jupyterliteLoadingIndicator) {
      const indicator = document.createElement("div");
      indicator.className = "jupyterlite-loading";
      const phase = document.createElement("div");
      phase.className = "jupyterlite-loading-phase";
      phase.setAttribute("role", "status");
      phase.setAttribute("aria-live", "polite");
      phase.textContent = "Loading JupyterLite\u2026";
      const progress = document.createElement("div");
      progress.className = "jupyterlite-loading-progress";
      progress.setAttribute("role", "progressbar");
      progress.setAttribute("aria-label", "Loading JupyterLite");
      const bar = document.createElement("div");
      bar.className = "jupyterlite-loading-bar";
      bar.setAttribute("aria-hidden", "true");
      progress.appendChild(bar);
      const elapsed = document.createElement("div");
      elapsed.className = "jupyterlite-loading-elapsed";
      elapsed.textContent = "Elapsed 0 s";
      elapsed.setAttribute("aria-hidden", "true");
      indicator.appendChild(phase);
      indicator.appendChild(progress);
      indicator.appendChild(elapsed);
      container.appendChild(indicator);
      container._jupyterliteLoadingIndicator = {
        element: indicator,
        phase: phase,
        elapsed: elapsed
      };
    }
    const iframe = container.querySelector("iframe");
    if (iframe) {
      prepareIframe(iframe);
    }
    prepareLoadingListener(container);
    if (!container.classList.contains("jupyterlite-loading")) {
      container.classList.add("jupyterlite-loading");
      container.setAttribute("aria-busy", "true");
      container._jupyterliteLoadingStart = Date.now();
      container._jupyterliteLoadingPhaseText = null;
      container._jupyterliteLoadingElapsed = null;
      container._jupyterliteReadyFallbackTimer = window.setTimeout(
        function () {
          if (container.classList.contains("jupyterlite-loading")) {
            markReady(container);
          }
        }, 120000);
    }
    if (!container._jupyterliteLoadingInfoRequested) {
      container._jupyterliteLoadingInfoRequested = true;
      fetchEnvironmentInfo(container).then(function (info) {
        if (info) {
          container._jupyterliteLoadingInfo = info;
          updateLoadingText(container);
        }
      });
    }
    updateLoadingText(container);
    if (!loadingTimer) {
      loadingTimer = window.setInterval(checkLoading, 100);
    }
  }

  function cellPromptExecuted(cell) {
    const prompt = cell.querySelector(".jp-InputPrompt");
    if (!prompt) {
      return true;
    }
    return /\[\d+\]/.test(prompt.textContent);
  }

  function alignToTarget(container) {
    const target = container.dataset.jupyterliteTarget;
    if (target === undefined) {
      return true;
    }
    const iframe = container.querySelector("iframe");
    if (!iframe) {
      return false;
    }
    let iframeUrl;
    try {
      iframeUrl = new URL(iframe.src, window.location.href);
    } catch (e) {
      return true;
    }
    if (iframeUrl.origin !== window.location.origin) {
      // The console in a cross-origin iframe can only be scrolled from
      // inside the iframe.
      return true;
    }
    let doc;
    try {
      doc = iframe.contentDocument;
    } catch (e) {
      return true;
    }
    if (!doc) {
      return false;
    }
    const content = doc.querySelector(".jp-CodeConsole-content");
    if (!content) {
      return false;
    }
    const cells = content.querySelectorAll(".jp-Console-cell");
    const expected = parseInt(
      container.dataset.jupyterliteCellCount || "0", 10);
    const index = parseInt(target, 10) || 0;
    if ((expected && cells.length < expected) || cells.length <= index) {
      return false;
    }
    const cell = cells[index];
    const contentTop = content.getBoundingClientRect().top;
    const cellTop = cell.getBoundingClientRect().top;
    content.scrollTop += cellTop - contentTop;
    // Earlier cells can still add output and move the target cell; keep
    // aligning until the target cell itself has been executed.
    return cellPromptExecuted(cell);
  }

  function jumpWhenReady(container) {
    if (container._jupyterliteJumpTimer) {
      return;
    }
    if (alignToTarget(container)) {
      return;
    }
    const started = Date.now();
    container._jupyterliteJumpTimer = window.setInterval(function () {
      if (!container.isConnected
          || Date.now() - started > 120000
          || alignToTarget(container)) {
        window.clearInterval(container._jupyterliteJumpTimer);
        delete container._jupyterliteJumpTimer;
      }
    }, 200);
  }

  function init() {
    // The tabs.js of sphinx-inline-tabs activates all labels with the same
    // text on the whole page.  That is desirable for the Sage, Python and
    // Sage Live tabs, but each documented object shares a single JupyterLite
    // iframe, which can only be displayed in one of its example blocks at a
    // time.  Activate only the clicked JupyterLite tab and switch the other
    // example blocks of the same documented object back to their Sage tab.
    document.querySelectorAll("label.tab-label").forEach(function (label) {
      if (label.textContent.trim() !== "JupyterLite") {
        return;
      }
      label.onclick = function () {
        const input = document.getElementById(label.htmlFor);
        if (input) {
          input.checked = true;
        }
        const placeholder = label.nextElementSibling
          && label.nextElementSibling.querySelector(
            ".jupyterlite-iframe-placeholder");
        const container = placeholder && document.querySelector(
          '.jupyterlite-shared-iframe-container[data-jupyterlite-group="' +
            placeholder.dataset.jupyterliteGroup + '"]');
        if (placeholder) {
          const group = placeholder.dataset.jupyterliteGroup;
          document.querySelectorAll(
            '.jupyterlite-iframe-placeholder[data-jupyterlite-group="' +
              group + '"]'
          ).forEach(function (other) {
            if (other === placeholder) {
              return;
            }
            const otherContent = other.closest(".tab-content");
            const otherTabSet = otherContent && otherContent.closest(".tab-set");
            if (!otherTabSet) {
              return;
            }
            const otherLabel = otherContent.previousElementSibling;
            if (otherLabel && otherLabel.htmlFor) {
              const otherInput = document.getElementById(otherLabel.htmlFor);
              if (otherInput) {
                otherInput.checked = false;
              }
            }
            if (!otherTabSet.querySelector("input.tab-input:checked")) {
              const firstInput = otherTabSet.querySelector("input.tab-input");
              if (firstInput) {
                firstInput.checked = true;
              }
            }
          });
        }
        scheduleUpdate();
        if (container && placeholder.dataset.jupyterliteBlockStart !== undefined) {
          container.dataset.jupyterliteTarget =
            placeholder.dataset.jupyterliteBlockStart;
          jumpWhenReady(container);
        }
      };
    });
    document.querySelectorAll(".jupyterlite-shared-iframe-container").forEach(
      prepareLoadingListener
    );
    if (typeof ResizeObserver !== "undefined") {
      const observer = new ResizeObserver(scheduleUpdate);
      document.querySelectorAll(".jupyterlite-iframe-placeholder").forEach(
        function (el) {
          observer.observe(el);
        }
      );
    }
    if (window.MutationObserver && document.body) {
      const themeObserver = new MutationObserver(function (mutations) {
        for (const mutation of mutations) {
          if (mutation.type === "attributes"
              && mutation.attributeName === "data-theme") {
            syncTheme();
            return;
          }
        }
      });
      themeObserver.observe(document.body, {
        attributes: true,
        attributeFilter: ["data-theme"]
      });
    }
    if (window.matchMedia) {
      const colorScheme = window.matchMedia("(prefers-color-scheme: dark)");
      if (colorScheme.addEventListener) {
        colorScheme.addEventListener("change", syncTheme);
      } else if (colorScheme.addListener) {
        colorScheme.addListener(syncTheme);
      }
    }
    syncTheme();
    scheduleUpdate();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
  window.addEventListener("load", scheduleUpdate);
  window.addEventListener("message", onJupyterLiteMessage);
  window.addEventListener("resize", scheduleUpdate);
  window.addEventListener("scroll", scheduleUpdate, { passive: true });
  document.addEventListener("scroll", scheduleUpdate, { passive: true, capture: true });
  document.addEventListener("change", scheduleUpdate);
})();
