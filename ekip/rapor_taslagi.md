# Rapor taslağı (en fazla 2 sayfa)

> **Biçim (yönerge):** A4, 11 punto, 1,15 satır aralığı, en fazla 2 sayfa, PDF.
> Word'e ya da Google Docs'a aktarıp biçimlendirin. Metin yaklaşık 2 sayfaya göre yazıldı; tablo eklerseniz "Sınırlılıklar" bölümünü kısaltın.

---

**EBLG463 Yapay Zeka ve Makine Öğrenimi, Bonus Final Projesi #9**
**KNN ve Benzerlik Analizi ile Film Öneri Sistemi**
Grup 9: [Ad Soyad 1], [Ad Soyad 2], [Ad Soyad 3], [Ad Soyad 4] · Ders sorumlusu: Dr. Savaş Ünsal · [Tarih]

### 1. Amaç

Kullanıcının beğendiği birkaç filmden yola çıkarak ona en uygun 10 filmi sıralayan ve her önerinin
gerekçesini gösteren bir öneri sistemi geliştirdik. Yöntem olarak film tabanlı K-en yakın komşu (item-KNN)
kullandık ve yöntemi, hiç puanı olmayan yeni filmleri de önerebilecek biçimde içerik bilgisiyle genişlettik.

### 2. Veri

Ana veri MovieLens 25M'dir (Harper ve Konstan, 2015): 162.541 kullanıcının 1995–2019 yılları arasında verdiği
25.000.095 puan (0,5–5 yıldız). İçerik bilgisi için aynı veri setindeki Tag Genome'u kullandık: her film için
1.128 etiketin her birine 0–1 arası bir uygunluk puanı (Vig ve ark., 2012). TMDB API'sinden Türkçe başlık ve
özet, afiş, fragman ve ekip bilgisi ekledik. Ayrıca 2020–2026 arasında çıkmış ve TMDB'de 500'den fazla oy almış
1.357 yeni filmi kataloğa kattık; toplam katalog 14.529 filmdir.

Benzerlik hesabının güvenilir olması için en az 50 puan almış filmleri ve en az 20 puan vermiş kullanıcıları
tuttuk. Bu filtre filmlerin %78'ini eledi, ama puanların yalnızca %1,4'ünü kaybettirdi: 24.639.412 puan,
13.172 film ve 162.242 kullanıcı kaldı. Veriyi **zamana göre** böldük: her kullanıcının en eski %72,5 puanı
eğitime, sonraki %7,7'si ayar seçimine (doğrulama), en yeni %19,7'si teste ayrıldı. Böylece model yalnızca
geçmişi görerek geleceği tahmin ediyor. Her kullanıcıda eğitimin testten önce bittiğini doğruladık: sızıntı
olan kullanıcı sayısı 0.

### 3. Yöntem

İki film arasındaki davranış benzerliği, kullanıcı ortalamaları çıkarılmış puan vektörlerinin kosinüsüdür
(adjusted kosinüs; Sarwar ve ark., 2001). Az sayıda ortak izleyiciye dayanan benzerlikler güvenilmez
olduğundan, bunları sıfır yerine içerik (Tag Genome) benzerliğine doğru büzdük:

  w_ij = n_ij / (n_ij + λ),  s_ij = w_ij · S_davranış + (1 − w_ij) · γ · S_içerik

Burada n_ij, iki filmi birlikte puanlayan kişi sayısıdır. Kanıt çoksa benzerlik davranıştan, azsa içerikten
gelir. Hiç puanı olmayan bir filmde (n = 0) benzerlik tamamen içeriktir. Her film için en benzer k komşu
saklanır ve kullanıcı u için film i'nin skoru şöyle hesaplanır:

  skor(u, i) = Σ_j s_ij · (r_uj − μ_u) · exp(−yaş_uj / τ)

Formülde μ_u kullanıcının ortalama puanı, son çarpan ise eski puanların etkisini azaltan yakınlık ağırlığıdır. Ayarları
(k ∈ {50, 100, 200}, λ ∈ {0, 25, 100}, γ ∈ {0; 0,25; 0,5; 1}, τ ∈ {yok, 365 gün}) 72 denemelik bir ızgara
aramasıyla **yalnızca doğrulama verisinde** seçtik: k = 50, λ = 100, γ = 0,25, τ = 365 gün.

2020 sonrası filmlerin Tag Genome'u olmadığından, bu filmlerin etiketlerini TMDB metninden (özet, anahtar
kelimeler, tür, yönetmen, oyuncular) tahmin ettik. Metni TF-IDF ile sayısallaştırdık; Ridge regresyonu ve
metin benzerliğine dayalı bir KNN ortalamasını birleştirdik. Etiketleri gizlenen 1.263 filmde, tahmin ile
gerçek etiketler arasındaki ortalama kosinüs benzerliği 0,65 çıktı.

### 4. Deney düzeni ve sonuçlar

Değerlendirmeyi rastgele seçilmiş 10.000 test kullanıcısında yaptık. Testte 4 ve üstü puan verilen filmleri
"beğenilmiş" saydık ve ilk 10 öneri listesinin kalitesini NDCG@10 ile ölçtük (Järvelin ve Kekäläinen, 2002).
Modeller arasındaki farkları, kullanıcılar üzerinde 1.000 tekrarlı eşleşik bootstrap ile test ettik.

