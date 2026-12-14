"use strict";
const $ = (id) => document.getElementById(id),
  icon = (name) => `<svg class="ic" aria-hidden="true"><use href="#${name}"/></svg>`;
const e = (v) =>
  String(v ?? "").replace(
    /[&<>"']/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c],
  );
const norm = (s) =>
  s
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/ı/g, "i")
    .replace(/[^a-z0-9]+/g, " ")
    .trim();
const genres = {
  Drama: "Dram",
  Comedy: "Komedi",
  Thriller: "Gerilim",
  Action: "Aksiyon",
  Romance: "Romantik",
  Crime: "Suç",
  Adventure: "Macera",
  Horror: "Korku",
  "Sci-Fi": "Bilim Kurgu",
  Fantasy: "Fantastik",
  Mystery: "Gizem",
  Children: "Aile",
  Animation: "Animasyon",
  Documentary: "Belgesel",
  War: "Savaş",
  Musical: "Müzikal",
  Western: "Western",
  "Film-Noir": "Kara Film",
  History: "Tarih",
};
const tabs = [
  "Öne çıkanlar",
  "Bilim Kurgu",
  "Dram",
  "Komedi",
  "Gerilim",
  "Animasyon",
  "Romantik",
  "Aksiyon",
  "Korku",
  "Suç",
  "Macera",
  "Gizem",
  "Fantastik",
  "Belgesel",
  "Aile",
  "Tarih",
  "Savaş",
  "Müzikal",
  "Western",
  "Kara Film",
];
const featured = [
  11239, 13149, 11229, 2614, 4939, 764, 11348, 12453, 9951, 11161, 9077, 8978, 8408, 203, 2261, 302, 13163,
  1479, 12442, 1062, 6260, 1114, 339, 13889, 4420, 8523, 12728, 280, 13890, 1072, 1102, 12539, 11886, 46, 277,
  14099, 1126, 4400, 10527, 13411, 11153, 3145, 10839, 3800, 9475, 13177, 559, 4335, 11033, 14112, 1504, 2789,
  1497, 347, 5748, 0,
];
const scenes = [12453, 11239, 11229, 12728, 4939, 203, 13889, 1479];
const endpoint = "https://image.tmdb.org/t/p/";
const embedded = window.parent !== window;
const key = embedded ? "perde.sunum.v1" : "perde.v1";
const illustrated = featured.slice(0, 12);
function artwork(i) {
  const n = illustrated.indexOf(i);
  return n < 0
    ? ""
    : `<span class="illustration" aria-hidden="true" style="background-position:${((n % 4) * 100) / 3}% ${Math.floor(n / 4) * 50}%"></span>`;
}
let F = [],
  offset,
  ids,
  similarity,
  choices = [],
  saved = [],
  seen = [],
  order = [],
  pool = [],
  ready = false;
let scene = 0,
  tab = 0,
  limit = 42,
  mode = "pick",
  shuffled = null,
  results = [],
  activeId,
  undo,
  timer,
  fromLibrary = false;
const modal = $("modal"),
  query = $("q");
