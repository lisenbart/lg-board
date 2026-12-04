const MONTHS = [
  "January", "February", "March", "April", "May", "June",
  "July", "August", "September", "October", "November", "December",
];
const STATUS_CLASS = {
  new: "status-new",
  wip: "status-wip",
  revision: "status-revision",
  tlcheck: "status-tlcheck",
  check: "status-check",
  artready: "status-todev",
  done: "status-done",
  approve: "status-approve",
  preview: "status-preview",
  finalize: "status-finalize",
  closed: "status-closed",
  paused: "status-paused",
  cancelled: "status-cancelled",
};

const cabinetsEl = document.getElementById("cabinets");
const filtersEl = document.getElementById("filters");
const boardEl = document.getElementById("board");
const stateEl = document.getElementById("state");
const noteEl = document.getElementById("note");
const modePill = document.getElementById("modePill");
const boardTitle = document.getElementById("boardTitle");
const dirPill = document.getElementById("dirPill");
const monthLabelEl = document.getElementById("monthLabel");
const monthPrev = document.getElementById("monthPrev");
const monthNext = document.getElementById("monthNext");
const shade = document.getElementById("shade");
const cardName = document.getElementById("cardName");
const cardMeta = document.getElementById("cardMeta");
const cardFacts = document.getElementById("cardFacts");
const cardSeats = document.getElementById("cardSeats");
const cardUpdates = document.getElementById("cardUpdates");
const cardNote = document.getElementById("cardNote");

let pack = null;
let cabinetId = "";
let direction = "";
let month = "";
let placeId = "";

function monthName(ym) {
  const parts = String(ym || "").split("-");
  const index = Number(parts[1]) - 1;
  if (!parts[0] || !(index >= 0 && index < 12)) return ym || "All months";
  return MONTHS[index] + " " + parts[0];
}

function shortDate(iso) {
  const parts = String(iso || "").split("-");
  if (parts.length < 3 || !parts[2]) return "—";
  return parts[2] + "." + parts[1];
}

