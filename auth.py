"""Firebase kimlik doğrulama: e-posta/şifre (zorunlu e-posta doğrulaması) ve Google OAuth (PKCE).

Google girişindeki "Oturum doğrulaması başarısız" hatasının kök nedeni: Google'a yönlendirme tam sayfa
geçiştir; Streamlit oturumu (session_state) sıfırlandığından kaydedilen `state` geri dönüşte kaybolur.
Çözüm: state ve PKCE doğrulayıcı oturumda değil, HMAC ile imzalı ve durumsuz (stateless) üretilir.
"""
from __future__ import annotations
import base64, hashlib, hmac, re, secrets, time, urllib.parse
import requests
import streamlit as st
from config import secret
from database import get_profile, update_profile
from mailer import mail_configured, send_welcome

IDENTITY_URL = "https://identitytoolkit.googleapis.com/v1"
TOKEN_URL = "https://securetoken.googleapis.com/v1/token"
STATE_TTL = 15 * 60
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$")

ERRORS = {
    "EMAIL_EXISTS": "Bu e-posta ile zaten hesap var. Giriş yapmayı deneyin.",
    "OPERATION_NOT_ALLOWED": "Firebase Authentication içinde bu giriş yöntemini (E-posta/Şifre veya Google) etkinleştirin.",
    "INVALID_PASSWORD": "E-posta veya şifre hatalı.",
    "EMAIL_NOT_FOUND": "Bu e-posta ile kayıtlı hesap bulunamadı.",
    "INVALID_LOGIN_CREDENTIALS": "E-posta veya şifre hatalı.",
    "WEAK_PASSWORD": "Şifre en az 6 karakter olmalı.",
    "TOO_MANY_ATTEMPTS_TRY_LATER": "Çok fazla deneme yapıldı. Bir süre sonra tekrar deneyin.",
    "INVALID_API_KEY": "Firebase API anahtarı geçersiz.",
    "API_KEY_INVALID": "Firebase API anahtarı geçersiz.",
    "INVALID_EMAIL": "Geçerli bir e-posta adresi girin.",
    "USER_DISABLED": "Bu hesap devre dışı bırakılmış.",
    "MISSING_PASSWORD": "Şifre girin.",
    "INVALID_ID_TOKEN": "Oturum geçersiz. Lütfen yeniden giriş yapın.",
    "TOKEN_EXPIRED": "Oturum süresi doldu. Lütfen yeniden giriş yapın.",
    "INVALID_IDP_RESPONSE": "Google kimlik bilgisi Firebase tarafından kabul edilmedi. Firebase'de Google sağlayıcısının açık olduğunu ve "
                            "kullandığınız OAuth istemcisinin Firebase'in Google sağlayıcısındaki Web istemcisiyle aynı olduğunu kontrol edin.",
    "INVALID_REQUEST_URI": "Google yönlendirme adresi Firebase tarafından geçersiz bulundu. GOOGLE_REDIRECT_URI değerini kontrol edin.",
}


def api_key() -> str:
    key = secret("FIREBASE_API_KEY")
    if not key:
        raise RuntimeError("FIREBASE_API_KEY Streamlit Secrets bölümünde tanımlı değil.")
    return key


def _post(url: str, payload: dict, headers: dict | None = None) -> dict:
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=15)
        data = response.json() if response.content else {}
    except requests.RequestException as exc:
        raise RuntimeError("Firebase sunucusuna ulaşılamadı. İnternet bağlantısını kontrol edin.") from exc
    except ValueError:
        data = {}
    if not response.ok:
        raw = str(data.get("error", {}).get("message", "AUTH_ERROR"))
        code = raw.split(" : ")[0].strip()
        raise RuntimeError(ERRORS.get(code, f"Firebase kimlik doğrulama hatası: {raw}"))
    return data


# ---------------------------------------------------------------- e-posta / şifre
def email_sign_up(email, password):
    return _post(f"{IDENTITY_URL}/accounts:signUp?key={api_key()}",
                 {"email": email, "password": password, "returnSecureToken": True})


def email_sign_in(email, password):
    return _post(f"{IDENTITY_URL}/accounts:signInWithPassword?key={api_key()}",
                 {"email": email, "password": password, "returnSecureToken": True})


def send_verification_email(id_token: str) -> None:
    _post(f"{IDENTITY_URL}/accounts:sendOobCode?key={api_key()}",
          {"requestType": "VERIFY_EMAIL", "idToken": id_token}, headers={"X-Firebase-Locale": "tr"})


def send_password_reset(email: str) -> None:
    _post(f"{IDENTITY_URL}/accounts:sendOobCode?key={api_key()}",
          {"requestType": "PASSWORD_RESET", "email": email}, headers={"X-Firebase-Locale": "tr"})


