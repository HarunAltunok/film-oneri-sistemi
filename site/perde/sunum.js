"use strict";
const el = (id) => document.getElementById(id),
  one = (sel) => document.querySelector(sel),
  all = (sel) => [...document.querySelectorAll(sel)];
const sections = all("section"),
  reduced = matchMedia("(prefers-reduced-motion: reduce)");
const drawer = el("drawer"),
  app = el("app"),
  cinema = el("cinema");
let current = -1,
  loaded = false,
  waiting = false,
  started = false,
  timeout;
function panel(title, body) {
  el("drawerTitle").textContent = title;
  el("drawerBody").innerHTML = body;
  drawer.showModal();
  drawer.scrollTop = 0;
}
el("close").onclick = () => drawer.close();
drawer.onclick = (e) => {
  if (e.target === drawer && !drawer.matches(":hover")) drawer.close();
};
const digits = (i) => String(i).padStart(2, "0");
function go(i) {
  if (drawer.open) drawer.close();
  const target = sections[Math.max(0, Math.min(i, sections.length - 1))];
  target.scrollIntoView({ behavior: reduced.matches ? "instant" : "smooth" });
}
function observe() {
  const mid = innerHeight / 2;
  const i = sections.findIndex((s) => {
    const b = s.getBoundingClientRect();
    return b.top <= mid && b.bottom >= mid;
  });
  if (i < 0 || i === current) return;
  current = i;
  sections.forEach((s, j) => s.classList.toggle("active", j === i));
  el("chapter").textContent = i ? sections[i].dataset.name : "Yapay Zekâ ve Makine Öğrenimi";
  el("pageNo").textContent = digits(i + 1) + " / " + digits(sections.length);
  el("prev").disabled = !i;
  el("next").disabled = i === sections.length - 1;
  all("#progress button").forEach((b, j) => b.setAttribute("aria-current", i === j));
  if (i >= sections.length - 2) warm();
}
const list = (fn) => sections.map((s, i) => fn(s.dataset.name, i)).join("");
el("progress").innerHTML = list(
  (name, i) => '<button data-jump="' + i + '" aria-label="' + name + '" title="' + name + '"></button>',
);
el("toc").onclick = () =>
  panel(
    "Bölümler",
    list(
      (name, i) =>
        '<button data-jump="' + i + '"><strong>' + digits(i + 1) + "</strong> " + name + "</button>",
    ) +
      "<small>Ok tuşları ile ilerle. B bölümleri, N notları, F tam ekranı açar. D canlı gösterime gider.</small>",
  );
el("prev").onclick = () => go(current - 1);
el("next").onclick = () => go(current + 1);
window.addEventListener("click", (e) => {
  const b = e.target.closest("[data-jump]");
  if (b) go(Number(b.dataset.jump));
});
el("notesBtn").onclick = () => {
  const [time, script, cue, source] = talk[current];
  panel(
    sections[current].dataset.name,
    "<p><strong>" +
      time +
      "</strong></p><p>" +
      script +
      "</p><small>" +
      cue +
      "</small><small>Dayanak &nbsp; " +
      source +
      '</small><button id="qa">Soru ve cevaplar</button>',
  );
  el("qa").onclick = () =>
    panel(
      "Soru ve cevaplar",
      questions.map(([q, a]) => "<p><strong>" + q + "</strong></p><p>" + a + "</p>").join(""),
    );
};
el("refs").onclick = () => panel("Kaynaklar ve katkılar", sources);
el("limits").onclick = () =>
  panel(
    "2020–2026 filmleri",
    "<p>Geçmiş puanı olmayan 1.357 film için metinden içerik etiketleri tahmin ettik. Perde, bu vektörleri seçtiğin filmlerle karşılaştırıp ana listenin altında en fazla beş ek keşif gösteriyor.</p><p>İlk beş seçimden biri 13.172 filmlik model kapsamının dışındaysa veya on KNN adayı kalmazsa ilk on öneri de geniş katalogdaki dengeli KNN ile geliyor.</p><small>209 kişilik tarihsel ölçüm yeni filmlerin isabetini kapsamıyor. Keşifleri ayrıca kullanıcılarla ölçmek gerekiyor.</small>",
  );
