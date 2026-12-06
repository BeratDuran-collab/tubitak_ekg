"""Zeta: sesli komut arayüzü (tarayıcı bileşeni) + komut yürütme + sesli yanıt.

Akış: tarayıcı bileşeni konuşmayı yazıya çevirir -> `process_event` niyeti çözer (zeta_nlu) ->
`execute` arayüz ayarlarını (cfg) değiştirir -> `say` yanıtı kuyruğa alır -> `render_player` yanıtı
ElevenLabs sesi (olmazsa tarayıcı sesi) ile çalar.
"""
from __future__ import annotations
import base64, html, json, time, uuid
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components

import content
import zeta_nlu
from config import secret
from recommendations import recommend
from voice_service import synthesize_turkish, voice_config

_component = components.declare_component("spektral_zeta", path=str(Path(__file__).parent / "zeta_component"))

UNKNOWN_REPLY = "Komutu algılayamadım, lütfen tekrar söyleyiniz."
ACK = "Komut algılandı."
PHRASES = {
    "test_on": "Mevcut test sinyalini başlatıyorum.", "test_off": "Test sinyalini durduruyorum.",
    "sync_on": "Canlı akışı otomatik yenilemeye alıyorum.", "sync_off": "Otomatik yenilemeyi kapatıyorum.",
    "smooth_on": "Yumuşatmayı açıyorum.", "smooth_off": "Yumuşatmayı kapatıyorum.",
    "fetch_now": "Veriyi şimdi çekiyorum.",
    "help": content.ZETA_HELP, "greet": "Merhaba, sizi dinliyorum.",
}


# ------------------------------------------------------------------ konuşma kuyruğu
def say(text: str, tone_hz: int | None = None, kind: str = "speak") -> None:
    st.session_state.zeta_say = {"id": uuid.uuid4().hex[:12], "text": text, "tone": tone_hz, "kind": kind, "html": None}
    if kind == "speak":
        st.session_state.zeta_last_reply = text
        st.session_state.zeta_last_spoken = {"text": text, "tone": tone_hz}
        hist = st.session_state.setdefault("zeta_history", [])
        hist.append({"t": time.strftime("%H:%M:%S"), "heard": st.session_state.get("zeta_heard", ""), "reply": text})
        del hist[:-8]


def _player_html(say_obj: dict) -> str:
    audio_b64, error = "", ""
    if say_obj["kind"] == "speak" and say_obj["text"]:
        try:
            audio_b64 = base64.b64encode(synthesize_turkish(say_obj["text"])).decode()
        except Exception as exc:
            error = str(exc)
            st.session_state.zeta_voice_error = error
    payload = json.dumps({"id": say_obj["id"], "text": say_obj["text"], "audio": audio_b64, "tone": say_obj["tone"],
                          "kind": say_obj["kind"], "error": error}).replace("</", "<\\/")
    return PLAYER_TEMPLATE.replace("__PAYLOAD__", payload)


def render_player() -> None:
    """Betik sonunda çağrılır; bekleyen yanıtı bir kez sentezler ve aynı HTML'i sonraki çalıştırmalarda değişmeden tekrar basar
    (iframe yeniden oluşmaz, ses tekrar çalmaz)."""
    s = st.session_state.get("zeta_say")
    if not s:
        return
    if s["html"] is None:
        s["html"] = _player_html(s)
    components.html(s["html"], height=46 if s["kind"] != "stop" else 0)


# ------------------------------------------------------------------ bileşen
def render_zeta(compact: bool):
    """Mikrofon/animasyon bileşenini çizer; yeni bir olay (komut) varsa döndürür."""
    event = _component(key="zeta_component", default=None, compact=bool(compact))
    return event if isinstance(event, dict) else None


def process_event(event: dict | None) -> bool:
    """Bileşenden gelen yeni komutu çalıştırır. Yeni komut işlendiyse True."""
    if not event or event.get("type") != "command":
        return False
    eid = str(event.get("event_id", ""))
    if not eid or eid == st.session_state.get("zeta_last_event"):
        return False
    st.session_state.zeta_last_event = eid
    alts = [a for a in (event.get("alternatives") or [event.get("command", "")]) if isinstance(a, str) and a.strip()]
    run_command(alts or [""], heard=str(event.get("heard") or (alts[0] if alts else "")))
    return True


