const STORAGE_KEY = "filmrec_state_v1";
const TMDB_W500 = "https://image.tmdb.org/t/p/w500";
const TMDB_BACKDROP = "https://image.tmdb.org/t/p/w1280";
const FALLBACK_POSTER =
  "data:image/svg+xml;utf8," +
  encodeURIComponent(
    `<svg xmlns='http://www.w3.org/2000/svg' width='300' height='450'><rect width='100%' height='100%' fill='#181d2c'/><text x='50%' y='50%' dominant-baseline='middle' text-anchor='middle' fill='#64748b' font-family='sans-serif' font-size='18'>Afiş Yok</text></svg>`
  );

const state = {
  view: "login",
  page: "home",
  profileName: "Misafir",
  ratings: {},          // { [filmId]: 5 | 1.5 }
  demoProfiles: [],
  movieCache: {},       // { [filmId]: infoObj }
  becauseMap: {},       // { [filmId]: because[] }
  activeGenre: "Animation",
  onboardingPicks: new Set(),
  pitchIndex: 0,
  showNotes: false,
  previousViewBeforePitch: "login",
};

const $ = (id) => document.getElementById(id);

function posterUrl(path) {
  if (!path) return FALLBACK_POSTER;
  return path.startsWith("http") ? path : TMDB_W500 + path;
}

function backdropUrl(path) {
  if (!path) return "";
  return path.startsWith("http") ? path : TMDB_BACKDROP + path;
}

function movieId(m) {
  return String(m.item ?? m.id);
}

function parseList(val) {
  if (!val) return [];
  if (Array.isArray(val)) return val.filter(Boolean);
  if (typeof val === "string") {
    return val.split(/[|,]/).map((s) => s.trim()).filter(Boolean);
  }
  return [];
}

function fmtNum(n) {
  return Number(n || 0).toLocaleString("tr-TR");
}

function escapeHtml(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function cacheMovie(m) {
  if (!m) return;
  const id = movieId(m);
  state.movieCache[id] = { ...(state.movieCache[id] || {}), ...m };
}

function saveState() {
  localStorage.setItem(
    STORAGE_KEY,
    JSON.stringify({
      profileName: state.profileName,
      ratings: state.ratings,
    })
  );
}

function loadState() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return false;
    const parsed = JSON.parse(raw);
    if (parsed && typeof parsed.ratings === "object") {
      state.profileName = parsed.profileName || "Misafir";
      state.ratings = parsed.ratings || {};
      return Object.keys(state.ratings).length > 0;
    }
  } catch (_) {}
  return false;
}

let toastTimer;
function showToast(msg) {
  const el = $("toast");
  el.textContent = msg;
  el.classList.remove("hidden");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.add("hidden"), 3200);
}

async function apiGet(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

async function apiPost(url, body) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

/* ==================== GÖRÜNÜM YÖNETİMİ ==================== */
function setView(viewName) {
  state.view = viewName;
  ["view-login", "view-pitch", "view-onboarding", "app-shell"].forEach((id) =>
    $(id).classList.add("hidden")
  );
  if (viewName === "login") $("view-login").classList.remove("hidden");
  if (viewName === "pitch") {
    $("view-pitch").classList.remove("hidden");
    renderSlide();
  }
  if (viewName === "onboarding") {
    $("view-onboarding").classList.remove("hidden");
    loadOnboardingMovies();
  }
  if (viewName === "app") {
    $("app-shell").classList.remove("hidden");
    setPage(state.page || "home");
  }
}

function setPage(pageName) {
  state.page = pageName;
  ["home", "profile", "how"].forEach((p) => {
    $(`page-${p}`).classList.toggle("hidden", p !== pageName);
  });
  document.querySelectorAll(".nav-link").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.page === pageName);
  });
  updateNavbarBadges();
  if (pageName === "home") refreshHomeShelves();
  if (pageName === "profile") renderProfilePage();
  if (pageName === "how") ensureHowConstellation();
}

function updateNavbarBadges() {
  const count = Object.keys(state.ratings).length;
  $("nav-rating-count").textContent = count;
  $("active-profile-chip").textContent = state.profileName;
}

/* ==================== GİRİŞ SAYFASI ==================== */
async function initLogin() {
  try {
    const [posters, profiles] = await Promise.all([
      apiGet("/api/kolaj"),
      apiGet("/api/profiller"),
    ]);
    state.demoProfiles = profiles;
    profiles.forEach((p) => p.filmler.forEach(cacheMovie));

    $("collage-grid").innerHTML = posters
      .map((p) => `<img src="${posterUrl(p)}" alt="" loading="lazy" />`)
      .join("");

    $("demo-profiles-list").innerHTML = profiles
      .map(
        (p, idx) => `
      <button class="demo-card" data-profile-id="${p.id}">
        <div class="demo-card-top">
          <h4>${escapeHtml(p.ad)}</h4>
          ${idx === 0 ? `<span class="recommended-tag">Önerilen açılış</span>` : ""}
        </div>
        <div class="demo-card-sub">${escapeHtml(p.aciklama)}</div>
        <div class="mini-posters">
          ${p.filmler
            .slice(0, 4)
            .map((f) => `<img src="${posterUrl(f.poster_path)}" alt="${escapeHtml(f.title)}" />`)
            .join("")}
          <span class="mini-titles">${p.filmler.map((f) => escapeHtml(f.title)).join(", ")}</span>
        </div>
      </button>
    `
      )
      .join("");

    document.querySelectorAll(".demo-card").forEach((card) => {
      card.addEventListener("click", () => enterDemoProfile(card.dataset.profileId));
    });
  } catch (err) {
    $("demo-profiles-list").innerHTML = `<div class="muted">Profiller yüklenemedi: ${err.message}</div>`;
  }
}

function enterDemoProfile(profileId) {
  const prof = state.demoProfiles.find((p) => p.id === profileId);
  if (!prof) return;
  state.profileName = prof.ad;
  state.ratings = { ...prof.puanlar };
  saveState();
  state.page = "home";
  setView("app");
  showToast(`"${prof.ad}" profiliyle giriş yapıldı.`);
}

/* ==================== İLK KURULUM (5 FİLM SEÇ) ==================== */
let onboardingCache = [];

async function loadOnboardingMovies(query = "") {
  const grid = $("onboarding-grid");
  grid.innerHTML = `<div class="muted">Filmler yükleniyor...</div>`;
  const list = query.trim()
    ? await apiGet(`/api/ara?q=${encodeURIComponent(query.trim())}&n=24`)
    : (onboardingCache.length ? onboardingCache : (onboardingCache = await apiGet("/api/populer?n=40")));
  list.forEach(cacheMovie);
  renderOnboardingGrid(list);
}

function renderOnboardingGrid(list) {
  const grid = $("onboarding-grid");
  grid.innerHTML = list
    .map((m) => {
      const id = movieId(m);
      const selected = state.onboardingPicks.has(id);
      return `
      <div class="pick-card ${selected ? "selected" : ""}" data-id="${id}">
        ${selected ? `<div class="pick-check">✓</div>` : ""}
        <img src="${posterUrl(m.poster_path)}" alt="${escapeHtml(m.title)}" loading="lazy" />
        <div class="pick-card-info">
          <strong>${escapeHtml(m.title)}</strong>
          <div class="muted small">${m.year || ""}</div>
        </div>
      </div>`;
    })
    .join("");

  grid.querySelectorAll(".pick-card").forEach((el) => {
    el.addEventListener("click", () => {
      const id = el.dataset.id;
      if (state.onboardingPicks.has(id)) state.onboardingPicks.delete(id);
      else state.onboardingPicks.add(id);
      updateOnboardingCounter();
      renderOnboardingGrid(list);
    });
  });
  updateOnboardingCounter();
}

function updateOnboardingCounter() {
  const n = state.onboardingPicks.size;
  const badge = $("onboarding-count");
  badge.textContent = `${n} / 5 seçildi`;
  badge.classList.toggle("ready", n >= 5);
}

