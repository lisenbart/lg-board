(() => {
  const STORE = "lg-board-lab-v1";
  const MONEY = [
    { id: "hourly", label: "Hourly (години × ставка)" },
    { id: "fixed_unit", label: "Fixed unit (одиниця × ціна)" },
    { id: "prepaid_hours", label: "Prepaid hours (банк)" },
    { id: "quote_po", label: "Quote → PO → invoice" },
  ];
  const STATUSES = [
    { key: "ready", label: "Ready" },
    { key: "wip", label: "WIP" },
    { key: "check", label: "Check" },
    { key: "done", label: "Done" },
    { key: "closed", label: "Closed" },
  ];

  const state = {
    mod: "client",
    studioTab: "team",
    clientId: "superplay",
    boardId: "superplay-mgx",
    db: null,
  };

  function uid(prefix) {
    return `${prefix}-${Math.random().toString(36).slice(2, 8)}`;
  }

  function seedDb() {
    return {
      clients: [
        {
          id: "superplay",
          name: "SuperPlay",
          status: "active",
          terms: [
            { direction: "mgx", lines: "*", money: "hourly", rateUsd: 35 },
            { direction: "playables", lines: "DS,DD,DX", money: "hourly", rateUsd: 40 },
            { direction: "playables", lines: "DM", money: "fixed_unit", unitUsd: 1100 },
          ],
          portal: "/superplay",
        },
        {
          id: "playtika",
          name: "Playtika",
          status: "active",
          terms: [{ direction: "mgx", lines: "*", money: "prepaid_hours", rateUsd: 35 }],
          portal: "/playtika",
          bankHours: 120,
        },
        {
          id: "slotomania",
          name: "Slotomania",
          status: "active",
          terms: [{ direction: "playables", lines: "SL", money: "quote_po", rateUsd: 40 }],
          portal: "/slotomania",
        },
      ],
      boards: [
        { id: "superplay-mgx", clientId: "superplay", direction: "mgx", label: "SuperPlay · MGX" },
        { id: "superplay-play", clientId: "superplay", direction: "playables", label: "SuperPlay · Playables" },
        { id: "playtika-mgx", clientId: "playtika", direction: "mgx", label: "Playtika · MGX" },
        { id: "slotomania-play", clientId: "slotomania", direction: "playables", label: "Slotomania · Playables" },
      ],
      people: [
        { id: "yulia", name: "Yulia", seat: "AD", payMethod: "fop", rateUsd: 15.96, unitUsd: 127.66 },
        { id: "anna", name: "Anna", seat: "MD", payMethod: "card", rateUsd: 15 },
        { id: "bogdan", name: "Bogdan", seat: "DEV", payMethod: "card", rateUsd: 15 },
        { id: "nastia", name: "Nastia", seat: "LP", payMethod: "card", rateUsd: 5 },
      ],
      tasks: [
        { id: "t1", boardId: "superplay-mgx", name: "DX-AAA-1001", status: "wip", line: "DX" },
        { id: "t2", boardId: "superplay-mgx", name: "DD-BBB-1002", status: "ready", line: "DD" },
        { id: "t3", boardId: "superplay-play", name: "DM-Pack-12", status: "done", line: "DM" },
        { id: "t4", boardId: "playtika-mgx", name: "SGH-2001", status: "check", line: "SGH" },
        { id: "t5", boardId: "slotomania-play", name: "SL-Cleo", status: "wip", line: "SL" },
      ],
      assignments: [
        { id: "a1", taskId: "t1", personId: "anna", hours: 4, units: 0, payable: true, billable: true },
        { id: "a2", taskId: "t3", personId: "yulia", hours: 0, units: 1, payable: true, billable: true },
        { id: "a3", taskId: "t4", personId: "anna", hours: 6, units: 0, payable: true, billable: true },
        { id: "a4", taskId: "t5", personId: "bogdan", hours: 8, units: 0, payable: true, billable: true },
      ],
      billing: [
        { id: "b1", clientId: "superplay", kind: "invoice", period: "2026-11", amountUsd: 8400, status: "paid" },
        { id: "b2", clientId: "playtika", kind: "bank_order", period: "2026-11", amountUsd: 4200, status: "paid" },
        { id: "b3", clientId: "slotomania", kind: "quote", period: "2026-12", amountUsd: 320, status: "sent" },
      ],
      payouts: [
        { id: "p1", personId: "yulia", period: "2026-12", amountUsd: 127.66, status: "ready", act: "09/12/26-1" },
        { id: "p2", personId: "anna", period: "2026-12", amountUsd: 150, status: "draft", act: "" },
      ],
      costs: [{ id: "c1", label: "Studio tax / tools", amountUsd: 400, period: "2026-12" }],
    };
  }

  function load() {
    try {
      const raw = localStorage.getItem(STORE);
      if (raw) return JSON.parse(raw);
    } catch (_) {}
    return seedDb();
  }

  function save() {
    localStorage.setItem(STORE, JSON.stringify(state.db));
  }

  function $(sel, root = document) {
    return root.querySelector(sel);
  }

  function esc(s) {
    return String(s ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function moneyLabel(id) {
    return MONEY.find((m) => m.id === id)?.label || id;
  }

  function client(id) {
    return state.db.clients.find((c) => c.id === id);
  }

  function person(id) {
    return state.db.people.find((p) => p.id === id);
  }

  function board(id) {
    return state.db.boards.find((b) => b.id === id);
  }

  function render() {
    document.querySelectorAll(".lab-mod").forEach((btn) => {
      btn.classList.toggle("is-on", btn.dataset.mod === state.mod);
    });
    const main = $("#main");
    if (state.mod === "client") main.innerHTML = renderClient();
    else if (state.mod === "pipeline") main.innerHTML = renderPipeline();
    else main.innerHTML = renderStudio();
    bind();
  }

  function renderClient() {
    const c = client(state.clientId) || state.db.clients[0];
    state.clientId = c?.id || "";
    const list = state.db.clients
      .map(
        (x) => `<button type="button" class="side-item${x.id === state.clientId ? " is-on" : ""}" data-pick-client="${esc(x.id)}">
          ${esc(x.name)}
          <small>${esc(x.terms.map((t) => t.money).join(" · "))}</small>
        </button>`,
      )
      .join("");
    const terms = (c?.terms || [])
      .map(
        (t) => `<tr>
          <td>${esc(t.direction)}</td>
          <td>${esc(t.lines)}</td>
          <td><span class="chip money">${esc(t.money)}</span></td>
          <td>${t.money === "fixed_unit" ? `$${esc(t.unitUsd)} / unit` : `$${esc(t.rateUsd)} / h`}</td>
        </tr>`,
      )
      .join("");
    return `<div class="lab-grid">
      <aside class="lab-side">
        <div class="side-h"><span>Clients</span>
          <button type="button" class="btn primary" id="newClient">+ New</button>
        </div>
        <div class="side-list">${list}</div>
        <div class="form-actions" style="margin-top:10px">
          <button type="button" class="btn ghost" id="resetLab">Reset sample</button>
        </div>
      </aside>
      <section class="lab-panel">
        ${
          c
            ? `<div class="panel-h"><span>${esc(c.name)}</span><span class="chip ok">${esc(c.status)}</span></div>
        <p class="hint">Умови оплати — конфіг клієнта. Новий клієнт = новий рядок тут, не форк борду.</p>
        <p class="hint">Portal: <code>${esc(c.portal || "—")}</code>${
              c.bankHours != null ? ` · prepaid bank left: <b>${esc(c.bankHours)}h</b>` : ""
            }</p>
        <table class="table">
          <thead><tr><th>Direction</th><th>Lines</th><th>Model</th><th>Rate</th></tr></thead>
          <tbody>${terms || `<tr><td colspan="4" class="empty">Немає умов</td></tr>`}</tbody>
        </table>
        <div id="clientForm" hidden></div>`
            : `<p class="empty">Немає клієнтів</p><div id="clientForm"></div>`
        }
      </section>
    </div>`;
  }

  function newClientFormHtml() {
    const opts = MONEY.map((m) => `<option value="${m.id}">${esc(m.label)}</option>`).join("");
    return `<div class="form-block">
      <h3 style="margin:12px 0 0;font-size:15px">Новий клієнт</h3>
      <div class="row">
        <label class="field"><span>Name</span><input id="ncName" placeholder="Nova Soft" /></label>
        <label class="field"><span>Portal path</span><input id="ncPortal" placeholder="/novasoft" /></label>
        <label class="field"><span>Direction</span>
          <select id="ncDir"><option value="mgx">mgx</option><option value="playables">playables</option></select>
        </label>
        <label class="field"><span>Money model</span><select id="ncMoney">${opts}</select></label>
        <label class="field"><span>Rate / unit USD</span><input id="ncRate" type="number" min="0" step="0.01" value="35" /></label>
      </div>
      <div class="form-actions">
        <button type="button" class="btn primary" id="ncSave">Create client + board</button>
        <button type="button" class="btn ghost" id="ncCancel">Cancel</button>
      </div>
    </div>`;
  }

  function renderPipeline() {
    const boards = state.db.boards;
    if (!boards.find((b) => b.id === state.boardId)) state.boardId = boards[0]?.id || "";
    const b = board(state.boardId);
    const list = boards
      .map((x) => {
        const cl = client(x.clientId);
        return `<button type="button" class="side-item${x.id === state.boardId ? " is-on" : ""}" data-pick-board="${esc(x.id)}">
          ${esc(x.label || x.id)}
          <small>${esc(cl?.name || x.clientId)} · ${esc(x.direction)}</small>
        </button>`;
      })
      .join("");
    const tasks = state.db.tasks.filter((t) => t.boardId === state.boardId);
    const cols = STATUSES.map((st) => {
      const cards = tasks
        .filter((t) => t.status === st.key)
        .map((t) => {
          const asg = state.db.assignments.filter((a) => a.taskId === t.id);
          const who = asg.map((a) => person(a.personId)?.name || a.personId).join(", ") || "—";
          return `<div class="card" draggable="false">
            <strong>${esc(t.name)}</strong>
            <div class="meta">${esc(t.line)} · ${esc(who)}</div>
            <div class="row" style="margin-top:6px">
              ${STATUSES.map(
                (s) =>
                  `<button type="button" class="btn${s.key === t.status ? " primary" : ""}" style="min-height:28px;padding:0 8px;font-size:11px" data-task-status="${esc(t.id)}" data-status="${esc(s.key)}">${esc(s.label)}</button>`,
              ).join("")}
            </div>
          </div>`;
        })
        .join("");
      return `<div class="col"><h4>${esc(st.label)} · ${tasks.filter((t) => t.status === st.key).length}</h4>${cards || `<div class="empty">—</div>`}</div>`;
    }).join("");
    return `<div class="lab-grid">
      <aside class="lab-side">
        <div class="side-h"><span>Boards</span></div>
        <div class="side-list">${list || `<div class="empty">Немає дошок</div>`}</div>
        <div class="form-actions" style="margin-top:10px">
          <button type="button" class="btn" id="addTask" ${b ? "" : "disabled"}>+ Task</button>
        </div>
      </aside>
      <section class="lab-panel">
        <div class="panel-h"><span>${esc(b?.label || "Pipeline")}</span><span class="chip">TS ⇄ Team</span></div>
        <p class="hint">Pipeline між Client і Studio: задачі й статуси. Години/одиниці сидять у assignments, не в «грошах клієнта».</p>
        <div class="cols">${cols}</div>
      </section>
    </div>`;
  }

  function payoutAmount(p) {
    const asg = state.db.assignments.filter((a) => a.personId === p.id && a.payable);
    let usd = 0;
    for (const a of asg) {
      if (a.units) usd += Number(p.unitUsd || 0) * Number(a.units);
      if (a.hours) usd += Number(p.rateUsd || 0) * Number(a.hours);
    }
    return Math.round(usd * 100) / 100;
  }

  function margin() {
    const got = state.db.billing.filter((b) => b.status === "paid").reduce((s, b) => s + Number(b.amountUsd || 0), 0);
    const paid = state.db.payouts.filter((p) => p.status === "paid").reduce((s, p) => s + Number(p.amountUsd || 0), 0);
    const ready = state.db.payouts.filter((p) => p.status !== "paid").reduce((s, p) => s + Number(p.amountUsd || 0), 0);
    const costs = state.db.costs.reduce((s, c) => s + Number(c.amountUsd || 0), 0);
    return { got, paid, ready, costs, margin: Math.round((got - paid - ready - costs) * 100) / 100 };
  }

  function renderStudio() {
    const tabs = [
      ["team", "Team"],
      ["accounting", "Accounting"],
      ["margin", "DL / Margin"],
    ]
      .map(
        ([id, label]) =>
          `<button type="button" class="lab-mod${state.studioTab === id ? " is-on" : ""}" data-studio-tab="${id}">${label}</button>`,
      )
      .join("");
    let body = "";
    if (state.studioTab === "team") {
      body = `<p class="hint">Studio · Team — хто людина (seat, ставка, FOP/card). Не місце «платити всіх клієнтів».</p>
        <table class="table">
          <thead><tr><th>Name</th><th>Seat</th><th>Pay</th><th>Rate</th><th>Due (from assignments)</th></tr></thead>
          <tbody>
            ${state.db.people
              .map((p) => {
                const due = payoutAmount(p);
                return `<tr>
                  <td>${esc(p.name)}</td>
                  <td><span class="chip">${esc(p.seat)}</span></td>
                  <td>${esc(p.payMethod)}</td>
                  <td>$${esc(p.rateUsd)}${p.unitUsd ? ` · unit $${esc(p.unitUsd)}` : ""}</td>
                  <td><b>$${esc(due)}</b></td>
                </tr>`;
              })
              .join("")}
          </tbody>
        </table>`;
    } else if (state.studioTab === "accounting") {
      body = `<p class="hint">Два боки грошей у Studio · Accounting — не змішувати з Client portal.</p>
        <div class="split">
          <div>
            <div class="panel-h"><span>Client money (in)</span></div>
            <table class="table">
              <thead><tr><th>Client</th><th>Kind</th><th>Period</th><th>$</th><th>Status</th></tr></thead>
              <tbody>
                ${state.db.billing
                  .map((b) => {
                    const cl = client(b.clientId);
                    return `<tr>
                      <td>${esc(cl?.name || b.clientId)}</td>
                      <td>${esc(b.kind)}</td>
                      <td>${esc(b.period)}</td>
                      <td>$${esc(b.amountUsd)}</td>
                      <td><span class="chip${b.status === "paid" ? " ok" : " warn"}">${esc(b.status)}</span></td>
                    </tr>`;
                  })
                  .join("")}
              </tbody>
            </table>
          </div>
          <div>
            <div class="panel-h"><span>Payouts (out)</span>
              <button type="button" class="btn" id="draftPayouts">Draft from Team due</button>
            </div>
            <table class="table">
              <thead><tr><th>Person</th><th>Period</th><th>$</th><th>Act</th><th>Status</th></tr></thead>
              <tbody>
                ${state.db.payouts
                  .map((p) => {
                    const pe = person(p.personId);
                    return `<tr>
                      <td>${esc(pe?.name || p.personId)}</td>
                      <td>${esc(p.period)}</td>
                      <td>$${esc(p.amountUsd)}</td>
                      <td>${esc(p.act || "—")}</td>
                      <td>
                        <button type="button" class="btn" style="min-height:28px" data-pay-status="${esc(p.id)}">${esc(p.status)}</button>
                      </td>
                    </tr>`;
                  })
                  .join("")}
              </tbody>
            </table>
          </div>
        </div>`;
    } else {
      const m = margin();
      body = `<p class="hint">Обчислюється: billing paid − payouts − costs. Пояснювальний шар DL всередині Studio, не окремий «головний модуль».</p>
        <div class="stat-row">
          <div class="stat"><span>Client money received</span><b>$${m.got}</b></div>
          <div class="stat"><span>Payouts + open due</span><b>$${m.paid + m.ready}</b></div>
          <div class="stat"><span>Margin (after costs $${m.costs})</span><b>$${m.margin}</b></div>
        </div>`;
    }
    return `<section class="lab-panel">
      <div class="panel-h"><span>Studio</span><span class="chip">внутрішня сторона</span></div>
      <div class="studio-tabs">${tabs}</div>
      ${body}
    </section>`;
  }

  function bind() {
    document.querySelectorAll("[data-pick-client]").forEach((el) => {
      el.addEventListener("click", () => {
        state.clientId = el.dataset.pickClient;
        const form = $("#clientForm");
        if (form) form.hidden = true;
        render();
      });
    });
    document.querySelectorAll("[data-pick-board]").forEach((el) => {
      el.addEventListener("click", () => {
        state.boardId = el.dataset.pickBoard;
        render();
      });
    });
    document.querySelectorAll("[data-studio-tab]").forEach((el) => {
      el.addEventListener("click", () => {
        state.studioTab = el.dataset.studioTab;
        render();
      });
    });
    document.querySelectorAll("[data-task-status]").forEach((el) => {
      el.addEventListener("click", () => {
        const t = state.db.tasks.find((x) => x.id === el.dataset.taskStatus);
        if (!t) return;
        t.status = el.dataset.status;
        save();
        render();
      });
    });
    document.querySelectorAll("[data-pay-status]").forEach((el) => {
      el.addEventListener("click", () => {
        const p = state.db.payouts.find((x) => x.id === el.dataset.payStatus);
        if (!p) return;
        const cycle = ["draft", "ready", "signed", "paid"];
        p.status = cycle[(cycle.indexOf(p.status) + 1) % cycle.length];
        save();
        render();
      });
    });
    $("#newClient")?.addEventListener("click", () => {
      const form = $("#clientForm");
      if (!form) return;
      form.hidden = false;
      form.innerHTML = newClientFormHtml();
      $("#ncCancel")?.addEventListener("click", () => {
        form.hidden = true;
        form.innerHTML = "";
      });
      $("#ncSave")?.addEventListener("click", createClient);
    });
    $("#resetLab")?.addEventListener("click", () => {
      state.db = seedDb();
      state.clientId = "superplay";
      state.boardId = "superplay-mgx";
      save();
      render();
    });
    $("#addTask")?.addEventListener("click", () => {
      const n = state.db.tasks.filter((t) => t.boardId === state.boardId).length + 1;
      const b = board(state.boardId);
      state.db.tasks.push({
        id: uid("t"),
        boardId: state.boardId,
        name: `${(b?.direction || "X").slice(0, 2).toUpperCase()}-NEW-${1000 + n}`,
        status: "ready",
        line: b?.direction === "playables" ? "DM" : "DX",
      });
      save();
      render();
    });
    $("#draftPayouts")?.addEventListener("click", () => {
      const period = "2026-12";
      for (const p of state.db.people) {
        const amountUsd = payoutAmount(p);
        if (!amountUsd) continue;
        const existing = state.db.payouts.find((x) => x.personId === p.id && x.period === period);
        if (existing) {
          existing.amountUsd = amountUsd;
          continue;
        }
        state.db.payouts.push({
          id: uid("p"),
          personId: p.id,
          period,
          amountUsd,
          status: "draft",
          act: p.payMethod === "fop" ? "draft-act" : "",
        });
      }
      save();
      render();
    });
  }

  function slugify(name) {
    return String(name || "client")
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-|-$/g, "")
      .slice(0, 24) || uid("c");
  }

  function createClient() {
    const name = String($("#ncName")?.value || "").trim();
    if (!name) {
      alert("Name required");
      return;
    }
    const id = slugify(name);
    if (state.db.clients.some((c) => c.id === id)) {
      alert("Client id already exists");
      return;
    }
    const money = $("#ncMoney")?.value || "hourly";
    const dir = $("#ncDir")?.value || "mgx";
    const rate = Number($("#ncRate")?.value || 0);
    const portal = String($("#ncPortal")?.value || `/${id}`).trim() || `/${id}`;
    const term = { direction: dir, lines: "*", money };
    if (money === "fixed_unit") term.unitUsd = rate;
    else term.rateUsd = rate;
    state.db.clients.push({
      id,
      name,
      status: "active",
      terms: [term],
      portal,
      ...(money === "prepaid_hours" ? { bankHours: 40 } : {}),
    });
    const boardId = `${id}-${dir === "playables" ? "play" : dir}`;
    state.db.boards.push({
      id: boardId,
      clientId: id,
      direction: dir,
      label: `${name} · ${dir === "playables" ? "Playables" : "MGX"}`,
    });
    state.clientId = id;
    state.boardId = boardId;
    state.mod = "client";
    save();
    render();
  }

  document.querySelectorAll(".lab-mod[data-mod]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.mod = btn.dataset.mod;
      render();
    });
  });

  state.db = load();
  render();
})();
