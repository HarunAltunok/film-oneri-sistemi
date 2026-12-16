from pathlib import Path
import re,os,base64,shutil,json
from perde import sunum
src=Path(__file__).parent
old=src.parent/'sahne_v4'
w=Path(os.environ['W'])/'site'
v=Path(os.environ['V'])
r=Path(os.environ['R'])
site=r/'site'
a=site/'perde'
a.mkdir(parents=True,exist_ok=True)
for name in ('engine.js','fonts.css','iz.js','THREE-LICENSE.txt'):
 shutil.copy(w/'perde'/name,a/name)
page=(w/'sunum.html').read_text()
parts=re.findall(r'(<section [^>]*?id="([^"]+)"[^>]*>.*?</section>)',page,re.S)
slides={k:s for s,k in parts}
raw=(w/'perde/konusma.js').read_text()
orig,end=json.JSONDecoder().raw_decode(raw,len('const talk='))
texts=dict(zip(slides,orig,strict=True))
order='acilis bes amazon prize youtube aglar kayit zaman sinav yol hibrit uzay graf sasrec egitim perm mimari sirala denge deney ablasyon kesif harita dongu degisim demo son'.split()
times=[29,29,27,35,30,30,42,35,39,17,42,27,32,37,27,23,17,43,23,39,36,28,38,24,45,60,16]
print(sum(times))
def note(k,body,cue='',ref=''):
 t=texts[k]
 t[1]=body
 t[2]=cue or 'İleri tuşuyla sonraki sahneye geç.'
 if ref:t[3]=ref
