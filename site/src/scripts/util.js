// Ortak yardımcılar. Veri üretmez; yalnız biçimler ve çizer.
export const $ = (s, r) => (r || document).querySelector(s);
export const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;

export const isObj = (o) => o !== null && typeof o === "object" && !Array.isArray(o);
export const isArr = (a) => Array.isArray(a) && a.length > 0;
/** Yalnız sonlu sayıları bırakır. */
export const nums = (a) => (Array.isArray(a) ? a.filter((v) => typeof v === "number" && isFinite(v)) : []);

export function esc(s) {
  return String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
}

/** 12.6 -> "12,6" */
export const fmt = (x) => Number(x).toFixed(1).replace(".", ",");

const trInt = new Intl.NumberFormat("tr-TR");
const trOne = new Intl.NumberFormat("tr-TR", { maximumFractionDigits: 1 });
/** 41320 -> "41.320", 2100000 -> "2,1 mn". Metin gelirse olduğu gibi. */
export function fmtCount(n) {
  if (typeof n !== "number" || !isFinite(n)) return String(n);
  if (Math.abs(n) >= 1e6) return trOne.format(n / 1e6) + " mn";
  return trInt.format(n);
}

/** Küçük çizgi grafik (SVG dizgesi). İki değerden azsa boş döner. */
export function spark(vals, w, h) {
  vals = nums(vals);
  if (vals.length < 2) return "";
  const mx = Math.max(...vals), mn = Math.min(...vals), sp = mx - mn || 1, p = 2;
  const pts = vals.map((v, i) => (p + (w - 2 * p) * i / (vals.length - 1)).toFixed(1) + "," + (h - p - (h - 2 * p) * (v - mn) / sp).toFixed(1));
  const last = pts[pts.length - 1].split(",");
  return '<svg class="spark" viewBox="0 0 ' + w + " " + h + '" aria-hidden="true"><path d="M' + pts.join(" L") +
    '" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/><circle cx="' +
    last[0] + '" cy="' + last[1] + '" r="2.6" fill="currentColor"/></svg>';
}

/** Bir öğede animasyon sınıfını yeniden oynatır. */
export function replay(el, cls) {
  if (!el || reduce) return;
  el.classList.remove(cls);
  void el.offsetWidth;
  el.classList.add(cls);
}

let toastT;
export function toast(t) {
  const el = $("#toast");
  if (!el) return;
  el.textContent = t;
  el.classList.add("on");
  clearTimeout(toastT);
  toastT = setTimeout(() => el.classList.remove("on"), 2400);
}