function whenLabel(iso) {
  const date = new Date(iso);
  if (!iso || Number.isNaN(date.getTime())) return iso || "—";
  return new Intl.DateTimeFormat("uk-UA", {
    timeZone: "Europe/Warsaw",
    day: "numeric",
    month: "long",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

function valuesOf(order) {
  return (order && order.values) || {};
}

function seatTitle(seat) {
  return seat.name || seat.seatLabel || "Без імені";
}

function whoSummary(order) {
  const seats = valuesOf(order).who || [];
  if (!seats.length) return "—";
  const first = seatTitle(seats[0]);
  return seats.length === 1 ? first : first + " +" + (seats.length - 1);
}

function directionLabel(id) {
  return id === "playables" ? "Playables" : "MGX";
}

function setState(text) {
  stateEl.hidden = !text;
  stateEl.textContent = text || "";
}

function fact(label, value) {
  const dt = document.createElement("dt");
  dt.textContent = label;
  const dd = document.createElement("dd");
  dd.textContent = value;
  cardFacts.append(dt, dd);
}

function closeCard() {
  shade.hidden = true;
}

function openCard(order, cabinet) {
  const values = valuesOf(order);
  cardName.textContent = order.name || "Untitled";
  cardMeta.textContent = (cabinet.label || cabinet.id) + " · " + directionLabel(order.direction) + " · " + (order.line || "—");
  cardFacts.replaceChildren();
  fact("Time", String(values.hours ?? order.hours ?? 0) + "h");
  fact("Status", order.statusLabel || order.status || "—");
  fact("Dead Line", values.deadline ? shortDate(values.deadline) : "—");
  fact("Month", monthName(order.month));
  cardSeats.replaceChildren();
  const seats = values.who || [];
  if (!seats.length) {
    const empty = document.createElement("li");
    empty.textContent = "Ніхто не призначений";
    cardSeats.append(empty);
  }
  for (const seat of seats) {
    const li = document.createElement("li");
    const name = document.createElement("b");
    name.textContent = seat.name || "Немає в списку людей";
    const meta = document.createElement("span");
    meta.textContent = (seat.seatLabel || seat.seat || "Seat") + " · " + (seat.hours ?? 0) + "h";
    li.append(name, meta);
    cardSeats.append(li);
  }
  cardUpdates.replaceChildren();
  const updates = order.updates || [];
  if (!updates.length) {
    const empty = document.createElement("li");
    empty.textContent = "Оновлень ще немає";
    cardUpdates.append(empty);
  }
  for (const update of updates) {
    const li = document.createElement("li");
    const time = document.createElement("time");
    time.dateTime = update.at || "";
    time.textContent = whenLabel(update.at);
    const text = document.createElement("p");
    text.textContent = update.text || "—";
    li.append(time, text);
    cardUpdates.append(li);
  }
  cardNote.textContent = pack.sample
    ? "Це зразок. Кнопка нічого не записує в живий борд."
    : "Картка відкрита для перегляду. Ця сторінка нічого не записує.";
  shade.hidden = false;
  document.getElementById("closeCard").focus();
}

async function loadSample() {
  const local = await fetch("sample.json", { cache: "no-store" });
  if (local.ok) return local.json();
  const api = await fetch("/api/constructor/sample", { cache: "no-store" });
  if (!api.ok) throw new Error("sample " + api.status);
  return api.json();
}

async function boardOf(id) {
  if (pack.boards && pack.boards[id]) return pack.boards[id];
  const res = await fetch("/api/constructor?cabinet=" + encodeURIComponent(id), {
    credentials: "same-origin",
    cache: "no-store",
  });
  if (!res.ok) throw new Error("cabinet " + res.status);
  const data = await res.json();
  pack.boards[id] = data;
  return data;
}

function monthsFor(board) {
  const seen = new Set();
  for (const order of board.orders || []) {
    if (order.direction === direction && order.month) seen.add(order.month);
  }
  return [...seen].sort();
}

function pickMonth(board) {
  const active = {};
  const all = {};
  for (const order of board.orders || []) {
    if (order.direction !== direction || !order.month) continue;
    all[order.month] = (all[order.month] || 0) + 1;
    if (order.status !== "closed" && order.status !== "cancelled") active[order.month] = (active[order.month] || 0) + 1;
  }
  const pool = Object.keys(active).length ? active : all;
  month = Object.keys(pool).sort((a, b) => pool[b] - pool[a] || (a < b ? 1 : -1))[0] || "";
}

function pickDefaults(board) {
  const dirs = (board.cabinet && board.cabinet.directions) || [];
  const counts = {};
  for (const order of board.orders || []) counts[order.direction] = (counts[order.direction] || 0) + 1;
  direction = dirs.slice().sort((a, b) => (counts[b] || 0) - (counts[a] || 0))[0] || dirs[0] || "";
  pickMonth(board);
  placeId = "";
}

function renderCabinets() {
  cabinetsEl.replaceChildren();
  for (const cab of pack.cabinets || []) {
    const group = document.createElement("div");
    group.className = "nav-group";
    group.dataset.client = cab.id;
    const head = document.createElement("button");
    head.type = "button";
    head.className = "nav-group-h";
    head.setAttribute("aria-pressed", cab.id === cabinetId ? "true" : "false");
    const name = document.createElement("span");
    name.textContent = cab.label || cab.id;
    head.append(name);
    head.addEventListener("click", () => {
      cabinetId = cab.id;
      direction = "";
      month = "";
      placeId = "";
      closeCard();
      render().catch((err) => setState(String(err.message || err)));
    });
    group.append(head);
    const dirs = cab.directions || [];
    if (dirs.length > 1) {
      for (const id of dirs) {
        const item = document.createElement("button");
        item.type = "button";
        item.className = "nav-item";
        item.textContent = directionLabel(id);
        item.setAttribute("aria-pressed", cab.id === cabinetId && id === direction ? "true" : "false");
        item.addEventListener("click", () => {
          const same = cabinetId === cab.id;
          cabinetId = cab.id;
          direction = id;
          if (!same) month = "";
          placeId = "";
          closeCard();
          render().catch((err) => setState(String(err.message || err)));
        });
        group.append(item);
      }
    }
    cabinetsEl.append(group);
  }
}

function visibleOrders(board) {
  return (board.orders || []).filter((order) => {
    if (order.direction !== direction) return false;
    if (month && order.month !== month) return false;
    if (placeId && order.placeId !== placeId) return false;
    return true;
  });
}

function renderFilters(board) {
  filtersEl.replaceChildren();
  const places = (board.places || []).filter((row) => row.direction === direction);
  if (places.length < 2) return;
  const all = document.createElement("button");
  all.type = "button";
  all.className = "chip";
  all.textContent = "All lines";
  all.setAttribute("aria-pressed", placeId ? "false" : "true");
  all.addEventListener("click", () => {
    placeId = "";
    renderFilters(board);
    renderBoard(board);
  });
  filtersEl.append(all);
  for (const place of places) {
    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = "chip";
    chip.textContent = place.line;
    chip.setAttribute("aria-pressed", place.id === placeId ? "true" : "false");
    chip.addEventListener("click", () => {
      placeId = place.id;
      renderFilters(board);
      renderBoard(board);
    });
    filtersEl.append(chip);
  }
}

function renderMonth(board) {
  const months = monthsFor(board);
  const index = months.indexOf(month);
  monthLabelEl.textContent = month ? monthName(month) : "All months";
  monthPrev.disabled = index <= 0;
  monthNext.disabled = index < 0 || index >= months.length - 1;
  monthPrev.onclick = () => {
    if (index > 0) {
      month = months[index - 1];
      renderMonth(board);
      renderBoard(board);
    }
  };
  monthNext.onclick = () => {
    if (index >= 0 && index < months.length - 1) {
      month = months[index + 1];
      renderMonth(board);
      renderBoard(board);
    }
  };
}

function cell(className, text) {
  const node = document.createElement("div");
  node.className = "cell " + className;
  node.textContent = text;
  return node;
}

function renderBoard(board) {
  const cabinet = board.cabinet || { id: cabinetId, label: cabinetId };
  boardTitle.textContent = (cabinet.label || cabinet.id) + (direction ? " " + directionLabel(direction) : "");
  dirPill.hidden = !direction;
  dirPill.textContent = directionLabel(direction);
  boardEl.replaceChildren();
  const columns = (board.conveyors || []).filter((col) => col.direction === direction);
  const rank = new Map(columns.map((col, index) => [col.id, index]));
  const orders = visibleOrders(board).slice().sort((a, b) => {
    const left = rank.has(a.conveyorId) ? rank.get(a.conveyorId) : 999;
    const right = rank.has(b.conveyorId) ? rank.get(b.conveyorId) : 999;
    return left - right || a.name.localeCompare(b.name);
  });
  const sheet = document.createElement("section");
  sheet.className = "group sheet";
  const head = document.createElement("div");
  head.className = "cols";
  const frozenHead = document.createElement("div");
  frozenHead.className = "frozen";
  frozenHead.append(cell("", "Line"), cell("", "Project"));
  const metaHead = document.createElement("div");
  metaHead.className = "meta";
  metaHead.append(cell("", "Time"), cell("", "Status"), cell("", "Who"), cell("", "Dead Line"));
  head.append(frozenHead, metaHead);
  sheet.append(head);
  if (!orders.length) {
    const empty = document.createElement("div");
    empty.className = "empty-row";
    empty.textContent = "No projects in " + (month ? monthName(month) : "this view");
    sheet.append(empty);
    setState("");
  } else {
    setState("");
  }
  let previous = "";
  for (const order of orders) {
    const row = document.createElement("button");
    row.type = "button";
    row.className = "row" + (previous && previous !== order.status ? " status-gap" : "") + (order.urgent ? " is-urgent" : "");
    previous = order.status;
    const frozen = document.createElement("div");
    frozen.className = "frozen";
    const line = document.createElement("span");
    line.className = "line line-" + (order.line || "");
    line.textContent = order.line || "—";
    const project = cell("project", order.name || "Untitled");
    frozen.append(line, project);
    const meta = document.createElement("div");
    meta.className = "meta";
    const values = valuesOf(order);
    const status = document.createElement("span");
    status.className = "pill " + (STATUS_CLASS[order.status] || "status-paused");
    status.textContent = order.statusLabel || order.status || "—";
    const statusCell = document.createElement("div");
    statusCell.className = "cell";
    statusCell.append(status);
    meta.append(
      cell("", String(values.hours ?? order.hours ?? 0) + "h"),
      statusCell,
      cell("", whoSummary(order)),
      cell("", values.deadline ? shortDate(values.deadline) : "—"),
    );
    row.append(frozen, meta);
    row.addEventListener("click", () => openCard(order, cabinet));
    sheet.append(row);
  }
  boardEl.append(sheet);
}

async function render() {
  renderCabinets();
  setState("Відкриваю кабінет…");
  const board = await boardOf(cabinetId);
  if (!direction) pickDefaults(board);
  else if (!month) pickMonth(board);
  renderCabinets();
  renderMonth(board);
  renderFilters(board);
  renderBoard(board);
}

document.getElementById("closeCard").addEventListener("click", closeCard);
shade.addEventListener("click", (event) => {
  if (event.target === shade) closeCard();
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") closeCard();
});

async function boot() {
  setState("Завантаження…");
  try {
    pack = await loadSample();
    modePill.textContent = "Зразок";
    noteEl.textContent = "Зразок. Клік нічого не записує в живий борд.";
  } catch (err) {
    setState("Дошка не відкрилась. " + (err && err.message ? err.message : ""));
    noteEl.textContent = "Немає даних для дошки.";
    return;
  }
  if (!pack.cabinetIds || !pack.cabinetIds.length) {
    setState("Кабінетів немає.");
    return;
  }
  cabinetId = pack.cabinetIds[0];
  try {
    await render();
  } catch (err) {
    setState("Кабінет не відкрився. " + (err && err.message ? err.message : ""));
  }
}

boot();