note('acilis',orig[0][1]+'<br><br>Spotify Wrapped bir yılın izini çıkarıyor. Peki elimizde sadece beş film olsa, bir insanın sinema zevki hakkında ne söyleyebilirdik?', '“Tam benlik” sorusunda iki saniye bekle.')
note('bes','Birkaç ay sonra mezun olacak mühendisler olarak, türlerden yola çıkıp regresyonla bir puan tahmin edebilirdik. Biz daha zor bir soru seçtik. Yeni bir kullanıcının geçmişi yok. Yalnızca sevdiği şu beş filmi biliyoruz. Sıraları da anlamsız. Ona önereceğimiz on filmi nasıl seçeriz? Siz de bir film düşünün. Sonunda karşılaştıracağız.', 'Salona dört saniye bırak. Sözü ikinci konuşmacıya ver.')
note('amazon','2003’te Amazon’un anlattığı yöntemde her ürünün en yakın komşularını önceden buluyoruz. Bu örnekte sütunlar kitaplar, satırlar müşteriler. Her kitabı üç kişi almış. İkisini de alan iki kişi var. Sütunların kosinüsü iki bölü üç. Film tabanlı KNN’de de aynı fikirle komşu buluyoruz. Peki insanlardan sıfır ve bir yerine yıldız alırsak?')
note('prize','Netflix, 2006’da Cinematch’in puan tahmin hatasını yüzde on azaltana bir milyon dolar vadetti. Yarışmada öne çıkan matris ayrıştırma, kullanıcı ve film için gizli özellikler öğreniyor. İki vektörün iç çarpımı puanı yaklaşık veriyor. 2009’da BellKor’s Pragmatic Chaos farklı modelleri birleştirerek RMSE’yi yüzde 10,06 düşürdü ve kazandı. Bizim sorumuz biraz farklı. Doğru filmi listenin başına koyabiliyor muyuz?',orig[4][2])
note('aglar',orig[6][1].split(' Peki yeni')[0]+' Bu ağlara ne verdiğimizi görmek için verimize bakalım.','Üçüncü konuşmacıya geç.')
note('zaman','İlk eğitim düzeninde yüz kaydı olan bir kişiyi düşünün. Puanlama sırasıyla ilk 72 kayıt eğitim, sekiz kayıt doğrulama, son yirmi test. Ama iki puan arasındaki ortanca süre dokuz saniye. Peş peşe iki film izlenmiş olabilir mi? İnsanlar eski filmleri topluca puanlayabiliyor. Eğitilmiş ağırlıkları koruduk. Beş film deneyinde izleme sırası varsayımını kaldırdık.','Dokuz saniyeyi söyledikten sonra dur. Eğitim ve değerlendirme ayrımını vurgula.')
note('sinav',orig[24][1]+'<br><br>Hit, ilk onda en az bir saklı beğeni var mı diye sorar. NDCG doğru filmi üste koymayı ödüllendirir. Aynı kişinin on denemesi ilişkili. Bu yüzden iki yöntemi aynı kişilerle karşılaştırıp kullanıcıları geri koyarak beş bin kez örnekledik.','Güven aralığının birimini vurgula. 255 kişi var.')
note('yol','Şimdi ilk beş filmimize dönelim. Ucuz Roman’ın listede nasıl yükseldiğini izleyeceğiz. Önce hangi filmler yarışacak, sonra bunlar hangi sıraya girecek, en son da beş seçimin kaçı listede temsil edilecek?')
note('hibrit','Herkesin puan ölçeği farklı. Ortalamanız üçse dört yıldız artı bir, dört buçuksa eksi yarım demek. Kişi ortalamasını çıkarıp film sütunlarının kosinüsünü aldık. Ucuz Roman ile Dövüş Kulübü’nü birlikte puanlayan 24 bin 568 kişi var. Parazit ile Ucuz Roman’da sayı kırka düşüyor. Bu durumda puan ağırlığı kırk bölü yüz kırk. Kalan ağırlığı dörtte bir ölçekli Genome benzerliğine veriyoruz. Her film için en yakın elli komşuyu saklıyoruz.','Kaydırıcı 40’a gelince formüldeki n değerini göster.')
note('uzay',orig[13][1],'Koridorun noktalara dönüşmesini bekle. PCA yalnızca görselleştirmede kullanılıyor.')
note('graf',orig[14][1]+' Şimdi etkileşimlerin sırasına bakalım.','Sözü dördüncü konuşmacıya ver.')
note('egitim',orig[16][1].split(' Harun')[0]+' Şimdi sıranın etkisini kaldıralım.')
note('mimari',orig[20][1]+' Bu aşamada kapsama önemli. Hedef havuza giremezse bir sonraki modelin onu seçme şansı sıfır.','Harun sıralama ile devam eder.')
note('denge',orig[23][1]+' Peki bu karar kaç isabete mal oldu?',orig[23][2])
note('deney','İlk ağ kaçırırsa ne olur diye sormuştuk. 434 denemede hiçbir hedef havuza girmedi. 651 denemede hedef vardı ama ilk ona çıkamadı. Geriye 1.465 isabet, yani yüzde 57,45 kaldı. Bu, herkese popüler filmleri vermekten 20,51 yüzde puan daha yüksek. Önceki sürümden fark 4,08 puan. Güven aralığı sıfırın üzerinde. Hem havuz hem sıralayıcı değiştiği için kazancı tek bir modele yazamıyoruz.')
note('ablasyon','Aynı adayları tutup sıralayıcıyı bazı özellikleri çıkararak yeniden eğittik. MiniLM özetlerini çıkarınca isabet 1,96 yüzde puan yükseldi. LightGCN’i çıkarınca farkın aralığı sıfırı içerdi. Ayrı bir deneyde yirmi sinir ağı adayını SASRec ve HSTU arasında paylaştırdık. İsabet 1,18 puan arttı ama belirsizlik sürüyor. İkinci ağı eklemedik. Aynı kullanıcılarla seçenekler denediğimiz için yeni bir grupta doğrulama gerekiyor.','HSTU deneyi aday havuzunu değiştiriyor. Tablodaki satırlardan ayrı tut.')
note('kesif','Mavi hapla mevcut listeyi koruyoruz. Kırmızıyla son sırada daha az bilinen bir filme şans veriyoruz. En çok puanlanan 132 film, önerilerin yaklaşık yüzde kırkını kaplıyor. Son iki sırayı dengeleyince toplamda 245 farklı film daha gösterdik. İki isabet kaybettik. Keşif için ilk dokuzu koruyup yirminci sıraya kadar baktık. Bu kez 155 film daha kazanıp yirmi isabet kaybettik.')
note('harita','Başta Wrapped’den söz etmiştik. Burada beş filmin ortak etiketlerini gösteriyoruz. Her nokta bir film. 1.128 boyutu görselleştirmek için üçe indirdik. Testi özgün uzayda yaptık. Saklı beğeni profile rastgele bir filmden daha mı yakın? Yüzde 85 oranında evet. Rakibi aynı kişinin dört yıldızın altında puanladığı filmlerden seçince oran yüzde 63’e indi. Bu, üç tema başlığını doğrulamaz. Ölçtüğümüz şey profilin iki film arasında ayrım yapabilmesi.', 'Rastgele rakipte 255, puanlı rakipte 233 uygun kişi var.',orig[36][3])
note('degisim','Ağırlıkları, film vektörlerini ve ağaçları HTML içine koyduk. Şu anda JavaScript bu listeleri çevrimdışı hesaplıyor. İlk çekilişteki 255 profilde Python ve tarayıcı aynı sıralamayı üretti. Başta aklınızda tuttuğunuz film burada mı? Beş filmi ters sırada verince on öneri de yerini koruyor. Peki sadece Baba’yı Komşum Totoro ile değiştirsek kaç film kalır?<br><br>Üç film kaldı, yedi yeni film geldi. Artık ilk sırada Yürüyen Şato var.','Sorudan sonra bir kez ilerle. İkinci liste açılır. Bir sonraki ilerleme canlı denemeye geçer.')
note('demo','Şimdi sıra sizde. Salondan beş farklı film alalım. Herkes sevdiği bir film söylesin. Bakalım liste bunlardan hangilerini temsil edecek? Sonuçlar gelince, beklemediğiniz ama izlemek istediğiniz bir film varsa el kaldırın.','D ile aç. Beş filmi seçip listeyi göster. Sunuma dön düğmesiyle geri gel, ileriyle kapanışa geç. Süre daralırsa bu sahneyi doğrudan geç.','Çevrimdışı Perde · 14.529 filmlik katalog')
note('son','Bu sonuçlar kısa geçmişli bir grubun kayıtlarına dayanıyor. Sırada gerçek izleyicilerle memnuniyeti ölçmek var.<br><br>Biz sevdiğimiz filmleri mi seçiyoruz, yoksa bize gösterilen filmleri sevmeyi mi öğreniyoruz?<br><br>Teşekkür ederiz.','Son soruyu salona bırak.')
def change(key,x,y):
 assert x in slides[key],(key,x)
 slides[key]=slides[key].replace(x,y,1)
