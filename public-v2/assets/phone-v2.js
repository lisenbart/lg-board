/* Phone v2 · stage 1. Active only with ?phone=v2 on a touch phone.
   The current phone UI stays the path when that query is absent. */
(function () {
  "use strict";

  const phoneV2 = () =>
    document.documentElement.classList.contains("phone-v2") &&
    typeof isPhone === "function" &&
    isPhone();

  let closedOpen = false;
  let searchQueryText = "";

  function syncPhoneV2Class() {
    const on =
      typeof isPhone === "function" &&
      isPhone() &&
      new URLSearchParams(location.search).get("phone") === "v2";
    document.documentElement.classList.toggle("phone-v2", on);
    return on;
  }

  function taskStatusKey(t) {
    return isPlayables(t) ? playableStatusKey(t) : t.studioStatus || "new";
  }

  function queueSection(t) {
    if (isClosedTask(t)) return "closed";
    if (pipelineDueBucket(t) === "late" || isUrgent(t) || taskStatusKey(t) === "revision" || t.studioStatus === "revision") {
      return "attention";
    }
    const st = taskStatusKey(t);
    if (st === "check" || st === "tlcheck" || t.studioStatus === "check" || t.studioStatus === "tlcheck") return "lp";
    if (isClientWaitStatus(st) || isClientWaitStatus(t.studioStatus)) return "client";
    return "work";
  }

  function seatSeesTask(t) {
    if (isDesigner() && t.assigneeId !== me().id && t.motionId !== me().id && !helpedOn(t, me().id)) return false;
    if ((isArtDirector() || isProgrammer()) && !onMyPlayable(t)) return false;
    if (isTeamLead() && !leadCanSeeTask(t)) return false;
    return true;
  }

  function clientVisible(cid) {
    const c = liveClients().find((row) => row.id === cid) || clientMeta(cid);
    return canSeeClient(c);
  }

  function dirVisible(t) {
    const cid = clientOf(t);
    const client = liveClients().find((row) => row.id === cid) || clientMeta(cid);
    const dirs = clientDirections(client).filter((d) => isFinance() || canSeeDirection(d.id));
    if (!dirs.length) return true;
    return dirs.some((d) => d.id === directionOf(t));
  }

  function monthClientTasks() {
    const cid = activeClientId();
    return (state.db?.tasks || []).filter(
      (t) => taskMonth(t) === state.month && clientOf(t) === cid && dirVisible(t) && seatSeesTask(t),
    );
  }

  function performerMonthTasks() {
    return (state.db?.tasks || []).filter(
      (t) => taskMonth(t) === state.month && clientVisible(clientOf(t)) && dirVisible(t) && seatSeesTask(t),
    );
  }

  function searchPool() {
    const all = state.db?.tasks || [];
    if (isPerformer()) return all.filter((t) => clientVisible(clientOf(t)) && dirVisible(t) && seatSeesTask(t));
    return all.filter((t) => clientVisible(clientOf(t)) && dirVisible(t));
  }

  function cardRowHtml(t, showClient) {
    const spec = statusMark(t);
    const flag = urgentMark(t);
    const closedCls = isClosedTask(t) ? " is-closed" : "";
    const client = clientMeta(clientOf(t));
    const sub = showClient
      ? `<span class="phone-card-client"><i class="client-dot${clientDotClass(clientOf(t))}" aria-hidden="true"></i>${escapeHtml(client.label || clientOf(t))}</span>`
      : "";
    return `<div class="phone-card${closedCls}${isUrgent(t) ? " is-urgent" : ""}" data-id="${escapeHtml(t.id)}" role="button" tabindex="0">
      <button type="button" class="phone-card-status" data-id="${escapeHtml(t.id)}" data-status-pop="1" aria-label="${escapeHtml(spec.title || spec.label)}"><span class="pill ${statusPillClass(t)} phone-status">${escapeHtml(spec.label)}<i class="phone-status-caret" aria-hidden="true">▾</i></span></button>
      <span class="phone-card-copy"><span class="phone-card-name">${flag}${phoneListNameHtml(t)}${sub}</span><span class="phone-card-go" aria-hidden="true">›</span></span>
    </div>`;
  }

  function bindQueueCards(root) {
    root.querySelectorAll(".phone-card").forEach((el) => {
      el.addEventListener("click", (e) => {
        if (e.target.closest("[data-status-pop], .phone-status, .phone-card-status")) return;
        closeNamePop();
        openTask(el.dataset.id);
      });
    });
    bindStatusPop(root);
  }

  function queueBlock(inner) {
    return `<div class="phone-v2-block">${inner}</div>`;
  }

  function sectionBlock(title, rows, alarm) {
    if (!rows.length) return "";
    return queueBlock(
      `<div class="phone-section-head${alarm ? " is-alarm" : ""}">${escapeHtml(title)}<span>${rows.length}</span></div><div class="phone-queue">${rows.map((t) => cardRowHtml(t, false)).join("")}</div>`,
    );
  }

  function closedBlock(rows, showClient) {
    if (!rows.length) return "";
    if (!closedOpen) {
      return queueBlock(
        `<button type="button" class="phone-closed-fold" id="phoneClosedFold">Closed · ${rows.length}<span aria-hidden="true">▾</span></button>`,
      );
    }
    return queueBlock(
      `<div class="phone-section-head">Closed<span>${rows.length}</span></div><div class="phone-queue">${rows.map((t) => cardRowHtml(t, showClient)).join("")}</div><button type="button" class="phone-closed-fold" id="phoneClosedFold">Hide closed<span aria-hidden="true">▴</span></button>`,
    );
  }

  function renderPhoneV2Queue() {
    const board = $("board");
    if (!board) return;
    const performer = isPerformer();
    const tasks = performer ? performerMonthTasks() : isTeamLead() ? visibleTasks() : monthClientTasks();
    const openRows = sortedTasks(tasks.filter((t) => !isClosedTask(t)));
    const closedRows = sortClosedNewest(tasks.filter((t) => isClosedTask(t)));
    let html = "";
    if (!tasks.length) {
      html = emptyStateHtml(`Nothing in ${phoneMonthShort(state.month)}`, "");
    } else if (performer) {
      const groups = [];
      const map = new Map();
      openRows.forEach((t) => {
        const cid = clientOf(t);
        if (!map.has(cid)) {
          const group = { cid, rows: [] };
          map.set(cid, group);
          groups.push(group);
        }
        map.get(cid).rows.push(t);
      });
      html = groups
        .map((group) => {
          const label = clientMeta(group.cid).label || group.cid;
          return queueBlock(
            `<div class="phone-group-head"><i class="client-dot${clientDotClass(group.cid)}" aria-hidden="true"></i>${escapeHtml(label)}<span>${group.rows.length}</span></div><div class="phone-queue">${group.rows.map((t) => cardRowHtml(t, false)).join("")}</div>`,
          );
        })
        .join("");
      html += closedBlock(closedRows, true);
    } else if (isTeamLead()) {
      html = queueBlock(
        `<div class="phone-queue">${openRows.concat(closedOpen ? closedRows : []).map((t) => cardRowHtml(t, false)).join("")}</div>`,
      );
      if (!closedOpen) html += closedBlock(closedRows, false);
      else if (closedRows.length) {
        html += queueBlock(
          `<button type="button" class="phone-closed-fold" id="phoneClosedFold">Hide closed<span aria-hidden="true">▴</span></button>`,
        );
      }
    } else {
      const buckets = { attention: [], lp: [], work: [], client: [] };
      openRows.forEach((t) => buckets[queueSection(t)].push(t));
      html =
        sectionBlock("Needs attention", buckets.attention, true) +
        sectionBlock("Waiting for LP check", buckets.lp, false) +
        sectionBlock("In work", buckets.work, false) +
        sectionBlock("With client", buckets.client, false) +
        closedBlock(closedRows, false);
    }
    board.innerHTML = html || emptyStateHtml(`Nothing in ${phoneMonthShort(state.month)}`, "");
    const openN = tasks.filter((t) => isBoardActive(t)).length;
    const openCount = $("phoneOpenCount");
    const title = document.querySelector(".board-title");
    if (performer) {
      const clients = new Set(tasks.map((t) => clientOf(t))).size;
      if (title) title.textContent = "My tasks";
      if (openCount) {
        openCount.hidden = false;
        openCount.textContent = `${openN} open · ${clients} client${clients === 1 ? "" : "s"}`;
      }
    } else {
      if (title) title.textContent = clientMeta(activeClientId()).label;
      if (openCount) {
        openCount.hidden = false;
        openCount.textContent = `${phoneMonthShort(state.month)} · ${openN} open`;
      }
    }
    $("phoneClosedFold")?.addEventListener("click", () => {
      closedOpen = !closedOpen;
      renderPhoneV2Queue();
    });
    bindQueueCards(board);
    renderToolbar();
    renderPhoneV2Ctx();
  }

  function mountDock() {
    const dock = $("lgDock");
    const bar = $("phoneBar");
    const ctx = $("lgDockCtx");
    if (!dock || !bar || !ctx) return;
    if (bar.parentElement !== dock) dock.appendChild(bar);
    dock.hidden = false;
    const old = $("phoneCtx");
    if (old) {
      old.hidden = true;
      old.innerHTML = "";
    }
    const searchDock = $("phoneSearchDock");
    if (searchDock) {
      searchDock.hidden = true;
      searchDock.innerHTML = "";
    }
    document.documentElement.classList.add("phone-ctx-on");
  }

  function renderPhoneV2Ctx() {
    if (!phoneV2()) return;
    mountDock();
    const ctx = $("lgDockCtx");
    if (!ctx) return;
    const kind = phoneCtxKind() || (state.view === "board" ? "queue" : "");
    if (!kind || document.documentElement.classList.contains("card-open")) {
      ctx.innerHTML = "";
      return;
    }
    let label = "";
    let sub = monthLabel(state.month);
    let dot = "";
    if (kind === "queue" && isPerformer()) {
      label = "My tasks";
    } else if (kind === "queue") {
      const cid = activeClientId();
      label = clientMeta(cid).label;
      dot = `<i class="client-dot${clientDotClass(cid)}" aria-hidden="true"></i>`;
    } else {
      label = kind === "hours" ? "Hours" : "Money";
    }
    ctx.innerHTML = `<button type="button" class="phone-ctx-pill" id="phoneCtxPill">${dot}<span class="phone-ctx-copy"><b>${escapeHtml(label)}</b><small>${escapeHtml(sub)}</small></span><i class="phone-ctx-caret" aria-hidden="true">▾</i></button><button type="button" class="lg-dock-search" id="phoneCtxSearch" aria-label="Search"><span class="lg-dock-mag" aria-hidden="true"></span></button>`;
    $("phoneCtxPill")?.addEventListener("click", () => openPhoneV2Show());
    $("phoneCtxSearch")?.addEventListener("click", () => openPhoneV2Search());
  }

  function showHtml() {
    const ops = canOps() || isTeamLead();
    const performer = isPerformer();
    let clients = "";
    if (!performer) {
      const cur = activeClientId();
      clients = `<div class="phone-show-lab">Client</div><div class="phone-show-list">${phoneShowClients()
        .map((c) => {
          const on = c.id === cur;
          const n = monthClientOpenCount(c.id);
          return `<button type="button" class="phone-show-opt${on ? " is-on" : ""}" data-show-client="${escapeHtml(c.id)}"><i class="client-dot${clientDotClass(c.id)}" aria-hidden="true"></i><span>${escapeHtml(c.label || c.id)}</span><small>${n} open</small>${on ? `<i class="phone-show-check" aria-hidden="true">✓</i>` : ""}</button>`;
        })
        .join("")}</div>`;
    }
    return `${clients}<div class="phone-show-lab">Month</div><div class="phone-show-month"><button type="button" data-show-month="-1" aria-label="Previous month">‹</button><span class="phone-show-month-name lg-month-name">${escapeHtml(monthLabel(state.month))}</span><button type="button" data-show-month="1" aria-label="Next month">›</button></div><button type="button" class="phone-show-done">Done</button>`;
  }

  function paintPhoneV2Show() {
    const bg = document.getElementById("phoneShowSheet");
    if (!bg) return;
    const sheet = ensurePhoneShowSheet(bg);
    const body = sheet.querySelector(".lg-sheet-body");
    if (body) body.innerHTML = showHtml();
    const already = sheet.classList.contains("is-open");
    bg.onclick = (e) => {
      if (e.target.closest(".phone-show-done")) closePhoneSheet();
    };
    if (window.LG?.sheet) {
      const opts = { scroll: body, onClose: () => bg.remove() };
      if (already) LG.sheet.hold(sheet, opts);
      else LG.sheet.open(sheet, opts);
    }
    bg.querySelectorAll("[data-show-client]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = btn.getAttribute("data-show-client");
        if (!id || id === activeClientId()) return;
        setBoardClient(id);
        const dirs = clientDirections(clientMeta(id)).filter((d) => isFinance() || canSeeDirection(d.id));
        const next = lastDirFor(id, dirs);
        if (next) setDirection(next);
        else render();
        paintPhoneV2Show();
      });
    });
    bg.querySelectorAll("[data-show-month]").forEach((btn) => {
      btn.addEventListener("click", () => {
        setMonth(shiftMonth(state.month, Number(btn.getAttribute("data-show-month")) || 0));
        paintPhoneV2Show();
      });
    });
  }

  function openPhoneV2Show() {
    closePhoneSheet();
    const bg = document.createElement("div");
    bg.id = "phoneShowSheet";
    bg.className = "phone-show-bg";
    document.body.appendChild(bg);
    paintPhoneV2Show();
  }

  function ensureSearchSheet() {
    let sheet = document.getElementById("lgSearchSheet");
    if (sheet) return sheet;
    sheet = document.createElement("div");
    sheet.id = "lgSearchSheet";
    sheet.className = "lg-sheet lg-search-sheet is-full";
    sheet.setAttribute("role", "dialog");
    sheet.setAttribute("aria-label", "Search");
    sheet.innerHTML = `<div class="lg-sheet-grab" aria-hidden="true"><i class="lg-sheet-bar"></i></div>
      <div class="lg-search-field"><label><span class="lg-dock-mag" aria-hidden="true"></span><input class="lg-search-input" type="text" placeholder="${isPerformer() ? "Search my tasks" : "Search all clients"}" autocomplete="off" enterkeyhint="search" /></label><button type="button" class="lg-search-cancel">Cancel</button></div>
      <div class="lg-sheet-body"><div class="phone-queue" id="lgSearchResults"></div></div>`;
    document.body.appendChild(sheet);
    const input = sheet.querySelector(".lg-search-input");
    input.addEventListener("input", () => {
      searchQueryText = input.value;
      paintSearchResults();
    });
    sheet.querySelector(".lg-search-cancel").addEventListener("click", () => closePhoneV2Search());
    sheet.querySelector("#lgSearchResults").addEventListener("click", (e) => {
      if (e.target.closest("[data-status-pop], .phone-card-status")) return;
      const card = e.target.closest(".phone-card");
      if (!card) return;
      const id = card.dataset.id;
      const sheet = document.getElementById("lgSearchSheet");
      if (sheet && sheet.classList.contains("is-open") && window.LG?.sheet) {
        LG.sheet.close(sheet, () => openTask(id));
      } else openTask(id);
    });
    return sheet;
  }

  function paintSearchResults() {
    const box = document.getElementById("lgSearchResults");
    if (!box) return;
    const q = String(searchQueryText || "").trim().toLowerCase();
    const rows = sortedTasks(
      searchPool().filter((t) => !q || `${t.name} ${t.brief || ""}`.toLowerCase().includes(q)),
    );
    box.innerHTML = rows.length
      ? rows.map((t) => cardRowHtml(t, true)).join("")
      : `<div class="phone-v2-empty">Nothing matches.</div>`;
    bindStatusPop(box);
  }

  function openPhoneV2Search() {
    const sheet = ensureSearchSheet();
    const input = sheet.querySelector(".lg-search-input");
    input.placeholder = isPerformer() ? "Search my tasks" : "Search all clients";
    searchQueryText = "";
    input.value = "";
    paintSearchResults();
    LG.sheet.open(sheet, {
      full: true,
      scroll: sheet.querySelector(".lg-sheet-body"),
      onClose: () => sheet.classList.remove("is-open"),
    });
    setTimeout(() => input.focus(), 40);
  }

  function closePhoneV2Search() {
    const sheet = document.getElementById("lgSearchSheet");
    if (sheet && sheet.classList.contains("is-open") && window.LG?.sheet) LG.sheet.close(sheet);
  }

  function nextStepOf(t) {
    const cur = statusMark(t).label;
    const keys = statusPopChoices(t).filter((key) => {
      const label = statusPopLabel(t, key);
      if (label === cur && key !== "notify" && key !== handoffStatus(t)) return false;
      return !statusButtonDisabled(t, key === "notify" ? handoffStatus(t) || key : key, {
        canEdit: true,
        locked: false,
        typedResult: t.resultUrl || "",
      });
    });
    const key = keys[0];
    if (!key) return null;
    return { key, label: statusActionLabel(t, key) };
  }

  function waitNoteOf(t) {
    const reason = statusPopWaitReason(t);
    if (reason) return reason;
    const st = taskStatusKey(t);
    if (st === "check" || st === "tlcheck") return "Waiting for LP check";
    if (isClientWaitStatus(st) || isClientWaitStatus(t.studioStatus)) return "Waiting for the client";
    if (isClosedTask(t)) return "Closed";
    return "Waiting";
  }

  function openPhoneV2Status(t) {
    closeWhoPop();
    closeNamePop();
    const bg = $("statusPopBg");
    const grid = $("statusPopGrid");
    const title = $("statusPopTitle");
    const currentEl = $("statusPopCurrent");
    const now = $("statusPopNow");
    if (!bg || !grid) return;
    const step = nextStepOf(t);
    if (title) title.textContent = phoneShortTitle(t);
    if (currentEl) {
      currentEl.hidden = false;
      currentEl.textContent = `now ${statusMark(t).label}`;
    }
    if (now) {
      now.hidden = true;
      now.textContent = "";
    }
    const head = bg.querySelector(".status-pop-head");
    if (head) {
      head.classList.add("lg-sheet-head", "is-now");
      head.querySelector(".status-pop-x")?.remove();
      if (!head.querySelector(".lg-sheet-hint")) {
        const hint = document.createElement("span");
        hint.className = "lg-sheet-hint";
        hint.textContent = clientMeta(clientOf(t)).label;
        head.appendChild(hint);
      } else {
        head.querySelector(".lg-sheet-hint").textContent = clientMeta(clientOf(t)).label;
      }
    }
    grid.classList.add("lg-sheet-body");
    grid.replaceChildren();
    const chip = document.createElement("div");
    chip.className = "lg-status-now";
    chip.innerHTML = `<span class="pill ${statusPillClass(t)} phone-status">${escapeHtml(statusMark(t).label)}</span><span>${escapeHtml(clientMeta(clientOf(t)).label)}</span>`;
    grid.appendChild(chip);
    if (step) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "lg-next-step";
      btn.textContent = step.label;
      btn.addEventListener("click", () => pickStatusFromPop(t, step.key, {}));
      grid.appendChild(btn);
    } else {
      const note = document.createElement("div");
      note.className = "lg-wait-note";
      note.textContent = waitNoteOf(t);
      grid.appendChild(note);
    }
    const open = document.createElement("button");
    open.type = "button";
    open.className = "lg-open-card";
    open.textContent = "Open card";
    open.addEventListener("click", () => {
      closeStatusPop();
      openTask(t.id);
    });
    grid.appendChild(open);
    const foot = bg.querySelector(".status-pop-actions-foot");
    if (foot) foot.hidden = true;
    const pop = bg.querySelector(".status-pop");
    if (pop) {
      pop.classList.add("lg-sheet");
      if (!pop.querySelector(".lg-sheet-grab")) {
        const grab = document.createElement("div");
        grab.className = "lg-sheet-grab";
        grab.innerHTML = `<i class="lg-sheet-bar"></i>`;
        pop.insertBefore(grab, pop.firstChild);
      }
    }
    if (window.Feel) Feel.open(bg);
    else bg.classList.add("show");
    if (window.LG?.sheet && pop) {
      LG.sheet.open(pop, {
        scroll: grid,
        onClose: () => closeStatusPop({ fromSheet: true }),
      });
    }
  }

  function hourInputs(root) {
    return [...root.querySelectorAll("#stAdHours, #stProgHours, #stMotionHours, #stStudioBuffer, .play-split-hours, .help-hours, input[data-unit='h']")];
  }

  function paintSteppers(root) {
    hourInputs(root).forEach((inp, index) => {
      if (index === 0) inp.classList.add("play-split-hours");
      if (inp.closest(".lg-hour-step")) return;
      const host = inp.closest(".lg-num") || inp;
      if (host.closest(".lg-hour-step")) return;
      const wrap = document.createElement("span");
      wrap.className = "lg-hour-step";
      host.parentNode.insertBefore(wrap, host);
      const minus = document.createElement("button");
      minus.type = "button";
      minus.className = "lg-hour-step-btn";
      minus.setAttribute("aria-label", "Decrease hours");
      minus.textContent = "−";
      const plus = document.createElement("button");
      plus.type = "button";
      plus.className = "lg-hour-step-btn lg-hour-plus";
      plus.setAttribute("aria-label", "Increase hours");
      plus.textContent = "+";
      wrap.append(minus, host, plus);
      const bump = (dir) => {
        const cur = Number(String(inp.value || "0").replace(",", ".")) || 0;
        const next = Math.max(0, Math.round((cur + dir * 0.5) * 10) / 10);
        inp.value = String(next);
        inp.dispatchEvent(new Event("input", { bubbles: true }));
        inp.dispatchEvent(new Event("change", { bubbles: true }));
      };
      minus.addEventListener("click", () => bump(-1));
      plus.addEventListener("click", () => bump(1));
    });
  }

  function ensureMoreSheet() {
    let sheet = document.getElementById("lgCardMore");
    if (sheet) return sheet;
    sheet = document.createElement("div");
    sheet.id = "lgCardMore";
    sheet.className = "lg-sheet";
    sheet.innerHTML = `<div class="lg-sheet-grab" aria-hidden="true"><i class="lg-sheet-bar"></i></div><div class="lg-sheet-head"><b>Task</b><span class="lg-sheet-hint">swipe down to close</span></div><div class="lg-sheet-body"></div>`;
    document.body.appendChild(sheet);
    return sheet;
  }

  function openMoreSheet(t) {
    const sheet = ensureMoreSheet();
    const body = sheet.querySelector(".lg-sheet-body");
    const closed = (t.studioStatus || "") === "closed";
    body.innerHTML = `${canOps() && !closed ? `<button type="button" class="phone-show-opt" data-more="close">Mark Closed</button>` : ""}${canOps() && isDeletableTask(t) ? `<button type="button" class="phone-show-opt is-danger" data-more="delete">Delete task…</button>` : ""}`;
    body.querySelector("[data-more='close']")?.addEventListener("click", () => {
      LG.sheet.close(sheet, () => $("closeOne")?.click());
    });
    body.querySelector("[data-more='delete']")?.addEventListener("click", () => {
      LG.sheet.close(sheet, () => $("deleteTask")?.click());
    });
    LG.sheet.open(sheet, { scroll: body, onClose: () => {} });
  }

  function paintPhoneV2Card() {
    if (!phoneV2()) return;
    const drawer = $("drawer");
    const t = state.db?.tasks?.find((row) => row.id === state.openId);
    if (!drawer || !t) return;
    drawer.querySelectorAll(".card-ops-actions, .d3-more").forEach((el) => {
      el.hidden = true;
    });
    const nav = drawer.querySelector(".drawer-nav");
    if (nav && canOps() && !nav.querySelector(".card-more")) {
      const more = document.createElement("button");
      more.type = "button";
      more.className = "card-more";
      more.setAttribute("aria-label", "More");
      more.textContent = "⋯";
      more.addEventListener("click", (e) => {
        e.stopPropagation();
        openMoreSheet(t);
      });
      nav.appendChild(more);
    }
    if (!canOps()) nav?.querySelector(".card-more")?.remove();
    if (isPerformer()) {
      drawer.querySelectorAll(".play-crew, .play-finance, .help-split, .card-more").forEach((el) => {
        if (el.classList.contains("card-more")) el.remove();
        else el.hidden = true;
      });
      drawer.querySelectorAll(".lg-hour-step, .play-split-hours").forEach((el) => {
        el.hidden = true;
      });
    } else if (canEditTime()) {
      paintSteppers(drawer);
    }
    const idle = drawer.querySelector(".phone-card-idle");
    if (idle && isPerformer()) {
      const step = nextStepOf(t);
      idle.innerHTML = step
        ? `<button type="button" class="lg-next-step" id="phoneV2CardNext">${escapeHtml(step.label)}</button>`
        : `<div class="lg-wait-note">${escapeHtml(waitNoteOf(t))}</div>`;
      idle.querySelector("#phoneV2CardNext")?.addEventListener("click", () => pickStatusFromPop(t, step.key, {}));
    }
  }

  function profileMenuHtml() {
    const p = me();
    const role = STUDIO_ROLES.find((row) => row.role === p?.role)?.label || "";
    const name = shortPersonName(displayName(p) || p?.name || "") || "You";
    return `<div class="desk-hop-account"><div class="desk-hop-account-head">${personMonoHtml(p)}<strong>${escapeHtml(name)}</strong></div><div class="lg-profile-role">${escapeHtml(role)}</div></div>${deskHopPrefsFooterHtml()}`;
  }

  const orig = {
    renderPhoneQueue,
    renderPhoneCtx,
    renderPhoneBar,
    openPhoneShowSheet,
    paintPhoneShowSheet,
    openPhoneSearch,
    closePhoneSearch,
    openStatusPop,
    openTask,
    openDeskHopRolesMenu,
    renderChrome,
  };

  renderPhoneQueue = function () {
    if (!phoneV2()) return orig.renderPhoneQueue();
    renderPhoneV2Queue();
  };
  renderPhoneCtx = function () {
    if (!phoneV2()) return orig.renderPhoneCtx();
    renderPhoneV2Ctx();
  };
  renderPhoneBar = function () {
    syncPhoneV2Class();
    orig.renderPhoneBar();
    if (!phoneV2()) {
      const dock = $("lgDock");
      const bar = $("phoneBar");
      if (dock) dock.hidden = true;
      if (bar && dock && bar.parentElement === dock) document.body.appendChild(bar);
      return;
    }
    if (!document.documentElement.classList.contains("in-app")) {
      const dock = $("lgDock");
      if (dock) dock.hidden = true;
      return;
    }
    mountDock();
    renderPhoneV2Ctx();
  };
  openPhoneShowSheet = function (opts) {
    if (!phoneV2()) return orig.openPhoneShowSheet(opts);
    openPhoneV2Show();
  };
  paintPhoneShowSheet = function (focusFilters) {
    if (!phoneV2()) return orig.paintPhoneShowSheet(focusFilters);
    paintPhoneV2Show();
  };
  openPhoneSearch = function () {
    if (!phoneV2()) return orig.openPhoneSearch();
    openPhoneV2Search();
  };
  closePhoneSearch = function () {
    if (!phoneV2()) return orig.closePhoneSearch();
    closePhoneV2Search();
  };
  openStatusPop = function (t, anchor) {
    if (phoneV2() && isPerformer()) return openPhoneV2Status(t);
    return orig.openStatusPop(t, anchor);
  };
  openTask = function (id) {
    const out = orig.openTask(id);
    if (phoneV2()) {
      paintPhoneV2Card();
      requestAnimationFrame(() => paintPhoneV2Card());
    }
    return out;
  };
  openDeskHopRolesMenu = function () {
    if (!phoneV2() || isFinance()) return orig.openDeskHopRolesMenu();
    deskHopMenuRole = DESK_HOP_ROLES_MENU;
    const menu = fillDeskHopMenu(profileMenuHtml());
    const head = menu?.querySelector(".lg-sheet-head b");
    if (head) head.textContent = shortPersonName(displayName(me()) || me()?.name || "") || "Profile";
  };
  renderChrome = function () {
    orig.renderChrome();
    if (!phoneV2() || state.view !== "board") return;
    const title = document.querySelector(".board-title");
    if (!title) return;
    title.textContent = isPerformer() ? "My tasks" : clientMeta(activeClientId()).label;
  };

  syncPhoneV2Class();
})();
