"""Var olan sahneleri, uygulamayı ve senaryoyu salt okunur kaynak olarak kullanır."""

from pathlib import Path
import csv
import json
import base64
import os
import re
import shutil
from html import escape
from perde import sunum

S = Path(__file__).resolve().parent
W = Path(os.environ["W"])
V = Path(os.environ["V"])
T = W / "site"
A = T / "perde"
A.mkdir(exist_ok=True, parents=True)


def get(name):
    return Path(name).read_text()


def js(x):
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"))


def read(name):
    return json.loads(get(W / "analysis" / (name + ".json")))


def tr(x, n=2):
    return f"{x:.{n}f}".replace(".", ",").replace("-", "−")


def num(x):
    return f"{x:,}".replace(",", ".")


def pct(x):
    return "%" + tr(x * 100)


def clock(x):
    return f"{x // 60:02}:{x % 60:02}"


for f in ["fonts.css", "iz.js", "engine.js", "THREE-LICENSE.txt"]:
    shutil.copyfile("site/perde/" + f, A / f)
audit = read("audit")
loop = read("feedback")
test = read("check")
films = json.loads(get(W / "films.json"))
data = get(Path(os.environ["D"]) / "work/perde-film/script").splitlines()
notes = {}
for j in range(0, len(data), 6):
    a, b, e, g, z, k = data[j : j + 6]
    ix, sec, who, title = a.split("|")
    notes[int(ix)] = (who, int(sec), b)
original = get("site/sunum.html")
old = {k: s for s, k in re.findall(r'(<section id="([^"]+)".*?</section>)', original, re.S)}
slides = []
talk = []
md = []
seconds = 0
act = "I"
who = "Harun"


def add(key, title, content, film, talktext="", sec=0, cue="", source="", style="", base=0):
    global seconds, who
    if base:
        who, t, b = notes[base]
        talktext = talktext or b
        sec = sec or t
    source = source or (
        "Perde · " + ("deneyler/bes_sirali/SIRASIZ.md" if act == "III" else "Proje kodu ve yayınlar · Kaynaklar")
    )
    name = f"{act}  /  {title}"
    if key in old and key != "karar":
        h = old[key] if not content else content
        h = re.sub('data-name="[^"]+"', 'data-name="' + name + '"', h)
    else:
        h = f'<section id="{key}" data-name="{name}" class="v3 {style}"><div class="inside">{content}</div></section>'
    if film:
        h = h.replace("<section ", f'<section data-film="{film}" ', 1).replace(
            "</section>", f'<span class="credit">{escape(films[str(film)][0])} &nbsp; / &nbsp; TMDB</span></section>'
        )
    slides.append(h)
    time = clock(seconds) + " – " + clock(seconds + sec)
    seconds += sec
    cue = cue or "İleri tuşuyla sonraki sahneye geç."
    talk.append([time + " · " + who, talktext.replace("§", "<br><br>"), cue, source])
    md.append(
        f"## {len(slides):02} · {title}  \n{act}. perde · {who} · {time}\n\n"
        + talktext.replace("§", "\n\n")
        + "\n\n**Sahne**  \n"
        + cue
        + "\n\n*"
        + source
        + "*"
    )


def cap(x):
    return '<div class="cap">' + x + "</div>"


def head(x, y):
    return cap(x) + "<h2>" + y + "</h2>"


def pair(a, b):
    return '<div class="duet"><div>' + a + "</div><div>" + b + "</div></div>"


def big(n, txt):
    return '<div class="giant">' + n + "</div><p>" + txt + "</p>"


def rows(lines):
    return (
        '<div class="score">'
        + "".join("<div>" + "".join("<span>" + str(y) + "</span>" for y in x) + "</div>" for x in lines)
        + "</div>"
    )


def strip(ids, labels):
    return (
        '<div class="strip">'
        + "".join(
            f'<div style="--i:{i}"><div class="poster p{v}"></div>{lab}</div>'
            for i, (v, lab) in enumerate(zip(ids, labels, strict=False))
        )
        + "</div>"
    )


