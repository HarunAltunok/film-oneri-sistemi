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
const state = {
  still: reduced.matches,
  w: 0.5,
  pick: 2,
  runtime: 0,
  layer: 0,
  spread: false,
  space: 0,
  depth: 3,
  head: 0,
  order: 0,
  sorted: 0,
  tree: 0,
  film: 0,
};
let studio = null;
try {
  studio = window.makeStudio(evidence, state);
} catch (error) {
  console.warn("WebGL kullanılamıyor", error);
  document.body.classList.add("flat");
}
const scenes = all(".viewport");
const flatText = {
  reel: "Perde / Hibrit öneri mimarisi",
  stack: "Veri • Öğrenme • Sıralama • Çıkarım",
  space: "2.048 film, 384 ve 64 boyutlu iki temsil",
  graph: "Film → İzleyici → Film → İzleyici",
  attention: "İlk konum yalnızca kendisini, son konum beş filmi de görebilir.",
  knn: "w = n / (n + 100)",
  pool: "50 KNN + 20 SASRec",
  tree: "34 özellik, 220 ağaç",
};
for (const v of scenes) {
  const cap = v.nextElementSibling;
  if (!studio) {
    v.textContent = flatText[v.dataset.scene];
    continue;
  }
  const reset = document.createElement("button");
  reset.textContent = "↺  Görünümü sıfırla";
  reset.onclick = () => studio.reset();
  cap.append(reset);
  const tag = document.createElement("div");
  tag.className = "axis";
  tag.textContent = "3B   /   SÜRÜKLE";
  v.append(tag);
}
function setMotion(still) {
  state.still = still;
  if (still)
    document.getAnimations().forEach((a) => {
      if (a.effect.getTiming().iterations !== Infinity) a.finish();
    });
  document.body.classList.toggle("still", still);
  el("motion").textContent = still ? "▶" : "Ⅱ";
  el("motion").ariaLabel = still ? "Hareketi aç" : "Hareketi durdur";
  studio?.redraw();
}
el("motion").onclick = () => setMotion(!state.still);
setMotion(reduced.matches);
function go(index) {
  if (drawer.open) drawer.close();
  const i = Math.max(0, Math.min(index, sections.length - 1));
  if (i === current) return;
  const forward = i > current ? 1 : -1;
  const prev = sections[current],
    s = sections[i];
  current = i;
  if (prev) {
    prev.classList.remove("active");
    prev.inert = true;
  }
  s.classList.add("active");
  s.inert = false;
  s.scrollTop = 0;
  if (prev) prev.getAnimations({ subtree: true }).forEach((a) => a.cancel());
  el("chapter").textContent = i ? s.dataset.name : "Yapay Zekâ ve Makine Öğrenimi";
  el("pageNo").textContent = digits(i + 1) + " / " + digits(sections.length);
  el("prev").disabled = !i;
  el("next").disabled = i === sections.length - 1;
  all("#progress button").forEach((b, j) => b.setAttribute("aria-current", i === j));
  if (!state.still) {
    const ease = "cubic-bezier(.18,.75,.22,1)";
    const speech = s.querySelector(".speech") || s.querySelector(".inside");
    Array.from(speech.children).forEach((n, k) =>
      n.animate(
        [
          { opacity: 0, transform: "translate3d(" + forward * 48 + "px,32px,0)", filter: "blur(7px)" },
          { opacity: 1, transform: "none", filter: "blur(0px)" },
        ],
        { duration: 730, delay: k * 67 + 110, fill: "backwards", easing: ease },
      ),
    );
    if (prev) {
      const film = one("#shutter");
      film.getAnimations().forEach((a) => a.cancel());
      film.animate(
        [
          { transform: "translateX(" + -108 * forward + "%)" },
          { transform: "translateX(0)", offset: 0.41 },
          { transform: "translateX(" + 108 * forward + "%)" },
        ],
        { duration: 700, easing: "cubic-bezier(.55,.03,.22,1)" },
      );
      s.animate(
        [
          {
            opacity: 0.1,
            transform: "perspective(1500px) translateZ(-115px) rotateY(" + -forward * 5 + "deg)",
          },
          { opacity: 1, transform: "none" },
        ],
        { duration: 800, easing: ease },
      );
    }
  }
  state.deploy = s.id === "dagitim";
  studio?.show(s.querySelector(".viewport"));
  if (i >= sections.length - 2) warm();
}
let lastWheel = 0,
  delta = 0;
