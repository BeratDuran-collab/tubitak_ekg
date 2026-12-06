from __future__ import annotations
import requests
from config import FIREBASE_DB_URL, secret

RECORD_KEY = "Grup / Kişi"


def _db_url() -> str:
    return secret("FIREBASE_DB_URL", FIREBASE_DB_URL).rstrip("/")


def _get(path: str, id_token: str | None, timeout: float):
    params = {"auth": id_token} if id_token else None
    return requests.get(_db_url() + path, params=params, timeout=timeout)


def fetch_group_data(group_id: str, uid: str | None = None, id_token: str | None = None, timeout: float = 4.0):
    """Önce kullanıcıya ait yol, sonra eski ESP32 ortak yolu denenir. Dönüş: (paket, durum, canlı_mı)."""
    paths = ([f"/users/{uid}/groups/{group_id}.json"] if uid else []) + [f"/gruplar/{group_id}.json"]
    last = "Veri bulunamadı"
    for path in paths:
        try:
            response = _get(path, id_token, timeout)
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, dict) and data:
                    packet = extract_latest_packet(data)
                    if packet:
                        return packet, "Firebase bağlantısı aktif", True
                last = "Yolda henüz veri yok"
            elif response.status_code in (401, 403):
                last = "Yetki hatası (Firebase kuralları veya oturum süresi)"
            else:
                last = f"HTTP {response.status_code}"
        except requests.RequestException as exc:
            last = f"Bağlantı hatası: {type(exc).__name__}"
    return None, last, False


def extract_latest_packet(data):
    if not isinstance(data, dict):
        return None
    if "samples" in data:
        return data
    for key in ("son_veri", "live", "paket", "current"):
        value = data.get(key)
        if isinstance(value, dict) and "samples" in value:
            return value
    packets = [(str(k), v) for k, v in data.items() if isinstance(v, dict) and "samples" in v]
    if not packets:
        return None

    def sort_key(item):
        packet = item[1]
        try:
            return (float(packet.get("timestamp", packet.get("seq", 0))), item[0])
        except (TypeError, ValueError):
            return (0.0, item[0])
    return sorted(packets, key=sort_key)[-1][1]


def migrate_record(rec: dict) -> dict:
    """Eski 'Denek N' kayıtlarını 'Grup N' adlandırmasına taşır."""
    if not isinstance(rec, dict):
        return {}
    rec = dict(rec)
    if "Denek" in rec and RECORD_KEY not in rec:
        value = str(rec.pop("Denek"))
        rec[RECORD_KEY] = "Grup " + value[6:] if value.startswith("Denek ") else value
    return rec


def save_subject_records(uid: str, records: list[dict], id_token: str):
    if not uid or not id_token:
        raise ValueError("Kullanıcı kimliği doğrulanamadı.")
    response = requests.put(f"{_db_url()}/users/{uid}/subject_records.json", params={"auth": id_token},
                            json=records, timeout=8)
    response.raise_for_status()
    return response.json()


def load_subject_records(uid: str, id_token: str):
    if not uid or not id_token:
        return []
    response = _get(f"/users/{uid}/subject_records.json", id_token, 8)
    if response.status_code != 200:
        return []
    data = response.json()
    if isinstance(data, dict):          # Firebase boşluklu dizileri sözlük olarak döndürebilir
        data = [v for _, v in sorted(data.items(), key=lambda kv: int(kv[0]) if str(kv[0]).isdigit() else 0)]
    if not isinstance(data, list):
        return []
    return [migrate_record(r) for r in data if isinstance(r, dict)]


def get_profile(uid: str, id_token: str) -> dict:
    try:
        response = _get(f"/users/{uid}/profile.json", id_token, 6)
        data = response.json() if response.status_code == 200 else {}
        return data if isinstance(data, dict) else {}
    except (requests.RequestException, ValueError):
        return {}


def update_profile(uid: str, id_token: str, fields: dict) -> None:
    response = requests.patch(f"{_db_url()}/users/{uid}/profile.json", params={"auth": id_token},
                              json=fields, timeout=6)
    response.raise_for_status()
