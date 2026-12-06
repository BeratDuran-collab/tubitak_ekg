"""Sitedeki bilgilendirme metinleri ve Zeta'nın sunum metinleri (tek kaynak).

Bilimsel ifadeler bilinçli olarak temkinli yazılmıştır: kanıt düzeyi belirtilir,
kesin tedavi/duygu-tanı iddiası yapılmaz. Kaynakları jüri öncesinde orijinallerinden doğrulayın.
"""
from __future__ import annotations

# ------------------------------------------------------------------ Frekanslar
# role: projedeki deneysel hipotez rolü (kanıtlanmış etki DEĞİL)
FREQUENCIES = [
    {"hz": 174, "claim": "Popüler “Solfej” literatüründe gerginlik ve fiziksel rahatlama ile ilişkilendirilir.",
     "science": "Bu frekansa özgü fizyolojik etki gösteren hakemli bir çalışma bilinmemektedir. Düşük perdeli, yavaş ve öngörülebilir sesler genel olarak sakinleştirici algılanabilir; bu etki frekansın kendisinden çok ses karakterine ve kişisel tercihe bağlıdır.",
     "role": "Yüksek uyarılma durumunda ‘düşük perdeli rahatlatıcı uyaran’ hipotezi olarak test edilir.", "tag": "Düşük perde"},
    {"hz": 396, "claim": "Popüler anlatımda korku ve suçluluk duygularının azaltılmasıyla ilişkilendirilir.",
     "science": "Özgül duygusal etkisini destekleyen kontrollü kanıt yoktur. Kaygıda kanıt, daha çok yavaş müzik, ritmik/öngörülebilir sesler ve yavaş nefes egzersizleri için bildirilmiştir.",
     "role": "Gerginlik/kaygı eğilimi gösteren kayıtlarda alternatif uyaran olarak denenir.", "tag": "Gerginlik"},
    {"hz": 432, "claim": "“Doğal akort” olarak tanıtılır; daha sakinleştirici olduğu öne sürülür.",
     "science": "432 Hz ve 440 Hz akortlu müziği karşılaştıran küçük bir çift-kör çapraz pilot çalışmada (Calamassi & Pomponi, 2019) 432 Hz'de kalp hızının ortalama birkaç atım/dk daha düşük bulunmuştur. Örneklem küçüktür ve bulgu tekrarlanmaya muhtaçtır; kesin etki olarak sunulamaz.",
     "role": "Dinlenik/sakin durumun sürdürülmesinde referans uyaran olarak kullanılır.", "tag": "Sakinlik"},
    {"hz": 528, "claim": "Popüler anlatımda “dönüşüm / onarım” frekansı olarak geçer.",
     "science": "“DNA onarımı” gibi iddialar bilimsel dayanaktan yoksundur. 528 Hz akortlu müzikle stres belirteçlerinde (ör. tükürük kortizolü) değişim bildiren küçük pilot çalışmalar vardır (Akimoto ve ark., 2018); bunlar öncül niteliktedir ve bağımsız tekrarlara ihtiyaç duyar.",
     "role": "Düşük enerji/yorgunluk eğiliminde ‘pozitif ruh hali’ hipotezi olarak test edilir.", "tag": "Enerji"},
    {"hz": 639, "claim": "Popüler anlatımda ilişkiler ve uyumla ilişkilendirilir.",
     "science": "Sosyal bağ veya ilişki üzerine özgül etkisine dair bilimsel kanıt yoktur. Müziğin sosyal ve duygusal bağlamı, tek bir saf tonun etkisinden daha belirleyicidir.",
     "role": "Heyecanlı/enerjik ancak dengeli durumda ‘uyumlu, orta perdeli’ uyaran olarak denenir.", "tag": "Uyum"},
    {"hz": 741, "claim": "Popüler anlatımda zihinsel berraklık ve ifade ile ilişkilendirilir.",
     "science": "Bilişsel performansı artırdığına dair özgül kanıt yoktur. Yüksek perdeli sürekli tonlar bazı kişilerde rahatsız edici bulunabilir; ses seviyesi düşük tutulmalıdır.",
     "role": "Odak/görev aşamasında ‘uyarıcı, yüksek perdeli’ uyaran olarak denenir.", "tag": "Odak"},
]
FREQ_BY_HZ = {f["hz"]: f for f in FREQUENCIES}