/* ==================== ANA SAYFA RAFLARI ==================== */
function reasonLine(m) {
  const b = Array.isArray(m.because) && m.because.length ? m.because[0] : null;
  if (!b) return "";
  if (b.kind === "davranis" || b.n_common > 0) {
    return `Çünkü <em>${escapeHtml(b.title)}</em> · ${fmtNum(b.n_common)} ortak izleyici`;
  }
  const tags = parseList(b.shared_tags).slice(0, 2);
  if (tags.length) {
    return `Çünkü <em>${escapeHtml(b.title)}</em> · ortak: ${escapeHtml(tags.join(", "))}`;
  }
  return `Çünkü <em>${escapeHtml(b.title)}</em> · içerik benzerliği`;
}

function movieCardHtml(m, opts = {}) {
  const id = movieId(m);
  const genres = parseList(m.genres).slice(0, 2).join(" · ");
  const myRating = state.ratings[id];
  const reason = reasonLine(m);
  const isNew = Boolean(m.is_new || opts.forceNew);
  const kindBadge = opts.showKind
    ? m.kind === "icerik" || m.n_common === 0
      ? `<span class="kind-badge icerik">içerik</span>`
      : `<span class="kind-badge davranis">davranış</span>`
    : "";

  return `
    <article class="movie-card" data-id="${id}">
      <div class="poster-wrap" data-open="${id}">
        <img src="${posterUrl(m.poster_path)}" alt="${escapeHtml(m.title)}" loading="lazy" />
        ${isNew ? `<span class="badge-new poster-badge">YENİ</span>` : ""}
        ${kindBadge}
      </div>
      <div class="card-body">
        <div class="card-title" data-open="${id}">${escapeHtml(m.title)}</div>
        <div class="card-meta">${m.year || ""}${genres ? " · " + escapeHtml(genres) : ""}</div>
        ${reason ? `<div class="card-reason">${reason}</div>` : ""}
        <div class="card-actions">
          <button class="btn-like ${myRating === 5 ? "active" : ""}" data-rate="${id}" data-score="5" title="Beğendim (5 puan)">👍 Beğen</button>
          <button class="btn-dislike ${myRating === 1.5 ? "active" : ""}" data-rate="${id}" data-score="1.5" title="Beğenmedim (1,5 puan)">👎 Beğenme</button>
        </div>
      </div>
    </article>
  `;
}

function bindCardEvents(container) {
  container.querySelectorAll("[data-open]").forEach((el) => {
    el.addEventListener("click", () => openMovieDetail(el.dataset.open));
  });
  container.querySelectorAll("[data-rate]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      toggleRating(btn.dataset.rate, Number(btn.dataset.score));
    });
  });
}

async function refreshHomeShelves() {
  updateNavbarBadges();
  const hasRatings = Object.keys(state.ratings).length > 0;
  $("shelf-personal-wrap").classList.toggle("hidden", !hasRatings);
  $("shelf-new-wrap").classList.toggle("hidden", !hasRatings);
  $("shelf-genre-wrap").classList.toggle("hidden", !hasRatings);

  $("home-greeting").textContent = hasRatings
    ? `${state.profileName} için seçtiklerimiz`
    : "Keşfet · Popüler Filmler";

  const t0 = performance.now();
  const tasks = [apiGet("/api/populer?n=20")];
  if (hasRatings) {
    tasks.push(apiPost("/api/oneri", { puanlar: state.ratings, n: 20 }));
    tasks.push(apiPost("/api/yeni", { puanlar: state.ratings, n: 20 }));
    tasks.push(apiPost("/api/oneri", { puanlar: state.ratings, n: 15, genres: [state.activeGenre] }));
  }

  const [pop, personal, fresh, byGenre] = await Promise.all(tasks);
  const elapsed = Math.max(1, Math.round(performance.now() - t0));

  pop.forEach(cacheMovie);
  $("shelf-popular").innerHTML = pop.map((m) => movieCardHtml(m)).join("");
  bindCardEvents($("shelf-popular"));

  if (hasRatings) {
    state.becauseMap = {};
    [...personal, ...fresh, ...byGenre].forEach((m) => {
      cacheMovie(m);
      if (m.because) state.becauseMap[movieId(m)] = m.because;
    });

    $("shelf-personal").innerHTML = personal.map((m) => movieCardHtml(m)).join("");
    bindCardEvents($("shelf-personal"));

    $("shelf-new").innerHTML = fresh.map((m) => movieCardHtml(m, { forceNew: true })).join("");
    bindCardEvents($("shelf-new"));

    $("shelf-genre").innerHTML = byGenre.length
      ? byGenre.map((m) => movieCardHtml(m)).join("")
      : `<div class="muted small">Bu türde öneri bulunamadı.</div>`;
    bindCardEvents($("shelf-genre"));

    const badge = $("compute-badge");
    badge.textContent = `⚡ Yeniden hesaplama: ${elapsed} ms`;
    badge.classList.remove("hidden");
  } else {
    $("compute-badge").classList.add("hidden");
  }
}

async function toggleRating(id, score) {
  const prev = state.ratings[id];
  const title = state.movieCache[id]?.title || "Film";
  if (prev === score) {
    delete state.ratings[id];
    showToast(`"${title}" puanı kaldırıldı.`);
  } else {
    state.ratings[id] = score;
    showToast(
      score === 5
        ? `"${title}" beğenildi (5★) · Öneriler güncelleniyor`
        : `"${title}" beğenilmedi (1,5★) · Öneriler güncelleniyor`
    );
  }
  saveState();
  updateNavbarBadges();
  if (state.page === "home") await refreshHomeShelves();
  if (state.page === "profile") renderProfilePage();
}

