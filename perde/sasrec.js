"use strict";
// weights.py ile aynı sıra. Film 0 doğrudan ilk satırda, dolgu satırı aktarılmaz.
function loadSASRec(buffer, count) {
  const D = 128,
    weights = new Float32Array(buffer);
  let cursor = 0;
  function read(n) {
    const start = cursor;
    cursor += n;
    return weights.subarray(start, cursor);
  }
  const movies = read(count * D),
    positions = read(5 * D);
  const linear = (n, m) => [read(n * m), read(m)];
  const norm = () => [read(D), read(D)];
  function layer() {
    return {
      qkv: linear(D, 3 * D),
      out: linear(D, D),
      up: linear(D, 4 * D),
      down: linear(4 * D, D),
      a: norm(),
      b: norm(),
    };
  }
  const first = layer(),
    second = layer(),
    last = norm();
  if (cursor !== weights.length) throw Error("SASRec ağırlık boyutu");
  const unit = { values: new Float32Array(movies.length), width: D };
  for (let i = 0; i < movies.length; i += D) {
    let sum = 0;
    for (let j = 0; j < D; j++) sum += movies[i + j] ** 2;
    const length = Math.max(1e-12, Math.sqrt(sum));
    for (let j = 0; j < D; j++) unit.values[i + j] = movies[i + j] / length;
  }
  function affine(x, [w, b], residual = null) {
    const out = new Float32Array(b.length);
    for (let i = 0, k = 0; i < b.length; i++) {
      let v = b[i];
      for (let j = 0; j < x.length; j++) v += x[j] * w[k++];
      out[i] = Math.fround(v) + (residual ? residual[i] : 0);
    }
    return out;
  }
  function normalize(x, [w, b]) {
    let m = 0,
      v = 0;
    for (let i = 0; i < D; i++) m += x[i];
    m /= D;
    for (let i = 0; i < D; i++) v += (x[i] - m) ** 2;
    const scale = 1 / Math.sqrt(v / D + 1e-5);
    return x.map((x, i) => (x - m) * scale * w[i] + b[i]);
  }
  function project(block, x) {
    return affine(normalize(x, block.a), block.qkv);
  }
  function gelu(x) {
    const t = 1 / (1 + 0.3275911 * Math.abs(x) * Math.SQRT1_2);
    const poly =
      ((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t;
    return x * 0.5 * (1 + Math.sign(x) * (1 - poly * Math.exp((-x * x) / 2)));
  }
  // Sadece mevcut konuma kadarki anahtar ve değerler görünür.
  function step(block, x, history) {
    const output = new Float32Array(D),
      q = history.at(-1);
    for (let head = 0; head < D; head += 64) {
      const logits = history.map((key) => {
        let s = 0;
        for (let j = head; j < head + 64; j++) s += q[j] * key[D + j];
        return s / 8;
      });
      const max = Math.max(...logits),
        probs = logits.map((v) => Math.exp(v - max));
      const sum = probs.reduce((a, b) => a + b, 0);
      for (let j = head; j < head + 64; j++) {
        let s = 0;
        for (let k = 0; k < history.length; k++) s += probs[k] * history[k][2 * D + j];
        output[j] = s / sum;
      }
    }
    const z = affine(output, block.out, x);
    return affine(affine(normalize(z, block.b), block.up).map(gelu), block.down, z);
  }
  // 120 dizilimin ortak başlangıçlarını bir kez hesapla. Son blokta sadece son konum gerekli.
  function encode(picks) {
    const table = Array.from({ length: 5 }, (_, pos) =>
      picks.map((id) => {
        const x = new Float32Array(D);
        for (let j = 0; j < D; j++)
          x[j] = Math.fround(movies[id * D + j] * Math.sqrt(D)) + positions[pos * D + j];
        return [x, project(first, x)];
      }),
    );
    const a = [],
      b = [],
      total = new Float64Array(D);
    function visit(mask) {
      for (let k = 0; k < 5; k++) {
        if (mask & (1 << k)) continue;
        const [x, qkv] = table[a.length][k];
        a.push(qkv);
        const h = step(first, x, a);
        b.push(project(second, h));
        if (a.length === 5) {
          const end = normalize(step(second, h, b), last);
          for (let j = 0; j < D; j++) total[j] += end[j];
        } else visit(mask | (1 << k));
        a.pop();
        b.pop();
      }
    }
    visit(0);
    return Float32Array.from(total, (v) => v / 120);
  }
  let previous = "",
    scores;
  function logits(picks) {
    const key = picks.join(",");
    if (previous !== key) {
      const h = encode(picks);
      scores = new Float32Array(count);
      for (let i = 0; i < count; i++) {
        let s = 0;
        for (let j = 0; j < D; j++) s += h[j] * movies[i * D + j];
        scores[i] = s;
      }
      previous = key;
    }
    return scores;
  }
  return { logits, unit };
}