window.addEventListener(
  "wheel",
  (e) => {
    if (!cinema.hidden || drawer.open || e.ctrlKey || Math.abs(e.deltaX) > Math.abs(e.deltaY)) return;
    const s = sections[current],
      dy = e.deltaY * (e.deltaMode ? 32 : 1),
      now = performance.now();
    if (
      s.scrollHeight > s.clientHeight + 2 &&
      (dy > 0 ? s.scrollTop + s.clientHeight < s.scrollHeight - 3 : s.scrollTop > 3)
    )
      return;
    e.preventDefault();
    if (now - lastWheel > 160) delta = 0;
    const gap = now - lastWheel;
    lastWheel = now;
    if (gap < 140 && now - (window.transitionAt || 0) < 950) return;
    if (now - (window.transitionAt || -1000) < 630) return;
    delta += dy;
    if (Math.abs(delta) > 28) {
      window.transitionAt = now;
      go(current + Math.sign(delta));
      delta = 0;
    }
  },
  { passive: false },
);
let touch = null;
one("main").addEventListener(
  "touchstart",
  (e) => {
    touch = e.target.closest("button,canvas,input,select") ? null : e.touches[0];
  },
  { passive: true },
);
one("main").addEventListener(
  "touchend",
  (e) => {
    if (!touch) return;
    const t = e.changedTouches[0],
      dx = touch.clientX - t.clientX,
      dy = touch.clientY - t.clientY,
      s = sections[current];
    if (Math.abs(dx) > 55 && Math.abs(dx) > Math.abs(dy)) go(current + Math.sign(dx));
    else if (Math.abs(dy) > 60 && s.scrollHeight <= s.clientHeight + 3) go(current + Math.sign(dy));
    touch = null;
  },
  { passive: true },
);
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
      "<small>Ok tuşları ile ilerle. B bölümleri, N notları, F tam ekranı açar. M hareketi açar veya durdurur. D canlı gösterime gider.</small>",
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
  if (
    drawer.open ||
    !cinema.hidden ||
    e.metaKey ||
    e.ctrlKey ||
    e.altKey ||
    ["INPUT", "SELECT"].includes(e.target.tagName)
  )
    return;
  const k = e.key.toLowerCase();
  if (k === " " && e.target.closest("button,a")) return;
  if (["arrowdown", "arrowright", "pagedown", " "].includes(k)) go(current + 1);
  else if (["arrowup", "arrowleft", "pageup"].includes(k)) go(current - 1);
  else if (k === "m") el("motion").click();
  else if (k === "home") go(0);
  else if (["end", "d"].includes(k)) go(sections.length - 1);
  else if (["b", "n", "f"].includes(k)) el({ b: "toc", n: "notesBtn", f: "fullBtn" }[k]).click();
  else return;
  e.preventDefault();
});
const titles = ["Parazit", "Büyük Budapeşte Oteli", "Dövüş Kulübü", "Ruhların Kaçışı", "Baba"];
const fmt = (v, n = 2) => v.toLocaleString("tr-TR", { minimumFractionDigits: n, maximumFractionDigits: n });
function buttons(selector, initial, fn) {
  const items = all(selector);
  items.forEach(
    (b, i) =>
      (b.onclick = () => {
        items.forEach((n) => (n.ariaPressed = n === b ? "true" : "false"));
        fn(i);
        studio?.redraw();
      }),
  );
  items[initial].click();
}
buttons(".techList button", 0, (i) => {
  state.layer = i;
  el("techInfo").textContent = [
    "pandas ile puanları birleştirip Parquet’e yazdık. SciPy’nin CSR matrisi, yalnızca gözlenen puanları saklıyor.",
    "PyTorch ile SASRec ve LightGCN’i eğittik. ONNX Runtime üzerinden MiniLM’i çalıştırarak özet vektörlerini önceden hazırladık.",
    "LightGBM, her profilin adaylarını aynı grupta karşılaştırıyor. LambdaRank hedefiyle 220 karar ağacı eğittik.",
    "JavaScript, modelin gerçek puanlarını tarayıcıda hesaplıyor. Three.js ve WebGL sunumdaki 3B veriyi çiziyor.",
  ][i];
});
el("explode").onclick = () => {
  state.spread = !state.spread;
  el("explode").textContent = state.spread ? "Katmanları ayır" : "Katmanları birleştir";
  studio?.redraw();
};
el("splitInfo").onclick = () =>
  panel(
    "Veri hazırlığı ve değerlendirme",
    "<p>MovieLens kimliklerini TMDB ile eşleştirdik. Temizleme sonrasında 162.242 kullanıcı ve 13.172 film kaldı. Tag Genome, filmleri 1.128 içerik etiketiyle tanımlıyor.</p><p>KNN ve LightGCN için 112.242 kullanıcı, sıralayıcı için 30 bin, doğrulama ve test için ayrı ayrı 10 bin kullanıcı ayırdık. SASRec bu grupların geçmiş puanlarını eğitimde gördü.</p><p>Bu nedenle ham veride eğitim matrisi dışında kalan 299 kişiyi ayrıca inceledik. Katalog eşleşmesi, beş yüksek puan ve sonradan gelen bir hedef şartını 209 kişi sağladı.</p>",
  );