/* ==================== FİLM DETAY MODALI ==================== */
async function openMovieDetail(id) {
  const modal = $("movie-modal");
  const body = $("modal-body");
  modal.classList.remove("hidden");
  body.innerHTML = `<div style="padding:40px" class="muted">Film bilgileri yükleniyor...</div>`;

  try {
    const [m, similar] = await Promise.all([
      apiGet(`/api/film/${id}`),
      apiGet(`/api/benzer/${id}?n=12`),
    ]);
    cacheMovie(m);
    similar.forEach(cacheMovie);

    const fid = movieId(m);
    const myRating = state.ratings[fid];
    const genres = parseList(m.genres);
    const tags = parseList(m.tags).slice(0, 12);
    const directors = parseList(m.directors);
    const cast = parseList(m.cast).slice(0, 5);
    const providers = parseList(m.providers_tr).map((p) => (typeof p === "object" ? p.provider_name || p.name : p)).filter(Boolean);
    const because = state.becauseMap[fid] || [];
    const bg = backdropUrl(m.backdrop_path);

    body.innerHTML = `
      <div class="detail-hero" style="${bg ? `background-image:url('${bg}')` : ""}">
        <img class="detail-poster" src="${posterUrl(m.poster_path)}" alt="${escapeHtml(m.title)}" />
        <div class="detail-head">
          ${m.is_new ? `<span class="badge-new">YENİ 2020–2026</span>` : ""}
          <h2>${escapeHtml(m.title)}</h2>
          ${m.title_en && m.title_en !== m.title ? `<div class="muted">${escapeHtml(m.title_en)}</div>` : ""}
          <div class="muted small" style="margin-top:6px">
            ${[
              m.year,
              m.runtime ? `${m.runtime} dk` : null,
              genres.join(", "),
              m.vote_average ? `TMDB ★ ${Number(m.vote_average).toFixed(1)}` : null,
            ].filter(Boolean).join(" · ")}
          </div>
          <div class="detail-actions">
            <button id="modal-like" class="btn btn-like ${myRating === 5 ? "active" : ""}">👍 Beğendim (5★)</button>
            <button id="modal-dislike" class="btn btn-dislike ${myRating === 1.5 ? "active" : ""}">👎 Beğenmedim (1,5★)</button>
          </div>
        </div>
      </div>

      <div class="detail-body">
        ${
          m.is_new
            ? `<div class="new-note">ℹ️ Bu film MovieLens'te yok; benzerliği TMDB açıklamasından tahmin edilen etiketlerle hesaplandı.</div>`
            : ""
        }

        ${
          because.length
            ? `<div class="why-box">
                <h3 style="margin:0 0 6px">Neden önerildi?</h3>
                ${because
                  .map((b) => {
                    const pct = Math.min(100, Math.round((b.share || 0) * 100));
                    const isBeh = b.kind === "davranis" || b.n_common > 0;
                    const shared = parseList(b.shared_tags).slice(0, 4).join(", ");
                    const desc = isBeh
                      ? `Bu filmi izleyen <strong>${fmtNum(b.n_common)} kişi</strong> <em>${escapeHtml(b.title)}</em> filmini de puanlamış.`
                      : `<em>${escapeHtml(b.title)}</em> ile içerik benzerliği${shared ? ` · Ortak etiketler: <strong>${escapeHtml(shared)}</strong>` : ""}.`;
                    return `
                    <div class="why-row">
                      <div style="display:flex;justify-content:space-between;gap:10px;font-size:0.9rem">
                        <span>${desc}</span>
                        <strong>%${pct}</strong>
                      </div>
                      <div class="why-bar-bg"><div class="why-bar-fill" style="width:${pct}%"></div></div>
                    </div>`;
                  })
                  .join("")}
              </div>`
            : ""
        }

        <div>
          <h3 style="margin:0 0 6px">Özet</h3>
          <p style="margin:0;color:#cbd5e1">${escapeHtml(m.overview || "Özet bilgisi bulunmuyor.")}</p>
        </div>

        <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px">
          ${directors.length ? `<div><span class="muted small">Yönetmen</span><div>${escapeHtml(directors.join(", "))}</div></div>` : ""}
          ${cast.length ? `<div><span class="muted small">Oyuncular</span><div>${escapeHtml(cast.join(", "))}</div></div>` : ""}
        </div>

        ${
          providers.length
            ? `<div>
                <h3 style="margin:0 0 8px">Türkiye'de nerede izlenir?</h3>
                <div class="tag-list">${providers.map((p) => `<span class="tag-chip">${escapeHtml(p)}</span>`).join("")}</div>
              </div>`
            : ""
        }

        ${
          tags.length
            ? `<div>
                <h3 style="margin:0 0 8px">Genome içerik etiketleri</h3>
                <div class="tag-list">${tags.map((t) => `<span class="tag-chip">#${escapeHtml(t)}</span>`).join("")}</div>
              </div>`
            : ""
        }

        ${
          m.trailer_key
            ? `<div>
                <h3 style="margin:0 0 8px">Fragman</h3>
                <div class="trailer-wrap">
                  <iframe src="https://www.youtube.com/embed/${encodeURIComponent(m.trailer_key)}" allowfullscreen loading="lazy"></iframe>
                </div>
              </div>`
            : ""
        }

        <div>
          <h3 style="margin:0 0 10px">Benzer filmler</h3>
          <div id="modal-similar" class="shelf-row">
            ${similar.map((s) => movieCardHtml(s, { showKind: true })).join("")}
          </div>
        </div>
      </div>
    `;

    $("modal-like").addEventListener("click", async () => {
      await toggleRating(fid, 5);
      openMovieDetail(fid);
    });
    $("modal-dislike").addEventListener("click", async () => {
      await toggleRating(fid, 1.5);
      openMovieDetail(fid);
    });
    bindCardEvents($("modal-similar"));
  } catch (err) {
    body.innerHTML = `<div style="padding:36px">Film yüklenemedi: ${escapeHtml(err.message)}</div>`;
  }
}

function closeModal() {
  $("movie-modal").classList.add("hidden");
  $("modal-body").innerHTML = "";
}

/* ==================== PROFİLİM ==================== */
async function renderProfilePage() {
  const entries = Object.entries(state.ratings);
  const missing = entries.map(([id]) => id).filter((id) => !state.movieCache[id]);
  if (missing.length) {
    await Promise.all(
      missing.map((id) => apiGet(`/api/film/${id}`).then(cacheMovie).catch(() => null))
    );
  }

  const liked = entries.filter(([, s]) => s >= 4);
  const disliked = entries.filter(([, s]) => s < 4);

  const renderList = (arr, emptyText) =>
    arr.length
      ? arr
          .map(([id]) => {
            const m = state.movieCache[id] || { title: `Film #${id}`, year: "" };
            return `
            <div class="rated-row">
              <img src="${posterUrl(m.poster_path)}" alt="" data-open="${id}" />
              <div class="rated-row-info" data-open="${id}">
                <strong>${escapeHtml(m.title)}</strong>
                <div class="muted small">${m.year || ""}</div>
              </div>
              <button class="btn btn-ghost small" data-remove="${id}">Kaldır</button>
            </div>`;
          })
          .join("")
      : `<div class="muted small">${emptyText}</div>`;

  $("profile-liked").innerHTML = renderList(liked, "Henüz beğenilen film yok.");
  $("profile-disliked").innerHTML = renderList(disliked, "Henüz beğenilmeyen film yok.");

  document.querySelectorAll("#page-profile [data-open]").forEach((el) => {
    el.addEventListener("click", () => openMovieDetail(el.dataset.open));
  });
  document.querySelectorAll("#page-profile [data-remove]").forEach((btn) => {
    btn.addEventListener("click", () => {
      delete state.ratings[btn.dataset.remove];
      saveState();
      updateNavbarBadges();
      renderProfilePage();
      showToast("Film profilinizden kaldırıldı.");
    });
  });
}

