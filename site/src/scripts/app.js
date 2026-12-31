// Giriş noktası: data.json'u yükler, her sahneyi çizer, sahne takibini (ışık, noktalar, ilerleme) yürütür.
// Veri tek kaynaktan gelir: BASE_URL + "data.json" (şema: docs/SOZLESME.md).
import { $, isArr, isObj, reduce, toast } from "./util.js";
import * as header from "./header.js";
import * as konular from "./konular.js";
import * as giris from "./scenes/giris.js";
import * as gundem from "./scenes/gundem.js";
import * as ayrisma from "./scenes/ayrisma.js";
import * as teknolojiler from "./scenes/teknolojiler.js";
import * as github from "./scenes/github.js";
import * as radar from "./scenes/radar.js";
import * as gecmis from "./scenes/gecmis.js";
import * as kaynaklar from "./scenes/kaynaklar.js";

// Sahne kaydı: id -> çizici. render(data) false dönerse (ya da hata atarsa) sahne gizlenir.
const SCENES = [
  ["s0", giris],
  ["s1", gundem],
  ["s2", ayrisma],
  ["s3", radar],
  ["teknolojiler", teknolojiler],
  ["github", github],
  ["s4", gecmis],
  ["s5", kaynaklar],
];

const BASE = import.meta.env.BASE_URL;
const DATA_URL = (BASE.endsWith("/") ? BASE : BASE + "/") + "data.json";
const REFRESH_MS = 5 * 60000;

let DATA = null;
let fileStamp; // dosyadaki updatedAt; değişmediyse yeniden çizilmez

function renderScene(id, mod, d) {
  const el = document.getElementById(id);
  el.hidden = false;
  let ok = false;
  try {
    ok = mod.render(d) !== false;
  } catch (e) {
    console.warn("Nabız: " + id + " çizilemedi, sahne gizlendi.", e);
  }
  el.hidden = !ok;
}

function renderAll() {
  header.render(DATA);
  SCENES.forEach(([id, mod]) => renderScene(id, mod, DATA));
  konular.render(DATA); // radardan sonra: açık panel yeni veriye geçer
  buildDots();
}

async function pull(first) {
  try {
    const r = await fetch(DATA_URL, { cache: "no-store" });
    if (!r.ok) throw new Error("HTTP " + r.status);
    const j = await r.json();
    if (!isObj(j)) throw new Error("data.json nesne değil");
    if (!first && j.updatedAt === fileStamp) return;
    fileStamp = j.updatedAt;
    DATA = j;
    renderAll();
    if (first && ["#teknolojiler", "#github"].includes(location.hash) && !$(location.hash).hidden) {
      $(location.hash).scrollIntoView({ behavior: "instant" });
    }
    if (!first) toast("Veri güncellendi");
  } catch (e) {
    if (first) {
      console.warn("Nabız: data.json yüklenemedi.", e);
      header.failed();
      SCENES.slice(1).forEach(([id]) => { document.getElementById(id).hidden = true; });
      buildDots();
    }
  }
}

/* ---------- Örnek veride deneme düğmesi: gündemi yeniden sıralar (yalnız sample: true) ---------- */
$("#demo").addEventListener("click", () => {
  if (!DATA || DATA.sample !== true || !isObj(DATA.gundem)) return;
  Object.keys(DATA.gundem).forEach((k) => {
    if (!isArr(DATA.gundem[k])) return;
    DATA.gundem[k] = DATA.gundem[k]
      .map((o) => (isObj(o) && typeof o.x === "number" ? { ...o, x: Math.max(1.5, o.x * (0.85 + Math.random() * 0.3)) } : o))
      .sort((a, b) => (b && b.x) - (a && a.x));
  });
  DATA.updatedAt = new Date().toISOString();
  header.render(DATA);
  gundem.render(DATA, { swap: true });
  giris.render(DATA);
  toast("Veri güncellendi: gündem yeniden sıralandı");
});

/* ---------- Sahne takibi ---------- */
const scenes = [...document.querySelectorAll(".scene")];
const dots = $("#dots");
let current = scenes[0];

function visibleScenes() { return scenes.filter((s) => !s.hidden); }

function buildDots() {
  dots.innerHTML = visibleScenes().map((s) => {
    const t = s.getAttribute("data-title");
    return '<a href="#' + s.id + '" data-d="' + s.id + '" aria-label="' + t + '" title="' + t + '"></a>';
  }).join("");
  setActive(current && !current.hidden ? current : scenes[0]);
}

function setActive(sc) {
  current = sc;
  document.body.setAttribute("data-scene", sc.getAttribute("data-idx"));
  [...dots.children].forEach((a) => a.setAttribute("aria-current", a.getAttribute("data-d") === sc.id ? "true" : "false"));
}

function go(sc) { if (sc) sc.scrollIntoView({ behavior: reduce ? "auto" : "smooth" }); }

dots.addEventListener("click", (e) => {
  const a = e.target.closest("a");
  if (!a) return;
  e.preventDefault();
  go(document.getElementById(a.getAttribute("data-d")));
});

document.addEventListener("click", (e) => {
  const g = e.target.closest("[data-go]");
  if (!g) return;
  // hedef gizliyse sonraki görünür sahneye git
  const from = scenes.indexOf(document.getElementById("s" + g.getAttribute("data-go")));
  go(scenes.slice(Math.max(0, from)).find((s) => !s.hidden));
});

gundem.bind();
radar.bind();
github.bind();
teknolojiler.bind();
konular.bind();
gecmis.bind();

function startTracking() {
  document.documentElement.classList.remove("boot");
  setActive(scenes[0]);
  scenes[0].classList.add("play");
  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver((es) => {
      es.forEach((en) => {
        if (en.intersectionRatio >= 0.35) { en.target.classList.add("play"); setActive(en.target); }
        else if (en.intersectionRatio === 0) en.target.classList.remove("play");
      });
    }, { threshold: [0, 0.35, 0.6] });
    scenes.forEach((s) => io.observe(s));
  }
}

function onScroll() {
  const h = document.documentElement, m = h.scrollHeight - h.clientHeight;
  $("#progbar").style.width = (m > 0 ? Math.min(100, h.scrollTop / m * 100) : 0) + "%";
}
addEventListener("scroll", onScroll, { passive: true });

// Veri gelince giriş animasyonu başlar; ağ yavaşsa en geç 2,5 sn sonra.
let started = false;
const start = () => { if (!started) { started = true; startTracking(); onScroll(); } };
const fallback = setTimeout(start, 2500);
pull(true).finally(() => { clearTimeout(fallback); start(); });
setInterval(() => pull(false), REFRESH_MS);
