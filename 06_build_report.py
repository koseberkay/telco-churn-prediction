"""
Step 6 - Build the final Word report (proje_raporu.docx) with python-docx.
Run from the project folder:  python3 06_build_report.py

Numbers that come from result files are read from results/*.csv|json (no manual copying).
Narrative numbers (EDA findings etc.) were verified in the notebooks 01-05.
"""
import json
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

FIG_DIR, RES_DIR = Path("figures"), Path("results")
OUTPUT_PATH = Path("proje_raporu.docx")

doc = Document()

# ------------------------------------------------------------------ page + base style
for section in doc.sections:
    section.top_margin = section.bottom_margin = Cm(2.2)
    section.left_margin = section.right_margin = Cm(2.3)

normal = doc.styles["Normal"]
normal.font.name = "Calibri"
normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
normal.font.size = Pt(11)
normal.paragraph_format.space_after = Pt(6)
normal.paragraph_format.line_spacing = 1.15

for name, size, color in [("Heading 1", 18, "1F3864"), ("Heading 2", 14, "2F5496"), ("Heading 3", 12, "2F5496")]:
    style = doc.styles[name]
    style.font.name = "Calibri"
    style.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    style.font.size = Pt(size)
    style.font.bold = True
    style.font.color.rgb = RGBColor.from_string(color)
    style.paragraph_format.space_before = Pt(14 if name == "Heading 1" else 10)
    style.paragraph_format.space_after = Pt(6)
    style.paragraph_format.keep_with_next = True


# ------------------------------------------------------------------ helpers
def add_paragraph(text, bold=False, italic=False, align=None, size=None):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold, run.italic = bold, italic
    if size:
        run.font.size = Pt(size)
    if align:
        p.alignment = align
    return p


def add_rich_paragraph(parts, style=None):
    """parts = list of (text, bold) tuples."""
    p = doc.add_paragraph(style=style)
    for text, bold in parts:
        run = p.add_run(text)
        run.bold = bold
    return p


def add_bullets(items, style="List Bullet"):
    for item in items:
        if isinstance(item, tuple):
            add_rich_paragraph([(item[0], True), (item[1], False)], style=style)
        else:
            doc.add_paragraph(item, style=style)


def shade_cell(cell, hex_color):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tc_pr.append(shd)


def add_table(header, rows, col_widths_cm=None, font_size=9.5, bold_last_col=False):
    table = doc.add_table(rows=1, cols=len(header))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        cell = table.rows[0].cells[i]
        cell.text = ""
        run = cell.paragraphs[0].add_run(str(h))
        run.bold = True
        run.font.size = Pt(font_size)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        shade_cell(cell, "2F5496")
    for r_idx, row in enumerate(rows):
        cells = table.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = ""
            run = cells[i].paragraphs[0].add_run(str(value))
            run.font.size = Pt(font_size)
            if bold_last_col and i == len(row) - 1:
                run.bold = True
            if r_idx % 2 == 1:
                shade_cell(cells[i], "EEF2F9")
    if col_widths_cm:
        for row in table.rows:
            for i, w in enumerate(col_widths_cm):
                row.cells[i].width = Cm(w)
    doc.add_paragraph()
    return table


figure_counter = {"n": 0}


def add_figure(filename, caption, width_cm=15.0):
    figure_counter["n"] += 1
    path = FIG_DIR / filename
    assert path.exists(), f"Missing figure: {path}"
    doc.add_picture(str(path), width=Cm(width_cm))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = cap.add_run(f"Şekil {figure_counter['n']}. {caption}")
    run.italic = True
    run.font.size = Pt(9.5)


def add_page_number_footer():
    footer_p = doc.sections[0].footer.paragraphs[0]
    footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer_p.add_run("Telco Churn Projesi · Sayfa ")
    run.font.size = Pt(9)
    for tag, text in [("begin", None), (None, "PAGE"), ("end", None)]:
        r = footer_p.add_run()
        r.font.size = Pt(9)
        if tag:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), tag)
        else:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = text
        r._r.append(el)


add_page_number_footer()

# ------------------------------------------------------------------ load results
test_results = json.load(open(RES_DIR / "test_results.json"))
comparison = pd.read_csv(RES_DIR / "test_vs_cv_comparison.csv", index_col="metric")
financial = pd.read_csv(RES_DIR / "test_financial_benefit.csv")
perm = pd.read_csv(RES_DIR / "permutation_importance.csv")
odds = pd.read_csv(RES_DIR / "final_model_odds_ratios.csv", index_col=0)
conf = test_results["confusion"]
fmt = lambda x, d=3: f"{x:.{d}f}".replace(".", ",")

# ================================================================== TITLE
title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
title.paragraph_format.space_before = Pt(60)
run = title.add_run("Telekom Müşteri Kaybı (Churn) Tahmini")
run.bold, run.font.size = True, Pt(26)
run.font.color.rgb = RGBColor.from_string("1F3864")

