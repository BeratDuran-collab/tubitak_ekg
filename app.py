import base64
import os
import numpy as np
import pandas as pd
import streamlit as st
from scipy.signal import welch

st.set_page_config(
    page_title="Pulse Wave Lab | EKG Sinyal Analizi ve Frekans Rehberi",
    page_icon="🫀",
    layout="wide",
)

st.markdown(
    """
    <style>
    /* Kan kırmızısından siyaha geçişli arka plan ve beyaz yazılar */
    [data-testid="stAppViewContainer"] {
        background: linear-gradient(180deg, #5c060c 0%, #2a0408 42%, #09090b 100%);
        color: #ffffff;
    }
    [data-testid="stHeader"] {
        background: rgba(0, 0, 0, 0);
    }
    h1, h2, h3, p, label, span, div {
        color: #ffffff;
    }

    /* Üst giriş bannerı */
    .pwl-hero {
        display: flex;
        align-items: center;
        gap: 1.15rem;
        padding: 1.35rem 1.6rem;
        border-radius: 16px;
        background: linear-gradient(135deg, rgba(126, 34, 206, 0.35), rgba(15, 23, 42, 0.72));
        border: 1px solid rgba(192, 132, 252, 0.45);
        margin-bottom: 1.2rem;
    }
    .pwl-logo {
        width: 72px;
        height: 72px;
        border-radius: 50%;
        object-fit: cover;
        border: 2px solid #39ff14;
        flex-shrink: 0;
    }
    .pwl-badge {
        display: inline-block;
        font-size: 0.8rem;
        font-weight: 700;
        letter-spacing: 0.04em;
        text-transform: uppercase;
        color: #d8b4fe;
        margin-bottom: 0.25rem;
    }
    .pwl-title {
        font-size: 1.95rem;
        font-weight: 800;
        margin: 0 0 0.25rem 0;
        line-height: 1.15;
        color: #ffffff;
    }
    .pwl-sub {
        color: #f1f5f9;
        margin: 0;
        font-size: 0.96rem;
    }

    /* Sol panel mor tema */
    [data-testid="stVerticalBlockBorderWrapper"] {
        background: rgba(88, 28, 135, 0.24);
        border: 1px solid rgba(168, 85, 247, 0.45);
        border-radius: 14px;
    }

    /* Profil öneri kutusu mor tema */
    .pwl-profil-box {
        padding: 1rem 1.2rem;
        border-radius: 12px;
        background: linear-gradient(135deg, rgba(107, 33, 168, 0.55), rgba(59, 7, 100, 0.65));
        border: 1px solid #c084fc;
        margin: 0.75rem 0 1rem 0;
    }

    /* Buton stili */
    div.stButton > button[kind="primary"] {
        background-color: #7e22ce;
        color: #ffffff;
        border: 1px solid #c084fc;
        font-weight: 700;
    }
    div.stButton > button[kind="primary"]:hover {
        background-color: #9333ea;
        border-color: #39ff14;
    }

    /* En alt proje ve ekip bilgi alanı */
    .pwl-footer {
        margin-top: 2.2rem;
        padding: 1.1rem 1.4rem;
        border-radius: 14px;
        background: linear-gradient(135deg, rgba(88, 28, 135, 0.34), rgba(15, 10, 20, 0.78));
        border: 1px solid rgba(192, 132, 252, 0.38);
        font-size: 0.9rem;
        line-height: 1.6;
        color: #f3e8ff;
    }
    .pwl-footer-highlight {
        color: #39ff14;
        font-weight: 700;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def yuvarlak_logo_html(dosya_yolu: str) -> str:
    if os.path.exists(dosya_yolu):
        ext = os.path.splitext(dosya_yolu)[1].lower().lstrip(".")
        mime = "jpeg" if ext in ["jpg", "jpeg"] else "png"
        with open(dosya_yolu, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("utf-8")
        return f'<img src="data:image/{mime};base64,{b64}" class="pwl-logo" alt="Pulse Wave Lab Logo" />'
    return (
        '<div class="pwl-logo" style="display:flex;align-items:center;justify-content:center;'
        'background:#581c87;font-size:1.7rem;">🫀</div>'
    )


LOGO_DOSYASI = "logo.png"

# Frekans sonucuna göre yönlendirilecek YouTube playlist veya video bağlantıları.
# Kendi açık YouTube playlist/video URL'lerinizi buraya yapıştırabilirsiniz.
YOUTUBE_ONERILERI = {
    174: {
        "buton_metni": "174 Hz Sakinleştirici Playlist / Videoyu Aç",
        "url": "https://www.youtube.com/playlist?list=PL_174HZ_ORNEK_LISTE",
        "aciklama": "Düşük bant baskınlığı ve gevşeme/üzgünlük eğilimine uygun seçilmiş 174 Hz YouTube listesi.",
    },
    432: {
        "buton_metni": "432 Hz Dengeleyici Playlist / Videoyu Aç",
        "url": "https://www.youtube.com/playlist?list=PL_432HZ_ORNEK_LISTE",
        "aciklama": "Otonomik dalgalanma ve stres eğilimine uygun seçilmiş 432 Hz YouTube listesi.",
    },
    528: {
        "buton_metni": "528 Hz Uyumlayıcı Playlist / Videoyu Aç",
        "url": "https://www.youtube.com/playlist?list=PL_528HZ_ORNEK_LISTE",
        "aciklama": "Dengeli seyir ve pozitif/canlandırıcı mod için seçilmiş 528 Hz YouTube listesi.",
    },
}

st.markdown(
    f"""
    <div class="pwl-hero">
        {yuvarlak_logo_html(LOGO_DOSYASI)}
        <div>
            <div class="pwl-badge">EKG Sinyal Analizi ve Frekans Rehberi</div>
            <p class="pwl-title">Pulse Wave Lab</p>
            <p class="pwl-sub">ESP32 ve AD8232 sensör modülünden gelen ham EKG ADC verilerini temizler; kalp atış dalga formu ve Welch spektral yoğunluğu (PSD) analizine göre önerilen frekans ve YouTube müzik listesine yönlendirir.</p>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

ORNEK_VERI = """2643
2612
2375
2396
2284
2400
2525
2506
2264
2245
2288
2238
2099
1919
2019
2097
2175
2233
2259
2412
2340
2295
2180
2145
2260
2385
2450
2310
2220
2190"""


def sinyal_temizle(metin: str) -> tuple[np.ndarray, int]:
    degerler = []
    atlanan_satir = 0
    for satir in metin.splitlines():
        temiz = satir.strip().replace(",", ".")
        if not temiz:
            continue
        try:
            sayi = float(temiz)
            if np.isfinite(sayi):
                degerler.append(sayi)
            else:
                atlanan_satir += 1
        except ValueError:
            atlanan_satir += 1
    return np.array(degerler, dtype=float), atlanan_satir


def frekans_onerisi_hesapla(dizi: np.ndarray, fs: float, nperseg_secili: int) -> dict:
    ortalama = float(np.mean(dizi))
    medyan = float(np.median(dizi))
    sapma = float(np.std(dizi))
    genlik_farki = float(np.ptp(dizi))
    rms = float(np.sqrt(np.mean(np.square(dizi))))

    nperseg = min(nperseg_secili, len(dizi))
    freqs, psd = welch(dizi, fs=fs, nperseg=nperseg)

    dusuk_maske = (freqs >= 0.5) & (freqs < 4.0)
    orta_maske = (freqs >= 4.0) & (freqs < 12.0)

    dusuk_bant = float(psd[dusuk_maske].mean()) if np.any(dusuk_maske) else 0.0
    orta_bant = float(psd[orta_maske].mean()) if np.any(orta_maske) else 0.0
    baskin_frekans = float(freqs[int(np.argmax(psd))]) if len(freqs) > 0 else 0.0

    if sapma > 220 or genlik_farki > 900:
        profil = "Otonomik Dalgalanma / Stres Eğilimi"
        duygu_durumu = "Gerginlik / Dalgalı Duygu Durumu"
        frekans_hz = 432
        protokol = "Dengeleyici Akustik Profil (432 Hz)"
        gerekce = "Sinyal genlik değişimi ve standart sapma eşik değerin üzerinde; otonomik dalgalanmayı dengelemeye yönelik 432 Hz profili seçildi."
    elif dusuk_bant > max(ortalama * 5.0, 1e-9):
        profil = "Düşük Bant Baskınlığı / Gevşeme İhtiyacı"
        duygu_durumu = "Çökkün / Yorgun veya İçine Kapanık Eğilim"
        frekans_hz = 174
        protokol = "Sakinleştirici Akustik Profil (174 Hz)"
        gerekce = "Düşük frekans spektral gücü belirgin düzeyde; rahatlatıcı ve dengeleyici 174 Hz profili seçildi."
    else:
        profil = "Dengeli Otonomik Seyir"
        duygu_durumu = "Dengeli / Canlandırılmaya Uygun Seyir"
        frekans_hz = 528
        protokol = "Uyumlayıcı Akustik Profil (528 Hz)"
        gerekce = "Sinyal genlik ve spektral dağılımı kararlı aralıkta; uyumlu ve canlandırıcı 528 Hz profili seçildi."

    return {
        "ortalama": ortalama,
        "medyan": medyan,
        "sapma": sapma,
        "genlik_farki": genlik_farki,
        "rms": rms,
        "dusuk_bant": dusuk_bant,
        "orta_bant": orta_bant,
        "baskin_frekans": baskin_frekans,
        "profil": profil,
        "duygu_durumu": duygu_durumu,
        "frekans_hz": frekans_hz,
        "protokol": protokol,
        "gerekce": gerekce,
        "freqs": freqs,
        "psd": psd,
    }


sol_kolon, sag_kolon = st.columns([1.05, 1.35], gap="large")

with sol_kolon:
    with st.container(border=True):
        st.subheader("1. Sinyal Girişi ve Parametreler")

        yuklenen_dosya = st.file_uploader(
            "EKG Veri Dosyası Yükle (Otomatik Analiz)",
            type=["txt", "csv", "log"],
            help="Dosya seçildiğinde analiz otomatik olarak çalışır.",
        )

        varsayilan_metin = ORNEK_VERI
        dosya_yuklendi = False
        if yuklenen_dosya is not None:
            varsayilan_metin = yuklenen_dosya.getvalue().decode("utf-8", errors="ignore")
            dosya_yuklendi = True

        ham_metin = st.text_area(
            "Ham EKG ADC Verileri",
            value=varsayilan_metin,
            height=230,
            help="Sensör çıktısını doğrudan yapıştırın; sayısal olmayan satırlar otomatik ayıklanır.",
        )

        p1, p2 = st.columns(2)
        with p1:
            fs = st.number_input(
                "Örnekleme Frekansı (Hz)",
                min_value=5.0,
                max_value=1000.0,
                value=25.0,
                step=1.0,
            )
        with p2:
            pencere_uzunlugu = st.selectbox(
                "Welch Pencere Boyutu",
                options=[64, 128, 256],
                index=2,
            )

        analiz_butonu = st.button("Sinyali Analiz Et", type="primary", use_container_width=True)

with sag_kolon:
    st.subheader("2. Analiz ve Frekans / Playlist Yönlendirmesi")

    analiz_tetiklendi = analiz_butonu or dosya_yuklendi

    if analiz_tetiklendi:
        dizi, atlanan = sinyal_temizle(ham_metin)
        if len(dizi) < 10:
            st.warning("Analiz için en az 10 adet geçerli sayısal ADC örneği gereklidir.")
        else:
            sonuc = frekans_onerisi_hesapla(dizi, float(fs), int(pencere_uzunlugu))
            yt_bilgi = YOUTUBE_ONERILERI.get(sonuc["frekans_hz"], YOUTUBE_ONERILERI[528])

            k1, k2, k3, k4 = st.columns(4)
            k1.metric("Geçerli Örnek", f"{len(dizi)}")
            k2.metric("Std. Sapma", f"{sonuc['sapma']:.1f}")
            k3.metric("Genlik Farkı", f"{sonuc['genlik_farki']:.0f}")
            k4.metric("Önerilen Frekans", f"{sonuc['frekans_hz']} Hz")

            st.markdown(
                f"""
                <div class="pwl-profil-box">
                    <div style="font-size:1.05rem;font-weight:700;margin-bottom:0.35rem;">
                        {sonuc['protokol']} — Durum: {sonuc['duygu_durumu']} ({sonuc['profil']})
                    </div>
                    <div style="font-size:0.94rem;color:#f3e8ff;margin-bottom:0.4rem;">{sonuc['gerekce']}</div>
                    <div style="font-size:0.88rem;color:#e9d5ff;">{yt_bilgi['aciklama']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            st.link_button(
                yt_bilgi["buton_metni"],
                url=yt_bilgi["url"],
                use_container_width=True,
            )

            if "PL_" not in yt_bilgi["url"]:
                st.video(yt_bilgi["url"])

            if atlanan > 0:
                st.caption(f"Ön işleme sırasında sayısal olmayan {atlanan} satır otomatik filtrelendi.")

            sekme1, sekme2, sekme3 = st.tabs(
                ["EKG Dalga Formu (Zaman Alanı)", "Spektral Yoğunluk (PSD)", "Metrik Tablosu"]
            )

            with sekme1:
                zaman_df = pd.DataFrame({"EKG ADC Genliği": dizi})
                st.line_chart(zaman_df, height=240, color="#39ff14")
                st.caption("Kalp atış dalga formu: temizlenmiş EKG örneklerinin genlik değişimi.")

            with sekme2:
                psd_df = pd.DataFrame(
                    {"Spektral Güç Yoğunluğu": sonuc["psd"]},
                    index=np.round(sonuc["freqs"], 2),
                )
                st.line_chart(psd_df, height=240, color="#39ff14")
                st.caption("Welch yöntemi ile hesaplanan spektral güç yoğunluğu (PSD) dağılımı (Hz).")

            with sekme3:
                metrik_df = pd.DataFrame(
                    {
                        "Metrik": [
                            "Ortalama (Mean)",
                            "Medyan (Median)",
                            "Standart Sapma (Std)",
                            "Genlik Aralığı (Peak-to-Peak)",
                            "Etkin Değer (RMS)",
                            "0.5–4.0 Hz Bant Ortalaması",
                            "4.0–12.0 Hz Bant Ortalaması",
                            "Baskın Spektral Frekans (Hz)",
                        ],
                        "Değer": [
                            round(sonuc["ortalama"], 2),
                            round(sonuc["medyan"], 2),
                            round(sonuc["sapma"], 2),
                            round(sonuc["genlik_farki"], 2),
                            round(sonuc["rms"], 2),
                            round(sonuc["dusuk_bant"], 4),
                            round(sonuc["orta_bant"], 4),
                            round(sonuc["baskin_frekans"], 2),
                        ],
                    }
                )
                st.dataframe(metrik_df, use_container_width=True, hide_index=True)
    else:
        st.info("Dosya yüklediğinizde analiz otomatik başlar veya veri girip **Sinyali Analiz Et** butonuna basabilirsiniz.")

st.markdown(
    """
    <div class="pwl-footer">
        <div><span class="pwl-footer-highlight">Proje Kapsamı:</span> Bu web uygulaması ve sinyal analiz altyapısı <span class="pwl-footer-highlight">TÜBİTAK 2204-A</span> projesi kapsamında geliştirilmiştir.</div>
        <div><strong>Proje Ekibi:</strong> Berat Duran (Web & Arayüz Geliştirme), Çağdaş Özkan, Ecrin Hatice Şahin</div>
        <div><strong>Danışman Öğretmen:</strong> Adem Er</div>
        <div style="font-size:0.82rem;color:#d8b4fe;margin-top:0.25rem;">Not: Araştırma ve prototip çalışmasıdır; tıbbi tanı veya tedavi yerine geçmez.</div>
    </div>
    """,
    unsafe_allow_html=True,
)