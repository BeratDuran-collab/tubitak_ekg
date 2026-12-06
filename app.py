from __future__ import annotations
import hashlib, time
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from config import (PROJECT_TITLE, PROJECT_TAG, PROJECT_ONE_LINE_DESC, STALE_DATA_SECONDS, BUFFER_SECONDS, PLOT_SECONDS)

BASE = Path(__file__).parent
st.set_page_config(page_title=f"{PROJECT_TITLE} | {PROJECT_TAG}", page_icon=str(BASE / "assets" / "logo.png"), layout="wide")

from styles import apply_theme
apply_theme()

import content
import test_signal
import ui_state
import zeta_assistant as zeta
from auth import render_auth_gate, logout, ensure_fresh_token
from database import fetch_group_data, load_subject_records, save_subject_records
from ecg_processing import parse_samples, moving_average, analyze_ecg_signal
from file_analysis import render_file_analysis
from recommendations import recommend
from record_manager import complete_measurement, reset_records, tr_accusative, next_default_name

if not render_auth_gate():
    st.stop()
ensure_fresh_token()

user = st.session_state.auth_user
uid = user["uid"]
token = st.session_state.auth_token
cfg = ui_state.init_cfg()
for key, default in (("stream_buffer", []), ("last_seq_seen", None), ("last_payload", None), ("record_seq", 1)):
    st.session_state.setdefault(key, default)
if "subject_records" not in st.session_state:
    try:
        st.session_state.subject_records = load_subject_records(uid, token)
    except Exception:
        st.session_state.subject_records = []
    seqs = [int(r.get("Sıra", 0)) for r in st.session_state.subject_records if str(r.get("Sıra", "")).isdigit()]
    st.session_state.record_seq = max(seqs + [len(st.session_state.subject_records)]) + 1

# ---------------------------------------------------------------- banner
st.markdown(f"""
<div class="sn-banner">
 <div><h1 class="sn-title">{PROJECT_TITLE}</h1><p class="sn-desc">{PROJECT_ONE_LINE_DESC}</p></div>
 <strong class="sn-tag">{PROJECT_TAG}</strong>
</div>""", unsafe_allow_html=True)

# ---------------------------------------------------------------- Zeta (tüm sayfalarda; komutlar widget'lardan ÖNCE uygulanır)
page_before = cfg["page"]
zeta_box = st.container()
with zeta_box:
    event = zeta.render_zeta(compact=cfg["page"] != "Analiz")
handled = zeta.process_event(event)
if st.session_state.pop("zeta_do_logout", False):
    logout()
    st.rerun()
if handled and cfg["page"] != page_before:
    st.rerun()                      # bileşeni yeni sayfanın kipinde (tam/kompakt) yeniden çiz
ui_state.sync_widgets(cfg)
with zeta_box:
    zeta.render_status_ui()
if st.session_state.pop("zeta_persist_reset", False):
    try:
        save_subject_records(uid, [], token)
    except Exception as exc:
        st.error(f"Bulut kaydı temizlenemedi: {exc}")

# ---------------------------------------------------------------- sol panel
with st.sidebar:
    st.image(str(BASE / "assets" / "logo.png"), width=74)
    st.markdown("## SPEKTRAL NABIZ")
    st.caption(user.get("email", "Kullanıcı"))
    st.divider()
    st.radio("Bölümler", ui_state.PAGES, key="w_page", on_change=ui_state.writeback("page"))
    st.divider()
    st.toggle("Canlı akışı otomatik yenile", key="w_auto_sync", on_change=ui_state.writeback("auto_sync"))
    st.slider("Yenileme aralığı (sn)", 1, 10, key="w_poll_interval", on_change=ui_state.writeback("poll_interval"))
    if st.button("Oturumu kapat", use_container_width=True):
        logout()
        st.rerun()
page = cfg["page"]

with st.popover("◉ " + (user.get("name") or user.get("email", "Profil"))):
    st.write("**Hesap bilgileri**")
    st.caption(user.get("email", ""))
    st.caption("Profil fotoğrafı ve görünen ad bu sürümde kalıcı olarak saklanmaz.")


