# Perde

[Sunumu aç](../site/sunum.html) · [Model kararı](../deneyler/bes_sirali/KARAR.md) · [Ölçümler](SUNUM.md) · [Mimari](MIMARI.md)

## Sunum

Sunumda 14 bölüm var. Chrome’da açın. WebGL 2 açıkken üç boyutlu sahneler çizilir. Fare veya parmağınızla sahneyi döndürebilirsiniz. **M** hareketleri duraklatır veya yeniden başlatır. Cihazda azaltılmış hareket tercihi varsa sunum durağan başlar. Sağ ve sol oklar veya alttaki çizgilerle bölüm değişir. **B** bölüm menüsünü, **F** tam ekranı, **N** ekrandaki konuşma metnini açar. Notlar yansıtıcıda da görünür. Ayrı bir cihazda Prova.pdf kullanmak daha uygun olabilir. **D** son bölüme gider.

Sunumun on üçüncü bölümünde tarayıcı uygulamayı hazırlar. Finalde Perde’yi açıp beş film seçin. Örneği yükle düğmesi sunumdaki beş filmi seçer. Önerilerimi gör ile gerçek motor çalışır. Sunuma dön işlemi seçimleri korur. Yeni oturum seçimleri, kaydedilenleri ve izlenenleri sıfırlar. İsteğe bağlı oylar ayrıca yönetilir. Sunumdan bağımsız ürün, izin varsa seçimleri tarayıcıda saklar.

**Depo ile yerel teslim ayrımı** — GitHub’da sunumun kaynakları, görsel varlıkları, eğitilmiş LambdaRank modeli ve kayıtlı örnek liste bulunur. MovieLens verisi, içerik önbellekleri ve kataloğu içeren HTML çıktıları depoya girmez. Çalışan gösterim için yerelde üretilen tek dosyalık Perde-Sunum.html yeterlidir. Ayrı kaynaklarla kullanırken site/Perde.html gerekir. Afiş ve sahne istekleri TMDB’ye gider. İnternet yokken yerel çizimler ve adlar görünür.

## Yerel üretim

Mevcut filmrec projesi, işlenmiş veriler, models/items.parquet, models/neighbors.parquet, [MiniLM önbelleği](../deneyler/anlamsal/README.md), PyTorch ve LightGBM 4.6.0 gerekir. Python 3.13 ile çalıştık. Eğitim ortamı tek HTML dosyasını izlemek için gerekmez.

Yerel kaynak paketinin model klasöründe doğrulanmış KNN grafı, LightGCN vektörleri, toplu istatistikler ve secim.json bulunur. Aynı dosyaları proje kökünde kullanarak aşağıdaki adımlar uygulanabilir.

```sh
export PYTHONPATH="$PWD"
.venv/bin/python -B -m perde.build --work model --ranker perde/model/only_sasrec.txt --out site/Perde.html
.venv/bin/python -B -m perde.sunum --out data/cache/Perde-Sunum.html
```

Yalnız GitHub kaynaklarından grafı yeniden oluşturmak için işlenmiş verilerle aşağıdaki komutları, HTML üretiminden önce çalıştırın. İlk komut kullanıcı bazlı ayırmayı, ikinci komut bu ayrıma ait LightGCN eğitimini yapar. Dosya özetleri ortam ve sayısal kütüphanelere duyarlıdır. Eşleşmeyen dosyaları doğrulanmış ağırlıklarla karıştırmayın. Gerekirse [yeniden eğitim](../deneyler/bes_sirali/README.md) ve yeniden ölçüm gerekir.

```sh
.venv/bin/python -B -m deneyler.lambdarank.graf model --fresh
.venv/bin/python -B -m deneyler.lambdarank.graf model --light
cp perde/model/secim.json model/secim.json
```

## Kontrol ve prova

Chrome ve Node ortamında playwright-core gerekir. Referans karşılaştırması ayrıca ham MovieLens verisini okur. Kontrol klasöründeki profilleri ve kişisel yanıtları paylaşmayın.

```sh
W="$(mktemp -d)"
.venv/bin/python -B -m perde.reference model perde/model "$W"
node perde/parity.cjs site/Perde.html "$W"
node perde/sunum-check.cjs data/cache/Perde-Sunum.html "$W"
node perde/prova.cjs "$W/Prova.pdf"
ROOT="$PWD"
(cd "$W" && OFFLINE=1 node "$ROOT/perde/check.cjs" "$ROOT/site/Perde.html")
```

Önceki 50 adaylı deney için compare.py, DOGRULAMA.md ve sonuclar.json dosyalarını koruduk. PILOT.md ilk tarayıcı ölçümünü anlatır. FastAPI’nin eski öneri uçları ayrı çalışır. Kamuya açılmadan önce veri ve görsel dağıtım izinleri ile çevrimiçi servis ayrıca değerlendirilmeli.


## 3B sahneler

Çalıştırma için gerekli JavaScript ve örnek veriler depoda hazırdır. Görüntüleme sırasında CDN veya npm gerekmez. WebGL 2 desteği yoksa sahnelerin yerinde metin görünür. Three.js 0.180.0, MIT lisansıyla dağıtılır. [Lisans metni](../site/perde/THREE-LICENSE.txt) tek dosyalık sunumda da yer alır.

Yalnız sahne kodunu değiştirdiğinizde aşağıdaki adımlarla motoru tekrar paketleyin.

~~~sh
TOOLS="$(mktemp -d)"
npm install --prefix "$TOOLS" three@0.180.0 esbuild@0.25.10
NODE_PATH="$TOOLS/node_modules" "$TOOLS/node_modules/.bin/esbuild" perde/sahne.mjs --bundle --minify --legal-comments=inline --outfile=site/perde/engine.js
~~~

Sabit örneği güncellemek için eğitim dosyaları ve MiniLM önbelleği bulunan proje kökünde, site/Perde.html hazırlandıktan sonra aşağıdaki komutları çalıştırın. Python tarafı model/light.npy dosyasını, Node tarafı playwright-core ve Chrome’u kullanır. Ardından tek dosyalık sunumu tekrar üretin.

~~~sh
.venv/bin/python -m perde.sahne_verisi model data/cache/iz.json
node perde/iz.cjs data/cache/iz.json
.venv/bin/python -m perde.sunum --out data/cache/Perde-Sunum.html
~~~
