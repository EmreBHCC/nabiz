// Alt konular paneli: data.json "konular" (şema: docs/SOZLESME.md "Alt konular").
// Radar satırı data-konu ile açar. Veri yenilenince açık panel yerinde güncellenir: açık konular, kaydırma ve odak korunur.
import { $, esc, fmtCount, isArr, isObj } from "./util.js";

const HN = "https://news.ycombinator.com/item?id=";

let areas = [];
let sample = false;
let openKey = null; // açık alanın anahtarı
let expanded = new Set(); // örnekleri açık konular

const topicsOf = (a) => a.topics.filter((t) => isObj(t) && t.name != null);
const idOf = (t) => String(t.key != null ? t.key : t.name);
const isShare = (x) => typeof x === "number" && isFinite(x);

/** 0.239 -> "%24"; sıfırdan büyük ama yarım yüzdenin altı "<%1". */
function pct(x) {
  const n = Math.round(x * 100);
  return n === 0 && x > 0 ? "<%1" : "%" + n;
}

function areasOf(d) {
  if (!Array.isArray(d.konular)) return [];
  return d.konular.filter((a) => isObj(a) && a.key != null && isArr(a.radarNames) && Array.isArray(a.topics) && topicsOf(a).length);
}

/** Radardaki teknoloji adına bağlı alanın anahtarı; yoksa null. */
export function areaKeyFor(d, name) {
  const a = areasOf(d).find((o) => o.radarNames.includes(name));
  return a ? String(a.key) : null;
}

function deltaHtml(v) {
  if (v == null || v === "") return '<span class="dl"><span aria-hidden="true">—</span><span class="vh">değişim bilinmiyor</span></span>';
  const s = String(v).replace(/^-/, "−");
  const zero = !/[1-9]/.test(s);
  const dir = zero ? "" : s[0] === "+" ? "up" : s[0] === "−" ? "down" : "";
  const icon = dir ? '<span aria-hidden="true">' + (dir === "up" ? "▲" : "▼") + "</span> " : "";
  return '<span class="dl ' + dir + '"><span class="vh">değişim </span>' + icon + esc(s) + "</span>";
}

function exampleHtml(e) {
  const title = '<span lang="en">' + esc(e.title) + "</span>";
  const pts = typeof e.points === "number" ? "<small>" + fmtCount(e.points) + " puan</small>" : "";
  const url = String(e.url || "");
  return "<li>" + (url.startsWith(HN)
    ? '<a href="' + esc(url) + '" target="_blank" rel="noopener noreferrer">' + title + pts + '<span class="vh"> (yeni sekmede açılır)</span></a>'
    : '<div class="t">' + title + pts + "</div>") + "</li>";
}

function topicHtml(t, i, max) {
  const id = idOf(t);
  const ex = Array.isArray(t.examples) ? t.examples.filter((e) => isObj(e) && e.title != null) : [];
  const words = Array.isArray(t.words) ? t.words.filter((w) => w != null && w !== "") : [];
  const on = expanded.has(id);
  const share = isShare(t.share);
  const inner = "<b>" + esc(t.name) + '</b><span class="p"><span class="vh">pay </span>' + (share ? pct(t.share) : "—") + "</span>" + deltaHtml(t.delta) +
    (ex.length ? '<span class="ch" aria-hidden="true"></span>' : "<span></span>") +
    '<span class="bar" aria-hidden="true"><i style="--v:' + (share && max > 0 ? Math.max(0, Math.min(1, t.share / max)) : 0).toFixed(3) + '"></i></span>';
  return "<li>" + (ex.length
    ? '<button type="button" class="kt-h" data-t="' + esc(id) + '" aria-expanded="' + on + '" aria-controls="kt-' + i + '">' + inner + "</button>"
    : '<div class="kt-h">' + inner + "</div>") +
    (words.length ? '<p class="kt-w"><span class="vh">Öne çıkan kelimeler: </span><span lang="en">' + words.map(esc).join(" · ") + "</span></p>" : "") +
    (ex.length ? '<ul class="kt-ex" id="kt-' + i + '" aria-label="Örnek başlıklar"' + (on ? "" : " hidden") + ">" + ex.map(exampleHtml).join("") + "</ul>" : "") +
    "</li>";
}

