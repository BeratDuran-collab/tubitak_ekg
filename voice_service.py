from __future__ import annotations
import requests
import streamlit as st
from config import secret, ELEVENLABS_VOICE_ID

FALLBACK_VOICE = "21m00Tcm4TlvDq8ikWAM"   # ElevenLabs'in hazır seslerinden biri; Secrets'te ses kimliği yoksa kullanılır


def voice_config() -> dict:
    key, vid = secret("ELEVENLABS_API_KEY"), secret("ELEVENLABS_VOICE_ID", ELEVENLABS_VOICE_ID)
    return {"has_key": bool(key), "voice_id": vid or FALLBACK_VOICE, "has_voice_id": bool(vid),
            "model": secret("ELEVENLABS_MODEL", "eleven_multilingual_v2")}


def _explain(response: requests.Response) -> str:
    try:
        detail = response.json().get("detail", {})
    except ValueError:
        detail = {}
    status = detail.get("status", "") if isinstance(detail, dict) else ""
    message = detail.get("message", "") if isinstance(detail, dict) else str(detail)
    if response.status_code == 401:
        return "API anahtarı geçersiz veya yetkisiz (ELEVENLABS_API_KEY'i kontrol edin)."
    if response.status_code == 402 or status in ("payment_required", "paid_plan_required"):
        return ("Bu ses ücretsiz planda API ile kullanılamıyor (kütüphane sesleri ücretli plan ister). "
                "Kendi hesabınızdaki bir sesi veya hazır bir sesi seçin ya da planı yükseltin.")
    if response.status_code == 404 or status == "voice_not_found":
        return "Ses kimliği (ELEVENLABS_VOICE_ID) bulunamadı. Kimliği ElevenLabs > Voices > ID kopyala ile yeniden alın."
    if response.status_code == 429 or "quota" in status:
        return "ElevenLabs kullanım kotası doldu veya çok fazla istek gönderildi."
    return f"HTTP {response.status_code}: {message or response.text[:160]}"


@st.cache_data(show_spinner=False, max_entries=48, ttl=24 * 3600)
def synthesize_turkish(text: str) -> bytes:
    """Aynı cümle tekrar istenirse önbellekten gelir (kredi tasarrufu). Hata durumunda RuntimeError."""
    cfg = voice_config()
    if not cfg["has_key"]:
        raise RuntimeError("ELEVENLABS_API_KEY tanımlı değil; tarayıcının yerleşik sesi kullanılıyor.")
    try:
        response = requests.post(
            f"https://api.elevenlabs.io/v1/text-to-speech/{cfg['voice_id']}",
            params={"output_format": "mp3_44100_64"},
            headers={"xi-api-key": secret("ELEVENLABS_API_KEY"), "Content-Type": "application/json", "Accept": "audio/mpeg"},
            json={"text": text[:2400], "model_id": cfg["model"],
                  "voice_settings": {"stability": 0.5, "similarity_boost": 0.8, "style": 0.2, "use_speaker_boost": True}},
            timeout=40)
    except requests.RequestException as exc:
        raise RuntimeError(f"ElevenLabs'e ulaşılamadı ({type(exc).__name__}).") from exc
    if not response.ok:
        raise RuntimeError(_explain(response))
    return response.content