example = [13149, 11229, 2614, 4939, 764]
titles = ["Parazit", "Büyük Budapeşte Oteli", "Dövüş Kulübü", "Ruhların Kaçışı", "Baba"]
a1 = notes[1][2].split("§", 1)
add(
    "acilis",
    "Perde",
    old["acilis"]
    .replace(
        "İzleme sırasını bilmediğimiz beş filmden kişisel bir sıralamayı nasıl öğreniriz?",
        "Bir film önerisi ne zaman “tam benlik” olur?",
    )
    .replace("Sistemi incele", "Başla"),
    11239,
    a1[0],
    18,
    "“Tam benlik” sorusunda salona bak. Üç saniye bekle. İleri.",
    base=1,
)
add(
    "soru",
    "Beş film yeter mi?",
    head("Spotify Wrapped &nbsp; / &nbsp; YouTube Recap", "Bir yıl yerine<br><em>beş film.</em>")
    + "<p>Sevdiğiniz filmler sizin hakkınızda ne söylüyor?</p>",
    1479,
    "Birçoğunuz Spotify Wrapped’i veya YouTube Recap’i biliyorsunuzdur. Bu platformlar yıl boyunca gerçekleştirdiğimiz etkileşimleri analiz ederek bize kendi zevklerimizi anlatıyor. Peki biz aynı deneyimi sinema için, hiçbir izleme geçmişine ihtiyaç duymadan, yalnızca beş filmle yaşayabilir miyiz? Bu sorunun cevabını sunumun sonunda birlikte göreceğiz.",
    22,
    source="YouTube · Introducing the New YouTube Recap, 2025",
    style="hero",
)
add(
    "niyet",
    "Mühendislik sorusu",
    head("I. Perde &nbsp; / &nbsp; Önerinin tarihi", "Biz ne kadar<br><em>ileri gidebiliriz?</em>"),
    1033,
    a1[1],
    57,
    "Amazon sorusuyla birlikte kumandayı ikinci konuşmacıya ver.",
    style="hero",
)
matrix = "".join(
    "<b>" + s + "</b>" for s in ["", "A", "B", "01", "1", "1", "02", "1", "0", "03", "1", "1", "04", "0", "1"]
)
add(
    "amazon",
    "Ürünün komşusu",
    pair(
        head("2003 &nbsp; / &nbsp; Amazon", "Bir kitap aldınız.<br><em>Ya ikincisi?</em>")
        + '<p>İki kitabı da alan 2 kişi var.<br>Her kitabı toplam 3 kişi aldı.</p><div class="formula">cos(A, B) = 2 / √(3 × 3) = 0,67</div><small>Item-to-Item Collaborative Filtering</small>',
        '<div class="matrix">' + matrix + "</div><small>Örnek satın alma matrisi · 4 müşteri, 2 kitap</small>",
    ),
    0,
    base=2,
    source="Linden, Smith ve York · Amazon.com Recommendations, 2003",
)
add(
    "prize",
    "Netflix Prize",
    head("2006 – 2009 &nbsp; / &nbsp; Netflix Prize", "Bir milyon dolarlık <em>tahmin</em>")
    + '<div class="formula">Puan ≈ kullanıcı vektörü · film vektörü</div>'
    + big("−%10,06", "BellKor’s Pragmatic Chaos &nbsp; · &nbsp; 2009")
    + "<small>100.480.507 puan &nbsp; / &nbsp; Cinematch RMSE 0,9525 → 0,8567</small>",
    10374,
    "2006 yılına geldiğimizde Netflix, kendi öneri algoritması Cinematch’in performansını yüzde 10 iyileştirebilecek ekibe tam bir milyon dolar ödül vadetti. Yarışmacılara yaklaşık 100 milyon film puanından oluşan bir veri seti verildi. Bu yarışmayla birlikte Matrix Factorization, yani matris ayrıştırma yöntemleri büyük önem kazandı. Artık kullanıcıları ve filmleri, algoritmanın kendisinin keşfettiği gizli özelliklerle temsil edebiliyorduk. 2009 yılında BellKor’s Pragmatic Chaos ekibi, farklı modelleri birleştirerek yüzde 10,06 iyileştirmeyle ödülü kazandı. Peki bir filmin alacağı puanı doğru tahmin etmek, onu doğru zamanda önermek için yeterli miydi?",
    42,
    "RMSE, hata karelerinin ortalamasının karekökü. Küçük değer daha iyi. Formül, sabit terimleri dışarıda bırakan temel modeli gösteriyor.",
    "Netflix TechBlog · Cinematch ve Netflix Prize sonuç tablosu",
    base=3,
)
add(
    "youtube",
    "İki derin ağ",
    head("2016 &nbsp; / &nbsp; Google · YouTube", "İlk ağ kaçırırsa <em>ikinci ağ ne yapabilir?</em>")
    + '<div class="cascade"><div>Milyonlarca video</div><div>Aday üretimi<small>Kullanıcı vektörü → yüzlerce aday</small></div><div>Sıralama<small>Beklenen izleme süresi</small></div></div><p>Deep Neural Networks for YouTube Recommendations</p>',
    2261,
    base=4,
    source="Covington, Adams ve Sargin · RecSys 2016",
)
add(
    "aglar",
    "Üç sinir ağı",
    head("2018 — 2024 &nbsp; / &nbsp; Öneri sistemleri", "Hangi bilgiden <em>öğreniyorlar?</em>")
    + rows(
        [
            ["2018", "SASRec", "Öz dikkat", "Kang ve McAuley · UC San Diego"],
            ["2020", "LightGCN", "Çizge komşuları", "He ve ekibi · USTC ve ortakları"],
            ["2024", "HSTU", "Uzun etkileşim dizileri", "Zhai ve ekibi · Meta"],
        ]
    ),
    13889,
    base=5,
    cue="Geçmişi olmayan bir izleyiciyi sor. Üçüncü konuşmacıya geç.",
    source="SASRec (2018), LightGCN (2020), HSTU (2024) · Yayın bağlantıları kaynaklarda",
)
act = "II"
add(
    "bes",
    "Soğuk başlangıç",
    head("II. Perde &nbsp; / &nbsp; Beş filmden bir modele", "Siz ne <em>önerirdiniz?</em>") + strip(example, titles),
    0,
    base=6,
    cue="Salona düşünmesi için beş saniye bırak. Bu beşli finalde geri gelecek.",
)
add(
    "kayit",
    "Filmden veriye",
    head("GroupLens &nbsp; / &nbsp; Minnesota Üniversitesi", "Bir film kaç <em>sayıya sığar?</em>")
    + rows(
        [
            ["MovieLens 25M", "24,6 milyon puan", "162.242 kişi · 13.172 film"],
            ["Tag Genome", "1.128 etiket", "Ucuz Roman · Kara mizah 0,985"],
            ["TMDB API", "+1.357 film", "14.529 filmlik geniş katalog"],
        ]
    )
    + "<small>Film başına en az 50 puan · Kullanıcı başına en az 20 film · Tekrarlı filtreleme</small>",
    280,
    base=7,
    source="MovieLens 25M README · TMDB Discover API · reports/filter ve reports/genome",
)
add(
    "veri",
    "Eğitim ve doğrulama",
    old["veri"]
    .replace("Veriyi <em>zamana göre ayırdık</em>", "Eğitimde <em>neyi sakladık?</em>")
    .replace("Örnek bir puan geçmişi", "İlk deney · 100 puan örneği")
    .replace("Geçmiş &nbsp; %80", "72 eğitim &nbsp; / &nbsp; 8 doğrulama")
    .replace("Test &nbsp; %20", "20 test")
    .replace(
        "Geçmişte en az 4 puan alan son beş filmi seçtik. İlk 10 öneride kişinin daha sonra yüksek puan verdiği bir film aradık.",
        "Bu ayrım ağların eğitimi ve ilk deney içindi. Son değerlendirmede beş favoriyi tarih kullanmadan seçtik.",
    )
    .replace("Test hedefleri kesim anından kesinlikle sonra gelmeli.", ""),
    0,
    notes[8][2].split("§")[0]
    + "§İlk deneyde son beş beğeniden daha sonra yüksek puan alacak filmleri bulmaya çalıştık. Ama veriyle ilgili bir sorun fark ettik.",
    30,
    base=8,
)
add(
    "zaman",
    "Puanlama zamanı",
    head("MovieLens &nbsp; / &nbsp; 17.706.279 ardışık puan çifti", "İki puan arasında")
    + big("9 saniye", "Ardışık puanlar arasındaki medyan süre.")
    + "<small>3.295.435 çiftte zaman damgası aynı.</small>",
    13178,
    "Dokuz saniyede ikinci filmi bitirmiş olabilir miyim? Burada bildiğimiz tek şey, ikinci puanı ne zaman verdiğim. Bazen ikisini aynı anda kaydetmişim. Bu nedenle eğittiğimiz ağları dondurduk. Son sınavda tarihleri kaldırdık ve başka bir soru sorduk. Beş favoriden, aynı kişinin kalan beğenilerini bulabiliyor muyuz?",
    25,
    source="SIRASIZ.md · Woolridge, Wilner ve Glick (2021) · Hidasi ve Czapp (2023)",
)
add(
    "puan",
    "Düzeltilmiş kosinüs",
    head("Kişi ortalamasını çıkarıyoruz", "Dört yıldız <em>herkes için aynı mı?</em>")
    + '<div class="twins"><div>4 − 3 <em>+1</em></div><div>4 − 4,5 <em>−0,5</em></div></div><p>Merkezlenen film sütunlarını kosinüs benzerliğiyle karşılaştırıyoruz.</p>',
    9951,
    notes[9][2].split("§")[0],
    18,
    base=9,
)
add(
    "hibrit",
    "Hibrit KNN",
    old["hibrit"]
    .replace('step="10"', 'step="1"')
    .replace('max="900"', 'max="25000"')
    .replace("<span>900</span>", "<span>25.000</span>")
    .replace(
        "Hibrit KNN, iki filmi puanlayan kişi sayısı arttıkça ortak puanlara daha fazla ağırlık verir.",
        "Ucuz Roman ile Dövüş Kulübü’nü 24.568 kişi, Ucuz Roman ile Parazit’i yalnızca 40 kişi birlikte puanladı.",
    ),
    0,
    notes[9][2].split("§")[1],
    27,
    "Önce 24.568, ardından 40 ortak izleyici gösterilir. Kumandayı dördüncü konuşmacıya ver.",
    base=9,
)
add("uzay", "Film vektörleri", "", 0, base=10)
add("graf", "LightGCN", old["graf"].replace("Şematik yayılım", "64 boyut · Örnek kosinüs 0,9997"), 0, base=11)
add(
    "sasrec",
    "SASRec",
    "",
    0,
    base=12,
    cue="Baba satırını takip et. Örnek sıra otomatik ters döner. Dikkat katsayısı bir beğeni olasılığı vermez.",
)


