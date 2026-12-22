# Rapor notları

Raporu yazarken göz önünde bulunduracağımız kararlar ve proposal'dan farklar.
Rapor teslimi: 30 Aralık 23:59. Son güncelleme: 22 Aralık 2026.

## 1. Soru dağılımı (karar verildi)

Her hikâyede 13 soru var. **Sorular değiştirilmeyecek**, analizde şöyle gruplanacak
(iki hikâyede de aynı):

| Analiz grubu | Sorular | Sayı | Nerede kullanılıyor |
|---|---|---|---|
| Jestli | 1–3 (hareket) + 9–10 (neden) | 5 | H1a, H1 |
| Jestsiz | 4–8 (hareketsiz) | 5 | H1b, H1 |
| Sıra | 11–12 | 2 | H1 (ayrıca keşifsel) |
| Ana fikir | 13 | 1 | Ayrı, keşifsel; toplama girmez |

H1 toplam puanı 12 soru üzerinden (ana fikir hariç).

### Neden 3 + 2 = 5 jestli soru?

- **Proposal'ın ölçütü zamanlama:** "jest sırasında söylenen bilgi". İki hikâyedeki
  "neden" sorularının cevabı da Pıtır hareket ederken söyleniyor (video zaman
  çizelgesinden kontrol edildi).
- **Proposal'daki yapı korunuyor:** yarısı jestli, yarısı jestsiz (5 + 5).
- **3 soru çok azdı:** H1a ana hipotezlerden biri. 3 soruda puan yalnızca 0–3 olur,
  tek soru puanı 33 puan oynatır; 5 soruda 20 puan.
- Eşit sayı testler için zorunlu değil (H1a ve H1b ayrı sınanıyor), ama iki sonuç
  benzer hassasiyetle ölçülmüş olur.

### Raporda belirtilecek sınırlar

- "Neden" sorularında jest cevabı **göstermiyor**, yalnızca aynı anda oluyor. Bu yüzden
  yalnız 3 hareket sorusunun sonucu da keşifsel olarak ayrıca raporlanacak.
- A hikâyesindeki iki "neden" cevabı jest sürerken söyleniyor, ama jestin
  başlangıcından 3 sn'den sonra. Sorular için ölçüt "jest sırasında"; −1/+3 sn
  penceresi ekrana bakma ölçümü için. İkisi raporda ayrı ayrı yazılacak.
- Jestli ve jestsiz sorular içerik olarak farklı (eylem/neden ve ayrıntı). Her soru
  grubu koşullar arasında kendi içinde karşılaştırıldığı için bu, H1a ve H1b'yi
  yanlı hâle getirmez, ama iki grubun puanları birbiriyle doğrudan kıyaslanmamalı.

### Sıra sorusu nedir?

Olayların hangi sırayla olduğunu sorar. Hikâyenin akışının akılda kalıp kalmadığını
ölçer. Proposal'da yok, keşifsel. Belli bir ana bağlı olmadığı için jestli/jestsiz
gruba girmez. Ekranda diğer sorulardan sonra sorulur, çünkü şıklardaki olaylar öteki
soruların cevabını hatırlatabilir.

### Kodda yapılacak (henüz yapılmadı)

Sonuç sayfası (`screen/results.py`) ve özet tablosu (`screen/summary.py`) jestli puanı
şu an yalnız 3 hareket sorusundan hesaplıyor; 5 soruya çıkarılacak. `ANKET.md`'deki
açıklama da buna göre güncellenecek.

## 2. Ara görev (karar verildi, ekrana eklendi)

Proposal'daki matematik görevi yerine, her videodan sonra sorulardan önce katılımcı
**20 saniye boyunca yüksek sesle geriye sayar**. Görev ekranda gösterilir.

- **Amaç:** hikâyenin sonunun akılda tekrar edilip kolayca hatırlanmasını engellemek.
- **Akış:** video biter → görev ekranı → "Saymaya başla" → 20 sn geri sayım → ses
  işareti → sorular.
- **Sabit:** bütün katılımcılarda aynı; ekran süreyi kendisi tutar.
  - 1. videodan sonra 100'den geriye üçer üçer.
  - 2. videodan sonra 90'dan geriye üçer üçer.
- Cevaplar (sayma) kaydedilmez, puanlanmaz; yalnız görevin yapıldığı saat kaydedilir.
- Deneyci katılımcının gerçekten saydığını duymalı.
- **Mola:** iki hikâye arasındaki mola en çok 1 dk; katılımcı 5 sn sonra atlayabilir.
  Gerçekte kullanılan süre kayda geçer (`break_s`); raporda ortalaması yazılacak.
- **Raporda:** "Matematik görevi yerine, her videodan sonra 20 saniyelik sözlü geriye
  sayma görevi (üçer üçer) kullanılmıştır."

## 3. Arkadaş robot ve top (karar verildi: videolar değişmeyecek)

Hareketli videoda Pıtır'ın yanında arkadaş robot ve top da hareket ediyor; hareketsiz
videoda hiçbir şey kıpırdamıyor.