# ---------------------------------------------------------------- yardımcılar
def _finish_measurement(metrics: dict, stimulus: str):
    """Ölçümü kaydeder, tamponu temizler ve sonraki veriye geçer. Dönüş: (başarılı, mesaj)."""
    if not metrics.get("is_valid"):
        return False, f"Ölçüm geçerli olmadığı için kaydedilmedi: {metrics.get('quality')}."
    name = cfg["record_name"]
    complete_measurement(name, metrics, stimulus)
    try:
        save_subject_records(uid, st.session_state.subject_records, st.session_state.auth_token)
        msg = f"{name} kaydedildi ve sonraki veriye geçildi."
    except Exception as exc:
        msg = f"{name} bu oturumda kaydedildi ancak buluta yazılamadı: {exc}"
    st.session_state.stream_buffer = []
    st.session_state.last_seq_seen = None
    st.session_state.test_key = None
    cfg["record_name"] = next_default_name(name, st.session_state.record_seq)
    return True, msg


def _recommendation_card(reco):
    tips = "".join(f"<li>{t}</li>" for t in reco.tips)
    st.markdown(f"""
<div class="sn-card"><div><span class="sn-hz">{reco.hz} Hz</span><span class="sn-chip">deneysel öneri</span></div>
<p><b>{reco.label}</b> · güven: {reco.confidence} · <span style="color:#9aa3ae">{reco.basis}</span></p>
<p>{reco.summary}</p><p><b>Frekans gerekçesi:</b> {reco.hz_reason}</p>
<p><b>Günlük yaşam önerileri</b></p><ul style="margin:.2rem 0 .4rem 1.1rem;color:#cfd4da;font-size:.9rem">{tips}</ul>
<p><b>Nefes:</b> {reco.breathing}</p>
<p style="font-size:.78rem;color:#8d95a0">EKG tek başına duyguyu belirleyemez; bu çıktı fizyolojik uyarılma düzeyine dayalı deneysel bir eğilim tahminidir ve tıbbi tanı değildir.</p></div>""",
                unsafe_allow_html=True)