def graph(vals, low, high, cut=None):
    pts = [(10 + 580 * i / (len(vals) - 1), 155 - 136 * (v - low) / (high - low)) for i, v in enumerate(vals)]
    x, y = pts[(cut or len(vals)) - 1]
    return (
        '<svg class="plot" viewBox="0 0 600 170" aria-hidden="true">'
        + (f'<rect x="{x}" width="{595 - x}" height="160" fill="#ffc58b18"/>' if cut else "")
        + '<path d="M10 155H590 M10 88H590 M10 20H590" stroke="#ffffff30"/><polyline points="'
        + " ".join(f"{a:.1f},{b:.1f}" for a, b in pts)
        + f'" /><circle cx="{x}" cy="{y}" r="6"/></svg>'
    )


charts = ""
for model, cut in [("SASRec", 30), ("HSTU", 26)]:
    csvdata = list(csv.DictReader(open(f"deneyler/sinir_agi/sonuclar/{model.lower()}/gecmis.csv")))
    curves = ""
    for key, label in [("kayip", "Eğitim kaybı"), ("val_ndcg", "Doğrulama NDCG@10")]:
        vals = [float(r[key]) for r in csvdata]
        curves += (
            "<div><small>"
            + label
            + " &nbsp; "
            + tr(vals[0], 3)
            + " → "
            + tr(vals[-1], 3)
            + "</small>"
            + graph(vals, min(vals), max(vals), cut)
            + "</div>"
        )
    charts += f'<div class="curves"><h3>{model}<small>Seçilen tur<br>{cut} / {len(vals)}</small></h3>{curves}</div>'
