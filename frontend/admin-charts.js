import { adminRoomTypes, adminRoomrents, adminRoomBlocks } from './admin-data.js';

const DAY = 86400000;
const today = new Date();
today.setHours(0, 0, 0, 0);
const day = i => new Date(today.getTime() + i * DAY);
const fmt = n => Math.round(n).toLocaleString("ru-RU");
const fmtDay = d => d.toLocaleDateString("ru-RU", { day: "numeric", month: "short" });

const totalRooms = () => adminRoomTypes.reduce((s, t) => s + t.quantity, 0);
const qtyOf = id => adminRoomTypes.find(t => t.id === id)?.quantity ?? 0;

const covers = (r, d) => r.from <= d && d < r.to;
const countsOccupied = (r, d) =>
  r.status === "pending" || r.status === "confirmed" || (r.status === "completed" && d < today);
const countsSold = r => r.status === "confirmed" || r.status === "completed";

const occupiedOn = (i, typeId) => {
  const d = day(i);
  return Math.min(
    qtyOf(typeId),
    adminRoomrents.filter(r => r.typeId === typeId && covers(r, d) && countsOccupied(r, d)).length
  );
};
const soldOn = (i, typeId) => {
  const d = day(i);
  return Math.min(
    qtyOf(typeId),
    adminRoomrents.filter(r => r.typeId === typeId && covers(r, d) && countsSold(r)).length
  );
};
const repairOn = (i, typeId) => {
  const d = day(i);
  return Math.min(
    qtyOf(typeId),
    adminRoomBlocks.filter(b => b.typeId === typeId && b.from <= d && d < b.to).length
  );
};
const revenueOn = i => {
  const d = day(i);
  return adminRoomrents
    .filter(r => covers(r, d) && countsSold(r))
    .reduce((s, r) => s + r.total / r.nights, 0);
};

function pieSVG(slices) {
  const total = slices.reduce((s, x) => s + x.value, 0);
  const r = 80, cx = 100, cy = 100;
  if (!total) return "<p>Нет данных</p>";
  if (slices.filter(s => s.value).length === 1) {
    const s = slices.find(x => x.value);
    return `<svg viewBox="0 0 200 200"><circle cx="${cx}" cy="${cy}" r="${r}" fill="${s.color}"><title>${s.label}: ${s.value}</title></circle></svg>`;
  }
  let angle = -Math.PI / 2, paths = "";
  for (const s of slices) {
    if (!s.value) continue;
    const a2 = angle + (s.value / total) * 2 * Math.PI;
    const x1 = cx + r * Math.cos(angle), y1 = cy + r * Math.sin(angle);
    const x2 = cx + r * Math.cos(a2), y2 = cy + r * Math.sin(a2);
    const large = a2 - angle > Math.PI ? 1 : 0;
    paths += `<path d="M${cx},${cy} L${x1.toFixed(1)},${y1.toFixed(1)} A${r},${r} 0 ${large} 1 ${x2.toFixed(1)},${y2.toFixed(1)} Z" fill="${s.color}"><title>${s.label}: ${s.value}</title></path>`;
    angle = a2;
  }
  return `<svg viewBox="0 0 200 200" class="pie">${paths}</svg>`;
}

function renderOccupancyPie() {
  const rooms = totalRooms();
  const occupied = adminRoomTypes.reduce((s, t) => s + occupiedOn(0, t.id), 0);
  const repair = adminRoomTypes.reduce((s, t) => s + repairOn(0, t.id), 0);
  const free = Math.max(0, rooms - occupied - repair);
  const slices = [
    { label: "Занято", value: occupied, color: "#1a5fb4" },
    { label: "На ремонте", value: repair, color: "#e5a50a" },
    { label: "Свободно", value: free, color: "#c8c8c8" },
  ];
  document.getElementById("occupancy-pie").innerHTML = pieSVG(slices);
  document.getElementById("pie-legend").innerHTML = slices.map(s =>
    `<div class="legend-row"><span class="legend-swatch" style="background:${s.color}"></span>${s.label}: <strong>${s.value}</strong> из ${rooms}</div>`).join("");
}

function niceCeil(n) {
  const p = Math.pow(10, Math.floor(Math.log10(n)));
  for (const m of [1, 2, 2.5, 5, 10]) if (n <= m * p) return m * p;
  return 10 * p;
}