- **Neden sorun değil:** arkadaş da bir robot, koşul yine "robot jestleri var / yok".
  Jestsiz sorular bütün hareketlerden en az 1 sn uzakta, H1b etkilenmiyor.
- **Raporda:** "Jest koşulunda sahne hikâyeyi canlandırır (iki robot ve top); statik
  koşulda hiçbir şey hareket etmez."
- **Sınırlılık:** etki yalnız anlatılan robotun (Pıtır) jestlerine bağlanamaz.

## 4. Jestlerin üretimi

- **Proposal:** eklemler elle tanımlanan açılarla doğrudan sürülecek, fizik ve denge yok.
- **Şu an:** jestlerin zamanlaması ve biçimi yine elle tasarlandı (`simulation/gestures.py`),
  ama komutlar Microduck'ın hazır eğitilmiş politikalarına (ONNX) veriliyor; eklemleri
  politika, fizik simülasyonunda dengede kalarak hareket ettiriyor. Yeni eğitim yapılmadı.
- **Deneye etkisi yok:** videolar önceden üretildi, herkes aynı hareketleri görüyor.
- **Raporda:** "Jestler elle tasarlanan komut dizileri olarak tanımlanmış ve Microduck'ın
  önceden eğitilmiş hareket politikalarıyla fizik simülasyonunda uygulanmıştır."
- Neden bu yola geçildiğini Ebrar ekleyecek.

## 5. Ekrana bakma ölçümü (karar verildi: baş + göz)

- **Proposal:** yüz görünüyor ve baş yönü eşik içinde.
- **Şu an:** ayrıca gözler yana ya da aşağı kaymamış ve kapalı değil; 0,4 sn'den kısa
  göz kırpma sayılmıyor.
- **Neden:** baş ekrana dönükken gözler başka yerde olabilir (örneğin kucaktaki telefon).
- **Ek olarak raporlanacak:** proposal'daki yalnız baş ölçümü de hesaplanıyor
  (`results/sessions.csv`, `screen_ratio_head`); koşul karşılaştırması henüz yapılmıyor.
- **Sınırlılık:** web kamerasıyla bakış yönü kabaca ölçülür, göz izleme cihazı değildir.
- **Kural:** eşikler deney başladıktan sonra değiştirilmeyecek.

### Doğrulama (yalnız Musab'ın verisi)

- Yalnız baş yönü: kare uyumu %71,0. Göz eklenince %92,7, göz kırpma filtresiyle %96,3.
- Eşikler aynı veri üzerinde seçildi, bu yüzden bu oranlar iyimser.
- Göz sağa/sola kaydığında uyum daha düşük (yaklaşık %78).
- Ebrar ve Zümral'ın doğrulama kayıtları henüz alınmadı.

## 6. Henüz değerlendirilmeyen fark


| Proposal / plan | Şu anki hâl | Gerekçe / raporda not |
|---|---|---|
| Onam kâğıtta imzalanır | Ekranda onay kutusu | Etik onayla uyumu kontrol edilecek. |

## 7. Açık işler (deneyden / rapordan önce)

- [x] Onam metnine (ekran) gülümsemenin ölçüldüğü ve verinin silinmesinin istenebileceği eklendi.
- [ ] Kâğıt onam formu (etik başvuruya göre); formda da aynı iki cümle olacak.
- [ ] Her katılımcıya kodu söylenecek ya da yazılı verilecek (silme isteği için).
- [ ] `stimuli/timeline_*.json` güncellenecek (`make_timelines` şu an hata veriyor).
- [ ] Ekrana bakma ölçümü deney düzeninde tekrar denenecek.
- [ ] Deneycinin okuyacağı yazılı metin hazırlanacak.
- [ ] Godspeed çevirileri geri çeviriyle kontrol edilecek.
- [ ] Karışık modeller, Holm–Bonferroni ve Cronbach α analizi yazılacak.
- [ ] Dikkat çekme demosu (yalnız sunum için).

Gülümseme skoru keşifsel ölçüm olarak raporlanacak; duygu ya da keyif olarak
yorumlanmayacak.

## 8. Sonuçlar (22 Aralık 2026)

Yalnız toplu değerler burada. Katılımcı bazlı tablolar (`results/`) katılımcı verisi sayıldığı
için git'e girmiyor.

### Veri
- 24 katılımcı, 21–22 Aralık 2026; her grupta (G1–G4) 6 kişi. Deneyci: Ebrar 13, Zümral 10, Musab 1.
- 48 video, hepsi sonuna kadar izlendi; eksik cevap yok.
- **Kamera analizinden çıkan:** P03 (1. videoda yüz %72 göründü, eşik %80). Kamera analizi 23 kişi,
  diğer analizler 24 kişi.
- **Kod düzeltmesi:** Musab'ın oturumu yanlışlıkla `P16` koduyla alınmış (Zümral'ın P16'sı ile
  çakışıyordu). Dosya adları ve içindeki kod `P17` olarak düzeltildi (grup sırası G1 ile uyumlu).
- **Kalibrasyon:** 40 sn'lik videonun 22/24 katılımcıda ortalama 21 sn'sinde atlanmış
  ("Atla" 15 sn sonra açılıyor). Referans duruş yine yüzlerce kareden alındı.