sub = doc.add_paragraph()
sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = sub.add_run("Uçtan uca bir veri bilimi projesi: veri keşfinden iş önerisine")
run.font.size = Pt(14)
run.font.color.rgb = RGBColor.from_string("2F5496")

meta = doc.add_paragraph()
meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
meta.add_run("Proje Raporu · Aralık 2026").font.size = Pt(11)

doc.add_paragraph()
add_paragraph(
    "Bu rapor, telekom müşterilerinin aboneliği bırakıp bırakmayacağını tahmin etmek için yürüttüğüm projenin "
    "tamamını anlatıyor: neyi, neden, nasıl yaptığımı ve ne bulduğumu. Projeyi bir yapay zekâ mentoru eşliğinde, "
    "her adımda alternatifleri tartıp kararları kendim vererek ilerlettim. Raporda sadece sonuçları değil, her "
    "kararın arkasındaki gerekçeyi ve yaptığım hataları da yazdım; çünkü bu projeden en çok onlardan öğrendim.",
    italic=True,
)
doc.add_page_break()

# ================================================================== 1. SUMMARY
doc.add_heading("1. Özet", level=1)
add_paragraph(
    "7.043 telekom müşterisine ait veriyle, müşterinin şirketi bırakıp bırakmayacağını tahmin eden bir model kurdum. "
    "Veriyi inceledim, temizledim, hazırladım, iki farklı model türünü karşılaştırdım ve nihai modeli daha önce hiç "
    "görmediği bir test setinde bir kez sınadım."
)
add_bullets([
    ("Nihai model: ", "L2 düzenlileştirmeli Lojistik Regresyon (sınıf dengesizliği için dengeli ağırlıklı), karar eşiği 0,50."),
    ("Test sonucu: ", f"ROC-AUC {fmt(test_results['test_metrics']['roc_auc'])}, Recall {fmt(test_results['test_metrics']['recall'])}, "
                      f"Precision {fmt(test_results['test_metrics']['precision'])}, F1 {fmt(test_results['test_metrics']['f1'])}."),
    ("Ne anlama geliyor: ", f"Model müşterilerin yaklaşık %41'ini riskli olarak işaretliyor ve gerçekten gidecek {conf['TP'] + conf['FN']} "
                            f"müşterinin {conf['TP']}'ini (%78) yakalıyor."),
    ("Finansal etki: ", "Bir müşteriyi kaybetmek 5, elde tutma kampanyası 1 birim varsayıldığında model, müşteri başına "
                        "0,63 birim net kazanç sağlıyor; herkesi aramak ise 0,33 kazandırıyor."),
    ("Güvenilirlik: ", "Test skorları, eğitim verisindeki çapraz doğrulama skorlarıyla tutarlı; aşırı uyum veya veri sızıntısı belirtisi yok."),
])

# ================================================================== 2. PROBLEM + DATA
doc.add_heading("2. İş Problemi ve Veri Seti", level=1)
doc.add_heading("2.1 İş problemi", level=2)
add_paragraph(
    "Bir telekom şirketi, aboneliğini iptal etmeye yatkın müşterileri önceden bulmak istiyor. Böylece pazarlama ekibi bu "
    "müşterilere indirim, kampanya veya destek sunarak onları elde tutabilir. Bu, ikili bir sınıflandırma problemi: "
    "müşteri gidecek (Churn = Yes) ya da kalacak (Churn = No)."
)
add_paragraph(
    "Hatalar eşit değil. Gidecek bir müşteriyi kaçırmak (yanlış negatif), kalacak birine gereksiz kampanya yapmaktan "
    "(yanlış pozitif) daha pahalı. Bu yüzden en çok Recall'a (gidecek müşterilerin ne kadarını yakaladığıma) baktım, "
    "ama Precision'ı da gözden kaçırmadım."
)
doc.add_heading("2.2 Veri seti", level=2)
add_bullets([
    "7.043 müşteri (satır), 21 sütun; her satır bir müşteri.",
    "Hedef: Churn. 5.174 müşteri (%73,5) kalmış, 1.869 müşteri (%26,5) gitmiş. Sınıflar dengesiz.",
    "Sütun grupları: kimlik (customerID), demografik (gender, SeniorCitizen, Partner, Dependents), hizmetler (telefon, internet, "
    "güvenlik, yedekleme, cihaz koruma, teknik destek, TV, film), sözleşme ve ödeme (Contract, PaperlessBilling, PaymentMethod), "
    "sayısal (tenure, MonthlyCharges, TotalCharges).",
])

# ================================================================== 3. PROCESS
doc.add_heading("3. Süreç: Ne Yaptım, Neden Yaptım?", level=1)
add_paragraph(
    "Projeyi sekiz adımda yürüttüm. Her adımda önce veriye özgü iki alternatifi gerekçeleriyle tarttım, seçimimi yaptım, "
    "sonra kodu yazdım. Aşağıda her adım için yaptığım seçimi ve nedenini anlatıyorum."
)

