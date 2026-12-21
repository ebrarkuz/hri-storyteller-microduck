# Deney ekranı (`screen/`)

İki bölümlü yerel site (internete çıkmaz):

- **Deneyci bölümü** (`/`): yeni deney başlatma, katılımcı listesi, her katılımcının
  cevapları ve kamera (MediaPipe) sonuçları, hareketli–hareketsiz karşılaştırması.
- **Katılımcı oturumu** (`/session`): videoları plandaki sırayla oynatır, soruları ve anketi
  gösterir, cevapları kaydeder.

Kamera programını (`perception.logger`, Musab) site kendisi aynı kodla başlatır ve oturum bitince
kapatır; ayrı terminal gerekmez. Ek paket gerekmez, repodaki `.venv` yeterli.

## Deney günü

Tek terminal, repo kökünde (gün boyunca açık kalabilir):
```powershell
.\.venv\Scripts\python.exe -m screen.server --open
```

Chrome'da `http://127.0.0.1:8780` açılır (şifre yok; site yalnızca bu bilgisayardan açılabilir).
Her katılımcı için:

1. "Yeni deney başlat" → kodu (P01), grubu (G1–G4) ve deneyciyi seçin.
2. **Kamerayı başlat** → birkaç saniye sonra "Kamera açık (P01), yüz görünüyor" yazısını görün.
3. "Oturumu başlat" → ekran tam ekrana geçer, katılımcıya bırakın.
4. Akış (`ANKET.md`): onam → demografik → kalibrasyon (ses kontrolü) videosu → 1. hikâye → 20 sn geriye sayma (ara görev, ses işaretiyle biter) → 13 soru (12 + ana fikir; sıra soruları sonda, ana fikir en sonda; soru ve şık sırası katılımcıya göre karışık) → zihinsel çaba (1–9) ve ilgi (1–7) → robot anketi ("turuncu robot (Pıtır)") + kontrol → 1 dk mola → 2. hikâye → aynı adımlar → kapanış (tercih, neden, hikâyeyi daha önce duydu mu, ses/görüntü sorunu, çalışmanın amacı tahmini) → teşekkür ve çalışmanın amacı.
   "Atla" düğmesi kalibrasyon videosunda 15 sn, molada 5 sn sonra çıkar. Hikâye videoları atlanamaz.
5. Bitince kamera kendiliğinden kapanır. "Deneyci bölümüne dön" → sonuçlar listede.

Kamera açılmazsa ekranda kamera programının çıktısı görünür (çoğunlukla kamerayı başka bir program
kullanıyordur). Programın tam çıktısı: `data/logs/<kod>_<saat>.txt`.

## Sonuçlar

- **Katılımcılar:** her kayıt bir satır; hareketli ve hareketsiz videodaki doğru sayısı, canlılık,
  sevimlilik, ekrana bakma oranı, tercih, kamera kaydı ve uyarılar (kod küçük harfli, kamera kaydı
  yok, video oturumdan sonra değişmiş…). Satıra tıklayınca:
