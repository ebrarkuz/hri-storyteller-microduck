# Rapor notları

Raporu yazarken göz önünde bulunduracağımız kararlar ve proposal'dan farklar.
Rapor teslimi: 30 Aralık 23:59. Son güncelleme: 21 Aralık 2026.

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
