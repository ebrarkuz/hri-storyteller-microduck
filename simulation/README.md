# Storytelling Microduck — deney videoları (v4)

Microduck'ın MuJoCo simülasyonunda, hazır ONNX politikalarıyla (eğitim yok, CPU)
HRI deneyi videoları üretir. Anlatıcı hikâyeyi anlatır, robot konuşmaz.

**v2 dünyası.** Göl kıyısında üç set vardır: **S1** yuva (sabah), **S2** değirmen yolu ve
büyük ağaç (öğle), **S3** göl kenarında piknik (gün batımı). Sahne geçişleri fade ile
yapılır. Gökyüzü ve ışık set ile birlikte değişir, bulutlar kayar, değirmen döner, böylece
"zaman geçiyor" hissi verilir. İkinci bir robot olan **arkadaş** (turkuaz) S2 ve S3'te
sahnededir.

**v3: hareketli hikâyeler.** Anlatım 1,5 kat hızlı (TTS +35 %, v2'de −10 %). Pıtır videonun
yaklaşık üçte ikisinde hareket halindedir (v2'de ~%25). Yeni jestler: **dans**, **sağ/sol tekme**.
Kırmızı bir **top** sahneye yuvarlanır ve Pıtır ona vurur. Bulut (arkadaş) da dans eder. Her
hikâyenin bir ana fikri vardır. Sorular hareket anlarını sorar.

**v4: iki farklı dünya, ölçücü sorular.** Hikâye A göl kıyısında kalır (S1 yuva, S2 büyük
ağaç, S3 piknik). Hikâye B artık **ormanda** geçer: **S4** orman açıklığı (sabah, top
çalıların arasından gelir), **S5** Bulut'un küçük evi (öğle; çiçekli bahçe, çit, posta kutusu),
**S6** kamp ateşi (alacakaranlık; titreyen alevler, kütükler, sepette ballı çörekler). İki hikâyede
Pıtır'ın 22 jesti ve Bulut'un 7 jesti türüne göre birebir aynıdır, ama her biri farklı bir olayın
içinde geçer. Pas verilen top artık doğrudan Bulut'a doğru yuvarlanır. Her hikâyede 13 soru
vardır: 3 hareket anı, 5 hareketsiz an, 2 neden-sonuç, 2 olay sırası, 1 ana fikir
(ayrıntı: repo kökündeki `ANKET.md`).

- **moving:** Pıtır hikâyeyi canlandırır (yürür, bakınır, üzülür, döner, selam verir, topa
  vurur, dans eder, oturup yer). Bulut da tepki verir ve dans eder; top yuvarlanıp gelir.
  **Gaga (v4):** konuşan robotun gagası kendi repliklerinde hece hece açılıp kapanır; gülerken
  hızlı hızlı, yerken her gagalamada açılır ve çiğner (`beak.py`, zamanlar `out/X_beak.csv`).
- **static (v4):** **Hiçbir robot hareket etmez**: ne Pıtır ne Bulut. İkisi de bütün video
  boyunca yerinde, ayakta dengede durur (en büyük eğim 0,6°). Top yuvarlanmaz: geçtiği her
  sette, set ekrana geldiği andan itibaren ilk konumunda (Pıtır'ın ayağının önünde) durur.

İki koşulda aynı olanlar: ses, süre (kare kare), setler ve geçişler, kamera, ışık, gökyüzü,
bulutlar, alevler. Fark: robotların bütün jestleri, gaga ve topun hareketi yalnızca moving'de
(`plan.condition_events`, `beak.Beak`); static'te gaga hep kapalı.

Tüm komutlar repo kökünden (`microduck_rl/`) çalıştırılır. Repodaki orijinal dosyalara
dokunulmaz, her şey bu klasördedir. `pyproject.toml` da değişmedi: TTS ve Whisper paketleri
`uv run --with ...` ile o komut için geçici yüklenir.

## Kurulum (yalnızca videoları yeniden üretmek için)

Bu klasör kendi başına çalışmaz: robot modeli, BAM aktüatör modeli ve
`scripts/infer_policy.py` [pollen-robotics/microduck_rl](https://github.com/pollen-robotics/microduck_rl)
reposundan gelir. Bu klasörü o reponun içine `story/` adıyla kopyalayın:

```bash
git clone https://github.com/pollen-robotics/microduck_rl
cd microduck_rl                                   # (Python 3.12 + uv gerekir)
cp -r <bu-repo>/simulation story                  # bu klasör -> microduck_rl/story
mkdir -p policies && cp story/setup/policies/* policies/   # hazır ONNX politikaları
uv run python story/setup/patch_windows.py        # yalnızca Windows: infer_policy.py'yi yamalar
uv run python story/check_outputs.py              # kurulum testi
```

Bundan sonraki tüm komutlar `microduck_rl/` kökünden çalıştırılır. microduck_rl'in kendi
dosyaları değiştirilmez (Windows yaması hariç). TTS ve Whisper paketleri
`uv run --with ...` ile o komut için geçici yüklenir.

## Klasör yapısı

```
story/   (bu repoda: simulation/)
  setup/                 kurulum: hazır ONNX politikaları + Windows yaması
  scene_world.xml        sahne (robotsuz): göl (S1-S3) + orman (S4-S6) setleri, ışıklar, kameralar, mocap süsler (bulut, değirmen, zil, fener, top)
  world.py               iki robotlu dünya: robotları MjSpec ile ekler, BAM aktüatör, her robota kendi politika durumu
  gestures.py            jest kütüphanesi (v1 ve v2 ortak)
  engine_world.py        v2 zaman çizgisi: robot olayları + dünya olayları (sahne geçişi, zil), 30 fps kareler
  engine.py              v1 zaman çizgisi + ortak MP4 yazıcı / ses ekleme
  plan.py                kelime zamanları + plan JSON -> olay zamanları (≥ 6 sn kuralı, geçiş kontrolü)
  story_render.py        ANA KOMUT: bir hikâye videosu
  beak.py                gaga zamanlaması (konuşma heceleri, gülme, yemek); yalnız moving
  dry_run.py             render etmeden tüm hikâyeyi simüle eder (~20 sn): düşme, eğim, konum hatası
  make_questions.py      soru taslağı (md) + hareket / hareketsiz an doğrulaması
  make_extras.py         calibration.mp4 + attention_*.mp4
  check_outputs.py       süre/kare kontrolü + kontrol kareleri + "jest dışında aynı sahne" kontrolü
  test_world_gestures.py v2 jest testleri (giris, selam_arkadas, yemek, yerden_alma, sahne geçişi)
  test_world.py          dünya robotu == scripts/infer_policy.py PolicyInference (gözlem farkı 4e-9)
  tts.py, align_whisper.py   geçici seslendirme / gerçek kayıt için kelime zamanları
  sim.py, scene_story.xml, test_gestures.py   v1 (tek robot, tek kamera); hâlâ çalışır
  stories/
    story_X.txt                     hikâye metni
    story_X.mp3, story_X_words.json geçici TTS + kelime zamanları
    story_X_plan.json               PLAN: setler, sahne geçişleri, top, Pıtır ve arkadaş jestleri
    story_X_questions.json / .md    soru kaynağı / otomatik taslak
    v1/, v2/, v3/                   önceki sürümlerin hikâyeleri, planları ve soruları
  out/
    A_moving.mp4  A_static.mp4  B_moving.mp4  B_static.mp4
    A_gestures.csv  B_gestures.csv   A_beak.csv  B_beak.csv (gaga aralıkları, yalnız moving)
    calibration.mp4  attention_sallama|merak|selam|heyecan.mp4
    check/   kontrol kareleri (sol = moving, sağ = static)
    tests/   jest testleri (world_*.mp4/png, world_metrics.txt; v1: metrics.txt)
```

## Komutlar (sırayla)

```bash
# 1) Geçici seslendirme (internet gerekir; iki hikâyede aynı ses ve hız)
uv run --with edge-tts python story/tts.py --story A
uv run --with edge-tts python story/tts.py --story B

# 2) Soru taslağı + hareket anı kontrolü (ses/metin/plan değişince tekrar çalıştır)
uv run python story/make_questions.py --story A
uv run python story/make_questions.py --story B

# 3) Hızlı prova: render yok, düşme ve konum kontrolü (~20 sn)
uv run python story/dry_run.py --story A --condition moving

# 4) Videolar (render ağır: kare başına ~0,25 sn, dördü paralel çalışabilir)
uv run python story/story_render.py --story A --condition moving
uv run python story/story_render.py --story A --condition static
uv run python story/story_render.py --story B --condition moving
uv run python story/story_render.py --story B --condition static

# 5) Ek videolar ve kontrol
uv run python story/make_extras.py
uv run python story/check_outputs.py
```

## Plan dosyası (`story_X_plan.json`)

```json
{"first_set": "S1", "story_object": "none", "lead_s": 0.3, "min_gap_s": 0.3,
 "world": [{"kind": "cut", "set": "S2", "trigger": "Öğle vakti", "offset": -1.5},
           {"kind": "ball", "state": "rollin", "foot": "right", "trigger": "kırmızı bir top yuvarladı", "offset": 0.8}],
 "gestures": [{"gesture": "giris", "at": 0.0},
              {"gesture": "tekme_sag", "trigger": "sağ ayağıyla"},
              {"gesture": "dans", "robot": "friend", "trigger": "birlikte dans etmeye", "offset": -0.3}]}
```

- `story_object`: `bell` / `lantern` (v2 zili/feneri) ya da `none`.
- `plates` (v4): moving videoda tabakların konumu, ör. `{"S3_pitir": [x, y], "S3_friend": [x, y]}`.
  Dans robotları birkaç cm kaydırdığı için tabak, robotun `yemek` jestine oturduğu gerçek konumun
  8,5 cm önüne konur (simülasyon deterministik, konum bir prova ile ölçülür). static'te tabaklar
  `scene_world.xml`'deki yerlerinde durur.
- `ball`: `rollin` (yandan yuvarlanıp Pıtır'ın `foot` ayağının önünde durur), `rest`, `hidden`.
  Top, Pıtır'ın o anki gerçek konumuna göre yerleşir (jestler birkaç cm kaydırır, tekme topu
  ancak eğitildiği yerde bulur). Sahne geçişinde top kaybolur.

- Pıtır jesti, tetikleyici ifadenin ilk kelimesinden `lead_s` (0,3 sn) önce başlar.
  `at` verilirse saniye olarak sabit zamanda başlar. Arkadaş jestleri ve dünya olayları
  için `offset` kullanılır (tetikleyiciye göre saniye).
- **Kurallar:** iki Pıtır jesti arası ≥ `min_gap_s` (v3: 0,3 sn; v2: 6 sn). İhlal eden jest
  atlanır, `--strict` ile hata verir. Hiçbir jest bir sahne geçişini kesemez (hata). Arkadaş jestleri ≥ 6 sn kuralından
  muaftır, ama hareketsiz an sorularının cevabının geçtiği yerden ≥ 1 sn uzak tutulur
  (`make_questions.py` bunu denetler). Aynı robotun iki jesti üst üste binemez.
- Sahne geçişi: 0,5 sn karar, 0,4 sn siyah (robotlar bu sırada yeni sete taşınır),
  0,5 sn açılır.

## Video kuralları

- 1280×720, 30 fps, H.264 + AAC. Video = 1 sn sessizlik + ses + 2,5 sn sessizlik (v3: son jest
  son kelimeden sonra biter).
- Her setin kendi sabit kamerası vardır (`cam_S1` … `cam_S6`), iki koşulda aynıdır.
- Başlangıçta kaydedilmeyen 2 sn ısınma vardır. moving'de Pıtır bu sırada sahnenin
  70 cm gerisinde bekler ve video `giris` ile başlar. static'te yerinde durur (Bulut da).
- Hareket anı penceresi = Pıtır jest başlangıcı −1 sn … +3 sn.
- "Hareketsiz" soru anı, her Pıtır penceresinden VE ekrandaki her hareketten (Pıtır'ın
  tüm jest süresi, arkadaş jesti, sahne geçişi, zilin düşüşü) en az 1 sn uzaktadır.
- Rastgelelik yoktur. Robot düşerse render, robotun adını, jesti ve saniyeyi yazarak durur.

`X_gestures.csv` sütunları: `jest_adi, robot, sahne, baslangic_sn, bitis_sn,
tetikleyici_kelime, tetikleyici_sn, pencere_basi, pencere_sonu`.

- `robot = pitir` / `friend`: yalnızca moving videoda vardır (v4); Pıtır satırlarında pencere sütunları doludur.
- `robot = dunya`: sahne geçişi (`sahne_gecisi_S2`, iki videoda da) ya da top olayıdır
  (`top_rollin`, `top_kicked`: yalnızca moving; static'te top her sette yerinde durur).

## Hikâyeler (v4)

İki hikâye artık farklı dünyalarda ve farklı olaylarla ilerler; ortak cümle yoktur. Jest
türleri ve sayıları iki hikâyede birebir aynıdır (Pıtır 22, Bulut 7; 2 sahne geçişi, 2 top).
Metnin anlattığı hareketler videoda da vardır: Pıtır ortadaki sahneye yürüyerek gelir (`giris`,
sahne geçişinde `"entrance": true`), oturup kalkar (`oturma`), sonda Bulut da oturup yer.
Her hikâyeye bilinçli olarak **hareketsiz bölümler** eklendi: hareketsiz an sorularının cevabı
Pıtır ve Bulut dururken yalnızca seste geçer. `make_questions.py` her hareket anı sorusunun bir
Pıtır jestine denk geldiğini, her hareketsiz an sorusunun da ekrandaki her hareketten (iki
robotun jestleri, top, sahne geçişi) en az 1 sn uzak olduğunu doğrular.

| | A: Pıtır'ın İlk Dansı | B: Pıtır ve Kırmızı Top |
|---|---|---|
| dünya | göl: S1 yuva → S2 büyük ağaç → S3 piknik | orman: S4 açıklık → S5 Bulut'un evi → S6 kamp ateşi |
| ana fikir | ilk seferde yapamazsak pes etmeyip yeniden denemeliyiz | paylaşınca oyun da mutluluk da büyür |
| kelime | 468 | 467 |
| TTS süresi (+35 %) | 180,2 sn | 185,3 sn |
| video | 184,4 sn | 189,5 sn |
| soru | 3 hareket + 5 hareketsiz + 2 neden + 2 sıra + 1 ana fikir | aynı |

Akış A: S1'de Pıtır dans şenliğini duyar, dans bilmediği için üzülür, sırrı dinlemeden döner
ve başı döner. S2'ye yürüyerek gelir; Bulut dans ederek adımları öğretir, Pıtır sayarak üç adım yürür, Bulut'un
yuvarladığı topa önce sağ, sonra sol ayağıyla vurur (top Bulut'a gider). S3'te ay ışığında
Pıtır çimenlere oturup sırasını bekler, birlikte dans ederler, Pıtır eğilerek teşekkür eder,
ikisi oturup mısır ekmeği gagalar.

Akış B: S4'te (orman) top çalıların arasından gelir, Pıtır notu umursamaz, topa sol ayağıyla
vurur, döner, yalnız oynamaktan sıkılır, yosunlara oturup dinlenir. S5'e (Bulut'un evi) yürüyerek gelir, topu Bulut'la paylaşmaz, Bulut
üzülür, Pıtır notu hatırlayıp özür diler ve topu sağ ayağıyla Bulut'a atar; Bulut dans eder.
S6'da (kamp ateşi) birlikte dans ederler, ateşin başında ballı çöreği paylaşırlar.

## Jest kütüphanesi (v2'de yeni olanlar kalın)

| jest | süre | not |
|---|---|---|
| **giris** | 7,5 sn | sahnenin 70 cm gerisinden yürüyerek gelir (vx 0,5 ≈ 18 cm/sn, son 15 cm yavaş), durur, yönünü düzeltir. Ölçülen hata 3 cm / 1,5° |
| **selam_arkadas** | 3,2 sn | kafayı arkadaşa çevirir (yön, robotların konumundan hesaplanır), gövdeyle eğilir |
| **bak_ve_salla** | 3,0 sn | diğer robota bakıp başını sallar (arkadaşın tepkisi) |
| **yemek** | 11 sn | sitstand ile oturur, oturur haldeyken 3 kez gagalar (gaga 146 → 96 mm), kalkar, yönünü düzeltir |
| **dans** | 12 sn | (1) gövde sağa sola sallanır, baş ritimle iner kalkar, (2) yerinde sağa sola kalça kıvırma (wz ±1,4), (3) tam tur dönüş, (4) yönünü düzeltir. İki robot aynı anda dans edebilir (jest durumu robot başına kopyalanır) |
| **tekme_sag / tekme_sol** | 4,5 sn | `ball_kick_right/left.onnx` (velstand ile aynı 61D gözlem, komut sıfır) 2 sn, sonra yön düzeltme. Ayak topa değince (ya da vuruşun tepe anında, 0,15 sn) top içe doğru 30 cm yuvarlanır |
| yerden_alma | 3,6 sn | ground-pick politikası. v2: gaga yere değdiğinde (ölçülen nokta) yerdeki zil gagaya geçer ve set değişene kadar orada kalır (yalnız moving) |
| etrafa_bakma, yere_bakma, yukari_bakma, bas_sallama, heyecan | 2,2–3,6 sn | kafa/gövde jestleri (v1'deki gibi) |
| egilme, kafa_egme, bas_hayir, sasirma, uzgun, donme, oturma, yurume_ileri, dikkat_* | | kütüphanede var; dikkat_* attention kliplerinde |

Ölçülen işaret kuralları `gestures.py` başındadır: `head_pitch +` aşağı, `head_yaw +` robotun
soluna. Velstand gövde z ve yaw komutlarını takip etmez, geri ve yana yürümeye de tepki
vermez. **Gaga:** modelde gaga eklemi yoktur. Alt gaga (jaw + jaw_soft parçaları) yalnızca
çizilen karede, yan menteşesi etrafında döndürülür (`World.set_jaw`); fizik ve politika
bundan etkilenmez. Planın `beak` bloğu kimin hangi repliği söylediğini ve gülmeleri listeler;
`yemek` jesti gagayı kendiliğinden açar.

## Neden "Pıtır sürekli yürüsün" yapılmadı

Sürekli yürüme iki deney kuralını bozar. Birincisi, hareket ve hareketsiz anlar ayrımı
(5/5 soru tasarımı): hikâyenin her anı hareket anı olurdu. İkincisi, static koşulunda
robot yürüyemez, bu yüzden iki koşul arasında sahne ve kadraj farklılaşırdı. Bunun
yerine zamanın akışı dünya tarafında, iki koşulda aynı şekilde verilir: üç set, fade
geçişler, sabah → öğle → gün batımı, kayan bulutlar ve dönen değirmen. Pıtır'ın hareketleri
de hikâyenin akışına bağlıdır: giriş, bakınma, selam, zili alma ve piknikte yemek.

## Gerçek ses kaydı gelince

1. Kelime zamanlarını çıkarın (ilk çalıştırmada ~480 MB model indirilir):
   ```bash
   uv run --with faster-whisper python story/align_whisper.py --story A --audio story/stories/kayit_A.wav --out story/stories/kayit_A_words.json
   ```
2. Soru dağılımını yeni zamanlarla kontrol edin:
   ```bash
   uv run python story/make_questions.py --story A --words story/stories/kayit_A_words.json
   ```
3. Videoları yeniden üretin:
   ```bash
   uv run python story/story_render.py --story A --condition moving --audio story/stories/kayit_A.wav --words story/stories/kayit_A_words.json
   uv run python story/story_render.py --story A --condition static --audio story/stories/kayit_A.wav --words story/stories/kayit_A_words.json
   ```

Metni değiştirirseniz, plan tetikleyicileri ve soru anchor'ları metinde birebir geçmeli.
Geçmiyorsa betik hangi ifadenin bulunamadığını söyler. Kayıt hızı farklıysa bir jest
sahne geçişiyle çakışabilir. Betik bunu hata ile bildirir, `offset` değerini ayarlayın.
