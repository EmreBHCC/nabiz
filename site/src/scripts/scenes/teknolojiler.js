import { $, esc, isArr } from "../util.js";

let groups;
function draw(button) {
  const bar = button.parentElement;
  for (const b of bar.children) b.setAttribute("aria-pressed", String(b === button));
  const list = bar.nextElementSibling;
  const rows = groups[button.dataset.stack];
  if (!isArr(rows)) {
    list.textContent = "Bu filtreyle eşleşen başlık yok.";
    return;
  }
  list.innerHTML = rows.map(({ name, count, example }) => {
    const share = 100 * count / rows[0].count;
    return '<a target="_blank" rel="noopener noreferrer" href="https://news.ycombinator.com/item?id=' +
      encodeURIComponent(example) + '" aria-label="' + esc(name) + ', ' + esc(count) +
      ' başlık. Örneği Hacker News’te aç (yeni sekme)">' + esc(name) +
      '<i style="--share:' + share + '%"></i><b>' + esc(count) + '</b><span aria-hidden="true">↗</span></a>';
  }).join("");
}

export function render(d) {
  groups = d.stack?.groups;
  $("#stack-link").hidden = !groups;
  if (!groups) return false;
  $("#stack-source").textContent = "Hacker News · Son 7 gün · İlk 8" + (d.stack.days < 7 ? " · " + d.stack.days + " gün veri var" : "");
  $("#stack-topics").hidden = !d.konular?.some(a => a.key === "yapay-zeka" && isArr(a.topics));
  for (const bar of document.querySelectorAll(".stack-grid [role=group]")) {
    draw($('[aria-pressed="true"]', bar) || bar.firstElementChild);
  }
  return true;
}

export function bind() {
  for (const button of document.querySelectorAll("[data-stack]")) {
    button.addEventListener("click", () => draw(button));
  }
}
