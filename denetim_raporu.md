# Denetim Raporu (Adım 3.5 — Auditor Gate)

**Tarih:** 2026-12-12 · **Denetlenen:** `01_eda.ipynb`, `02_cleaning.ipynb`, `03_preprocessing.ipynb` · **Kod:** `03b_audit.py` (22 kontrol, hiç model eğitilmedi)

## Karar özeti

| Sonuç | Sayı |
|---|---|
| ✅ PASS | 16 |
| ⚠️ WARN | 6 |
| ❌ FAIL | 0 |

**Hedef sızıntısı yok, split öncesi sızıntı yok, mantık hatası yok.** Modele geçmeyi engelleyen bir bulgu çıkmadı. Ancak modelleme aşamasında uyulması gereken **5 öneri** var; bunlardan 1'i (R2) küçük bir kod düzeltmesi gerektiriyor ve onayını istiyorum.

---

## 1. Hedef değişken sızıntısı — ✅ Temiz

| Kontrol | Sonuç |
|---|---|
| Özelliklerde adında "churn" geçen sütun | Yok |
| `customerID` özelliklerde | Yok |
| **Sızıntı dedektörü:** her özelliğin tek başına hedefi tahmin gücü (AUC) | En yüksek **0,735** (`tenure`); sonra `Contract_Month-to-month` 0,729, `InternetService_Fiber optic` 0,676. |

**Dedektör mantığı:** Hedefi sızdıran bir sütun tek başına neredeyse mükemmel tahmin yapar (AUC ≈ 0,95–1,0). En güçlü özelliğimiz 0,735 → şüpheli bir sütun yok. Bu değerler EDA'da gördüğümüz iş mantığıyla (yeni müşteri, aylık sözleşme, fiber) tutarlı.

## 2. Veri sızıntısı (train/test) — ✅ Temiz

Split'i bağımsız olarak yeniden türetip kayıtlı dosyalarla karşılaştırdım:

- Eğitim 5.634 + test 1.409 = 7.043 satır; indeksler **kesişmiyor**.
- Kayıtlı `y_train` / `y_test`, bağımsız türetilenle **birebir aynı sırada**; X ve y satırları hizalı.
- Etiket kodlaması doğru (Yes = 1, toplam 1.869 pozitif). `stratify` çalışmış: %26,54 / %26,54.
- `tenure` sütununu **elle**, eğitim ortalaması/std'si ile hesaplayıp kayıtlı değerlerle karşılaştırdım: hem eğitimde hem **testte** birebir tuttu → test verisi, **eğitimin** istatistikleriyle ölçeklenmiş.
- Kayıtlı scaler ortalaması 32,485 = eğitim ortalaması; tüm veri ortalaması (32,371) **değil** → scaler test'e bakmamış.

## 3. Mantık tutarlılığı — ✅ Temiz

- `InternetService = No` olan 1.526 müşterinin 6 internet ek hizmeti de 0.
- `PhoneService = 0` olan 682 müşterinin `MultipleLines` değeri 0 (birleştirme tutarlı).
- Eksik değer 0. Her one-hot grubunun satır toplamı tam 1.

## 4. Bulgular ve öneriler (⚠️)

### ⚠️ B1 — Tekrar eden satırlar train/test'e dağılmış (Düşük önem)
- 22 birebir tekrar eden satırdan kaynaklı: test setindeki **13 satırın** (%0,9) özellikleri eğitimde birebir var; **7 satırın** etiketi de aynı, 6'sının etiketi farklı.
- **Etki:** Skoru en fazla ~%0,5 puan şişirebilir; model seçimini değiştirecek büyüklükte değil. Etiketi farklı çıkan 6 satır, tekrarların hata değil gerçek farklı müşteri olduğunu destekliyor.
- **Öneri R1:** Silme, olduğu gibi bırak; final raporda bu sınırlılığı yaz. (Alternatif: split öncesi tekrarları sil — savunulabilir ama veri kaybı ve etiket çelişkisi yüzünden önermiyorum.)

### ⚠️ B2 — Çapraz doğrulamada ölçekleyici sızıntısı riski (Orta önem — **kod düzeltmesi gerekiyor**)
- `processed/X_train.csv` içindeki ölçeklenmiş değerler, **tüm eğitim setinin** ortalamasıyla hesaplandı. Modelleme sırasında eğitim setini çapraz doğrulama (CV) ile katmanlara bölersek, her katmandaki "doğrulama parçası" ölçekleyicinin ortalamasına **zaten katkı vermiş** olur. Etki çok küçüktür ama kurduğumuz "sızıntı yok" standardına aykırı.
- **Öneri R2:** Modelleme `processed/X_train.csv` yerine, **ön işleme + model'i tek `Pipeline` içinde** alıp CV'de her katmanda yeniden `fit` etmeli. Bunun için `03_preprocessing.ipynb`'ye küçük bir ekleme gerekiyor: split sonrası, `fit` öncesi **ham** (sadece sabit kurallar uygulanmış) `X_train` / `X_test` dosyalarını `processed/` klasörüne de kaydetmek. Sonuçlar değişmez; sadece 2 dosya daha yazılır.

