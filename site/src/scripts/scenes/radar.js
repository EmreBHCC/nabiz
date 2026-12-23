// Sahne 3 · Teknoloji radarı: dört durum grubu. "radar" yoksa sahne gizlenir; eksik grup gizlenir.
// Dar ekranda gruplar sekmeye döner (stil Radar.astro): her an biri açık (.on), sekme, ok tuşu ya da yana kaydırma ile geçilir.
import { $, esc, isObj, replay, spark } from "../util.js";
import { areaKeyFor } from "../konular.js";

// Durum renkleri vurgu renginden ayrı anlamsal jetonlardır (--up, --flat, --down, --new).
const GROUPS = [
  ["up", "Yükselen", "▲", "Hacim ve ivme artıyor"],
  ["flat", "Yerleşik", "■", "Hacim yüksek, ivme sıfıra yakın"],
  ["down", "Düşen", "▼", "İvme negatif"],
  ["new", "Yeni", "✦", "Son 30 günde ilk kez görüldü"],
];

let active = null; // açık grubun anahtarı; yeniden çizimde korunur
let keys = [];

function techRow(k, t, d0) {
  const d = k === "new"
    ? (t.firstSeenDays != null ? t.firstSeenDays + " gün" : "")
    : (t.delta != null ? t.delta : "");
  const meta = [d ? '<span class="d">' + esc(d) + "</span>" : "", t.sources != null ? esc(t.sources) + " kaynak" : ""].filter(Boolean).join(" · ");
  // Alt konusu olan satır düğmedir ve paneli açar (konular.js); olmayan düz kalır.
  const area = areaKeyFor(d0, t.name);
  const tag = area == null ? "div" : "button";
  const attrs = area == null ? "" : ' type="button" aria-haspopup="dialog" data-konu="' + esc(area) + '"';
  const hint = area == null ? "" : '<span class="more">ne konuşuluyor?</span>';
  return "<" + tag + ' class="tech"' + attrs + "><span><b>" + esc(t.name) + "</b><small>" + meta + hint + "</small></span>" + spark(t.series, 56, 26) + "</" + tag + ">";
}

function rows(list, k, d) {
  return list.filter((t) => isObj(t) && t.name != null).map((t) => techRow(k, t, d)).join("");
}

function select(k, opt = {}) {
  if (!keys.includes(k)) return;
  active = k;
  document.querySelectorAll("#rtabs [data-k]").forEach((b) => {
    const on = b.getAttribute("data-k") === k;
    b.setAttribute("aria-selected", on);
    b.tabIndex = on ? 0 : -1;
    if (on && opt.focus) b.focus();
  });
  document.querySelectorAll("#radar .grp").forEach((g) => {
    const on = g.getAttribute("data-k") === k;
    g.classList.toggle("on", on);
    if (on && opt.swap) replay(g, "swap");
  });
}

function step(dir, opt) {
  const i = keys.indexOf(active);
  select(keys[(i + dir + keys.length) % keys.length], opt);
}

export function render(d) {
  const r = d.radar;
  if (!isObj(r)) return false;
  const groups = GROUPS.filter(([k]) => Array.isArray(r[k]));
  if (!groups.length) return false;
  keys = groups.map(([k]) => k);
  if (!keys.includes(active)) active = (groups.find(([k]) => rows(r[k], k, d)) || groups[0])[0]; // ilk dolu grup açılır
  $("#radar-early").hidden = d.early !== true;

  const tabs = $("#rtabs");
  tabs.style.setProperty("--n", groups.length);
  tabs.innerHTML = groups.map(([k, title, icon]) =>
    '<button role="tab" id="rt-' + k + '" aria-controls="rg-' + k + '" data-k="' + k + '"><span class="ic" aria-hidden="true">' + icon + "</span>" + title + "</button>").join("");

  const focused = document.activeElement && document.activeElement.getAttribute("data-konu");
  $("#radar").innerHTML = groups.map(([k, title, icon, def], gi) =>
    '<div class="grp rise" role="tabpanel" id="rg-' + k + '" aria-labelledby="rt-' + k + '" style="--i:' + (3 + gi) + '" data-k="' + k + '"><h3><span aria-hidden="true">' + icon + "</span>" + title +
    '</h3><p class="def">' + def + "</p>" +
    (rows(r[k], k, d) || '<p class="empty">Bu durumda henüz yeterli veri yok.</p>') +
    "</div>").join("");
  select(active);
  if (focused != null) { // yenilenen satır odağı kaybetmesin
    const b = [...document.querySelectorAll("#radar [data-konu]")].find((el) => el.getAttribute("data-konu") === focused);
    if (b) b.focus({ preventScroll: true });
  }
  return true;
}

export function bind() {
  const tabs = $("#rtabs"), box = $("#radar");
  tabs.addEventListener("click", (e) => {
    const b = e.target.closest("[data-k]");
    if (b && b.getAttribute("data-k") !== active) select(b.getAttribute("data-k"), { swap: true });
  });
  tabs.addEventListener("keydown", (e) => {
    if (e.key === "ArrowRight") { e.preventDefault(); step(1, { swap: true, focus: true }); }
    else if (e.key === "ArrowLeft") { e.preventDefault(); step(-1, { swap: true, focus: true }); }
  });
  // Yana kaydırma: yatay hareket dikeyden belirgin büyükse sonraki/önceki grup. Dikey kaydırma sayfaya kalır.
  let x0 = null, y0 = 0;
  box.addEventListener("touchstart", (e) => { if (e.touches.length === 1) { x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; } }, { passive: true });
  box.addEventListener("touchend", (e) => {
    if (x0 == null || getComputedStyle(tabs).display === "none") { x0 = null; return; }
    const t = e.changedTouches[0], dx = t.clientX - x0, dy = t.clientY - y0;
    x0 = null;
    if (Math.abs(dx) > 45 && Math.abs(dx) > Math.abs(dy) * 1.5) step(dx < 0 ? 1 : -1, { swap: true });
  }, { passive: true });
}