def guide(key,text,after='</h2>'):
 change(key,after,after+'<div class="guide">'+text+'</div>')
change('bes','II. Perde &nbsp; / &nbsp; Beş filmden bir modele','I. Perde &nbsp; / &nbsp; Yeni kullanıcı · Soğuk başlangıç')
guide('bes','Geçmiş yok. Beş beğeninin sırası önemsiz. <b>Hangi on filmi seçerdiniz?</b>')
change('amazon','Bir kitap aldınız.<br><em>Ya ikincisi?</em>','Bir kitabın <em>en yakın komşusu</em>')
change('amazon','İki kitabı da alan 2 kişi var.<br>Her kitabı toplam 3 kişi aldı.','Ürünleri satın alanlara göre eşleştiriyoruz. Her kitabı üç kişi aldı. İkisini de alan iki kişi var.')
change('amazon','Item-to-Item Collaborative Filtering','Item-to-Item Collaborative Filtering · Perde’de film tabanlı KNN')
guide('prize','<b>Matris ayrıştırma</b> kullanıcı ve film için gizli özellikler öğrenir.<br>Kazanan ekip birden fazla modelin tahminini birleştirdi.')
change('youtube','Deep Neural Networks for YouTube Recommendations','2016 makalesi · Deep Neural Networks for YouTube Recommendations')
guide('youtube','İki ağın görevini ayırıyoruz. <b>Sıralayıcı sadece havuza girenleri görür.</b>')
change('aglar','Öneri sistemleri','Üç sinir ağı')
change('aglar','Öz dikkat','Öz dikkatle sıradaki film')
change('aglar','Çizge komşuları','Kullanıcı ve film bağları')
guide('aglar','SASRec ve HSTU dizilerden öğrenir. <b>LightGCN</b> ortak beğenileri çizge üzerinde taşır.')
change('kayit','24,6 milyon puan','24,6 milyon kullanıcı puanı')
change('kayit','1.128 etiket','1.128 etiketin uygunluğu')
change('kayit','+1.357 film','+1.357 güncel film')
guide('kayit','MovieLens’te her satır bir <b>kullanıcı, film, puan ve zaman</b> kaydıdır.')
change('zaman','3.295.435 çiftte zaman damgası aynı.','3.295.435 çift aynı anda kaydedildi. Puan saati izleme sırasını kanıtlamıyor.')
guide('zaman','<b>İlk eğitim</b> &nbsp; 72 eğitim · 8 doğrulama · 20 test<br><b>Beş film deneyi</b> &nbsp; Ağırlıklar aynı. Tarih kullanmıyoruz.','</small>')
change('sinav','Kısa geçmişli kullanıcılar · Aynı veri kaynağı · Tarih kullanılmadı','Kişi başına 10 deneme ilişkili. Güven aralığı için 5.000 kez kişileri eşleşik örnekledik.')
guide('sinav','<b>Hit@10</b> ilk onda en az bir isabet arar. &nbsp; <b>NDCG@10</b> üst sıralardaki isabeti ödüllendirir.')
change('yol','III. Perde &nbsp; / &nbsp; Perde’nin kararları','II. Perde &nbsp; / &nbsp; Adaydan listeye')
guide('yol','Aynı beş seçimle bir filmin izini sürelim. <b>Havuza nasıl girdi, hangi sinyallerle yükseldi?</b>')
change('hibrit','01 &nbsp; / &nbsp; Aday üretimi','01 &nbsp; / &nbsp; Hibrit KNN · Düzeltilmiş kosinüs')
change('hibrit','Ortak puanlara <em>ne kadar güvenelim?</em>','İki film <em>ne kadar yakın?</em>')
change('hibrit','Ucuz Roman ile Dövüş Kulübü’nü 24.568 kişi, Ucuz Roman ile Parazit’i yalnızca 40 kişi birlikte puanladı.','Kişi ortalamasını çıkarıp film sütunlarının kosinüsünü alıyoruz. Ortak puan azaldıkça Tag Genome’a daha çok ağırlık veriyoruz.')
change('hibrit','Puan ağırlığına göre değişen bağlantılar','Ucuz Roman × Dövüş Kulübü · 24.568 kişi')
change('uzay','02 &nbsp; / &nbsp; Temsil öğrenme','02 &nbsp; / &nbsp; Metin vektörleri · ONNX Runtime')
change('sasrec','SASRec sıradaki filmi tahmin etmeyi öğrenir. Seçimlerin tarihini bilmediğimiz için 5! = 120 dizilişin son durumlarını ortalıyoruz.','Öz dikkat, önceki filmlere verilen ağırlıkları öğrenir. Maske geleceği gizler. Son film değişince dikkat de değişir.')
change('egitim','Kayıp azalırken','Kayıp düşerken')
guide('egitim','AdamW ile çapraz entropiyi azalttık. <b>En yüksek doğrulama NDCG@10</b> değerine sahip turu seçtik.')
change('perm','Son durum vektörlerinin ortalamasını alıyoruz.','Her dizilişi SASRec’e veriyoruz. Son durum vektörlerini ortalayınca tıklama sırasının etkisi kayboluyor.')
change('sirala','06 &nbsp; / &nbsp; LightGBM','06 &nbsp; / &nbsp; LightGBM · LambdaRank')
change('sirala','LambdaRank, aynı profildeki adayları 34 özellikle karşılaştırır. Sıralama hatası üst sıraları daha çok etkiliyorsa öğrenme adımı büyür.','Her profil bir grup. Aday başına 34 özellik var. Eğitimde sonraki beğenilere 1, kalanlara 0 verdik. LambdaRank, yer değişiminin NDCG’ye etkisine göre hatayı ağırlıklandırır.')
change('deney','Hit@10 &nbsp; / &nbsp; En az bir saklı beğeni','III. Perde &nbsp; / &nbsp; 2.550 deneme · Sırasız değerlendirme')
guide('deney','Sadece popüler filmlerle <b>%36,94</b> isabet. Perde ile <b>%57,45</b>. Fark 20,51 yüzde puan.')
change('ablasyon','Hangi özellik <em>gerçekten işe yarıyor?</em>','Hangi özellik <em>katkı sağladı?</em>')
change('ablasyon','23.238 eğitim grubu · 220 ağaç · Farklar yüzde puan · Keşif amaçlı karşılaştırmalar','MiniLM çıkarılınca +1,96 puan. Ayrı havuz deneyinde HSTU +1,18 puan [−0,24 … +2,59]. Yeni grupla doğrulama gerekli.')
change('kesif','v3 reveal','v3')
change('kesif','Beşlinin temsilini koruyarak ilk 20’den daha az puanlanmış bir film seçiyoruz.', 'İlk 20’den, beşlinin temsilini koruyan ve daha az puanlanmış bir film seçiyoruz.')
change('kesif','Popüler %1’in payı','İlk %1’in payı')
change('kesif','Farklı film','Film sayısı')
change('kesif','</h2>', '</h2><div class="paths"><span>8 + 2’yi koru</span><span>Keşfe yer aç</span></div>')
change('kesif','Seyirci kararı','Keşif deneyi')
change('kesif','<div class="before">Daha çok film keşfetmek için kaç isabetten vazgeçerdiniz?</div>','')
guide('kesif','En popüler 132 filmin payı %40,16’dan %37,27’ye indi.<br><b>155 farklı film daha</b> gösterdik, 20 isabet kaybettik.','</span></div></div></div>')
change('harita','Perde &nbsp; / &nbsp; Sinema portreniz','Tag Genome &nbsp; / &nbsp; 1.128 boyuttan 3’e')
guide('harita','Saklı beğeni profile daha mı yakın?<br>Rastgele rakibe karşı <b>%85,37</b><br>4 yıldız altı rakibe karşı <b>%62,88</b>','<small id="legend"></small>')
change('degisim','Canlı çıkarım &nbsp; / &nbsp; Tarayıcıda','Canlı çıkarım &nbsp; / &nbsp; Python ve JavaScript · İlk çekilişte 255 / 255 aynı liste')
change('acilis','Hibrit film öneri sisteminin mimarisi','Beş filmden on öneriye')
change('graf','6,95 milyon beğeniden bir çizge kurduk.','En az 4 yıldız alan 6,95 milyon bağlantı kurduk.')
change('yol','Aynı beş seçimle bir filmin izini sürelim.','KNN puanının %52’si Dövüş Kulübü’nden, kalanı Baba’dan.')
change('zaman','İlk eğitim','100 kayıt örneği')
change('sinav','5 girdi · Ortalama 6,58 saklı beğeni','5 rastgele girdi · Ort. 6,58 saklı beğeni')
change('aglar','Hangi bilgiden','Sinir ağları nasıl')
change('aglar','öğreniyorlar?', 'öğreniyor?')
change('egitim','Kayıp düşerken','Kayıp düşerken')
change('uzay','Aynı filmler,','Aynı filmler,')
change('son','Teşekkür ederiz.','Kısa geçmişli 255 kişi · Çevrimdışı test<br>Gerçek izleyici memnuniyeti henüz ölçülmedi.')
change('son','</p>','</p><button class="link" id="limits">Deneyin sınırları ↗</button>')
change('demo','Canlı model doğrulaması','Canlı deneme &nbsp; / &nbsp; Salondan beş film')
change('demo','<h2>Perde</h2>','<h2>Sıra <em>sizde.</em></h2>')
change('demo','Kendi beş filminizi seçin. Sinema portrenizi görün.','Beş film seçelim. İlk onda hangi seçimler karşılık bulacak?')
change('demo','Perde’yi aç','Perde’yi dene &nbsp; · &nbsp; D')
change('demo','III  /  Canlı gösterim','III  /  Perde’yi dene')
def clock(t):return f'{t//60:02d}:{t%60:02d}'
talk=[];cards=[];elapsed=0
md=['# Perde · Beş filmden on öneriye','27 sahne · 13:30 anlatım + 1:00 canlı deneme · 4 konuşmacı','İleri için sağ ok veya Page Down. 25. sahnede bir ek ileriyle sonucu açın. F tam ekran, B bölümler, N ekrana yansıyan notlar, D uygulama, M hareket.']
plan=json.loads((r/'reels.json').read_text())
credits=[]
for j,(key,sec) in enumerate(zip(order,times,strict=True),1):
 who='Harun' if j<3 or j>=18 else '2. konuşmacı' if j<=6 else '3. konuşmacı' if j<=13 else '4. konuşmacı'
 act='I' if j<=6 else 'II' if j<=19 else 'III'
 slides[key]=re.sub('data-name="I+  /','data-name="'+act+'  /',slides[key])
 title=f'{j:02} · '+re.search('data-name="(.*?)"',slides[key])[1]
 time=clock(elapsed)+' – '+clock(elapsed+sec)+' · '+who
 elapsed+=sec
 _,body,cue,ref=texts[key]
 talk.append([time,body,cue,ref])
 md.extend(['## '+title,time,body.replace('<br>','\n'),'> '+cue,'*'+ref+'*'])
 cards.append(f'<article data-who="{who}"><div>{time}</div><h2>{title}</h2><p>{body}</p><aside>{cue}</aside><small>{ref}</small></article>')
 for x in plan:
  if x['key']==key:credits.append(f"{j:02} · {x['label']} · {x['start']} sn → {round(x['start']+x['length'],2)} sn · "+('Döngü' if x['kind']=='loop' else 'Filmden vektörlere'))
 if key=='youtube':credits.append('05 · The Matrix · Canlı kod yağmuru')
