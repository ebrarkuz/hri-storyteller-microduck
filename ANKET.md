# Grup 18 — Anket ve ölçümler (v4)

Her katılımcı iki hikâyeyi (biri hareketli, biri hareketsiz Pıtır ile) izler. Her hikâyeden sonra aynı ölçümler yapılır. Bir oturum yaklaşık 22 dakika sürer.

## Ne ölçüyoruz

| Ölçüm | Nasıl | Hangi soruya cevap verir |
|---|---|---|
| Hareketle gösterilen bilgiyi hatırlama | 3 çoktan seçmeli (hareket anı) | Hareket, gösterdiği bilgiyi hatırlatıyor mu? (H1a) |
| Hareketsiz anlardaki bilgiyi hatırlama | 5 çoktan seçmeli (hareketsiz an) | Hareket diğer bilgiden dikkati dağıtıyor mu? (H1b) |
| Hikâyeyi anlama | 2 çoktan seçmeli (neden-sonuç) | Hareket anlamayı da etkiliyor mu? (keşifsel) |
| Olayların sırası | 2 çoktan seçmeli | Hareketler olayları akılda bölümlere ayırıyor mu? (keşifsel) |
| Toplam hatırlama | 12 sorunun doğru yüzdesi | Ana sonuç (H1) |
| Ana fikir | 1 çoktan seçmeli (her hikâyenin sonunda) | Hikâyenin bütününü anlama (keşifsel, toplam 12'ye girmez) |
| Zihinsel çaba | 1 madde, 1–9 | Hareket fazladan yük getiriyor mu? |
| İlgi | 1 madde, 1–7 | Hareket hikâyeyi daha ilgi çekici yapıyor mu? |
| Robot algısı | Godspeed canlılık (6) + sevimlilik (5), 1–5 | H3 |
| Kontrol | 2 madde, 1–5 | Katılımcılar Pıtır'ın hareketini fark etti mi? |
| Kamera | Ekrana bakma oranı, başka yere bakma sayısı, hareket anlarında ekrana bakma | H2a/H2b (ankette değil, kamera ölçüyor) |

**Hareket anı ve hareketsiz an sorularının farkı:** Hareket anı sorusunun cevabını Pıtır o anda hareketle gösterir, anlatıcı da söyler. Hareketsiz an sorusunun cevabı Pıtır dururken sadece seste geçer; ekrandaki her hareketten (iki robotun jestleri, top, sahne geçişi) en az 1 sn uzakta (gerçek seslendirmeyle `make_questions.py` doğruladı). İki hikâyede her soru türünden aynı sayıda var. Hareket anı soruları en belirgin üç hareketi sorar; jest kategorileri iki hikâyede aynı: baş, vücut, bacak.

## Oturum akışı

1. Karşılama, onam formu, demografik sorular
2. Kalibrasyon videosu (hikâyesiz, ~30 sn), ses ayarı
3. 1. hikâye
4. Hikâye soruları (12 + ana fikir)
5. Zihinsel çaba + ilgi
6. Robot anketi (Godspeed) + kontrol soruları
7. Kısa mola
8. 2. hikâye, ardından 4–6. adımlar tekrar
9. Kapanış soruları ve çalışmanın amacının anlatılması

## Bölüm 0 — Demografik sorular (oturum başında, bir kez)

- Yaş aralığı: 18–24 / 25–34 / 35–44 / 45–54 / 55–64 / 65+
- Cinsiyet: Kadın / Erkek / Belirtmek istemiyorum
- Eğitim: İlkokul / Ortaokul / Lise / Üniversite / Lisansüstü
- Daha önce bir robotla (fiziksel veya ekranda) etkileşime girdiniz mi? Hiç / Birkaç kez / Sık sık
- Gözlük veya lens kullanıyor musunuz? Evet / Hayır *(kamera verisinin kalitesini yorumlamak için)*

## Bölüm 1 — Hikâye soruları

Uygulama notları:
- Sorular her katılımcıda karışık sırayla gelir; **sıra soruları diğerlerinden sonra**, **ana fikir sorusu en sonda** gelir (önce gelirlerse diğer soruların cevabını hatırlatabilirler).
- Şıkların sırası her katılımcıda karışık gelir (ekran kaydında hem gösterilen sıra hem JSON'daki şık numarası tutulur). Sıra sorularında şıklar karışabilir, ama şıkların içindeki olayların sırası değişmez.
- "Bilmiyorum" şıkkı yok. Emin olmasa da en yakın şıkkı seçmesi istenir.
- Katılımcının gördüğü ekranda ✔ işareti, soru türü ve jest adı **yoktur**; bunlar sadece ekip içindir.

- Hareketsiz videoda **hiçbir robot hareket etmez** (Pıtır da Bulut da), top da her sette yerinde durur. Soru metinleri "Pıtır" der; robot anketi "turuncu robot (Pıtır)" der.

### Hikâye A — Pıtır'ın İlk Dansı

*Göl kıyısı: S1 yuva (sabah) → S2 büyük çınar (öğle) → S3 ay ışığı şenliği (akşam). Ana fikir: ilk seferde yapamazsak pes etmeyip yeniden denemeliyiz.*

**1. Pıtır "Ben hiç dans etmedim ki" derken ne yaptı?**  
*Hareket anı* · jest: `bas_hayir` · an: 27.7–28.7 sn

- A) Gözlerini kapattı
- B) Başını iki yana salladı  ✔
- C) Yuvasına geri girdi
- D) Ayağını yere vurdu