/* ==================== SUNUM MODU (12 SLAYT) ==================== */
const SLIDES = [
  {
    kicker: "01 · Kapak",
    title: "Ne izlesem?",
    html: `
      <p style="font-size:1.35rem;color:#cbd5e1;margin:0 0 22px">KNN ile Açıklanabilir Film Öneri Sistemi</p>
      <div class="tag-list">
        <span class="tag-chip">EBLG463</span>
        <span class="tag-chip">Grup 9</span>
        <span class="tag-chip">25 Milyon Gerçek Puan</span>
        <span class="tag-chip">14.529 Film (2026'ya güncel)</span>
      </div>`,
    note: "Merhaba, biz 9. grubuz. Projemiz: K-en yakın komşu ve benzerlik analiziyle çalışan bir film öneri sistemi. 25 milyon gerçek puandan öğreniyor ve 2026'ya kadarki filmleri kapsıyor.",
  },
  {
    kicker: "02 · Problem",
    title: "14.529 film. Hangisi senin için?",
    html: `
      <ul class="slide-list">
        <li>Katalog büyüdükçe izleyici karar yorgunluğu yaşıyor.</li>
        <li>Amaç: kullanıcının beğendiği birkaç filmden yola çıkıp ona en uygun <strong>ilk 10 filmi</strong> sıralamak.</li>
        <li>Aynı anda <strong>"Neden bu filmi önerdin?"</strong> sorusunu şeffaf biçimde cevaplamak.</li>
      </ul>`,
    note: "Katalog büyüdükçe seçmek zorlaşıyor. Amacımız, kullanıcının beğendiği birkaç filmden yola çıkıp ona en uygun 10 filmi sıralamak ve nedenini açıklayabilmek.",
  },
  {
    kicker: "03 · Veri",
    title: "Üç kaynağı tek katalogda birleştirdik",
    html: `
      <div class="slide-two-col">
        <ul class="slide-list">
          <li><strong>MovieLens 25M:</strong> 25.000.095 puan, 162.541 kullanıcı (1995–2019)</li>
          <li><strong>Tag Genome:</strong> her film için 1.128 içerik etiketi</li>
          <li><strong>TMDB:</strong> Türkçe başlık/özet, afiş, fragman</li>
          <li><strong>+1.357 yeni film:</strong> 2020–2026 (500+ oy) → toplam <strong>14.529 film</strong></li>
        </ul>
        <img class="slide-img" src="/reports/explore/uzun_kuyruk.png" alt="Uzun kuyruk dağılımı" onerror="this.style.display='none'" />
      </div>`,
    note: "Ana verimiz MovieLens 25M. Tag Genome her filmi 1.128 etiketle tanımlıyor. Veri 2019'da bittiği için TMDB'den Türkçe bilgileri ve 2020–2026 arası 1.357 yeni filmi ekledik.",
  },
  {
    kicker: "04 · Veri Hazırlama",
    title: "Filmlerin %78'i gitti, puanların yalnızca %1,4'ü",
    html: `
      <ul class="slide-list">
        <li><strong>Filtre:</strong> film ≥ 50 puan, kullanıcı ≥ 20 puan → 13.172 film, 24,6M puan (%98,6 korundu)</li>
        <li><strong>Zamana göre bölme:</strong> geçmişe bakıp geleceği tahmin et</li>
        <li><strong>Zaman sızıntısı:</strong> <strong>0 kullanıcı</strong></li>
      </ul>
      <div class="timeline-bar">
        <div style="width:72.5%;background:#2563eb">Eğitim · %72,5</div>
        <div style="width:7.7%;background:#d97706">Ayar · %7,7</div>
        <div style="width:19.8%;background:#dc2626">Test · %19,7</div>
      </div>`,
    note: "50'den az puan alan filmleri çıkardık; filmlerin çoğu gitti ama puanların neredeyse hepsi kaldı. Test için her kullanıcının en yeni puanlarını ayırdık; zaman sızıntısı sıfır.",
  },
  {
    kicker: "05 · Benzerlik",
    title: "Kara Şövalye ↔ Başlangıç: 28.269 ortak izleyici",
    html: `
      <p style="font-size:1.12rem">Her film, kullanıcı puanlarından oluşan bir vektördür. Önce her kullanıcının kendi ortalamasını çıkarıyoruz (<strong>adjusted kosinüs</strong>).</p>
      <div class="slide-formula">Kara Şövalye ↔ Başlangıç  |  28.269 ortak izleyici  →  benzerlik = 0,33
Toy Story ↔ Testere (4 kişilik örnek): ham kosinüs +0,82 → adjusted −0,89</div>`,
    note: "Kimisi her filme 4 verir, kimisi 2. Kullanıcının ortalamasını çıkararak 'kendi ortalamasına göre sevdi mi?' sorusunu karşılaştırıyoruz.",
  },
  {
    kicker: "06 · KNN ile Öneri",
    title: "50 en yakın komşuyla anlık oylama",
    html: `
      <div class="slide-formula">skor(u, i) = Σ  s_ij · (r_uj − μ_u) · exp(−yaş_uj / τ)
              j ∈ 50 en yakın komşu</div>
      <ul class="slide-list">
        <li>Ortalamanın üstünde puanladığın komşu filmi <strong>yukarı iter</strong>, beğenmediğin <strong>aşağı çeker</strong>.</li>
        <li>Zaman sönümü (<strong>τ = 365 gün</strong>) her ayarda sonucu %2,5–3,9 iyileştirdi.</li>
        <li>Hesaplama süresi: <strong>&lt;10 milisaniye</strong> (GPU gerekmez).</li>
      </ul>`,
    note: "Her filmin en benzer 50 komşusunu saklıyoruz. Eski puanların ağırlığı zamanla azalıyor çünkü zevkler değişiyor.",
  },
  {
    kicker: "07 · Hibrit Büzülme",
    title: "Kanıt çoksa davranış, kanıt azsa içerik",
    html: `
      <div class="slide-formula">w = n / (n + 100)      (n: ortak izleyici sayısı, λ = 100, γ = 0,25)
benzerlik = w · davranış + (1 − w) · γ · içerik</div>
      <div class="slider-box">
        <div style="display:flex;justify-content:space-between;margin-bottom:8px">
          <span>Ortak izleyici (n): <strong id="hybrid-n">100</strong></span>
          <span id="hybrid-split">Davranış: %50 · İçerik: %50</span>
        </div>
        <input id="hybrid-slider" type="range" min="0" max="1000" value="100" />
        <div style="display:flex;justify-content:space-between;font-size:0.78rem;color:#98a2b8;margin-top:4px">
          <span>n = 0 (Yeni film: %100 içerik)</span>
          <span>n = 1.000 (%91 davranış)</span>
        </div>
      </div>`,
    note: "Klasik yöntemde az ortak izleyicili çiftler sıfıra çekilir. Biz Tag Genome etiketlerine çekiyoruz; yeni filmlerde n=0 olduğundan benzerlik tamamen içerikten gelir.",
  },
  {
    kicker: "08 · Sonuçlar (Test, 10.000 Kullanıcı)",
    title: "Popülerliğe göre %70 daha iyi sıralama",
    html: `
      <div class="slide-two-col">
        <div>
          <table class="slide-table">
            <thead><tr><th>Model</th><th>NDCG@10</th><th>Hit@10</th><th>Kapsama</th></tr></thead>
            <tbody>
              <tr><td>Popülerlik</td><td>0,073</td><td>%31,7</td><td>%1,3</td></tr>
              <tr><td>İçerik-KNN</td><td>0,062</td><td>%30,4</td><td>%43,4</td></tr>
              <tr class="highlight"><td>Hibrit KNN (bizim)</td><td>0,124</td><td>%47,1</td><td>%18,7</td></tr>
            </tbody>
          </table>
          <p class="muted small">Bootstrap testi (%95 GA: +0,048 ile +0,055 arası) → istatistiksel olarak anlamlı. Her 2 kullanıcıdan 1'inde ilk 10'da beğeneceği film var.</p>
        </div>
        <img class="slide-img" src="/reports/evaluate/karsilastirma.png" alt="Model karşılaştırma grafiği" onerror="this.style.display='none'" />
      </div>`,
    note: "10.000 test kullanıcısında popülerliği %70 geçiyoruz. 72 ayarı yalnızca doğrulama verisinde seçtik; teste bir kez baktık.",
  },
  {
    kicker: "09 · 2026'ya Güncel",
    title: "Hiç puanı olmayan yeni filmlerde 9 kat artış",
    html: `
      <table class="slide-table">
        <thead><tr><th>Yöntem (658 saklanmış film, 3.948 kullanıcı)</th><th>Raf NDCG@10</th></tr></thead>
        <tbody>
          <tr><td>Klasik KNN / Popülerlik</td><td>0,008</td></tr>
          <tr class="highlight"><td>Hibrit KNN + TMDB metninden etiket tahmini</td><td>0,070</td></tr>
          <tr><td>Hibrit KNN + Gerçek Genome (üst sınır)</td><td>0,112</td></tr>
        </tbody>
      </table>
      <p class="muted">2020–2026 filmlerinin etiketleri TMDB konusu, anahtar kelimeleri ve ekip bilgisinden tahmin edildi (kosinüs benzerliği: 0,65).</p>`,
    note: "Klasik KNN puanı olmayan filmi tanıyamaz (0,008). TMDB metninden tahmin ettiğimiz etiketlerle 0,070'e çıkarak gerçek etiket üst sınırının üçte ikisine ulaşıyoruz.",
  },
  {
    kicker: "10 · Bir Adım Ötesi",
    title: "Sinir ağı karşılaştırması: SASRec & HSTU",
    html: `
      <table class="slide-table">
        <thead><tr><th>Model</th><th>Test NDCG@10</th><th>Hit@10</th><th>Kapsama</th></tr></thead>
        <tbody>
          <tr><td>Hibrit Item-KNN (ürün modeli)</td><td>0,124</td><td>%47,1</td><td>%17,8</td></tr>
          <tr class="highlight"><td>SASRec (Transformer, RTX 5070 Ti)</td><td>0,152 (+%23)</td><td>%55,0</td><td>%45,0</td></tr>
        </tbody>
      </table>
      <p class="muted small">Dipnot: Meta'nın 2024 modeli HSTU da benzer sonuç verdi (0,155). Ürün için açıklanabilirlik, yeni film desteği ve CPU'da &lt;10 ms hız nedeniyle KNN seçildi.</p>`,
    note: "Sinir ağı %23 daha yüksek sıralama puanı aldı ama GPU'da saatlerce eğitim gerektiriyor ve öneriyi açıklayamıyor. Ürün için KNN'yi seçtik.",
  },
  {
    kicker: "11 · Canlı Demo",
    title: "Şimdi gerçek modelle deneyelim",
    html: `
      <ul class="slide-list" style="margin-bottom:24px">
        <li><strong>1.</strong> "Animasyon sever" profiliyle giriş → <em>Sevimli Canavarlar, İnanılmaz Aile, VOL-İ</em></li>
        <li><strong>2.</strong> "Yeni çıkanlar" rafı → <em>Soul, Oyuncak Hikayesi 5, Ters Yüz 2</em></li>
        <li><strong>3.</strong> <em>Şrek</em> kartında <strong>Beğenme</strong> → liste anında yenilenir, <strong>Ters Yüz</strong> girer</li>
      </ul>
      <div style="display:flex;gap:12px;flex-wrap:wrap">
        <button id="pitch-launch-demo" class="btn btn-primary">▶ Animasyon Sever ile Canlı Demo</button>
        <button id="pitch-go-login" class="btn btn-ghost">Giriş Sayfasına Git</button>
      </div>`,
    note: "Şimdi canlı demoya geçiyoruz. Animasyon sever profiliyle açıp Şrek'i beğenmedim dediğimizde listenin 10 milisaniyenin altında nasıl değiştiğini göstereceğiz.",
  },
  {
    kicker: "12 · Kapanış",
    title: "Ne izlesem? → Ne sevdiğini söyle.",
    html: `
      <p style="font-size:1.3rem;margin:0 0 28px">Teşekkürler · Sorularınızı alalım.</p>
      <div class="muted small" style="border-top:1px solid rgba(255,255,255,0.1);padding-top:14px">
        Sınırlılıklar: çevrimdışı test · 2019'da biten MovieLens puanları · popülerlik yanlılığı.
      </div>`,
    note: "Sınırlılıklarımızın farkındayız: test geçmiş puanlarla yapıldı ve öneriler popüler filmlere yatkın. Dinlediğiniz için teşekkürler.",
  },
];

