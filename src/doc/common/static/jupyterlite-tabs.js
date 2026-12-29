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

  function iframeIsSameOrigin(iframe) {
    try {
      const url = new URL(iframe.src, window.location.href);
      return url.origin === window.location.origin;
    } catch (e) {
      return false;
    }
  }

  function prepareCrossOriginReadyMessage(iframe) {
    if (iframe.dataset.jupyterliteReadySignal) {
      return;
    }
    if (iframeIsSameOrigin(iframe)) {
      return;
    }
    let url;
    try {
      url = new URL(iframe.src, window.location.href);
    } catch (e) {
      return;
    }
    const codes = url.searchParams.getAll("code");
    if (!codes.length) {
      return;
    }
    // A cross-origin iframe cannot be inspected from this page.  Prepend an
    // invisible Javascript display to the first cell so that the REPL posts a
    // message to the parent when the kernel starts executing the cells.
    const signal = (
      "try:\n" +
      "    from IPython.display import Javascript as _JupyterLiteJavascript\n" +
      "    display(_JupyterLiteJavascript(\"window.parent.postMessage(" +
      "{type: 'jupyterlite-ready'}, '*')\"))\n" +
      "except Exception:\n" +
      "    pass\n"
    );
    codes[0] = signal + codes[0];
    url.searchParams.delete("code");
    codes.forEach(function (code) {
      url.searchParams.append("code", code);
    });
    iframe.src = url.href;
    iframe.dataset.jupyterliteReadySignal = "true";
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
  }

  function checkLoading() {
    document.querySelectorAll(
      ".jupyterlite-shared-iframe-container.jupyterlite-loading"
    ).forEach(function (container) {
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
      iframe.addEventListener("load", checkLoading);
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

  function onReadyMessage(event) {
    if (!event.data || event.data.type !== "jupyterlite-ready") {
      return;
    }
    document.querySelectorAll(
      ".jupyterlite-shared-iframe-container"
    ).forEach(function (container) {
      const iframe = container.querySelector("iframe");
      if (iframe && event.source === iframe.contentWindow) {
        markReady(container);
      }
    });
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
      prepareCrossOriginReadyMessage(iframe);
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

  function decodeBase64Text(encoded) {
    if (!encoded) {
      return "";
    }
    const binary = window.atob(encoded);
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i++) {
      bytes[i] = binary.charCodeAt(i);
    }
    return new TextDecoder().decode(bytes);
  }

  function encodeBase64Text(text) {
    const bytes = new TextEncoder().encode(text);
    let binary = "";
    for (let i = 0; i < bytes.length; i += 0x8000) {
      binary += String.fromCharCode.apply(
        null, bytes.subarray(i, i + 0x8000));
    }
    return window.btoa(binary);
  }

  function makeCellId() {
    if (window.crypto && typeof window.crypto.randomUUID === "function") {
      return window.crypto.randomUUID();
    }
    return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(
      /[xy]/g, function (c) {
        const r = Math.random() * 16 | 0;
        const v = c === "x" ? r : (r & 0x3 | 0x8);
        return v.toString(16);
      });
  }

  function makeNotebook(preamble, cells, kernel) {
    const makeCell = function (source) {
      return {
        cell_type: "code",
        execution_count: null,
        id: makeCellId(),
        metadata: {},
        outputs: [],
        source: source
      };
    };
    const notebookCells = [];
    if (preamble) {
      notebookCells.push(makeCell(preamble));
    }
    cells.forEach(function (source) {
      notebookCells.push(makeCell(source));
    });
    return {
      cells: notebookCells,
      metadata: {
        kernelspec: {
          display_name: kernel === "xpython" ? "Python 3 (XPython)" : kernel,
          language: "python",
          name: kernel
        },
        language_info: {
          name: "python"
        }
      },
      nbformat: 4,
      nbformat_minor: 5
    };
  }

  function notebookForPlaceholder(placeholder) {
    const group = placeholder.dataset.jupyterliteGroup;
    const container = document.querySelector(
      '.jupyterlite-shared-iframe-container[data-jupyterlite-group="' +
        group + '"]');
    if (!container) {
      return null;
    }
    const iframe = container.querySelector("iframe");
    if (!iframe) {
      return null;
    }
    let iframeUrl;
    try {
      iframeUrl = new URL(iframe.src, window.location.href);
    } catch (e) {
      return null;
    }
    const codes = iframeUrl.searchParams.getAll("code");
    // The first code parameter is the REPL preamble; the remaining cells are
    // all example cells of the documented object, with empty cells separating
    // the example blocks.  Open the same cells as the embedded REPL runs.
    const cells = codes.slice(1);
    const preamble = decodeBase64Text(
      container.dataset.jupyterliteNotebookPreamble || "");
    const kernel = iframeUrl.searchParams.get("kernel") || "xpython";
    return {
      labUrl: new URL("../lab/", iframeUrl),
      notebook: makeNotebook(preamble, cells, kernel)
    };
  }

  const deploymentInfoCache = {};

  function deploymentInfoForLab(labUrl) {
    const key = labUrl.origin + labUrl.pathname;
    if (!(key in deploymentInfoCache)) {
      deploymentInfoCache[key] = (async function () {
        let config = {};
        try {
          const response = await window.fetch(
            new URL("../jupyter-lite.json", labUrl),
            { credentials: "same-origin" });
          if (response.ok) {
            const data = await response.json();
            config = data["jupyter-config-data"] || {};
          }
        } catch (e) {
          config = {};
        }
        const extensions = config.federated_extensions || [];
        const hasOpenUrl = extensions.some(function (extension) {
          return extension && extension.name ===
            "jupyterlab-open-url-parameter";
        });
        let storageName = config.contentsStorageName;
        if (!storageName) {
          const baseUrl = new URL(
            config.baseUrl || "./", new URL("../", labUrl)).pathname;
          storageName = "JupyterLite Storage - " + baseUrl;
        }
        return { hasOpenUrl: hasOpenUrl, storageName: storageName };
      })();
    }
    return deploymentInfoCache[key];
  }

  function openExistingDatabase(name) {
    return new Promise(function (resolve, reject) {
      let aborted = false;
      let request;
      try {
        request = window.indexedDB.open(name);
      } catch (e) {
        reject(e);
        return;
      }
      request.onupgradeneeded = function () {
        aborted = true;
        try {
          request.transaction.abort();
        } catch (e) {
          // ignore
        }
      };
      request.onerror = function () {
        if (aborted) {
          resolve(null);
        } else {
          reject(request.error);
        }
      };
      request.onsuccess = function () {
        const db = request.result;
        if (aborted || !db.objectStoreNames.contains("files")) {
          db.close();
          resolve(null);
        } else {
          resolve(db);
        }
      };
    });
  }

  async function waitForDatabase(name, timeout) {
    const deadline = Date.now() + timeout;
    for (;;) {
      const db = await openExistingDatabase(name);
      if (db) {
        return db;
      }
      if (Date.now() >= deadline) {
        return null;
      }
      await new Promise(function (resolve) {
        window.setTimeout(resolve, 100);
      });
    }
  }

  async function writeNotebookToStorage(storageName, filename, notebook) {
    const db = await waitForDatabase(storageName, 30000);
    if (!db) {
      throw new Error("JupyterLite storage is not available");
    }
    try {
      const now = new Date().toISOString();
      const size = new TextEncoder().encode(
        JSON.stringify(notebook)).length;
      const record = {
        name: filename,
        path: filename,
        last_modified: now,
        created: now,
        format: "json",
        mimetype: "application/json",
        content: notebook,
        size: size,
        writable: true,
        type: "notebook"
      };
      await new Promise(function (resolve, reject) {
        const transaction = db.transaction("files", "readwrite");
        transaction.objectStore("files").put(record, filename);
        transaction.oncomplete = function () {
          resolve();
        };
        transaction.onerror = function () {
          reject(transaction.error);
        };
        transaction.onabort = function () {
          reject(transaction.error || new Error("aborted"));
        };
      });
    } finally {
      db.close();
    }
  }

  function uniqueNotebookName() {
    let suffix;
    if (window.crypto && window.crypto.getRandomValues) {
      const values = new Uint32Array(1);
      window.crypto.getRandomValues(values);
      suffix = values[0].toString(36);
    } else {
      suffix = Math.floor(Math.random() * 0xffffffff).toString(36);
    }
    return "passagemath-example-" + Date.now().toString(36) +
      "-" + suffix + ".ipynb";
  }

  function openNotebookInLab(placeholder) {
    const info = notebookForPlaceholder(placeholder);
    if (!info) {
      return;
    }
    const filename = uniqueNotebookName();
    const encoded = encodeBase64Text(JSON.stringify(info.notebook));
    const dataUrl =
      "data:application/x-ipynb+json;base64," + encoded + "#/" + filename;
    const fromUrl = new URL(info.labUrl.href);
    fromUrl.searchParams.set("fromURL", dataUrl);
    if (info.labUrl.origin !== window.location.origin) {
      window.open(fromUrl.href, "_blank", "noopener");
      return;
    }
    // Open the tab synchronously, while the click is still a user gesture.
    const win = window.open("about:blank", "_blank");
    if (win) {
      try {
        win.opener = null;
        win.document.title = "Opening notebook\u2026";
        win.document.body.textContent =
          "Opening notebook in JupyterLite Lab\u2026";
      } catch (e) {
        // ignore
      }
    }
    const showFromUrl = function () {
      if (win) {
        win.location.replace(fromUrl.href);
      } else {
        window.open(fromUrl.href, "_blank");
      }
    };
    deploymentInfoForLab(info.labUrl).then(function (deployment) {
      if (deployment.hasOpenUrl) {
        // The deployment accepts the notebook contents in the fromURL
        // parameter and uploads them as a new notebook.
        showFromUrl();
        return;
      }
      // Older deployments only open files that already exist in the
      // deployment's browser storage.  Add the notebook to that storage
      // (which the embedded REPL of the same origin has initialized).
      writeNotebookToStorage(
        deployment.storageName, filename, info.notebook).then(
        function () {
          const url = new URL(info.labUrl.href);
          url.searchParams.set("path", filename);
          if (win) {
            win.location.replace(url.href);
          } else {
            window.open(url.href, "_blank");
          }
        },
        showFromUrl);
    }, showFromUrl);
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
    document.querySelectorAll(".jupyterlite-open-lab-button").forEach(
      function (button) {
        button.addEventListener("click", function (event) {
          event.preventDefault();
          const tabContent = button.closest(".tab-content");
          const placeholder = tabContent && tabContent.querySelector(
            ".jupyterlite-iframe-placeholder");
          if (placeholder) {
            openNotebookInLab(placeholder);
          }
        });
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
    scheduleUpdate();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
  window.addEventListener("load", scheduleUpdate);
  window.addEventListener("message", onReadyMessage);
  window.addEventListener("resize", scheduleUpdate);
  window.addEventListener("scroll", scheduleUpdate, { passive: true });
  document.addEventListener("scroll", scheduleUpdate, { passive: true, capture: true });
  document.addEventListener("change", scheduleUpdate);
})();