# ---------------- 3.1
doc.add_heading("3.1 Veriye ilk bakış ve keşifsel analiz (EDA)", level=2)
add_paragraph(
    "Ham dosyayı metin olarak açmadan, kısa bir kodla yalnızca boyutlara, sütun tiplerine, eksik değerlere ve ilk satırlara baktım. "
    "Sonra keşifsel analiz yaptım. Amacım veriyi değiştirmeden önce onu tanımak ve temizlik kararlarını hazırlamaktı."
)
doc.add_heading("Bulduklarım", level=3)
add_bullets([
    ("Gizli eksik değer: ", "TotalCharges sütunu sayı olması gerekirken metin olarak okunmuştu. Normal eksik değer kontrolü (isnull) sıfır "
                            "gösteriyordu, ama 11 satırda değer aslında boşluktu. Bu 11 müşterinin hepsinin abonelik süresi (tenure) 0'dı ve "
                            "hiçbiri şirketi bırakmamıştı: henüz ilk faturası kesilmemiş yeni müşteriler."),
    ("Kimler gidiyor: ", "Yeni ve daha pahalı paket kullanan müşteriler. Giden müşterinin medyan abonelik süresi 10 ay (kalanlarda 38 ay), "
                         "medyan aylık ücreti 79,6 (kalanlarda 64,4). İlk 6 ayda gitme oranı %52,9; 48 aydan sonra %9,5."),
    ("En güçlü kategorik sinyaller: ", "Sözleşme türü (aylık sözleşmede %42,7, iki yıllıkta %2,8), fiber optik internet (%41,9), online güvenlik ve "
                                       "teknik destek almayanlar (~%42), elektronik çekle ödeyenler (%45,3), yaşlı müşteriler (%41,7)."),
    ("Etkisiz görünenler: ", "Cinsiyet, telefon hizmeti, çoklu hat (churn oranına etkileri 4 puandan az)."),
    ("Tekrar eden bilgi: ", "\"No internet service\" değeri 6 ayrı sütunda aynı 1.526 müşteriyi gösteriyor ve bu bilgi zaten InternetService = No "
                            "içinde var. Ayrıca TotalCharges, neredeyse tam olarak tenure × MonthlyCharges'a eşit (tenure ile korelasyonu 0,83)."),
])
add_figure("01_churn_distribution.png", "Hedef değişkenin dağılımı: müşterilerin %26,5'i şirketi bırakmış.", width_cm=8.5)
add_figure("02_numeric_distributions.png", "Sayısal değişkenlerin giden ve kalan müşterilerdeki dağılımı. Giden müşteriler daha yeni ve daha pahalı paketlerde.", width_cm=16)
add_figure("04_churn_rate_by_category.png", "Kategori bazında churn oranı (kesikli çizgi genel oran). Değişkenler ayırt edicilik gücüne göre sıralı.", width_cm=16)
add_figure("05_correlation_matrix.png", "Sayısal değişkenlerin korelasyon matrisi. TotalCharges, tenure ve MonthlyCharges ile güçlü ilişkili.", width_cm=9)

# ---------------- 3.2
doc.add_heading("3.2 Veri temizliği", level=2)
doc.add_heading("Karar: 11 boş TotalCharges değeri için iki alternatif", level=3)
add_table(
    ["Seçenek", "Artısı", "Eksisi"],
    [
        ["A: Boşları 0 ile doldur", "İş mantığına uygun (henüz ödeme yok); hiç veri kaybı yok; model yeni müşterileri de görmeyi öğrenir", "—"],
        ["B: 11 satırı sil", "En sade yol; kayıp sadece %0,16", "Gerçek hayatta tenure = 0 olan müşteriler gelecek; model bunu hiç görmemiş olur"],
    ],
    col_widths_cm=[4, 6.5, 6],
)
add_paragraph(
    "A seçeneğini seçtim. Boşluğun nedenini biliyordum, dolayısıyla doğru değer belliydi: 0. Ortalama (yaklaşık 2.280) koysaydım, hiç ödeme "
    "yapmamış bir müşteriye uydurma bir geçmiş yazmış olurdum. Kodda ayrıca bir güvenlik kontrolü bıraktım: \"eksik olan her satırın tenure "
    "değeri 0 mı?\" Veri bir gün değişirse kod sessizce yanlış doldurmak yerine hata verip duracak."
)
add_bullets([
    "customerID sütununu attım: 7.043 satırın hepsinde farklı, tahmin gücü yok.",
    "Aykırı değerlere dokunmadım: hepsi gerçekçi aralıktaydı (0–72 ay, 18–119 aylık ücret), veri hatası değil.",
    "Kimlik atıldıktan sonra 22 satırın birebir aynı olduğunu gördüm. Silmedim: farklı müşterilerin tesadüfen aynı profilde olması mümkün. "
    "Bu kararı denetim adımında tekrar ele aldım.",
    "Sonuç: 7.043 satır × 20 sütun, eksik değer yok, hedef dağılımı değişmedi.",
])