def lookup_user(id_token: str) -> dict:
    data = _post(f"{IDENTITY_URL}/accounts:lookup?key={api_key()}", {"idToken": id_token})
    users = data.get("users") or []
    if not users:
        raise RuntimeError("Kullanıcı bulunamadı.")
    return users[0]


def refresh_session(refresh_token: str) -> dict:
    try:
        response = requests.post(f"{TOKEN_URL}?key={api_key()}",
                                 data={"grant_type": "refresh_token", "refresh_token": refresh_token}, timeout=15)
        data = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise RuntimeError("Oturum yenilenemedi.") from exc
    if not response.ok:
        raise RuntimeError("Oturum süresi doldu. Lütfen yeniden giriş yapın.")
    return {"idToken": data["id_token"], "refreshToken": data["refresh_token"],
            "expiresIn": data.get("expires_in", "3600"), "localId": data.get("user_id", "")}


# ---------------------------------------------------------------- Google (durumsuz state + PKCE)
def _sign_key() -> bytes:
    return (secret("GOOGLE_CLIENT_SECRET") + "|" + secret("FIREBASE_API_KEY") + "|spektral-oauth").encode()


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _make_state() -> str:
    nonce, ts = secrets.token_urlsafe(12), str(int(time.time()))
    sig = _b64(hmac.new(_sign_key(), f"state|{nonce}|{ts}".encode(), hashlib.sha256).digest())[:32]
    return f"{nonce}.{ts}.{sig}"


def _verify_state(state: str) -> str:
    """Geçerliyse nonce döndürür, değilse RuntimeError."""
    try:
        nonce, ts, sig = str(state).split(".")
        expected = _b64(hmac.new(_sign_key(), f"state|{nonce}|{ts}".encode(), hashlib.sha256).digest())[:32]
        valid = hmac.compare_digest(sig, expected)
        age = time.time() - int(ts)
    except (ValueError, TypeError):
        raise RuntimeError("Google yanıtı beklenen biçimde değil. Lütfen girişi baştan başlatın.")
    if not valid:
        raise RuntimeError("Google yanıtının imzası doğrulanamadı. Lütfen girişi baştan başlatın.")
    if age > STATE_TTL or age < -60:
        raise RuntimeError("Google giriş bağlantısının süresi doldu. Lütfen “Google ile devam et” düğmesine yeniden basın.")
    return nonce


def _verifier(nonce: str) -> str:
    return _b64(hmac.new(_sign_key(), f"pkce|{nonce}".encode(), hashlib.sha256).digest())   # 43 karakter


def google_start_url() -> str:
    client_id, redirect_uri = secret("GOOGLE_CLIENT_ID"), secret("GOOGLE_REDIRECT_URI")
    if not client_id or not redirect_uri:
        raise RuntimeError("Google girişi için GOOGLE_CLIENT_ID ve GOOGLE_REDIRECT_URI Streamlit Secrets içinde ayarlanmalı.")
    state = _make_state()
    nonce = state.split(".")[0]
    challenge = _b64(hashlib.sha256(_verifier(nonce).encode()).digest())
    params = {"client_id": client_id, "redirect_uri": redirect_uri, "response_type": "code",
              "scope": "openid email profile", "state": state, "code_challenge": challenge,
              "code_challenge_method": "S256", "prompt": "select_account"}
    return "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(params)


def google_finish(code: str, state: str) -> dict:
    nonce = _verify_state(state)
    redirect_uri = secret("GOOGLE_REDIRECT_URI")
    payload = {"code": code, "client_id": secret("GOOGLE_CLIENT_ID"), "redirect_uri": redirect_uri,
               "grant_type": "authorization_code", "code_verifier": _verifier(nonce)}
    if secret("GOOGLE_CLIENT_SECRET"):
        payload["client_secret"] = secret("GOOGLE_CLIENT_SECRET")
    try:
        response = requests.post("https://oauth2.googleapis.com/token", data=payload, timeout=15)
        data = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise RuntimeError("Google sunucusuna ulaşılamadı.") from exc
    if not response.ok or not data.get("id_token"):
        err = data.get("error", "")
        hints = {
            "redirect_uri_mismatch": "GOOGLE_REDIRECT_URI, Google Cloud'daki “Yetkili yönlendirme URI'leri” ile birebir aynı olmalı (https, sonda / farkı dahil).",
            "invalid_client": "GOOGLE_CLIENT_ID veya GOOGLE_CLIENT_SECRET hatalı.",
            "invalid_grant": "Giriş kodu geçersiz veya kullanılmış. Düğmeye yeniden basın.",
            "unauthorized_client": "OAuth istemcisi bu işlem için yetkili değil (istemci türü “Web uygulaması” olmalı).",
        }
        raise RuntimeError(f"Google OAuth kodu doğrulanamadı ({err or response.status_code}). {hints.get(err, data.get('error_description', ''))}")
    body = "id_token=" + urllib.parse.quote(data["id_token"]) + "&providerId=google.com"
    return _post(f"{IDENTITY_URL}/accounts:signInWithIdp?key={api_key()}",
                 {"postBody": body, "requestUri": redirect_uri, "returnIdpCredential": True, "returnSecureToken": True})


