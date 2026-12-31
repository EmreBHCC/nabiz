import { $, esc } from "../util.js";

let snapshot;
const selected = ["general", "primary", "tech"];

function ranking(selector, rows, total) {
  $(selector).innerHTML = rows.map(({name, count}) => {
    const share = 100 * count / total;
    const label = share < 1 ? "&lt;%1" : "%" + Math.round(share);
    return '<div class="gh-row">' + esc(name) + '<i style="--share:' + share +
      '%"></i><b>' + esc(count) + '<span class="vh"> proje</span></b><span>' + label + '</span></div>';
  }).join("") || "Takip edilen paketlerle eşleşme yok.";
}

function draw() {
  const group = snapshot[selected[0]];
  $("#gh-summary").textContent = group.scanned + " depo tarandı. Dil ve bağımlılık bilgisi bulunan " +
    group.count + " proje üzerinden hesaplandı.";
  ranking("#gh-langs", group[selected[1]], group.count);
  ranking("#gh-tech", group[selected[2]], group.count);
  document.querySelectorAll("#github [role=group]").forEach((bar, i) => {
    for (const b of bar.children) b.setAttribute("aria-pressed", String(b.dataset.gh === selected[i]));
  });
}

export function render(d) {
  snapshot = d.github;
  $("#gh-link").hidden = !snapshot;
  if (!snapshot) return false;
  $("#gh-date").textContent = "GitHub · " + new Date(snapshot.date + "T00:00:00").toLocaleDateString("tr-TR", { dateStyle: "long" }) + " · Son 30 günde aktif";
  draw();
  return true;
}

export function bind() {
  document.querySelectorAll("#github [role=group]").forEach((bar, i) => {
    for (const b of bar.children) b.addEventListener("click", () => {
      selected[i] = b.dataset.gh;
      draw();
    });
  });
}