# ---------------- 3.3
doc.add_heading("3.3 Encoding, ölçekleme ve train/test ayrımı", level=2)
add_table(
    ["Seçenek", "Ne yapar", "Artısı / Eksisi"],
    [
        ["A: Hepsi one-hot", "16 metin sütununun tamamını kategori başına 0/1 sütuna açar", "Elle müdahale yok; ama bilgi tekrar eder, yaklaşık 30 sütun olur"],
        ["B: Sadeleştirilmiş", "\"No internet/phone service\" → \"No\"; Yes/No sütunları 0/1; sadece InternetService, Contract, PaymentMethod one-hot",
         "Daha az sütun, daha yorumlanabilir; EDA bulgusunu doğrudan kullanır"],
    ],
    col_widths_cm=[3.5, 7, 6],
)
add_paragraph(
    "B'yi seçtim. \"No internet service\" bilgisi zaten InternetService = No sütununda duruyor; yedi yerde tekrarlamak hem gereksiz hem "
    "yorumu zorlaştırıyor. (Sütun sayısını yaklaşık 20 olarak tahmin etmiştim; gerçekte 26 çıktı. Bu bir hata değil, sadece yanlış bir tahmindi.)"
)
doc.add_heading("Veri sızıntısını önleme kuralım", level=3)
add_paragraph(
    "Bu projede en çok önem verdiğim kural şuydu: test verisinden hiçbir bilgi eğitime karışmamalı. Bunun için işlemleri ikiye ayırdım."
)
add_table(
    ["İşlem", "Ne zaman", "Neden güvenli?"],
    [
        ["\"No internet service\" → \"No\", Yes/No → 1/0", "Bölmeden önce", "Sabit kural; veriden hiçbir istatistik öğrenmiyor"],
        ["One-hot encoding (kategori listesi)", "Bölmeden sonra, yalnız eğitimde fit", "Kategori listesi eğitimden öğreniliyor"],
        ["StandardScaler (ortalama, std)", "Bölmeden sonra, yalnız eğitimde fit", "Test verisinden hesaplansaydı sızıntı olurdu"],
    ],
    col_widths_cm=[6, 4.5, 6],
)
add_paragraph(
    "Veriyi %80 eğitim (5.634 müşteri) ve %20 test (1.409 müşteri) olarak böldüm. stratify=y ile iki parçada da churn oranı %26,54 kaldı; "
    "random_state=42 ile sonuçlar tekrarlanabilir. Kontrol olarak ölçeklenmiş sütunlara baktım: eğitimde ortalama 0, standart sapma 1; testte "
    "ise −0,02 ile −0,04 arası. Testte tam 0 ve 1 çıkmamasını bilerek bir sağlık işareti olarak aldım: scaler test verisine hiç bakmamış demek."
)

# ---------------- 3.4
doc.add_heading("3.4 Denetim: kendi kodumu bir denetçi gibi kontrol ettim", level=2)
add_paragraph(
    "Modele geçmeden önce kendime kalıcı bir kural koydum: temizlik ve ön işlemeden sonra, model eğitilmeden hemen önce kodu bir denetçi gözüyle "
    "baştan sona kontrol edip yazılı rapor çıkaracak, onayımı almadan model eğitmeyecektik. 22 kontrol çalıştırdım: 16 geçti, 6 uyarı verdi, hiçbiri başarısız olmadı."
)
add_bullets([
    ("Hedef sızıntısı yok: ", "Özelliklerde hedef sütun yok. Her özelliğin tek başına hedefi tahmin gücüne baktım; en yüksek AUC 0,735 (tenure). "
                              "Hedefi sızdıran bir sütun tek başına neredeyse mükemmel tahmin yapardı."),
    ("Train/test sızıntısı yok: ", "Bölmeyi sıfırdan yeniden üretip kayıtlı dosyalarla karşılaştırdım; satırlar ve etiketler hizalı. Tenure'ı elle, "
                                   "yalnız eğitim istatistikleriyle ölçekleyince testteki kayıtlı değerlerle birebir tuttu."),
    ("Mantık hatası yok: ", "Interneti olmayan müşterilerin 6 ek hizmeti de 0; her one-hot grubu satır başına tam 1 topluyor; eksik değer yok."),
])
doc.add_heading("Uyarılar ve aldığım kararlar", level=3)
add_table(
    ["Bulgu", "Önem", "Aldığım karar"],
    [
        ["22 tekrar satırdan 13'ü test setine denk gelmiş", "Düşük (en fazla ~%0,5 puan)", "Silme, raporda belirt"],
        ["Ölçeklenmiş eğitim verisiyle çapraz doğrulama küçük bir sızıntı riski taşır", "Orta", "Ham veriyi de kaydet; modelleme Pipeline içinde, her katmanda yeniden fit"],
        ["TotalCharges ile tenure korelasyonu 0,83; tam one-hot kusursuz doğrusal bağımlılık yaratıyor", "Düşük/orta", "L2 düzenlileştirme; TotalCharges'ı çıkarma deneyi"],
        ["Tenure anlık görüntü ölçümü (giden müşteride ayrılma anında donmuş)", "Bilgilendirme", "Atma; sınırlılık olarak raporla"],
        ["Test seti disiplini", "Kural", "Test kilitli; seçimler yalnız eğitimde 5 katmanlı CV ile; test sonda bir kez"],
    ],
    col_widths_cm=[7.5, 3.3, 6],
)

