// Sahne 5 · Kaynaklar: kaynak listesi, örnek veride dipnot ve deneme düğmesi. "kaynaklar" yoksa sahne gizlenir.
import { $, esc, isArr, isObj } from "../util.js";

export function render(d) {
  const sample = d.sample === true;
  $("#demo").hidden = !sample;
  $("#foot").innerHTML = (sample ? "Şu an gösterilen kelimeler ve sayılar örnek veridir. " : "") +
    "Sayfa <code>data.json</code> dosyasını okuyup kendini yeniler.";
  if (!isArr(d.kaynaklar)) return false;
  $("#src").innerHTML = d.kaynaklar.filter((k) => isObj(k) && k.name != null).map((k, i) =>
    '<div class="srow rise" style="--i:' + (2 + i) + '"><div><b>' + esc(k.name) + "</b>" +
    (k.scope != null ? "<small>" + esc(k.scope) + "</small>" : "") + "</div>" +
    (k.cadence != null ? '<span class="state">' + esc(k.cadence) + "</span>" : "") + "</div>").join("");
  return true;
}
