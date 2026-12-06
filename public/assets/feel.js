/**
 * Board feel — one motion + haptic layer for the whole desk.
 *
 * New chrome inherits feedback by using shared classes (.btn, .pill, .status-btn,
 * .nav-item, .view-tab, .modal-bg, .drawer-bg, .toast, [data-feel], …). Do not
 * sprinkle navigator.vibrate or one-off transitions at call sites — extend this
 * file or the MOTION / SURFACE STYLE TABLES in board.css instead.
 * Layout rhythm and progressive help (.surface-note, phone shell) live in the
 * SURFACE / SHELL STYLE TABLE — not as one-off gaps in screen HTML.
 */
(function (root) {
  const PRESS_SEL = [
    ".btn",
    "button.pill",
    "button.notice-chip",
    ".status-btn",
    ".status-pop-btn",
    ".nav-item",
    "button.nav-group-h",
    ".view-tab",
    ".phone-menu-btn",
    ".drawer-x",
    ".toast-x",
    ".login-go",
    ".team-chip",
    ".ios-segment button",
    "[data-feel]",
  ].join(",");

  const PATTERNS = {
    tap: [10],
    select: [12],
    open: [14],
    close: [8],
    ok: [10, 40, 12],
    err: [28, 45, 28],
    notice: [70, 40, 90],
  };

  const EXIT_MS = 200;
  let bound = false;
  let lastPressAt = 0;

  function motionOk() {
    try {
      return !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    } catch (_) {
      return true;
    }
  }

  function hapticOk() {
    try {
      if (typeof navigator === "undefined" || typeof navigator.vibrate !== "function") return false;
      return window.matchMedia("(pointer: coarse)").matches || window.matchMedia("(hover: none)").matches;
    } catch (_) {
      return typeof navigator !== "undefined" && typeof navigator.vibrate === "function";
    }
  }

  function haptic(kind) {
    if (!hapticOk()) return false;
    const pattern = PATTERNS[kind] || PATTERNS.tap;
    try {
      return Boolean(navigator.vibrate(pattern));
    } catch (_) {
      return false;
    }
  }

  function pressTarget(node) {
    if (!node || node.nodeType !== 1) return null;
    const el = node.closest(PRESS_SEL);
    if (!el) return null;
    if (el.disabled || el.getAttribute("aria-disabled") === "true") return null;
    if (el.classList.contains("is-busy")) return null;
    return el;
  }

  function onPointerDown(e) {
    if (e.pointerType === "mouse" && e.button !== 0) return;
    // Mouse desktops get CSS :active only — haptic is for touch / coarse pointers.
    if (e.pointerType === "mouse" && !window.matchMedia("(pointer: coarse)").matches) return;
    const el = pressTarget(e.target);
    if (!el) return;
    const now = Date.now();
    if (now - lastPressAt < 35) return;
    lastPressAt = now;
    haptic("tap");
  }

  function bindPress() {
    if (bound) return;
    bound = true;
    document.addEventListener("pointerdown", onPointerDown, { passive: true, capture: true });
  }

  function markIn(el) {
    if (!el) return;
    el.classList.remove("feel-out");
    if (motionOk()) el.classList.add("feel-in");
  }

  function open(el, kind) {
    if (!el) return;
    el.classList.add("show");
    markIn(el);
    // kind === false → motion only (caller fires its own haptic, e.g. toast notify)
    if (kind !== false) haptic(kind || "open");
  }

  function close(el, kind) {
    if (!el || !el.classList.contains("show")) return Promise.resolve(false);
    if (kind !== false) haptic(kind || "close");
    if (!motionOk()) {
      el.classList.remove("show", "feel-in", "feel-out");
      return Promise.resolve(true);
    }
    el.classList.remove("feel-in");
    el.classList.add("feel-out");
    return new Promise((resolve) => {
      let done = false;
      const finish = () => {
        if (done) return;
        done = true;
        el.classList.remove("show", "feel-in", "feel-out");
        resolve(true);
      };
      const timer = setTimeout(finish, EXIT_MS);
      el.addEventListener(
        "animationend",
        (ev) => {
          if (ev.target !== el && !el.contains(ev.target)) return;
          clearTimeout(timer);
          finish();
        },
        { once: true }
      );
    });
  }

  function notify(kind) {
    if (kind === "err" || kind === "error") return haptic("err");
    if (kind === "select") return haptic("select");
    if (kind === "notice") return haptic("notice");
    return haptic("ok");
  }

  function select() {
    haptic("select");
  }

  const Feel = {
    PRESS_SEL,
    PATTERNS,
    motionOk,
    hapticOk,
    haptic,
    tap: () => haptic("tap"),
    select,
    open,
    close,
    notify,
    bindPress,
  };

  root.Feel = Feel;
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bindPress, { once: true });
  } else {
    bindPress();
  }
})(typeof window !== "undefined" ? window : globalThis);