# ---------------------------------------------------------------- oturum
def _set_user(result: dict) -> None:
    st.session_state.auth_user = {"uid": result["localId"], "email": result.get("email", ""),
                                  "name": result.get("displayName", "")}
    st.session_state.auth_token = result["idToken"]
    st.session_state.refresh_token = result.get("refreshToken", "")
    st.session_state.auth_expires_at = time.time() + max(120, int(result.get("expiresIn", 3600)) - 120)
    st.session_state.pop("auth_pending", None)


def ensure_fresh_token() -> None:
    """Firebase kimlik jetonu 1 saat geçerlidir; süresi dolmadan yenilenir (aksi halde veri tabanı çağrıları sessizce 401 verir)."""
    if not st.session_state.get("auth_user"):
        return
    if time.time() < st.session_state.get("auth_expires_at", 0):
        return
    try:
        _set_user_tokens(refresh_session(st.session_state.get("refresh_token", "")))
    except RuntimeError:
        logout()
        st.session_state.auth_notice = "Oturum süresi doldu. Lütfen yeniden giriş yapın."
        st.rerun()


def _set_user_tokens(result: dict) -> None:
    st.session_state.auth_token = result["idToken"]
    st.session_state.refresh_token = result["refreshToken"]
    st.session_state.auth_expires_at = time.time() + max(120, int(result.get("expiresIn", 3600)) - 120)


def logout():
    for key in list(st.session_state.keys()):
        if key.startswith(("auth_", "google_")) or key in ("refresh_token", "subject_records", "record_seq"):
            st.session_state.pop(key, None)


def _welcome_once(uid: str, email: str, name: str, token: str) -> None:
    """Doğrulanmış ilk girişte, yapılandırıldıysa Gmail SMTP ile hoş geldiniz e-postası gönderir."""
    if not mail_configured():
        return
    try:
        if get_profile(uid, token).get("welcomed"):
            return
        send_welcome(email, name, secret("GOOGLE_REDIRECT_URI") or secret("APP_URL"))
        update_profile(uid, token, {"welcomed": True, "welcomed_at": int(time.time())})
    except Exception as exc:   # e-posta hatası girişi engellememeli
        st.session_state.auth_notice = f"Hoş geldiniz e-postası gönderilemedi: {exc}"


def _finish_login(result: dict) -> bool:
    """E-posta doğrulanmışsa oturumu açar; değilse doğrulama ekranına yönlendirir. True = oturum açıldı."""
    email = result.get("email", "")
    verified = result.get("emailVerified")
    if verified is None:
        verified = bool(lookup_user(result["idToken"]).get("emailVerified"))
    if verified:
        _set_user(result)
        _welcome_once(result["localId"], email, result.get("displayName", ""), result["idToken"])
        return True
    st.session_state.auth_pending = {"email": email, "result": result, "sent_at": st.session_state.get("auth_pending", {}).get("sent_at", 0)}
    return False


def _render_pending() -> None:
    pend = st.session_state.auth_pending
    st.markdown(f"""<div class="auth-shell"><div class="auth-kicker">S P E K T R A L&nbsp; N A B I Z</div>
    <div class="auth-heading">E-postanızı doğrulayın</div>
    <div class="auth-sub"><b>{pend['email']}</b> adresine bir doğrulama bağlantısı gönderildi.<br>
    Bağlantıya tıkladıktan sonra aşağıdaki düğmeye basın. Gelen kutusunda yoksa Spam/Önemsiz klasörünü kontrol edin.</div></div>""",
                unsafe_allow_html=True)
    _, center, _ = st.columns([1.3, 1.0, 1.3])
    with center:
        with st.container(border=True):
            if st.button("Doğruladım, devam et", type="primary", use_container_width=True, key="verify_continue"):
                try:
                    res = pend["result"]
                    if lookup_user(res["idToken"]).get("emailVerified"):
                        fresh = {**res, **refresh_session(res["refreshToken"])}   # e_posta_doğrulandı claim'i için yeni jeton
                        _set_user(fresh)
                        _welcome_once(res["localId"], res.get("email", ""), res.get("displayName", ""), fresh["idToken"])
                        st.rerun()
                    else:
                        st.warning("E-posta henüz doğrulanmadı. Bağlantıya tıkladığınızdan emin olun ve birkaç saniye sonra tekrar deneyin.")
                except Exception as exc:
                    st.error(str(exc))
            wait = int(60 - (time.time() - pend.get("sent_at", 0)))
            if st.button("Doğrulama e-postasını tekrar gönder" + (f" ({wait} sn)" if wait > 0 else ""),
                         use_container_width=True, disabled=wait > 0, key="verify_resend"):
                try:
                    send_verification_email(pend["result"]["idToken"])
                    pend["sent_at"] = time.time()
                    st.success("Doğrulama e-postası yeniden gönderildi.")
                except Exception as exc:
                    st.error(str(exc))
            if st.button("Başka bir hesapla giriş yap", use_container_width=True, key="verify_cancel"):
                st.session_state.pop("auth_pending", None)
                st.rerun()


