"use strict";
let ranker;
const f32 = Math.fround;
function loadRanker([spec, offsets, targets, scores, ...arrays]) {
  const r = JSON.parse(new TextDecoder().decode(spec));
  r.offset = new Uint32Array(offsets);
  r.ids = new Uint16Array(targets);
  r.similarity = new Float32Array(scores);
  const bytes = new Uint8Array(arrays[0]),
    center = new Float32Array(arrays[1]);
  const norms = new Float32Array(arrays[2]),
    width = center.length;
  const genome = new Float32Array(r.meta.length * width);
  if (bytes.length !== genome.length * 2) throw new Error("Genome boyutu");
  for (let i = 0; i < norms.length; i++) {
    if (!norms[i]) continue;
    for (let j = 0; j < width; j++) {
      const k = i * width + j;
      const value = f32((bytes[k] + 256 * bytes[k + genome.length]) / 4000);
      genome[k] = f32(value - center[j]) / norms[i];
    }
  }
  r.vectors = [genome, new Float32Array(arrays[3]), new Float32Array(arrays[4])].map((values, j) => {
    const width = values.length / r.meta.length;
    if (!Number.isInteger(width)) throw new Error("Vektör boyutu");
    return { key: r.keys[j], values, width };
  });
  r.sas = loadSASRec(arrays[5], r.meta.length);
  r.recent = { values: new Float32Array(arrays[6]), width };
  return r;
}

function dot({ values, width }, i, j) {
  const a = i * width,
    b = j * width;
  let sum = 0;
  for (let k = 0; k < width; k++) sum += values[a + k] * values[b + k];
  return f32(sum);
}
function bitCount(mask) {
  let count = 0;
  while (mask) {
    mask &= mask - 1;
    count++;
  }
  return count;
}

function sum32(a, b) {
  return f32(a + b);
}

function predict(c, picks, popBase, logits, maxLogit) {
  const [count, mean, rate, year, lang, directors, genres] = ranker.meta[c.i];
  const sel = picks.map((i) => ranker.meta[i]);
  const years = sel.map((v) => v[3]).filter((y) => y !== null);
  const parts = Array.from(c.parts).sort((a, b) => b - a);
  const features = {
    knn: c.score,
    knn_max: parts[0],
    knn_ikinci: parts[1],
    destek: c.contribution.length,
    baskin_pay: parts[0] / Math.max(c.score, 1e-9),
    puan_sayisi: count,
    ortalama: mean,
    begeni_orani: rate,
    goreli_populerlik: Math.log1p(count) - popBase,
    yil: year ?? NaN,
    en_yeni_fark: year !== null && years.length ? year - Math.max(...years) : NaN,
    yil_min_fark: year === null ? 999 : Math.min(999, ...years.map((y) => Math.abs(year - y))),
    dil: sel.filter((v) => lang >= 0 && v[4] === lang).length,
    yonetmen: Number(sel.some((v) => v[5].some((d) => directors.includes(d)))),
  };
  function similarityStats(key, values) {
    features[key + "_max"] = Math.max(...values);
    features[key + "_ort"] = values.reduce(sum32, 0) / 5;
    features[key + "_min"] = Math.min(...values);
    features[key + "_knn"] =
      values.map((v, k) => f32(v * c.parts[k])).reduce(sum32, 0) / Math.max(c.score, 1e-9);
  }
  similarityStats(
    "tur",
    sel.map((v) => bitCount(genres & v[6])),
  );
  for (const vec of ranker.vectors)
    similarityStats(
      vec.key,
      picks.map((i) => dot(vec, c.i, i)),
    );
  const cos = picks.map((i) => dot(ranker.sas.unit, c.i, i));
  features.sasrec_logit = logits[c.i];
  features.sasrec_gap = logits[c.i] - maxLogit;
  features.sasrec_cos_max = Math.max(...cos);
  features.sasrec_cos_mean = cos.reduce(sum32, 0) / 5;
  const x = ranker.names.map((key) => {
    if (!(key in features)) throw new Error("Eksik özellik " + key);
    return f32(features[key]);
  });
  c.x = x;
  return treeScore(x);
}
function treeScore(x) {
  let score = 0;
  for (let node of ranker.trees) {
    while (typeof node !== "number") {
      const value = x[node[0]];
      const left = Number.isNaN(value) ? node[2] : value <= node[1];
      node = node[left ? 3 : 4];
    }
    score += node;
  }
  return score;
}