**2. Pıtır dansı ilk kez denediğinde ne yaptı?**  
*Hareket anı* · jest: `donme` · an: 37.7–38.6 sn

- A) Yerinde hızla döndü  ✔
- B) Takla attı
- C) Tek ayağının üstünde durdu
- D) Yere uzandı

**3. Bulut "Şimdi sıra sende" deyince Pıtır ne yaptı?**  
*Hareket anı* · jest: `yurume_ileri` · an: 99.9–100.7 sn

- A) Bulut'un arkasına saklandı
- B) Gözlerini kapatıp bekledi
- C) Sayarak üç adım ileri yürüdü  ✔
- D) Tek ayağının üstünde durdu

**4. Tosbağa Teyze'ye göre şenlik saat kaçta başlayacaktı?**  
*Hareketsiz an* · en yakın hareket: `heyecan`, 2.8 sn uzakta · an: 20.2–20.7 sn

- A) Saat yedide
- B) Saat sekizde  ✔
- C) Saat dokuzda
- D) Saat onda

**5. Tosbağa Teyze'ye göre dansın sırrı neydi?**  
*Hareketsiz an* · en yakın hareket: `donme`, 1.1 sn uzakta · an: 34.2–35.3 sn

- A) Hızlı dönmek
- B) Çok pratik yapmak
- C) Önce müziğin ritmini dinlemek  ✔
- D) Başkalarını taklit etmek

**6. Başı döndükten sonra Pıtır ne yapmaya karar verdi?**  
*Hareketsiz an* · en yakın hareket: `cut:S2`, 2.0 sn uzakta · an: 57.0–58.0 sn

- A) Şenliğe gitmemeye
- B) Ona dans öğretecek bir arkadaş bulmaya  ✔
- C) Bütün gün tek başına çalışmaya
- D) Tosbağa Teyze'den ders almaya

**7. Bulut dans etmeyi neye benzetti?**  
*Hareketsiz an* · en yakın hareket: `uzgun (arkadas)`, 2.2 sn uzakta · an: 77.4–78.2 sn

- A) Yüzmeye
- B) Şarkı söylemeye
- C) Uçmaya
- D) Top oynamaya  ✔

**8. Bulut, Pıtır'a adım atarken ne yapmasını söyledi?**  
*Hareketsiz an* · en yakın hareket: `dans (arkadas)`, 1.8 sn uzakta · an: 95.0–96.2 sn

- A) İçinden bir, iki, üç diye saymasını  ✔
- B) Gözlerini kapatmasını
- C) Müziği yüksek sesle söylemesini
- D) Kendisinin arkasından yürümesini

**9. Şenlikte Pıtır'ın başı neden dönmedi?**  
*Neden-sonuç* · an: 160.9–162.1 sn

- A) Bu kez hiç dönmediği için
- B) Bulut onu tuttuğu için
- C) Müzik çok yavaş olduğu için
- D) Ritmi dinleyerek dans ettiği için  ✔

**10. Bulut, Pıtır'a neden topa vurmasını söyledi?**  
*Neden-sonuç* · an: 104.9–105.7 sn

- A) Topa ritimle vurmanın dansın ritmini öğreteceğini düşündüğü için  ✔
- B) Şenlikte top oyunu da olacağı için
- C) Kendisi dans etmekten yorulduğu için
- D) Pıtır top oynamayı çok sevdiği için

**11. Olaylar hikâyede hangi sırayla oldu?**  
*Olay sırası*

