# Spektral Nabız — TÜBİTAK 2204-A (Streamlit)

ESP32 + EKG + OLED → Firebase → Streamlit sitesi → BPM/HRV analizi → frekans ve günlük yaşam önerisi. Sesli asistan: **Zeta**.

## Dosyalar
| Dosya | Görev |
|---|---|
| `app.py` | Ana uygulama, sayfalar |
| `zeta_nlu.py` | Zeta'nın komut anlama motoru (fiil × nesne çözümleme, yazım hatası toleransı) |
| `zeta_assistant.py` | Komut yürütme, onay akışı, sesli yanıt (ElevenLabs → tarayıcı sesi yedeği), isteğe bağlı LLM yedeği |
| `zeta_component/index.html` | Mikrofon, alkış algılama, sürekli dinleme, animasyonlu panel |
| `recommendations.py` | EKG sonucundan durum, frekans ve günlük yaşam önerisi |
| `content.py` | Bilimsel metinler, frekans rehberi, Zeta sunum metinleri |
| `ecg_processing.py` | Taban çizgisi giderme, R tepesi, BPM/SDNN/RMSSD |
| `auth.py`, `mailer.py` | Firebase girişi, e-posta doğrulama, Google OAuth, Gmail SMTP |
| `record_manager.py`, `database.py`, `ui_state.py` | Kayıtlar, Firebase, kalıcı arayüz ayarları |
| `tests/` | `bash tests/run_all.sh` |

## Kurulum
1. `pip install -r requirements.txt`
2. `.streamlit/secrets.toml.example` → Streamlit Cloud *Settings → Secrets* alanına gerçek değerlerle yapıştırın.
3. Firebase Authentication: **E-posta/Şifre** ve **Google** sağlayıcılarını açın; *Authorized domains* listesine `uygulamaniz.streamlit.app` ekleyin.
4. Dağıtımdan sonra uygulamayı **Reboot** edin.

## Google girişi (düzeltilen hata)
"Oturum doğrulaması başarısız" hatası, Google'a gidip dönerken Streamlit oturumunun sıfırlanması ve kaydedilen `state` değerinin kaybolmasından kaynaklanıyordu. Artık `state` ve PKCE doğrulayıcı **imzalı ve durumsuz** üretilir. Hâlâ hata alırsanız ekranda Google'ın verdiği gerçek neden yazılır:
- `redirect_uri_mismatch` → `GOOGLE_REDIRECT_URI`, Google Cloud *Authorized redirect URIs* ile birebir aynı olmalı (https, sondaki `/` dahil).
- `invalid_client` → Client ID/Secret hatalı.
- `INVALID_IDP_RESPONSE` → Firebase'in Google sağlayıcısındaki **Web client** ile aynı OAuth istemcisini kullanın (Google Cloud > Credentials > "Web client (auto created by Google Service)").

## E-posta doğrulama ve Gmail
- Hesap oluşturulunca Firebase, kullanıcının adresine doğrulama bağlantısı gönderir; **doğrulanmayan hesap siteye giremez** (uydurma e-posta engellenir). Önceden açılmış doğrulanmamış hesaplar da giriş ekranında doğrulamaya yönlendirilir.
- Doğrulama e-postası **Firebase'den** gelir (Firebase Console > Authentication > Templates'ten gönderen adı, konu ve metni Türkçeleştirin). Kendi Gmail'inizden doğrulama bağlantısı göndermek güvenli biçimde mümkün değildir.
- Doğrulanmış ilk girişte **Gmail SMTP** ile marka uyumlu *hoş geldiniz* e-postası gider. Kurulum: yeni bir Gmail hesabı açın (ör. `spektralnabiz.proje@gmail.com`) → Google Hesabı > Güvenlik > 2 Adımlı Doğrulama'yı açın → *Uygulama şifreleri*'nden 16 haneli şifre üretin → `SMTP_USER` ve `SMTP_APP_PASSWORD` olarak Secrets'e ekleyin. (Hesabı açmak sizin yapmanız gereken adımdır.)
- Sunucu tarafında zorlamak için Realtime Database kurallarına e-posta doğrulaması ekleyin:
```json
{"rules":{"users":{"$uid":{".read":"auth != null && auth.uid === $uid && auth.token.email_verified === true",
 ".write":"auth != null && auth.uid === $uid && auth.token.email_verified === true"}},
 "gruplar":{".read":"auth != null && auth.token.email_verified === true",".write":false}}}
```
ESP32 `gruplar` yoluna yazıyorsa `.write` kuralını cihazınızın kimlik doğrulamasına göre ayarlayın.

## Zeta
- Mikrofonu etkinleştir → **iki alkış** → Zeta kapatana kadar **sürekli dinler**; komuttan sonra veya anlayamazsa alkışa dönmez. "Mikrofonu kapat" (düğme ya da sesle) → yeniden açınca iki alkış beklenir. "Alkışsız başlat" düğmesi alkış beklemeden dinletir.
- Komutlardan sonra *"Komut algılandı. …yapıyorum"*; anlaşılmazsa *"Komutu algılayamadım, lütfen tekrar söyleyiniz."*
- Uzaktan konuşma: *Hassasiyet* seçeneği mikrofonu yazılımla güçlendirir (yeni Chrome sürümlerinde konuşma tanımaya da iletilir; eski sürümlerde tarayıcı varsayılan girişini kullanır). Yine de mikrofonu ağza yakın tutmak en etkili yöntemdir.
- Örnek komutlar: *test sinyali modunu aç/aktifleştir/başlat/kapat/durdur*, *canlı akışı otomatik yenile*, *veriyi şimdi çek*, *raporlara git*, *grubun adını Ali yap*, *ölçümü bitir ve sonraki veriye geç*, *bana öneri ver*, *önerilen frekansı çal*, *kendini anlat*, *siteyi anlat*, *bana siteyi ve kendini anlatır mısın*, *veri tabanından siteye aktarılan şeyi anlat*, *hangi frekans hangi duyguya etki ediyor*, *kayıtları sil* (onay ister).
- Ses duyulmuyorsa: Zeta panelinin altındaki **"Zeta · yazıyla komut ve ses tanılama"** bölümünde ElevenLabs durumu ve gerçek hata nedeni yazar; ElevenLabs başarısız olursa tarayıcının kendi sesi otomatik devreye girer. ElevenLabs ücretsiz planda kütüphane seslerini API ile kullanmaya izin vermez.
- `ANTHROPIC_API_KEY` tanımlarsanız kural tabanlı motorun anlamadığı cümleler güvenli bir niyet listesine eşlenir (isteğe bağlı, gerçek anahtarla ayrıca denenmelidir).

## Önemli
- Zeta'nın kural tabanlı motoru ve öneri etiketleri araştırma prototipidir; tıbbi tanı değildir. Frekans eşleşmeleri deneysel hipotezdir (bkz. *Proje & Bilimsel Notlar*).
- Kaynakçayı jüriden önce orijinallerinden doğrulayın.
- Logo: yeni logoyu `assets/logo.png` ve `zeta_component/logo.png` üzerine kopyalayın.