function renderSlide() {
  const s = SLIDES[state.pitchIndex];
  const total = SLIDES.length;
  $("pitch-counter").textContent = `${String(state.pitchIndex + 1).padStart(2, "0")} / ${String(total).padStart(2, "0")}`;
  $("pitch-slide").innerHTML = `
    <div class="slide-kicker">${s.kicker}</div>
    <h2 class="slide-title">${s.title}</h2>
    <div>${s.html}</div>
  `;

  const notesEl = $("pitch-notes");
  notesEl.innerHTML = `<strong>Konuşmacı notu:</strong> ${escapeHtml(s.note)}`;
  notesEl.classList.toggle("hidden", !state.showNotes);

  $("pitch-dots").innerHTML = SLIDES.map(
    (_, i) => `<button class="pitch-dot ${i === state.pitchIndex ? "active" : ""}" data-slide="${i}" aria-label="Slayt ${i + 1}"></button>`
  ).join("");
  $("pitch-dots").querySelectorAll(".pitch-dot").forEach((dot) => {
    dot.addEventListener("click", () => {
      state.pitchIndex = Number(dot.dataset.slide);
      renderSlide();
    });
  });

  // Slayt 7 etkileşimli hibrit kaydırıcı
  const slider = $("hybrid-slider");
  if (slider) {
    const updateSlider = () => {
      const n = Number(slider.value);
      const w = n / (n + 100);
      $("hybrid-n").textContent = fmtNum(n);
      $("hybrid-split").textContent = `Davranış: %${Math.round(w * 100)} · İçerik: %${Math.round((1 - w) * 100)}`;
    };
    slider.addEventListener("input", updateSlider);
    updateSlider();
  }

  // Slayt 11 canlı demo kısayolları
  const demoBtn = $("pitch-launch-demo");
  if (demoBtn) {
    demoBtn.addEventListener("click", () => enterDemoProfile("animasyon"));
  }
  const loginBtn = $("pitch-go-login");
  if (loginBtn) {
    loginBtn.addEventListener("click", () => setView("login"));
  }
}

function openPitch() {
  window.location.href = "/sunum.html";
}

/* ==================== ARAMA ==================== */
let searchTimer;
function setupSearch() {
  const input = $("global-search");
  const dd = $("search-dropdown");

  input.addEventListener("input", () => {
    clearTimeout(searchTimer);
    const q = input.value.trim();
    if (q.length < 2) {
      dd.classList.add("hidden");
      return;
    }
    searchTimer = setTimeout(async () => {
      const results = await apiGet(`/api/ara?q=${encodeURIComponent(q)}&n=10`);
      results.forEach(cacheMovie);
      if (!results.length) {
        dd.innerHTML = `<div class="search-item muted">Sonuç bulunamadı</div>`;
      } else {
        dd.innerHTML = results
          .map(
            (m) => `
          <div class="search-item" data-open="${movieId(m)}">
            <img src="${posterUrl(m.poster_path)}" alt="" />
            <div>
              <strong>${escapeHtml(m.title)}</strong>
              <div class="muted small">${m.year || ""}${m.title_en && m.title_en !== m.title ? " · " + escapeHtml(m.title_en) : ""}</div>
            </div>
          </div>`
          )
          .join("");
        dd.querySelectorAll("[data-open]").forEach((el) => {
          el.addEventListener("click", () => {
            dd.classList.add("hidden");
            input.value = "";
            openMovieDetail(el.dataset.open);
          });
        });
      }
      dd.classList.remove("hidden");
    }, 200);
  });

  document.addEventListener("click", (e) => {
    if (!e.target.closest(".search-box")) dd.classList.add("hidden");
  });
}