function cover(i, size = "w342", lazy = true) {
  const f = F[i];
  if (illustrated.includes(i)) return artwork(i);
  return f.poster
    ? `<img ${lazy ? 'loading="lazy"' : ""} src="${endpoint}${size}${e(f.poster)}" alt="">`
    : "";
}
document.addEventListener(
  "error",
  (ev) => {
    if (ev.target.tagName === "IMG") ev.target.remove();
  },
  true,
);
function action(verb, label, i, cls = "") {
  return `<button class="${cls}" data-action="${verb}" data-id="${i}">${label}</button>`;
}
function flash(text, backAction) {
  clearTimeout(timer);
  undo = backAction;
  $("toast").innerHTML = e(text) + (undo ? '<button data-action="undo">Geri al</button>' : "");
  $("toast").hidden = false;
  timer = setTimeout(() => ($("toast").hidden = true), 4500);
}
function persist() {
  if (embedded) {
    updateNav();
    return;
  }
  try {
    localStorage.setItem(key, JSON.stringify({ choices, saved, seen }));
  } catch {
    flash("Bu tarayıcı seçimleri yalnızca bu oturumda tutabiliyor.");
  }
  updateNav();
}
function updateNav() {
  $("nSaved").textContent = saved.length;
  document.querySelector(".lib").classList.toggle("has", saved.length > 0);
}
function restore() {
  try {
    let o = JSON.parse(localStorage.getItem(key)) || {};
    const clean = (a) => [...new Set(Array.isArray(a) ? a.filter((i) => Number.isInteger(i) && F[i]) : [])];
    choices = clean(o.choices).slice(0, 5);
    saved = clean(o.saved);
    seen = clean(o.seen);
  } catch {}
  updateNav();
}
function setScene(i) {
  const f = F[i];
  $("scene").classList.toggle("artwork", mode === "pick" && scene === 0);
  $("scene").innerHTML =
    f.still && !(mode === "pick" && scene === 0)
      ? `<img src="${endpoint}w1280${e(f.still)}" alt="" fetchpriority="high">`
      : "";
  $("sceneTitle").setAttribute("aria-label", f.title + " filmini incele");
  $("sceneTitle").innerHTML = `${icon("film")} ${e(f.title)} <span>· &nbsp;${f.year}</span>`;
}
function renderSlots() {
  const count = choices.length;
  $("selectionLine").style.width = count * 20 + "%";
  $("discover").setAttribute("aria-label", count === 5 ? "Önerilerimi gör" : 5 - count + " film daha seç");
  $("example").hidden = !embedded || count > 0;
  $("counter").setAttribute("aria-live", "polite");
  $("counter").innerHTML =
    `<div><span>Seçimlerin</span><b>${count} / 5</b></div>` +
    (count ? `<button data-action="reset">Temizle</button>` : "<small>Afişlere dokunarak seç</small>");
  $("slots").innerHTML = Array.from({ length: 5 }, (_, n) => {
    const i = choices[n];
    if (i === undefined) return `<span class="slot" aria-hidden="true">${n + 1}</span>`;
    return `<button class="slot filled" style="--h:${(i * 47) % 360}" data-action="pick" data-id="${i}" aria-label="${e(F[i].title)} seçimini kaldır" title="${e(F[i].title)}">${e(
      F[i].title
        .split(/\s+/)
        .slice(0, 2)
        .map((s) => s[0])
        .join("")
        .toLocaleUpperCase("tr"),
    )}${cover(i, "w342", false)}<span class="remove">${icon("x")}</span></button>`;
  }).join("");
  $("discover").disabled = count !== 5;
}
function card(i, rank = 0) {
  const f = F[i],
    selected = choices.includes(i),
    mark = saved.includes(i);
  const picker = !rank;
  const badge = picker
    ? `<span class="badge">${icon(selected ? "tick" : "add")}</span>`
    : `<span class="rank">${rank}</span>`;
  return `<article class="card ${picker && selected ? "chosen" : ""}" data-film="${i}">
 <button class="poster" style="--h:${(i * 47) % 360}" data-id="${i}" data-action="${picker ? "pick" : "detail"}" aria-label="${e(f.title + " " + (f.year || ""))}" ${picker ? `aria-pressed="${selected}"` : ""}>
 <span class="alt">${e(f.title)}</span>${cover(i)}${badge}</button>
 ${picker ? "" : `<button class="badge ${mark ? "saved" : ""}" data-action="save" data-id="${i}" aria-label="${e(f.title)} ${mark ? "listemden çıkar" : "listeme ekle"}" aria-pressed="${mark}">${icon("save")}</button>`}
 <button class="label" title="${e(f.title)}" data-action="detail" data-id="${i}">${e(f.title)}</button>
 <div class="fine">${[f.year || "", f.genres[0]].filter(Boolean).join(" &nbsp;·&nbsp; ")}</div></article>`;
}
function showChoices() {
  renderSlots();
  for (const c of $("movies").querySelectorAll(".card")) {
    let yes = choices.includes(+c.dataset.film);
    c.classList.toggle("chosen", yes);
    c.querySelector(".poster").setAttribute("aria-pressed", yes);
    c.querySelector(".badge").innerHTML = icon(yes ? "tick" : "add");
  }
}
function renderGrid() {
  let q = norm(query.value);
  const searching = !!query.value.trim();
  $("tools").hidden = searching;
  $("summary").hidden = !searching;
  document.querySelector(".find button").hidden = !query.value;
  document.querySelector(".find kbd").hidden = !!query.value;
  if (searching) {
    const words = q.split(" ");
    const score = (f) => (f.keys.some((k) => k === q) ? 0 : f.keys.some((k) => k.startsWith(q)) ? 1 : 2);
    pool = q
      ? order
          .filter((i) => words.every((w) => F[i].all.includes(w)))
          .sort((a, b) => score(F[a]) - score(F[b]))
      : [];
    $("summary").innerHTML =
      `<b>${pool.length.toLocaleString("tr-TR")} film</b><button data-action="clear">Tüm filmlere dön ${icon("x")}</button>`;
  } else {
    pool = shuffled || order.filter((i) => !tab || F[i].genres.includes(tabs[tab]));
    $("genres")
      .querySelectorAll("button")
      .forEach((b, n) => {
        b.classList.toggle("active", n === tab);
        b.setAttribute("aria-pressed", n === tab);
      });
  }
  $("movies").innerHTML = pool.length
    ? pool
        .slice(0, limit)
        .map((i) => card(i))
        .join("")
    : '<div class="empty"><b>Film bulunamadı.</b>Türkçe adını, özgün adını ya da yönetmenini deneyebilirsin.</div>';
  document.querySelector(".more").hidden = pool.length <= limit;
}
function pick(i) {
  if (choices.includes(i)) choices = choices.filter((n) => n !== i);
  else if (choices.length === 5) {
    replaceOne(i);
    return;
  } else choices.push(i);
  if (modal.open) modal.close();
  persist();
  if (mode === "results") home();
  showChoices();
  if (query.value && choices.includes(i)) {
    query.value = "";
    limit = 42;
    renderGrid();
    query.blur();
    scrollTo(0, 0);
  }
}
function mix() {
  let copy = pool.slice(0, Math.min(pool.length, 850));
  for (let j = copy.length - 1; j > 0; j--) {
    const k = Math.floor(Math.random() * (j + 1));
    [copy[j], copy[k]] = [copy[k], copy[j]];
  }
  shuffled = copy.concat(pool.slice(copy.length));
  limit = 42;
  renderGrid();
}
// Seçim sırasından bağımsız, adayların beş seçime katkılarını topla.
function candidatesFor(selected, hidden, graph) {
  const offsets = graph?.offset ?? offset,
    neighbors = graph?.ids ?? ids,
    weights = graph?.similarity ?? similarity;
  const blocked = new Set([...selected, ...hidden]),
    all = new Map();
  function add(i, k, v, fallback) {
    if (blocked.has(i)) return;
    if (!all.has(i)) all.set(i, { i, parts: new Float32Array(5), fallback });
    all.get(i).parts[k] = v;
  }
  for (let k = 0; k < 5; k++) {
    const id = selected[k];
    for (let j = offsets[id]; j < offsets[id + 1]; j++) add(neighbors[j], k, weights[j], false);
  }
  // Yalnızca on aday bile kalmadıysa grafın diğer yönünden eksikleri tamamla.
  if (!graph && all.size < 10) {
    const index = new Map(selected.map((id, k) => [id, k]));
    for (let i = 0; i < F.length; i++) {
      if (all.has(i) || blocked.has(i)) continue;
      for (let j = offset[i]; j < offset[i + 1]; j++) {
        const k = index.get(ids[j]);
        if (k !== undefined) add(i, k, similarity[j], true);
      }
    }
  }
  let candidates = [...all.values()];
  for (const c of candidates) {
    c.score = c.parts.reduce(graph ? sum32 : (a, b) => a + b, 0);
    c.contribution = selected
      .map((i, k) => [i, c.parts[k] / c.score])
      .filter((p) => p[1] > 0)
      .sort((a, b) => b[1] - a[1]);
  }
  candidates.sort((a, b) => Number(a.fallback) - Number(b.fallback) || b.score - a.score || a.i - b.i);
  return graph ? candidates : candidates.slice(0, 50);
}