add(
    "egitim",
    "Eğitim eğrileri",
    head("PyTorch &nbsp; / &nbsp; CUDA &nbsp; / &nbsp; AdamW", "Kayıp azalırken <em>neden durduk?</em>")
    + charts
    + "<small>Nokta seçilen turu, gölge son beş turu gösteriyor. Her eğrinin kendi ölçeği var.</small>",
    11348,
    base=13,
    cue="Sağda doğrulama zirvelerini göster. Kumandayı Harun’a ver.",
    source="deneyler/sinir_agi/sonuclar · SASRec ve HSTU gecmis.csv",
)
act = "III"
add(
    "yol",
    "Bir adayın yolculuğu",
    head("III. Perde &nbsp; / &nbsp; Perde’nin kararları", "Ucuz Roman <em>nasıl birinci oldu?</em>")
    + '<div class="cascade"><div>5 seçim<small>KNN ve SASRec</small></div><div>70 aday<small>34 özellik · LambdaRank</small></div><div>10 öneri<small>8 sabit + 2 dengeli</small></div></div>',
    280,
    base=14,
)
add(
    "sistem",
    "Teknoloji katmanları",
    "",
    0,
    "Veriyi Python ile hazırladık. PyTorch ve ONNX Runtime ile ürettiğimiz temsillerin bir bölümünü önceden hesapladık. LightGBM ile öğrendiğimiz sıralamayı tarayıcıda çalıştırıyoruz. Şu an gördüğünüz üç boyutlu katmanları da WebGL çiziyor.",
    18,
)
add(
    "perm",
    "120 olası sıra",
    pair(
        head("SASRec &nbsp; / &nbsp; 128 boyut", "Sırayı <em>nasıl sileriz?</em>")
        + big("5! = 120", "Son durum vektörlerinin ortalamasını alıyoruz."),
        '<div id="weave" aria-label="Beş filmin tüm dizilişleri"></div><small>Her renk bir film. Her satır bir diziliş.</small>',
    ),
    0,
    notes[15][2].split("§")[0],
    24,
    base=15,
)
add("mimari", "Aday havuzu", "", 0, notes[15][2].split("§")[1], 16, base=15)
add("sirala", "LambdaRank", "", 0, base=16)
add(
    "etki",
    "Tek adayın sırası",
    head("Ucuz Roman &nbsp; / &nbsp; Tek adaya müdahale", "SASRec özelliklerini <em>değiştirirsek?</em>")
    + big("1 → 19 → 1", "Dört özelliği havuzun ortanca değerlerine çekip geri alıyoruz.")
    + "<small>Diğer 69 aday sabit. Model ağırlıkları değişmiyor.</small>",
    2614,
    notes[17][2].split("§")[0],
    15,
    base=17,
    source="perde/rank.js · explainRanks · Ucuz Roman",
)
add(
    "denge",
    "Son iki sıra",
    "",
    0,
    notes[17][2].split("§")[1],
    20,
    base=17,
    cue="Önce dört seçim temsil ediliyor. Dengeleme otomatik açıldığında beşinci seçimi göster.",
)
add(
    "sinav",
    "Tarihsiz sınav",
    head("Sırasız değerlendirme &nbsp; / &nbsp; MovieLens 25M", "Beşini verdik. <em>Kalanları bulabilir mi?</em>")
    + rows(
        [
            ["299 kişi", "Puan matrisi dışında", "298’i katalogla eşleşti"],
            ["255 kişi", "En az 6 ayrı beğeni", "5 üzerinden en az 4 yıldız"],
            ["2.550 deneme", "Kişi başına 10 çekiliş", "5 girdi · Ortalama 6,58 saklı beğeni"],
        ]
    )
    + "<small>Kısa geçmişli kullanıcılar · Aynı veri kaynağı · Tarih kullanılmadı</small>",
    10374,
    "Ham veride puanları eğitim matrisine hiç girmeyen 299 kişi bulduk. Katalogda en az altı beğenisi olan 255 kişiden rastgele beş film aldık. Kalan yüksek puanları sakladık. Her kullanıcı için on kez çektik. Aynı beşli tekrarlanabiliyor. Burada iki bin beş yüz elli ayrı insan yok. Belirsizliği hesaplarken de kişileri örnekledik.",
    27,
)
add(
    "deney",
    "Aday ve isabet",
    old["deney"]
    .replace("Eğitim matrisi dışındaki 209 profil", "Hit@10 &nbsp; / &nbsp; En az bir saklı beğeni")
    .replace("İsabetli liste sayısı <em>38’den 56’ya</em>", "Havuzda 2.116, <em>ilk onda 1.465</em>")
    .replace("Beş seçimin katkısı", "Recall@10")
    .replace("Hesaplama süresi", "İlk 10 isabet sayısı")
    .replace(
        "Önceki sürümde 50 KNN adayı vardı. İki ağlı sürüm 10 SASRec ve 10 HSTU adayı ekliyor. Tüm yöntemleri aynı 209 profilde karşılaştırdık.",
        "Perde − önceki sürüm &nbsp; +4,08 yüzde puan &nbsp; · &nbsp; %95 güven aralığı [+1,53 &nbsp; +6,78]",
    ),
    0,
    "Şimdi YouTube bölümündeki soruya dönelim. Bir aday ilk aşamayı geçemezse sıralama onu kurtarabilir mi? 434 denemede doğru film havuza bile girmedi. 651 denemede havuza girdi ama ilk ona çıkamadı. İlk onda bir isabet yakaladığımız 1.465 deneme kaldı. Önceki sürümde bu sayı 1.361’di. Havuz ve sıralayıcı birlikte değiştiği için artışı tek başına SASRec’e yazamıyoruz.",
    33,
)
add(
    "karar",
    "HSTU kararı",
    head("İki ağ &nbsp; / &nbsp; 10 SASRec + 10 HSTU", "İkinci ağı <em>ekleyelim mi?</em>")
    + pair(
        big("+1,18", "Hit@10 farkı · yüzde puan")
        + '<div class="ci"></div><small>−0,24 &nbsp; / &nbsp; %95 güven aralığı &nbsp; / &nbsp; +2,59</small>',
        '<p>İsabet %57,45’ten %58,63’e çıktı. Aralık sıfırı içeriyor.</p><p>Recall@10 farkı +0,70 puan. Aralığı +0,23 ile +1,17.</p><small>255 kişi · 5.000 eşleşik bootstrap örneği</small><button class="link" id="limits">Yeni filmlerde ne oluyor?</button>',
    ),
    0,
    "Yirmi ek adayın onunu HSTU’ya bıraktığımızda otuz isabet daha aldık. Siz hangisini seçerdiniz? İlk onda en az bir isabet ölçütünde farkın güven aralığı sıfırı içeriyor. Saklı beğenilerin ne kadarını bulduğumuza bakınca HSTU lehine bir işaret var. Çoklu karşılaştırma düzeltmesi yapmadık. Sahnede tek ağlı sürümü koruduk.",
    29,
    "Salona birkaç saniye ver. İki ağlı sürümün belirsizliğini anlat.",
)


def ci(k):
    d = audit[k]["diff"]["hit@10"]
    return " … ".join(tr(100 * d[x]) for x in ("ci_low", "ci_high"))


