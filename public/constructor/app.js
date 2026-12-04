const MONEY = {
  month_end: "за місяць",
  prepaid_hours: "пакет годин",
  quote_po: "кошторис",
};
const MONTHS = [
  "січень",
  "лютий",
  "березень",
  "квітень",
  "травень",
  "червень",
  "липень",
  "серпень",
  "вересень",
  "жовтень",
  "листопад",
  "грудень",
];
const MONTHS_OF = [
  "січня",
  "лютого",
  "березня",
  "квітня",
  "травня",
  "червня",
  "липня",
  "серпня",
  "вересня",
  "жовтня",
  "листопада",
  "грудня",
];
const ACCENT = {
  new: "#ff793d",
  wip: "#4c8bf5",
  check: "#1a9ad8",
  revision: "#e53935",
  tlcheck: "#a25ddc",
  clientart: "#66ccff",
  artready: "#7b6cf0",
  done: "#037f4c",
  preview: "#fdab3d",
  finalize: "#65a30d",
  approve: "#0073ea",
  closed: "#676879",
  paused: "#9799a6",
  cancelled: "#323338",
};

const cabinetsEl = document.getElementById("cabinets");
const filtersEl = document.getElementById("filters");
const boardEl = document.getElementById("board");
const stateEl = document.getElementById("state");
const noteEl = document.getElementById("note");
const modePill = document.getElementById("modePill");
const shade = document.getElementById("shade");
const drawer = document.getElementById("drawer");
const cardName = document.getElementById("cardName");
const cardFacts = document.getElementById("cardFacts");
const whoTitle = document.getElementById("whoTitle");
const cardSeats = document.getElementById("cardSeats");
const cardNote = document.getElementById("cardNote");

let pack = null;
let cabinetId = "";
let direction = "";
let month = "";
let placeId = "";

function monthLabel(ym) {
  const parts = String(ym || "").split("-");
  const index = Number(parts[1]) - 1;
  if (!parts[0] || !(index >= 0 && index < 12)) return ym || "без місяця";
  const name = MONTHS[index];
  return name.charAt(0).toUpperCase() + name.slice(1) + " " + parts[0];
}

function dateLabel(iso) {
  const parts = String(iso || "").split("-");
  const index = Number(parts[1]) - 1;
  const day = Number(parts[2]);
  if (!parts[0] || !(index >= 0 && index < 12) || !day) return iso ? String(iso) : "—";
  return day + " " + MONTHS_OF[index] + " " + parts[0];
}

function valuesOf(order) {
  return (order && order.values) || {};
}

function seatTitle(seat) {
  return seat.name || seat.seatLabel || "Без імені";
}

function whoSummary(order) {
  const seats = valuesOf(order).who || [];
  if (!seats.length) return "";
  const first = seatTitle(seats[0]);
  if (seats.length === 1) return first;
  return first + " +" + (seats.length - 1);
}

function setState(text) {
  if (!text) {
    stateEl.hidden = true;
    stateEl.textContent = "";
    return;
  }
  stateEl.hidden = false;
  stateEl.textContent = text;
}

function fact(label, value) {
  const dt = document.createElement("dt");
  dt.textContent = label;
  const dd = document.createElement("dd");
  dd.textContent = value;
  cardFacts.append(dt, dd);
}

function closeCard() {
  drawer.hidden = true;
  shade.hidden = true;
}