# ---------------- 3.5
doc.add_heading("3.5 Modelleme", level=2)
add_table(
    ["Seçenek", "İçerik", "Artısı / Eksisi"],
    [
        ["A", "Baseline + sadece lojistik regresyon", "Yorumlanabilir ve sade; ama daha güçlü bir model varsa görmeyiz"],
        ["B", "Baseline + lojistik regresyon + HistGradientBoosting (ağaç tabanlı)",
         "\"Basit model yeterli mi?\" sorusunu veriyle cevaplar; biraz daha fazla iş"],
    ],
    col_widths_cm=[2, 7, 7.5],
)
add_paragraph(
    "B'yi seçtim. Üç model kurdum: hiçbir şey öğrenmeyen \"herkes kalır\" baseline'ı, L2'li lojistik regresyon ve gradyan artırma. "
    "Sınıf dengesizliği için ikisinde de dengeli sınıf ağırlığı kullandım. Hiperparametre ayarı ile skor ölçümünü aynı veride yapmamak için "
    "iç içe (nested) çapraz doğrulama kullandım: dış döngü (5 katman) skoru ölçüyor, her dış katmanın eğitim kısmında iç döngü (3 katman) en iyi ayarı seçiyor."
)
cv_rows = [
    ["Dummy (herkes kalır)", "0,735", "0,000", "0,000", "0,000", "0,500", "0,265"],
    ["Lojistik Regresyon", "0,748 ± 0,018", "0,800 ± 0,044", "0,516 ± 0,022", "0,627 ± 0,028", "0,846 ± 0,014", "0,659 ± 0,021"],
    ["HistGradientBoosting", "0,748 ± 0,016", "0,821 ± 0,029", "0,516 ± 0,019", "0,634 ± 0,021", "0,850 ± 0,013", "0,667 ± 0,022"],
]
add_paragraph("Eğitim setinde iç içe 5 katmanlı çapraz doğrulama sonuçları (eşik 0,50; ortalama ± standart sapma):", bold=True)
add_table(["Model", "Accuracy", "Recall", "Precision", "F1", "ROC-AUC", "PR-AUC"], cv_rows,
          col_widths_cm=[3.8, 2.2, 2.2, 2.2, 2.2, 2.2, 2.2], font_size=8.5)
doc.add_heading("Bu tablodan çıkardıklarım", level=3)
add_bullets([
    ("Accuracy yanıltıcıydı: ", "Baseline bile %73,5 accuracy alıyor. Modellerin accuracy'si (%74,8) buna çok yakın görünüyor, ama baseline hiçbir "
                                "gidecek müşteriyi yakalamazken modeller yaklaşık %80'ini yakalıyor. Bu yüzden Recall, Precision, F1 ve AUC'ye baktım."),
    ("İki model berabere: ", "ROC-AUC farkı 0,004; katmanlar arası dalgalanma 0,013. Fark gürültü sınırında."),
    ("Ağaç modelinin etkileşim avantajı çıkmadı: ", "En iyi gradyan artırma modeli her katmanda tek bölmeli (max_depth = 1) ağaçları seçti; yani veri toplamsal, "
                                                    "doğrusala yakın bir yapıda."),
    ("Izgara kenarı hatası: ", "İlk denemede ayar değerleri arama ızgarasının kenarında seçilmişti (C = 10, max_depth = 2); bu, aramanın bitmediğini gösterir. "
                              "Izgarayı genişletip yeniden çalıştırdım. Skorlar sabitlendi; daha fazla ayar aramak kazanç getirmiyordu."),
    ("TotalCharges deneyi: ", "Sütunu çıkarınca ROC-AUC en fazla 0,0015 düştü (ihmal edilebilir); yine de hafif lehte olduğu için tuttum."),
])
add_figure("06_roc_pr_curves_oof.png", "ROC ve Precision-Recall eğrileri (çapraz doğrulama dışı tahminlerle). Her iki model baseline'ın çok üstünde.", width_cm=16)
doc.add_heading("Nihai model kararı", level=3)
add_paragraph(
    "İki model berabere olduğu için basit ve yorumlanabilir olanı, lojistik regresyonu seçtim. Aynı performansı veren daha sade bir model, iş ekibine "
    "\"hangi faktör riski ne kadar artırıyor\" sorusunu anlatabildiği için daha değerli."
)