/* ==================== OLAY BAĞLANTILARI ==================== */
function bindGlobalEvents() {
  // Giriş sekmeleri
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      $("tab-demo").classList.toggle("hidden", btn.dataset.tab !== "demo");
      $("tab-new").classList.toggle("hidden", btn.dataset.tab !== "new");
    });
  });

  $("btn-open-pitch").addEventListener("click", openPitch);
  $("btn-nav-pitch").addEventListener("click", openPitch);
  $("btn-exit-pitch").addEventListener("click", () => setView(state.previousViewBeforePitch || "login"));
  $("btn-toggle-notes").addEventListener("click", () => {
    state.showNotes = !state.showNotes;
    renderSlide();
  });
  $("pitch-prev").addEventListener("click", () => {
    if (state.pitchIndex > 0) { state.pitchIndex--; renderSlide(); }
  });
  $("pitch-next").addEventListener("click", () => {
    if (state.pitchIndex < SLIDES.length - 1) { state.pitchIndex++; renderSlide(); }
  });

  // Klavye kısayolları
  document.addEventListener("keydown", (e) => {
    if (!$("movie-modal").classList.contains("hidden") && e.key === "Escape") {
      closeModal();
      return;
    }
    if (state.view !== "pitch") return;
    if (e.key === "ArrowRight" || e.key === " ") {
      e.preventDefault();
      if (state.pitchIndex < SLIDES.length - 1) { state.pitchIndex++; renderSlide(); }
    } else if (e.key === "ArrowLeft") {
      if (state.pitchIndex > 0) { state.pitchIndex--; renderSlide(); }
    } else if (e.key === "Escape") {
      setView(state.previousViewBeforePitch || "login");
    } else if (e.key.toLowerCase() === "n") {
      state.showNotes = !state.showNotes;
      renderSlide();
    }
  });

  // İlk kurulum
  $("btn-start-onboarding").addEventListener("click", () => {
    const name = $("input-username").value.trim();
    state.profileName = name || "Yeni Kullanıcı";
    state.onboardingPicks = new Set();
    setView("onboarding");
  });
  $("btn-onboarding-back").addEventListener("click", () => setView("login"));
  $("btn-onboarding-finish").addEventListener("click", () => {
    const yeniPuanlar = {};
    state.onboardingPicks.forEach((id) => (yeniPuanlar[id] = 5));
    state.ratings = yeniPuanlar;
    saveState();
    state.page = "home";
    setView("app");
  });
  let obTimer;
  $("onboarding-search-input").addEventListener("input", (e) => {
    clearTimeout(obTimer);
    obTimer = setTimeout(() => loadOnboardingMovies(e.target.value), 250);
  });

  // Navbar
  $("nav-logo").addEventListener("click", () => setPage("home"));
  document.querySelectorAll(".nav-link").forEach((btn) => {
    btn.addEventListener("click", () => setPage(btn.dataset.page));
  });
  $("btn-logout").addEventListener("click", () => setView("login"));

  // Profilim
  $("btn-go-onboarding").addEventListener("click", () => {
    state.onboardingPicks = new Set(
      Object.entries(state.ratings).filter(([, s]) => s >= 4).map(([id]) => id)
    );
    setView("onboarding");
  });
  $("btn-clear-ratings").addEventListener("click", () => {
    state.ratings = {};
    saveState();
    updateNavbarBadges();
    renderProfilePage();
    showToast("Tüm puanlar temizlendi.");
  });

  // Tür rafları
  $("genre-chips").querySelectorAll(".chip").forEach((chip) => {
    chip.addEventListener("click", async () => {
      $("genre-chips").querySelectorAll(".chip").forEach((c) => c.classList.remove("active"));
      chip.classList.add("active");
      state.activeGenre = chip.dataset.genre;
      const list = await apiPost("/api/oneri", {
        puanlar: state.ratings,
        n: 15,
        genres: [state.activeGenre],
      });
      list.forEach((m) => {
        cacheMovie(m);
        if (m.because) state.becauseMap[movieId(m)] = m.because;
      });
      $("shelf-genre").innerHTML = list.map((m) => movieCardHtml(m)).join("");
      bindCardEvents($("shelf-genre"));
    });
  });

  // Modal kapatma
  $("modal-close").addEventListener("click", closeModal);
  $("modal-backdrop").addEventListener("click", closeModal);
}

/* ==================== MARVEL 3D ARKA PLAN MOTORU ==================== */
function initMarvelBackdrop() {
  const marvelStage = $("marvelStage");
  const marvelLayers = $("marvelLayers");
  const toneA = $("toneA");
  const toneB = $("toneB");
  const sceneHud = $("sceneHud");
  const sceneHudText = $("sceneHudText");
  const scenePauseBtn = $("scenePauseBtn");
  if (!marvelStage || !marvelLayers) return;

  const AUTO_INTERVAL_MS = 9000; // 9 saniyede bir yeni sahne
  const IDLE_DUR = 15.0;         // 15 saniye sakin uzaklaşma
  let sceneQueue = [];
  let fetchingBatch = false;
  let marvelPaused = false;
  let activeToneSlot = 0;
  let tiltSign = 1;              // +1 sağa eğik, -1 sola eğik

  function preloadAhead() {
    for (let i = 0; i < Math.min(5, sceneQueue.length); i++) {
      const img = new Image();
      img.src = sceneQueue[i].backdrop;
    }
  }

  function fetchMoreScenes(onReady) {
    if (fetchingBatch) return;
    fetchingBatch = true;
    fetch("/api/sahneler?limit=80")
      .then((r) => r.json())
      .then((list) => {
        if (Array.isArray(list) && list.length) {
          sceneQueue = sceneQueue.concat(list);
          preloadAhead();
          if (onReady) onReady();
        }
      })
      .catch(() => {
        if (sceneHudText && !sceneQueue.length) {
          sceneHudText.textContent = "Sahneler yüklenemedi";
        }
      })
      .finally(() => {
        fetchingBatch = false;
      });
  }

  function popScene() {
    if (sceneQueue.length < 15) fetchMoreScenes();
    if (!sceneQueue.length) return null;
    const sc = sceneQueue.shift();
    preloadAhead();
    return sc;
  }

  function updateAmbientTone(sc) {
    if (!sc || !toneA || !toneB) return;
    const incoming = activeToneSlot === 0 ? toneA : toneB;
    const outgoing = activeToneSlot === 0 ? toneB : toneA;
    activeToneSlot = 1 - activeToneSlot;
    incoming.style.backgroundImage = `url('${sc.backdrop}')`;
    incoming.classList.add("is-on");
    outgoing.classList.remove("is-on");
  }

  function updateHud(sc) {
    if (!sc || !sceneHudText) return;
    const yr = sc.year ? ` (${escapeHtml(sc.year)})` : "";
    sceneHudText.innerHTML = `<strong>${escapeHtml(sc.title)}</strong>${yr}`;
  }

  function spawnMarvelFrame(sc) {
    if (!sc) return;
    const frame = document.createElement("div");
    frame.className = "marvel-frame";
    frame.style.backgroundImage = `url('${sc.backdrop}')`;

    const dir = tiltSign;
    tiltSign *= -1;

    const ox = dir * (28 + Math.random() * 18);
    const oy = (Math.random() - 0.5) * 24;
    const tx = -ox * 0.45;
    const ty = -oy * 0.6;
    const r0 = dir * (4.0 + Math.random() * 1.8);
    const r1 = dir * (1.8 + Math.random() * 1.2);

    frame.style.setProperty("--ox", `${ox.toFixed(1)}px`);
    frame.style.setProperty("--oy", `${oy.toFixed(1)}px`);
    frame.style.setProperty("--tx", `${tx.toFixed(1)}px`);
    frame.style.setProperty("--ty", `${ty.toFixed(1)}px`);
    frame.style.setProperty("--r0", `${r0.toFixed(2)}deg`);
    frame.style.setProperty("--r1", `${r1.toFixed(2)}deg`);
    frame.style.setProperty("--dur", `${IDLE_DUR}s`);

    marvelLayers.appendChild(frame);
    updateAmbientTone(sc);
    updateHud(sc);

    while (marvelLayers.children.length > 3) {
      marvelLayers.removeChild(marvelLayers.firstChild);
    }
    frame.addEventListener("animationend", () => {
      if (frame.parentNode) frame.parentNode.removeChild(frame);
    });
  }

  // Fare ile hafif 3D perspektif eğimi
  let targetRx = 0, targetRy = 0, curRx = 0, curRy = 0;
  window.addEventListener(
    "mousemove",
    (e) => {
      const nx = e.clientX / window.innerWidth - 0.5;
      const ny = e.clientY / window.innerHeight - 0.5;
      targetRy = nx * 7.5;
      targetRx = -ny * 5.5;
    },
    { passive: true }
  );

  (function tiltLoop() {
    curRx += (targetRx - curRx) * 0.06;
    curRy += (targetRy - curRy) * 0.06;
    marvelStage.style.transform = `rotateX(${curRx.toFixed(2)}deg) rotateY(${curRy.toFixed(2)}deg)`;
    requestAnimationFrame(tiltLoop);
  })();

  if (scenePauseBtn) {
    scenePauseBtn.addEventListener("click", () => {
      marvelPaused = !marvelPaused;
      marvelStage.classList.toggle("is-paused", marvelPaused);
      sceneHud.classList.toggle("is-paused", marvelPaused);
      scenePauseBtn.textContent = marvelPaused ? "▶" : "⏸";
    });
  }

  fetchMoreScenes(() => {
    spawnMarvelFrame(popScene());
    setInterval(() => {
      if (!marvelPaused && document.visibilityState === "visible") {
        const sc = popScene();
        if (sc) spawnMarvelFrame(sc);
      }
    }, AUTO_INTERVAL_MS);
  });
}