function lastTwo(list) {
  const output = list.slice(0, 8),
    rest = list.slice(8);
  const used = new Set(output.flatMap((c) => c.contribution.map((v) => v[0])));
  while (output.length < 10 && rest.length) {
    let best = 0,
      gain = -1;
    for (let j = 0; j < rest.length; j++) {
      const count = rest[j].contribution.filter(([id]) => !used.has(id)).length;
      if (count > gain) {
        best = j;
        gain = count;
      }
    }
    const [next] = rest.splice(best, 1);
    if (best > 0) next.extra = next.contribution.filter(([id]) => !used.has(id)).map(([id]) => id);
    next.contribution.forEach(([id]) => used.add(id));
    output.push(next);
  }
  return output;
}

function rankFilms(seeds, hidden) {
  const picks = [...seeds].sort((a, b) => a - b);
  if (picks.every((i) => i < ranker.meta.length)) {
    const all = candidatesFor(picks, hidden, ranker);
    const pool = all.slice(0, 50);
    if (pool.length >= 10) {
      const blocked = new Set([...picks, ...hidden]);
      const logits = ranker.sas.logits(picks);
      const order = Array.from(logits.keys())
        .filter((i) => !blocked.has(i))
        .sort((a, b) => logits[b] - logits[a] || a - b);
      const known = new Map(all.map((c) => [c.i, c]));
      const used = new Set(pool.map((c) => c.i));
      let added = 0;
      for (const i of order) {
        if (used.has(i)) continue;
        const c = known.get(i) ?? { i, parts: new Float32Array(5), score: 0, contribution: [] };
        c.neural = true;
        pool.push(c);
        if (++added === 20) break;
      }
      const base = picks.reduce((sum, i) => sum + Math.log1p(ranker.meta[i][0]), 0) / 5;
      pool.forEach((c, index) => {
        c.index = index;
        c.lambda = predict(c, picks, base, logits, logits[order[0]]);
      });
      pool.sort((a, b) => b.lambda - a.lambda);
      const output = lastTwo(pool);
      explainRanks(pool, output);
      return output;
    }
  }
  return classicRank(candidatesFor(picks, hidden));
}

// Bir özellik grubunu adayların sütun medyanlarına çek. Diğer filmlerin skorları değişmez.
function explainRanks(pool, output) {
  const groups = [
    [/^(knn|destek|baskin)/, "KNN benzerliğini"],
    [/^sasrec/, "SASRec’in hesapladığı uyumu"],
    [/^ozet/, "film özetleri arasındaki benzerliği"],
    [/^gcn/, "LightGCN’in bulduğu izleyici benzerliğini"],
    [/^genome/, "içerik etiketlerinin benzerliğini"],
    [/^tur/, "ortak türlere ait değerleri"],
    [/^(puan|ortalama|begeni|goreli)/, "puan ve popülerlik değerlerini"],
    [/^(yil|en_yeni)/, "yapım yılına ait değerleri"],
    [/^yonetmen/, "yönetmen ortaklığını"],
    [/^dil/, "dil ortaklığını"],
  ];
  const median = ranker.names.map((_, j) => {
    const col = pool
      .map((c) => c.x[j])
      .filter(Number.isFinite)
      .sort((a, b) => a - b);
    return (col[(col.length - 1) >> 1] + col[col.length >> 1]) / 2;
  });
  for (const c of output) {
    c.modelRank = pool.indexOf(c) + 1;
    for (const [pattern, label] of groups) {
      const x = c.x.map((v, j) => (pattern.test(ranker.names[j]) ? median[j] : v));
      const score = treeScore(x);
      const rank =
        1 +
        pool.filter(
          (other) =>
            other !== c && (other.lambda > score || (other.lambda === score && other.index < c.index)),
        ).length;
      if (rank > (c.reason?.rank ?? c.modelRank)) c.reason = { label, rank };
    }
  }
}