function classicRank(candidates) {
  let ranked = [],
    load = [0, 0, 0, 0, 0];
  // İlk sırayı koru, sonra daha az temsil edilen seçimlerin ağırlığını artır.
  while (candidates.length && ranked.length < 10) {
    let top = 0,
      max = -1;
    if (ranked.length)
      for (let j = 0; j < candidates.length; j++) {
        const c = candidates[j];
        if (c.fallback && !candidates[top].fallback) break;
        const utility = c.parts.reduce((s, v, k) => s + v / (1 + load[k]) ** 0.65, 0);
        if (utility > max) {
          max = utility;
          top = j;
        }
      }
    const winner = candidates.splice(top, 1)[0];
    ranked.push(winner);
    for (let k = 0; k < 5; k++) load[k] += winner.parts[k] / winner.score;
  }
  return ranked;
}
function home() {
  mode = "pick";
  document.body.classList.remove("showing");
  $("intro").hidden = $("browse").hidden = $("dock").hidden = false;
  $("results").hidden = true;
  $("results").innerHTML = "";
  results = [];
  setScene(scenes[scene]);
  renderSlots();
  renderGrid();
  scrollTo(0, 0);
}
function meta(f) {
  const minutes = f.runtime
    ? `${Math.floor(f.runtime / 60) ? Math.floor(f.runtime / 60) + " sa " : ""}${f.runtime % 60 ? (f.runtime % 60) + " dk" : ""}`
    : "";
  return `<div class="meta">${[f.year, minutes, ...f.genres.slice(0, 2)].filter(Boolean).map(e).join(" &nbsp;·&nbsp; ")}</div>`;
}
function saveButton(i) {
  const added = saved.includes(i);
  return action(
    "save",
    icon(added ? "tick" : "save") + (added ? "Listemde" : "Listeme ekle"),
    i,
    "ghost " + (added ? "marked" : ""),
  );
}
function showResults(reset = true) {
  if (choices.length !== 5) return;
  document.body.classList.add("showing");
  mode = "results";
  $("intro").hidden = $("browse").hidden = $("dock").hidden = true;
  $("results").hidden = false;
  $("example").hidden = true;
  results = rankFilms(choices, seen);
  recentFilms = rankRecent(choices, seen, results);
  if (reset) scrollTo(0, 0);
  if (!results.length) {
    $("results").innerHTML =
      '<div class="empty"><b>Bu seçimlere uygun başka film kalmadı.</b><button data-action="home">Seçimleri değiştir</button> &nbsp; <button data-action="library">İzlediklerimi düzenle</button></div>';
    return;
  }
  let lead = results[0],
    i = lead.i,
    f = F[i];
  setScene(i);
  $("results").innerHTML = `<div class="wrap feature"><div class="feature-copy">
 <div class="eyebrow">01 &nbsp; / &nbsp; ${results.length} &nbsp;&nbsp; SENİN İÇİN</div>
 <h1>${e(f.title)}</h1>${meta(f)}
 <p class="desc">${e(f.plot)}</p>
 ${lead.lambda === undefined ? '<p class="method-note">Bu listede geniş kataloğun film benzerliklerini kullandık.</p>' : ""}
 ${action("detail", icon("info") + "Neden bu film? " + icon("right"), i, "reason")}
 <div class="actions">${action("detail", "Filmi incele " + icon("next"), i, "cta")}${saveButton(i)}
 ${action("seen", icon("tick") + "İzledim", i, "ghost")}</div>
 </div></div>
 <div class="wrap"><div class="section-head"><h2>${results.length > 1 ? "Diğer önerilerin" : "Seçimlerin"}</h2>
 <button class="edit" data-action="home">${icon("back")} Seçimleri değiştir</button></div>
 <div class="grid result-grid">${results
   .slice(1)
   .map((r, j) => card(r.i, j + 2))
   .join("")}</div>
 <section id="ballot" class="poll">${ballot()}</section>${recentStrip()}</div>`;
}
function openDialog(heading, contents, canGoBack = false) {
  modal.innerHTML = `<div class="dialog-head">${canGoBack ? `<button data-action="library" aria-label="Listeme dön">${icon("back")}</button>` : ""}<h2 id="dialog-heading">${e(heading)}</h2><button class="round" data-action="close" aria-label="Kapat">${icon("x")}</button></div>${contents}`;
  if (!modal.open) modal.showModal();
  modal.scrollTop = 0;
  modal.querySelector("[data-action=close]").focus({ preventScroll: true });
}
function matches(r) {
  if (!r) return "";
  if (r.match !== undefined)
    return `<div class="matches"><h3>Neden bu film?</h3>
  <p>Beş seçimin içinde bu filme içerik açısından en yakın olanı <strong>${e(F[r.match].title)}</strong>. Karşılaştırmada yeni filmler için tahmin edilen içerik etiketlerini kullandık.</p></div>`;
  const reason =
    r.lambda === undefined ? "<p>Geniş katalogdaki film benzerliklerini kullandık.</p>" : modelReason(r);
  if (!r.contribution.length) return `<div class="matches"><h3>Neden bu film?</h3>${reason}</div>`;
  const raw = r.contribution.map(([, value]) => value * 100);
  const percents = raw.map(Math.floor);
  const remainder = 100 - percents.reduce((s, x) => s + x, 0);
  raw
    .map((v, j) => [j, v - percents[j]])
    .sort((a, b) => b[1] - a[1])
    .slice(0, remainder)
    .forEach(([j]) => percents[j]++);
  return `<div class="matches"><h3>Neden bu film?</h3>${reason}<p>${r.extra ? e(r.extra.map((i) => F[i].title).join(" ve ")) + " seçimine de yer açmak için bu filmi öne aldık.</p><p>" : ""}Hangi seçimin ne kadar katkısı var?</p>${r.contribution.map(([id, value], j) => `<div class="pair"><span>${e(F[id].title)}</span><b>%${percents[j]}</b></div><div class="meter"><i style="width:${value * 100}%"></i></div>`).join("")}<p>${r.fallback ? "Aday sayısı az olduğu için seçtiğin filmlerin doğrudan komşularına baktık. " : ""}Yüzdeler yalnızca benzerlik puanındaki (KNN) payları gösterir.</p></div>`;
}
function detail(i, library = false) {
  activeId = i;
  fromLibrary = library;
  const f = F[i],
    r = mode === "results" && (results.find((x) => x.i === i) ?? recentFilms.find((x) => x.i === i));
  const seenLabel = seen.includes(i) ? "İzledim işaretini kaldır" : "İzledim";
  const pickLabel = choices.includes(i)
    ? "Seçimden çıkar"
    : choices.length === 5
      ? "Seçimi değiştir"
      : "Seçimlerime ekle";
  openDialog(
    f.title,
    `${f.still ? `<img class="detail-still" alt="" src="${endpoint}w780${e(f.still)}">` : ""}
 <div class="pad detail">${f.original ? `<h3>${e(f.original)}</h3>` : ""}${meta(f)}<p>${e(f.plot)}</p>
 ${f.directors ? `<p style="margin-top:12px"><strong>Yönetmen</strong> &nbsp;${e(f.directors)}</p>` : ""}
 ${matches(r)}
 <div class="actions">
 ${r || seen.includes(i) ? action("seen", icon("tick") + seenLabel, i, "cta") : action("pick", icon(choices.includes(i) ? "x" : "add") + pickLabel, i, "cta")}
 ${saveButton(i)}</div></div>`,
    library,
  );
}
function rows(list, verb, label, remove = false) {
  return list
    .map(
      (i) => `<div class="line"><button data-action="${verb}" data-id="${i}">
 <span class="thumb">${cover(i, "w342")}</span><div>${e(F[i].title)}<p>${F[i].year || ""}</p></div></button>
 <button class="round" data-action="${remove || verb}" data-id="${i}" aria-label="${e(F[i].title)} ${label}" title="${label}">${icon(remove ? "x" : "refresh")}</button></div>`,
    )
    .join("");
}
let libSeen = false,
  replacement = null;