one(".frames").innerHTML = Array.from(
  { length: 20 },
  (_, i) =>
    '<i class="' +
    (i >= 16 ? "future" : [1, 4, 7, 12, 14].includes(i) ? "like" : "") +
    '" style="animation-delay:' +
    i * 36 +
    'ms"></i>',
).join("");
el("common").oninput = () => {
  const n = Number(el("common").value);
  state.w = n / (n + 100);
  el("n").textContent = n;
  el("pct").textContent = "%" + Math.round(state.w * 100);
  studio?.redraw();
};
el("common").oninput();

function cosine() {
  const k = state.space ? "gcn" : "ozet";
  const value = evidence.cosine[k][state.pick];
  el("filmCaption").textContent = titles[state.pick] + " × Ucuz Roman · Kosinüs benzerliği " + fmt(value, 4);
  el("spaceNote").textContent = state.space
    ? "Bu örnekte dört film neredeyse aynı noktaya düşüyor. Tek başına bu ölçü onları ayırt etmekte zorlanıyor."
    : "Kosinüs benzerliğini özgün vektörlerde hesaplıyoruz. Üç boyuta indirirken bazı ayrıntılar kayboluyor.";
}
titles.forEach((name, i) => {
  const b = document.createElement("button"),
    n = i + 1;
  b.style.backgroundPosition = ((n % 4) * 100) / 3 + "% " + Math.floor(n / 4) * 50 + "%";
  b.ariaLabel = name;
  b.title = name;
  el("fan").append(b);
});
buttons("#fan button", 2, (i) => {
  state.pick = i;
  cosine();
});
buttons("#spaceBtns button", 0, (i) => {
  state.space = i;
  el("spaceCopy").textContent = i
    ? "LightGCN, aynı filmleri beğenen izleyicilerden 64 boyutlu vektörler öğrenir. Komşuluk artık izleyici tercihlerini yansıtır."
    : "MiniLM, İngilizce film özetlerini 384 boyutlu vektörlere dönüştürür. Yakınlık, iki hikâyenin anlamsal benzerliğini yansıtır.";
  cosine();
});
buttons("#depthBtns button", 3, (i) => {
  state.depth = i;
  el("depthText").textContent = [
    "Başlangıçta her film ve izleyicinin öğrenilebilir bir vektörü var.",
    "Film, kendisini beğenen izleyicilerden bilgi alır.",
    "Aynı izleyiciye bağlanan diğer filmlerin bilgisi de ilk filme ulaşır.",
    "Üç adımlık komşuluk eklenir. Son temsil, başlangıç ve üç katmanın ortalamasıdır.",
  ][i];
});
el("bpr").onclick = () =>
  panel(
    "LightGCN nasıl eğitildi?",
    "<p>112.242 izleyicinin 6.946.362 beğeni bağlantısını kullandık. Her kenar, iki ucun derece çarpımının kareköküne bölünerek ölçeklendi.</p><p>BPR kaybı, izleyicinin beğendiği bir filmi etkileşim kurmadığı bir filmin önüne taşımayı öğretir. Etkileşimsiz bir film gerçek bir olumsuz oy sayılmaz.</p><p>Bu sürümde üç eğitim turu ve üç yayılım katmanı var. LightGCN’in 64 boyutlu film vektörlerinden dört benzerlik özelliği üretiyoruz.</p>",
  );
const weights = document.createElement("div");
weights.className = "weights";
one("#sasrec figcaption").before(weights);
function attentionText() {
  const seq = state.order ? [...titles].reverse() : titles;
  const a = evidence.attention[state.order][state.head][4],
    i = a.indexOf(Math.max(...a));
  const short = ["Parazit", "Budapeşte", "Dövüş", "Ruhların", "Baba"];
  weights.innerHTML = a
    .map(
      (value, j) =>
        '<div title="' +
        seq[j] +
        '" style="--w:' +
        100 * value +
        '%"><span>' +
        (j + 1) +
        " · " +
        short[titles.indexOf(seq[j])] +
        "</span>%" +
        fmt(value * 100, 1) +
        "</div>",
    )
    .join("");
  el("attText").textContent =
    "Son konumdaki " +
    seq[4] +
    ", en yüksek dikkat ağırlığını " +
    seq[i] +
    " filmine veriyor (%" +
    fmt(100 * a[i], 1) +
    ").";
  el("reverse").textContent = state.order ? "İlk sıraya dön" : "Sırayı ters çevir";
  studio?.redraw();
}
buttons("#headBtns button", 0, (i) => {
  state.head = i;
  attentionText();
});
el("reverse").onclick = () => {
  state.order = 1 - state.order;
  attentionText();
};
el("maskInfo").onclick = () =>
  panel(
    "Beş seçim, 120 diziliş",
    "<p>Aktif diziliş</p><ol>" +
      (state.order ? [...titles].reverse() : titles).map((t) => "<li>" + t + "</li>").join("") +
      "</ol><p>Her satır, o konumdaki filmin kendisine ve önceki filmlere verdiği dikkat ağırlıklarını gösterir. Gelecek konumların ağırlığı sıfırdır. Bu değerler filmi beğenme olasılığı değildir.</p><p>Eğitimde en fazla 200 konum, 128 boyut, iki Transformer katmanı ve katman başına iki dikkat başlığı kullandık. Kayıp fonksiyonu tam katalog üzerinde çapraz entropiydi.</p><p>Çıkarımda beş seçimin 5! = 120 dizilişi için son durumları ortalayıp katalogla bir kez çarpıyoruz. Böylece ilk tıklanan film avantaj kazanmıyor.</p>",
  );