- A) Başı döndü → Şenlik haberi geldi → Bulut'la çalıştı → Şenlikte dans etti
- B) Şenlik haberi geldi → Başı döndü → Bulut'la çalıştı → Şenlikte dans etti  ✔
- C) Şenlik haberi geldi → Bulut'la çalıştı → Başı döndü → Şenlikte dans etti
- D) Bulut'la çalıştı → Şenlik haberi geldi → Başı döndü → Şenlikte dans etti

**12. Bulut'la çalışırken olaylar hangi sırayla oldu?**  
*Olay sırası*

- A) Pıtır üç adım yürüdü → Bulut dans etti → Pıtır topa vurdu
- B) Pıtır topa vurdu → Pıtır üç adım yürüdü → Bulut dans etti
- C) Bulut dans etti → Pıtır üç adım yürüdü → Pıtır topa vurdu  ✔
- D) Bulut dans etti → Pıtır topa vurdu → Pıtır üç adım yürüdü

**13. Bu hikâyenin ana fikri nedir?**  
*Ana fikir (ayrı raporlanır, toplam 12'ye girmez)*

- A) Bir şeyi ilk seferde yapamazsak pes etmeyip yeniden denemeliyiz  ✔
- B) Hızlı olan her zaman kazanır
- C) Yeni şeyler denemek tehlikelidir, bildiğimizi yapmalıyız
- D) Büyüklerin her sözü dinlenmez

### Hikâye B — Pıtır ve Kırmızı Top

*Orman: S4 açıklık (sabah) → S5 Bulut'un küçük evi (öğle) → S6 kamp ateşi (akşam). Ana fikir: paylaşınca oyun da mutluluk da büyür.*

**1. "Bu top artık benim!" dedikten sonra Pıtır topla ne yaptı?**  
*Hareket anı* · jest: `tekme_sol` · an: 31.9–32.8 sn

- A) Topu çalıların arasına sakladı
- B) Topu gagasına alıp taşıdı
- C) Topu Bulut'a götürdü
- D) Ayağıyla vurup uzaklara yolladı  ✔

**2. Pıtır topun üstündeki notu hatırlarken ne yaptı?**  
*Hareket anı* · jest: `kafa_egme` · an: 102.2–103.0 sn

- A) Gözlerini kapadı
- B) Takla attı
- C) Merakla başını yana eğdi  ✔
- D) Ayağını yere vurdu

**3. Pıtır, Bulut'tan nasıl özür diledi?**  
*Hareket anı* · jest: `selam_arkadas` · an: 106.0–107.0 sn

- A) Ona sarılarak
- B) Ona dönüp eğilerek  ✔
- C) Ona çiçek vererek
- D) Ona şarkı söyleyerek

**4. Topun üstündeki notta ne yazıyordu?**  
*Hareketsiz an* · en yakın hareket: `heyecan`, 1.2 sn uzakta · an: 23.6–24.6 sn

- A) Bu top, en hızlı koşanındır
- B) Bu top, orman halkınındır
- C) Bu top, paylaşmayı bilenlerindir  ✔
- D) Bu top, Bulut'undur

**5. Tek başına oynarken Pıtır ne düşündü?**  
*Hareketsiz an* · en yakın hareket: `oturma`, 2.3 sn uzakta · an: 51.9–53.1 sn

- A) Topun çok ağır olduğunu
- B) Eve dönmesi gerektiğini
- C) Çok acıktığını
- D) Oyunu birlikte oynayacak kimsesi olmadığını  ✔

**6. Pıtır, Bulut'un evine geldiğinde Bulut ne yapıyordu?**  
*Hareketsiz an* · en yakın hareket: `heyecan (arkadas)`, 1.3 sn uzakta · an: 81.3–82.4 sn

- A) Tek başına durmuş, kuşları dinliyordu  ✔
- B) Topla oynuyordu
- C) Bahçeyi suluyordu
- D) Uyuyordu

**7. Bulut topu görünce Pıtır'a ne sordu?**  
*Hareketsiz an* · en yakın hareket: `bas_hayir`, 1.7 sn uzakta · an: 87.9–88.8 sn

- A) Topu nereden bulduğunu
- B) Kendisinin de oynayıp oynayamayacağını  ✔
- C) Topun kimin olduğunu
- D) Akşam kamp ateşine gelip gelmeyeceğini

**8. Akşam ateşin yanındaki sepette kaç ballı çörek vardı?**  
*Hareketsiz an* · en yakın hareket: `dans`, 1.2 sn uzakta · an: 148.5–149.2 sn