el("fullBtn").onclick = async () => {
  try {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await document.documentElement.requestFullscreen();
  } catch {
    panel("Tam ekran", "<p>Tarayıcının tam ekran komutunu kullanabilirsin.</p>");
  }
};
document.addEventListener("keydown", (e) => {
  if (drawer.open || !cinema.hidden || e.metaKey || e.ctrlKey || e.altKey || e.target.tagName === "INPUT")
    return;
  const k = e.key.toLowerCase();
  if (k === " " && e.target.closest("button,a")) return;
  if (["arrowdown", "arrowright", "pagedown", " "].includes(k)) go(current + 1);
  else if (["arrowup", "arrowleft", "pageup"].includes(k)) go(current - 1);
  else if (k === "home") go(0);
  else if (["end", "d"].includes(k)) go(sections.length - 1);
  else if (["b", "n", "f"].includes(k)) el({ b: "toc", n: "notesBtn", f: "fullBtn" }[k]).click();
  else return;
  e.preventDefault();
});
const titles = ["Parazit", "Büyük Budapeşte Oteli", "Dövüş Kulübü", "Ruhların Kaçışı", "Baba"];
const captions = [
  "2019 / Bong Joon-ho",
  "2014 / Wes Anderson",
  "1999 / David Fincher",
  "2001 / Hayao Miyazaki",
  "1972 / Francis Ford Coppola",
];
titles.forEach((name, i) => {
  const b = document.createElement("button"),
    n = i + 1;
  b.style.cssText =
    "background-position:" +
    ((n % 4) * 100) / 3 +
    "% " +
    Math.floor(n / 4) * 50 +
    "%;--a:" +
    (i - 2) * 6 +
    "deg;--dy:" +
    Math.abs(i - 2) * 5 +
    "%";
  b.ariaLabel = name;
  b.title = name;
  b.onclick = () => {
    all("#fan button").forEach((c) => (c.ariaPressed = c === b ? "true" : "false"));
    el("filmCaption").textContent = name + "     /     " + captions[i];
  };
  el("fan").append(b);
});
el("fan").children[2].click();
one(".frames").innerHTML = Array.from(
  { length: 20 },
  (_, i) => '<i class="' + (i >= 16 ? "future" : [1, 4, 7, 12, 14].includes(i) ? "like" : "") + '"></i>',
).join("");
el("common").oninput = () => {
  const n = Number(el("common").value),
    w = (n / (n + 100)) * 100;
  el("n").textContent = n;
  el("pct").textContent = "%" + Math.round(w);
  el("weight").style.width = w + "%";
};
el("common").oninput();
one(".dots").innerHTML = Array.from(
  { length: 70 },
  (_, i) => '<i style="--wait:' + ((i % 14 >= 10 ? 380 : 0) + i * 7) + 'ms"></i>',
).join("");
el("replay").onclick = () =>
  one(".flow")
    .getAnimations({ subtree: true })
    .forEach((a) => {
      a.currentTime = 0;
      a.play();
    });