function openCard(order, cabinet) {
  const values = valuesOf(order);
  cardName.textContent = order.name || "Без назви";
  cardFacts.replaceChildren();
  fact("Кабінет", cabinet.label || cabinet.id);
  fact("Напрямок", order.direction === "playables" ? "Playables" : "MGX");
  fact("Місце", order.line || "—");
  fact("Статус", order.statusLabel || order.status || "—");
  fact("Години", String(values.hours ?? order.hours ?? 0));
  fact("Термін", dateLabel(values.deadline));
  fact("Місяць", monthLabel(order.month));
  if (order.urgent) fact("Позначка", "Терміново");
  const seats = values.who || [];
  whoTitle.textContent = "Хто сидить";
  cardSeats.replaceChildren();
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
    meta.textContent = (seat.seatLabel || seat.seat || "Місце") + " · " + (seat.hours ?? 0) + " год";
    li.append(name, meta);
    cardSeats.append(li);
  }
  cardNote.textContent = pack.sample
    ? "Це зразок. Кнопка нічого не записує в живий борд."
    : "Картка відкрита для перегляду. Ця сторінка нічого не записує.";
  shade.hidden = false;
  drawer.hidden = false;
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

function pickDefaults(board) {
  const dirs = (board.cabinet && board.cabinet.directions) || [];
  const counts = {};
  for (const order of board.orders || []) {
    counts[order.direction] = (counts[order.direction] || 0) + 1;
  }
  direction = dirs.slice().sort((a, b) => (counts[b] || 0) - (counts[a] || 0))[0] || dirs[0] || "";
  const active = {};
  const all = {};
  for (const order of board.orders || []) {
    if (order.direction !== direction || !order.month) continue;
    all[order.month] = (all[order.month] || 0) + 1;
    if (order.status !== "closed" && order.status !== "cancelled") active[order.month] = (active[order.month] || 0) + 1;
  }
  const pool = Object.keys(active).length ? active : all;
  month = Object.keys(pool).sort((a, b) => pool[b] - pool[a] || (a < b ? 1 : -1))[0] || "";
  placeId = "";
}

function renderCabinets() {
  cabinetsEl.replaceChildren();
  const title = document.createElement("h2");
  title.textContent = "Кабінети";
  cabinetsEl.append(title);
  for (const cab of pack.cabinets || []) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "cab";
    btn.setAttribute("aria-pressed", cab.id === cabinetId ? "true" : "false");
    const name = document.createElement("span");
    name.textContent = cab.label || cab.id;
    const meta = document.createElement("small");
    meta.textContent = MONEY[cab.money] || cab.money || "";
    btn.append(name, meta);
    btn.addEventListener("click", () => {
      cabinetId = cab.id;
      direction = "";
      month = "";
      placeId = "";
      closeCard();
      render().catch((err) => setState(String(err.message || err)));
    });
    cabinetsEl.append(btn);
  }
}

function addSelect(label, value, options, onChange) {
  const wrap = document.createElement("label");
  wrap.textContent = label;
  const select = document.createElement("select");
  for (const opt of options) {
    const node = document.createElement("option");
    node.value = opt.value;
    node.textContent = opt.label;
    if (opt.value === value) node.selected = true;
    select.append(node);
  }
  select.addEventListener("change", () => onChange(select.value));
  wrap.append(select);
  filtersEl.append(wrap);
}

function renderFilters(board) {
  filtersEl.replaceChildren();
  const dirs = (board.cabinet && board.cabinet.directions) || [];
  if (dirs.length > 1) {
    addSelect(
      "Напрямок",
      direction,
      dirs.map((id) => ({ value: id, label: id === "playables" ? "Playables" : "MGX" })),
      (value) => {
        direction = value;
        placeId = "";
        renderBoard(board);
        renderFilters(board);
      },
    );
  }
  const months = [];
  const seen = new Set();
  for (const order of board.orders || []) {
    if (order.direction !== direction || !order.month || seen.has(order.month)) continue;
    seen.add(order.month);
    months.push(order.month);
  }
  months.sort();
  addSelect(
    "Місяць",
    month,
    [{ value: "", label: "Усі місяці" }].concat(months.map((ym) => ({ value: ym, label: monthLabel(ym) }))),
    (value) => {
      month = value;
      renderBoard(board);
    },
  );
  const places = (board.places || []).filter((row) => row.direction === direction);
  const row = document.createElement("div");
  row.className = "chiprow";
  const all = document.createElement("button");
  all.type = "button";
  all.className = "chip";
  all.textContent = "Усі місця";
  all.setAttribute("aria-pressed", placeId ? "false" : "true");
  all.addEventListener("click", () => {
    placeId = "";
    renderFilters(board);
    renderBoard(board);
  });
  row.append(all);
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
    row.append(chip);
  }
  filtersEl.append(row);
  const fields = board.fields || [];
  if (fields.length) {
    const strip = document.createElement("p");
    strip.className = "fieldstrip";
    strip.textContent = "Поля: " + fields.map((field) => field.label).join(" · ");
    filtersEl.append(strip);
  }
}