### ⚠️ B3 — Çoklu doğrusal bağlantı (Düşük/Orta önem)
- `TotalCharges` ↔ `tenure`: 0,83; ↔ `MonthlyCharges`: 0,65.
- Full one-hot yüzünden matris rankı **24 < 26 sütun** (3 grup × "toplam = 1" ilişkisi → "dummy değişken tuzağı").
- **Etki:** Ağaç modellerini etkilemez. Düzenlileştirmesiz (regularization'sız) doğrusal modelde katsayılar kararsızlaşır.
- **Öneri R3:** Lojistik regresyonu **L2 regularization ile** (sklearn varsayılanı) kur; katsayı yorumlarken bu bağlantıyı hesaba kat. Planladığımız "`TotalCharges` çıkarılınca skor değişiyor mu?" deneyini yap.

### ⚠️ B4 — `tenure` bir "anlık görüntü" ölçümü (Bilgilendirme)
- Veri tek bir zaman kesitinden alınmış: giden müşterilerin `tenure` değeri **ayrıldıkları anda donmuş** (medyan 10 ay), kalanlarınki **hâlâ artıyor** (medyan 38 ay). Yani `tenure` biraz "sonuca yakın" bir ölçüm; gerçek hayatta aktif müşterinin `tenure`'ı bugünkü değeriyle gelir.
- Bu bir **sızıntı hatası değil**, veri setinin yapısal sınırlılığı; `tenure`'ı atmak da doğru olmaz (iş açısından en önemli sinyal).
- **Öneri R4:** Atma, ama final raporda "model, anlık görüntü verisiyle eğitildi; gerçek kullanımda performans biraz farklı olabilir" notunu düş.

### 📌 R5 — Modelleme disiplini (kural, bulgu değil)
1. **Test seti kilitli:** Model seçimi/hiperparametre ayarı yalnızca eğitim verisinde **5 katmanlı stratified CV** ile; test seti **en sonda, bir kez** açılır.
2. **Sınıf dengesizliği** için önce `class_weight="balanced"` kullan. SMOTE gibi örnekleme yöntemi gerekirse **yalnızca CV `Pipeline`'ının içinde** (asla split öncesi, asla test'e uygulanmaz).
3. **Metrikler:** Accuracy tek başına değil; Recall (churn), Precision, F1, ROC-AUC ve PR-AUC. Karar eşiğini (threshold) CV'de seç, testte değiştirme.
4. **Baseline:** Her şeye "kalır" diyen basit model (accuracy ≈ %73,5) ve basit lojistik regresyon, karşılaştırma tabanımız.

---

## Onayını istediğim kararlar

| # | Karar | Önerim |
|---|---|---|
| R1 | 22 tekrar satır | **Bırak**, raporda belirt |
| R2 | `03_preprocessing.ipynb`'ye ham `X_train`/`X_test` kaydetme eklensin; modelleme `Pipeline` ile ham veri üzerinden yapılsın | **Evet** |
| R3 | L2'li lojistik regresyon + `TotalCharges` çıkarma deneyi | **Evet** |
| R4 | `tenure` kalsın, sınırlılık final rapora yazılsın | **Evet** |
| R5 | Modelleme disiplini (kilitli test, CV, `class_weight`, metrik seti) | **Evet** |

**Onay gelmeden hiçbir model eğitilmeyecek.**

> ✅ **Kullanıcı onayı (2026-12-12): R1–R5'in tamamı onaylandı.** R2 uygulandı: `03_preprocessing.ipynb` artık `processed/X_train_raw.csv` ve `X_test_raw.csv` da kaydediyor; yeniden çalıştırma sonrası `X_train.csv`, `X_test.csv`, `y_train.csv`, `y_test.csv` dosyalarının md5 özetleri öncekiyle **birebir aynı** çıktı. `03b_audit.py` yeniden çalıştırıldı: 16 PASS, 6 WARN, 0 FAIL.

---

## `03b_audit.py` ne yapıyor? (satır satır özet)
- `report(...)` → Her kontrolün sonucunu PASS/WARN/FAIL olarak yazdıran küçük yardımcı fonksiyon.
- **Bölüm 1:** Sütun adlarında "churn" arar; her özellik için tek başına `roc_auc_score` hesaplar. `max(auc, 1 − auc)` yönü önemsemediğimiz içindir (negatif ilişkili özellik de aynı derecede bilgilidir).
- **Bölüm 2:** `train_test_split`'i aynı ayarlarla **sıfırdan tekrar çalıştırıp** kayıtlı dosyalarla `np.array_equal` / `np.allclose` ile karşılaştırır; `tenure`'ı elle ölçekler; kayıtlı scaler'ın `mean_` değerini inceler.
- **Bölüm 3:** İş mantığı kuralları (interneti olmayanın ek hizmeti olamaz vb.) ve one-hot grup toplamları.
- **Bölüm 4:** Her satırı `hash_pandas_object` ile bir "parmak izine" çevirip test parmak izlerinin eğitimde olup olmadığına bakar; tekrar sayısını bulur.
- **Bölüm 5:** Korelasyon ve `matrix_rank` (sütunlar arası kusursuz doğrusal bağımlılık testi).
- **Bölüm 6:** `tenure`'ın giden/kalan müşterideki medyanlarını yazdırır (yapısal sınırlılık notu).
