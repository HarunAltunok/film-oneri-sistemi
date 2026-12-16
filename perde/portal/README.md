# Perde · EBLG463 Grup 9

Nihai sürümde 27 sahne, dört konuşmacı için notlar, etkileşimli deney grafikleri ve tarayıcıda çalışan öneri modeli bulunur.

- [Sunum senaryosu ve görüntü planı](Perde-Senaryo-v7.md)
- [Konuşmacı kartları](Perde-Prova-v7.html) dosyasını indirip tarayıcıda açabilirsiniz.
- [Deney tablosu](deney.csv) ve [ölçüm yöntemi](../../deneyler/bes_sirali/SIRASIZ.md)
- [Mimari](../MIMARI.md) ve [V7 paketleme kaynakları](../sahne_v5)

25. sahnede ikinci ileri komutu Baba ile Komşum Totoro değişiminin sonucunu gösterir. 26. sahnede kendi beş filminizle deneme yapabilirsiniz. D uygulamayı, N konuşmacı notlarını, B bölüm listesini açar.

## Yerelde çalıştırma

Depo kaynak kodunu içerir. MovieLens verileri, film klipleri, gömülü katalog ve bunları taşıyan dağıtım dosyaları Git dışında tutulur. Hazır Perde-Proje.html dosyasına sahipseniz güncel Chrome'da doğrudan açabilirsiniz.

Statik siteyi yeniden paketlemek için Python 3.11+, Perde-Sunum-v7.html ve yerel medya klasörü gerekir. Medya klasöründe stairs.mp4, stairs.jpg, ozet.mp4, ag.jpg ve fonts.css olmalıdır. Komutları depo kökünde çalıştırın.

```sh
python3 perde/portal/build.py /yol/Perde-Sunum-v7.html /yol/medya
python3 -m http.server 8000 --bind 127.0.0.1 --directory perde/portal/dist
```

Tarayıcıda http://127.0.0.1:8000 adresini açın. Video doğrudan oynatılır. Canlı model ve sunum aynı sıkıştırılmış paketi ilk kullanımda yükler.

## V7 sunumunu yeniden oluşturma

[Önceki sahne girdileri](../sahne_v3/README.md) ile oluşturulmuş W/site dizini ve V/Perde-Prova-v3.html gerekir. R geçici çalışma dizini, V teslim dizinidir. FFmpeg ve proje bağımlılıkları kurulu olmalıdır. Dokuz yerel MP4 dosyasının adları [kesit listesindeki](../sahne_v5/reels.py) film başlıklarıyla başlamalıdır.

```sh
export PYTHONPATH="$PWD:$PYTHONPATH"
mkdir -p "$R" "$V"
python3 perde/sahne_v5/reels.py
python3 perde/sahne_v5/build.py
node perde/sahne_v5/verify.cjs
```

Son kontrol Chrome ve playwright-core kullanır. Eski sunum kaynakları site/ dizininde korunmuştur.
