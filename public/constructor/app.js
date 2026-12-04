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
const DRAFT_KEY = "lg-constructor-drafts-v1";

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
const formShade = document.getElementById("formShade");
const formTitle = document.getElementById("formTitle");
const formFields = document.getElementById("formFields");
const formNote = document.getElementById("formNote");
const cardName = document.getElementById("cardName");
const cardMeta = document.getElementById("cardMeta");
const cardFacts = document.getElementById("cardFacts");
const cardSeats = document.getElementById("cardSeats");
const cardUpdates = document.getElementById("cardUpdates");
const cardNote = document.getElementById("cardNote");
const draftEdit = document.getElementById("draftEdit");
const editFields = document.getElementById("editFields");

let pack = null;
let drafts = [];
let cabinetId = "";
let direction = "";
let month = "";
let placeId = "";
let formMode = "";
let activeOrderId = "";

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

function nowMonth() {
  const d = new Date();
  return d.getUTCFullYear() + "-" + String(d.getUTCMonth() + 1).padStart(2, "0");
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

function closeForm() {
  formShade.hidden = true;
  formMode = "";
}

function loadDrafts() {
  try {
    const raw = JSON.parse(localStorage.getItem(DRAFT_KEY) || "[]");
    drafts = Array.isArray(raw) ? raw.filter((row) => row && row.board && row.board.cabinet) : [];
  } catch (_) {
    drafts = [];
  }
}

function saveDrafts() {
  localStorage.setItem(DRAFT_KEY, JSON.stringify(drafts));
}

function draftById(id) {
  return drafts.find((row) => row.board.cabinet.id === id);
}

function allCabinets() {
  return (pack.cabinets || []).concat(drafts.map((row) => row.board.cabinet));
}

function cloneBoard(board) {
  return JSON.parse(JSON.stringify(board));
}

function rewriteIds(board, fromId, toId, label) {
  const text = JSON.stringify(board).split(fromId).join(toId);
  const next = JSON.parse(text);
  next.draft = true;
  next.cabinet.id = toId;
  next.cabinet.label = label;
  next.cabinet.draft = true;
  next.cabinet.builtin = false;
  next.cabinets = [next.cabinet];
  next.cabinetIds = [toId];
  if (next.cabinet.boardLabel) {
    for (const key of Object.keys(next.cabinet.boardLabel)) {
      next.cabinet.boardLabel[key] = label.toUpperCase() + " " + (pack.templates.find((t) => t.id === next.cabinet.pipeline)?.label || key);
    }
  }
  return next;
}

function recount(board) {
  const heldPlace = {};
  const heldCol = {};
  for (const order of board.orders || []) {
    heldPlace[order.placeId] = (heldPlace[order.placeId] || 0) + 1;
    heldCol[order.conveyorId] = (heldCol[order.conveyorId] || 0) + 1;
  }
  for (const place of board.places || []) place.orders = heldPlace[place.id] || 0;
  for (const col of board.conveyors || []) col.orders = heldCol[col.id] || 0;
  board.updates = (board.orders || []).flatMap((order) => order.updates || []);
  board.counts = {
    orders: (board.orders || []).length,
    byStatus: {},
    byDirection: {},
    byLine: {},
  };
  for (const order of board.orders || []) {
    board.counts.byStatus[order.status] = (board.counts.byStatus[order.status] || 0) + 1;
    board.counts.byDirection[order.direction] = (board.counts.byDirection[order.direction] || 0) + 1;
    board.counts.byLine[order.line] = (board.counts.byLine[order.line] || 0) + 1;
  }
}

function renderCardBody(order, cabinet) {
  const values = valuesOf(order);
  cardName.textContent = order.name || "Untitled";
  cardMeta.textContent = (cabinet.label || cabinet.id) + " · " + directionLabel(order.direction) + " · " + (order.line || "—");
  cardFacts.replaceChildren();
  if (!cabinet.draft) {
    fact("Time", String(values.hours ?? order.hours ?? 0) + "h");
    fact("Status", order.statusLabel || order.status || "—");
    fact("Dead Line", values.deadline ? shortDate(values.deadline) : "—");
    fact("Month", monthName(order.month));
  } else {
    fact("Month", monthName(order.month));
  }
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
  cardNote.textContent = cabinet.draft
    ? "Чернетка в цьому браузері. Зміни лишаються тут і не йдуть у живий борд."
    : pack.sample
      ? "Це зразок. Кнопка нічого не записує в живий борд."
      : "Картка відкрита для перегляду. Ця сторінка нічого не записує.";
}

function fillDraftEdit(order, board) {
  editFields.replaceChildren();
  const name = document.createElement("input");
  name.name = "name";
  name.required = true;
  name.value = order.name || "";
  const line = document.createElement("select");
  line.name = "line";
  for (const place of (board.places || []).filter((row) => row.direction === order.direction)) {
    const opt = document.createElement("option");
    opt.value = place.line;
    opt.textContent = place.line;
    if (place.line === order.line) opt.selected = true;
    line.append(opt);
  }
  const status = document.createElement("select");
  status.name = "status";
  for (const col of (board.conveyors || []).filter((row) => row.direction === order.direction)) {
    const opt = document.createElement("option");
    opt.value = col.status;
    opt.textContent = col.label;
    if (col.status === order.status) opt.selected = true;
    status.append(opt);
  }
  const hours = document.createElement("input");
  hours.name = "hours";
  hours.type = "number";
  hours.min = "0";
  hours.step = "0.1";
  hours.value = String(valuesOf(order).hours ?? order.hours ?? 0);
  const who = document.createElement("input");
  who.name = "who";
  who.value = ((valuesOf(order).who || [])[0] || {}).name || "";
  const deadline = document.createElement("input");
  deadline.name = "deadline";
  deadline.type = "date";
  deadline.value = valuesOf(order).deadline || "";
  editFields.append(
    field("Project", name),
    field("Line", line),
    field("Status", status),
    field("Time (h)", hours),
    field("Who", who),
    field("Dead Line", deadline),
  );
}

function patchDraftOrder(board, order, data) {
  const before = {
    name: order.name,
    line: order.line,
    status: order.status,
    hours: order.hours,
    deadline: valuesOf(order).deadline || "",
    who: ((valuesOf(order).who || [])[0] || {}).name || "",
  };
  const dir = order.direction;
  if ("name" in data) order.name = String(data.name || "").trim() || order.name;
  if ("line" in data) {
    const line = String(data.line || "").trim().toUpperCase() || order.line;
    order.line = line;
    order.placeId = board.cabinet.id + ":" + dir + ":" + line;
    if (!(board.places || []).some((place) => place.id === order.placeId)) {
      board.places.push({
        kind: "place",
        id: order.placeId,
        cabinetId: board.cabinet.id,
        direction: dir,
        line,
        label: line,
        declared: false,
        drive: "",
        orders: 0,
      });
    }
  }
  if ("status" in data) {
    const status = String(data.status || order.status);
    const col = (board.conveyors || []).find((row) => row.direction === dir && row.status === status);
    order.status = status;
    order.statusLabel = (col && col.label) || status;
    order.conveyorId = board.cabinet.id + ":" + dir + ":" + status;
  }
  const values = { ...(order.values || {}) };
  if ("hours" in data) {
    const hours = Number(data.hours) || 0;
    order.hours = hours;
    values.hours = hours;
    if (values.who && values.who[0]) values.who = [{ ...values.who[0], hours }];
  }
  if ("deadline" in data) values.deadline = String(data.deadline || "").slice(0, 10);
  if ("who" in data) {
    const whoName = String(data.who || "").trim();
    const hours = Number(values.hours ?? order.hours) || 0;
    values.who = whoName
      ? [{ personId: "draft-who", name: whoName, role: "", seat: "assignee", seatLabel: "Веде", hours }]
      : [];
  }
  order.values = values;
  const after = {
    name: order.name,
    line: order.line,
    status: order.status,
    hours: order.hours,
    deadline: values.deadline || "",
    who: ((values.who || [])[0] || {}).name || "",
  };
  const changed = Object.keys(before).filter((key) => before[key] !== after[key]);
  if (changed.length) {
    order.updates = order.updates || [];
    order.updates.unshift({
      kind: "update",
      id: order.id + ":" + order.updates.length,
      orderId: order.id,
      at: new Date().toISOString().replace(/\.\d{3}Z$/, "Z"),
      text: "Updated " + changed.map((key) => key + ": " + (before[key] || "—") + " → " + (after[key] || "—")).join("; "),
    });
  }
  recount(board);
  saveDrafts();
  return order;
}

function deleteDraftOrder(board, orderId) {
  board.orders = (board.orders || []).filter((row) => row.id !== orderId);
  recount(board);
  saveDrafts();
}

function openCard(order, cabinet) {
  activeOrderId = order.id;
  const board = draftById(cabinet.id)?.board;
  renderCardBody(order, cabinet);
  if (cabinet.draft && board) {
    draftEdit.hidden = false;
    fillDraftEdit(order, board);
  } else {
    draftEdit.hidden = true;
    editFields.replaceChildren();
  }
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
  const draft = draftById(id);
  if (draft) return draft.board;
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

function field(label, input) {
  const wrap = document.createElement("label");
  wrap.className = "field";
  const title = document.createElement("span");
  title.textContent = label;
  wrap.append(title, input);
  return wrap;
}

function openCabinetForm() {
  formMode = "cabinet";
  formTitle.textContent = "Новий кабінет";
  formNote.textContent = "Чернетка лишається в цьому браузері. Живий борд не змінюється.";
  formFields.replaceChildren();
  const name = document.createElement("input");
  name.name = "label";
  name.required = true;
  name.placeholder = "Acme Ads";
  const pipeline = document.createElement("select");
  pipeline.name = "pipeline";
  for (const tmpl of pack.templates || []) {
    const opt = document.createElement("option");
    opt.value = tmpl.id;
    opt.textContent = tmpl.label;
    pipeline.append(opt);
  }
  const lines = document.createElement("input");
  lines.name = "lines";
  lines.placeholder = "DX, DD";
  const money = document.createElement("select");
  money.name = "money";
  for (const [value, label] of [
    ["month_end", "за місяць"],
    ["prepaid_hours", "пакет годин"],
    ["quote_po", "кошторис"],
  ]) {
    const opt = document.createElement("option");
    opt.value = value;
    opt.textContent = label;
    money.append(opt);
  }
  const syncLines = () => {
    const tmpl = (pack.templates || []).find((row) => row.id === pipeline.value);
    if (tmpl && !lines.dataset.touched) lines.value = (tmpl.defaultLines || []).join(", ");
  };
  pipeline.addEventListener("change", syncLines);
  lines.addEventListener("input", () => {
    lines.dataset.touched = "1";
  });
  syncLines();
  formFields.append(
    field("Назва", name),
    field("Шаблон конвеєра", pipeline),
    field("Лінії (місця)", lines),
    field("Оплата", money),
  );
  formShade.hidden = false;
  name.focus();
}

function openOrderForm(board) {
  formMode = "order";
  formTitle.textContent = "Нова картка";
  formNote.textContent = "Картка лишається в чернетці цього браузера.";
  formFields.replaceChildren();
  const name = document.createElement("input");
  name.name = "name";
  name.required = true;
  name.placeholder = "Project name";
  const line = document.createElement("select");
  line.name = "line";
  for (const place of (board.places || []).filter((row) => row.direction === direction)) {
    const opt = document.createElement("option");
    opt.value = place.line;
    opt.textContent = place.line;
    line.append(opt);
  }
  const status = document.createElement("select");
  status.name = "status";
  for (const col of (board.conveyors || []).filter((row) => row.direction === direction)) {
    const opt = document.createElement("option");
    opt.value = col.status;
    opt.textContent = col.label;
    status.append(opt);
  }
  const hours = document.createElement("input");
  hours.name = "hours";
  hours.type = "number";
  hours.min = "0";
  hours.step = "0.1";
  hours.value = "1";
  const who = document.createElement("input");
  who.name = "who";
  who.placeholder = "Ім’я";
  const deadline = document.createElement("input");
  deadline.name = "deadline";
  deadline.type = "date";
  formFields.append(
    field("Project", name),
    field("Line", line),
    field("Status", status),
    field("Time (h)", hours),
    field("Who", who),
    field("Dead Line", deadline),
  );
  formShade.hidden = false;
  name.focus();
}

function createDraftCabinet(data) {
  const tmpl = (pack.templates || []).find((row) => row.id === data.pipeline) || pack.templates[0];
  if (!tmpl) throw new Error("no template");
  const label = String(data.label || "").trim() || "Новий кабінет";
  let id = label.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 40) || "cabinet";
  if (["superplay", "playtika", "slotomania"].includes(id) || draftById(id) || (pack.cabinetIds || []).includes(id)) {
    id = "draft-" + id + "-" + Date.now().toString(36);
  }
  const board = rewriteIds(cloneBoard(tmpl.board), tmpl.board.cabinet.id, id, label);
  board.cabinet.pipeline = tmpl.id;
  board.cabinet.money = data.money || "month_end";
  const lines = String(data.lines || "")
    .split(/[\s,;/|]+/)
    .map((part) => part.trim().toUpperCase())
    .filter(Boolean);
  const unique = [...new Set(lines.length ? lines : tmpl.defaultLines || [])];
  const dir = tmpl.direction;
  board.cabinet.directions = [dir];
  board.cabinet.lines = { [dir]: unique };
  board.cabinet.lineDefault = { [dir]: unique[0] };
  board.places = unique.map((line) => ({
    kind: "place",
    id: id + ":" + dir + ":" + line,
    cabinetId: id,
    direction: dir,
    line,
    label: line,
    declared: true,
    drive: "",
    orders: 0,
  }));
  board.orders = [];
  recount(board);
  drafts.push({ board });
  saveDrafts();
  return id;
}

function createDraftOrder(board, data) {
  const cab = board.cabinet;
  const dir = direction || (cab.directions || [])[0];
  const line = String(data.line || "").trim().toUpperCase() || ((cab.lines || {})[dir] || [])[0] || "DD";
  const status = String(data.status || "new");
  const col = (board.conveyors || []).find((row) => row.direction === dir && row.status === status);
  const hours = Number(data.hours) || 0;
  const oid = "draft-" + cab.id + "-" + Date.now().toString(36);
  const whoName = String(data.who || "").trim();
  const deadline = String(data.deadline || "").slice(0, 10);
  const order = {
    kind: "order",
    id: oid,
    taskId: oid,
    cabinetId: cab.id,
    placeId: cab.id + ":" + dir + ":" + line,
    conveyorId: cab.id + ":" + dir + ":" + status,
    name: String(data.name || "").trim() || "New project",
    month: month || nowMonth(),
    direction: dir,
    line,
    status,
    statusLabel: (col && col.label) || status,
    hours,
    urgent: false,
    values: {
      hours,
      deadline,
      who: whoName
        ? [{ personId: "draft-who", name: whoName, role: "", seat: "assignee", seatLabel: "Веде", hours }]
        : [],
    },
    updates: [
      {
        kind: "update",
        id: oid + ":0",
        orderId: oid,
        at: new Date().toISOString().replace(/\.\d{3}Z$/, "Z"),
        text: "Created in the constructor draft",
      },
    ],
  };
  if (!(board.places || []).some((place) => place.id === order.placeId)) {
    board.places.push({
      kind: "place",
      id: order.placeId,
      cabinetId: cab.id,
      direction: dir,
      line,
      label: line,
      declared: false,
      drive: "",
      orders: 0,
    });
  }
  board.orders.push(order);
  recount(board);
  saveDrafts();
  return order;
}

function deleteDraft(id) {
  drafts = drafts.filter((row) => row.board.cabinet.id !== id);
  saveDrafts();
}

function renderCabinets() {
  cabinetsEl.replaceChildren();
  for (const cab of allCabinets()) {
    const group = document.createElement("div");
    group.className = "nav-group";
    group.dataset.client = cab.draft ? "draft" : cab.id;
    const head = document.createElement("button");
    head.type = "button";
    head.className = "nav-group-h";
    head.setAttribute("aria-pressed", cab.id === cabinetId ? "true" : "false");
    const name = document.createElement("span");
    name.textContent = cab.label || cab.id;
    head.append(name);
    if (cab.draft) {
      const mark = document.createElement("small");
      mark.textContent = "чернетка";
      head.append(mark);
    }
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
  if (board.cabinet && board.cabinet.draft) {
    const add = document.createElement("button");
    add.type = "button";
    add.className = "chip action";
    add.textContent = "+ Картка";
    add.addEventListener("click", () => openOrderForm(board));
    filtersEl.append(add);
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "chip danger";
    remove.textContent = "Видалити чернетку";
    remove.addEventListener("click", () => {
      deleteDraft(board.cabinet.id);
      cabinetId = (pack.cabinetIds || [])[0] || "";
      direction = "";
      month = "";
      placeId = "";
      render().catch((err) => setState(String(err.message || err)));
    });
    filtersEl.append(remove);
  }
  const places = (board.places || []).filter((row) => row.direction === direction);
  if (places.length >= 2) {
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
  modePill.textContent = cabinet.draft ? "Чернетка" : "Зразок";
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
    empty.textContent = cabinet.draft
      ? "Порожня дошка. Додайте картку зверху."
      : "No projects in " + (month ? monthName(month) : "this view");
    sheet.append(empty);
  }
  setState("");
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
    frozen.append(line, cell("project", order.name || "Untitled"));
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
document.getElementById("closeForm").addEventListener("click", closeForm);
document.getElementById("formCancel").addEventListener("click", closeForm);
document.getElementById("newCabinet").addEventListener("click", openCabinetForm);
draftEdit.addEventListener("submit", (event) => {
  event.preventDefault();
  const draft = draftById(cabinetId);
  if (!draft) return;
  const order = (draft.board.orders || []).find((row) => row.id === activeOrderId);
  if (!order) return;
  const data = Object.fromEntries(new FormData(event.target).entries());
  patchDraftOrder(draft.board, order, data);
  renderCardBody(order, draft.board.cabinet);
  fillDraftEdit(order, draft.board);
  render().catch((err) => setState(String(err.message || err)));
});
document.getElementById("deleteCard").addEventListener("click", () => {
  const draft = draftById(cabinetId);
  if (!draft || !activeOrderId) return;
  deleteDraftOrder(draft.board, activeOrderId);
  activeOrderId = "";
  closeCard();
  render().catch((err) => setState(String(err.message || err)));
});
shade.addEventListener("click", (event) => {
  if (event.target === shade) closeCard();
});
formShade.addEventListener("click", (event) => {
  if (event.target === formShade) closeForm();
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") {
    closeCard();
    closeForm();
  }
});
document.getElementById("draftForm").addEventListener("submit", (event) => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(event.target).entries());
  try {
    if (formMode === "cabinet") {
      cabinetId = createDraftCabinet(data);
      direction = "";
      month = "";
      placeId = "";
      closeForm();
      render().catch((err) => setState(String(err.message || err)));
      return;
    }
    if (formMode === "order") {
      const board = draftById(cabinetId)?.board;
      if (!board) return;
      const order = createDraftOrder(board, data);
      month = order.month;
      closeForm();
      render().catch((err) => setState(String(err.message || err)));
    }
  } catch (err) {
    setState(String(err.message || err));
  }
});

async function boot() {
  setState("Завантаження…");
  loadDrafts();
  try {
    pack = await loadSample();
    modePill.textContent = "Зразок";
    noteEl.textContent = "Лабораторія конструкції. Команда працює на живому борді.";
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
