/* =====================================================================
   THREADMILL — Boll & Branch scroll indicator
   File: assets/threadmill-bb.js
   ---------------------------------------------------------------------
   Boll & Branch put a 2px line under every horizontal row of cards and
   under the product gallery: a full-width track in rgb(217,217,214)
   with a thumb in rgb(29,29,28) that slides as you swipe. The thumb's
   width is the visible fraction of the row, so it doubles as a "how
   much more is there" cue.

   It cannot be done with CSS alone. A browser scrollbar can be styled
   on Android but iOS Safari refuses to show one, and the theme's rows
   are Swiper sliders that move by transform rather than by scrolling,
   so there is no scrollbar to style in the first place. This reads the
   slider's own progress instead.

   Phones only (<=749px), matching threadmill-mobile.css.
   ===================================================================== */
(function () {
  "use strict";

  var MOBILE = "(max-width: 749px)";

  function makeTrack(afterEl) {
    if (!afterEl || !afterEl.parentNode) return null;
    if (afterEl.nextElementSibling &&
        afterEl.nextElementSibling.classList.contains("bb-progress")) {
      return afterEl.nextElementSibling;
    }
    var track = document.createElement("div");
    track.className = "bb-progress";
    var bar = document.createElement("div");
    bar.className = "bb-progress__bar";
    track.appendChild(bar);
    afterEl.parentNode.insertBefore(track, afterEl.nextSibling);
    return track;
  }

  /* Sized in percentages rather than pixels on purpose: the track is
     often inserted into a section that has not been laid out yet, so
     offsetWidth reads 0 and a pixel thumb would stay 0 wide until the
     slider next moved. Percentages need no measurement.
       thumb width  = visible fraction of the row
       thumb travel = the rest of the track, expressed in thumb-widths
                      because translateX(%) is relative to the element */
  function paint(track, fraction, progress) {
    var bar = track.firstElementChild;
    if (!bar) return;
    var f = Math.min(1, Math.max(0.001, fraction));
    if (f >= 0.999) {                      // nothing to scroll — no line
      track.style.display = "none";
      return;
    }
    track.style.display = "";
    bar.style.width = (f * 100) + "%";
    bar.style.transform = "translateX(" + (progress * (1 - f) / f * 100) + "%)";
  }

  /* --- Swiper-driven rows (most of the theme) --- */
  function attachSwiper(el) {
    var sw = el.swiper;
    if (!sw || el.dataset.bbProgress === "1") return;
    if (!sw.slides || sw.slides.length < 2) return;
    if (!el.offsetWidth) return;
    var track = makeTrack(el);
    if (!track) return;
    el.dataset.bbProgress = "1";

    var update = function () {
      var visible = sw.virtualSize ? sw.width / sw.virtualSize : 1;
      paint(track, Math.min(1, visible), Math.min(1, Math.max(0, sw.progress || 0)));
    };
    sw.on("progress", update);
    sw.on("setTranslate", update);
    sw.on("resize", update);
    update();
  }

  /* --- natively scrolling rows (colour tabs, review media) --- */
  function attachScroller(el) {
    if (el.dataset.bbProgress === "1") return;
    if (el.scrollWidth <= el.clientWidth + 8) return;
    var track = makeTrack(el);
    if (!track) return;
    el.dataset.bbProgress = "1";

    var update = function () {
      var max = el.scrollWidth - el.clientWidth;
      paint(track, el.clientWidth / el.scrollWidth, max > 0 ? el.scrollLeft / max : 0);
    };
    el.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
    update();
  }

  function scan() {
    if (!window.matchMedia(MOBILE).matches) return;
    // the viewer's "Before" mode turns the new design off; the
    // indicator is part of the new design, so it stands down too
    if (/[?&]v=before/.test(location.search)) return;
    var i, els;
    els = document.querySelectorAll(".swiper");
    for (i = 0; i < els.length; i++) attachSwiper(els[i]);
    els = document.querySelectorAll(
      ".holiday-colors__products, .holiday-colors__tabs, .jm-media-grid__container"
    );
    for (i = 0; i < els.length; i++) attachScroller(els[i]);
  }

  function start() {
    scan();
    // sliders initialise late and sections lazy-load, so keep looking
    // for a while, then stop rather than poll the page forever
    var tries = 0;
    var timer = setInterval(function () {
      scan();
      if (++tries > 20) clearInterval(timer);
    }, 500);
    if (window.MutationObserver) {
      new MutationObserver(function () { scan(); })
        .observe(document.body, { childList: true, subtree: true });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();
