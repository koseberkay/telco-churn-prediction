# TELCO CHURN — Proje Durumu (Kalıcı Hafıza)

> Bu dosya projenin "kara kutusu"dur. Her oturumun başında önce burası okunur, her adımın sonunda "ŞU AN NEREDEYİZ?" ve "Skor Tablosu" güncellenir.

---

## 1. Veri Setinin Özeti

- **Dosya:** `telco_churn.csv`
- **Boyut:** 7.043 satır × 21 sütun (her satır = 1 müşteri)
- **Hedef değişken:** `Churn` (Yes / No) → müşteri şirketi bıraktı mı?
  - No: 5.174 (%73,5) — Yes: 1.869 (%26,5) → **dengesiz sınıf** (yaklaşık 1'e 3)
- **Görünür eksik değer:** Yok (`isnull().sum()` hepsi 0)

### Sütun grupları
| Grup | Sütunlar | Not |
|---|---|---|
| Kimlik | `customerID` | 7.043 benzersiz değer → modelde kullanılmaz, atılacak |
| Demografik | `gender`, `SeniorCitizen`, `Partner`, `Dependents` | `SeniorCitizen` zaten 0/1 sayısal, diğerleri Yes/No metin |
| Hizmetler | `PhoneService`, `MultipleLines`, `InternetService`, `OnlineSecurity`, `OnlineBackup`, `DeviceProtection`, `TechSupport`, `StreamingTV`, `StreamingMovies` | Çoğu 3 kategorili: Yes / No / "No internet service" (veya "No phone service") |
| Sözleşme & Ödeme | `Contract`, `PaperlessBilling`, `PaymentMethod` | `Contract` 3, `PaymentMethod` 4 kategori |
| Sayısal | `tenure` (0–72 ay), `MonthlyCharges` (18,25–118,75), `TotalCharges` | |

### Röntgende göze çarpan şüpheler (EDA'da doğrulanacak)
1. **`TotalCharges` metin (str) olarak okunmuş** — aslında sayı olmalı. Muhtemelen içinde boşluk `" "` gibi gizli eksik değerler var (`isnull()` bunları yakalamaz). `tenure`'un minimumu 0 → yeni gelen, henüz fatura ödememiş müşteriler olabilir.
2. **"No internet service" / "No phone service"** değerleri aslında "No" ile aynı bilgiyi mi taşıyor, yoksa ayrı tutulmalı mı? → Encoding adımında karar verilecek.
3. **Sınıf dengesizliği (%26,5 churn)** → Accuracy tek başına yanıltıcı olur; Recall / F1 / ROC-AUC izlenmeli.

---

## 2. İş Problemi

Bir telekom şirketi, aboneliğini iptal etmeye **yatkın** müşterileri önceden tespit etmek istiyor. Böylece pazarlama ekibi bu müşterilere indirim / kampanya / destek sunarak onları elde tutabilir.

- **Model tipi:** İkili sınıflandırma (Churn = Yes / No)
- **İş açısından kritik hata:** Gidecek bir müşteriyi "kalır" diye kaçırmak (False Negative) genelde, kalacak birine gereksiz kampanya teklif etmekten (False Positive) daha pahalıdır → **Recall (churn sınıfı için)** öncelikli metrik adayıdır.
- **İkincil hedef:** Churn'ü hangi faktörlerin tetiklediğini açıklayabilmek (yorumlanabilirlik).

---

## 3. Yol Haritası

| # | Adım | Durum |
|---|---|---|
| 0 | Röntgen (shape, info, isnull, describe, head) | ✅ Tamamlandı |
| 1 | **EDA** — hedef dağılımı, sayısal değişkenlerin dağılımı, kategorik değişkenlerin churn ile ilişkisi, korelasyon (`01_eda.ipynb`, grafikler `figures/`) | ✅ Tamamlandı |
| 2 | **Temizlik** — `TotalCharges` dönüşümü, gizli eksikler, `customerID`'nin atılması, aykırı değer kontrolü (`02_cleaning.ipynb` → `telco_clean.csv`) | ✅ Tamamlandı |
| 3 | **Encoding / Scaling** — kategoriklerin sayıya çevrilmesi, sayısalların ölçeklenmesi, train/test ayrımı (`03_preprocessing.ipynb` → `processed/`) | ✅ Tamamlandı |
| 3.5 | **Denetim (Auditor) kapısı** — sızıntı / hedef sızdıran sütun / mantık hatası kontrolü, rapor, kullanıcı onayı (`03b_audit.py` → `denetim_raporu.md`) | ✅ Tamamlandı — R1–R5 kullanıcı tarafından onaylandı (2026-12-12) |
| 4 | **Modelleme** — baseline model + en az 1–2 güçlü alternatif, dengesizlik stratejisi (`04_modeling.ipynb` → `results/`, `figures/06–08`) | ✅ Tamamlandı (nested CV; test seti dokunulmadı) |
| 5 | **Değerlendirme** — Confusion matrix, Recall, Precision, F1, ROC-AUC, özellik önemleri, iş yorumu (`05_evaluation.ipynb`; test seti **bir kez** açıldı) | ✅ Tamamlandı — test skorları CV ile tutarlı |
| 6 | **Final Rapor** — `proje_raporu.docx` (python-docx; kullanıcının dilinden, süreç + nedenler + sonuçlar; `06_build_report.py` ile üretilir) | ✅ Tamamlandı — kullanıcı onayladı |

### Çalışma kuralları (özet)
- Ham CSV metin olarak açılmaz; sadece Python ile özet çıktılar incelenir.
- Her adımda veriye özel **2 alternatif** + gerekçe sunulur, **onay gelmeden kod yazılmaz.**
- Onaylanan kod ilgili `.py` / `.ipynb` dosyasına yazılır, altına **"Bu kod satır satır ne yapıyor ve amacı nedir?"** sade Türkçe açıklaması eklenir.
- Her adımın sonunda bu dosyadaki "ŞU AN NEREDEYİZ?" ve "Skor Tablosu" güncellenir.
- **Denetçi (Auditor) kuralı — KALICI:** Temizlik ve ön işleme (Adım 2–3) bittikten sonra, **model eğitimine (Adım 4) geçmeden hemen önce** Claude kendi yazdığı kodu bir **Denetçi gözüyle** baştan sona kontrol eder ve kullanıcıya yazılı bir **Denetim Raporu** sunar. Rapor en az şunları içerir:
  1. **Veri sızıntısı (data leakage):** `train_test_split` **öncesinde** test verisinin bilgisi eğitime karışıyor mu? (ör. scaler/encoder/imputer'ın tüm veriye `fit` edilmesi, doldurma değerlerinin tüm veriden hesaplanması, split öncesi yapılan örnekleme/dengeleme)
  2. **Hedefi sızdıran sütun:** `Churn`'ü doğrudan ya da dolaylı olarak ele veren özellik var mı? (hedefin kopyası/türevi, hedeften sonra oluşan bilgi, kimlik sütunları)
  3. **Mantık hataları:** yanlış encoding, hatalı sütun atma, satır sayısı/NaN kontrolü, hedef etiketinin doğru kodlanması, `stratify` ve `random_state` kullanımı, bozulan sıralama/indeks vb.
  4. Her bulgu için: ne, nerede, ne kadar ciddi, önerilen düzeltme. Sorun yoksa neleri kontrol ettiği de açıkça yazılır.
  - **Rapor kullanıcıya sunulur; kullanıcının onayı gelmeden hiçbir model eğitilmez.** Sorun bulunursa önce düzeltilir, gerekirse rapor yenilenir.
- **Dil kuralı (2026-12-11'den itibaren):** Sohbet, açıklamalar ve markdown hücreleri **Türkçe** olur. Koddaki tüm **değişken isimleri, fonksiyon isimleri, grafik başlıkları ve eksen etiketleri İngilizce** yazılır (ör. `churn_rate`, `plot_numeric_distribution()`, `"Churn Rate by Contract"`). Kaydedilen grafik dosyalarının adları da İngilizce olur. `01_eda.ipynb` de bu kurala göre güncellendi.

---

## 4. Alınan Kararlar Günlüğü

| Tarih | Adım | Karar | Gerekçe |
|---|---|---|---|
| 2026-12-11 | 0 | Proje başlatıldı, röntgen çekildi | — |
| 2026-12-11 | 0 | Yol haritası kullanıcı tarafından onaylandı | — |
| 2026-12-11 | — | Kodda İngilizce isimlendirme kuralı eklendi (açıklamalar Türkçe kalır) | Kullanıcı tercihi |
| 2026-12-11 | — | Kalıcı Denetçi (Auditor) kuralı eklendi: modelden önce sızıntı/mantık denetimi + rapor + kullanıcı onayı | Yanlış kurulmuş bir hattın şişirilmiş skor üretmesini önlemek |
| 2026-12-11 | 1 | `01_eda.ipynb` İngilizce isimlerle yeniden yazıldı. Grafikler: `01_churn_distribution`, `02_numeric_distributions`, `03_numeric_boxplots`, `04_churn_rate_by_category`, `05_correlation_matrix` (.png). Sonuçlar değişmedi. | Dil kuralına uyum |
| 2026-12-11 | 1 | EDA formatı: Jupyter notebook (`01_eda.ipynb`), grafikler `figures/` klasörüne kaydediliyor | Öğrenme önceliği + keşif adımı; PNG'ler final rapora girecek |
| 2026-12-12 | 2 | 11 boş `TotalCharges` → **0 ile dolduruldu** (Seçenek A) | Hepsi `tenure = 0`; henüz ödeme yok → gerçek değer 0. Satır kaybı yok, sabit değer olduğu için sızıntı riski yok. Kodda `assert` ile "eksik ⇒ tenure = 0" güvenlik kontrolü var. |
| 2026-12-12 | 2 | `customerID` atıldı; aykırı değerlere dokunulmadı; 22 birebir tekrar eden satır **silinmedi** | Kimlik tahmin gücü taşımaz; değerler gerçekçi aralıkta; tekrarlar tesadüfi aynı profil olabilir. **Denetim (3.5) raporunda tekrar ele alınacak** (train/test'e bölünürse skoru hafifçe şişirebilir). |
| 2026-12-12 | 3 | **Seçenek B (sadeleştirilmiş encoding):** "No internet/phone service" → "No" (7 sütun), 11 Yes/No sütunu + `is_male` → 0/1, `InternetService`/`Contract`/`PaymentMethod` → one-hot (drop yok, `handle_unknown="ignore"`) | "No internet service" bilgisi zaten `InternetService_No` içinde; daha sade ve yorumlanabilir. One-hot'ta `drop` kullanılmadı: ağaç modelleri tüm kategorileri görsün, lojistik regresyonda L2 regularization yeterli. |
| 2026-12-12 | 3 | `TotalCharges` **tutuldu**; split %80/%20, `stratify=y`, `random_state=42`; `StandardScaler` yalnız 3 sayısal sütuna, **sadece eğitime `fit`** | Önerilen varsayılanlar (kullanıcı itiraz etmedi). `TotalCharges`'ı çıkarma deneyi modelleme aşamasında yapılacak. |
| 2026-12-12 | 3.5 | Denetim raporu sunuldu: 16 PASS / 6 WARN / 0 FAIL | Auditor kuralı gereği; onay gelmeden model eğitilmez |
| 2026-12-12 | 3.5 | **R1–R5 onaylandı.** R1: 22 tekrar satır bırakılır, raporda belirtilir. R2: ham `X_train_raw.csv`/`X_test_raw.csv` kaydedildi (işlenmiş çıktılar md5 ile birebir aynı kaldı); modelleme **Pipeline + ham veri + CV** ile yapılır. R3: L2'li lojistik regresyon + `TotalCharges` çıkarma deneyi. R4: `tenure` kalır, "anlık görüntü verisi" sınırlılığı final rapora yazılır. R5: test seti kilitli (en sonda bir kez), 5-fold stratified CV, `class_weight="balanced"` (SMOTE gerekirse sadece Pipeline içinde), metrikler: Recall/Precision/F1/ROC-AUC/PR-AUC, baseline = "herkes kalır" (~%73,5 accuracy). Eşik (threshold) CV'de seçilir. | Denetçi önerileri |
| 2026-12-12 | 4 | **Seçenek B:** Dummy + L2'li LR + HistGradientBoosting; ham veri + `Pipeline` + **nested 5-fold stratified CV** (iç döngü 3-fold, tuning metriği ROC-AUC); test seti yüklenmedi | Denetim R2/R5 |
| 2026-12-12 | 4 | Hiperparametre ızgarası genişletildi (ilk denemede `C=10` ve `max_depth=2` kenarda seçilmişti); ikinci denemede skorlar platoda → arama durduruldu | Grid-edge kontrolü; daha fazla ayar kazanç getirmiyor |
| 2026-12-12 | 4 | **Bulgu:** İki model berabere (ROC-AUC 0,846 vs 0,850; std 0,013). HGB her katmanda `max_depth=1` seçti → etkileşim avantajı yok, yapı toplamsal/doğrusala yakın. `TotalCharges` kalıyor. | Parsimony: eşitlikte basit model lehine düşünülebilir |
| 2026-12-12 | 4 | **Nihai model = Lojistik Regresyon** (kullanıcı kararı). Eşik hâlâ bekliyor (geçici: 0,60). Notebook'ta eşik analizi LR'nin OOF tahminleriyle yeniden üretildi; CV skorları birebir aynı çıktı. | Eşitlikte basit/yorumlanabilir model; F1 0,50–0,60 arası düz, Recall farkı iş kararı |
| 2026-12-12 | 4b | Maliyet bazlı eşik analizi yapıldı (kayıp 5 / kampanya 1). Ana senaryoda optimum 0,37, ama 0,50 ile fark istatistiksel olarak anlamsız ve 0,50 kampanya başarısına karşı daha sağlam. Karar kullanıcıya bırakıldı. | Kullanıcı talebi; test seti kullanılmadı, OOF tahminleri (`results/oof_predictions.csv`) kullanıldı |
| 2026-12-12 | 4b/5 | **Eşik = 0,50 (kullanıcı kararı).** `model_decision.json` kesinleştirildi. | Maliyet analizi: 0,37 nominal optimum ama fark anlamsız; 0,50 kampanya başarısına karşı daha sağlam |
| 2026-12-12 | 5 | Test seti **bir kez** açıldı; tüm metrikler CV ile tutarlı (en büyük sapma PR-AUC, z = −1,5 → "ok"). Sızıntı/aşırı uyum belirtisi yok. | Kilitli kararlar test sonucuna bakılarak değiştirilmedi |
| 2026-12-12 | 6 | `python-docx` (1.2.0) kullanıcı onayıyla kuruldu; `proje_raporu.docx` üretildi (9 grafik, 12 tablo). **Düzeltme:** Katsayı yorumunda one-hot odds ratio'ları referansa göre okunmuştu (hatalı); grup içi karşılaştırmayla düzeltildi (aylık/iki yıllık sözleşme 4,25×, fiber/DSL 13,3×, elektronik çek/otomatik ödeme ~1,5×). `05_evaluation.ipynb` özeti de düzeltildi. | `drop` kullanılmadığı için tek kategori katsayısı referanssızdır; grup içi fark okunmalı |

### EDA'nın ana bulguları (Adım 1)
- `TotalCharges`: 11 boşluk değeri var, **hepsi `tenure = 0`** olan yeni müşteriler (hepsi Churn = No). Veri hatası değil.
- Giden müşterinin medyan `tenure` değeri 10 ay (kalan: 38), medyan `MonthlyCharges` değeri 79,6 (kalan: 64,4). İlk 6 ayda churn %52,9.
- En güçlü kategorik sinyaller: Contract (aylık %42,7 ↔ 2 yıllık %2,8), InternetService (Fiber %41,9), OnlineSecurity/TechSupport yok (~%42), Electronic check (%45,3), SeniorCitizen (%41,7).
- Etkisiz görünenler: gender (0,7 puan fark), PhoneService (1,8), MultipleLines (3,7).
- "No internet service" 6 sütunda aynı 1.526 müşteri → bilgi `InternetService = No` ile tekrar ediyor.
- `TotalCharges` ≈ `tenure × MonthlyCharges` (oran medyanı 1,000; tenure ile korelasyonu 0,83) → çoklu doğrusal bağlantı riski.
- Aykırı değer: değerlerin hepsi gerçekçi aralıkta, veri hatası yok.

---

## 5. Skor Tablosu

**Nested 5-fold CV, EĞİTİM seti, eşik = 0,5, ortalama ± std (2026-12-12).** Test skoru henüz yok.

| Model | Ayar | Accuracy | Recall (Churn) | Precision (Churn) | F1 | ROC-AUC | PR-AUC |
|---|---|---|---|---|---|---|---|
| Dummy ("herkes kalır") | prior | 0,735 | 0,000 | 0,000 | 0,000 | 0,500 | 0,265 |
| Lojistik Regresyon | L2, `C=30`, balanced | 0,748 ± 0,018 | 0,800 ± 0,044 | 0,516 ± 0,022 | 0,627 ± 0,028 | 0,846 ± 0,014 | 0,659 ± 0,021 |
| HistGradientBoosting | lr=0,1, `max_depth=1`, `max_iter=500`, balanced | 0,748 ± 0,016 | 0,821 ± 0,029 | 0,516 ± 0,019 | 0,634 ± 0,021 | 0,850 ± 0,013 | 0,667 ± 0,022 |

**TEST SETİ SONUÇLARI (Adım 5, 2026-12-12; LR, `C=30`, eşik 0,50; 1.409 müşteri, 374 gerçek churn):**

| Metrik | Baseline | CV (eğitim) | **Test** | Test %95 GA |
|---|---|---|---|---|
| Accuracy | 0,735 | 0,748 | **0,738** | [0,715 ; 0,762] |
| Recall (Churn) | 0,000 | 0,800 | **0,783** | [0,741 ; 0,822] |
| Precision (Churn) | 0,000 | 0,516 | **0,504** | [0,465 ; 0,544] |
| F1 | 0,000 | 0,627 | **0,614** | [0,576 ; 0,649] |
| ROC-AUC | 0,500 | 0,846 | **0,841** | [0,818 ; 0,861] |
| PR-AUC | 0,265 | 0,659 | **0,627** | [0,575 ; 0,680] |

Confusion matrix: TN 747 · FP 288 · FN 81 · TP 293 (müşterilerin %41'i işaretli; gerçek churn'lerin %78,3'ü yakalandı). **Finansal (kayıp 5, kampanya 1):** müşteri başına net kazanç %100 başarıda 0,627 (herkesi ara: 0,327), %70'te 0,315 (−0,071), %50'de 0,108 (−0,336). Özellik önemi sırası: InternetService > tenure > MonthlyCharges > Contract > StreamingMovies ≈ StreamingTV > TotalCharges.

**`TotalCharges` çıkarma deneyi (R3):** ROC-AUC farkı LR −0,0015, HGB −0,0008 (std ≈ 0,001) → ihmal edilebilir; `TotalCharges` kalıyor.

**Eşik tablosu (nihai model LR, OOF):** 0,45 → Recall 0,83 / Precision 0,49 / F1 0,618 (müşterilerin %45'i işaretli) · 0,50 → 0,80 / 0,52 / 0,627 (%41) · 0,55 → 0,76 / 0,54 / 0,633 (%38) · 0,60 → 0,72 / 0,57 / 0,636 (%33). F1 bu aralıkta düz; seçim iş kararı.

---

## 6. ŞU AN NEREDEYİZ?

- **Son oturum:** 2026-12-12
- **Tamamlanan:** Adım 0–5. EDA (`01_eda.ipynb`), Temizlik (`02_cleaning.ipynb`), Encoding/Scaling/Split (`03_preprocessing.ipynb`), Denetim (`03b_audit.py`, `denetim_raporu.md`), Modelleme (`04_modeling.ipynb`, nested CV), Maliyet bazlı eşik (`04b_cost_threshold.ipynb`), Final Değerlendirme (`05_evaluation.ipynb`, test seti tek seferde açıldı).
- **Nihai model:** Lojistik Regresyon (L2, `C=30`, `class_weight="balanced"`), eşik 0,50, `TotalCharges` dahil. **Test: ROC-AUC 0,841 · Recall 0,783 · Precision 0,504 · F1 0,614 · PR-AUC 0,627** (CV ile tutarlı). Skor tablosu yukarıda.
- **Alınan tüm kararlar:** "Alınan Kararlar Günlüğü" tablosunda.
- **Sınırlılıklar (rapora yazılacak):** test seti küçük (geniş güven aralıkları); kampanya başarı oranı bilinmiyor (finansal sonuç varsayıma dayalı); `tenure` anlık görüntü ölçümü; 22 tekrar eden satır bırakıldı; eşik 0,50 nominal olarak 0,37'den ~%2 daha az kârlı.
- **Adım 6 tamamlandı:** `proje_raporu.docx` (python-docx) yazıldı: özet, iş problemi, 8 adımın karar gerekçeleriyle anlatımı, test sonuçları, iş önerileri, sınırlılıklar, öğrendiklerim, ek dosya listesi. Görsel kontrol yalnızca macOS Quick Look ile yapıldı (Word'de açılıp kontrol edilmedi).
- **PROJE TAMAMLANDI (2026-12-12):** Kullanıcı final raporu onayladı, düzeltme istemedi. Bekleyen karar yok.
- **Teslim edilenler:** `proje_raporu.docx` (final rapor), `01`–`05` notebook'ları, `03b_audit.py` + `denetim_raporu.md`, `04b_cost_threshold.ipynb`, `06_build_report.py`, `results/`, `figures/`, `processed/`.
- **Yeniden açılırsa:** Rapor değişikliği için `06_build_report.py`'yi düzenleyip `python3 06_build_report.py` çalıştır. Yeni veriyle skorlama için `processed/preprocessor.joblib` ve `results/model_decision.json` kullanılabilir (ham veride aynı sabit kurallar uygulanmalı).
