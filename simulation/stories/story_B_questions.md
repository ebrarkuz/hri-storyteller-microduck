# Hikâye B — soru taslağı

Otomatik üretildi (`story/make_questions.py`). Kaynak: `story_B_questions.json`. Zamanlar **videonun** zaman çizgisine göredir (baştaki 1 sn sessizlik dahil); hareket penceresi = jest başlangıcı −1 sn … +3 sn.

**Dağılım:** 10 hareket anı / 0 hareketsiz an

### 1. Kırmızı top yuvarlanarak gelince Pıtır ne yaptı?

- A) Topun üstüne oturdu
- B) Eğilip topa dikkatle baktı  ✔
- C) Korkup geri kaçtı
- D) Topa gagasıyla vurdu

Doğru cevap: **B** · Tür: **hareket** · Geçtiği an: **13.5–14.4 sn** ("eğilip topa dikkatle") · `yere_bakma` jesti penceresinde

### 2. Pıtır topa ilk kez hangi ayağıyla vurdu?

- A) Sol ayağıyla  ✔
- B) Sağ ayağıyla
- C) Gagasıyla
- D) İki ayağıyla birden

Doğru cevap: **A** · Tür: **hareket** · Geçtiği an: **21.1–21.6 sn** ("sol ayağıyla") · `tekme_sol` jesti penceresinde

### 3. Topa vurduktan sonra Pıtır keyifle ne yaptı?

- A) Yere uzandı
- B) Yerinde bir tur döndü  ✔
- C) Göle koştu
- D) Gökyüzüne baktı

Doğru cevap: **B** · Tür: **hareket** · Geçtiği an: **26.3–26.9 sn** ("yerinde bir tur") · `donme` jesti penceresinde

### 4. Bulut oynamak isteyince Pıtır ona nasıl karşılık verdi?

- A) Başını evet der gibi salladı
- B) Başını iki yana salladı  ✔
- C) Eğilip selam verdi
- D) Yerinde döndü

Doğru cevap: **B** · Tür: **hareket** · Geçtiği an: **50.4–51.0 sn** ("başını iki yana") · `bas_hayir` jesti penceresinde

### 5. Bulut'un gözleri dolunca Pıtır nasıl düşündü?

- A) Merakla başını yana yatırarak  ✔
- B) Gözlerini kapatarak
- C) Yere oturarak
- D) Ağaca yaslanarak

Doğru cevap: **A** · Tür: **hareket** · Geçtiği an: **59.0–59.8 sn** ("Merakla başını yana") · `sasirma` jesti penceresinde

### 6. Pıtır topu Bulut'a hangi ayağıyla vurdu?

- A) Sol ayağıyla
- B) Sağ ayağıyla  ✔
- C) Gagasıyla
- D) Topu yuvarlayarak verdi

Doğru cevap: **B** · Tür: **hareket** · Geçtiği an: **71.8–72.4 sn** ("sağ ayağıyla") · `tekme_sag` jesti penceresinde

### 7. Bulut dans ederken Pıtır ona katılmak için ne yaptı?

- A) Üç adım ileri yürüdü  ✔
- B) İki tur döndü
- C) Zıpladı
- D) Oturup alkışladı

Doğru cevap: **A** · Tür: **hareket** · Geçtiği an: **89.1–89.6 sn** ("üç adım ileri") · `yurume_ileri` jesti penceresinde

### 8. Piknikte dansın en sonunda Pıtır ve Bulut ne yaptılar?

- A) Eğilip selam verdiler
- B) Fırıl fırıl bir tur döndüler  ✔
- C) Yere oturdular
- D) Göle atladılar

Doğru cevap: **B** · Tür: **hareket** · Geçtiği an: **112.5–113.1 sn** ("bir tur döndüler") · `dans` jesti penceresinde

### 9. Pıtır ördeklere nasıl teşekkür etti?

- A) Başını sallayarak
- B) Eğilerek  ✔
- C) Kıpır kıpır olarak
- D) Yerinde dönerek

Doğru cevap: **B** · Tür: **hareket** · Geçtiği an: **119.9–120.7 sn** ("eğilerek ördeklere") · `egilme` jesti penceresinde