function renderBoard(board) {
  boardEl.replaceChildren();
  const columns = (board.conveyors || []).filter((col) => col.direction === direction);
  const orders = (board.orders || []).filter((order) => {
    if (order.direction !== direction) return false;
    if (month && order.month !== month) return false;
    if (placeId && order.placeId !== placeId) return false;
    return true;
  });
  if (!columns.length) {
    setState("У цьому кабінеті ще немає колонок.");
    return;
  }
  if (!orders.length) {
    setState("У цьому перегляді карток немає. Колонки лишаються — це конвеєр кабінету.");
  } else {
    setState("");
  }
  for (const column of columns) {
    const cards = orders.filter((order) => order.conveyorId === column.id);
    const col = document.createElement("section");
    col.className = "column";
    const head = document.createElement("header");
    const title = document.createElement("b");
    title.textContent = column.label || column.status;
    const count = document.createElement("span");
    count.className = "count";
    count.textContent = String(cards.length);
    head.append(title, count);
    const list = document.createElement("div");
    list.className = "cards";
    if (!cards.length) {
      const empty = document.createElement("div");
      empty.className = "empty-col";
      empty.textContent = "Порожньо";
      list.append(empty);
    }
    for (const order of cards) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "card";
      btn.style.setProperty("--accent", ACCENT[order.status] || "#676879");
      const values = valuesOf(order);
      const name = document.createElement("strong");
      name.textContent = order.name || "Без назви";
      const meta = document.createElement("span");
      const bits = [(order.line || "—") + " · " + (values.hours ?? order.hours ?? 0) + " год"];
      if (values.deadline) bits.push(dateLabel(values.deadline));
      meta.textContent = bits.join(" · ");
      btn.append(name, meta);
      const who = whoSummary(order);
      if (who) {
        const sitting = document.createElement("span");
        sitting.className = "who";
        sitting.textContent = who;
        btn.append(sitting);
      }
      if (order.urgent) {
        const flag = document.createElement("span");
        flag.className = "urgent";
        flag.textContent = "Терміново";
        btn.append(flag);
      }
      btn.addEventListener("click", () => openCard(order, board.cabinet || { id: cabinetId, label: cabinetId }));
      list.append(btn);
    }
    col.append(head, list);
    boardEl.append(col);
  }
  const firstWithCard = boardEl.querySelector(".card");
  const column = firstWithCard && firstWithCard.closest(".column");
  if (!column) {
    boardEl.scrollLeft = 0;
    return;
  }
  const delta = column.getBoundingClientRect().left - boardEl.getBoundingClientRect().left;
  boardEl.scrollLeft += delta - 8;
}

async function render() {
  renderCabinets();
  setState("Відкриваю кабінет…");
  const board = await boardOf(cabinetId);
  if (!direction) pickDefaults(board);
  renderFilters(board);
  renderBoard(board);
}

document.getElementById("closeCard").addEventListener("click", closeCard);
shade.addEventListener("click", closeCard);
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") closeCard();
});

async function boot() {
  setState("Завантаження…");
  try {
    pack = await loadSample();
    modePill.textContent = "Зразок";
    noteEl.textContent = "Зразок карток. Клік відкриває картку і нічого не записує в живий борд.";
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