/* ==================== ETKİLEŞİMLİ KOMŞULUK GRAFI (NASIL ÇALIŞIR) ==================== */
let howInitialized = false;
let howCenterMovie = null;
let howNeighbors = [];
let howSelectedIdx = 0;

function ensureHowConstellation() {
  if (howInitialized) return;
  howInitialized = true;
  setupHowControls();
  loadHowByQuery("The Dark Knight", 2008);
}

function setupHowControls() {
  const presets = $("how-presets");
  if (presets) {
    presets.addEventListener("click", (e) => {
      const btn = e.target.closest(".how-preset-btn");
      if (!btn) return;
      presets.querySelectorAll(".how-preset-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      loadHowByQuery(btn.dataset.q, Number(btn.dataset.year));
    });
  }

  const input = $("how-movie-search");
  const dd = $("how-search-dropdown");
  if (!input || !dd) return;

  let timer;
  input.addEventListener("input", () => {
    clearTimeout(timer);
    const q = input.value.trim();
    if (q.length < 2) {
      dd.classList.add("hidden");
      return;
    }
    timer = setTimeout(async () => {
      const results = await apiGet(`/api/ara?q=${encodeURIComponent(q)}&n=8`);
      results.forEach(cacheMovie);
      if (!results.length) {
        dd.innerHTML = `<div class="search-item muted">Eşleşen film bulunamadı</div>`;
      } else {
        dd.innerHTML = results
          .map(
            (m) => `
          <div class="search-item" data-pick-id="${movieId(m)}">
            <img src="${posterUrl(m.poster_path)}" alt="" />
            <div>
              <strong>${escapeHtml(m.title)}</strong>
              <div class="muted small">
                ${m.year || ""}${m.is_new ? " · YENİ (içerik)" : ""}${m.title_en && m.title_en !== m.title ? " · " + escapeHtml(m.title_en) : ""}
              </div>
            </div>
          </div>`
          )
          .join("");
        dd.querySelectorAll("[data-pick-id]").forEach((el) => {
          el.addEventListener("click", () => {
            dd.classList.add("hidden");
            input.value = "";
            if (presets) presets.querySelectorAll(".how-preset-btn").forEach((b) => b.classList.remove("active"));
            loadHowConstellation(el.dataset.pickId);
          });
        });
      }
      dd.classList.remove("hidden");
    }, 200);
  });

  document.addEventListener("click", (e) => {
    if (!e.target.closest(".how-search-wrap")) dd.classList.add("hidden");
  });
}

async function loadHowByQuery(query, year) {
  try {
    const res = await apiGet(`/api/ara?q=${encodeURIComponent(query)}&n=10`);
    res.forEach(cacheMovie);
    const exact = res.find((m) => m.year === year) || res[0];
    if (exact) await loadHowConstellation(movieId(exact));
  } catch (err) {
    $("how-inspector").innerHTML = `<div class="muted small">Yüklenemedi: ${escapeHtml(err.message)}</div>`;
  }
}

async function loadHowConstellation(id) {
  const svg = $("how-const-svg");
  const foot = $("how-const-foot");
  const insp = $("how-inspector");
  if (!svg || !insp) return;

  insp.innerHTML = `<div class="muted small">Gerçek model komşuları hesaplanıyor...</div>`;

  try {
    const [movie, similar] = await Promise.all([
      apiGet(`/api/film/${id}`),
      apiGet(`/api/benzer/${id}?n=6`),
    ]);
    cacheMovie(movie);
    similar.forEach(cacheMovie);

    howCenterMovie = movie;
    howNeighbors = similar.slice(0, 6);
    howSelectedIdx = 0;

    drawHowConstellation();
    renderHowInspector();
  } catch (err) {
    foot.innerHTML = `<span>Hata: ${escapeHtml(err.message)}</span>`;
  }
}

function splitCenterLabel(title) {
  const clean = String(title || "");
  if (clean.length <= 15) return [clean];
  const words = clean.split(" ");
  let l1 = "";
  let l2 = "";
  for (const w of words) {
    if ((l1 + " " + w).trim().length <= 14) l1 = (l1 + " " + w).trim();
    else l2 = (l2 + " " + w).trim();
  }
  if (!l1) return [clean.slice(0, 14), clean.slice(14, 26) + (clean.length > 26 ? "…" : "")];
  if (l2.length > 15) l2 = l2.slice(0, 14) + "…";
  return [l1, l2];
}

function isNeighborContent(nb) {
  if (!nb) return false;
  if (nb.kind === "icerik") return true;
  if (nb.kind === "davranis") return false;
  return Boolean(howCenterMovie?.is_new || Number(nb.n_common || 0) === 0);
}

function drawHowConstellation() {
  const svg = $("how-const-svg");
  const foot = $("how-const-foot");
  if (!svg || !howCenterMovie) return;

  const cx = 280;
  const cy = 198;
  const contentCount = howNeighbors.filter(isNeighborContent).length;
  const centerIsContent = Boolean(howCenterMovie.is_new || contentCount === howNeighbors.length);
  const centerCol = centerIsContent ? "#F0A04B" : "#38C6D9";

  const parts = [];
  [78, 126, 170].forEach((rad) => {
    parts.push(
      `<circle cx="${cx}" cy="${cy}" r="${rad}" fill="none" stroke="rgba(255,255,255,0.06)" stroke-dasharray="3 5"/>`
    );
  });

  howNeighbors.forEach((nb, i) => {
    const angle = -Math.PI / 2 + (i * Math.PI * 2) / Math.max(1, howNeighbors.length) + 0.16;
    const distNorm = howNeighbors.length > 1 ? 0.38 + (i / (howNeighbors.length - 1)) * 0.56 : 0.55;
    const rad = 70 + distNorm * 96;
    const x = cx + Math.cos(angle) * rad;
    const y = cy + Math.sin(angle) * rad;
    const isContent = isNeighborContent(nb);
    const col = isContent ? "#F0A04B" : "#38C6D9";
    const r = Math.max(13, 20 - i * 1.1);
    const isSel = i === howSelectedIdx;

    const nCommon = Number(nb.n_common || 0);
    const meta = !isContent && nCommon > 0
      ? `${fmtNum(nCommon)} ortak · #${i + 1}`
      : `${isContent ? "içerik" : "davranış"} · #${i + 1}`;
    const shortTitle = nb.title.length > 22 ? nb.title.slice(0, 21) + "…" : nb.title;

    const ly = y > cy ? y + r + 16 : y - r - 18;
    const my = ly + 13;

    parts.push(`
      <g class="const-node" data-nb-idx="${i}">
        <line x1="${cx}" y1="${cy}" x2="${x.toFixed(1)}" y2="${y.toFixed(1)}"
          stroke="${col}" stroke-opacity="${isSel ? "0.8" : "0.32"}" stroke-width="${isSel ? "2.1" : "1.3"}"/>
        <circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${(r + (isSel ? 8 : 5)).toFixed(1)}"
          fill="${col}" fill-opacity="${isSel ? "0.22" : "0.08"}"/>
        <circle class="node-core" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${r.toFixed(1)}"
          fill="#11141D" stroke="${col}" stroke-opacity="${isSel ? "1" : "0.75"}" stroke-width="${isSel ? "2.4" : "1.5"}"/>
        <circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${isSel ? "4.5" : "3.5"}" fill="${col}"/>
        <text x="${x.toFixed(1)}" y="${ly.toFixed(1)}" text-anchor="middle"
          font-family="system-ui, sans-serif" font-size="11.5" font-weight="${isSel ? "800" : "600"}"
          fill="${isSel ? "#FFFFFF" : "#E5EAF3"}">${escapeHtml(shortTitle)}</text>
        <text x="${x.toFixed(1)}" y="${my.toFixed(1)}" text-anchor="middle"
          font-family="ui-monospace, monospace" font-size="9.5" fill="${isSel ? col : "#8B95AA"}">${escapeHtml(meta)}</text>
      </g>
    `);
  });

  // Merkez düğüm (seçili film)
  const lines = splitCenterLabel(howCenterMovie.title);
  parts.push(`<circle cx="${cx}" cy="${cy}" r="56" fill="${centerCol}" fill-opacity="0.12"/>`);
  parts.push(`<circle cx="${cx}" cy="${cy}" r="40" fill="${centerCol}"/>`);
  if (lines.length === 1) {
    parts.push(
      `<text x="${cx}" y="${cy - 1}" text-anchor="middle" font-family="system-ui, sans-serif" font-size="11" font-weight="800" fill="#0C0804">${escapeHtml(lines[0])}</text>`
    );
    parts.push(
      `<text x="${cx}" y="${cy + 14}" text-anchor="middle" font-family="ui-monospace, monospace" font-size="9.5" font-weight="600" fill="rgba(12,8,4,0.75)">${escapeHtml(howCenterMovie.year || "")}</text>`
    );
  } else {
    parts.push(
      `<text x="${cx}" y="${cy - 9}" text-anchor="middle" font-family="system-ui, sans-serif" font-size="10.2" font-weight="800" fill="#0C0804">${escapeHtml(lines[0])}</text>`
    );
    parts.push(
      `<text x="${cx}" y="${cy + 4}" text-anchor="middle" font-family="system-ui, sans-serif" font-size="10.2" font-weight="800" fill="#0C0804">${escapeHtml(lines[1])}</text>`
    );
    parts.push(
      `<text x="${cx}" y="${cy + 18}" text-anchor="middle" font-family="ui-monospace, monospace" font-size="9.2" font-weight="600" fill="rgba(12,8,4,0.75)">${escapeHtml(howCenterMovie.year || "")}</text>`
    );
  }

  svg.innerHTML = parts.join("");

  svg.querySelectorAll(".const-node").forEach((g) => {
    g.addEventListener("click", () => {
      howSelectedIdx = Number(g.dataset.nbIdx);
      drawHowConstellation();
      renderHowInspector();
    });
  });

  const behPct = howNeighbors.length
    ? Math.round(((howNeighbors.length - contentCount) / howNeighbors.length) * 100)
    : 0;
  const topNb = howNeighbors[howSelectedIdx] || howNeighbors[0];
  const topCommon = Number(topNb?.n_common || 0);
  const footText = centerIsContent
    ? `<strong>Sinyal:</strong> %100 içerik (n = 0, w = 0) · <strong>TMDB metninden tahmini Genome</strong>`
    : topCommon > 0
      ? `<strong>Sinyal:</strong> %${behPct} davranış · ${escapeHtml(howCenterMovie.title)} ↔ ${escapeHtml(topNb.title)} <strong>${fmtNum(topCommon)} ortak izleyici</strong>`
      : `<strong>Sinyal:</strong> %${behPct} davranış · ${howCenterMovie.n_ratings ? fmtNum(howCenterMovie.n_ratings) + " toplam puan" : "hibrit komşuluk"}`;

  foot.innerHTML = `
    <span>${footText}</span>
    <span class="how-source-pill ${centerIsContent ? "amber" : ""}">
      ${centerIsContent ? "Soğuk Başlangıç Modu" : "models/neighbors.parquet"}
    </span>
  `;
}

function renderHowInspector() {
  const insp = $("how-inspector");
  if (!insp || !howCenterMovie) return;
  const nb = howNeighbors[howSelectedIdx];
  if (!nb) {
    insp.innerHTML = `<div class="muted small">Bu film için komşu bulunamadı.</div>`;
    return;
  }

  const isContent = isNeighborContent(nb);
  const nCommon = Number(nb.n_common || 0);
  const w = isContent ? 0 : nCommon / (nCommon + 100);
  const cfPct = Math.round(w * 100);
  const gPct = 100 - cfPct;
  const simVal = nb.similarity ?? nb.score ?? nb.sim;
  const sharedTags = parseList(nb.shared_tags).slice(0, 4);
  const nbId = movieId(nb);

  const explanation = isContent
    ? `Ortak izleyici yok (<code>n = 0</code>). Büzülme ağırlığı <code>w = 0</code> olduğundan model benzerliği tamamen <strong>1.128 Tag Genome</strong> etiketlerinden hesapladı.`
    : `İki filmi birlikte puanlayan <strong>${fmtNum(nCommon)} kişi</strong> var. <code>w = ${fmtNum(nCommon)} / (${fmtNum(nCommon)} + 100)</code> formülüyle davranışa <strong>%${cfPct}</strong> güveniliyor.`;

  insp.innerHTML = `
    <div>
      <span class="how-kicker" style="margin-bottom:8px">SEÇİLİ KOMŞU (#${howSelectedIdx + 1})</span>
      <div class="insp-head">
        <img src="${posterUrl(nb.poster_path)}" alt="${escapeHtml(nb.title)}" />
        <div>
          <strong style="font-size:1.05rem">${escapeHtml(nb.title)}</strong>
          <div class="muted small">${nb.year || ""}${parseList(nb.genres).length ? " · " + escapeHtml(parseList(nb.genres).slice(0, 2).join(", ")) : ""}</div>
          <div class="insp-pill-row">
            <span class="insp-pill ${isContent ? "amber" : "cyan"}">${isContent ? "içerik" : "davranış"}</span>
            ${simVal != null ? `<span class="insp-pill">benzerlik ${Number(simVal).toFixed(3).replace(".", ",")}</span>` : ""}
          </div>
        </div>
      </div>
    </div>

    <div class="insp-formula-box">
      <div style="color:#dbe4f3;line-height:1.45">${explanation}</div>
      <div class="insp-weight-bar">
        <div class="insp-w-cf" style="width:${cfPct}%"></div>
        <div class="insp-w-g" style="width:${gPct}%"></div>
      </div>
      <div style="display:flex;justify-content:space-between;font-size:0.76rem;color:var(--muted)">
        <span style="color:var(--cyan)">Davranış: %${cfPct}</span>
        <span style="color:var(--amber-hi)">İçerik (Genome): %${gPct}</span>
      </div>
      ${
        sharedTags.length
          ? `<div class="tag-list" style="margin-top:10px">${sharedTags.map((t) => `<span class="tag-chip">#${escapeHtml(t)}</span>`).join("")}</div>`
          : ""
      }
    </div>

    <div>
      <span class="how-kicker" style="margin-bottom:6px">EN YAKIN 6 ÖNERİ (TIKLA İNCELE)</span>
      <div class="insp-list">
        ${howNeighbors
          .map(
            (item, idx) => `
          <button type="button" class="insp-list-btn ${idx === howSelectedIdx ? "active" : ""}" data-list-idx="${idx}">
            <span>#${idx + 1} ${escapeHtml(item.title)}</span>
            <span class="small">${isNeighborContent(item) ? "içerik" : (Number(item.n_common || 0) > 0 ? fmtNum(item.n_common) + " ortak" : "davranış")}</span>
          </button>`
          )
          .join("")}
      </div>
    </div>

    <div class="insp-actions">
      <button type="button" class="btn btn-primary small" id="how-recenter-btn">◎ Bu Filme Geç</button>
      <button type="button" class="btn btn-ghost small" id="how-detail-btn">Film Detayı →</button>
    </div>
  `;

  insp.querySelectorAll("[data-list-idx]").forEach((btn) => {
    btn.addEventListener("click", () => {
      howSelectedIdx = Number(btn.dataset.listIdx);
      drawHowConstellation();
      renderHowInspector();
    });
  });

  $("how-recenter-btn").addEventListener("click", () => {
    const presets = $("how-presets");
    if (presets) presets.querySelectorAll(".how-preset-btn").forEach((b) => b.classList.remove("active"));
    loadHowConstellation(nbId);
  });

  $("how-detail-btn").addEventListener("click", () => openMovieDetail(nbId));
}

/* ==================== BAŞLAT ==================== */
(async function boot() {
  bindGlobalEvents();
  setupSearch();
  initMarvelBackdrop();
  await initLogin();
  if (loadState()) {
    setView("app");
  } else {
    setView("login");
  }
})();