FREQUENCY_GENERAL = (
    "Frekans önerileri bu projede kanıtlanmış bir tedavi değil, EKG ile sınanan deneysel bir hipotezdir. "
    "“Solfej frekansları” (174, 396, 432, 528, 639, 741 Hz) adıyla dolaşan eşleştirmelerin kökeni popüler literatürdür; "
    "bu frekansların belirli duyguları değiştirdiğini gösteren güçlü, tekrarlanmış ve hakemli bir kanıt bulunmamaktadır. "
    "Buna karşılık literatürde daha iyi desteklenen etkiler vardır: yavaş ve öngörülebilir müzik stres göstergelerini azaltabilir "
    "(de Witte ve ark., 2020), dakikada yaklaşık 6 nefes hızındaki yavaş solunum kalp hızı değişkenliğini artırabilir "
    "(Zaccaro ve ark., 2018; Lehrer ve Gevirtz, 2014) ve binaural vuruşlar kaygı üzerinde küçük ila orta düzeyde etki gösterebilir "
    "(Garcia-Argibay ve ark., 2019), ancak sonuçlar çalışmalar arasında tutarsızdır. "
    "Projemiz tam olarak bu soruyu inceler: belirli ses uyaranları sırasında BPM, SDNN ve RMSSD gibi göstergeler anlamlı biçimde değişiyor mu?"
)

# ------------------------------------------------------------------ Zeta sunum metinleri
ZETA_SELF = (
    "Ben Zeta, Spektral Nabız projesinin sesli asistanıyım. Siteyi yönetmeye yardımcı olurum: canlı EKG akışını başlatıp durdurabilir, "
    "test sinyalini açıp kapatabilir, sayfalar arasında gezdirebilir, ölçümü kaydedip sonraki veriye geçebilir, geçmiş raporları açabilir "
    "ve EKG sonucuna göre frekans ile günlük yaşam önerileri sunabilirim. İki alkışla uyanır, komutunuzu doğal cümlelerle anlarım. "
    "Önemli bir not: Ben tıbbi tanı koymam; önerilerim araştırma prototipinin deneysel çıktılarıdır."
)
ZETA_SITE = (
    "Spektral Nabız, TÜBİTAK 2204-A kapsamında geliştirilen bir araştırma prototipidir. ESP32 ve EKG sensörüyle ölçülen kalp elektriği, "
    "veri tabanı üzerinden siteye aktarılır. Site bu sinyalden R tepelerini bulur, kalp atış hızını ve kalp hızı değişkenliğini hesaplar; "
    "ölçüm geçerliyse kişinin fizyolojik uyarılma durumuna göre bir ses frekansı ve günlük yaşam önerisi sunar. "
    "Amaç, ses frekanslarının ve görsel uyaranların fizyolojik tepkiler üzerindeki etkisini nesnel biçimde incelemektir."
)
ZETA_PURPOSE = (
    "Sitenin amacı, görsel ve işitsel uyaranlara verilen fizyolojik tepkileri EKG üzerinden nesnel olarak ölçmek ve bu ölçümlere "
    "dayanarak deneysel frekans ve yaşam tarzı önerileri üretmektir. Temel soru şudur: belirli ses uyaranları sırasında kalp hızı "
    "ve kalp hızı değişkenliği anlamlı biçimde değişiyor mu? Proje, tedavi iddiasında bulunmaz; hipotezleri veriyle sınar."
)
ZETA_RUN = (
    "Site Python ve Streamlit ile çalışır ve Streamlit Cloud üzerinde yayınlanır. Kullanıcı girişi Firebase Authentication ile, "
    "e-posta doğrulamasıyla yapılır. Ölçüm kayıtları kullanıcıya özel olarak Firebase Realtime Database'de saklanır. "
    "Sinyal işleme NumPy ile yapılır; grafikler Plotly ile çizilir. Ben, yani Zeta, tarayıcının konuşma tanıma özelliğiyle sizi dinler, "
    "komutunuzu niyet çözümlemesiyle anlar ve ElevenLabs ses sentezi ile yanıt veririm."
)
ZETA_PIPELINE = (
    "Veri hattı şöyle işler. ESP32, EKG sensöründen aldığı analog sinyali on iki bit çözünürlükle örnekler ve OLED ekranda durumu gösterir. "
    "Örnekleri, örnekleme frekansı, sıra numarası ve zaman damgasıyla birlikte Firebase Realtime Database'e yazar. "
    "Site bu paketi okur, sıra numarasına bakarak yalnızca yeni paketleri tampona ekler, taban çizgisini temizler, R tepelerini bulur, "
    "RR aralıklarını çıkarır ve BPM, SDNN ile RMSSD değerlerini hesaplar. Ölçüm geçerliyse sonuç, öneri motoruna aktarılır."
)
ZETA_BOTH = ZETA_SELF + " " + ZETA_SITE
ZETA_HELP = (
    "Şunları yapabilirim: test sinyalini açıp kapatmak, canlı akışı ve yumuşatmayı yönetmek, veriyi çekmek, sayfalar arasında gezdirmek, "
    "grup adını ayarlamak, ölçümü kaydedip sonraki veriye geçmek, kayıtları sıfırlamak, EKG sonucuna göre öneri vermek, "
    "önerilen frekansı dinletmek, kendimi, siteyi ve frekansları anlatmak. Farklı kelimelerle söyleyebilirsiniz; niyetinizi anlamaya çalışırım."
)