function toggle(id, fn) {
  const b = el(id);
  b.onclick = () => {
    const on = b.getAttribute("aria-checked") !== "true";
    b.setAttribute("aria-checked", String(on));
    fn(on);
  };
  fn(false);
}
function lift(node) {
  if (!reduced.matches)
    node.animate(
      [
        { opacity: 0.2, transform: "translateY(10px)" },
        { opacity: 1, transform: "none" },
      ],
      { duration: 370 },
    );
}
toggle("neutral", (on) => {
  el("rank").textContent = on ? 19 : 1;
  lift(one(".ordinal"));
});
el("kept").innerHTML = Array.from({ length: 8 }, (_, i) => "<span>" + digits(i + 1) + "</span>").join("");
toggle("balance", (on) => {
  el("represented").textContent = on ? "5 / 5 seçim" : "4 / 5 seçim";
  el("ninth").innerHTML =
    "<b>09</b><span>" + (on ? "Köpek Adası" : "Amelie") + "</span>" + (on ? "<em>49. sıradan</em>" : "");
  el("tenth").innerHTML = "<b>10</b><span>" + (on ? "Amelie" : "Schindler’ın Listesi") + "</span>";
  el("change").textContent = on
    ? "Köpek Adası, hem Parazit hem de Büyük Budapeşte Oteli ile bağlantılı. Böylece beş seçimin tamamı listede karşılık buluyor."
    : "İlk sekiz öneri üç seçime bağlanıyor. Amelie dördüncü seçimi ekliyor. Parazit ilk onda karşılık bulamıyor.";
  lift(el("ninth"));
  lift(el("tenth"));
});
const metricData = [
  [
    [38, 56, 58],
    60,
    ["38 / 209", "56 / 209", "58 / 209"],
    "İlk onda en az bir isabet",
    "SASRec ile isabet oranı %18,18’den %26,79’a çıktı. Aynı grupta 18 ek listeye karşılık geliyor.",
  ],
  [
    [0.05579, 0.09422, 0.09667],
    0.1,
    ["0,05579", "0,09422", "0,09667"],
    "Üst sıralara daha çok ağırlık",
    "NDCG@10, yüksek puan alan filmler ilk sıralara geldikçe artar. Burada toplu deney sonuçlarını karşılaştırıyoruz.",
  ],
  [
    [45.45, 55.5, 53.59],
    60,
    ["%45,45", "%55,50", "%53,59"],
    "Her seçim listede yer buldu mu?",
    "SASRec sürümünde listelerin yarısından fazlasında beş seçimin hepsi en az bir öneriye katkı verdi.",
  ],
  [
    [0.517333, 2.606166, 4.30825],
    5,
    ["0,52 ms", "2,61 ms", "4,31 ms"],
    "Ortanca hesaplama süresi",
    "Yüklü Python modellerinde tek istek süresi. Tarayıcı, ilk yükleme ve görseller bu ölçüme dahil değil.",
  ],
];
function chart(i) {
  const [v, max, values, title, detail] = metricData[i];
  all(".tabs button").forEach((b, k) => b.setAttribute("aria-pressed", String(i === k)));
  el("bars").innerHTML = ["Önceki Perde", "KNN + SASRec", "KNN + SASRec + HSTU"]
    .map(
      (name, k) =>
        '<div class="result"><div><span>' +
        name +
        "</span><b>" +
        values[k] +
        '</b></div><i style="width:' +
        (100 * v[k]) / max +
        '%"></i></div>',
    )
    .join("");
  el("metricName").textContent = title;
  el("meaning").textContent = detail;
}
all(".tabs button").forEach((b, i) => (b.onclick = () => chart(i)));
chart(0);
function openApp() {
  cinema.hidden = false;
  document.body.classList.add("live");
  el("back").focus({ preventScroll: true });
}
function failed() {
  clearTimeout(timeout);
  started = false;
  waiting = false;
  loaded = false;
  el("loadState").textContent =
    "Uygulama açılamadı. Perde.html dosyasını sunumla aynı klasörde tutup tekrar dene.";
  el("launch").disabled = false;
}
function warm() {
  if (started) return;
  started = true;
  el("loadState").textContent = "Film kataloğu hazırlanıyor…";
  timeout = setTimeout(failed, 20000);
  const bundle = el("productHTML");
  if (bundle) {
    const doc = app.contentDocument;
    doc.open();
    doc.write(bundle.textContent.replaceAll("<\\/script", "<" + "/script"));
    doc.close();
  } else app.src = "Perde.html";
}
window.addEventListener("message", (e) => {
  if (e.source !== app.contentWindow) return;
  if (e.data === "perde:error") {
    failed();
    return;
  }
  if (e.data !== "perde:ready") return;
  clearTimeout(timeout);
  loaded = true;
  started = true;
  el("loadState").textContent = "14.529 film hazır";
  el("launch").disabled = false;
  if (waiting) {
    waiting = false;
    openApp();
  }
});
el("launch").onclick = () => {
  if (loaded) openApp();
  else {
    waiting = true;
    el("launch").disabled = true;
    warm();
  }
};
el("back").onclick = () => {
  cinema.hidden = true;
  document.body.classList.remove("live");
  el("launch").focus({ preventScroll: true });
};
el("newSession").onclick = () => {
  if (!confirm("Bu gösterimdeki seçimler ve liste temizlensin mi?")) return;
  el("back").click();
  loaded = false;
  waiting = true;
  app.contentWindow.postMessage("perde:reset", "*");
};
window.addEventListener("scroll", observe, { passive: true });
window.addEventListener("resize", observe);
observe();
for (let n = 1; n <= 5; n++) {
  const film = document.createElement("span");
  film.style.backgroundPosition = ((n % 4) * 100) / 3 + "% " + Math.floor(n / 4) * 50 + "%";
  film.title = titles[n - 1];
  el("miniFilms").append(film);
}

el("staticExample").onclick = () =>
  panel(
    "Sunumdaki beş filmin sonucu",
    "<p>Parazit, Büyük Budapeşte Oteli, Dövüş Kulübü, Ruhların Kaçışı ve Baba için kaydettiğimiz öneriler.</p><ol>" +
      [
        "Ucuz Roman",
        "Kara Şövalye",
        "Baba II",
        "Akıl Defteri",
        "Başlangıç",
        "Sil Baştan",
        "Yüzüklerin Efendisi: Yüzük Kardeşliği",
        "Esaretin Bedeli",
        "Köpek Adası",
        "Amelie",
      ]
        .map((t) => "<li>" + t + "</li>")
        .join("") +
      "</ol><small>Bu örnekte Köpek Adası 49. sıradan 9. sıraya geldi. Yeni seçimlerle hesaplama yapmak için Perde’yi aç.</small>",
  );
