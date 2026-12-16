# Perde sahne sürümü

Sunum bağımsız bir HTML dosyasıdır. Çalıştırmak için derleme gerekmez. Eski site kaynakları, önceki senaryo ve eğitilmiş modeller değişmez. Serbest gösterimdeki yeni kontroller yalnızca v3 paketine eklenir.

## Sahne

İleri ve geri tuşlarıyla sayfaları değiştirin. 30, 33, 34 ve 35. sahnelerde bir ek ileri basışı yanıtı aynı sahnede gösterir. B bölüm listesi, N konuşma notları, M hareket, F tam ekran ve D canlı uygulama sayfasıdır. 38. sahnede uygulamayı açmadan da devam edebilirsiniz. Videolar bu pakete eklenmedi.

## Tekrar üretim

Bu çalışma kopyasındaki yerel girdiler gerekir. D, mer çalışma dizinidir. W altında img, films.json ve analysis bulunur. Film görsellerinin kayıtları yerel media.py ve films.json içindedir. V altında eski senaryo, D/work/perde-film/script içinde konuşmacıların ilk metni bulunur. Büyük model, veri ve üçüncü taraf görsel dosyaları depoya eklenmez.

```sh
export D="$HOME/Documents/Codex/2026-12-12/mer"
export W="$D/work/sahne23" V="$D/outputs/Perde-Final"
export S=perde/sahne_v3
export NODE_PATH="$D/work/perde/node_modules"
export PYTHONPATH="$PWD:$D/work/lambdarank/deps:$D/work/perde-film/pylib"
export OMP_NUM_THREADS=4
.venv/bin/python -B "$S/build.py"
node "$S/check.cjs"
```

Sunum tüm model verisini, kalibrasyonu, film haritasını ve sahne karelerini içinde taşır. Canlı uygulamada yeni aramaların TMDB görselleri çevrimiçi olabilir. Çevrimdışı sunum testi, Chrome ve Playwright Core ile sahne geçişlerini, üç ekran boyutunu, konuşmacı filtresini, öneri sonucunu ve kişisel haritayı denetler.

## Ölçümler

Mevcut toplu sonuçlardan paketleme için yeniden eğitim gerekmez. Yeni ölçüm gerektiğinde önce aynı ortamda measure.py, feedback.py ve profile.py dosyaları ayrı süreçlerde sırayla çalıştırılır. İlk betik, yerel soniki ve bes_sirali önbellekleri ile MovieLens verisini kullanır. 2.550 denemede tam modelin 1.465 isabetini doğrular ve üç yeni sıralayıcı eğitir. discover.py yeni son sıranın ilk dokuzu ve temsil edilen seçimleri korumasını denetler. feedback.py ilk öneriyi beşliye taşıyarak 10 kez yeniden hesaplar.

profile.py üç boyutlu izdüşümü, Türkçe etiketlerin başvuru dağılımlarını ve tahmini etiketlere göre film vekillerini hazırlar. Karşılaştırma deneyinde tam içerik vektörleri kullanılır. Ekrandaki üç etiketin kişiyi doğru tanımlayıp tanımlamadığı ayrıca izleyiciye sorulmalıdır. Yeni film deneyi tek yeni seçimle çalışır ve varsayılan KNN listesini değiştirmez. Vekil film kalitesi test edilmedi. Sonuç sayıları değişirse sahne metinlerini ve denetim beklentilerini tekrar gözden geçirin.
