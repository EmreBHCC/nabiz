// Sahne 3 · Teknoloji radarı: dört durum grubu. "radar" yoksa sahne gizlenir; eksik grup gizlenir.
import { $, esc, isObj, spark } from "../util.js";

// Durum renkleri vurgu renginden ayrı anlamsal jetonlardır (--up, --flat, --down, --new).
const GROUPS = [
  ["up", "Yükselen", "▲", "Hacim ve ivme artıyor"],
  ["flat", "Yerleşik", "■", "Hacim yüksek, ivme sıfıra yakın"],
  ["down", "Düşen", "▼", "İvme negatif"],
  ["new", "Yeni", "✦", "Son 30 günde ilk kez görüldü"],
];

function techRow(k, t) {
  const d = k === "new"
    ? (t.firstSeenDays != null ? t.firstSeenDays + " gün" : "")
    : (t.delta != null ? t.delta : "");
  const meta = [d ? '<span class="d">' + esc(d) + "</span>" : "", t.sources != null ? esc(t.sources) + " kaynak" : ""].filter(Boolean).join(" · ");
  return '<div class="tech"><span><b>' + esc(t.name) + "</b><small>" + meta + "</small></span>" + spark(t.series, 56, 26) + "</div>";
}

export function render(d) {
  const r = d.radar;
  if (!isObj(r)) return false;
  const groups = GROUPS.filter(([k]) => Array.isArray(r[k]));
  if (!groups.length) return false;
  $("#radar").innerHTML = groups.map(([k, title, icon, def], gi) =>
    '<div class="grp rise" style="--i:' + (3 + gi) + '" data-k="' + k + '"><h3><span aria-hidden="true">' + icon + "</span>" + title +
    '</h3><p class="def">' + def + "</p>" +
    r[k].filter((t) => isObj(t) && t.name != null).map((t) => techRow(k, t)).join("") +
    "</div>").join("");
  return true;
}