- A) Dört
- B) Beş
- C) Altı  ✔
- D) Sekiz

**9. Pıtır neden Bulut'tan özür dilemeye karar verdi?**  
*Neden-sonuç* · an: 103.2–104.5 sn

- A) Bulut'u üzdüğünü görüp topun üstündeki notu hatırladığı için  ✔
- B) Bulut ona kızdığı için
- C) Topunu kaybettiği için
- D) Bulut'un annesi öyle istediği için

**10. Hikâyenin sonunda Pıtır neden mutluydu?**  
*Neden-sonuç* · an: 182.7–183.6 sn

- A) Paylaşınca oyunun daha güzel olduğunu öğrendiği için  ✔
- B) Topu geri aldığı için
- C) Dans yarışmasını kazandığı için
- D) Çok çörek yediği için

**11. Olaylar hikâyede hangi sırayla oldu?**  
*Olay sırası*

- A) Bulut'a hayır dedi → Topu buldu → Özür diledi → Çörekleri paylaştılar
- B) Topu buldu → Özür diledi → Bulut'a hayır dedi → Çörekleri paylaştılar
- C) Topu buldu → Bulut'a hayır dedi → Özür diledi → Çörekleri paylaştılar  ✔
- D) Topu buldu → Bulut'a hayır dedi → Çörekleri paylaştılar → Özür diledi

**12. Bulut'un evinin önünde olaylar hangi sırayla oldu?**  
*Olay sırası*

- A) Bulut'un gözleri doldu → Bulut oynamak istedi → Pıtır topu Bulut'a doğru yuvarladı
- B) Bulut oynamak istedi → Bulut'un gözleri doldu → Pıtır topu Bulut'a doğru yuvarladı  ✔
- C) Pıtır topu Bulut'a doğru yuvarladı → Bulut oynamak istedi → Bulut'un gözleri doldu
- D) Bulut oynamak istedi → Pıtır topu Bulut'a doğru yuvarladı → Bulut'un gözleri doldu

**13. Bu hikâyenin ana fikri nedir?**  
*Ana fikir (ayrı raporlanır, toplam 12'ye girmez)*

- A) Paylaşınca oyun da mutluluk da büyür  ✔
- B) Bulduğumuz şeyi hemen saklamalıyız
- C) Tek başına oynamak en eğlencelisidir
- D) Notları okumak zaman kaybıdır

## Bölüm 2 — Zihinsel çaba ve ilgi (her hikâyeden sonra)

**Bu hikâyeyi takip etmek için ne kadar zihinsel çaba harcadınız?**
1 = Çok çok az çaba … 5 = Ne az ne çok … 9 = Çok çok fazla çaba

**Bu hikâyeyi dinlemek ne kadar ilginizi çekti?**
1 = Hiç ilgimi çekmedi … 7 = Çok ilgimi çekti

## Bölüm 3 — Robot anketi (her hikâyeden sonra)

Yönerge: *"Aşağıdaki soruları hikâyedeki **turuncu robot (Pıtır)** için cevaplayın. Her satırda robotu en iyi anlatan noktayı işaretleyin."*

**Canlılık (Godspeed – Animacy)**

| 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|
| Ölü | | | | Canlı |
| Durgun | | | | Hayat dolu |
| Mekanik | | | | Organik |
| Yapay | | | | Gerçekçi |
| Tepkisiz | | | | Etkileşimli |
| İlgisiz | | | | Duyarlı |

**Sevimlilik (Godspeed – Likeability)**

| 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|
| Sevmedim | | | | Sevdim |
| Düşmanca | | | | Arkadaşça |
| Kaba | | | | Nazik |
| Hoş değil | | | | Hoş |
| Berbat | | | | Güzel |

Bu Türkçe ifadeler taslaktır. Proposal'daki plana göre başka biri İngilizceye geri çevirip orijinal maddelerle karşılaştırmalı. Analizde her ölçek için ortalama ve Cronbach α raporlanır.

## Bölüm 4 — Kontrol soruları

**Her hikâyeden sonra:** Turuncu robot (Pıtır) hikâye boyunca ne kadar hareket etti?
1 = Hiç hareket etmedi … 5 = Çok fazla hareket etti

**Sadece hareketli hikâyeden sonra:** Pıtır'ın hareketleri anlatılanlarla uyumluydu.
1 = Kesinlikle katılmıyorum … 5 = Kesinlikle katılıyorum

