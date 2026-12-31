/*
 * Place the tab labels of an example beside the paragraph before it when that
 * paragraph is very short -- typically a line that is just "EXAMPLES:".
 *
 * The labels are right-aligned and fade in while the pointer is over the
 * example (custom-tabs.css).  When the paragraph is a single very short line
 * -- possibly ending in a link or inline code -- they share its line: the
 * labels are raised onto the paragraph's line and the example moves up right
 * below the paragraph.  Otherwise the labels keep a row of their own above
 * the example.
 *
 * The widths are measured in the browser: they depend on the font and on the
 * viewport width.  The paragraph's text must stay well clear of the labels
 * and the labels must fit on one row.
 */
(function () {
  const MIN_TEXT_GAP = 1;  // in em of the paragraph text

  function update() {
    const tabSets = Array.from(
      document.querySelectorAll("p.with-sage-tab + .tab-set")
    );
    tabSets.forEach(function (tabSet) {
      tabSet.previousElementSibling.classList.remove("with-sage-tab-short");
      tabSet.style.removeProperty("--tab-label-height");
    });
    const short = [];
    tabSets.forEach(function (tabSet) {
      const paragraph = tabSet.previousElementSibling;
      const labels = Array.from(tabSet.children).filter(
        function (element) { return element.tagName === "LABEL"; }
      );
      if (!labels.length) {
        return;
      }
      const labelRects = labels.map(function (label) {
        return label.getBoundingClientRect();
      });
      if (labelRects.some(
        function (rect) { return Math.abs(rect.top - labelRects[0].top) > 1; }
      )) {
        return;  // the labels wrap on narrow screens
      }
      // The span includes the spacing between the labels.
      const labelsWidth = labelRects[labelRects.length - 1].right
        - labelRects[0].left;
      const range = document.createRange();
      range.selectNodeContents(paragraph);
      const rects = Array.from(range.getClientRects()).filter(
        function (rect) { return rect.width > 0 && rect.height > 0; }
      );
      if (!rects.length) {
        return;  // an empty paragraph
      }
      // A single line of text.  Inline elements (links, inline code) have their
      // own line boxes with slightly different tops and bottoms, so compare
      // the vertical centers of the rects: on one line they differ by a few
      // pixels, on two lines by the line height.
      const style = getComputedStyle(paragraph);
      const lineHeight = parseFloat(style.lineHeight)
        || 1.5 * parseFloat(style.fontSize);
      const centers = rects.map(function (rect) {
        return (rect.top + rect.bottom) / 2;
      });
      if (Math.max.apply(null, centers) - Math.min.apply(null, centers)
          > lineHeight / 2) {
        return;  // the paragraph wraps: it is not short
      }
      const textRight = Math.max.apply(
        null, rects.map(function (rect) { return rect.right; })
      );
      const box = paragraph.getBoundingClientRect();
      const textWidth = textRight - box.left;
      // The labels take the right part of the line; the text must stay in the
      // left half of the space left of them, with a gap of MIN_TEXT_GAP.
      const gap = MIN_TEXT_GAP * parseFloat(style.fontSize);
      if (textWidth > (box.width - labelsWidth) / 2
          || textRight + gap > box.right - labelsWidth) {
        return;
      }
      short.push([paragraph, tabSet, Math.max.apply(
        null, labelRects.map(function (rect) { return rect.height; })
      )]);
    });
    short.forEach(function (entry) {
      entry[1].style.setProperty("--tab-label-height", entry[2] + "px");
      entry[0].classList.add("with-sage-tab-short");
    });
  }

  let pending = false;

  function scheduleUpdate() {
    if (pending) {
      return;
    }
    pending = true;
    window.requestAnimationFrame(function () {
      pending = false;
      update();
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", scheduleUpdate);
  } else {
    scheduleUpdate();
  }
  window.addEventListener("load", scheduleUpdate);
  window.addEventListener("resize", scheduleUpdate);
})();
