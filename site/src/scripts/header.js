// Üst çubuk: "ÖRNEK VERİ" rozeti (data.sample) ve güncelleme saati (data.updatedAt).
import { $ } from "./util.js";

let stamp = null;

function parseTime(v) {
  if (typeof v === "number" && isFinite(v)) return v;
  if (typeof v === "string") {
    const t = Date.parse(v);
    return isNaN(t) ? null : t;
  }
  return null;
}

export function agoText(t) {
  const m = Math.max(0, Math.round((Date.now() - t) / 60000));
  if (m < 1) return "şimdi";
  if (m < 60) return m + " dk önce";
  const h = Math.round(m / 60);
  if (h < 24) return h + " sa önce";
  return Math.round(h / 24) + " gün önce";
}

export function tick() {
  const ago = $("#ago"), lab = $("#agoLabel");
  if (stamp == null) {
    lab.hidden = true;
    ago.hidden = true;
    return;
  }
  lab.hidden = false;
  ago.hidden = false;
  ago.textContent = agoText(stamp);
  ago.title = new Date(stamp).toLocaleString("tr-TR");
}

export function render(d) {
  $("#sampleBadge").hidden = d.sample !== true;
  stamp = parseTime(d.updatedAt);
  tick();
}

/** Veri hiç yüklenemediyse. */
export function failed() {
  $("#sampleBadge").hidden = true;
  $("#agoLabel").hidden = true;
  const ago = $("#ago");
  ago.hidden = false;
  ago.textContent = "veri yüklenemedi";
}

setInterval(tick, 30000);
