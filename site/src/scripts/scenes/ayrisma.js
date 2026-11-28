// Sahne 2 · Ayrışma: Türkiye / ikisi / ABD sütunları. "ayrisma" yoksa sahne gizlenir; eksik sütun gizlenir.
import { $, esc, isObj } from "../util.js";

const COLS = [
  ["tr", "l", "Yalnız Türkiye"],
  ["both", "mid", "İkisinde de"],
  ["us", "r", "Yalnız ABD"],
];

export function render(d) {
  const a = d.ayrisma;
  if (!isObj(a)) return false;
  const cols = COLS.filter(([k]) => Array.isArray(a[k]));
  if (!cols.length) return false;
  $("#split").innerHTML = cols.map(([k, cls, title]) => {
    const words = a[k].filter((w) => w != null && w !== "");
    return '<div class="col ' + cls + ' rise" style="--i:3"><h3>' + title + '</h3><div class="words">' +
      (words.length ? words.map((w) => '<span class="w-pill">' + esc(w) + "</span>").join("") : '<span class="none">Bugün yok</span>') +
      "</div></div>";
  }).join("");
  return true;
}