# ------------------------------------------------------------------ Sayfa metinleri
HARDWARE_MD = """
### Donanım katmanı
| Bileşen | Görev |
|---|---|
| **ESP32** | EKG sensörünün analog çıkışını 12 bit ADC ile örnekler, Wi-Fi ile veri tabanına gönderir. |
| **EKG analog ön uç modülü** | Elektrot sinyalini yükseltir ve filtreler. Kablolar/elektrotlar doğru yerleştirilmeli, temas jeli veya yeni elektrot kullanılmalıdır. |
| **OLED ekran** | Cihaz üzerinde bağlantı ve ölçüm durumunu gösterir. |

**ESP32 notu:** Wi-Fi etkinken ADC2 kanalları kullanılamaz; EKG girişi için **ADC1** pinleri (GPIO 32–39) tercih edilmelidir.
ESP32 ADC'si doğrusal olmayan bölgelere sahiptir; mutlak mV doğruluğu yerine R tepesi zamanlaması önemli olduğundan bu prototip için kabul edilebilir, ancak genlik yorumu yapılmamalıdır.

### Örnekleme frekansı ve zaman çözünürlüğü
100 Hz'de iki örnek arası 10 ms'dir. RMSSD gibi milisaniye düzeyindeki ölçümler için bu kaba bir çözünürlüktür.
HRV çalışmalarında genellikle **en az 250 Hz** önerilir. Bu uygulama, R tepesi konumunu parabolik interpolasyonla örnek-altı çözünürlüğe getirerek hatayı azaltır; yine de mümkünse 250 Hz ve üzerinde örnekleme önerilir.

### Veri paketi biçimi
Uygulama Firebase'den şu alanları okur: `samples` (örnek listesi), `fs` (Hz), `seq` (sıra numarası), `timestamp`.
Aynı `seq` değeri iki kez eklenmez; `seq` yoksa paket içeriğinin özeti ile tekrar ayıklanır.

### Ön işleme zinciri
1. **Kalite kontrolü:** örnek sayısı, düz sinyal (temassızlık), ADC kırpılması (0/4095 rayları), aşırı tekrar eden uç değerler.
2. **Taban çizgisi giderme:** ~0,6 sn'lik hareketli ortalama çıkarılır (solunum ve elektrot kaymasını bastırır).
3. **Hafif yumuşatma:** ~25 ms'lik pencere ile yüksek frekanslı gürültü azaltılır.
4. **Polarite düzeltme:** elektrotlar ters bağlandıysa sinyal çevrilir.
5. **R tepesi bulma:** uyarlanabilir eşik (%40) ve 300 ms'den kısa aralıkları engelleyen kural; T dalgası/gürültü kaynaklı küçük tepeler elenir.
6. **RR aralıkları:** 300–2000 ms dışı ve medyandan >%20 sapanlar artefakt sayılır; ardışık farklar yalnızca iki komşu RR de geçerliyse hesaplanır.
7. **Raporlama:** BPM her geçerli kayıtta; SDNN/RMSSD yalnızca ≥60 sn, ≥20 geçerli RR ve artefakt oranı ≤%30 ise raporlanır.

> **Güvenlik:** `/gruplar/{group_id}` yolu geriye dönük uyumluluk için okunur. Bu yolun herkesçe okunmaması için Firebase kurallarını ve cihaz yazma kimlik doğrulamasını ayrıca yapılandırın.
"""