# ---------------- 3.6
doc.add_heading("3.6 Karar eşiği: 0,50 mi, başka bir değer mi?", level=2)
add_paragraph(
    "Model her müşteri için 0 ile 1 arasında bir risk skoru üretiyor. Hangi skordan sonra müşteriyi \"riskli\" sayacağımı eşik belirliyor. "
    "Eşik yükseldikçe daha az müşteriyi arıyorum ve daha isabetli oluyorum, ama gidecek müşterilerin daha fazlasını kaçırıyorum."
)
add_table(
    ["Eşik", "Recall", "Precision", "F1", "Aranan müşteri"],
    [["0,45", "0,83", "0,49", "0,618", "%45"],
     ["0,50", "0,80", "0,52", "0,627", "%41"],
     ["0,55", "0,76", "0,54", "0,633", "%38"],
     ["0,60", "0,72", "0,57", "0,636", "%33"]],
    col_widths_cm=[2.5, 3, 3, 3, 4],
)
doc.add_heading("Maliyet bazlı analiz", level=3)
add_paragraph(
    "Bir müşteriyi kaybetmenin maliyetini 5 birim, elde tutma kampanyasının maliyetini 1 birim varsaydım. Kampanya, aradığım gidecek müşteriyi "
    "elde tutarsa +4 (5 − 1), boşa giderse −1 kazandırır. Kampanyanın başarı oranı bilinmediği için üç senaryo denedim."
)
add_table(
    ["Kampanya başarı oranı", "En kârlı eşik", "Kazanç / müşteri", "0,50'deki kazanç"],
    [["%100", "0,37", "0,664", "0,650"], ["%70", "0,54", "0,336", "0,332"], ["%50", "0,68", "0,146", "0,119"]],
    col_widths_cm=[4.5, 3.5, 4, 4.5],
)
add_paragraph(
    "En iyi eşik 0,37 çıkınca, ilk kuralım (\"0,50 civarı çıkarsa 0,50\") birebir sağlanmadı; bu yüzden test setini açmadan kararı yeniden tarttım. "
    "0,37 ile 0,50 arasındaki kazanç farkı müşteri başına sadece 0,014 birimdi (yaklaşık %2) ve bootstrap güven aralığı [−0,001; +0,029] sıfırı "
    "kapsıyordu: istatistiksel olarak ayırt edilemiyordu. Üstelik kampanya başarısı düştükçe en iyi eşik yükseliyordu (%70'te 0,54, %50'de 0,68); "
    "yani 0,50 üç senaryoda da optimuma yakındı, 0,37 ise düşük başarıda zayıflıyordu. Eşiği 0,50 olarak seçtim."
)
add_figure("09_cost_based_threshold.png", "Eşiğe göre müşteri başına net kazanç (kayıp = 5, kampanya = 1) üç kampanya başarı senaryosunda.", width_cm=13)

# ---------------- 3.7
doc.add_heading("3.7 Test seti ile final değerlendirme", level=2)
add_paragraph(
    "Model, eşik ve hiperparametreler test öncesinde bir dosyaya kilitlendi. Modeli tüm eğitim setinde eğitip test setini yalnızca bir kez açtım; "
    "sonuçlara bakıp hiçbir şeyi değiştirmedim."
)
metric_names = {"accuracy": "Accuracy", "recall": "Recall (churn)", "precision": "Precision (churn)",
                "f1": "F1", "roc_auc": "ROC-AUC", "pr_auc": "PR-AUC"}
test_rows = []
for key, label in metric_names.items():
    r = comparison.loc[key]
    test_rows.append([label, fmt(r["dummy_test"]), fmt(r["cv_mean"]), fmt(r["test"]), r["test_95ci"].replace(", ", " ; ").replace(".", ","),
                      "tamam" if r["alarm"] == "ok" else "KONTROL"])
add_table(["Metrik", "Baseline", "CV (eğitim)", "Test", "Test %95 güven aralığı", "CV ile tutarlı mı?"], test_rows,
          col_widths_cm=[3.5, 2.3, 2.6, 2.3, 4.2, 2.8], font_size=9)
add_paragraph(
    f"Hata tablosu: {conf['TN']} doğru \"kalır\", {conf['TP']} doğru \"gider\", {conf['FP']} boşa alarm, {conf['FN']} kaçırılan müşteri. "
    "Hiçbir metrik CV ortalamasından iki standart sapmadan fazla uzaklaşmadı (en büyük sapma PR-AUC'de, −1,5 standart sapma). "
    "Test skorlarının CV'den çok hafif düşük çıkması beklenen bir durum; aşırı uyum ya da sızıntı belirtisi yok."
)
add_figure("09_test_confusion_matrix.png", "Test setinde karışıklık matrisi (eşik = 0,50).", width_cm=8.5)
add_figure("10_test_roc_pr_curves.png", "Test setinde ROC ve Precision-Recall eğrileri; kırmızı nokta seçtiğim 0,50 eşiği.", width_cm=16)

doc.add_heading("Finansal sonuç", level=3)
fin_rows = [[f"%{int(r.campaign_success_rate * 100)}", fmt(r.model_benefit_per_customer), fmt(r.contact_everyone), "0,000"]
            for r in financial.itertuples()]
add_table(["Kampanya başarı oranı", "Model", "Herkesi ara", "Kimseyi arama"], fin_rows, col_widths_cm=[4.5, 3.5, 4, 4.5])
add_paragraph(
    "Model, üç senaryonun hepsinde hem \"herkesi ara\" hem \"kimseyi arama\" stratejisinden daha kârlı. Kampanya başarısı %70'e düşse bile pozitif "
    "kalıyor; \"herkesi ara\" ise bu durumda zarar ediyor."
)

