// Film oneri motoru - JavaScript surumu. Python'daki filmrec.recommend.Recommender ile ayni formulu kullanir.
// Veri: ekip/json_aktar.py'nin urettigi web_veri/filmler.json ve web_veri/komsular.json
//
// Kullanim (tarayici):
//   const filmler = await (await fetch("web_veri/filmler.json")).json();
//   const veri    = await (await fetch("web_veri/komsular.json")).json();
//   const motor   = new OneriMotoru(filmler, veri);
//   const puanlar = { [motor.ara("toy story")[0].id]: 5, [motor.ara("up")[0].id]: 5 };   // {filmId: 0.5-5}
//   motor.oner(puanlar, 10);      // "Sana ozel" listesi + gerekceler
//   motor.yeniRaf(puanlar, 10);   // 2020-2026 yeni filmler rafi
//   motor.benzer(id, 10);         // film detay sayfasi: benzer filmler
//
// Formul (bkz. ekip/sayilar.md):
//   mu = (puanlar toplami + lam * genel_ortalama) / (puan sayisi + lam)      kullanicinin "normal" puani
//   skor(i) = Σ_j benzerlik(i, j) * (puan_j - mu)                            j: i'nin komsularindan puanlananlar
// Ortalamanin ustunde puanlanan filmler komsularini yukari, altinda puanlananlar asagi iter.

class OneriMotoru {
  constructor(filmler, veri) {
    this.filmler = filmler;                              // dizi; filmler[id].id === id
    this.komsular = veri.komsular;                       // {id: [[komsu, benzerlik, tur, ortak], ...]}
    this.sabit = veri.sabitler;
  }

  film(id) { return this.filmler[id]; }

  ara(sorgu, limit = 10) {
    // Noktalama ve fazla bosluk yok sayilir: "avengers endgame" -> "Avengers: Endgame" bulunur
    const sade = s => s.toLocaleLowerCase("tr").replace(/[^\p{L}\p{N}]+/gu, " ").trim();
    const q = sade(sorgu);
    return this.filmler
      .filter(f => sade(f.baslik + " | " + f.baslik_en).includes(q))
      .sort((a, b) => a.populerlik_sirasi - b.populerlik_sirasi)
      .slice(0, limit);
  }

  populer(n = 10) {
    return [...this.filmler].sort((a, b) => a.populerlik_sirasi - b.populerlik_sirasi).slice(0, n);
  }

  // Kullanicinin puanlarini "ortalamadan sapma"ya cevirir: {id: sapma}
  _sapmalar(puanlar) {
    const ids = Object.keys(puanlar).map(Number);
    const toplam = ids.reduce((s, i) => s + puanlar[i], 0);
    const mu = (toplam + this.sabit.lam * this.sabit.genel_ortalama) / (ids.length + this.sabit.lam);
    return new Map(ids.map(i => [i, puanlar[i] - mu]));
  }

  _skor(id, sapma) {
    let s = 0;
    for (const [k, b] of this.komsular[id] || []) {
      const d = sapma.get(k);
      if (d !== undefined) s += b * d;
    }
    return s;
  }

  // Bu oneriye en cok katki veren (en fazla 3) puanlanmis film: "cunku X'i begendin"
  neden(id, sapma, en_fazla = 3) {
    const katkilar = [];
    for (const [k, b, tur, ortak] of this.komsular[id] || []) {
      const d = sapma.get(k);
      if (d !== undefined && b * d > 0) katkilar.push({ id: k, katki: b * d, tur, ortak });
    }
    katkilar.sort((a, b) => b.katki - a.katki);
    const secilen = katkilar.slice(0, en_fazla);
    const toplam = secilen.reduce((s, k) => s + k.katki, 0) || 1;
    const etiketler = new Set(this.film(id).etiketler);
    return secilen.map(k => ({
      id: k.id,
      baslik: this.film(k.id).baslik,
      pay: k.katki / toplam,                                    // bu filmin katki payi (0-1)
      tur: k.tur ? "davranis" : "icerik",                       // davranis: ayni kisiler izlemis; icerik: benzer etiketler
      ortak_izleyici: k.ortak,
      ortak_etiketler: this.film(k.id).etiketler.filter(e => etiketler.has(e)).sort().slice(0, 5),
    }));
  }

  oner(puanlar, n = 10, { yalnizYeni = false } = {}) {
    if (Object.keys(puanlar).length === 0) return this.populer(n);
    const sapma = this._sapmalar(puanlar);
    const adaylar = [];
    for (const f of this.filmler) {
      if (sapma.has(f.id) || (yalnizYeni && !f.yeni)) continue;
      const s = this._skor(f.id, sapma);
      if (s > 0) adaylar.push([f.id, s]);
    }
    adaylar.sort((a, b) => b[1] - a[1]);
    return adaylar.slice(0, n).map(([id, s]) => ({ ...this.film(id), skor: s, neden: this.neden(id, sapma) }));
  }

  // Yeni filmler rafi (2020-2026): raf icinde z(icerik skoru) + beta * z(log TMDB oy sayisi)
  yeniRaf(puanlar, n = 10) {
    const sapma = this._sapmalar(puanlar);
    const raf = this.filmler.filter(f => f.yeni);
    const z = d => {
      const ort = d.reduce((s, x) => s + x, 0) / d.length;
      const ss = Math.sqrt(d.reduce((s, x) => s + (x - ort) ** 2, 0) / d.length);
      return ss > 0 ? d.map(x => (x - ort) / (ss + 1e-9)) : d.map(() => 0);
    };
    const icerik = z(raf.map(f => this._skor(f.id, sapma)));
    const oy = z(raf.map(f => Math.log1p(f.tmdb_oy || 0)));
    return raf
      .map((f, k) => [f, icerik[k] + this.sabit.yeni_raf_beta * oy[k]])
      .filter(([f]) => !sapma.has(f.id))
      .sort((a, b) => b[1] - a[1])
      .slice(0, n)
      .map(([f, s]) => ({ ...f, skor: s, neden: this.neden(f.id, sapma) }));
  }

  benzer(id, n = 10) {
    return (this.komsular[id] || []).slice(0, n).map(([k, b, tur, ortak]) => ({
      ...this.film(k), benzerlik: b, tur: tur ? "davranis" : "icerik", ortak_izleyici: ortak,
    }));
  }
}

if (typeof module !== "undefined") module.exports = { OneriMotoru };   // Node.js
if (typeof window !== "undefined") window.OneriMotoru = OneriMotoru;    // tarayici