function barsSVG(values, labels, { color = "#1a5fb4", unit = "₽", yMax = null, yTicks = null, xTitle = "Дата", yTitle = "" } = {}) {
  const w = 640, h = 260, left = 58, right = w - 10, top = 14, bottom = h - 46;
  const yMaxVal = Math.max(yMax ?? niceCeil(Math.max(...values, 1)), 1);
  const ticks = yTicks ?? [0, yMaxVal / 2, yMaxVal];
  const bw = (right - left) / values.length;
  const yPos = v => bottom - (v / yMaxVal) * (bottom - top);
  let out = "";

  for (const t of ticks) {
    const y = yPos(t);
    out += `<line x1="${left}" y1="${y.toFixed(1)}" x2="${right}" y2="${y.toFixed(1)}" stroke="#e5e5e5"/>`;
    out += `<text x="${left - 6}" y="${(y + 4).toFixed(1)}" text-anchor="end" font-size="11" fill="#888">${fmt(t)}</text>`;
  }

  values.forEach((v, i) => {
    const x = left + i * bw;
    const y = yPos(v);
    out += `<rect x="${(x + 2).toFixed(1)}" y="${y.toFixed(1)}" width="${(bw - 4).toFixed(1)}" height="${(bottom - y).toFixed(1)}" fill="${color}"><title>${labels[i]}: ${fmt(v)}${unit}</title></rect>`;
    if (i % 5 === 0) out += `<text x="${(x + bw / 2).toFixed(1)}" y="${bottom + 16}" text-anchor="middle" font-size="11" fill="#888">${labels[i]}</text>`;
  });

  out += `<line x1="${left}" y1="${top}" x2="${left}" y="${bottom}" stroke="#bbb"/>`;
  out += `<line x1="${left}" y1="${bottom}" x2="${right}" y="${bottom}" stroke="#bbb"/>`;

  out += `<text x="${((left + right) / 2).toFixed(1)}" y="${h - 6}" text-anchor="middle" font-size="12" fill="#666">${xTitle}</text>`;
  if (yTitle) out += `<text x="14" y="${((top + bottom) / 2).toFixed(1)}" text-anchor="middle" font-size="12" fill="#666" transform="rotate(-90 14 ${((top + bottom) / 2).toFixed(1)})">${yTitle}</text>`;

  return `<svg viewBox="0 0 ${w} ${h}" class="bars">${out}</svg>`;
}

function renderRevenue() {
  const values = [], labels = [];
  for (let i = -30; i < 0; i++) {
    values.push(revenueOn(i));
    labels.push(fmtDay(day(i)));
  }
  document.getElementById("revenue-chart").innerHTML = barsSVG(values, labels, { yTitle: "Доход, ₽" });
  const total = values.reduce((a, b) => a + b, 0);
  document.getElementById("revenue-summary").textContent =
    `Всего за 30 дней: ${fmt(total)} ₽ · в среднем ${fmt(total / 30)} ₽/день`;
}

function renderAvgOccupancy() {
  let sum = 0, days = 0;
  for (let i = -30; i < 0; i++) {
    const repair = adminRoomTypes.reduce((s, t) => s + repairOn(i, t.id), 0);
    const denom = totalRooms() - repair;
    if (denom <= 0) continue;
    const occupied = adminRoomTypes.reduce((s, t) => s + occupiedOn(i, t.id), 0);
    sum += occupied / denom;
    days++;
  }
  const pct = days ? Math.round((sum / days) * 100) : 0;
  document.getElementById("avg-occupancy").innerHTML =
    `<div class="stat-value">${pct}%</div><div class="stat-label">средняя занятость за 30 дней (дни ремонта номеров исключены)</div>`;
}

function occColor(f) {
  if (f <= 0) return "#ececec";
  if (f < 0.25) return "#cfe0f5";
  if (f < 0.5) return "#9cc0ea";
  if (f < 0.75) return "#5b9bd9";
  return "#1a5fb4";
}