- **Ses geri bildirimi:** bir katılımcı sesin çok yapay olduğunu, biri konuşmanın çok hızlı
  olduğunu yazdı (sınırlılık).

### Yöntem
Eşleşmiş karşılaştırma, iki yönlü, α = 0,05. Farkların normalliği Shapiro–Wilk ile sınanır;
normalse eşleşmiş t, değilse Wilcoxon. Ortalama fark, %95 güven aralığı ve dz verilir.
İkincil altı test (H1a, H1b, H2a, H2b, H3 canlılık, H3 sevimlilik) Holm–Bonferroni ile düzeltilir.
Jestli soru = 3 hareket + 2 neden sorusu (5), jestsiz soru = 5 (bkz. Bölüm 1).

### Sonuç tablosu (hareketsiz → hareketli)

| Test | Hareketsiz | Hareketli | Fark [%95 GA] | dz | Test | Ham p | Holm p |
|---|---|---|---|---|---|---|---|
| **H1** toplam doğru (12) | 9,67 | 10,46 | +0,79 [−0,03; 1,62] | 0,40 | Wilcoxon | **0,066** | (tek doğrulayıcı test) |
| H1a jestli sorular (5) | 4,08 | 4,58 | +0,50 [0,02; 0,98] | 0,44 | Wilcoxon | 0,049 | 0,131 |
| H1b jestsiz sorular (5) | 4,04 | 4,17 | +0,13 [−0,44; 0,69] | 0,09 | t | 0,649 | 0,649 |
| H2a ekrana bakma, hikâye (n=23) | %77,7 | %86,4 | +8,7 puan [0,8; 16,6] | 0,47 | t | 0,033 | 0,131 |
| H2b jest çevresinde ekrana bakma (n=23) | %78,0 | %86,8 | +8,8 puan [0,8; 16,8] | 0,48 | t | 0,033 | 0,131 |
| H3 canlılık (1–5) | 2,38 | 3,03 | +0,65 [0,23; 1,07] | 0,65 | t | 0,004 | **0,024** |
| H3 sevimlilik (1–5) | 3,26 | 3,74 | +0,48 [0,15; 0,82] | 0,62 | t | 0,006 | **0,031** |
| Hareket kontrolü (1–5) | 2,04 | 3,75 | +1,71 [1,02; 2,40] | 1,05 | t | <0,001 | — |

Keşifsel (Holm ailesinde değil): başka yere bakma sayısı 5,6 → 2,9 (Wilcoxon, ham p = 0,018);
ilgi 3,46 → 4,13 (t, ham p = 0,036); zihinsel çaba 4,42 → 4,50 (p = 0,98); sıra soruları
1,54 → 1,71 (p = 0,157); gülümseme skoru 0,065 → 0,077 (n=23, p = 0,21).
Tercih: 18 kişi hareketli, 2 hareketsiz, 4 "fark yok". Yalnız 3 hareket sorusuyla: 2,13 → 2,58 (p = 0,052).

### Yorum
- **H1 doğrulanmadı** (p = 0,066). Yön beklentiyle uyumlu, etki orta büyüklükte, ama güven aralığı sıfırı
  içeriyor. "Olumlu eğilim, zayıf kanıt" diye yazılacak; "neredeyse anlamlı" denmeyecek.
- **Holm sonrası yalnız H3 (canlılık ve sevimlilik) anlamlı.** H1a, H2a, H2b ham p'de 0,05 altında,
  düzeltmeden sonra değil.
- Hareket kontrolü güçlü: manipülasyon fark edildi.
- H2b ile H2a birbirine çok yakın: jest pencereleri (−1…+3 sn, 22 jest) videonun %45'ini kapsıyor.
- **Olası nedenler:** soru puanlarında tavan etkisi (12 üzerinden yaklaşık 10), küçük örneklem
  (24 kişiyle dz ≈ 0,6 civarı güvenle yakalanır), ekrana bakma ölçümünde gürültü, iki hikâyenin
  farklı olması (hikâye ve sıra etkisi henüz modellenmedi).

### Ekrana bakma ölçümünün duyarlılığı
Aynı yönde, p değeri 0,02–0,06 arasında değişiyor:
- Yalnız baş yönü (proposal'ın ölçüsü), n=23: %89,0 → %93,8, Wilcoxon p = 0,062.
- Yalnız baş, P20 çıkarılınca (n=22): p = 0,017.
- Göz + baş, P19 ve P20 çıkarılınca (n=21): %83,1 → %92,3, p = 0,036.
P19 ve P20'nin düşük değerleri baş/göz kalibrasyondan kaydığı için ölçüm hatası olabilir. Ana analiz
planlandığı gibi tüm uygun katılımcılarla yapıldı; çıkarmalar yalnız duyarlılık analizi.

### Henüz yapılmayanlar
- Doğrusal karışık model (hikâye ve sıra etkisi) ve soru düzeyinde lojistik model (`statsmodels`
  kurulu değil).
- Cronbach α, Godspeed çevirisi için.
- Jest çevresindeki ekrana bakmanın doğruluğu yordayıp yordamadığı (keşifsel).
