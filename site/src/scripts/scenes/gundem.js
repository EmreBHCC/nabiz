// Sahne 1 · Gündem: bölge sekmeleri, en üstteki kelime, sıralı liste. "gundem" yoksa sahne gizlenir.
import { $, esc, fmt, isArr, isObj, reduce, replay, spark } from "../util.js";

let region = null;
let last = null;

function regionOrder(d) {
  if (!isObj(d.gundem)) return [];
  const keys = Object.keys(d.gundem).filter((k) => isArr(d.gundem[k]));
  const labels = isObj(d.regions) ? Object.keys(d.regions) : [];
  return [...labels.filter((k) => keys.includes(k)), ...keys.filter((k) => !labels.includes(k))];
}

function items(d) {
  return d.gundem[region]
    .filter((o) => isObj(o) && o.word != null && typeof o.x === "number" && isFinite(o.x))
    .sort((a, b) => b.x - a.x);
}

export function render(d, opt = {}) {
  last = d;
  const order = regionOrder(d);
  if (!order.length) return false;
  $("#gundem-early").hidden = d.early !== true;
  if (!order.includes(region)) region = order.includes("tr") ? "tr" : order[0];
  const labels = isObj(d.regions) ? d.regions : {};

  $("#regions").innerHTML = order.map((k) =>
    '<button role="tab" data-r="' + esc(k) + '" aria-selected="' + (k === region) + '">' + esc(labels[k] || k) + "</button>").join("");

  const L = items(d);
  const t = $("#top1"), ul = $("#glist");
  if (!L.length) {
    t.innerHTML = "";
    ul.innerHTML = "";
    return true;
  }
  const top = L[0];
  t.innerHTML = '<div class="word">' + esc(top.word) + '</div><div class="x"><span id="xnum">' + fmt(top.x) + "</span>× <small>normalin üstünde</small></div>";
  if (opt.swap) replay(t, "swap");

  const max = L[1] ? L[1].x || 1 : 1; // çubuklar 2. sıradan başlayan listeye göre ölçeklenir
  let h = "";
  for (let i = 1; i < L.length; i++) {
    const o = L[i];
    h += '<li class="row"><span class="n">' + (i + 1) + '</span><span class="w"><b>' + esc(o.word) + '</b><span class="bar"><i class="grow" style="--i:' + (i + 3) +
      ";--v:" + Math.max(0, Math.min(1, o.x / max)).toFixed(3) + '"></i></span></span>' +
      '<span style="color:var(--accent)">' + spark(o.series, 78, 28) + '</span><span class="v">' + fmt(o.x) + "×</span></li>";
  }
  ul.innerHTML = h;
  if (opt.swap) replay(ul, "swap");

  // büyük çarpanı sayarak getir
  if (!reduce) {
    const el = $("#xnum"), to = top.x, t0 = performance.now();
    (function f(n) {
      const p = Math.min(1, (n - t0) / 700);
      el.textContent = fmt(to * (1 - Math.pow(1 - p, 3)));
      if (p < 1) requestAnimationFrame(f);
    })(t0);
  }
  return true;
}

export function bind() {
  document.addEventListener("click", (e) => {
    const r = e.target.closest("[data-r]");
    if (!r || !last) return;
    region = r.getAttribute("data-r");
    render(last, { swap: true });
  });
}