function library() {
  activeId = null;
  const list = libSeen ? seen : saved;
  openDialog(
    libSeen ? "İzlediklerim" : "Listem",
    `<div class="pad">
 <div class="line" style="margin-bottom:22px"><button data-action="savedTab" class="${!libSeen ? "marked" : ""}">Kaydettiklerim (${saved.length})</button>
 <button data-action="seenTab" class="${libSeen ? "marked" : ""}">İzlediklerim (${seen.length})</button></div>
 ${list.length ? rows(list, "fromList", "Kaldır", libSeen ? "unsee" : "unsave") : `<div class="empty"><b>${libSeen ? "Henüz film işaretlemedin." : "Listen şimdilik boş."}</b>${libSeen ? "İzledim dediğin öneriler burada görünür." : "Film adına dokunup “Listeme ekle”yi seçebilirsin."}</div>`}
 <small>Bu liste yalnızca bu cihazdaki tarayıcıda tutulur.</small></div>`,
  );
}
function replaceOne(i) {
  replacement = i;
  openDialog(
    "Hangi film çıksın?",
    `<div class="pad"><p style="margin-bottom:20px"><b>${e(F[i].title)}</b> için değiştirmek istediğin filme dokun.</p>${rows(choices, "swap", "Değiştir")}</div>`,
  );
}
function toggleSaved(i) {
  saved = saved.includes(i) ? saved.filter((n) => n !== i) : [i, ...saved];
  persist();
  if (mode === "results") showResults(false);
  if (modal.open && activeId === i) detail(i, fromLibrary);
  else if (modal.open) library();
  else flash(saved.includes(i) ? "Listene eklendi." : "Listenden çıkarıldı.");
}
function toggleSeen(i, fromList = false) {
  const was = seen.includes(i);
  seen = was ? seen.filter((n) => n !== i) : [i, ...seen];
  persist();
  if (fromList) library();
  else if (modal.open) modal.close();
  if (mode === "results") showResults(false);
  if (!fromList)
    flash(was ? "Film önerilere geri dönebilir." : "İzlediklerine eklendi.", () => {
      toggleSeen(i);
      $("toast").hidden = true;
    });
}
function explain() {
  openDialog(
    "Nasıl çalışır?",
    `<div class="pad">
 <h3>1. Sevdiğin beş filmi seç</h3><p>Bir afişe dokunarak filmi ekleyebilir, adına dokunarak konusunu okuyabilirsin. Seçim sırası sonucu değiştirmez.</p>
 <h3>2. Adayları bulalım</h3><p>Hibrit KNN ile en fazla 50 film buluyoruz. SASRec beş seçimin 120 olası sırasını değerlendirip listeye 20 farklı aday daha ekliyor. Seçtiklerini ve izledim dediklerini eliyoruz.</p>
 <h3>3. İlk 10’u keşfet</h3><p>LambdaRank, özet benzerliği (MiniLM), içerik etiketleri, izleyici tercihleri (LightGCN) ve SASRec puanları dahil 34 özelliği değerlendiriyor. İlk sekizi koruyoruz. Son iki sırada henüz temsil edilmemiş seçimlerine öncelik veriyoruz.</p>
 <p>Seçimlerin arasında eğitim kataloğunun dışından bir film varsa veya on KNN adayı kalmazsa geniş katalogdaki dengeli KNN yöntemini kullanıyoruz. Son yıllardan keşifler bölümünde tahmini içerik etiketlerini ayrıca karşılaştırıyoruz.</p>
 <small>${F.length.toLocaleString("tr-TR")} film · MovieLens 25M ve Tag Genome · TMDB<br>Hesaplama bu cihazda yapılır. Afiş ve sahne görselleri internet üzerinden TMDB’den yüklenir. Bu ürün TMDB tarafından onaylanmamıştır.<br><br>${embedded ? "Sunumda seçimlerin ve listen yalnızca bu sayfa açıkken kalır." : "Seçimlerini ve listeni bu tarayıcıda saklıyoruz."} İsteğe bağlı yanıtları Yanıtlarım bölümünden yönetebilirsin. İlk 12 çizim ve açılış görseli bu proje için yapay zekâyla üretildi.</small></div>`,
  );
}
function dismiss() {
  if (modal.open) modal.close();
}
modal.addEventListener("click", (ev) => {
  const r = modal.getBoundingClientRect();
  if (
    ev.target === modal &&
    (ev.clientX < r.left || ev.clientX > r.right || ev.clientY < r.top || ev.clientY > r.bottom)
  )
    dismiss();
});
document.addEventListener("click", (ev) => {
  const button = ev.target.closest("button[data-action]");
  if (!button || !ready) return;
  const i = Number(button.dataset.id),
    actionName = button.dataset.action;
  if (actionName !== "undo") $("toast").hidden = true;
  switch (actionName) {
    case "vote":
      recordVote(i);
      break;
    case "votes":
      votePanel();
      break;
    case "exportVotes":
      downloadVotes();
      break;
    case "clearVotes":
      clearVotes();
      break;
    case "close":
      dismiss();
      break;
    case "home":
      dismiss();
      home();
      break;
    case "how":
      explain();
      break;
    case "library":
      libSeen = false;
      library();
      break;
    case "seenTab":
      libSeen = true;
      library();
      break;
    case "savedTab":
      libSeen = false;
      library();
      break;
    case "fromList":
      detail(i, true);
      break;
    case "save":
    case "unsave":
      toggleSaved(i);
      break;
    case "seen":
      toggleSeen(i);
      break;
    case "unsee":
      toggleSeen(i, true);
      break;
    case "prev":
    case "next":
      scene = (scene + (actionName === "prev" ? -1 : 1) + scenes.length) % scenes.length;
      setScene(scenes[scene]);
      break;
    case "scene":
      detail(scenes[scene]);
      break;
    case "clear":
      query.value = "";
      limit = 42;
      renderGrid();
      query.focus();
      break;
    case "pick":
      pick(i);
      break;
    case "swap":
      choices = choices.map((id) => (id === i ? replacement : id));
      dismiss();
      query.value = "";
      persist();
      home();
      break;
    case "reset": {
      const old = choices;
      choices = [];
      persist();
      showChoices();
      flash("Seçimler temizlendi.", () => {
        choices = old;
        persist();
        showChoices();
      });
      break;
    }
    case "undo":
      if (undo) undo();
      $("toast").hidden = true;
      break;
    case "allgenres":
      openDialog(
        "Tüm türler",
        '<div class="pad genrelist">' +
          tabs.map((t, k) => action("genre", e(t), k, tab === k ? "marked" : "")).join("") +
          "</div>",
      );
      break;
    case "genre":
      dismiss();
      tab = i;
      shuffled = null;
      limit = 42;
      renderGrid();
      $("genres").children[i].scrollIntoView({ block: "nearest", inline: "center" });
      break;
    case "shuffle":
      mix();
      break;
    case "more": {
      const current = limit;
      limit += 42;
      $("movies").insertAdjacentHTML(
        "beforeend",
        pool
          .slice(current, limit)
          .map((id) => card(id))
          .join(""),
      );
      button.hidden = limit >= pool.length;
      break;
    }
    case "detail":
      detail(i);
      break;
    case "results":
      showResults();
      $("results").focus({ preventScroll: true });
      break;
  }
});
query.addEventListener("input", () => {
  if (ready) {
    limit = 42;
    renderGrid();
  }
});
document.addEventListener("keydown", (ev) => {
  if (modal.open || !ready || mode !== "pick") return;
  if (ev.key === "/" && !ev.ctrlKey && !ev.metaKey && document.activeElement !== query) {
    ev.preventDefault();
    query.focus();
  } else if (ev.key === "Escape" && query.value) {
    query.value = "";
    renderGrid();
    query.blur();
  }
});
async function unpack(str) {
  let raw;
  if (Uint8Array.fromBase64) raw = Uint8Array.fromBase64(str);
  else {
    const chars = atob(str);
    raw = new Uint8Array(chars.length);
    for (let i = 0; i < chars.length; i++) raw[i] = chars.charCodeAt(i);
  }
  return new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
}
async function init() {
  const source = $("payload").textContent
    ? $("payload")
    : window.parent.document.getElementById("catalogData");
  const payload = JSON.parse(source.textContent);
  source.remove();

  const [catalog, offsets, movies, values, ...model] = await Promise.all(payload.map(unpack));
  payload.length = 0;
  ranker = loadRanker(model);
  model.length = 0;
  offset = new Uint32Array(offsets);
  ids = new Uint16Array(movies);
  similarity = new Float32Array(values);
  F = JSON.parse(new TextDecoder().decode(catalog)).map(
    ([title, original, year, types, poster, still, runtime, crew, plot, n, votes, alias], i) => {
      const keys = [title, original, alias].filter(Boolean).map(norm);
      return {
        i,
        title,
        original,
        year,
        poster,
        still,
        runtime,
        plot,
        keys,
        directors: crew.join(", "),
        genres: types.map((g) => genres[g]).filter(Boolean),
        all: [...keys, norm(crew.join(" ")), year].join(" "),
        pop: n + votes * 1.1,
      };
    },
  );
  if (ranker.recent.values.length !== (F.length - ranker.meta.length) * ranker.recent.width)
    throw Error("Yeni film boyutu");

  order = [
    ...new Set([
      ...featured,
      ...F.slice()
        .sort((a, b) => b.pop - a.pop)
        .map((f) => f.i),
    ]),
  ];
  $("genres").innerHTML = tabs.map((t, n) => action("genre", t, n)).join("");
  if (!embedded) restore();
  ready = true;
  home();
  if (embedded) {
    $("example").onclick = () => {
      choices = featured.slice(1, 6);
      tab = 0;
      query.value = "";
      limit = 42;
      persist();
      home();
      flash("Sunumdaki beş film seçildi.");
    };
    window.addEventListener("message", (ev) => {
      if (ev.source !== window.parent || ev.data !== "perde:reset") return;
      dismiss();
      choices = [];
      seen = [];
      saved = [];
      shuffled = null;
      undo = null;
      tab = 0;
      limit = 42;
      scene = 0;
      query.value = "";
      $("toast").hidden = true;
      updateNav();
      home();
      window.parent.postMessage("perde:ready", "*");
    });
    window.parent.postMessage("perde:ready", "*");
  }
}
init().catch((err) => {
  $("movies").innerHTML =
    '<div class="empty">Katalog açılamadı. Dosyayı güncel Chrome veya Safari ile açmayı dene.</div>';
  if (embedded) window.parent.postMessage("perde:error", "*");
  console.error(err);
});
