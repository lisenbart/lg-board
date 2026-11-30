const STORE_KEY = "lg-team-sandbox-v1";

const ROLE_CLASS = {
  finance: "dl",
  manager: "lp",
  teamlead: "tl",
  designer: "md",
  art_director: "ad",
  programmer: "dev",
  client: "cl",
};

const ROLE_TITLES = {
  finance: "Finance",
  manager: "Line Producer",
  teamlead: "Team Lead",
  designer: "Motion design",
  art_director: "Art Director",
  programmer: "Programmer",
  client: "Client",
};

let seed = null;
let state = null;
let assignSeatId = null;

const $ = (id) => document.getElementById(id);

function clone(obj) {
  return JSON.parse(JSON.stringify(obj));
}

function nowIso() {
  return new Date().toISOString().replace(/\.\d{3}Z$/, "Z");
}

function initials(name) {
  const parts = String(name || "?").trim().split(/\s+/);
  return ((parts[0]?.[0] || "?") + (parts[1]?.[0] || "")).toUpperCase();
}

function personMap() {
  return Object.fromEntries((state.people || []).map((p) => [p.id, p]));
}

function seatMap() {
  return Object.fromEntries((state.seats || []).map((s) => [s.id, s]));
}

function openBySeat() {
  const map = {};
  for (const a of state.assignments || []) {
    if (!a.to && a.seatId) map[a.seatId] = a;
  }
  return map;
}

function openByPerson() {
  const map = {};
  for (const a of state.assignments || []) {
    if (!a.to && a.personId) map[a.personId] = a;
  }
  return map;
}

function save() {
  localStorage.setItem(STORE_KEY, JSON.stringify(state));
  render();
}

function reset() {
  state = clone(seed);
  localStorage.removeItem(STORE_KEY);
  save();
  flash("Скинуто до стартового знімка студії.");
}

function flash(text) {
  $("banner").textContent = text;
}

