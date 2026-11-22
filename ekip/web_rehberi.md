# Web sitesi rehberi

Site, GallopOne'ın yapısını örnek alır (`https://www.gallopone.net/login`):

1. **Giriş sayfası:** Solda koyu bir tanıtım paneli ve altında **"Sunum modu"** düğmesi; sağda giriş kartı.
2. **Sunum modu:** Tam ekran, koyu, slayt slayt ilerleyen bir anlatım. GallopOne'da bu sayfa `/pitch` adresinde ve
   15 slayttan oluşuyor; altta noktalar, yanlarda oklar, köşede "01 / 15" sayacı var.
3. **İçerideki site:** Giriş yaptıktan sonra gezilen film öneri uygulaması.

Sunum, sitenin içinden yapılır: önce sunum modu anlatılır, sonra "giriş yapıp" canlı demoya geçilir.
Slayt metinleri `sunum_icerigi.md`, demo profilleri `demo_senaryolari.md` dosyasında.

---

## 1. Giriş sayfası

**Sol panel (koyu):**
- Arka plan: film afişlerinden oluşan karanlık bir kolaj ya da bulanık bir sinema görseli. Afişler TMDB'den
  gelir; adresler `filmler.json` dosyasının `afis` alanında.
- Büyük başlık önerileri (birini seçin):
  - "Her filmin ardında **milyonlarca izleyici** var."
  - "Ne izleyeceğini **25 milyon puan** söylüyor."
- Kısa metin: "MovieLens'in 25 milyon puanı ve 1.128 içerik etiketiyle, beğendiğin filmlere en çok benzeyen
  filmleri bulan bir KNN öneri sistemi. 2020–2026 arası 1.357 yeni film dahil."
