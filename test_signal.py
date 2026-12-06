"""Dahili sentetik EKG üretici (gerçek sensör verisi değildir). Zeta/öneri motorunu göstermek için senaryolar sunar."""
from __future__ import annotations
import numpy as np

# senaryo: (ortalama BPM, RR standart sapması ms, açıklama)
SCENARIOS = {
    "Dengeli": (74, 38, "Orta kalp hızı, orta değişkenlik"),
    "Sakin / dinlenik": (62, 55, "Düşük kalp hızı, yüksek değişkenlik"),
    "Gergin": (92, 16, "Yüksek kalp hızı, düşük değişkenlik"),
    "Yüksek uyarılma (öfke)": (112, 9, "Çok yüksek kalp hızı, çok düşük değişkenlik"),
    "Heyecanlı": (96, 64, "Yüksek kalp hızı, korunmuş değişkenlik"),
    "Düşük enerji": (56, 14, "Düşük kalp hızı, düşük değişkenlik"),
}


def _beat(phase):
    return (0.15 * np.exp(-((phase - .18) / .035) ** 2) - .22 * np.exp(-((phase - .28) / .012) ** 2)
            + 1.35 * np.exp(-((phase - .30) / .015) ** 2) - .30 * np.exp(-((phase - .32) / .012) ** 2)
            + .32 * np.exp(-((phase - .52) / .055) ** 2))


def generate(scenario: str, fs: float, seconds: float = 75.0, seed: int = 7) -> np.ndarray:
    bpm, rr_sd, _ = SCENARIOS.get(scenario, SCENARIOS["Dengeli"])
    rng = np.random.default_rng(seed)
    mean_rr = 60.0 / bpm
    beats, t = [], 0.0
    while t < seconds + 3:
        beats.append(t)
        t += float(np.clip(rng.normal(mean_rr, rr_sd / 1000.0), 0.4, 1.6))
    beats = np.asarray(beats)
    ts = np.arange(0, seconds, 1.0 / fs)
    idx = np.clip(np.searchsorted(beats, ts, side="right") - 1, 0, len(beats) - 2)
    phase = (ts - beats[idx]) / (beats[idx + 1] - beats[idx])
    wander = 0.10 * np.sin(2 * np.pi * 0.25 * ts)
    noise = rng.normal(0, 0.025, ts.size)
    sig = 2048 + 700 * (_beat(phase) + wander + noise)
    return np.clip(sig, 10, 4085)