function formatWhen(iso) {
  if (!iso) return "—";
  try {
    const d = new Date(iso);
    return d.toLocaleString("uk-UA", {
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return iso;
  }
}

function unassign(seatId) {
  const open = openBySeat()[seatId];
  if (!open) return;
  open.to = nowIso();
  save();
  const seat = seatMap()[seatId];
  flash(`Знято з посади «${seat?.label || seatId}». Людина лишилась в історії.`);
}

function archivePerson(personId) {
  const person = personMap()[personId];
  if (!person) return;
  const open = openByPerson()[personId];
  if (open) open.to = nowIso();
  person.active = false;
  person.archivedAt = nowIso();
  save();
  flash(`${person.name} в архіві. Посада вільна, історія збережена.`);
}

function openAssign(seatId) {
  assignSeatId = seatId;
  const seat = seatMap()[seatId];
  const current = openBySeat()[seatId];
  const byPerson = openByPerson();
  const seats = seatMap();
  $("assignTitle").textContent = current ? "Змінити людину на посаді" : "Посадити на посаду";
  $("assignSeatLabel").textContent = `${seat?.code || ""} · ${seat?.label || seatId}`;
  const sel = $("assignPerson");
  sel.innerHTML = "";
  // One person → one seat: list all active people; picking someone on another seat moves them here.
  const candidates = (state.people || [])
    .filter((p) => p.active !== false)
    .sort((a, b) => String(a.name).localeCompare(String(b.name), "uk"));
  if (!candidates.length) {
    flash("Немає активних людей. Спочатку додай людину.");
    return;
  }
  for (const p of candidates) {
    const asg = byPerson[p.id];
    const opt = document.createElement("option");
    opt.value = p.id;
    if (current && current.personId === p.id) {
      opt.textContent = `${p.name} · зараз тут`;
      opt.selected = true;
    } else if (asg) {
      const other = seats[asg.seatId];
      opt.textContent = `${p.name} · зараз: ${other?.label || asg.seatId} (пересадити)`;
    } else {
      opt.textContent = `${p.name} · вільна`;
    }
    sel.appendChild(opt);
  }
  $("assignDialog").showModal();
}

function assignSelected(personId) {
  if (!assignSeatId || !personId) return;
  const current = openBySeat()[assignSeatId];
  if (current && current.personId === personId) {
    assignSeatId = null;
    flash("Ця людина вже на цій посаді.");
    return;
  }
  const now = nowIso();
  for (const a of state.assignments || []) {
    if (a.to) continue;
    if (a.seatId === assignSeatId || a.personId === personId) a.to = now;
  }
  state.assignments.push({
    id: `asg-${assignSeatId}-${personId}-${Date.now()}`,
    seatId: assignSeatId,
    personId,
    from: now,
    to: null,
  });
  const seat = seatMap()[assignSeatId];
  const person = personMap()[personId];
  assignSeatId = null;
  save();
  flash(`${person?.name || "Людина"} посаджена на «${seat?.label || ""}». Одна людина — одна активна посада.`);
}

function addSeat(role) {
  const title = ROLE_TITLES[role] || role;
  const same = (state.seats || []).filter((s) => s.role === role && s.active !== false);
  const n = same.length + 1;
  const id = `seat-${role}-${n}-${Date.now().toString(36)}`;
  const code =
    { finance: "DL", manager: "LP", teamlead: "TL", designer: "MD", art_director: "AD", programmer: "DEV", client: "CL" }[
      role
    ] || "??";
  state.seats.push({
    id,
    role,
    code,
    title,
    label: `${title} ${n}`,
    sort: 400 + n,
    directions: role === "designer" || role === "teamlead" ? ["mgx"] : role === "art_director" || role === "programmer" ? ["playables"] : [],
    active: true,
  });
  save();
  flash(`Додано посаду «${title} ${n}» (поки порожня). Можна видалити, якщо передумав.`);
}

function removeSeat(seatId) {
  const seat = seatMap()[seatId];
  if (!seat) return;
  if (openBySeat()[seatId]) {
    flash("Спочатку зніми людину з посади — потім можна видалити місце.");
    return;
  }
  seat.active = false;
  save();
  flash(`Посаду «${seat.label || seatId}» видалено. Історія призначень лишилась.`);
}

function addPerson(name) {
  const clean = String(name || "").trim();
  if (!clean) return;
  const id = `person-${Date.now().toString(36)}`;
  state.people.push({
    id,
    name: clean,
    active: true,
    archivedAt: null,
    directions: [],
  });
  save();
  flash(`${clean} додана. Тепер можна посадити на вільну посаду.`);
}

function renderSeats() {
  const wrap = $("seatList");
  const people = personMap();
  const open = openBySeat();
  const seats = [...(state.seats || [])].sort((a, b) => (a.sort || 0) - (b.sort || 0) || String(a.label).localeCompare(String(b.label)));
  $("seatCount").textContent = String(seats.length);
  wrap.innerHTML = "";
  for (const seat of seats) {
    if (seat.active === false) continue;
    const asg = open[seat.id];
    const person = asg ? people[asg.personId] : null;
    const row = document.createElement("article");
    row.className = `seat${person ? "" : " is-empty"}`;
    row.innerHTML = `
      <div class="code ${ROLE_CLASS[seat.role] || ""}">${escapeHtml(seat.code || "?")}</div>
      <div class="seat-main">
        <strong>${escapeHtml(seat.label || seat.title || seat.id)}</strong>
        <span>${person ? `Зараз: ${escapeHtml(person.name)}` : "Порожня посада"}</span>
      </div>
      <div class="seat-actions"></div>
    `;
    const actions = row.querySelector(".seat-actions");
    if (person) {
      const btnSwap = document.createElement("button");
      btnSwap.type = "button";
      btnSwap.className = "btn";
      btnSwap.textContent = "Змінити";
      btnSwap.addEventListener("click", () => openAssign(seat.id));
      const btnOff = document.createElement("button");
      btnOff.type = "button";
      btnOff.className = "btn danger";
      btnOff.textContent = "Зняти";
      btnOff.addEventListener("click", () => unassign(seat.id));
      actions.append(btnSwap, btnOff);
    } else {
      const btnOn = document.createElement("button");
      btnOn.type = "button";
      btnOn.className = "btn primary";
      btnOn.textContent = "Посадити";
      btnOn.addEventListener("click", () => openAssign(seat.id));
      const btnDel = document.createElement("button");
      btnDel.type = "button";
      btnDel.className = "btn danger";
      btnDel.textContent = "Видалити";
      btnDel.title = "Прибрати порожню посаду";
      btnDel.addEventListener("click", () => removeSeat(seat.id));
      actions.append(btnOn, btnDel);
    }
    wrap.appendChild(row);
  }
}

function renderPeople() {
  const wrap = $("peopleList");
  const open = openByPerson();
  const seats = seatMap();
  const people = [...(state.people || [])].sort((a, b) => {
    const aa = a.active === false ? 1 : 0;
    const bb = b.active === false ? 1 : 0;
    return aa - bb || String(a.name).localeCompare(String(b.name), "uk");
  });
  $("peopleCount").textContent = String(people.length);
  wrap.innerHTML = "";
  for (const person of people) {
    const asg = open[person.id];
    const seat = asg ? seats[asg.seatId] : null;
    const row = document.createElement("article");
    row.className = `person${person.active === false ? " is-archived" : ""}`;
    row.innerHTML = `
      <div class="avatar">${escapeHtml(initials(person.name))}</div>
      <div class="person-main">
        <strong>${escapeHtml(person.name)}</strong>
        <span>${seat ? `На посаді: ${escapeHtml(seat.label)}` : person.active === false ? "В архіві" : "Без посади"}</span>
      </div>
    `;
    const tag = document.createElement("span");
    tag.className = `tag${person.active === false ? " off" : seat ? " on" : ""}`;
    tag.textContent = person.active === false ? "архів" : seat ? seat.code : "вільна";
    row.appendChild(tag);
    if (person.active !== false) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn danger";
      btn.textContent = "В архів";
      btn.addEventListener("click", () => archivePerson(person.id));
      row.appendChild(btn);
    }
    wrap.appendChild(row);
  }
}

function renderHistory() {
  const wrap = $("histList");
  const people = personMap();
  const seats = seatMap();
  const rows = [...(state.assignments || [])].sort((a, b) => String(b.from || "").localeCompare(String(a.from || "")));
  $("histCount").textContent = String(rows.length);
  wrap.innerHTML = "";
  for (const a of rows) {
    const person = people[a.personId];
    const seat = seats[a.seatId];
    const div = document.createElement("div");
    div.className = "hist-row";
    div.innerHTML = `
      <div class="when">${escapeHtml(formatWhen(a.from))}</div>
      <div><strong>${escapeHtml(person?.name || a.personId)}</strong> → ${escapeHtml(seat?.label || a.seatId)}</div>
      <div class="state ${a.to ? "" : "open"}">${a.to ? `до ${escapeHtml(formatWhen(a.to))}` : "зараз на посаді"}</div>
    `;
    wrap.appendChild(div);
  }
}

function render() {
  const filled = Object.keys(openBySeat()).length;
  const seats = (state.seats || []).filter((s) => s.active !== false).length;
  const activePeople = (state.people || []).filter((p) => p.active !== false).length;
  if (!$("banner").dataset.locked) {
    flash(`Посад: ${seats} · зайнято: ${filled} · активних людей: ${activePeople}. Клацай «Зняти» / «Посадити».`);
  }
  renderSeats();
  renderPeople();
  renderHistory();
}

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

async function boot() {
  const res = await fetch("data.json", { cache: "no-store" });
  seed = await res.json();
  const saved = localStorage.getItem(STORE_KEY);
  state = saved ? JSON.parse(saved) : clone(seed);
  $("btnReset").addEventListener("click", reset);
  $("addSeatForm").addEventListener("submit", (e) => {
    e.preventDefault();
    addSeat($("newSeatRole").value);
  });
  $("addPersonForm").addEventListener("submit", (e) => {
    e.preventDefault();
    addPerson($("newPersonName").value);
    $("newPersonName").value = "";
  });
  $("assignForm").addEventListener("submit", (e) => {
    const val = e.submitter?.value || "ok";
    if (val === "cancel") {
      assignSeatId = null;
      return;
    }
    e.preventDefault();
    assignSelected($("assignPerson").value);
    $("assignDialog").close();
  });
  render();
}

boot().catch((err) => {
  flash(`Не вдалось завантажити data.json: ${err.message}`);
});