def run_command(alternatives: list[str], heard: str = "") -> None:
    st.session_state.zeta_heard = heard
    awaiting = st.session_state.get("zeta_confirm")
    intent = zeta_nlu.best_of(alternatives, awaiting_confirm=bool(awaiting))
    if intent.name == "unknown":
        intent = _llm_fallback(alternatives[0]) or intent
    if awaiting and not intent.name.startswith("confirm_"):
        st.session_state.pop("zeta_confirm", None)      # başka bir komut: bekleyen onayı iptal et
        awaiting = None
    execute(intent, awaiting)


# ------------------------------------------------------------------ eylemler
def _reply(action_phrase: str) -> None:
    say(f"{ACK} {action_phrase}")


def execute(intent: zeta_nlu.Intent, awaiting: dict | None = None) -> None:
    cfg = st.session_state.cfg
    n, p = intent.name, intent.params

    if n == "unknown":
        say(UNKNOWN_REPLY)
    elif n in PHRASES and n not in ("help", "greet"):
        if n == "test_on":
            cfg["test_mode"] = True
            cfg["page"] = "Analiz"
            st.session_state.connection_status = "Dahili test sinyali etkin"
        elif n == "test_off":
            cfg["test_mode"] = False
            st.session_state.stream_buffer = []
            st.session_state.connection_status = "Test sinyali durduruldu"
        elif n == "sync_on":
            cfg["auto_sync"] = True
        elif n == "sync_off":
            cfg["auto_sync"] = False
        elif n == "smooth_on":
            cfg["smooth"] = True
        elif n == "smooth_off":
            cfg["smooth"] = False
        elif n == "fetch_now":
            cfg["page"] = "Analiz"
            st.session_state.do_fetch = True
        _reply(PHRASES[n])
    elif n == "test_toggle":
        cfg["test_mode"] = not cfg["test_mode"]
        cfg["page"] = "Analiz"
        if not cfg["test_mode"]:
            st.session_state.stream_buffer = []
        _reply("Test sinyalini başlatıyorum." if cfg["test_mode"] else "Test sinyalini durduruyorum.")
    elif n == "help":
        _reply(content.ZETA_HELP)
    elif n == "greet":
        say(PHRASES["greet"])
    elif n == "navigate":
        cfg["page"] = p["page"]
        _reply(f"{p['page']} bölümünü açıyorum.")
    elif n == "set_poll":
        cfg["poll_interval"] = int(p["value"])
        _reply(f"Yenileme aralığını {int(p['value'])} saniye yapıyorum.")
    elif n == "set_fs":
        cfg["fs"] = float(p["value"])
        _reply(f"Örnekleme frekansını {int(p['value'])} hertz yapıyorum.")
    elif n == "set_stimulus":
        cfg["stimulus"] = p["value"]
        cfg["page"] = "Analiz"
        _reply(f"Deney aşamasını {p['value']} olarak ayarlıyorum.")
    elif n == "set_path":
        from ui_state import clean_group_id
        cfg["group_id"] = clean_group_id(p["value"])
        _reply(f"ESP32 veri yolunu {cfg['group_id']} olarak ayarlıyorum.")
    elif n == "set_name":
        cfg["record_name"] = p["value"]
        cfg["page"] = "Analiz"
        _reply(f"Grup adını {p['value']} olarak kaydediyorum.")
    elif n in ("analyze", "recommend", "finish", "play_tone"):
        cfg["page"] = "Analiz"
        st.session_state.zeta_deferred = {"kind": n, "hz": p.get("hz")}
    elif n == "download_hint":
        cfg["page"] = "Geçmiş / Raporlar"
        _reply("Raporlar bölümünü açıyorum. CSV raporunu indir düğmesi tablonun altında.")
    elif n == "reset_records":
        st.session_state.zeta_confirm = {"action": "reset_records"}
        say("Tüm ölçüm kayıtları silinecek. Onaylıyor musunuz? Evet ya da hayır diyebilirsiniz.")
    elif n == "logout":
        st.session_state.zeta_confirm = {"action": "logout"}
        say("Oturumu kapatacağım. Onaylıyor musunuz? Evet ya da hayır diyebilirsiniz.")
    elif n == "confirm_yes" and awaiting:
        st.session_state.pop("zeta_confirm", None)
        if awaiting["action"] == "reset_records":
            from record_manager import reset_records
            reset_records()
            st.session_state.zeta_persist_reset = True
            _reply("Tüm ölçüm kayıtlarını siliyorum.")
        else:
            st.session_state.zeta_do_logout = True
            _reply("Oturumu kapatıyorum.")
    elif n == "confirm_no":
        st.session_state.pop("zeta_confirm", None)
        say("Tamam, işlemi iptal ettim.")
    elif n == "repeat":
        last = st.session_state.get("zeta_last_spoken")
        say(last["text"], last.get("tone")) if last else say("Henüz tekrar edecek bir şey söylemedim.")
    elif n == "stop_speaking":
        say("", kind="stop")
    elif n.startswith("explain_"):
        _explain(n, p)
    else:
        say(UNKNOWN_REPLY)