function renderCalendar() {
  const now = new Date();
  const y = now.getFullYear(), m = now.getMonth();
  const daysInMonth = new Date(y, m + 1, 0).getDate();
  const firstWeekday = (new Date(y, m, 1).getDay() + 6) % 7;
  const monthName = now.toLocaleDateString("ru-RU", { month: "long", year: "numeric" });
  const rooms = totalRooms();

  let cells = "";
  for (let i = 0; i < firstWeekday; i++) cells += `<div class="cal-cell empty"></div>`;
  for (let d = 1; d <= daysInMonth; d++) {
    const offset = Math.round((new Date(y, m, d) - today) / DAY);
    const occupied = adminRoomTypes.reduce((s, t) => s + occupiedOn(offset, t.id), 0);
    const f = rooms ? occupied / rooms : 0;
    const isToday = offset === 0;
    const text = f >= 0.5 ? "#fff" : "#444";
    cells += `<div class="cal-cell${isToday ? " cal-today" : ""}" style="background:${occColor(f)};color:${text}" title="${d} — занято ${occupied} из ${rooms} (${Math.round(f * 100)}%)">${d}</div>`;
  }
  document.getElementById("calendar").innerHTML =
    `<div class="cal-title">${monthName}</div><div class="cal-grid">${cells}</div>`;
}

function renderForecast() {
  const values = [], labels = [];
  const rooms = totalRooms();
  for (let i = 1; i <= 14; i++) {
    const occupied = adminRoomTypes.reduce((s, t) => s + occupiedOn(i, t.id), 0);
    values.push(rooms ? Math.round((occupied / rooms) * 100) : 0);
    labels.push(fmtDay(day(i)));
  }
  document.getElementById("forecast").innerHTML = barsSVG(values, labels, {
    color: "#5b9bd9", unit: "%",
    yMax: 100, yTicks: [0, 25, 50, 75, 100],
    yTitle: "Занятость, %",
  });
}

function renderRanking() {
  const now = new Date();
  const daysInMonth = new Date(now.getFullYear(), now.getMonth() + 1, 0).getDate();
  const rows = adminRoomTypes.map(t => {
    let nights = 0;
    for (let i = -30; i < 0; i++) nights += soldOn(i, t.id);
    const ratio = nights / (t.quantity * 30);
    const fill = Math.min(100, Math.round(ratio * 100));
    return { name: t.name, nights, capacity: t.quantity * daysInMonth, fill, ratio };
  }).sort((a, b) => b.ratio - a.ratio);
  document.getElementById("ranking").innerHTML = rows.map(r => `
    <div class="hbar-row" title="${r.name}: ${r.nights} из ${r.capacity} номера-ночей (${r.fill}%)">
      <div class="hbar-label">${r.name}</div>
      <div class="hbar-track"><div class="hbar-fill" style="width:${r.fill}%"></div></div>
      <div class="hbar-value">${r.nights} из ${r.capacity} ноч.</div>
    </div>`).join("");
}

const CAT_COLORS = ["#1a5fb4", "#e5a50a", "#2e8b57", "#8e44ad", "#c0392b"];

function renderCategoryPie() {
  const byCat = {};
  for (let i = -30; i < 0; i++) {
    for (const r of adminRoomrents) {
      if (covers(r, day(i)) && countsSold(r)) byCat[r.category] = (byCat[r.category] || 0) + r.total / r.nights;
    }
  }
  const slices = Object.entries(byCat)
    .sort((a, b) => b[1] - a[1])
    .map(([name, value], idx) => ({ label: name, value, color: CAT_COLORS[idx % CAT_COLORS.length] }));
  document.getElementById("cat-pie").innerHTML = pieSVG(slices);
  document.getElementById("cat-legend").innerHTML = slices.map(s =>
    `<div class="legend-row"><span class="legend-swatch" style="background:${s.color}"></span>${s.label}: <strong>${fmt(s.value)} ₽</strong></div>`).join("");
}

function renderAdrRevpar() {
  let revenue = 0, roomNights = 0;
  for (let i = -30; i < 0; i++) {
    revenue += revenueOn(i);
    for (const t of adminRoomTypes) roomNights += soldOn(i, t.id);
  }
  const adr = roomNights ? revenue / roomNights : 0;
  const revpar = totalRooms() ? revenue / (totalRooms() * 30) : 0;
  document.getElementById("adr-card").innerHTML = `
    <div><div class="stat-value">${fmt(adr)} ₽</div><div class="stat-label">ADR — средняя цена номера за ночь</div></div>
    <div><div class="stat-value">${fmt(revpar)} ₽</div><div class="stat-label">RevPAR — выручка на доступный номер за ночь</div></div>`;
}

export function renderAll() {
  renderOccupancyPie();
  renderRevenue();
  renderAvgOccupancy();
  renderCalendar();
  renderForecast();
  renderRanking();
  renderCategoryPie();
  renderAdrRevpar();
}