"use strict";
let recentFilms = [];

// 2020–2026 kataloğunun tahmini etiketleri. Ana listedeki on filme dokunma.
function rankRecent(selected, hidden, main) {
  const start = ranker.meta.length,
    recent = ranker.recent,
    genome = ranker.vectors[0];
  const blocked = new Set([...selected, ...hidden, ...main.map((c) => c.i)]);
  const picks = [...selected].sort((a, b) => a - b);
  const rows = picks.map((i) => {
    const k = i < start ? i : i - start,
      data = i < start ? genome : recent;
    return data.values.subarray(k * data.width, (k + 1) * data.width);
  });
  const list = [];
  for (let i = start; i < F.length; i++) {
    if (blocked.has(i)) continue;
    const off = (i - start) * recent.width;
    let score = 0,
      match = null;
    for (let k = 0; k < rows.length; k++) {
      const row = rows[k];
      let sum = 0;
      for (let j = 0; j < recent.width; j++) sum += recent.values[off + j] * row[j];
      if (sum > score) {
        score = sum;
        match = picks[k];
      }
    }
    if (match !== null) list.push({ i, score, match });
  }
  return list.sort((a, b) => b.score - a.score || a.i - b.i).slice(0, 5);
}

function recentStrip() {
  if (!recentFilms.length) return "";
  return `<section class="recent"><div class="eyebrow">2020 — 2026</div><h2>Son yıllardan keşifler</h2>
  <p>Seçtiğin filmlere içerik açısından yakın yapımlar. Bu seçki ilk 10’dan ayrı.</p>
  <div class="grid result-grid">${recentFilms.map((r) => card(r.i, "Yeni")).join("")}</div></section>`;
}

function modelReason(r) {
  const entry = r.neural
    ? "SASRec, geçmiş izleyici tercihleriyle beş seçimini birlikte değerlendirerek bu filmi buldu."
    : "Bu film, seçimlerine benzerliği sayesinde adaylar arasına girdi.";
  const test = r.reason
    ? `Sadece ${r.reason.label} adayların ortanca düzeyine çektiğimizde bu film ${r.modelRank}. sıradan ${r.reason.rank}. sıraya düşüyor.`
    : `Model bu filmi ${r.modelRank}. sıraya koydu. Tek bir özellik grubunu ortanca düzeye getirmek sırasını düşürmedi.`;
  return `<p>${entry}</p><details class="signal"><summary>Sıralamayı ne etkiledi?</summary><p>${test} Bu hesapta diğer filmlerin puanları sabit. Son iki sıradaki dengeleme hesaba katılmıyor.</p></details>`;
}

const ballotKey = "perde.pilot.50-20.v1";
const answers = ["Evet", "Kararsızım", "Hayır"];
let votes = {};
try {
  const savedVotes = JSON.parse(localStorage.getItem(ballotKey));
  for (const [id, value] of Object.entries(savedVotes ?? {})) {
    if (/^(sasrec|knn)\|\d+(,\d+){0,9}$/.test(id) && Number.isInteger(value) && answers[value])
      votes[id] = value;
  }
} catch {}
function ballotID() {
  return (results[0].lambda === undefined ? "knn" : "sasrec") + "|" + results.map((c) => c.i).join(",");
}
function ballot() {
  const vote = votes[ballotID()];
  return `<div class="poll-copy"><h3>İlk ${results.length} öneride izlemek istediğin bir film var mı?</h3>
  <p aria-live="polite">${vote === undefined ? "Yanıtın isteğe bağlı. Film numaraları ve yanıtın bu tarayıcıda kalır." : "Yanıtın kaydedildi. Geri almak için aynı seçeneğe dokun."} <button data-action="votes">Yanıtlarım</button></p></div>
  <div class="poll-options" role="group" aria-label="Önerileri değerlendir">${answers.map((a, i) => `<button data-action="vote" data-id="${i}" aria-pressed="${vote === i}">${a}</button>`).join("")}</div>`;
}
function storeVotes(next) {
  try {
    if (Object.keys(next).length) localStorage.setItem(ballotKey, JSON.stringify(next));
    else localStorage.removeItem(ballotKey);
  } catch {
    flash("Yanıtlar kaydedilemedi. Tarayıcı depolama iznini kontrol et.");
    return false;
  }
  votes = next;
  if ($("ballot")) $("ballot").innerHTML = ballot();
  return true;
}
function recordVote(i) {
  const id = ballotID(),
    next = { ...votes };
  if (next[id] === i) delete next[id];
  else next[id] = i;
  if (storeVotes(next)) $("ballot").querySelectorAll("[data-action=vote]")[i].focus({ preventScroll: true });
}
function voteTotals() {
  const summary = {
    version: "perde-50-20-v1",
    lists: 0,
    sasrec: [0, 0, 0],
    knn: [0, 0, 0],
    options: answers,
  };
  for (const [id, vote] of Object.entries(votes)) {
    summary[id.split("|")[0]][vote]++;
    summary.lists++;
  }
  return summary;
}
function votePanel() {
  const s = voteTotals();
  openDialog(
    "Yanıtlarım",
    `<div class="pad">
  <h3>${s.lists} öneri listesi</h3>
  <p>${answers.map((a, i) => a + " · " + (s.knn[i] + s.sasrec[i])).join(" &nbsp; / &nbsp; ")}</p>
  <p>Aynı film sırasına bir yanıt sayılır. Dışa aktarılan dosyada yalnızca öneri yöntemine göre yanıt sayıları var. Film numaraları bu tarayıcıda kalır. Hiçbir yanıt otomatik gönderilmez.</p>
  ${s.lists ? '<div class="actions"><button class="cta" data-action="exportVotes">Özeti indir</button><button class="ghost" data-action="clearVotes">Yanıtları sil</button></div>' : ""}</div>`,
  );
}
function downloadVotes() {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(
    new Blob([JSON.stringify(voteTotals(), null, 2)], { type: "application/json" }),
  );
  link.download = "Perde-yanitlar.json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 10000);
}
function clearVotes() {
  const previous = votes;
  dismiss();
  if (storeVotes({}))
    flash("Yerel yanıtların silindi.", () => {
      storeVotes(previous);
      $("toast").hidden = true;
    });
}