# ---------------------------------------------------------------- sayfalar
if page == "Analiz":
    left, right = st.columns([1, 2])
    with left:
        st.subheader("Bağlantı ve ölçüm ayarları")
        st.text_input("Grup / kişi adı", key="w_record_name", on_change=ui_state.writeback("record_name"),
                      help="Raporlarda bu ad görünür. Yazıp Enter'a basın; sağdaki düğme bu ada göre güncellenir.")
        st.caption("KVKK: sağlık verisi özel nitelikli kişisel veridir; gerçek ad yerine kod/takma ad (ör. “Grup 1”, “K-07”) önerilir.")
        with st.expander("Veri hattı (ESP32 / Firebase yolu)"):
            st.text_input("Firebase grup yolu", key="w_group_id", on_change=ui_state.writeback("group_id"),
                          help="ESP32'nin yazdığı /gruplar/{yol} adresi. Rapor adından bağımsızdır.")
            cfg["group_id"] = ui_state.clean_group_id(cfg["group_id"])
        st.selectbox("Deney aşaması", ui_state.STIMULI, key="w_stimulus", on_change=ui_state.writeback("stimulus"))
        st.number_input("Örnekleme frekansı (Hz)", 20.0, 2000.0, step=1.0, key="w_fs", on_change=ui_state.writeback("fs"))
        st.toggle("Hafif yumuşatma", key="w_smooth", on_change=ui_state.writeback("smooth"))
        st.toggle("Mevcut test sinyali modu", key="w_test_mode", on_change=ui_state.writeback("test_mode"),
                  help="Dahili sentetik EKG sinyali; gerçek sensör verisi değildir.")
        if cfg["test_mode"]:
            st.selectbox("Test senaryosu (yalnızca gösterim)", list(test_signal.SCENARIOS), key="w_test_scenario",
                         on_change=ui_state.writeback("test_scenario"),
                         help=test_signal.SCENARIOS[cfg["test_scenario"]][2])
        voice_fetch = st.session_state.pop("do_fetch", False)
        manual = st.button("Veriyi şimdi çek", type="primary", use_container_width=True) or voice_fetch

        fs_in = float(cfg["fs"])
        window = int(BUFFER_SECONDS * fs_in)
        if cfg["test_mode"]:
            key = (cfg["test_scenario"], fs_in)
            if st.session_state.get("test_key") != key or not st.session_state.stream_buffer:
                st.session_state.stream_buffer = test_signal.generate(cfg["test_scenario"], fs_in, 75.0).tolist()
                st.session_state.test_key = key
            st.session_state.last_payload = {"fs": fs_in, "source": "test_mode"}
            st.session_state.connection_status = "Dahili test sinyali (sentetik)"
        elif manual or cfg["auto_sync"]:
            packet, status, live = fetch_group_data(cfg["group_id"], uid, st.session_state.auth_token)
            st.session_state.connection_status = status
            if live and packet:
                st.session_state.last_payload = packet
                arr = parse_samples(packet.get("samples"))
                seq = packet.get("seq", packet.get("timestamp"))
                if seq is None:
                    seq = hashlib.md5(arr.tobytes()).hexdigest()
                if seq != st.session_state.last_seq_seen:
                    st.session_state.stream_buffer = (st.session_state.stream_buffer + arr.tolist())[-window:]
                    st.session_state.last_seq_seen = seq
                st.session_state.last_fetch_epoch = time.time()
                try:
                    pkt_fs = float(packet.get("fs") or 0)
                    if pkt_fs and abs(pkt_fs - fs_in) > 0.5:
                        st.warning(f"Pakette örnekleme frekansı {pkt_fs:g} Hz; yukarıdaki değer {fs_in:g} Hz. Doğru ölçüm için eşitleyin.")
                    if pkt_fs and arr.size and arr.size / pkt_fs < cfg["poll_interval"]:
                        st.caption("Paket süresi yenileme aralığından kısa: paketler arasında boşluk kalabilir; aralığı kısaltın.")
                except (TypeError, ValueError):
                    pass
        st.caption(f"Bağlantı: {st.session_state.get('connection_status', 'Bekleniyor')}")
        if st.session_state.get("last_fetch_epoch") and not cfg["test_mode"]:
            age = int(time.time() - st.session_state.last_fetch_epoch)
            if age > STALE_DATA_SECONDS:
                st.warning(f"Son canlı veri {age} saniye önce alındı.")

    samples_raw = np.asarray(st.session_state.stream_buffer, dtype=float)
    samples = moving_average(samples_raw, fs_in, cfg["smooth"])
    metrics = analyze_ecg_signal(samples, fs_in)
    reco = recommend(metrics)
    
    def _zeta_finish():
        result = _finish_measurement(metrics, cfg["stimulus"])
        st.session_state.rerun_after_zeta = result[0]
        return result

    zeta.resolve_deferred(metrics, _zeta_finish)
    if st.session_state.pop("rerun_after_zeta", False):
        st.rerun()                  # ad kutusu ve düğme etiketi yeni değerle yenilensin

    with right:
        st.subheader(f"Canlı EKG — {cfg['record_name']}")
        if samples.size:
            n = int(PLOT_SECONDS * fs_in)
            seg = samples[-n:]
            fig = go.Figure(go.Scatter(x=np.arange(len(seg)) / fs_in, y=seg, mode="lines", line={"color": "#d5dae1", "width": 1.6}))
            fig.update_layout(height=320, margin=dict(l=10, r=10, t=20, b=10), paper_bgcolor="#0b0c0e", plot_bgcolor="#121417",
                              font_color="#e5e7eb", xaxis_title=f"Zaman (s) — son {PLOT_SECONDS} sn", yaxis_title="ADC / genlik")
            st.plotly_chart(fig, use_container_width=True)
            st.caption(f"Analiz penceresi: {len(samples) / fs_in:.0f} sn (HRV için ≥ 60 sn gerekir)")
        else:
            st.info("Henüz EKG örneği yok. ESP32 verisi gönderin veya mevcut test sinyali modunu açın.")
        if metrics["is_valid"]:
            a, b, c = st.columns(3)
            a.metric("BPM", f'{metrics["bpm"]:.1f}')
            b.metric("SDNN", f'{metrics["sdnn_ms"]:.1f} ms' if metrics["sdnn_ms"] is not None else "Raporlanmadı")
            c.metric("RMSSD", f'{metrics["rmssd_ms"]:.1f} ms' if metrics["rmssd_ms"] is not None else "Raporlanmadı")
            (st.success if metrics.get("hrv_valid") else st.info)(metrics["quality"])
        else:
            st.warning(f'Geçersiz ölçüm: {metrics["quality"]}')
        st.caption(metrics["measurement_note"])
        if reco:
            st.subheader("Zeta değerlendirmesi")
            _recommendation_card(reco)
            if st.button("Önerilen frekansı dinlet (düşük ses)", key="play_reco"):
                zeta.say(f"{reco.hz} hertz deneysel ton çalıyor. Ses seviyesini düşük tutun.", tone_hz=reco.hz)
            st.caption("İpucu: “Zeta, bana öneri ver” diyerek önerileri sesli dinleyebilirsiniz.")
        label = f"{tr_accusative(cfg['record_name'])} bitir ve sonraki veriye geç"
        if st.button(label, disabled=samples.size == 0, type="primary"):
            ok, msg = _finish_measurement(metrics, cfg["stimulus"])
            (st.success if ok else st.warning)(msg)
            if ok:
                st.rerun()
    if cfg["auto_sync"] and not cfg["test_mode"]:
        time.sleep(int(cfg["poll_interval"]))
        st.rerun()