function draw(a) {
  const T = topicsOf(a);
  const max = Math.max(0, ...T.map((t) => (isShare(t.share) ? t.share : 0)));
  const src = [a.source != null ? esc(a.source) : "", a.days != null ? "son " + esc(a.days) + " gün" : "",
    a.total != null ? esc(fmtCount(a.total)) + " başlık" : ""].filter(Boolean);
  $("#konu-src").innerHTML = (sample ? '<span class="badge">ÖRNEK VERİ</span> ' : "") + src.join(" · ");
  $("#konu-title").textContent = a.name + ": en çok ne konuşuluyor?";
  $("#konu-body").innerHTML =
    '<div class="kt-cols" aria-hidden="true"><span>Konu</span><span>Pay</span><span>Değişim</span><span></span></div>' +
    '<ol class="kt">' + T.map((t, i) => topicHtml(t, i, max)).join("") + "</ol>" +
    '<p class="note">' + (src.length ? "Kaynak: " + src.slice(0, 2).join(", ") + ". " : "") +
    "Değişim, konunun payının önceki 7 güne göre oransal farkıdır. Bir başlık birden çok konuya girebilir." +
    (isShare(a.unmatchedShare) ? " Hiçbir konuya girmeyen başlıkların payı: " + pct(a.unmatchedShare) + "." : "") + "</p>";
}

function open(key) {
  const a = areas.find((o) => String(o.key) === key);
  const dlg = $("#konu");
  if (!a || dlg.open) return;
  openKey = key;
  // İlk konu örnekleriyle açık gelir: satırların açılabildiğini gösterir.
  expanded = new Set([idOf(topicsOf(a)[0])]);
  draw(a);
  const root = document.documentElement;
  root.style.setProperty("--sbw", innerWidth - root.clientWidth + "px");
  dlg.showModal();
  $("#konu-body").scrollTop = 0;
}

/** Veri yenilenince çağrılır; panel kapalıysa yalnız veriyi saklar. */
export function render(d) {
  areas = areasOf(d);
  sample = d.sample === true;
  const dlg = $("#konu");
  if (!dlg.open) return;
  const a = areas.find((o) => String(o.key) === openKey);
  if (!a) { dlg.close(); return; }
  const body = $("#konu-body"), top = body.scrollTop, f = document.activeElement;
  const inBody = body.contains(f);
  const attr = inBody && (f.hasAttribute("data-t") ? "data-t" : f.hasAttribute("href") ? "href" : null);
  const val = attr && f.getAttribute(attr);
  draw(a);
  body.scrollTop = top;
  if (inBody) {
    const same = attr && [...body.querySelectorAll("[" + attr + "]")].find((el) => el.getAttribute(attr) === val && el.offsetParent);
    (same || $("#konu-close")).focus({ preventScroll: true });
  }
}

export function bind() {
  const dlg = $("#konu");
  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-konu]");
    if (b) open(b.getAttribute("data-konu"));
  });
  $("#konu-close").addEventListener("click", () => dlg.close());
  dlg.addEventListener("click", (e) => {
    if (e.target === dlg) { dlg.close(); return; } // panelin dışına dokunma
    const b = e.target.closest("[data-t]");
    if (!b) return;
    const id = b.getAttribute("data-t"), on = !expanded.has(id);
    if (on) expanded.add(id); else expanded.delete(id);
    b.setAttribute("aria-expanded", on);
    document.getElementById(b.getAttribute("aria-controls")).hidden = !on;
  });
  // Radar bu arada yeniden çizilmiş olabilir: odağı düğmenin güncel haline, o yoksa açık sekmeye ver.
  dlg.addEventListener("close", () => {
    if (document.activeElement === $("#stack-topics")) { openKey = null; return; }
    const back = [...document.querySelectorAll("[data-konu]")].find((el) => el.getAttribute("data-konu") === openKey && el.offsetParent);
    openKey = null;
    const to = back || $('#rtabs [aria-selected="true"]');
    if (to) to.focus({ preventScroll: true });
  });
}