function showPool() {
  el("sortPool").innerHTML =
    (state.sorted ? "Kaynaklara dön" : "Adayları sırala") + ' <svg><use href="#arrow"/></svg>';
  el("poolInfo").textContent = state.sorted
    ? "Örnek profilde üst sıradaki 10 adayın " +
      evidence.trace.slice(0, 10).filter((v) => v.source).length +
      " tanesi SASRec’ten geldi. Noktaları soldan sağa okuyabilirsin."
    : "Aday havuzuna girmeyen bir filmi sonraki aşama öne çıkaramaz. İkinci kaynak bu yüzden önemli.";
  studio?.redraw();
}
el("sortPool").onclick = () => {
  state.sorted = 1 - state.sorted;
  showPool();
};
showPool();
const nice = {
  sasrec_logit: "SASRec puanı",
  sasrec_gap: "En iyi SASRec puanından fark",
  knn: "KNN puanı",
  genome_max: "En yüksek etiket benzerliği",
  begeni_orani: "Beğeni oranı",
  en_yeni_fark: "En yeni seçime göre yıl farkı",
};
function route() {
  let node = evidence.trees[state.tree],
    steps = 0,
    first;
  const film = evidence.trace[state.film];
  while (Array.isArray(node)) {
    const [id, threshold] = node,
      value = film.x[id],
      left = value <= threshold;
    if (!steps)
      first =
        (nice[evidence.names[id]] || evidence.names[id]) +
        " " +
        fmt(value, 3) +
        (left ? " ≤ " : " > ") +
        fmt(threshold, 3);
    node = node[left ? 3 : 4];
    steps++;
  }
  el("treeRead").textContent =
    "İlk eşik · " + first + ". " + steps + " karardan sonra bu ağacın puana katkısı " + fmt(node, 4) + ".";
  studio?.redraw();
}
evidence.trace.slice(0, 10).forEach((c, i) => el("candidate").add(new Option(c.name, i)));
evidence.trees.forEach((_, i) => el("treeNo").add(new Option(i + 1 + ". ağaç", i)));
el("candidate").onchange = () => {
  state.film = +el("candidate").value;
  route();
};
el("treeNo").onchange = () => {
  state.tree = +el("treeNo").value;
  route();
};
route();
el("features").onclick = () =>
  panel(
    "34 özellik nasıl oluştu?",
    "<p><strong>14 temel özellik</strong><br>5 KNN göstergesi, 4 puan istatistiği ve yıl, dil, yönetmen için 5 değer.</p><p><strong>16 yakınlık ölçüsü</strong><br>Tür, Tag Genome, MiniLM ve LightGCN için en yüksek, ortalama, en düşük ve KNN ağırlıklı benzerlik.</p><p><strong>4 SASRec değeri</strong><br>Ham puan, en yüksek puandan fark, en yüksek ve ortalama vektör benzerliği.</p><p>23.238 gruptaki 1.626.660 aday satırıyla eğittik. İlk beş ağacı burada inceleyebilirsin. Nihai puan 220 ağacın toplamıdır.</p><p>Ucuz Roman’ın yalnızca dört SASRec özelliğini grup medyanlarına çekince sırası 1’den 19’a düşüyor. Bu bir duyarlılık deneyi.</p>",
  );
buttons("#runBtns button", 0, (i) => {
  state.runtime = i;
  el("runtimeInfo").textContent = i
    ? "Beş seçimi JavaScript işliyor. SASRec ortak dizi başlangıçlarını paylaşıyor. LambdaRank, ağaçlardaki eşikleri izleyerek puanları topluyor."
    : "KNN komşularını ve MiniLM ile LightGCN vektörlerini önceden hesapladık. PyTorch ağırlıklarını ve LightGBM ağaçlarını tarayıcı için dışa aktardık.";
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
  if (!state.still)
    node.animate(
      [
        { opacity: 0.2, transform: "translateY(10px)" },
        { opacity: 1, transform: "none" },
      ],
      { duration: 370 },
    );
}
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
go(0);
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