SCIENCE_MD = """
### 1. Araştırma sorusu ve hipotez
**Soru:** Belirli görsel ve işitsel uyaranlar sırasında EKG'den türetilen kalp hızı (BPM) ve kalp hızı değişkenliği (SDNN, RMSSD) anlamlı biçimde değişir mi?
**Hipotez (H1):** Yavaş, öngörülebilir ve düşük şiddetli uyaranlar sırasında vagal etkiyi yansıtan RMSSD artar, BPM azalır. **H0:** Uyaran koşulları arasında fark yoktur.
Bu proje bir **hipotez sınama prototipidir**; hiçbir frekansın tedavi edici olduğunu iddia etmez.

### 2. Yöntem (önerilen protokol)
- Sakin ortam, oturur pozisyon, ölçüm öncesi en az 5 dk dinlenme; kafein/egzersiz sonrası ölçüm alınmaz.
- Her grup/kişi için **Dinlenme (baseline)** ardından uyaran aşamaları; sıra, öğrenme ve yorgunluk etkisini dengelemek için gruplar arasında değiştirilmelidir (counterbalancing).
- Her aşama için en az **60 sn** (tercihen daha uzun) kayıt; hareket ve konuşma minimumda tutulur.
- Ses seviyesi düşük ve sabit tutulur; işitme güvenliği için yüksek ses uygulanmaz.

### 3. Ölçümler
- **EKG ve R tepesi:** Kalbin elektriksel aktivitesi; R tepesi QRS kompleksinin en belirgin tepesidir.
- **RR aralığı ve BPM:** Ardışık R tepeleri arası süre; BPM = 60000 / RR(ms).
- **SDNN:** Normal atımlar arası aralıkların standart sapması; toplam değişkenliği yansıtır. Standart değerlendirme 5 dk veya 24 saatlik kayıtlarla yapılır (Task Force, 1996); daha kısa kayıtlarda doğrudan karşılaştırılamaz.
- **RMSSD:** Ardışık RR farklarının karekök ortalaması; ağırlıklı olarak parasempatik (vagal) modülasyonu yansıtır ve ~60 sn'lik ultra-kısa kayıtlarda göreli olarak kararlıdır (Shaffer & Ginsberg, 2017; Muñoz ve ark., 2015).
- **Referans aralıklar (sağlıklı yetişkin, kısa kayıt):** yaklaşık RMSSD 42 ms (19–75) ve SDNN 50 ms (32–93) (Nunan ve ark., 2010). Yaş, cinsiyet, kondisyon ve ölçüm koşulları değeri belirgin etkiler; bu değerler bireysel tanı eşiği değildir.

### 4. “Duygu durumu” çıkarımı ve sınırı
Düşük dinlenme HRV'si ile stres/kaygı ve zayıf duygu düzenlemesi arasında ilişki bildirilmiştir (Thayer & Lane, 2000). Ancak otonom sinir sistemi örüntüleri **duyguya özgü değildir**; öfke, kaygı, heyecan veya fiziksel eforun EKG izleri çakışabilir (Kreibig, 2010).
Bu nedenle uygulamadaki “durum etiketleri” (ör. *yüksek uyarılma*, *sakin*) **fizyolojik uyarılma düzeyine** dayalı kaba eğilim tahminleridir; kişinin öznel duygusunun ölçüsü değildir. Bilimsel kullanımda öznel ölçeklerle (ör. anket) birlikte değerlendirilmelidir.

### 5. Sınırlılıklar
- Otomatik R tepesi bulma yöntemi klinik olarak doğrulanmamıştır; referans EKG ile karşılaştırma gerekir.
- Hareket artefaktı, elektrot teması, düşük örnekleme frekansı ve kısa kayıt süresi sonuçları etkiler.
- Küçük örneklem ve kontrol grubu eksikliği genellenebilirliği sınırlar; uyaran sırası dengelenmeli, mümkünse sahte (placebo) uyaran koşulu eklenmelidir.
- Bu uygulama tıbbi tanı, teşhis veya tedavi amacı taşımaz.

### 6. Etik ve veri koruma
Katılımcılardan **bilgilendirilmiş onam** alınmalı, reşit olmayanlar için veli onayı alınmalıdır. 6698 sayılı KVKK kapsamında sağlık verisi **özel nitelikli kişisel veridir**:
bu nedenle gerçek ad yerine **kod veya takma ad** (ör. “Grup 1”, “K-07”) kullanılması, yalnızca gerekli veri toplanması ve verilerin erişim kontrollü saklanması önerilir.

### 7. Kaynakça (jüri öncesi orijinallerinden doğrulayın)
- Task Force of the ESC and NASPE (1996). *Heart rate variability: standards of measurement, physiological interpretation, and clinical use.* Circulation 93:1043–1065.
- Shaffer F., Ginsberg J.P. (2017). *An overview of heart rate variability metrics and norms.* Front Public Health 5:258.
- Nunan D., Sandercock G.R., Brodie D.A. (2010). *A quantitative systematic review of normal values for short-term HRV in healthy adults.* Pacing Clin Electrophysiol 33:1407–1417.
- Muñoz M.L. ve ark. (2015). *Validity of (ultra-)short recordings for heart rate variability measurements.* PLoS ONE 10(9):e0138921.
- Thayer J.F., Lane R.D. (2000). *A model of neurovisceral integration in emotion regulation and dysregulation.* J Affect Disord 61:201–216.
- Kreibig S.D. (2010). *Autonomic nervous system activity in emotion: a review.* Biol Psychol 84:394–421.
- Lehrer P.M., Gevirtz R. (2014). *Heart rate variability biofeedback: how and why does it work?* Front Psychol 5:756.
- Zaccaro A. ve ark. (2018). *How breath-control can change your life: a systematic review on psycho-physiological correlates of slow breathing.* Front Hum Neurosci 12:353.
- de Witte M. ve ark. (2020). *Effects of music interventions on stress-related outcomes: a systematic review and two meta-analyses.* Health Psychol Rev 15:294–324.
- Calamassi D., Pomponi G.P. (2019). *Music tuned to 440 Hz versus 432 Hz and the health effects: a double-blind cross-over pilot study.* Explore 15:283–290.
- Akimoto K. ve ark. (2018). *Effect of 528 Hz music on the endocrine system and autonomic nervous system.* Health 10:1159–1170.
- Garcia-Argibay M., Santed M.A., Reales J.M. (2019). *Efficacy of binaural auditory beats in cognition, anxiety, and pain perception: a meta-analysis.* Psychol Res 83:357–372.
"""

FREQ_INTRO_MD = (
    "Aşağıdaki frekanslar, popüler literatürde “Solfej frekansları” olarak geçen değerlerdir. Bu proje onları **tedavi aracı olarak değil, "
    "EKG ile sınanacak deneysel uyaranlar olarak** kullanır. Her frekans için üç şey ayrı tutulur: popüler iddia, bilimsel durum ve projedeki rol."
)
EVIDENCE_BOX_MD = """
**Kanıt düzeyi daha yüksek olan etkenler:**
- **Yavaş nefes** (~6 nefes/dk, ≈0,1 Hz): HRV'yi artırabilir (Lehrer & Gevirtz, 2014; Zaccaro ve ark., 2018).
- **Yavaş, öngörülebilir müzik:** stres göstergelerinde azalma bildirilir (de Witte ve ark., 2020).
- **Binaural vuruşlar:** kaygıda küçük–orta etki, sonuçlar tutarsız (Garcia-Argibay ve ark., 2019); stereo kulaklık gerekir.

**İşitme güvenliği:** Saf tonları düşük ses seviyesinde dinleyin; rahatsızlık, kulak çınlaması veya baş dönmesi olursa durdurun.
"""
