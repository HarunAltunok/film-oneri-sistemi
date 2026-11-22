# Ekip klasörü: kim neyi okumalı?

EBLG463 Yapay Zeka ve Makine Öğrenimi, Grup 9, Proje #9: **Film Öneri Sistemi (KNN / Benzerlik Analizi)**.
Bu klasör, projeyi sunacak ve tanıtacak ekip için hazırlandı. Kod bilmeden okunabilir.

## Görev dağılımı

| Görev | Kim | Önce okunacak | Sonra |
|---|---|---|---|
| 1. Veri bulma ve işleme | Harun | `sayilar.md` | `../docs/VERI_KARTI.md` |
| 2. Tahmin algoritması (KNN) | Görev 2 sahibi | `sayilar.md` | `../docs/MODEL_KARTI.md` |
| 3. Web sitesi (giriş paneli + sunum modu + içerideki site) | Görev 3 sahibi | `web_rehberi.md` | `demo_senaryolari.md` |
| 4. Animasyon video | Görev 4 sahibi | `video_senaryosu.md` | `sayilar.md` |
| Sinir ağı denemesi (SASRec / HSTU) | Ahmet | `../deneyler/sinir_agi/README.md` | — |
| **Herkes** | 4 kişi | `sunum_icerigi.md` ve `soru_cevap.md` | `rapor_taslagi.md` |

> Yönerge: Sunumdan sonra **herkes** sorulara cevap verebilmeli. "Hazır kod ya da yapay zekâ çıktısı yeterli
> değil, yöntemi açıklayabilmelisiniz." Bu yüzden `soru_cevap.md` dosyasını dördümüz de okumalıyız.

## Dosyalar

| Dosya | Ne işe yarar |
|---|---|
| `sayilar.md` | Sunumda, sitede ve videoda kullanılacak **bütün sayılar**, kaynaklarıyla. Sayılar yalnızca buradan alınır. |
| `web_rehberi.md` | Giriş paneli, sunum modu ve içerideki site: ekranlar, içerik ve modelin koddan nasıl çağrılacağı |
| `json_aktar.py` | Site JavaScript ile yapılırsa modeli JSON dosyalarına aktaran betik |
| `demo_senaryolari.md` | Canlı demoda kullanılacak, önceden denenmiş 3 kullanıcı profili ve beklenen öneriler |
| `sunum_icerigi.md` | 8–10 dakikalık sunumun slayt slayt metni ve konuşmacı notları |
| `video_senaryosu.md` | Animasyon video için sahne sahne senaryo ve seslendirme metni |
| `soru_cevap.md` | Hocanın sorabileceği sorular ve kısa cevapları |
| `rapor_taslagi.md` | Sunumdan sonra teslim edilecek 2 sayfalık PDF raporun taslağı (yapay zekâ beyanı dahil) |

## Takvim (yönergeye göre)

1. Sunum 8–10 dakika, ardından 3 dakika soru. **Çalışan demo şart.**
2. Sunumdan sonra en fazla 2 sayfalık PDF rapor: A4, 11 punto, 1,15 satır aralığı.
3. Kullanılan yapay zekâ araçları raporda belirtilmeli.

## Henüz bekleyenler

- **Sinir ağı sonuçları:** Ahmet'in eğitimi bitince `sayilar.md`, `sunum_icerigi.md` (slayt 10) ve
  `rapor_taslagi.md` dosyalarındaki `[DOLDURULACAK]` yerleri doldurulacak.
- **Sadeleştirme:** Harun kodu öğrenirken bazı parçaları sadeleştirecek. Bazı sayılar çok az değişebilir
  (ör. yeni film rafı 0,070'ten 0,067'ye). Değişen sayılar yalnızca `sayilar.md` dosyasında güncellenir.