def _explain(n: str, p: dict) -> None:
    if n == "explain_self":
        say(f"{ACK} {content.ZETA_SELF}")
    elif n == "explain_site":
        say(f"{ACK} {content.ZETA_SITE}")
    elif n == "explain_both":
        say(f"{ACK} {content.ZETA_BOTH}")
    elif n == "explain_purpose":
        say(f"{ACK} {content.ZETA_PURPOSE}")
    elif n == "explain_run":
        say(f"{ACK} {content.ZETA_RUN}")
    elif n == "explain_pipeline":
        say(f"{ACK} {content.ZETA_PIPELINE}")
    elif n == "explain_frequencies":
        hz = p.get("hz")
        f = content.FREQ_BY_HZ.get(hz)
        if f:
            say(f"{ACK} {hz} hertz için: {f['claim']} Bilimsel durum: {f['science']} Projedeki rolü: {f['role']}")
        else:
            say(f"{ACK} {content.FREQUENCY_GENERAL}")
            st.session_state.cfg["page"] = "Frekans Rehberi"


def resolve_deferred(metrics: dict, finish_callback) -> None:
    """Analiz sayfasında ölçüm hesaplandıktan sonra, sonuca bağlı komutları (analiz, öneri, kaydet, frekans çal) tamamlar."""
    d = st.session_state.pop("zeta_deferred", None)
    if not d:
        return
    kind, valid = d["kind"], bool(metrics.get("is_valid"))
    reco = recommend(metrics)
    if kind == "analyze":
        if not valid:
            say(f"{ACK} Veriyi analiz ediyorum. Ölçüm geçerli değil: {metrics.get('quality')}. Test sinyalini açabilir veya sensör verisini bekleyebilirsiniz.")
        else:
            hrv = (f" SDNN {metrics['sdnn_ms']:.0f}, RMSSD {metrics['rmssd_ms']:.0f} milisaniye." if metrics.get("hrv_valid") and metrics.get("rmssd_ms") is not None
                   else " Kayıt süresi kısa olduğu için değişkenlik değerleri raporlanmadı.")
            say(f"{ACK} Veriyi analiz ediyorum. Kalp hızı dakikada {metrics['bpm']:.0f} atım.{hrv}")
    elif kind == "recommend":
        say(f"{ACK} Önerileri hazırlıyorum. " + (reco.speech() if reco else
            f"Geçerli bir ölçüm olmadığı için öneri üretemiyorum: {metrics.get('quality')}."))
    elif kind == "play_tone":
        hz = d.get("hz") or (reco.hz if reco else None)
        if hz:
            say(f"{ACK} {int(hz)} hertz deneysel tonu düşük ses seviyesinde çalıyorum. Rahatsızlık hissederseniz durdurun.", tone_hz=int(hz))
        else:
            say(f"{ACK} Önce geçerli bir ölçüm gerekli; sonra size uygun frekansı çalabilirim.")
    elif kind == "finish":
        ok, msg = finish_callback()
        say(f"{ACK} {msg}")