## Bölüm 5 — Kapanış (oturum sonunda, bir kez)

1. Hangi anlatımı daha çok beğendiniz? 1. hikâye / 2. hikâye / Fark yoktu
2. Neden? *(açık uçlu, isteğe bağlı)*
3. Bu hikâyelerden birini daha önce duymuş muydunuz? Evet / Hayır *(evet ise o hikâyenin verisi ayrıca incelenir)*
4. Hikâyeleri dinlerken ses ya da görüntüyle ilgili bir sorun yaşadınız mı? Evet (açıklayın) / Hayır
5. Sizce bu çalışma neyi ölçmeye çalışıyordu? *(açık uçlu; hipotezi tahmin eden katılımcıları belirlemek için)*

Ardından deneyci çalışmanın amacını anlatır ve soruları cevaplar.

## Analizde nasıl kullanılır

- **H1:** Toplam doğru yüzdesi (12 soru; ana fikir sorusu hariç), hareketli ve hareketsiz koşul karşılaştırılır (eşleştirilmiş t-testi ya da Wilcoxon).
- **H1a / H1b:** Soru düzeyinde lojistik karma model: `dogru ~ kosul × tip + hikaye + sira + (1|katilimci) + (1|soru)`. Ana karşılaştırma hareket anı ve hareketsiz an soruları; neden-sonuç ve sıra soruları ayrıca, keşifsel olarak raporlanır.
- **Zihinsel çaba ve ilgi:** Koşullar arasında eşleştirilmiş test (keşifsel).
- **H3:** Godspeed canlılık ve sevimlilik ortalamaları, eşleştirilmiş test.

## Senaryo değişikliklerinin özeti (v3 → v4)

- **Hikâye B yeni bir dünyada:** göl yerine orman açıklığı (S4), değirmen yerine Bulut'un küçük evi (S5), piknik yerine kamp ateşi (S6, alacakaranlık). Hikâye A göl kıyısında kaldı.
- İki hikâye arasında ortak cümle kalmadı; jestler aynı ama her biri farklı bir olayın içinde geçiyor.
- İki hikâyede Pıtır'ın 22 jesti ve Bulut'un 7 jesti türüne göre birebir aynı. Sahne olayları da aynı: 2 sahne geçişi, 2 top (pas verilen top doğrudan Bulut'a gider).
- Her hikâyeye bilgi taşıyan hareketsiz bölümler eklendi ("Bir süre ikisi de sessizce durdu.", "Açıklıkta yalnızca rüzgârın sesi duyuluyordu." gibi).
- Yanlış şıklar videoda görünen hiçbir hareketle çakışmıyor; hiçbir doğru cevap diğer hikâyede doğru cevap ya da şık değil.
- Hareketsiz video düzeltildi: artık Bulut da hareket etmiyor, top yuvarlanmıyor.
- Gerçek süre (edge-tts, +35 %): A 184,4 sn, B 189,5 sn video. Pıtır hikâyenin ~%58'inde hareket ediyor.
- Metnin söyleyip videonun göstermediği yerlere hareket eklendi: Pıtır ortadaki sahneye yürüyerek gelir (A: çınar ağacına, B: Bulut'un evine), oturup kalkar (A: şenlikte sırasını beklerken, B: ormanda dinlenirken), sonda Bulut da oturup yer. Hareket karşılığı olmayan cümleler ("topu kovaladı", "Bulut oturmuş … ayağa kalktı") yeniden yazıldı.
- Hareket anı soruları 5'ten 3'e indirildi (baş, vücut, bacak).
- Sayı soruları eklendi (yalnızca sesle verilen, robotun durduğu anda): A'da şenliğin saati ("saat sekizde", "hangi haberi verdi?" sorusunun yerine), B'de sepetteki çörek sayısı ("altı ballı çörek", "sepette ne vardı?" sorusunun yerine).
- Hareketli videoya gaga eklendi: konuşan robotun gagası kendi repliklerinde hece hece açılır, gülerken ve yerken de hareket eder. Hareketsiz videoda gaga kapalı. Gaga jest sayılmaz (teklifte de jest + gaga birlikte manipülasyondur); bu yüzden bazı hareketsiz an soruları bir robotun konuştuğu ana denk gelir: A 6, 7, 8 ve B 7.
- Zamanlama doğrulandı: 6 hareket anı sorusunun hepsi bir Pıtır jestinin penceresinde, 10 hareketsiz an sorusunun hepsi her hareketten ≥ 1 sn uzakta (en yakını 1,1 sn).