- Üç özellik kutusu (GallopOne'daki ikonlu üçlü gibi):
  - **Benzerlik analizi:** "13.172 film, birbirine 50 en yakın komşusuyla bağlı"
  - **Açıklanabilir öneri:** "Her önerinin nedeni: hangi filmi sevdiğin için?"
  - **2026'ya güncel:** "Hiç puanı olmayan yeni filmler bile içerikten öneriliyor"
- Alt köşede **"Sunum modu"** düğmesi.

**Sağ kart (giriş):**
- Başlık "Giriş yap". İki sekme: **Demo profil** ve **Yeni kullanıcı**.
- **Demo profil** sekmesi: `demo_senaryolari.md` dosyasındaki 3 hazır profil (Animasyon sever, Bilimkurgu
  meraklısı, Korku ve gerilim). Birine tıklayınca o profilin puanlarıyla içeri girilir. **Gerçek şifre ya da
  hesap sistemi gerekmez;** e-posta ve şifre alanları görünüşte olabilir ama demo için "Demo olarak gir" düğmesi yeterli.
- **Yeni kullanıcı** sekmesi: "Beğendiğin 5 filmi seç" ekranına götürür (aşağıda "İlk kurulum").
- Alt not: "Bu bir ders projesidir. EBLG463, Grup 9."

## 2. Sunum modu

- Tam ekran, koyu tema; klavye okları ve altta noktalarla ilerleme; köşede "03 / 13" gibi sayaç.
- Slayt sayısı, başlıklar, metinler ve gösterilecek grafikler `sunum_icerigi.md` dosyasında. Grafiklerin
  PNG'leri `reports/` klasöründe hazır.
- Son slayt: **"Canlı demo"**. Düğmeye basınca giriş sayfasına ya da doğrudan bir demo profiline geçilir.

## 3. İçerideki site: ekranlar

### 3.1 Ana sayfa

Netflix benzeri yatay raflar:

| Raf | Kaynak (Python / JavaScript) | Not |
|---|---|---|
| **Sana özel** | `rec.recommend(puanlar, n=20)` / `motor.oner(puanlar, 20)` | Her kartta küçük bir "çünkü …" satırı |
| **Yeni çıkanlar 2020–2026** | `rec.new_releases(puanlar, n=20)` / `motor.yeniRaf(puanlar, 20)` | Kartta "YENİ" rozeti |
| **Herkesin sevdikleri** | `rec.popular(20)` / `motor.populer(20)` | Puanı olmayan kullanıcı için de çalışır |
| (isteğe bağlı) Tür rafları | `rec.recommend(puanlar, genres=["Animation"])` | Yalnızca Python'da hazır |

**Film kartı:** afiş, Türkçe başlık, yıl, ilk 2 tür ve bir gerekçe satırı. Örnek:
"Çünkü *Kayıp Balık Nemo*'yu beğendin · 24.669 ortak izleyici".

### 3.2 Film detay sayfası

- Üstte geniş arka plan görseli (`arkaplan`), solda afiş.
- Türkçe başlık, özgün başlık, yıl, süre, türler, yönetmen, ilk 5 oyuncu.
- Türkçe özet (yoksa İngilizce), Genome etiketleri ("çip" olarak), TMDB puanı.
- **Fragman:** `https://www.youtube.com/embed/<fragman_youtube>` (filmlerin %92'sinde var).
- **Türkiye'de nerede izlenir:** `platformlar_tr` (filmlerin yalnızca ~%19'unda var; boşsa bölümü gizleyin).
- **Beğen / Beğenme** düğmeleri: Beğen 5 puan, beğenme 1,5 puan olarak kaydedilir. Ardından öneriler yeniden
  hesaplanır; hesap 10 ms'den kısa sürer.
- **"Neden önerildi?"** kutusu: `because` / `neden` listesi. Her satırda:
  - **davranış:** "Bu filmi izleyen 24.669 kişi *Kayıp Balık Nemo*'yu da puanlamış"
  - **içerik:** "Ortak etiketler: animasyon, aile" (yeni filmlerde gerekçe hep içeriktir)
  - Katkı payı bir çubukla gösterilebilir (`share` / `pay`, 0–1).
- **Benzer filmler** rafı: `rec.similar(id)` / `motor.benzer(id)`. Her kartta "davranış" ya da "içerik" rozeti.
- Yeni film ise küçük bir not: "Bu film MovieLens'te yok; benzerliği TMDB açıklamasından tahmin edilen
  etiketlerle hesaplandı."

### 3.3 Arama

- `rec.search("matrix")` / `motor.ara("matrix")`. Türkçe ve İngilizce başlıkta arar ve sonuçları popülerliğe
  göre sıralar. "yüzüklerin" ve "oyuncak" aramaları Türkçe başlıkları buluyor (denendi).

### 3.4 İlk kurulum (yeni kullanıcı)

- "Beğendiğin en az 5 filmi seç": popüler 40 filmin afişlerinden oluşan bir ızgara ve bir arama kutusu.
- Seçilenler 5 puan olarak kaydedilir; ardından ana sayfaya geçilir.
- Hiç seçim yoksa ana sayfa yalnızca popüler filmleri gösterir.

### 3.5 Profilim

- Beğenilen ve beğenilmeyen filmlerin listesi; her birinin yanında kaldır düğmesi.
- Puanlar tarayıcıda (`localStorage`) tutulabilir; sunucuda veritabanı gerekmez.

### 3.6 "Nasıl çalışır?" sayfası (isteğe bağlı ama hocaya iyi görünür)

Üç adımlık basit bir şema:
1. 25 milyon puandan iki filmin benzerliği hesaplanır.
2. Az kanıt olan film çiftlerinde benzerlik içerik etiketlerine kayar.
3. Beğendiğin filmlere en çok benzeyen filmler sıralanır.

Ayrıca `sayilar.md` dosyasından 3 sayı: %70 daha iyi, 14.529 film, 0,07 → 0,008 (yeni film).

---

## 4. Model sitede nasıl kullanılır? İki yol

Model, `models/` klasöründeki 3 dosyadan oluşur (~23 MB): `items.parquet`, `neighbors.parquet` ve
`model_card.json`. **Bu dosyalar git'te yok** (DVC çıktısı); Harun ayrıca gönderir. 25 milyon puan gerekmez.

### Yol A: Python sunucu (önerilen; en az iş)

Kurulum (proje klasöründe):

```bash
pip install -e . fastapi uvicorn
```

Örnek sunucu (`app.py` adıyla proje kök klasörüne koyun):

```python
import math

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from filmrec.recommend import Recommender

app = FastAPI()
rec = Recommender()                       # models/ klasörünü okur (~0,1 sn)


def temiz(x):
    """JSON'a uygun hale getir: bos alanlar (NaN) -> None, numpy dizileri -> liste.
    Gerekli: afisi, fragmani ya da yonetmeni olmayan az sayida filmde alan NaN'dir ve JSON NaN kabul etmez."""
    if isinstance(x, dict):
        return {k: temiz(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [temiz(v) for v in x]
    if hasattr(x, "tolist"):              # numpy dizisi ya da numpy sayisi
        return temiz(x.tolist())
    if isinstance(x, float) and math.isnan(x):
        return None
    return x


class Puanlar(BaseModel):
    puanlar: dict[int, float]             # {film_id: puan}; beğen = 5, beğenme = 1.5

@app.get("/api/ara")
def ara(q: str):
    return temiz([rec.info(i) for i in rec.search(q, 10)])

@app.get("/api/film/{film_id}")
def film(film_id: int):
    r = temiz(rec.items.loc[film_id].to_dict())   # tüm alanlar: overview_tr, cast, trailer_key, ...
    return {**temiz(rec.info(film_id)), "overview": r["overview_tr"] or r["overview_en"],
            "trailer_key": r["trailer_key"], "backdrop_path": r["backdrop_path"],
            "directors": r["directors"] or [], "cast": (r["cast"] or [])[:5]}

@app.post("/api/oneri")
def oneri(p: Puanlar):
    return temiz(rec.recommend(p.puanlar, n=20))

@app.post("/api/yeni")
def yeni(p: Puanlar):
    return temiz(rec.new_releases(p.puanlar, n=20))

@app.get("/api/benzer/{film_id}")
def benzer(film_id: int):
    return temiz(rec.similar(film_id, 12))

@app.get("/api/populer")
def populer():
    return temiz(rec.popular(20))

app.mount("/", StaticFiles(directory="site", html=True), name="site")   # HTML/CSS/JS dosyaları site/ klasöründe
```

Çalıştırma: `uvicorn app:app --reload` → `http://127.0.0.1:8000`

Dönen alanlar (`rec.info`): `item`, `title` (Türkçe varsa Türkçe), `title_en`, `year`, `genres`, `tags`,
`poster_path`, `n_ratings`, `is_new`. Öneri listelerinde ek olarak `score` ve `because` alanları var:
`because` bir liste; her elemanı `title`, `share`, `kind` ("davranis" ya da "icerik"), `n_common` ve
`shared_tags` alanlarını içeriyor.
Afiş adresi: `https://image.tmdb.org/t/p/w500` + `poster_path`.

### Yol B: Yalnızca JavaScript (sunucusuz, statik site)

Python modeli tarayıcıda çalışmaz; bu yüzden model önce JSON dosyalarına aktarılır:

```bash
python ekip/json_aktar.py
```

Bu komut `ekip/web_veri/filmler.json` (17 MB) ve `ekip/web_veri/komsular.json` (15 MB) dosyalarını üretir.
Öneri formülünün JavaScript karşılığı `ekip/oneri.js` dosyasında hazır. **Python modeliyle birebir aynı
sonucu verdiği 3 demo profilinde test edildi** (öneriler, yeni raf ve gerekçeler).

```html
<script src="oneri.js"></script>
<script>
  (async () => {
    const filmler = await (await fetch("web_veri/filmler.json")).json();
    const veri = await (await fetch("web_veri/komsular.json")).json();
    const motor = new OneriMotoru(filmler, veri);
    const puanlar = {};
    for (const ad of ["toy story", "kayıp balık nemo", "yukarı bak"]) puanlar[motor.ara(ad)[0].id] = 5;
    console.log(motor.oner(puanlar, 10));     // her elemanda: baslik, afis, yil, turler, skor, neden[...]
    console.log(motor.yeniRaf(puanlar, 10));
  })();
</script>
```

`filmler.json` alanları: `id`, `baslik`, `baslik_en`, `yil`, `turler`, `etiketler`, `ozet`, `yonetmen`, `oyuncular`,
`sure_dk`, `afis` (tam adres), `arkaplan`, `fragman_youtube`, `platformlar_tr`, `yeni`, `tmdb_oy`, `tmdb_puan`,
`ml_puan_sayisi`, `populerlik_sirasi`.

Dosyalar büyükse `python ekip/json_aktar.py --komsu 20` ile komşu sayısı azaltılabilir. Komşu dosyası
küçülür, ama sonuçlar Python modelinden çok az farklılaşır.

**Hangisini seçmeli?** Python biliyorsanız **Yol A**. Site yalnızca HTML/CSS/JS ise **Yol B**. İki yol da aynı
önerileri verir.

---

## 5. Zorunlu notlar

- **TMDB atfı:** TMDB'nin kullanım koşulları gereği sitenin altında TMDB logosu ve şu cümle bulunmalı:
  "This product uses the TMDB API but is not endorsed or certified by TMDB."
- **MovieLens lisansı:** Ham puan verisi yeniden dağıtılamaz. Site yalnızca türetilmiş model dosyalarını
  kullanır; ham CSV'leri siteye koymayın ve herkese açık bir sunucuya yüklemeyin.
- **Demo internetsiz çalışmalı mı?** Afişler ve fragmanlar internetten (TMDB, YouTube) gelir. Sınıfta internet
  sorunu olursa diye demonun bir ekran kaydını yedek olarak hazırlayın.

## 6. Kontrol listesi (sunumdan önce)

- [ ] Giriş sayfası: sol panel, "Sunum modu" düğmesi, 3 demo profili
- [ ] Sunum modu: `sunum_icerigi.md` slaytları, son slaytta "Canlı demo"
- [ ] Ana sayfa: Sana özel, Yeni çıkanlar ve Popüler rafları
- [ ] Film detay: afiş, Türkçe özet, fragman, "Neden önerildi?", benzer filmler, beğen/beğenme
- [ ] Beğen'e basınca önerilerin değiştiği görülüyor
- [ ] Arama Türkçe başlıklarla çalışıyor
- [ ] TMDB atfı sayfanın altında
- [ ] `demo_senaryolari.md` dosyasındaki 3 profil denendi, beklenen filmler çıkıyor
- [ ] Yedek ekran kaydı hazır
