const preset = [13149, 11229, 2614, 4939, 764];
const safe = (s) =>
  String(s)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
const movie = (i) => safe(app.contentWindow.stageAPI.title(i));
const later = (s, t, fn) => {
  const token = s.turn;
  setTimeout(() => {
    if (s === sections[current] && s.turn === token && !s.interacted) fn();
  }, t);
};
let motionFrame,
  skyAngle = 0.4;
function advance(d) {
  const s = sections[current];
  if (
    s.classList.contains("reveal") &&
    s.classList.contains("shown") === d < 0
  ) {
    s.classList.toggle("shown", d > 0);
    if (!state.still)
      for (const row of s.querySelectorAll(d > 0 ? ".after" : ".before"))
        lift(row);
    return;
  }
  go(current + d);
}
function enter(s) {
  if (s.id === "degisim") el("turn").textContent = "Baba";
  cancelAnimationFrame(motionFrame);
  s.turn = (s.turn || 0) + 1;
  s.interacted = false;
  s.classList.remove("shown");
  if (current >= sections.indexOf(el("sinav"))) warm();
  const on = (id, b) => {
    if (b) el(id).click();
  };
  if (s.id === "hibrit") {
    const tune = (v) => {
      el("common").value = v;
      el("common").oninput();
    };
    tune(24568);
    later(s, 6000, () => tune(40));
  }
  if (s.id === "sasrec") {
    on("reverse", state.order);
    later(s, 10500, () => on("reverse", !state.order));
  }
  if (s.id === "mimari") {
    on("sortPool", state.sorted);
    later(s, 5300, () => on("sortPool", !state.sorted));
  }
  if (s.id === "denge") {
    const active = () => el("balance").getAttribute("aria-checked") === "true";
    on("balance", active());
    later(s, 6700, () => on("balance", !active()));
  }
  const seq = { sistem: ".techList", graf: "#depthBtns", dagitim: "#runBtns" }[
    s.id
  ];
  if (seq) {
    const buttons = all(seq + " button");
    buttons[0].click();
    buttons
      .slice(1)
      .forEach((b, i) => later(s, 3800 * (i + 1), () => b.click()));
  }
  if (s.id === "deney") chart(0);
  if (s.id === "harita") portraitView(preset);
  if (s.id === "portre") {
    const ratings = [764, 4939].map((i) =>
      fmt(
        decode("tags")[
          i * profileData.labels.length +
            profileData.labels.indexOf("açgözlülük")
        ] / 4000,
        3,
      ),
    );
    el("pairEvidence").textContent =
      "Baba  " + ratings[0] + "      /      Ruhların Kaçışı  " + ratings[1];
  }
  if (loaded) renderLive(s);
}
one("main").addEventListener(
  "pointerdown",
  () => (sections[current].interacted = true),
);
function permutations(a) {
  return a.length
    ? a.flatMap((x) =>
        permutations(a.filter((v) => v !== x)).map((p) => [x, ...p]),
      )
    : [[]];
}
el("weave").innerHTML = permutations([0, 1, 2, 3, 4])
  .map(
    (p, j) =>
      '<div style="--i:' +
      j +
      '">' +
      p
        .map(
          (i) =>
            '<i style="background:' +
            ["#ea926a", "#a5ccd2", "#f2d4ad", "#ad9ecb", "#c66661"][i] +
            '"></i>',
        )
        .join("") +
      "</div>",
  )
  .join("");