add(
    "ablasyon",
    "Mimari katkı deneyi",
    head("Aynı 70 aday &nbsp; / &nbsp; Yeniden eğitilen sıralayıcılar", "Hangi özellik <em>gerçekten işe yarıyor?</em>")
    + rows(
        [["Sıralayıcı", "Hit@10", "NDCG@10", "Hit farkı · %95 aralık"]]
        + [
            [name, pct(audit[k]["hit"]), tr(audit[k]["ndcg"], 4), ci(k) if k != "full" else "Referans"]
            for name, k in [
                ("Mevcut Perde", "full"),
                ("MiniLM özeti yok", "noText"),
                ("LightGCN yok", "noGCN"),
                ("İkisi de yok", "neither"),
            ]
        ]
    )
    + "<small>23.238 eğitim grubu · 220 ağaç · Farklar yüzde puan · Keşif amaçlı karşılaştırmalar</small>",
    0,
    "Bu kez bir filmin puanıyla oynamadık. Aynı adaylarla üç yeni sıralayıcı eğittik. MiniLM’in dört özet özelliğini çıkarınca 50 ek isabet bulduk. LightGCN’i tek başına veya MiniLM ile beraber çıkarınca farkın aralığı sıfırı içeriyor. Bu beklemediğimiz bir sonuçtu. Aynı kullanıcı grubuna tekrar baktığımız için yeni bir örneklemde doğrulamadan ürünü değiştirmedik.",
    31,
    source="perde/sahne_v3/measure.py · audit.json · 5.000 kişi bazlı bootstrap tekrarı",
)
add(
    "pop",
    "Popülerlik tuzağı",
    pair(
        head("Görünürlük &nbsp; / &nbsp; 25.500 öneri", "132 film, <em>ne kadar yer kaplar?</em>")
        + big("%40,16", "Kataloğun yaklaşık %1’i, her on öneriden dördünü alıyor."),
        '<div class="dots"></div><small>Turuncu alan en çok puanlanan 132 filmin payı.</small>',
    ),
    0,
    "Öneri listelerinde her sırayı bir gösterim sayalım. Eğitimde en çok puanlanan 132 film, 25 bin 500 yerin yüzde kırkını alıyor. Yalnızca popüler filmleri önersek bile denemelerin yüzde 36,94’ünde isabet buluyoruz. Peki son sırayı daha az bilinen bir filme ayırsak?",
    22,
    source="measure.py · Eğitim grafındaki puan sayıları · Seçilmiş beş film hariç",
)
add(
    "kesif",
    "Keşfin bedeli",
    head("Seyirci kararı &nbsp; / &nbsp; İlk dokuz sabit", "Son koltuğu <em>kime verelim?</em>")
    + '<p>Beşlinin temsilini koruyarak ilk 20’den daha az puanlanmış bir film seçiyoruz.</p><div class="before">Daha çok film keşfetmek için kaç isabetten vazgeçerdiniz?</div><div class="after">'
    + rows(
        [["Yöntem", "Farklı film", "Popüler %1’in payı", "İsabet"]]
        + [
            [n, num(audit[k]["titles"]), pct(audit[k]["popular"]), num(round(audit[k]["hit"] * 2550))]
            for k, n in [("plain", "LambdaRank"), ("full", "Perde · 8 + 2"), ("explore", "Keşif deneyi")]
        ]
    )
    + "</div>",
    0,
    "İlk dokuzu koruyoruz. Onuncu filmin temsil ettiği seçimleri kaybetmeden ilk yirmiden daha az puanlanmış bir film seçebiliyorsak değiştiriyoruz. Böyle bir düğmeye kim basardı?§Farklı film sayısı 155 arttı. Buna karşılık 20 isabet kaybettik. Bu yüzden keşfi isteğe bağlı bir seçenek olarak deniyoruz.",
    27,
    "Oylamadan sonra bir kez ilerle. Aynı sahnede tablo açılır.",
    "discover.py · Hit@10 farkı −0,78 puan · %95 aralık [−1,33 ile −0,24]",
    style="reveal",
)
add(
    "dagitim",
    "Tarayıcıda çıkarım",
    old["dagitim"].replace("209 profilin tamamında", "ilk çekilişte 255 profilin tamamında"),
    0,
    "Komşuları ve film vektörlerini önceden hesapladık. SASRec ağırlıklarını ve karar ağaçlarını HTML’e taşıdık. JavaScript ile ilk çekilişte 255 listeyi yeniden ürettik. Hepsi Python ile aynı sıradaydı. Peki eğitimden sonra vizyona giren bir filmi seçersek?",
    20,
    base=20,
)
add(
    "yeni",
    "Yeni film deneyi",
    head("Katalog genişletme &nbsp; / &nbsp; Deneysel", "Dune 2’yi <em>model hiç görmedi.</em>")
    + '<p>Parazit · Büyük Budapeşte Oteli · Dövüş Kulübü · Ruhların Kaçışı · Dune 2</p><div id="newPath">Katalog hazırlanıyor…</div><small>Tahmini Genome → en yakın eski film → SASRec ve LambdaRank. İsabeti henüz ölçülmedi.</small>',
    0,
    "Bu beşlide Dune 2’nin öğrenilmiş bir kimliği yok. Standart sistem geniş katalog KNN’ine geçiyor. Yeni denemede filmin metninden tahmin edilen etiketlerle en yakın eski filmi bulduk. Bu filmi geçici olarak beşinci giriş yaptık, önerilerden çıkardık ve gelişmiş sıralamayı tekrar çalıştırdık. Vekil film yanlış çağrışımlar da getirebilir. İki sonucu yan yana inceleyebiliriz.",
    28,
    source="profile.py · Merkezli Genome kosinüsü · Yalnızca bir yeni filmle gösterim",
)
add(
    "quiz",
    "Salon ve Perde",
    head("Bir MovieLens profili &nbsp; / &nbsp; Tek tur", "Hangisine <em>en az dört yıldız verdi?</em>")
    + '<p>Forrest Gump · Jurassic Park · Yeşil Yol · Yüzük Kardeşliği · Yenilmezler</p><div class="options">'
    + "".join(
        "<div><b>" + i + "</b>" + t + "</div>"
        for i, t in zip("ABCD", ["Oyuncak Hikâyesi", "Gladyatör", "İki Kule", "Kralın Dönüşü"], strict=False)
    )
    + '</div><p class="before">A, B, C veya D için el kaldırın.</p><p class="after">Perde’nin birincisi C. Saklı beğeni D. Siz bildiniz mi?</p>',
    0,
    "Bir izleyicinin beş favorisini görüyorsunuz. Bu dört seçenekten yalnızca birinde en az dört yıldız verdiğine dair kayıt var. A diyenler? B? C? D?§Perde ilk sıraya İki Kule’yi koydu. Ama elimizdeki saklı beğeni Kralın Dönüşü. Diğerlerini beğenmediğini bilmiyoruz. Bu tek örneği bir başarı testi sayamayız.",
    32,
    "Her harf için el kaldırmalarını iste. Sonra ileriyle yanıtı aç.",
    "measure.py · İlk çekilişte tek isabeti ve tanınan beş filmi olan ilk örnek. Seçenekler ilk ondan.",
    style="reveal",
)
add(
    "degisim",
    "Bir film değişirse",
    head("Canlı çıkarım &nbsp; / &nbsp; Tarayıcıda", '<span id="turn">Baba</span> <em>yerini Totoro’ya bırakırsa?</em>')
    + '<div id="compare">Katalog hazırlanıyor…</div>',
    0,
    notes[22][2],
    62,
    "İlk listeyi ve ters sıra kontrolünü göster. Oylamadan sonra ileriye bas. Ortak filmler turuncu görünür.",
    "Perde · rankFilms · Gerçek JavaScript çıktıları",
    style="reveal",
    base=22,
)
add(
    "portre",
    "İki filmin ortak sırrı",
    '<div class="diptych"><div><span>Baba</span></div><div><span>Ruhların Kaçışı</span></div></div>'
    + cap("Sinema portreniz &nbsp; / &nbsp; Filmden temaya")
    + '<h2 class="before">Bu iki filmin <em>ortak noktası ne?</em></h2><div class="after"><h2><em>Açgözlülük</em></h2><div id="pairEvidence"></div></div>',
    0,
    "Başta size bir yıl beklemeden kendi sinema zevkimizi görebilir miyiz diye sormuştuk. Şimdi bu iki filme bakın. Bir suç destanıyla bir animasyonun ortak bir teması olabilir mi?§Baba’da güç ve servet, Ruhların Kaçışı’nda doyumsuzluk. Tag Genome’da ikisinin de güçlü bir ortak etiketi var. Açgözlülük. Peki bu iki filmden geriye kalan üçüne geçince ne görüyoruz?",
    26,
    "Bir yanıt bekle. İleriyle etiketi ve iki filmdeki gerçek değerini göster.",
    "Tag Genome · greed, etiket 472 · İki film anlatım için seçildi. Otomatik çıkarım sonraki sahnede.",
    style="reveal",
)
add(
    "harita",
    "Sinematik zevk haritası",
    pair(
        head("Perde &nbsp; / &nbsp; Sinema portreniz", "Beş filmin <em>ortak dili</em>")
        + '<div id="themes"></div><small id="legend"></small>',
        '<canvas id="sky" aria-label="Üç boyutlu, döndürülebilir film haritası"></canvas><small id="skylabel"></small>',
    ),
    0,
    "İşte ilk beş filmin haritası. Her nokta bir film. Turuncular seçimlerimiz. 1.128 etiketi üç boyuta indirdik. Solda görsel dil, tema ve anlatımdan birer örnek görüyorsunuz. Bunları puan sayısına göre örneklediğimiz on bin başka beşliyle karşılaştırdık. Bunlar filmlerin ortak özellikleri. Sizi tanımlayıp tanımlamadığına siz karar verin.",
    30,
    source="profile.py · 150 Türkçe etiket · 10.000 rastgele beşli · PCA",
)
add(
    "kontrol",
    "Portreyi sınamak",
    head("İçerik profili &nbsp; / &nbsp; İkili karşılaştırma", "Rakibi değiştirince <em>ne oluyor?</em>")
    + "<p>Saklı beğeni, seçilen beşliye rakibinden daha yakın mı?</p>"
    + pair(
        big(pct(test["win"]), "Rastgele katalog filmi") + "<small>255 kişi · 100 rastgele rakip</small>",
        big(pct(test["rated_win"]), "Aynı kişinin 4 altında puanladığı film")
        + "<small>233 kişi · Tüm düşük puanlı rakipler</small>",
    )
    + "<small>1.128 boyut · Merkezlenmiş Genome vektörleri · Kişi bazında ortalama</small>",
    12442,
    "Saklı bir beğeni, beş filmlik içerik profiline rastgele bir filmden daha yakın mı? Yaklaşık yüzde 85 oranında evet. Ama rastgele film kolay bir rakip. Aynı kişinin dört yıldızın altında puanladığı filmlere karşı denediğimizde, bu karşılaştırmaya uygun 233 kişide oran yüzde 63’e indi. Bunlar ikili karşılaştırmalar. İlk on isabetini ve üç temanın doğruluğunu ayrıca değerlendirmek gerekir.",
    29,
    source="profile.py · Kişi bazında %95 bootstrap aralığı · Rastgele %83,85 – %86,86 · Puanlı %60,41 – %65,26",
)
add(
    "demo",
    "Canlı gösterim",
    old["demo"].replace("Beş seçimle modeli çalıştıralım.", "Kendi beş filminizi seçin. Sinema portrenizi görün."),
    1033,
    "Amazon’daki komşuluğu, YouTube’daki iki aşamayı hatırlayın. Beş seçimi 120 sırada okuyup yetmiş adayı on filme indiriyoruz. Kendi seçimlerinizle de aynı deneyi yapabilirsiniz. Son bir sorumuz var.",
    15,
    "İleri tuşuyla devam et. İsteğe bağlı canlı kullanım için Perde’yi aç. Sonuç ekranından portreye ulaşılır.",
)
add(
    "dongu",
    "On tur sonra",
    head("Geri besleme &nbsp; / &nbsp; Varsayımsal simülasyon", "Hep ilk öneriyi <em>seçseydik?</em>")
    + pair(
        big("−%" + tr(100 * (1 - loop[-1]["div"] / loop[0]["div"]), 1), "Liste içi çeşitlilikte göreli düşüş")
        + "<small>255 başlangıç profili · Her turda en eski film çıkar.</small>",
        "<h3>Ortalama içerik uzaklığı</h3>"
        + graph([x["div"] for x in loop], 0.48, 0.62)
        + '<div class="sides"><b>Başlangıç · 0,603</b><b>10. tur · 0,492</b></div>',
    )
    + "<small>Her listedeki 45 film çifti için 1 − kosinüs. Gerçek izleyici davranışı ölçülmedi.</small>",
    0,
    "Şimdi her turda ilk öneriyi seçtiğimizi düşünelim. Bu filmi beşliye ekleyip en eski seçimi çıkardık. Aynı işlemi on kez tekrarladık. On film arasındaki ortalama içerik uzaklığı yaklaşık yüzde 18 azaldı. İlk beşten çıkan filmler yeniden önerilebiliyor. İnsanların böyle davrandığını göstermedik. Kendi önerilerini tekrar girdi olarak alan bu sistemin nasıl değiştiğini gösterdik.",
    32,
    source="feedback.py · 255 profil · İlk çekiliş · Sabit tohumla karıştırılan başlangıç sırası",
)
add(
    "son",
    "Başladığımız soruya dönüş",
    head(
        "Perde &nbsp; / &nbsp; Grup 9",
        "Biz sevdiğimiz filmleri mi seçiyoruz,<br><em>yoksa bize gösterilen filmleri sevmeyi mi öğreniyoruz?</em>",
    )
    + "<p>Teşekkür ederiz.</p>",
    1479,
    notes[23][2].replace(
        "Teşekkür ederiz.",
        "§Biz sevdiğimiz filmleri mi seçiyoruz, yoksa bize gösterilen filmleri sevmeyi mi öğreniyoruz?§Teşekkür ederiz.",
    ),
    30,
    "Son sorudan sonra üç saniye sessiz kal. Sorular için N, canlı gösterime dönmek için D.",
    style="hero",
    base=23,
)
assert set(old) == {s.split('id="')[1].split('"')[0] for s in slides if s.split('id="')[1].split('"')[0] in old}
links = re.findall(r"\[([^]]+)\]\((https?://[^)]+)\)", get(V / "Perde-Senaryo-v2.md"))
links.extend(
    [
        ("YouTube Recap", "https://blog.youtube/news-and-events/youtube-recap-2025/"),
        ("Woolridge, Wilner ve Glick (2021)", "https://ceur-ws.org/Vol-2955/paper8.pdf"),
        ("Hidasi ve Czapp (2023)", "https://hidasi.eu/assets/pdf/eval_flaws_recsys23.pdf"),
    ]
)
sources = "<p><strong>EBLG463 · Grup 9</strong><br>Dr. Savaş Ünsal · Yapay Zekâ ve Makine Öğrenimi</p><p>MovieLens 25M ve Tag Genome · GroupLens. Film bilgileri, kareler ve afişler · TMDB. This product uses the TMDB API but is not endorsed or certified by TMDB.</p><p>Three.js ve WebGL · Python · PyTorch · ONNX Runtime · all-MiniLM-L6-v2 · LightGBM. Kod ve belge hazırlığında Claude Code ve OpenAI Codex kullanıldı.</p>"
sources += "".join(
    f'<p><a href="{url}" target="_blank" rel="noopener">{x}</a></p>'
    for x, url in links + [(f, "https://www.themoviedb.org/movie/" + str(i)) for f, i in films.values()]
)
qa = [
    [
        "Neden eski deneyde 209 kişi vardı?",
        "O deney sonradan puanlanan hedef gerektiriyordu. Önceki sistem 38, mevcut sistem 56, iki ağlı sistem 58 isabet aldı. Ortanca Python süreleri 0,52, 2,61 ve 4,31 ms idi. Yeni sınav tarih kullanmıyor. İki deneyin oranlarını birbirinden çıkarmıyoruz.",
    ],
    [
        "Eğitim grupları nasıl ayrıldı?",
        "112.242 kişi temel grafiklerde, 30.000 kişi sıralayıcıda, 10.000 kişi doğrulamada ve 10.000 kişi testte. Sıralı ağlar bu grupların geçmişini gördü. Bu nedenle matris dışında kalan kısa geçmişli 255 kişiyle de çalıştık.",
    ],
    [
        "Tek başına ağlar ne yaptı?",
        "SASRec %54,75 ve HSTU %55,49 Hit@10 aldı. İki ağın da 120 dizilişini ortaladık. HSTU değerlendirmesinde zaman farkları sıfırdı. İlk ağ eğitimleri ve ağırlık seçimi eski protokole dayanıyor.",
    ],
    [
        "İlk onda isabet neyi kanıtlar?",
        "En az bir saklı beğeniyi geri bulmayı ölçer. Bilinmeyen puanlar olumsuz oy sayılmaz. Kısa geçmişli aynı kullanıcılar üzerinde birçok karar sınandı. Yeni ve bağımsız bir ürün testi gerekir.",
    ],
    [
        "MiniLM çıkınca ne oldu?",
        "Sadece sıralayıcının özet özelliklerini çıkardık. +1,96 yüzde puan Hit@10 gördük. NDCG farkının aralığı sıfırı içeriyor. Yeni filmlerin etiket tahmini ayrı bir kullanım.",
    ],
    [
        "Portreyi nasıl okumalı?",
        "Her etiketin beş filmdeki ortalamasını 10.000 rastgele beşliyle kıyaslıyoruz. Bunlar puan sayısı ağırlıklı, kendi içinde tekrarsız örnekler. 150 Türkçe etiketi görsel dil, tema ve anlatım olarak ayırdık. Her grupta en fazla beşliyi geçen etiketi, eşitlikte daha yüksek ortalamayı seçtik. En yüksekleri seçtiğimiz için sayılar doğal olarak çok yüksek çıkabilir. Bir kişilik testi veya neden sonuç iddiası yok.",
    ],
    [
        "Harita gerçeği ne kadar koruyor?",
        "PCA üç eksene indiriyor. Konum yakınlığı görsel bir özet. Sayısal karşılaştırma 1.128 boyutta yapılıyor. TMDB ekleri için etiketler tahmin edildi.",
    ],
    [
        "8 + 2 ne kazandırdı?",
        "Düz sıralamaya göre 245 fazla film gösterildi, iki isabet kaybedildi. En popüler beşte birlik dilimin dışından film içeren liste sayısı 617’den 865’e çıktı.",
    ],
    [
        "Uygulama çevrimdışı mı?",
        "Hesaplamalar ve sahne materyali dosyada. Serbest film aramasında çevrimiçi görseller yüklenemezse yerel yedek kullanılır.",
    ],
]
(A / "konusma.js").write_text("const talk=" + js(talk) + ",questions=" + js(qa) + ",sources=" + js(sources) + ";")
(V / "Perde-Senaryo-v3.md").write_text(
    "# Perde · Sahne metni\n\n"
    + str(len(slides))
    + " sahne · "
    + clock(seconds)
    + " prova hedefi · Üç perde · Dört konuşmacı\n\nİleri ve geri için oklar veya Page Down ve Page Up. Keşif, salon oylaması, film değişimi ve iki filmin ortak sırrı birer ek ilerleme gerektirir. B bölümler, N notlar, M hareket, F tam ekran, D serbest gösterim. Süreler öneridir. Otomatik sayfa geçişi yoktur.\n\n"
    + "\n\n".join(md)
    + "\n\n## Sorular\n\n"
    + "\n\n".join("**" + q + "**  \n" + a for q, a in qa)
    + "\n\n## Kaynaklar\n\n"
    + "\n".join("- [" + t + "](" + u + ")" for t, u in links)
    + "\n\nFilm kareleri ve afişler TMDB. Sayısal kayıtlar Perde-Olcumler-v3.json dosyasında.\n"
)
(V / "Perde-Olcumler-v3.json").write_text(
    json.dumps(
        dict(audit=audit, profile=test, feedback=loop, reference=json.loads(get("deneyler/bes_sirali/sirasiz.json"))),
        ensure_ascii=False,
        indent=2,
    )
)
(T / "sunum.html").write_text(
    original[: original.index("<section ")] + "\n".join(slides) + original[original.index("</main>") :]
)
css = get("site/perde/sunum.css").replace("url(afis.jpg)", "none").replace("url(acilis.jpg)", "none")
for path in (W / "img").glob("*.jpg"):
    name = path.stem
    sel = 'main section[data-film="' + name[8:] + '"]' if name.startswith("backdrop") else ".p" + name[6:]
    if name in ("backdrop764", "backdrop4939"):
        sel += ",.diptych>div:" + ("first-child" if name == "backdrop764" else "last-child")
    if name.startswith("poster") and int(name[6:]) in example:
        j = example.index(int(name[6:])) + 1
        sel += f",#miniFilms span:nth-child({j}),#fan button:nth-child({j})"
    css += sel + "{--still:url(data:image/jpeg;base64," + base64.b64encode(path.read_bytes()).decode() + ")}\n"