def render_auth_gate():
    qp = st.query_params
    if qp.get("error"):
        st.error("Google girişi iptal edildi veya tamamlanamadı: " + str(qp.get("error_description") or qp.get("error")))
        st.query_params.clear()
    if qp.get("code") and qp.get("state") and not st.session_state.get("auth_user"):
        code, state = qp["code"], qp["state"]
        st.query_params.clear()          # tek kullanımlık kod yeniden kullanılmasın
        try:
            if _finish_login(google_finish(code, state)):
                st.rerun()
        except Exception as exc:
            st.error(f"Google ile giriş tamamlanamadı: {exc}")
    if st.session_state.get("auth_user"):
        return True
    if st.session_state.get("auth_notice"):
        st.warning(st.session_state.pop("auth_notice"))
    if st.session_state.get("auth_pending"):
        _render_pending()
        return False

    st.markdown("""
    <div class="auth-shell">
      <div class="auth-kicker">S P E K T R A L&nbsp; N A B I Z</div>
      <div class="auth-heading">Hoş geldiniz</div>
      <div class="auth-sub">Araştırma alanınıza güvenli şekilde devam edin.</div>
    </div>
    """, unsafe_allow_html=True)
    _, center, _ = st.columns([1.3, 1.0, 1.3])
    with center:
        with st.container(border=True):
            tab1, tab2 = st.tabs(["Giriş yap", "Hesap oluştur"])
            with tab1:
                email = st.text_input("E-posta", key="login_email", placeholder="ornek@eposta.com")
                password = st.text_input("Şifre", type="password", key="login_password")
                if st.button("Giriş yap", type="primary", use_container_width=True, key="login_submit"):
                    if not email.strip() or not password:
                        st.warning("E-posta ve şifre alanlarını doldurun.")
                    else:
                        try:
                            _finish_login(email_sign_in(email.strip().lower(), password))
                            st.rerun()        # oturum açıldıysa uygulamayı, değilse doğrulama ekranını göster
                        except Exception as exc:
                            st.error(str(exc))
                with st.expander("Şifremi unuttum"):
                    reset_mail = st.text_input("Kayıtlı e-posta", key="reset_email")
                    if st.button("Sıfırlama bağlantısı gönder", key="reset_submit", use_container_width=True):
                        if not EMAIL_RE.match(reset_mail.strip()):
                            st.warning("Geçerli bir e-posta adresi girin.")
                        else:
                            try:
                                send_password_reset(reset_mail.strip().lower())
                                st.success("Bu adres kayıtlıysa şifre sıfırlama bağlantısı gönderildi.")
                            except Exception as exc:
                                st.error(str(exc))
            with tab2:
                new_email = st.text_input("E-posta adresi", key="signup_email", placeholder="ornek@eposta.com")
                new_password = st.text_input("Şifre (en az 6 karakter)", type="password", key="signup_password")
                st.caption("Hesabınızı kullanabilmek için e-posta adresinize gönderilen bağlantıyla adresinizi doğrulamanız gerekir.")
                if st.button("Hesap oluştur", type="primary", use_container_width=True, key="signup_submit"):
                    if len(new_password) < 6:
                        st.warning("Şifre en az 6 karakter olmalı.")
                    elif not EMAIL_RE.match(new_email.strip()):
                        st.warning("Geçerli bir e-posta adresi girin.")
                    else:
                        try:
                            res = email_sign_up(new_email.strip().lower(), new_password)
                            send_verification_email(res["idToken"])
                            st.session_state.auth_pending = {"email": res.get("email", new_email.strip()), "result": res,
                                                             "sent_at": time.time()}
                            st.rerun()
                        except Exception as exc:
                            st.error(str(exc))
            st.markdown('<div class="auth-or">veya</div>', unsafe_allow_html=True)
            try:
                st.link_button("Google ile devam et", google_start_url(), use_container_width=True)
            except Exception as exc:
                st.button("Google ile devam et", use_container_width=True, disabled=True, key="google_not_configured")
                st.caption(str(exc))
            st.caption("Spektral Nabız · Araştırma ve eğitim prototipi")
    return False
