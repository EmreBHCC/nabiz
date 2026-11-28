// Sahne 0 · Giriş: "totals" sayaçları. Sahne her zaman görünür; totals yoksa yalnız çipler gizlenir.
import { $, esc, fmtCount, isObj } from "../util.js";

const CHIPS = [
  ["sources", "kaynak"],
  ["articles", "bugün taranan yazı"],
  ["words", "sayılan kelime"],
];

export function render(d) {
  const el = $("#chips");
  const t = isObj(d.totals) ? d.totals : {};
  const items = CHIPS.filter(([k]) => t[k] != null);
  el.hidden = !items.length;
  el.innerHTML = items.map(([k, label]) => '<div class="chip"><b>' + esc(fmtCount(t[k])) + "</b><span>" + label + "</span></div>").join("");
  return true;
}