elif page == "Geçmiş / Raporlar":
    st.subheader("Grup / kişi bazlı geçmiş raporlar")
    records = st.session_state.subject_records
    if records:
        df = pd.DataFrame(records)
        st.dataframe(df, use_container_width=True)
        st.download_button("CSV raporunu indir", df.to_csv(index=False).encode("utf-8-sig"),
                           file_name="spektral_nabiz_rapor.csv", mime="text/csv")
        with st.expander("Tüm kayıtları sıfırla"):
            sure = st.checkbox("Tüm kayıtların kalıcı olarak silineceğini anlıyorum")
            if st.button("Kayıtları sil", disabled=not sure):
                reset_records()
                try:
                    save_subject_records(uid, [], st.session_state.auth_token)
                except Exception as exc:
                    st.error(f"Bulut kaydı temizlenemedi: {exc}")
                st.rerun()
    else:
        st.info("Henüz kayıt yok. Analiz bölümünde bir ölçümü bitirince burada görünür.")

elif page == "Dosyadan EKG Analizi":
    render_file_analysis()

elif page == "Donanım & Ön İşleme":
    st.subheader("ESP32, EKG sensörü ve veri hattı")
    with st.container(border=True):
        st.markdown(content.HARDWARE_MD)

elif page == "Frekans Rehberi":
    st.subheader("Deneysel ses uyaranları")
    st.warning("Frekansların belirli duyguları tedavi ettiği veya fizyolojik sonuçları garanti ettiği bilimsel olarak kabul edilmiş değildir.")
    st.markdown(content.FREQ_INTRO_MD)
    cols = st.columns(2)
    for i, f in enumerate(content.FREQUENCIES):
        with cols[i % 2]:
            st.markdown(f"""<div class="sn-card"><div><span class="sn-hz">{f['hz']} Hz</span><span class="sn-chip">{f['tag']}</span></div>
<p><b>Popüler iddia:</b> {f['claim']}</p><p><b>Bilimsel durum:</b> {f['science']}</p><p><b>Projedeki rol:</b> {f['role']}</p></div>""",
                        unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown(content.EVIDENCE_BOX_MD)
        st.markdown(content.FREQUENCY_GENERAL)

elif page == "Proje & Bilimsel Notlar":
    st.subheader("Bilimsel yöntem ve sınırlılıklar")
    with st.container(border=True):
        st.markdown(content.SCIENCE_MD)

st.divider()
st.caption("Spektral Nabız — araştırma ve eğitim prototipi. Tıbbi tanı, teşhis veya tedavi amacı taşımaz.")
zeta.render_player()