one(".dots").innerHTML = Array.from(
  { length: 250 },
  (_, i) => '<i style="--i:' + i + '"></i>',
).join("");
function project(p, h) {
  const news = p.filter((i) => i >= 13172);
  if (news.length !== 1) return;
  const proxy = profileData.proxies[news[0]].find(
    (i) => !p.includes(i) && !h.includes(i),
  );
  if (proxy == null) return;
  const plan = app.contentWindow.stageAPI.run(
    p.map((i) => (i === news[0] ? proxy : i)),
    h,
  );
  if (plan.options) return { proxy, ids: plan.ids };
}
function renderLive(s) {
  if (!loaded) return;
  const { run } = app.contentWindow.stageAPI;
  if (s.id === "yeni") {
    const mix = [...preset.slice(0, 4), 14099],
      native = run(mix).ids,
      alt = project(mix, []);
    el("newPath").innerHTML =
      '<div class="score"><div><span>Standart KNN</span><span>' +
      movie(native[0]) +
      "</span></div><div><span>Vekille ilk öneri</span><span>" +
      movie(alt.ids[0]) +
      "</span></div></div><small>Vekil film · " +
      movie(alt.proxy) +
      "</small>";
  }
  if (s.id === "degisim") {
    const source = run(preset).ids,
      reverse = run([...preset].reverse()).ids,
      newList = run([...preset.slice(0, 4), 5202]).ids;
    const count = source.filter((i) => newList.includes(i)).length;
    const list = (ids, other) =>
      "<ol>" +
      ids
        .map(
          (i, j) =>
            '<li class="' +
            (other.includes(i) ? "both" : "") +
            '"><b>' +
            digits(j + 1) +
            "</b>" +
            movie(i) +
            "</li>",
        )
        .join("") +
      "</ol>";
    el("compare").innerHTML =
      '<div class="compareGrid">' +
      list(source, newList) +
      '<div class="before"><div class="poster p764"></div><p>Ters sıra kontrolü<br><strong>' +
      source.filter((v, j) => v === reverse[j]).length +
      ' / 10 aynı konum</strong></p></div><div class="after">' +
      list(newList, source) +
      '</div></div><small class="before">Dört seçim sabit. Kaç öneri aynı kalır?</small><small class="after">' +
      count +
      " ortak film &nbsp; / &nbsp; " +
      (10 - count) +
      " yeni öneri &nbsp; · &nbsp; Turuncu başlıklar iki listede de var.</small>";
  }
}
function decode(key) {
  if (typeof profileData[key] === "string") {
    const data = atob(profileData[key]),
      bytes = new Uint8Array(data.length);
    for (let i = 0; i < bytes.length; i++) bytes[i] = data.charCodeAt(i);
    profileData[key] = new Uint16Array(bytes.buffer);
  }
  return profileData[key];
}
function themes(p) {
  const tags = decode("tags"),
    cdf = decode("cdf"),
    n = profileData.labels.length;
  const scored = profileData.labels.map((label, j) => {
    const values = p.map((i) => tags[i * n + j]),
      sum = values.reduce((a, b) => a + b, 0);
    let a = 0,
      b = 10000;
    while (a < b) {
      const m = (a + b) >> 1;
      if (cdf[m * n + j] < sum) a = m + 1;
      else b = m;
    }
    const high = values.indexOf(Math.max(...values));
    return {
      label,
      wins: a,
      high,
      value: values[high] / 4000,
      avg: sum / 20000,
      values,
    };
  });
  const visual =
    "atmosfer|siyah beyaz|karamsarlık|görüntü yönetimi|renk kullanımı|karanlık atmosfer|rüya atmosferi|kara film|gotik atmosfer|dönem filmi|modern kara film|stop motion|stilize anlatım|görsel ihtişam|tekinsizlik|gerçeküstücülük|gerçekçilik|kapalı alan korkusu".split(
      "|",
    );
  const story =
    "buruk son|kara mizah|İngiliz mizahı|karakter incelemesi|büyüme hikâyesi|karmaşık karakterler|karmaşık kurgu|ifadesiz mizah|diyalog ağırlığı|gizemli anlatım|geniş oyuncu kadrosu|destansı anlatım|masal|yüksek tempo|geriye dönüş|mutlu son|sıcak anlatım|yoğun anlatım|ironi|çoklu hikâye|sessiz anlatım|doğrusal olmayan kurgu|parodi|sürpriz dönüş|sıra dışı karakterler|hiciv|yavaş tempo|sıra dışı kurgu|ince mizah".split(
      "|",
    );
  const group = (t) =>
    visual.includes(t.label) ? 0 : story.includes(t.label) ? 2 : 1;
  scored.sort((a, b) => b.wins - a.wins || b.avg - a.avg);
  const best = [0, 1, 2].map((i) => scored.find((t) => group(t) === i));
  const name = (j) =>
    safe(loaded ? app.contentWindow.stageAPI.title(p[j]) : titles[j]);
  return best
    .map(
      (t, k) =>
        '<details class="theme"><summary><div class="kind">' +
        ["Görsel dil", "Tema", "Anlatım"][k] +
        "</div><h3>" +
        t.label +
        "<span>" +
        fmt(t.wins, 0) +
        "</span></h3><small>" +
        name(t.high) +
        " · " +
        fmt(t.value, 3) +
        "</small></summary>" +
        t.values
          .map(
            (v, j) =>
              '<div class="filmValue"><span>' +
              name(j) +
              "</span><span>" +
              fmt(v / 4000, 3) +
              "</span></div>",
          )
          .join("") +
        "</details>",
    )
    .join("");
}
function portraitView(p) {
  el("themes").innerHTML = themes(p);
  el("legend").textContent =
    "Sayılar, etiket ortalamasının aştığı rastgele beşli sayısıdır (10.000 içinde). Ayrıntılar için etiketi seçin.";
  el("skylabel").textContent =
    "13.172 film · 1.128 → 3 boyut · Korunan varyans %" +
    fmt(profileData.variance, 1);
  drawSky();
}
function bindMap(sky) {
  let dragAt = null;
  sky.onpointerdown = (e) => {
    dragAt = e.clientX;
    sky.setPointerCapture(e.pointerId);
  };
  sky.onpointermove = (e) => {
    if (dragAt !== null) {
      skyAngle += (e.clientX - dragAt) * 0.009;
      dragAt = e.clientX;
    }
  };
  sky.onlostpointercapture = () => {
    dragAt = null;
  };
  sky.addEventListener("pointerdown", () => (sky.dataset.drag = "1"));
  sky.addEventListener("lostpointercapture", () => delete sky.dataset.drag);
}
bindMap(el("sky"));
let lastTick = 0;
function drawSky(time = 0, sky = el("sky"), choices = preset) {
  if (
    sky.id === "sky"
      ? sections[current].id !== "harita"
      : !drawer.open || !sky.isConnected
  )
    return;
  motionFrame = requestAnimationFrame((t) => drawSky(t, sky, choices));
  if (time && time - lastTick < 40) return;
  if (!state.still && !sky.dataset.drag) skyAngle += 0.002;
  lastTick = time;
  const w = sky.clientWidth,
    h = sky.clientHeight,
    scale = Math.min(2, window.devicePixelRatio);
  if (!w || !h) return;
  if (
    sky.width !== Math.round(w * scale) ||
    sky.height !== Math.round(h * scale)
  ) {
    sky.width = w * scale;
    sky.height = h * scale;
  }
  const ctx = sky.getContext("2d"),
    sn = Math.sin(skyAngle),
    cs = Math.cos(skyAngle);
  ctx.setTransform(scale, 0, 0, scale, 0, 0);
  ctx.clearRect(0, 0, w, h);
  const project = (i) => {
    const [x, y, z] = profileData.pos[i],
      depth = x * sn + z * cs,
      k = (Math.min(w, h) * 1.68) / (17 - depth);
    return [
      w * 0.5 + (x * cs - z * sn) * k,
      h * 0.52 + (y * 0.92 - depth * 0.22) * k,
      depth,
    ];
  };
  ctx.fillStyle = "#9bcece";
  for (let i = 0; i < 13172; i++) {
    const [x, y, d] = project(i),
      r = Math.max(0.7, 1.5 + d * 0.26);
    ctx.globalAlpha = Math.min(0.68, 0.1 + r * 0.09);
    ctx.fillRect(x, y, r, r);
  }
  ctx.globalAlpha = 1;
  ctx.lineWidth = 1.3;
  ctx.font = "600 " + Math.max(13, w * 0.027) + "px 'DM Sans Variable'";
  const points = [3, 1, 0, 4, 2].map((j) => {
    const [x, y, d] = project(choices[j]);
    return [
      Math.max(12, Math.min(w - 12, x)),
      Math.max(12, Math.min(h - 12, y)),
      d,
      loaded ? app.contentWindow.stageAPI.title(choices[j]) : titles[j],
    ];
  });
  points.forEach(([x, y, d, name], i) => {
    const left = i % 2 === 0,
      tx = left ? 10 : w - 10,
      ty = h * (0.12 + i * 0.182);
    ctx.strokeStyle = "#f8ad77aa";
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(tx + (left ? 8 : -8), ty + 7);
    ctx.stroke();
    ctx.fillStyle = "#ff965a";
    ctx.shadowColor = "#fa653a";
    ctx.shadowBlur = 13;
    ctx.beginPath();
    ctx.arc(x, y, 5, 0, 2 * Math.PI);
    ctx.fill();
    ctx.shadowBlur = 0;
    ctx.textAlign = left ? "left" : "right";
    ctx.strokeStyle = "#090b0c";
    ctx.lineWidth = 5;
    ctx.strokeText(name, tx, ty, w * 0.46);
    ctx.fillStyle = "#ffe1be";
    ctx.fillText(name, tx, ty, w * 0.46);
    ctx.lineWidth = 1.3;
  });
}
window.personal = (p, h) => {
  const api = app.contentWindow.stageAPI,
    r = api.run(p, h),
    alt = project(p, h);
  let text =
    themes(p) +
    "<small>10.000 örnek beşliden kaçını geçtiniz? Alt satırlar en yüksek etiket puanına sahip seçiminizi gösteriyor. " +
    (p.some((i) => profileData.proxies[i])
      ? "En az bir filmin etiketleri tahmini."
      : "") +
    "</small>";
  if (r.options) {
    const pick = r.options.reduce((a, b) =>
      profileData.pop[a] <= profileData.pop[b] ? a : b,
    );
    text +=
      "<p><strong>Keşif deneyi · 10. sıra</strong><br>" +
      movie(r.ids[9]) +
      (pick === r.ids[9] ? " yerini korudu." : " → " + movie(pick)) +
      "</p><small>İlk dokuz sabit. Mevcut seçimleri temsil edebilen, ilk 20’deki daha az puanlanmış adaylar arasından seçim yapıldı.</small>";
  }
  if (alt)
    text +=
      "<p><strong>Deneysel sıralama</strong><br>Vekil film · " +
      movie(alt.proxy) +
      "</p><ol>" +
      alt.ids.map((i) => "<li>" + movie(i) + "</li>").join("") +
      "</ol>";
  panel(
    "Sinema portren",
    '<div class="liveProfile"><div>' +
      text +
      '</div><div><canvas id="ownMap" aria-label="Seçtiğin beş filmin üç boyutlu haritası"></canvas><small>Tag Genome · PCA · 1.128 boyuttan üç boyuta. Haritayı sürükleyerek döndür.</small></div></div>',
  );
  bindMap(el("ownMap"));
  drawSky(0, el("ownMap"), p);
};
el("drawerBody").addEventListener("click", (e) => {
  const detail = e.target.closest("summary");
  if (detail)
    for (const item of el("drawerBody").querySelectorAll("details"))
      if (item !== detail.parentNode) item.open = false;
});
el("themes").addEventListener("click", (e) => {
  const detail = e.target.closest("summary");
  if (detail)
    for (const item of el("themes").querySelectorAll("details"))
      if (item !== detail.parentNode) item.open = false;
});
go(0);