doc.add_heading("Hangi faktörler belirleyici?", level=3)
add_paragraph(
    "Her ham özelliği tek tek karıştırıp modelin ROC-AUC'sinin ne kadar düştüğüne baktım (permutation importance). Sıralama: "
    "InternetService, tenure, MonthlyCharges, Contract, StreamingMovies, StreamingTV, TotalCharges. Cinsiyet, Partner, Dependents gibi demografik sütunlar önemsiz çıktı."
)
add_paragraph(
    "Dikkat: Contract EDA'da en güçlü tek değişkendi, ama tenure ve InternetService ile iç içe olduğu için karıştırıldığında model bilgiyi diğer sütunlardan "
    "kısmen geri alıyor; önemi düşük görünüyor. Bu, onun önemsiz olduğu anlamına gelmez; korelasyonlu özelliklerde bu yöntem önemi bölüştürür."
)
add_figure("11_permutation_importance.png", "Test setinde permutation importance: özellik karıştırılınca ROC-AUC ne kadar düşüyor.", width_cm=12)

doc.add_heading("Katsayıların iş yorumu (odds oranları)", level=3)
add_paragraph(
    "Lojistik regresyonda bir özelliğin odds oranı, \"diğer her şey aynıyken\" o özelliğin riski kaç kat artırdığını gösterir. "
    "Çok kategorili sütunlarda (sözleşme, internet türü, ödeme yöntemi) tek bir kategorinin katsayısı bir referans noktasına göre "
    "değil; bu yüzden aşağıda kategorileri aynı grup içinde birbirleriyle karşılaştırdım."
)
coef = odds["coefficient"]
ratio = lambda a, b: float(pd.Series([coef[a] - coef[b]]).apply(lambda v: 2.718281828459045 ** v).iloc[0])
compare_rows = [
    ["Aylık sözleşme ↔ iki yıllık sözleşme", fmt(ratio("Contract_Month-to-month", "Contract_Two year"), 2), "Aylık sözleşmede risk yaklaşık 4 kat"],
    ["Aylık sözleşme ↔ bir yıllık sözleşme", fmt(ratio("Contract_Month-to-month", "Contract_One year"), 2), "Aylık sözleşmede risk yaklaşık 2 kat"],
    ["Fiber optik ↔ DSL", fmt(ratio("InternetService_Fiber optic", "InternetService_DSL"), 2), "Fiber optikte risk çok daha yüksek"],
    ["Elektronik çek ↔ otomatik banka havalesi", fmt(ratio("PaymentMethod_Electronic check", "PaymentMethod_Bank transfer (automatic)"), 2), "Elektronik çekte risk yaklaşık 1,5 kat"],
    ["Elektronik çek ↔ otomatik kredi kartı", fmt(ratio("PaymentMethod_Electronic check", "PaymentMethod_Credit card (automatic)"), 2), "Elektronik çekte risk yaklaşık 1,5 kat"],
]
add_table(["Karşılaştırma (aynı grup içinde)", "Odds oranı", "Yorum"], compare_rows, col_widths_cm=[7.2, 2.5, 6.8], bold_last_col=False)
binary_rows = [
    ["tenure (1 standart sapma ≈ 24 ay artış)", fmt(odds.loc["tenure", "odds_ratio"]), "Abonelik süresi uzadıkça risk düşüyor"],
    ["StreamingMovies (var ↔ yok)", fmt(odds.loc["StreamingMovies", "odds_ratio"]), "Film akışı olanlarda risk daha yüksek"],
    ["StreamingTV (var ↔ yok)", fmt(odds.loc["StreamingTV", "odds_ratio"]), "TV akışı olanlarda risk daha yüksek"],
]
add_table(["Özellik", "Odds oranı", "Yorum"], binary_rows, col_widths_cm=[7.2, 2.5, 6.8])
add_paragraph(
    "Bir uyarı: MonthlyCharges'ın katsayısı negatif çıktı (odds oranı 0,11), bu sezgiye ters görünüyor. Aylık ücret zaten internet türü ve akış hizmetleriyle "
    "çok iç içe olduğu için model etkiyi bu sütunlar arasında paylaştırıyor. Bu yüzden katsayıları tek tek değil, birlikte okumak gerekiyor."
)

# ================================================================== 4. RECOMMENDATIONS
doc.add_heading("4. İş Önerileri", level=1)
add_bullets([
    ("Aylık sözleşmedeki fiber optik müşterilerini öncelikli hedefle. ", "Fiber optik, riski en çok artıran faktör; aylık sözleşme ise en güçlü tek sinyaldi."),
    ("Uzun sözleşmeye geçişi teşvik et. ", "İki yıllık sözleşmede churn oranı %2,8 (aylıkta %42,7); katsayılar da aynı yönde."),
    ("Elektronik çekle ödeyenleri otomatik ödemeye yönlendir. ", "Elektronik çekte churn oranı %45,3; otomatik ödeme yöntemlerinde %15–17. Modelde de elektronik çek, otomatik yöntemlere göre yaklaşık 1,5 kat riskli."),
    ("İlk 6 ayda proaktif temas kur. ", "Yeni müşterilerin yaklaşık yarısı ilk 6 ayda gidiyor (%52,9)."),
    ("Modeli skorlama aracı olarak kullan. ", "Her müşteriye risk skoru ver; skoru 0,50'yi geçenleri kampanya listesine al. Kampanya başarı oranı ölçüldükçe eşiği yeniden hesapla."),
])