(A / "sunum.css").write_text(css + get(S / "stage.css"))
script = get("site/perde/sunum.js")
metrics = [
    [
        [53.37, 57.45, 58.63],
        65,
        ["%53,37", "%57,45", "%58,63"],
        "İlk onda en az bir isabet",
        "434 denemede havuzda hedef yoktu. 651 denemede hedef havuzdaydı ama ilk ona giremedi.",
    ],
    [
        [0.147, 0.1612, 0.1638],
        0.18,
        ["0,1470", "0,1612", "0,1638"],
        "NDCG@10",
        "İsabetin üst sıralarda olması daha çok değer taşır.",
    ],
    [
        [14.82, 16.65, 17.36],
        20,
        ["%14,82", "%16,65", "%17,36"],
        "Recall@10",
        "Kişinin sakladığımız beğenilerinin ne kadarını geri bulduk?",
    ],
    [
        [1361, 1465, 1495],
        1600,
        ["1.361", "1.465", "1.495"],
        "2.550 deneme",
        "10 çekilişin her birine aynı 255 kişi katıldı.",
    ],
]
script = (
    script[: script.index("const metricData")]
    + "const metricData="
    + js(metrics)
    + ";\n"
    + script[script.index("function chart(i)") :]
)
script = (
    script.replace("go(current + ", "advance(")
    .replace("go(current - 1)", "advance(-1)")
    .replace('["end", "d"].includes(k)', 'k==="d") go(sections.indexOf(el("demo"))); else if(k==="end"')
)
script = (
    script.replace("if (i >= sections.length - 2) warm();", "enter(s);")
    .replace("if (waiting) {", "renderLive(sections[current]); if (waiting) {")
    .replace("\ngo(0);", "")
)
script = (
    script.replace("Math.round(state.w * 100)", "fmt(state.w * 100,1)")
    .replace("length: 20", "length: 25")
    .replace('i >= 16 ? "future" : [1, 4, 7, 12, 14].includes(i)', 'i >= 20 ? "future" : i >= 18')
)
script = script.replace("209 kişi sağladı.", "önceki deneyde 209 kişi sağladı. Son sırasız sınava ise 255 kişi girdi.")
script = script.replace(
    "Perde.html dosyasını sunumla aynı klasörde tutup tekrar dene.", "Dosyayı güncel Chrome ile yeniden aç."
)
(A / "sunum.js").write_text(
    script + "\nconst profileData=" + get(W / "analysis/profile.json") + ";\n" + get(S / "stage.js")
)
child = get("site/Perde.html")
for src, target in [
    ("const output = lastTwo(pool);", "const output = lastTwo(pool); window.lastPool=pool;"),
    ("init().catch((err) => {", get(S / "bridge.js") + "\ninit().catch((err) => {"),
    (
        '<div class="wrap feature"><div class="feature-copy">',
        '<div class="wrap feature"><div class="feature-copy"><button onclick="portrait()" class="ghost" style="margin-bottom:12px">Sinema portren · Keşif ↗</button>',
    ),
]:
    assert child.count(src) == 1
    child = child.replace(src, target)
