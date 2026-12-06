from __future__ import annotations
import streamlit as st

PROJECT_TITLE = "Spektral Nabız"
PROJECT_TAG = "TÜBİTAK 2204-A"
PROJECT_ONE_LINE_DESC = "Görsel uyaranlara verilen fizyolojik EKG tepkilerini inceleyen araştırma prototipi."
FIREBASE_DB_URL = "https://spektral-nabiz-default-rtdb.europe-west1.firebasedatabase.app"
DEFAULT_GROUP_ID = "grup1"          # ESP32'nin yazdığı Firebase yolu (veri hattı)
DEFAULT_RECORD_NAME = "Grup 1"      # raporlarda görünen ad
STALE_DATA_SECONDS = 15
BUFFER_SECONDS = 90                 # canlı tampon süresi (HRV için >= 60 sn gerekir)
PLOT_SECONDS = 10                   # grafikte gösterilen son saniye sayısı
ELEVENLABS_VOICE_ID = ""            # boş: Secrets'teki ELEVENLABS_VOICE_ID zorunlu


def secret(name: str, default: str = "") -> str:
    """Streamlit Secrets okur; baştaki/sondaki boşluk ve tırnakları temizler (sık yapılan kopyalama hatası)."""
    try:
        value = st.secrets.get(name, default)
    except Exception:
        return default
    if value is None:
        return default
    return str(value).strip().strip("'\"").strip()
