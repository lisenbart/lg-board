/* =====================================================================
   LG CONTROLS · the board's own controls (one module) · v2 (fix17)
   ---------------------------------------------------------------------
   Replaces every browser-native control with the board's own, styled
   only by lg-style.css tokens:
     · <select>              → LG select (our menu)              [auto]
     · <input type=date>     → LG calendar (also input.showPicker) [auto]
     · <input type=number>   → no browser spinners (CSS) + optional stepper
     · checkbox              → LG checkbox / .lg-switch (CSS)
     · confirm()             → LG.confirm({...}) → Promise<boolean>
     · title="…"             → LG tooltip (data-tip)               [auto]
   The native element stays in the DOM as the source of truth (hidden),
   so app.js keeps reading .value and listening to "change" as before.
   ===================================================================== */
(function () {
  "use strict";
  if (window.LG && window.LG.__controls) return;
  const LG = (window.LG = window.LG || {});
  LG.__controls = true;

  const doc = document;
  const isPhone = () => doc.documentElement.classList.contains("phone-ui");
  const h = (tag, cls, text) => {
    const el = doc.createElement(tag);
    if (cls) el.className = cls;
    if (text != null) el.textContent = text;
    return el;
  };
  const CHEV =
    '<svg class="lg-chev" viewBox="0 0 16 16" aria-hidden="true"><path d="M4 6l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  const fire = (el, type) => el.dispatchEvent(new Event(type, { bubbles: true }));
  // the trigger takes the native element's footprint: full width if it was stretched, else at least its width
  function carrySize(src, btn) {
    const cs = getComputedStyle(src);
    const pw = src.parentElement ? src.parentElement.clientWidth : 0;
    if (cs.display === "block" || cs.width === "100%" || (pw && src.offsetWidth >= pw * 0.9)) btn.style.width = "100%";
    else if (src.offsetWidth) btn.style.minWidth = src.offsetWidth + "px";
    if (cs.flex && cs.flex !== "0 1 auto") btn.style.flex = cs.flex;
    if (cs.gridColumn && cs.gridColumn !== "auto") btn.style.gridColumn = cs.gridColumn;
  }

  /* ---------------- popover layer (one open at a time) ---------------- */
  let openPop = null;
  function closePop(restoreFocus) {
    if (!openPop) return;
    const { el, owner, onClose } = openPop;
    openPop = null;
    const finish = () => {
      el.remove();
      owner && owner.setAttribute("aria-expanded", "false");
      onClose && onClose();
      if (restoreFocus && owner) owner.focus({ preventScroll: true });
    };
    if (isPhone() && el.classList.contains("lg-sheet") && el.classList.contains("is-open") && LG.sheet) LG.sheet.close(el, finish);
    else finish();
  }
  function placePop(el, anchor) {
    const r = anchor.getBoundingClientRect();
    const vw = innerWidth, vh = innerHeight;
    el.style.minWidth = Math.max(r.width, 160) + "px";
    el.style.left = "0px"; el.style.top = "0px";
    const pr = el.getBoundingClientRect();
    let left = Math.min(Math.max(8, r.left), vw - pr.width - 8);
    let top = r.bottom + 6;
    if (top + pr.height > vh - 8 && r.top - pr.height - 6 > 8) top = r.top - pr.height - 6; // flip up
    top = Math.max(8, Math.min(top, vh - pr.height - 8));
    el.style.left = left + "px"; el.style.top = top + "px";
  }
  function showPop(el, owner, onClose) {
    closePop();
    el.classList.add("lg-pop");
    doc.body.appendChild(el);
    if (!(isPhone() && el.classList.contains("lg-sheet"))) placePop(el, owner);
    openPop = { el, owner, onClose };
    owner && owner.setAttribute("aria-expanded", "true");
  }
  doc.addEventListener("mousedown", (e) => {
    if (openPop && !openPop.el.contains(e.target) && !(openPop.owner && openPop.owner.contains(e.target))) closePop();
  }, true);
  addEventListener("resize", () => closePop());
  // Esc closes ONLY the open list / calendar. Window capture runs before any app.js listener,
  // so the task card (or a modal) under the popover stays open.
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && openPop) { e.preventDefault(); e.stopImmediatePropagation(); closePop(true); }
  }, true);
  doc.addEventListener("scroll", (e) => { if (openPop && !openPop.el.contains(e.target)) closePop(); }, true);

  /* ============================ SELECT ============================== */
  function labelOf(sel) {
    const o = sel.options[sel.selectedIndex];
    return o ? o.textContent.trim() : (sel.getAttribute("placeholder") || "—");
  }
  function isLightColor(c) {
    const m = /^#?([0-9a-f]{6})$/i.exec(String(c || "").trim());
    if (!m) return false;
    const n = parseInt(m[1], 16), r = n >> 16, g = (n >> 8) & 255, b = n & 255;
    return (0.299 * r + 0.587 * g + 0.114 * b) > 170;
  }
  function avatarOf(opt) {
    // options may carry data-av="Ю" data-color="#7ED4C2" (person pickers)
    if (!opt || !opt.dataset.av) return null;
    const a = h("span", "lg-av" + (isLightColor(opt.dataset.color) ? " is-light" : ""), opt.dataset.av);
    if (opt.dataset.color) a.style.background = opt.dataset.color;
    return a;
  }
  function syncSelect(sel) {
    const btn = sel.__lgBtn;
    if (!btn) return;
    const lab = btn.querySelector(".lg-sel-label");
    const txt = labelOf(sel);
    if (lab.__txt !== txt) {
      lab.__txt = txt;
      lab.replaceChildren();
      if (sel.hasAttribute("data-av-trigger")) { const av = avatarOf(sel.options[sel.selectedIndex]); if (av) lab.appendChild(av); }
      lab.appendChild(doc.createTextNode(txt));
    }
    btn.disabled = sel.disabled;
    btn.classList.toggle("is-placeholder", !sel.value && sel.selectedIndex <= 0 && !!sel.getAttribute("placeholder"));
  }
  function openSelect(sel) {
    if (sel.disabled) return;
    const btn = sel.__lgBtn;
    const menu = h("div", "lg-menu");
    menu.setAttribute("role", "listbox");
    const items = [];
    const addOpt = (opt) => {
      const it = h("div", "lg-mi");
      it.setAttribute("role", "option");
      if (opt.disabled) it.classList.add("is-disabled");
      if (opt.selected) { it.classList.add("is-on"); it.setAttribute("aria-selected", "true"); }
      const av = avatarOf(opt);
      if (av) it.appendChild(av);
      it.appendChild(h("span", "lg-mi-text", opt.textContent.trim()));
      if (opt.dataset.sub) it.appendChild(h("span", "lg-mi-sub", opt.dataset.sub));
      if (opt.selected) it.appendChild(h("span", "lg-mi-ck", "✓"));
      it.__opt = opt;
      it.addEventListener("click", () => choose(it));
      it.addEventListener("mousemove", () => focusItem(items.indexOf(it)));
      items.push(it);
      menu.appendChild(it);
    };
    [...sel.children].forEach((ch, i) => {
      if (ch.tagName === "OPTGROUP") {
        if (i > 0) menu.appendChild(h("div", "lg-msep"));
        menu.appendChild(h("div", "lg-mlab", ch.label));
        [...ch.children].forEach(addOpt);
      } else if (ch.tagName === "OPTION") {
        if (ch.dataset.sep === "before") menu.appendChild(h("div", "lg-msep"));
        if (ch.hidden) return;
        addOpt(ch);
      }
    });
    let cur = Math.max(0, items.findIndex((i) => i.__opt.selected));
    function focusItem(i) {
      if (i < 0 || i >= items.length) return;
      items.forEach((x) => x.classList.remove("is-hover"));
      cur = i;
      items[i].classList.add("is-hover");
      items[i].scrollIntoView({ block: "nearest" });
    }
    function choose(it) {
      if (it.__opt.disabled) return;
      const changed = sel.value !== it.__opt.value || !it.__opt.selected;
      it.__opt.selected = true;
      closePop(true);
      syncSelect(sel);
      if (changed) { fire(sel, "input"); fire(sel, "change"); }
    }
    let typed = "", typedAt = 0;
    menu.__key = (e) => {
      if (e.key === "ArrowDown") { e.preventDefault(); let i = cur + 1; while (items[i] && items[i].__opt.disabled) i++; focusItem(i); }
      else if (e.key === "ArrowUp") { e.preventDefault(); let i = cur - 1; while (items[i] && items[i].__opt.disabled) i--; focusItem(i); }
      else if (e.key === "Enter" || e.key === " ") { e.preventDefault(); items[cur] && choose(items[cur]); }
      else if (e.key === "Escape") { e.preventDefault(); closePop(true); }
      else if (e.key === "Tab") closePop();
      else if (e.key.length === 1) {
        const now = Date.now(); typed = now - typedAt > 700 ? e.key : typed + e.key; typedAt = now;
        const i = items.findIndex((x) => x.textContent.trim().toLowerCase().startsWith(typed.toLowerCase()));
        if (i >= 0) focusItem(i);
      }
    };
    if (isPhone()) {
      menu.classList.add("is-sheet", "lg-sheet");
      const grab = h("div", "lg-sheet-grab");
      grab.appendChild(h("i", "lg-sheet-bar"));
      const head = h("div", "lg-sheet-head");
      head.appendChild(h("b", "", sel.getAttribute("aria-label") || "Choose"));
      head.appendChild(h("span", "lg-sheet-hint", "swipe down to close"));
      const body = h("div", "lg-sheet-body");
      while (menu.firstChild) body.appendChild(menu.firstChild);
      menu.appendChild(grab);
      menu.appendChild(head);
      menu.appendChild(body);
      const cancel = h("button", "lg-sheet-cancel", "Cancel");
      cancel.type = "button";
      cancel.addEventListener("click", () => closePop(true));
      menu.appendChild(cancel);
      showPop(menu, btn);
      LG.sheet && LG.sheet.open(menu, { scroll: body, onClose: () => closePop(true) });
    } else {
      showPop(menu, btn);
    }
    focusItem(cur);
  }
  const nativeSelectPicker = HTMLSelectElement.prototype.showPicker;
  HTMLSelectElement.prototype.showPicker = function () {
    if (this.__lgBtn) return openSelect(this);
    return nativeSelectPicker && nativeSelectPicker.call(this);
  };
  function enhanceSelect(sel) {
    if (sel.__lgBtn || sel.multiple || sel.hasAttribute("data-lg-native") || sel.size > 1) return;
    const btn = h("button", "lg-sel");
    btn.type = "button";
    btn.setAttribute("aria-haspopup", "listbox");
    btn.setAttribute("aria-expanded", "false");
    if (sel.id) btn.setAttribute("data-for", sel.id);
    const aria = sel.getAttribute("aria-label") || sel.getAttribute("title");
    if (aria) btn.setAttribute("aria-label", aria);
    // old select classes are NOT copied (they carry the old native look); size comes from carrySize()
    btn.innerHTML = '<span class="lg-sel-label"></span>' + CHEV;
    carrySize(sel, btn);
    sel.classList.add("lg-native-hidden");
    sel.tabIndex = -1;
    sel.setAttribute("aria-hidden", "true");
    sel.after(btn);
    sel.__lgBtn = btn;
    btn.__lgSel = sel;
    sel.focus = (o) => btn.focus(o);
    btn.addEventListener("click", () => (openPop && openPop.owner === btn ? closePop() : openSelect(sel)));
    btn.addEventListener("keydown", (e) => {
      if (openPop && openPop.owner === btn && openPop.el.__key) return openPop.el.__key(e);
      if (["ArrowDown", "ArrowUp", "Enter", " "].includes(e.key)) { e.preventDefault(); openSelect(sel); }
    });
    sel.addEventListener("change", () => syncSelect(sel));
    new MutationObserver(() => syncSelect(sel)).observe(sel, { childList: true, subtree: true, attributes: true, characterData: true });
    syncSelect(sel);
  }

  /* ============================ CALENDAR ============================ */
  const MONTHS = ["January","February","March","April","May","June","July","August","September","October","November","December"];
  const pad = (n) => String(n).padStart(2, "0");
  const iso = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  const parseIso = (s) => { const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(s || ""); return m ? new Date(+m[1], +m[2] - 1, +m[3]) : null; };
  const short = (d) => `${d.getDate()} ${MONTHS[d.getMonth()].slice(0, 3)} ${d.getFullYear()}`;

  function openCalendar(anchor, value, onPick, opts = {}) {
    const today = new Date(); today.setHours(0, 0, 0, 0);
    let sel = parseIso(value);
    let view = new Date((sel || today).getFullYear(), (sel || today).getMonth(), 1);
    const cal = h("div", "lg-cal");
    cal.setAttribute("role", "dialog");
    function render() {
      cal.replaceChildren();
      const head = h("div", "lg-cal-h");
      const prev = h("button", "lg-cal-nav", "‹"); prev.type = "button"; prev.setAttribute("aria-label", "Previous month");
      const next = h("button", "lg-cal-nav", "›"); next.type = "button"; next.setAttribute("aria-label", "Next month");
      prev.onclick = () => { view.setMonth(view.getMonth() - 1); render(); };
      next.onclick = () => { view.setMonth(view.getMonth() + 1); render(); };
      head.append(prev, h("b", null, `${MONTHS[view.getMonth()]} ${view.getFullYear()}`), next);
      const grid = h("div", "lg-cal-g");
      ["Mo","Tu","We","Th","Fr","Sa","Su"].forEach((w) => grid.appendChild(h("div", "lg-cal-w", w)));
      const first = new Date(view);
      const offset = (first.getDay() + 6) % 7; // Monday first
      const start = new Date(first); start.setDate(1 - offset);
      for (let i = 0; i < 42; i++) {
        const d = new Date(start); d.setDate(start.getDate() + i);
        const b = h("button", "lg-cal-d", String(d.getDate())); b.type = "button";
        if (d.getMonth() !== view.getMonth()) b.classList.add("is-out");
        if ([0, 6].includes(d.getDay())) b.classList.add("is-we");
        if (+d === +today) b.classList.add("is-today");
        if (sel && +d === +sel) b.classList.add("is-on");
        const min = parseIso(opts.min), max = parseIso(opts.max);
        if ((min && d < min) || (max && d > max)) b.disabled = true;
        b.onclick = () => { closePop(true); onPick(iso(d)); };
        grid.appendChild(b);
        if (i === 34 && start.getMonth() !== view.getMonth() && new Date(start.getFullYear(), start.getMonth(), start.getDate() + 35).getMonth() !== view.getMonth()) break;
      }
      const foot = h("div", "lg-cal-f");
      const clear = h("button", "lg-btn lg-btn-quiet", "Clear"); clear.type = "button";
      const tbtn = h("button", "lg-btn lg-btn-secondary", "Today"); tbtn.type = "button";
      clear.onclick = () => { closePop(true); onPick(""); };
      tbtn.onclick = () => { closePop(true); onPick(iso(today)); };
      if (opts.required) clear.hidden = true;
      foot.append(clear, tbtn);
      cal.append(head, grid, foot);
    }
    render();
    cal.__key = (e) => { if (e.key === "Escape") { e.preventDefault(); closePop(true); } };
    showPop(cal, anchor);
  }
  LG.openCalendar = openCalendar;

  function syncDate(inp) {
    const btn = inp.__lgBtn; if (!btn) return;
    const d = parseIso(inp.value);
    btn.querySelector(".lg-sel-label").textContent = d ? short(d) : (inp.getAttribute("placeholder") || "Pick a date");
    btn.classList.toggle("is-placeholder", !d);
    btn.disabled = inp.disabled || inp.readOnly;
  }
  function pickInto(inp) {
    return (v) => { if (inp.value !== v) { inp.value = v; syncDate(inp); fire(inp, "input"); fire(inp, "change"); } };
  }
  // Code that calls input.showPicker() (e.g. the "+ Dead line" chip) gets our calendar
  const nativeShowPicker = HTMLInputElement.prototype.showPicker;
  HTMLInputElement.prototype.showPicker = function () {
    if (this.type === "date" && !this.hasAttribute("data-lg-native")) {
      const anchor = this.__lgBtn || this.closest("[data-date-anchor]") || doc.activeElement || this;
      const vis = anchor.getBoundingClientRect().width ? anchor : this.parentElement;
      return openCalendar(vis, this.value, pickInto(this), { min: this.min, max: this.max, required: this.required });
    }
    return nativeShowPicker && nativeShowPicker.call(this);
  };
  function enhanceDate(inp) {
    if (inp.__lgBtn || inp.hasAttribute("data-lg-native")) return;
    const btn = h("button", "lg-sel lg-date");
    btn.type = "button";
    btn.innerHTML = '<svg class="lg-cal-ico" viewBox="0 0 16 16" aria-hidden="true"><rect x="2.5" y="3.5" width="11" height="10" rx="2" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M2.5 6.5h11M5.5 2v3M10.5 2v3" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg><span class="lg-sel-label"></span>';
    carrySize(inp, btn);
    inp.classList.add("lg-native-hidden"); inp.tabIndex = -1; inp.setAttribute("aria-hidden", "true");
    inp.after(btn);
    inp.__lgBtn = btn;
    btn.addEventListener("click", () => openCalendar(btn, inp.value, pickInto(inp), { min: inp.min, max: inp.max, required: inp.required }));
    inp.addEventListener("change", () => syncDate(inp));
    new MutationObserver(() => syncDate(inp)).observe(inp, { attributes: true });
    syncDate(inp);
  }

  /* ============================ NUMBER ============================== */
  // Spinners are removed in CSS. Optional on any number/text input: data-stepper → − / + buttons, data-unit="h" (or "%", "$/h") → unit inside the field.
  function enhanceNumber(inp) {
    if (inp.__lgNum) return;
    inp.__lgNum = true;
    const unit = inp.dataset.unit, stepper = inp.hasAttribute("data-stepper");
    if (!unit && !stepper) return;
    const wrap = h("span", "lg-num" + (stepper ? " has-stepper" : ""));
    carrySize(inp, wrap);
    ["width", "display", "margin", "flex"].forEach((p) => inp.style.removeProperty(p)); // the wrapper owns the footprint now
    inp.before(wrap); wrap.appendChild(inp);
    if (unit) wrap.appendChild(h("span", "lg-num-u", unit));
    if (stepper) {
      const step = parseFloat(inp.step) || 1;
      const mk = (txt, dir) => {
        const b = h("button", "lg-num-stp", txt); b.type = "button"; b.tabIndex = -1;
        b.setAttribute("aria-label", dir > 0 ? "Increase" : "Decrease");
        b.onclick = () => {
          const min = inp.min !== "" ? parseFloat(inp.min) : -Infinity, max = inp.max !== "" ? parseFloat(inp.max) : Infinity;
          const v = (parseFloat(String(inp.value).replace(",", ".")) || 0) + dir * step;
          inp.value = String(Math.round(Math.min(max, Math.max(min, v)) * 100) / 100);
          fire(inp, "input"); fire(inp, "change");
        };
        return b;
      };
      wrap.append(mk("−", -1), mk("+", 1));
    }
  }
  // accept comma as decimal separator in number fields
  doc.addEventListener("keydown", (e) => {
    const t = e.target;
    if (t && t.tagName === "INPUT" && t.type === "number" && e.key === ",") {
      e.preventDefault();
      if (!String(t.value).includes(".")) { try { t.value = t.value + "."; } catch (_) {} }
    }
  }, true);

  /* ============================ CONFIRM ============================= */
  LG.choose = function ({ title, text = "", buttons = [] } = {}) {
    return new Promise((resolve) => {
      const prevFocus = doc.activeElement;
      const bg = h("div", "lg-dlg-bg");
      const dlg = h("div", "lg-dlg");
      dlg.setAttribute("role", "alertdialog"); dlg.setAttribute("aria-modal", "true");
      if (title) dlg.appendChild(h("h3", "lg-dlg-t", title));
      if (text) text.split("\n").filter(Boolean).forEach((p) => dlg.appendChild(h("p", "lg-dlg-p", p)));
      const acts = h("div", "lg-dlg-acts");
      const btns = buttons.map((spec) => {
        const cls = spec.kind === "primary" ? "lg-btn-primary" : spec.kind === "danger" ? "lg-btn-danger" : "lg-btn-secondary";
        const btn = h("button", "lg-btn " + cls, spec.label);
        btn.type = "button";
        btn.dataset.choice = spec.id;
        acts.appendChild(btn);
        return btn;
      });
      dlg.appendChild(acts); bg.appendChild(dlg); doc.body.appendChild(bg);
      const done = (v) => { window.removeEventListener("keydown", onKey, true); bg.remove(); prevFocus && prevFocus.focus && prevFocus.focus({ preventScroll: true }); resolve(v); };
      const onKey = (e) => {
        if (e.key === "Escape") { e.preventDefault(); e.stopImmediatePropagation(); done("keep"); }
        else if (e.key === "Tab") {
          e.preventDefault();
          const i = btns.indexOf(doc.activeElement);
          const next = btns[(i + (e.shiftKey ? btns.length - 1 : 1)) % btns.length];
          next && next.focus();
        }
      };
      window.addEventListener("keydown", onKey, true);
      btns.forEach((btn) => { btn.onclick = () => done(btn.dataset.choice); });
      bg.addEventListener("mousedown", (e) => { if (e.target === bg) done("keep"); });
      requestAnimationFrame(() => (btns.find((b) => b.classList.contains("lg-btn-primary")) || btns[0])?.focus());
    });
  };

  LG.confirm = function ({ title, text = "", ok = "OK", cancel = "Cancel", danger = false } = {}) {
    return new Promise((resolve) => {
      const prevFocus = doc.activeElement;
      const bg = h("div", "lg-dlg-bg");
      const dlg = h("div", "lg-dlg");
      dlg.setAttribute("role", "alertdialog"); dlg.setAttribute("aria-modal", "true");
      if (title) dlg.appendChild(h("h3", "lg-dlg-t", title));
      if (text) text.split("\n").filter(Boolean).forEach((p) => dlg.appendChild(h("p", "lg-dlg-p", p)));
      const acts = h("div", "lg-dlg-acts");
      const bc = h("button", "lg-btn lg-btn-secondary", cancel); bc.type = "button";
      const bo = h("button", "lg-btn " + (danger ? "lg-btn-danger" : "lg-btn-primary"), ok); bo.type = "button";
      acts.append(bc, bo); dlg.appendChild(acts); bg.appendChild(dlg); doc.body.appendChild(bg);
      const done = (v) => { window.removeEventListener("keydown", onKey, true); bg.remove(); prevFocus && prevFocus.focus && prevFocus.focus({ preventScroll: true }); resolve(v); };
      const onKey = (e) => {
        if (e.key === "Escape") { e.preventDefault(); e.stopImmediatePropagation(); done(false); }
        else if (e.key === "Enter") { e.preventDefault(); e.stopImmediatePropagation(); done(true); }
        else if (e.key === "Tab") { e.preventDefault(); (doc.activeElement === bo ? bc : bo).focus(); }
      };
      window.addEventListener("keydown", onKey, true);
      bc.onclick = () => done(false); bo.onclick = () => done(true);
      bg.addEventListener("mousedown", (e) => { if (e.target === bg) done(false); });
      requestAnimationFrame(() => bo.focus());
    });
  };

  /* ============================ TOOLTIP ============================= */
  let tipEl = null, tipTimer = 0, tipFor = null;
  function migrateTitle(el) {
    const t = el.getAttribute("title");
    if (t == null) return;
    el.removeAttribute("title");
    const visible = (el.textContent || "").replace(/\s+/g, " ").trim();
    if (!t.trim() || t.trim() === visible) return; // redundant: text already visible
    if (!el.getAttribute("aria-label") && !visible) el.setAttribute("aria-label", t);
    el.setAttribute("data-tip", t);
  }
  function hideTip() { clearTimeout(tipTimer); tipFor = null; if (tipEl) { tipEl.remove(); tipEl = null; } }
  doc.addEventListener("mouseover", (e) => {
    const el = e.target.closest && e.target.closest("[data-tip],[title]");
    if (!el || el === tipFor) return;
    if (el.hasAttribute("title")) migrateTitle(el);
    if (!el.hasAttribute("data-tip")) return;
    hideTip(); tipFor = el;
    tipTimer = setTimeout(() => {
      if (tipFor !== el || !el.isConnected) return;
      tipEl = h("div", "lg-tip", el.getAttribute("data-tip"));
      doc.body.appendChild(tipEl);
      const r = el.getBoundingClientRect(), tr = tipEl.getBoundingClientRect();
      let top = r.top - tr.height - 8, below = false;
      if (top < 8) { top = r.bottom + 8; below = true; }
      const left = Math.min(Math.max(8, r.left + r.width / 2 - tr.width / 2), innerWidth - tr.width - 8);
      tipEl.style.left = left + "px"; tipEl.style.top = top + "px";
      tipEl.style.setProperty("--lg-tip-x", (r.left + r.width / 2 - left) + "px");
      if (below) tipEl.classList.add("is-below");
    }, 400);
  }, true);
  doc.addEventListener("mouseout", (e) => { if (tipFor && !tipFor.contains(e.relatedTarget)) hideTip(); }, true);
  doc.addEventListener("mousedown", hideTip, true);
  doc.addEventListener("scroll", hideTip, true);

  /* ============================ ENHANCE ============================= */
  function enhance(root) {
    root = root && root.querySelectorAll ? root : doc;
    root.querySelectorAll("select").forEach(enhanceSelect);
    root.querySelectorAll('input[type="date"]').forEach(enhanceDate);
    root.querySelectorAll('input[type="number"][data-unit], input[type="number"][data-stepper], input[data-unit]').forEach(enhanceNumber);
    root.querySelectorAll("[title]").forEach((el) => { if (!el.closest("svg")) migrateTitle(el); });
    if (root.matches) {
      if (root.matches("select")) enhanceSelect(root);
      if (root.matches('input[type="date"]')) enhanceDate(root);
    }
  }
  LG.enhance = enhance;
  LG.syncControls = (root) => (root || doc).querySelectorAll("select,input[type=date]").forEach((el) => (el.tagName === "SELECT" ? syncSelect(el) : syncDate(el)));
  // keep labels right when app.js sets .value in code (no change event): cheap check on visible controls
  setInterval(() => {
    doc.querySelectorAll(".lg-sel").forEach((btn) => {
      const src = btn.previousElementSibling;
      if (!src || !btn.offsetParent) return;
      if (src.tagName === "SELECT") syncSelect(src); else if (src.type === "date") syncDate(src);
    });
  }, 400);

  let queued = false;
  const mo = new MutationObserver(() => {
    if (queued) return;
    queued = true;
    requestAnimationFrame(() => { queued = false; enhance(doc); });
  });
  function start() {
    enhance(doc);
    mo.observe(doc.body, { childList: true, subtree: true });
  }
  if (doc.readyState === "loading") doc.addEventListener("DOMContentLoaded", start); else start();

  /* Shared phone sheet: follow the finger, spring back or close. */
  LG.sheet = (function () {
    const stack = [];
    let scrim = null;
    let engineOn = false;
    let drag = null;
    const phone = () => doc.documentElement.classList.contains("phone-ui");
    const phoneV2 = () => phone() && doc.documentElement.classList.contains("phone-v2");
    const handleSel = ".lg-sheet-grab, .lg-sheet-head, .phone-show-grab, .phone-show-head, .drawer-nav, .drawer-head, .status-pop-head, .phone-card-grab";
    function waitMs() {
      const raw = String(getComputedStyle(doc.documentElement).getPropertyValue("--lg-t-sheet") || "").trim();
      const n = parseFloat(raw);
      if (!Number.isFinite(n)) return 0;
      return raw.endsWith("ms") ? n : n * 1000;
    }
    function ensureScrim() {
      if (scrim && scrim.isConnected) return scrim;
      scrim = h("div", "lg-scrim");
      scrim.addEventListener("click", () => {
        const top = stack[stack.length - 1];
        if (top) requestClose(top);
      });
      scrim.addEventListener("touchmove", (e) => {
        if (phoneV2() && e.cancelable) e.preventDefault();
      }, { passive: false });
      doc.body.appendChild(scrim);
      return scrim;
    }
    function chrome(on) {
      doc.documentElement.classList.toggle("lg-sheet-open", Boolean(on) && phone());
      doc.documentElement.classList.toggle("lg-page-lock", Boolean(on) && phoneV2());
      const s = ensureScrim();
      s.classList.toggle("is-on", Boolean(on) && phone());
    }
    function clearDrag(el) {
      if (!el) return;
      el.style.transform = "";
      el._sheetY = 0;
    }
    function dragTo(el, y) {
      el.classList.remove("is-anim");
      el.style.transform = "translateY(" + y + "px)";
      el._sheetY = y;
    }
    function scrollBody(el) {
      if (!el) return null;
      const hinted = el._sheetOpts && el._sheetOpts.scroll;
      if (hinted && hinted.isConnected && el.contains(hinted)) return hinted;
      return el.querySelector(".lg-sheet-body");
    }
    function hold(el, opts) {
      if (!el || !phone()) return;
      opts = opts || el._sheetOpts || {};
      el.classList.add("lg-sheet", "is-open");
      if (opts.full) el.classList.add("is-full");
      el._sheetOpts = opts;
      clearDrag(el);
      if (!stack.includes(el)) stack.push(el);
      chrome(true);
      bind(el, opts);
    }
    function open(el, opts) {
      if (!el || !phone()) return;
      opts = opts || {};
      el.classList.add("lg-sheet");
      el.classList.toggle("is-full", Boolean(opts.full));
      el._sheetOpts = opts;
      clearDrag(el);
      if (!stack.includes(el)) stack.push(el);
      chrome(true);
      el.classList.remove("is-open", "is-anim");
      el.offsetHeight;
      requestAnimationFrame(() => {
        el.classList.add("is-anim", "is-open");
      });
      bind(el, opts);
    }
    function finishClose(el) {
      const i = stack.indexOf(el);
      if (i >= 0) stack.splice(i, 1);
      el.classList.remove("is-open", "is-anim", "is-full");
      clearDrag(el);
      if (!stack.length) chrome(false);
    }
    function close(el, done) {
      if (!el) {
        done && done();
        return;
      }
      if (drag && drag.el === el) drag = null;
      clearDrag(el);
      el.classList.add("is-anim");
      el.classList.remove("is-open");
      const i = stack.indexOf(el);
      if (i >= 0) stack.splice(i, 1);
      if (!stack.length) chrome(false);
      window.setTimeout(() => {
        finishClose(el);
        done && done();
      }, waitMs());
    }
    function requestClose(el) {
      const opts = el._sheetOpts || {};
      if (opts.beforeClose && opts.beforeClose() === false) {
        clearDrag(el);
        el.classList.add("is-anim", "is-open");
        opts.onBlocked && opts.onBlocked();
        return;
      }
      close(el, opts.onClose);
    }
    function startDrag(el, clientY, target) {
      if (!el || !el.classList.contains("is-open")) return;
      const body = scrollBody(el);
      const onHandle = Boolean(target && target.closest && target.closest(handleSel) && el.contains(target.closest(handleSel)));
      const onBody = Boolean(body && (body === target || body.contains(target)));
      const bodyTop = body ? body.getBoundingClientRect().top : el.getBoundingClientRect().bottom;
      const onTop = clientY < bodyTop;
      if (!onHandle && !onTop && !(onBody && body.scrollTop <= 0)) return;
      drag = {
        el,
        fromBody: Boolean(onBody && !onHandle && !onTop),
        sy: clientY,
        y0: el._sheetY || 0,
        lastY: clientY,
        lastT: performance.now(),
        vel: 0,
      };
      el.classList.remove("is-anim");
    }
    function moveDrag(clientY, ev) {
      if (!drag) return;
      const el = drag.el;
      const body = scrollBody(el);
      const dy = clientY - drag.sy;
      if (drag.fromBody) {
        if (dy < 0 || (body && body.scrollTop > 0)) {
          drag = null;
          clearDrag(el);
          el.classList.add("is-open");
          return;
        }
        if (ev && ev.cancelable) ev.preventDefault();
      } else if (ev && ev.cancelable) {
        ev.preventDefault();
      }
      let y = drag.y0 + dy;
      if (y < 0) y = y * 0.25;
      dragTo(el, y);
      const t = performance.now();
      drag.vel = (clientY - drag.lastY) / Math.max(1, t - drag.lastT);
      drag.lastY = clientY;
      drag.lastT = t;
    }
    function endDrag() {
      if (!drag) return;
      const el = drag.el;
      let vel = drag.vel;
      if (phoneV2() && performance.now() - drag.lastT > 100) vel = 0;
      drag = null;
      const hgt = el.offsetHeight || 1;
      const y = el._sheetY || 0;
      if (vel > 0.5 || y > hgt / 3) requestClose(el);
      else {
        clearDrag(el);
        el.classList.add("is-anim", "is-open");
      }
    }
    function ensureEngine() {
      if (engineOn) return;
      engineOn = true;
      window.addEventListener("pointermove", (e) => {
        if (drag) moveDrag(e.clientY, e);
      });
      window.addEventListener("pointerup", endDrag);
      window.addEventListener("pointercancel", endDrag);
      window.addEventListener("touchmove", (e) => {
        if (!drag) return;
        const t = e.touches[0];
        if (t) moveDrag(t.clientY, e);
      }, { passive: false });
      window.addEventListener("touchend", endDrag);
      window.addEventListener("touchcancel", endDrag);
    }
    function bind(el, opts) {
      if (!el) return;
      el._sheetOpts = opts || el._sheetOpts || {};
      ensureEngine();
      if (el.dataset.lgSheetBound === "1") return;
      el.dataset.lgSheetBound = "1";
      el.addEventListener("pointerdown", (e) => {
        if (e.pointerType === "mouse" && e.button !== 0) return;
        startDrag(el, e.clientY, e.target);
      });
      el.addEventListener("touchstart", (e) => {
        const t = e.touches[0];
        if (t) startDrag(el, t.clientY, e.target);
      }, { passive: true });
    }
    return { open, hold, close, requestClose, bind, stack };
  })();

  /* dev guard: report any native control that slipped through */
  LG.auditNative = function () {
    const bad = [];
    doc.querySelectorAll("select:not(.lg-native-hidden):not([data-lg-native])").forEach((e) => e.offsetParent && bad.push(e));
    doc.querySelectorAll('input[type="date"]:not(.lg-native-hidden):not([data-lg-native])').forEach((e) => e.offsetParent && bad.push(e));
    doc.querySelectorAll("[title]:not(svg *)").forEach((e) => bad.push(e));
    if (bad.length) console.warn("[LG] native controls left:", bad);
    return bad.length;
  };
})();