assert elapsed==870
(v/'Perde-Senaryo-v7.md').write_text('\n\n'.join(md+['## Görüntü planı']+credits))
prova=(v/'Perde-Prova-v3.html').read_text()
(v/'Perde-Prova-v7.html').write_text(prova[:prova.index('<article')].replace('19:16','14:30')+''.join(cards)+'</html>')
(a/'konusma.js').write_text('const talk='+json.dumps(talk,ensure_ascii=False)+raw[end:])
archive=''.join(s for k,s in slides.items() if k not in order and k in ('demo','yeni','quiz','sistem','dagitim','etki','veri','portre','puan','pop','kontrol'))
page=page[:page.index('<main>')]+'<main>'+''.join(slides[k] for k in order)+'</main><div hidden id="archive">'+archive+'</div>'+page.split('</main>')[1]
page=page.replace('<!--BUNDLE-->',''.join('<script type="application/octet-stream" id="footage-'+x['key']+'">'+base64.b64encode((r/(x['key']+'.mp4')).read_bytes()).decode()+'</script>' for x in plan)+'<!--BUNDLE-->')
(site/'sunum.html').write_text(page)
js=(w/'perde/sunum.js').read_text().replace('all("section")','all("main > section")').replace('go(sections.indexOf(el("demo")))','el("launch").click()').replace('  enter(s);\n','  enter(s);\n  projection.show(s); digitalRain();\n')
js=js[:js.index('el("limits").onclick')] + (src/'limits.js').read_text() + js[js.index('el("fullBtn").onclick'):]
js=js.replace('Sayılar, etiket ortalamasının aştığı rastgele beşli sayısıdır (10.000 içinde). Ayrıntılar için etiketi seçin.', 'Etiket ortalamasının geçtiği beşli sayısı · 10.000 örnek')
js=js.replace('    tune(24568);','    s.querySelector("figcaption span").textContent="Ucuz Roman × Dövüş Kulübü · 24.568 kişi"; tune(24568);').replace('() => tune(40)','() => {tune(40);s.querySelector("figcaption span").textContent="Ucuz Roman × Parazit · 40 kişi"}')
js=js.replace('panel("Kaynaklar ve katkılar", sources)','panel("Kaynaklar ve katkılar", '+json.dumps('<p>PerdeVideolar · Sessiz kesitler</p><p>'+'<br>'.join(credits)+'</p>')+' +sources)')
js=js.replace('\ngo(0);','\nconst reels='+json.dumps(plan)+';\n'+(old/'motion.js').read_text()+'\n'+(old/'matrix.js').read_text()+'\ngo(0);')
(a/'sunum.js').write_text(js)
(a/'sunum.css').write_text('\n'.join(p.read_text() for p in [w/'perde/sunum.css',old/'motion.css',src/'stage.css']))
sunum.SITE=site
sunum.package(w/'Perde.html',v/'Perde-Sunum-v7.html')