# ------------------------------------------------------------------ yazıyla komut + durum arayüzü
def render_status_ui() -> None:
    heard = st.session_state.get("zeta_heard")
    reply = st.session_state.get("zeta_last_reply")
    if heard:
        st.caption(f"Duyulan: “{heard}”")
    if reply:
        st.info(reply)
    if st.session_state.get("zeta_confirm"):
        st.warning("Zeta onay bekliyor: “evet” veya “hayır” deyin.")
    err = st.session_state.get("zeta_voice_error")
    if err:
        st.caption("ElevenLabs sesi kullanılamadı, tarayıcı sesi devrede: " + err)
    with st.expander("Zeta · yazıyla komut ve ses tanılama"):
        with st.form("zeta_text_form", clear_on_submit=True):
            text = st.text_input("Komut", placeholder="ör. mevcut test sinyali modunu aktifleştir")
            if st.form_submit_button("Komutu çalıştır") and text.strip():
                run_command([text], heard=text)
                st.rerun()
        vc = voice_config()
        st.write(f"**ElevenLabs:** API anahtarı {'✔ tanımlı' if vc['has_key'] else '✘ yok'} · "
                 f"Ses kimliği {'✔ tanımlı' if vc['has_voice_id'] else '✘ yok (yedek ses kullanılıyor)'} · model `{vc['model']}`")
        if st.button("Ses testi yap", key="zeta_voice_test"):
            st.session_state.pop("zeta_voice_error", None)
            say("Merhaba, ben Zeta. Ses sistemim çalışıyor.")
            st.rerun()
        for item in reversed(st.session_state.get("zeta_history", [])):
            st.caption(f"{item['t']} · “{item['heard']}” → {item['reply'][:140]}")


# ------------------------------------------------------------------ isteğe bağlı LLM yedeği
_LLM_SYSTEM = (
    "Sen bir Türkçe komut sınıflandırıcısın. Kullanıcının cümlesini aşağıdaki niyetlerden BİRİNE eşle ve yalnızca JSON döndür: "
    '{"intent":"...","params":{}}. Niyetler: test_on, test_off, sync_on, sync_off, smooth_on, smooth_off, fetch_now, analyze, recommend, '
    "finish, help, explain_self, explain_site, explain_both, explain_purpose, explain_run, explain_pipeline, explain_frequencies, unknown. "
    "Emin değilsen unknown ver. Yalnızca JSON yaz."
)
_ALLOWED = {"test_on", "test_off", "sync_on", "sync_off", "smooth_on", "smooth_off", "fetch_now", "analyze", "recommend",
            "finish", "help", "explain_self", "explain_site", "explain_both", "explain_purpose", "explain_run",
            "explain_pipeline", "explain_frequencies"}


