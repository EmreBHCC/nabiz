// Sahne 4 · Geçmiş: teknoloji payı çizgi grafiği (tarih.series), doğrudan etiketli.
// "tarih" yoksa sahne gizlenir. "early: true" iken erken veri notu görünür.
import { $, esc, fmt, isObj, nums, replay } from "../util.js";

// Seri renkleri sırayla; taslaktaki dizilişle aynı (1. turkuaz, 2. mor, 3. hardal, 4. mercan).
const PALETTE = ["--s1", "--s3", "--s4", "--s2"];

const off = new Set(); // kapatılan seri anahtarları
let series = [];

function prepare(d) {
  const t = d.tarih;
  if (!isObj(t) || !Array.isArray(t.series)) return [];
  return t.series
    .filter((s) => isObj(s) && s.name != null && nums(s.values).length >= 2)
    .map((s, i) => ({ key: String(s.key != null ? s.key : s.name), name: String(s.name), v: nums(s.values).map((x) => x / 10) /* binde → yüzde */, c: PALETTE[i % PALETTE.length] }));
}

function renderTChips() {
  $("#tchips").innerHTML = series.map((s) =>
    '<button class="tchip" data-t="' + esc(s.key) + '" aria-pressed="' + !off.has(s.key) + '" style="--c:var(' + s.c + ')"><i></i>' + esc(s.name) + "</button>").join("");
}

function renderChart() {
  const box = $("#chart");
  const W = Math.max(280, box.clientWidth || 600), narrow = W < 520;
  const H = Math.round(Math.min(330, Math.max(240, W * 0.48))), pl = 34, pr = narrow ? 90 : 118, pt = 12, pb = 26;
  const vis = series.filter((s) => !off.has(s.key));
  const N = Math.max(2, ...vis.map((s) => s.v.length));
  let mx = 0;
  vis.forEach((s) => { mx = Math.max(mx, ...s.v); });
  const top = Math.max(4, Math.ceil(mx / 2) * 2);
  const X = (i) => pl + (W - pl - pr) * i / (N - 1), Y = (v) => pt + (H - pt - pb) * (1 - v / top);

  let s = '<svg width="100%" viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="Son ' + N + ' günde teknolojilerin geçme payı">';
  for (let g = 0; g <= top; g += top / 4) {
    s += '<line x1="' + pl + '" x2="' + (W - pr) + '" y1="' + Y(g) + '" y2="' + Y(g) + '" stroke="var(--line)" stroke-width="1"/><text x="' + (pl - 6) + '" y="' + (Y(g) + 4) + '" text-anchor="end">%' + (Math.round(g * 10) / 10) + "</text>";
  }
  // x ekseni: "N gün önce", iki ara işaret (kaç gün önce), "bugün". Dar ekranda ilk ara işaret
  // "N gün önce" ile çakışır, o yüzden düşer.
  const a1 = Math.round(N / 3), a2 = Math.round(2 * N / 3);
  const mid = [[a1, String(N - a1)], [a2, String(N - a2)]].filter(([i]) => N >= 12 && i > 0 && i < N - 1);
  if (narrow) mid.splice(0, mid.length - 1);
  [[0, N + " gün önce"], ...mid, [N - 1, "bugün"]].forEach(([i, txt]) => {
    const anc = i === 0 ? "start" : i === N - 1 ? "end" : "middle";
    s += '<text x="' + X(i) + '" y="' + (H - 6) + '" text-anchor="' + anc + '">' + txt + "</text>";
  });

  const labels = [];
  vis.forEach((o) => {
    // kısa seri sağa hizalanır: son değer her zaman "bugün"
    const off0 = N - o.v.length;
    const d = "M" + o.v.map((v, i) => X(i + off0).toFixed(1) + "," + Y(v).toFixed(1)).join(" L");
    const lv = o.v[o.v.length - 1];
    s += '<path class="draw" pathLength="1" stroke-dasharray="1" d="' + d + '" fill="none" stroke="var(' + o.c + ')" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round"/>';
    s += '<circle cx="' + X(N - 1) + '" cy="' + Y(lv) + '" r="3.6" fill="var(' + o.c + ')"/>';
    labels.push({ y: Y(lv), n: o.name, v: lv, c: o.c });
  });
  // doğrudan etiketler: üst üste binmesin diye en az 14 px aralık
  labels.sort((a, b) => a.y - b.y);
  for (let k = 1; k < labels.length; k++) if (labels[k].y - labels[k - 1].y < 14) labels[k].y = labels[k - 1].y + 14;
  // alta taşan etiketleri yukarı it
  let maxY = H - pb;
  for (let k = labels.length - 1; k >= 0; k--) { if (labels[k].y > maxY) labels[k].y = maxY; maxY = labels[k].y - 14; }
  labels.forEach((l, k) => {
    s += '<text class="lab" data-k="' + k + '" x="' + (W - pr + 10) + '" y="' + (l.y + 4) + '" style="fill:var(' + l.c + ')">' + esc(l.n) + " " + fmt(l.v) + "</text>";
  });
  s += "</svg>";
  box.innerHTML = s;
  // etiket sağ boşluğa sığmazsa adı kısalt (ölçerek; değer hep görünür)
  const room = pr - 12;
  box.querySelectorAll(".lab").forEach((t) => {
    const l = labels[+t.getAttribute("data-k")];
    let n = l.n;
    while (n.length > 1 && t.getComputedTextLength() > room) {
      n = n.slice(0, -1);
      t.textContent = n.replace(/\s+$/, "") + "… " + fmt(l.v);
    }
  });
}

export function render(d) {
  series = prepare(d);
  $("#early").hidden = d.early !== true;
  if (!series.length) return false;
  const days = isObj(d.tarih) && typeof d.tarih.days === "number" ? d.tarih.days : Math.max(...series.map((s) => s.v.length));
  $("#tdays").textContent = "Son " + days + " gün";
  // artık olmayan anahtarları unut; hepsi kapalı kalmasın
  [...off].forEach((k) => { if (!series.some((s) => s.key === k)) off.delete(k); });
  if (series.every((s) => off.has(s.key))) off.clear();
  renderTChips();
  renderChart();
  return true;
}

export function bind() {
  document.addEventListener("click", (e) => {
    const t = e.target.closest("[data-t]");
    if (!t) return;
    const k = t.getAttribute("data-t");
    if (off.has(k)) off.delete(k);
    else if (series.filter((s) => !off.has(s.key)).length > 1) off.add(k);
    renderTChips();
    renderChart();
    replay($("#s4"), "play");
  });
  const redraw = () => { if (series.length && !$("#s4").hidden) renderChart(); };
  let rz;
  addEventListener("resize", () => { clearTimeout(rz); rz = setTimeout(redraw, 150); });
  // yazı tipi sonradan gelirse etiket genişlikleri değişir
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(redraw);
}