| Model | NDCG@10 | Hit@10 | Katalog kapsaması |
|---|---|---|---|
| Popülerlik (taban çizgisi) | 0,073 | %31,7 | %1,3 |
| User-KNN | 0,126 | %48,1 | %5,4 |
| Item-KNN | 0,124 | %47,1 | %17,8 |
| **Hibrit item-KNN (önerilen)** | **0,124** | **%47,1** | **%18,7** |
| SASRec (sinir ağı, deney) | 0,152 | %55,0 | %45,0 |
| HSTU (sinir ağı, deney) | 0,155 | %56,1 | %41,1 |

Item-KNN, popülerlik taban çizgisini %70 geçti (fark +0,051, %95 GA [+0,048, +0,055]). User-KNN ile farkı
anlamlı değildi. Item-KNN'yi tercih ettik, çünkü üç kat daha geniş katalog kapsıyor, komşuları önceden
hesaplanabiliyor ve "şu filmi beğendiğin için" türünden açıklamalar üretebiliyor. Yakınlık ağırlığı her ayarda
doğrulama sonucunu %2,5–3,9 iyileştirdi.

**Yeni filmler:** Filmlerin %5'ini (658 film) eğitimden tamamen sakladık. Klasik KNN bu filmleri "yeni
filmler" rafında sıralarken NDCG@10 = 0,008'de kaldı. İçeriğe doğru büzülen hibrit, gerçek Genome ile 0,112'ye,
TMDB metninden tahmin edilen Genome ile 0,070'e ulaştı. Hibritin değeri bilinen filmlerde değil, yeni
filmlerdedir.

**Sinir ağı karşılaştırması:** Aynı bölme ve aynı ölçümle iki sıralı Transformer modeli eğittik: SASRec
(Kang ve McAuley, 2018; tam cross-entropy ile, Klenitskiy ve Vasilev, 2023) ve HSTU (Zhai ve ark., 2024).
Doğrulamaya göre seçilen SASRec, testte NDCG@10 = 0,152'ye ulaştı ve Item-KNN'yi anlamlı biçimde geçti (fark
+0,028, %95 GA [+0,024, +0,033]; yaklaşık %23). HSTU benzer sonuç verdi (0,155). Sinir ağları kullanıcının
izleme sırasını kullanıyor ve 2,5 kat daha geniş katalog kapsıyor. Buna karşın ürün modeli olarak KNN'yi
koruduk: önerisini açıklayabiliyor, içerikle birleşerek hiç puanı olmayan yeni filmleri önerebiliyor ve
ekran kartı gerektirmeden anında çalışıyor. Sinir ağını doğruluğun ulaşılabilir sınırını gösteren bir deney
olarak değerlendiriyoruz.

### 5. Sınırlılıklar

Değerlendirme çevrimdışıdır; önerilip izlenmemiş bir film "yanlış" sayılır. Puanlar 2019'da biter ve gönüllü
MovieLens kullanıcılarına aittir. Öneriler popüler filmlere yatkındır: önerilerin yaklaşık %99'u en popüler
%20 filmden gelir. Yeni filmlerin etiketleri tahmini olduğundan, bazı raf önerileri zayıf eşleşmelere
dayanabilir.

### 6. Yapay zekâ araçlarının kullanımı

Projenin kodlanmasında, hata ayıklamada ve belge taslaklarının hazırlanmasında **Claude Code (Anthropic,
Claude Opus 5.5)** kullanıldı. [Ekibin kullandığı diğer araçları ekleyin: ör. sunum görselleri, video,
seslendirme için kullanılan araçlar.] Veri seçimi, yöntem ve değerlendirme tasarımına ilişkin kararlar ekip
tarafından verildi. Raporlanan bütün sayılar, projenin kendi deney çıktılarından (`reports/`) alındı.

### Kaynaklar

- Harper, F. M., & Konstan, J. A. (2015). The MovieLens datasets: History and context. *ACM TiiS*, 5(4).
- Vig, J., Sen, S., & Riedl, J. (2012). The Tag Genome: Encoding community knowledge to support novel
  interaction. *ACM TiiS*, 2(3).
- Sarwar, B., Karypis, G., Konstan, J., & Riedl, J. (2001). Item-based collaborative filtering recommendation
  algorithms. *WWW '01*.
- Järvelin, K., & Kekäläinen, J. (2002). Cumulated gain-based evaluation of IR techniques. *ACM TOIS*, 20(4).
- Kang, W.-C., & McAuley, J. (2018). Self-attentive sequential recommendation. *IEEE ICDM*.
- Klenitskiy, A., & Vasilev, A. (2023). Turning dross into gold loss: Is BERT4Rec really better than SASRec?
  *ACM RecSys*.
- Zhai, J., ve ark. (2024). Actions speak louder than words: Trillion-parameter sequential transducers for
  generative recommendations. *ICML*.
- TMDB API (themoviedb.org). Bu ürün TMDB API'sini kullanır ancak TMDB tarafından onaylanmamıştır.