def _llm_fallback(text: str):
    """ANTHROPIC_API_KEY tanımlıysa, kural tabanlı motorun anlayamadığı cümleyi güvenli bir niyet listesine eşler."""
    key = secret("ANTHROPIC_API_KEY")
    if not key or not text.strip():
        return None
    try:
        import requests
        r = requests.post("https://api.anthropic.com/v1/messages", timeout=8,
                          headers={"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
                          json={"model": secret("ANTHROPIC_MODEL", "claude-haiku-5-5"), "max_tokens": 80, "system": _LLM_SYSTEM,
                                "messages": [{"role": "user", "content": text[:300]}]})
        if not r.ok:
            return None
        raw = "".join(b.get("text", "") for b in r.json().get("content", []) if b.get("type") == "text")
        data = json.loads(raw[raw.index("{"): raw.rindex("}") + 1])
        name = data.get("intent")
        return zeta_nlu.Intent(name, {}, 0.5, text) if name in _ALLOWED else None
    except Exception:
        return None


# ------------------------------------------------------------------ yanıt oynatıcı (ayrı, görünmez iframe)
PLAYER_TEMPLATE = r"""<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;background:transparent;font-family:Manrope,Arial,sans-serif}
.bar{display:flex;align-items:center;gap:10px;height:40px;padding:0 12px;border:1px solid #5e656e;border-radius:6px;
background:linear-gradient(145deg,#23272c,#111316);color:#cfd5dc;font-size:12px;letter-spacing:.04em}
.dot{width:7px;height:7px;border-radius:50%;background:#7d8590}.on .dot{background:#eef2f7;box-shadow:0 0 10px #fff}
button{border:1px solid #c7ced8;background:linear-gradient(145deg,#e4e8ed,#858e99);color:#080a0c;padding:5px 12px;border-radius:4px;font-size:11px;cursor:pointer}
</style></head><body><div class="bar" id="bar"><i class="dot"></i><span id="t">Zeta hazır</span><span style="flex:1"></span><button id="b" style="display:none"></button></div>
<script>
const P=__PAYLOAD__;
let ch=null;try{ch=new BroadcastChannel('spektral-zeta')}catch(e){}
const t=document.getElementById('t'),b=document.getElementById('b'),bar=document.getElementById('bar');
let audio=null,osc=null,actx=null,gain=null,tick=null;
const note=(on)=>{try{ch&&ch.postMessage({type:'speaking',on:on,id:P.id})}catch(e){}bar.classList.toggle('on',on)};
function stopAll(){try{if(audio){audio.pause();audio.currentTime=0}}catch(e){}try{speechSynthesis.cancel()}catch(e){}
 try{if(osc){gain.gain.cancelScheduledValues(actx.currentTime);gain.gain.setTargetAtTime(0,actx.currentTime,.15);const o=osc;setTimeout(()=>{try{o.stop()}catch(e){}},700);osc=null}}catch(e){}
 clearTimeout(tick);note(false);t.textContent='Zeta hazır'}
if(ch)ch.onmessage=(e)=>{if(e.data&&(e.data.type==='stop'||(e.data.type==='speaking'&&e.data.on&&e.data.id!==P.id)))stopAll()};
function afterSpeech(){note(false);t.textContent='Zeta hazır';b.style.display='';b.textContent='Tekrar dinle';if(P.tone&&!osc)setTimeout(playTone,350)}
function speakBrowser(){
 try{const u=new SpeechSynthesisUtterance(P.text);u.lang='tr-TR';u.rate=1;
  const v=speechSynthesis.getVoices().find(v=>/^tr/i.test(v.lang));if(v)u.voice=v;
  u.onstart=()=>{note(true);t.textContent='Zeta konuşuyor (tarayıcı sesi)'};u.onend=u.onerror=()=>{afterSpeech()};
  speechSynthesis.cancel();speechSynthesis.speak(u);return true}catch(e){return false}}
function playTone(){
 try{actx=new(window.AudioContext||window.webkitAudioContext)();osc=actx.createOscillator();gain=actx.createGain();
  osc.type='sine';osc.frequency.value=P.tone;gain.gain.value=0;osc.connect(gain).connect(actx.destination);osc.start();
  gain.gain.setTargetAtTime(0.06,actx.currentTime,1.2);t.textContent=P.tone+' Hz deneysel ton çalıyor (düşük ses)';bar.classList.add('on');
  b.style.display='';b.textContent='Tonu durdur';b.onclick=stopAll;tick=setTimeout(stopAll,45000);if(actx.state==='suspended')actx.resume()}catch(e){t.textContent='Ton çalınamadı: '+e.message}}
function startSpeech(){
 if(P.audio){audio=new Audio('data:audio/mpeg;base64,'+P.audio);
  audio.onplay=()=>{note(true);t.textContent='Zeta konuşuyor'};audio.onended=()=>{afterSpeech()};
  audio.onerror=()=>{if(!speakBrowser())t.textContent='Ses oynatılamadı'};
  const pr=audio.play();if(pr&&pr.catch)pr.catch(()=>{t.textContent='Tarayıcı otomatik sesi engelledi — dokunun';b.style.display='';b.textContent='Sesi oynat'})}
 else{if(!speakBrowser())t.textContent='Ses desteklenmiyor'}
 b.onclick=()=>{b.style.display='none';if(audio){audio.currentTime=0;audio.play()}else speakBrowser()}}
(function(){
 if(P.kind==='stop'){try{ch&&ch.postMessage({type:'stop'})}catch(e){}return}
 let seen=false;try{seen=sessionStorage.getItem('zeta_played_'+P.id)==='1';sessionStorage.setItem('zeta_played_'+P.id,'1')}catch(e){}
 if(seen){t.textContent='Zeta hazır';b.style.display='';b.textContent='Tekrar dinle';b.onclick=()=>{b.style.display='none';startSpeech()};return}
 startSpeech();
})();
</script></body></html>"""
