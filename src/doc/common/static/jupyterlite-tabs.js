/*
 * Position the shared JupyterLite iframe over the placeholder of the
 * currently visible JupyterLite tab.
 *
 * Each documented object (function, method, class, module) has one shared
 * iframe so that all example blocks of that object run in the same kernel and
 * share state.  Sphinx inline tabs keep inactive tab contents hidden; the
 * iframe is kept outside of the tab contents and positioned over the active
 * placeholder, so hiding and showing tabs does not reload the iframe.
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
      };
    });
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
  window.addEventListener("resize", scheduleUpdate);
  window.addEventListener("scroll", scheduleUpdate, { passive: true });
  document.addEventListener("scroll", scheduleUpdate, { passive: true, capture: true });
  document.addEventListener("change", scheduleUpdate);
})();