# ================================================================== 5. LIMITATIONS
doc.add_heading("5. Sınırlılıklar", level=1)
add_bullets([
    "Test seti 1.409 müşteriden oluşuyor; güven aralıkları geniş (ör. Recall için yaklaşık ±%4).",
    "Kampanya başarı oranını bilmiyorum. Finansal sonuçlar varsayıma dayalı; gerçek başarı oranı ölçülünce yeniden hesaplanmalı.",
    "Veri tek bir zaman kesitinden. Giden müşterinin abonelik süresi ayrıldığı anda donmuş, kalanlarınki hâlâ artıyor. Gerçek kullanımda performans biraz farklı olabilir.",
    "22 tekrar eden satırı bıraktım; test setindeki etkisi en fazla yaklaşık %0,5 puan.",
    "Eşik 0,50, maliyet analizinde 0,37'ye göre nominal olarak yaklaşık %2 daha az kârlı; fark istatistiksel olarak anlamsız ve 0,50 daha sağlam.",
    "Model nedensellik göstermez: \"fiber optik müşteriler gidiyor\" demek, fiber optiğin gidişe neden olduğunu kanıtlamaz (fiyat, hizmet kalitesi, rekabet gibi gizli etkenler olabilir).",
])

# ================================================================== 6. LESSONS
doc.add_heading("6. Bu Projeden Öğrendiklerim", level=1)
add_bullets([
    ("Veride gizli sorunlar olur. ", "isnull() sıfır dese bile TotalCharges'ta 11 gizli boşluk vardı. Sütun tiplerine ve değerlere gerçekten bakmak gerekiyor."),
    ("Dengesiz veride accuracy yanıltıcı. ", "Hiçbir şey öğrenmeyen model %73,5 accuracy alıyordu. Recall, Precision, F1 ve AUC'ye bakmadan modelin değerini anlayamazdım."),
    ("Veri sızıntısı sinsi bir hata. ", "Ölçekleyiciyi ve encoder'ı yalnızca eğitime fit etmek, ham veriyle Pipeline kullanmak ve test setini kilitlemek skorların dürüst kalmasını sağladı."),
    ("Kodumu kendim denetlemek işe yarıyor. ", "Denetim adımı büyük bir hata bulmadı, ama kurduğum \"sızıntı yok\" standardının küçük bir açığını (çapraz doğrulamada ölçekleme) yakalayıp kapattı."),
    ("Basit model çoğu zaman yeter. ", "Karmaşık model basit olanı anlamlı şekilde geçemedi; daha yorumlanabilir olanı seçtim."),
    ("Eşik bir iş kararıdır. ", "Model skor üretir; kimi arayacağımı maliyetler belirler. Aynı model farklı kampanya maliyetlerinde farklı eşik gerektirir."),
    ("Ayar aramasında kenarlara dikkat. ", "Seçilen değer ızgaranın kenarındaysa arama bitmemiş olabilir; bunu fark edip ızgarayı genişlettim."),
    ("Kararlarımı yazmak sonradan çok yardımcı oldu. ", "Aralarla çalıştığım için her oturumda nerede kaldığımı proje_durumu.md dosyasından okuyabildim."),
])

# ================================================================== APPENDIX
doc.add_heading("Ek: Proje Dosyaları", level=1)
add_table(
    ["Dosya", "İçeriği"],
    [
        ["01_eda.ipynb", "Keşifsel veri analizi"],
        ["02_cleaning.ipynb → telco_clean.csv", "Veri temizliği"],
        ["03_preprocessing.ipynb → processed/", "Encoding, ölçekleme, train/test ayrımı"],
        ["03b_audit.py, denetim_raporu.md", "Sızıntı ve mantık denetimi (22 kontrol)"],
        ["04_modeling.ipynb → results/", "Baseline, lojistik regresyon, gradyan artırma; iç içe CV"],
        ["04b_cost_threshold.ipynb", "Maliyet bazlı eşik analizi"],
        ["05_evaluation.ipynb", "Test setinde final değerlendirme"],
        ["06_build_report.py", "Bu raporu üreten script"],
        ["proje_durumu.md", "Süreç hafızası ve karar günlüğü"],
        ["figures/", "Tüm grafikler (12 PNG)"],
    ],
    col_widths_cm=[7, 9.5],
)

doc.save(OUTPUT_PATH)
print("Saved:", OUTPUT_PATH.resolve(), "| figures:", figure_counter["n"])