### 10. Pıtır örtünün üstüne oturunca ne yaptı?

- A) Çöreğini Bulut'la paylaştı  ✔
- B) Uyudu
- C) Topunu sakladı
- D) Şarkı söyledi

Doğru cevap: **A** · Tür: **hareket** · Geçtiği an: **123.9–124.4 sn** ("çöreğini Bulut'la") · `yemek` jesti penceresinde

## Zaman çizelgesi

Pıtır jestleri yalnızca *hareketli* videoda; arkadaş jestleri ve sahne olayları **iki videoda da** var.

| olay | robot | başlangıç | bitiş | pencere | tetikleyici |
|---|---|---|---|---|---|
| giris | pitir | 0.0 | 7.5 | -1.0–3.0 | (video basi) |
| yukari_bakma | pitir | 8.3 | 11.3 | 7.3–11.3 | serin havasını içine |
| nesne: rollin | dünya | 10.6 | 10.6 | — | yuvarlanarak geldi |
| yere_bakma | pitir | 13.2 | 16.2 | 12.2–16.2 | eğilip topa dikkatle |
| heyecan | pitir | 17.5 | 19.9 | 16.5–20.5 | Sevinçle kıpır kıpır |
| tekme_sol | pitir | 20.8 | 25.3 | 19.8–23.8 | sol ayağıyla |
| donme | pitir | 26.0 | 32.5 | 25.0–29.0 | yerinde bir tur |
| uzgun | pitir | 33.1 | 36.3 | 32.1–36.1 | Başını önüne eğdi |
| sahne geçişi → S2 | dünya | 38.6 | 40.0 | — | Öğle vakti |
| etrafa_bakma | pitir | 41.9 | 45.5 | 40.9–44.9 | ve etrafına bakındı |
| heyecan | friend | 47.5 | 49.9 | — | çok heveslendi |
| bas_hayir | pitir | 50.1 | 52.3 | 49.1–53.1 | başını iki yana |
| uzgun | friend | 53.6 | 56.8 | — | gözleri doldu |
| sasirma | pitir | 56.1 | 58.1 | 55.1–59.1 | görünce çok şaşırdı |
| kafa_egme | pitir | 58.7 | 60.9 | 57.7–61.7 | Merakla başını yana |
| selam_arkadas | pitir | 63.7 | 66.9 | 62.7–66.7 | eğilip selam verdi |
| bak_ve_salla | friend | 65.4 | 68.4 | — | eğilip selam verdi |
| nesne: rollin | dünya | 68.1 | 68.1 | — | topu yere bıraktı |
| tekme_sag | pitir | 71.5 | 76.0 | 70.5–74.5 | sağ ayağıyla |
| bas_sallama | pitir | 76.7 | 78.9 | 75.7–79.7 | Pıtır başını salladı |
| dans | friend | 80.8 | 92.8 | — | olduğu yerde dans |
| egilme | pitir | 85.4 | 87.9 | 84.4–88.4 | Pıtır öne eğildi |
| yurume_ileri | pitir | 88.8 | 98.3 | 87.8–91.8 | üç adım ileri yürüdü |
| sahne geçişi → S3 | dünya | 98.6 | 100.0 | — | Akşam olunca |
| yere_bakma | pitir | 103.0 | 106.0 | 102.0–106.0 | örtüye bakıp |
| dans | friend | 106.5 | 118.5 | — | birlikte dans etmeye |
| dans | pitir | 106.5 | 118.5 | 105.5–109.5 | birlikte dans etmeye |
| egilme | pitir | 119.6 | 122.1 | 118.6–122.6 | eğilerek ördeklere |
| yemek | pitir | 122.4 | 133.4 | 121.4–125.4 | örtünün üstüne oturdu |
| bak_ve_salla | friend | 127.2 | 130.2 | — | örtünün üstüne oturdu |
| yukari_bakma | pitir | 134.0 | 137.0 | 133.0–137.0 | gökyüzüne baktı |
| bas_sallama | pitir | 137.5 | 139.7 | 136.5–140.5 | başını sallayıp |
| heyecan | pitir | 142.4 | 144.8 | 141.4–145.4 | sevinçle kıpırdandı |
