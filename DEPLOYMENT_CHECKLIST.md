# Dağıtım kontrol listesi
1. ZIP içeriğini GitHub deposunun köküne yükleyin (`app.py`, `assets/`, `zeta_component/`, `tests/` aynı kökte). `secrets.toml` yüklenmez.
2. Streamlit Cloud > Settings > Secrets: `.streamlit/secrets.toml.example` içindeki değerleri doldurun. Reboot edin.
3. Firebase: E-posta/Şifre + Google açık; Authorized domains'e uygulama adresi; Templates'te Türkçe doğrulama e-postası; README'deki kurallar.
4. Google Cloud: OAuth Web client → Authorized redirect URI = `GOOGLE_REDIRECT_URI` (birebir).
5. Gmail: yeni hesap + 2 adımlı doğrulama + uygulama şifresi → `SMTP_USER`, `SMTP_APP_PASSWORD`.
6. ElevenLabs: anahtar ve ses kimliği; sonra Zeta'da "Ses testi yap".
7. Tarayıcı: HTTPS, Chrome/Edge, mikrofon izni. Kontrol: `bash tests/run_all.sh`.