- **Katılımcı sayfası:** demografik bilgiler, her video için saniye saniye ekrana bakma grafiği
  (Pıtır'ın hareket ettiği anlar gri, soruların sorduğu anlar ✓/✗), soru soru cevaplar ve süreler,
  Godspeed maddeleri.
- **Hareketli – hareketsiz:** katılımcı başına iki koşul, testler, video boyunca ortalama ekrana bakma,
  tercih, soru soru doğru oranı. Yalnızca `P` ile başlayan ve tamamlanmış kayıtlar (Musab'ın analizi
  gibi); deneme kayıtları bir kutucukla eklenebilir.

Kamera ölçümleri ve testler Musab'ın `analysis.attention` (`measure`, `compare`) ve
`perception.core.remove_blinks` fonksiyonlarıyla hesaplanır. Jest anları Ebrar'ın
`simulation/out/X_gestures.csv`, soru anları `story_X_words.json` dosyalarından okunur.
Cevap kaydı kamera kaydıyla önce koda, kod tutmazsa başlama saatine göre eşleştirilir.

Deneme için veriyi ayrı bir klasörden okumak: `--data <klasör>` (kamera programı yine repodaki
`data/` klasörüne yazar).

Katılımcı çekilmek isterse: **Ctrl+Shift+Q** (o ana kadarki cevaplar "aborted" olarak kaydedilir).
Kalibrasyon başarısız olursa ekran deneyciye "tekrarla / kamerasız devam" sorar.

## Gruplar

| Grup | 1. izlenen | 2. izlenen |
|---|---|---|
| G1 | A hareketsiz | B hareketli |
| G2 | A hareketli | B hareketsiz |
| G3 | B hareketsiz | A hareketli |
| G4 | B hareketli | A hareketsiz |

Her deneyci 8 katılımcısından her gruba 2 kişi koyar.

## Kayıtlar

`data/responses/<kod>_<tarih_saat>.json` ve `.csv` (her sayfadan ve her hikâye sorusundan sonra
güncellenir; `data/` git'e gitmez).

**Veri kaybına karşı:**
- Ekran her kaydın bir kopyasını tarayıcıda da tutar. Sunucuya ulaşılamazsa ekranın altında kırmızı
  uyarı çıkar ve kayıt 5 sn'de bir yeniden denenir; sunucu dönünce kendiliğinden gider. Sekme o sırada
  kapandıysa kopya bir sonraki "Yeni deney" sayfasında gönderilir.
- Katılımcılar sayfasındaki **Veri** sütunu bitmiş her oturumu kontrol eder: bütün hikâye soruları,
  çaba/ilgi, Godspeed, kontrol ve kapanış soruları, kalibrasyon, iki videonun kamera kaydı ve yüzün
  görünme oranı. Eksik varsa `✗ N eksik` yazar; katılımcı sayfasında ne eksik olduğu listelenir.
- Bütün veri yalnızca bu bilgisayarın `data/` klasöründedir: her deney gününün sonunda `data/`
  klasörünü bir USB belleğe ya da okul hesabındaki bir klasöre kopyalayın.
CSV'de her cevap bir satırdır: `block` = consent / demographics / distraction / quiz / effort / godspeed / control / closing. Quiz satırlarında `response_index` JSON'daki şık numarasıdır (karıştırmadan bağımsız), `shown_position` ekranda gösterilen sıradır; `category` = soru tipi (hareket / hareketsiz / neden / sira / anafikir), `kategori` ve `jest` hareket anı sorularında doludur.
Hikâye sorularında `correct` (1/0), `category` (hareket / hareketsiz), `order` (gösterilme sırası) ve
`rt_ms` (cevap süresi) vardır. Godspeed'de `category` = animacy / likeability, puan 1–5 (sol = 1).
`time` sütunu UTC'dir.

Soru sırası her katılımcıda farklıdır ama aynı kodla tekrar açılırsa aynı çıkar.

**Bütün katılımcıların özeti:**
```powershell
.\.venv\Scripts\python.exe -m screen.summary
```
Her katılımcı ve hikâye için doğru sayısı (hareket / hareketsiz an), canlılık, sevimlilik,
kontrol soruları ve tercih tek tabloda görünür; aynı tablo `data/responses/ozet.csv` dosyasına
yazılır (Excel). Kamera kaydı olmayan ya da kodu küçük harfli katılımcılar için uyarı verir.

## Metinler

Ekrandaki bütün metinler `screen/content.json` içindedir (onam, demografik, Godspeed, kapanış).
Kod açmadan oradan düzenlenir. Deney başladıktan sonra değiştirmeyin.
Hikâye soruları Ebrar'ın `simulation/stories/story_X_questions.json` dosyalarından okunur.
Videolar `simulation/out/` klasöründen gelir (`moving` = kamera programına `gesture` olarak gider).