(T / "Perde.html").write_text(child)
sunum.SITE = T
print(len(slides), clock(seconds))
sunum.package(T / "Perde.html", V / "Perde-Sunum-v3.html")
# Prova metni, tarayıcıda ve yazdırıldığında sahne sırasını korur.
cards = []
for j, (time, b, cue, ref) in enumerate(talk):
    title = md[j].splitlines()[0].removeprefix("## ")
    speaker = time.split(" · ")[1]
    cards.append(
        f'<article data-who="{speaker}"><div>{time}</div><h2>{title}</h2><p>{b}</p><aside>{cue}</aside><small>{ref}</small></article>'
    )
(V / "Perde-Prova-v3.html").write_text(
    """<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Perde · Konuşmacı kartları</title>
<style>body{margin:auto;max-width:840px;padding:24px;color:#fdf4e7;background:#120f10;font:19px/1.52 system-ui}nav{background:#120f10fa;position:sticky;top:0;display:flex;align-items:center;justify-content:space-between;padding:.7em 0;gap:1em;border-bottom:1px solid #ffe6c83a}h1,h2{font:italic 2.25em/1.1 Georgia;margin:.25em 0}h1{font-size:1.7em}select{background:#261f1d;border:1px solid #ffedde76;padding:.55em;font:inherit;color:inherit;border-radius:4px;max-width:50%}article{padding:1.6em 0;border-bottom:1px solid #ffe6c83a;break-inside:avoid}article div{color:#ffac79;font-size:.89em}aside{border-left:3px solid #ef8950;padding-left:1em;color:#ffc693}small{display:block;margin-top:1.5em;color:#bfb3a6;font-size:.72em} @media print{body,article div,aside,small{background:white;color:black;font-size:11pt}nav{display:none}article{border-color:#ddd}h2{font-size:18pt}}</style>
<nav><h1>Perde <small style="display:inline;font:14px system-ui">"""
    + clock(seconds)
    + """</small></h1><select aria-label="Konuşmacı" onchange="for(const a of document.querySelectorAll('article'))a.hidden=this.value&&a.dataset.who!==this.value;scrollTo(0,0)"><option value="">Tüm ekip</option><option>Harun</option><option>2. konuşmacı</option><option>3. konuşmacı</option><option>4. konuşmacı</option></select></nav>"""
    + "".join(cards)
    + "</html>"
)
