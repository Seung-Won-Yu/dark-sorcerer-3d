"""석상이 내는 세 소리를 합성해 assets/sound에 넣는다: 돌이 갈리며 움직임, 금이 감, 무너짐. 녹음한 소리는 쓰지 않는다.

uvx --with numpy python tools/web/step7_stone.py assets/sound
python3 tools/web/manifest.py
"""
import json
import os
import subprocess
import sys
import tempfile
import wave

import numpy as np

SR, out = 44100, sys.argv[1]


def band(x, lo, hi):
    f = np.fft.rfftfreq(len(x), 1 / SR)
    k = 1 / (1 + (np.maximum(f, 1e-3) / hi) ** 4) * (1 - 1 / (1 + (f / max(lo, 1e-3)) ** 4))
    return np.fft.irfft(np.fft.rfft(x) * k, len(x))


def room(r, x, sec, wet):
    m = int(sec * SR)
    t = np.arange(m) / SR
    ir = band(r.standard_normal(m), 60, 1800) * np.exp(-t * 6.9 / sec)
    ir /= np.sqrt((ir**2).sum())
    n = 1 << int(np.ceil(np.log2(len(x) + m)))
    return x + wet * np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(ir, n), n)[: len(x)]


def knock(r, size, g):
    """돌덩이 하나가 부딪히는 소리. size가 클수록 낮고 길다"""
    n = int((0.10 + 0.32 * size) * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    f0 = 1500 * (1 - 0.86 * size) * r.uniform(0.8, 1.25)
    for k, a in zip((1, 1.58, 2.27, 3.41, 4.9), (1, 0.7, 0.55, 0.3, 0.2)):
        y += a * np.sin(2 * np.pi * f0 * k * r.uniform(0.96, 1.04) * t + r.uniform(0, 6)) * np.exp(-t * (26 + 60 * (1 - size)) * (0.7 + 0.4 * k))
    y += band(r.standard_normal(n), 300, 5200) * np.exp(-t * 170) * 1.5  # 부딪히는 순간의 딱 소리
    y += np.sin(2 * np.pi * 58 * t) * np.exp(-t * 13) * size * 1.8
    return y * g


def drop(y, at, x):
    i = int(at * SR)
    m = min(len(x), len(y) - i)
    if m > 0:
        y[i : i + m] += x[:m]


def grind(r):
    """무거운 돌이 돌 위에서 걸렸다 미끄러지기를 되풀이한다"""
    n = int(2.4 * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    at = 0.02
    while at < 2.1:
        gap = r.uniform(0.012, 0.042)
        m = int(gap * 1.6 * SR)
        s = np.arange(m) / SR
        drop(y, at, band(r.standard_normal(m), 90, 1500) * np.exp(-s * 85) * r.uniform(0.3, 1.0))
        at += gap
    y += band(r.standard_normal(n), 35, 240) * 1.1 * (0.5 + 0.5 * np.sin(2 * np.pi * 7 * t + 2 * np.sin(9 * t))) ** 2
    y *= np.interp(t, [0, 0.25, 0.9, 1.5, 2.4], [0, 0.8, 1, 0.55, 0])
    for _ in range(9):
        drop(y, r.uniform(0.3, 2.0), knock(r, r.uniform(0.02, 0.2), r.uniform(0.06, 0.22)))
    return room(r, y, 1.4, 0.35), 0.6


def crack(r):
    n = int(1.1 * SR)
    y = np.zeros(n)
    drop(y, 0.03, knock(r, 0.75, 1.0))
    drop(y, 0.034, knock(r, 0.35, 0.8))
    for _ in range(26):  # 갈라지며 튀는 잔조각
        a = 0.03 + r.exponential(0.12)
        drop(y, a, knock(r, r.uniform(0, 0.22), 0.5 * np.exp(-a * 4) * r.uniform(0.3, 1)))
    return room(r, y, 1.0, 0.3), 0.8


def fall(r):
    n = int(4.2 * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for _ in range(95):  # 큰 덩어리는 처음에, 잔돌은 오래
        a = 0.05 + r.gamma(2.0, 0.28)
        s = np.clip(r.uniform(0.1, 1.0) * np.exp(-a * 0.55), 0, 1)
        drop(y, a, knock(r, s, r.uniform(0.25, 0.9) * np.exp(-a * 0.55)))
    a = np.maximum(t - 0.05, 0)
    y += band(r.standard_normal(n), 30, 170) * (1 - np.exp(-a * 14)) * np.exp(-a * 1.5) * 9
    y += np.sin(2 * np.pi * (38 * a + 30 * (1 - np.exp(-a * 6)) / 6)) * (1 - np.exp(-a * 70)) * np.exp(-a * 2.8) * 2.4
    y += band(r.standard_normal(n), 400, 3200) * np.interp(t, [0, 0.3, 0.9, 4.2], [0, 0.10, 0.16, 0])  # 내려앉는 흙먼지
    return room(r, y, 2.4, 0.5), 0.92


index = json.load(open(out + "/index.json"))
with tempfile.TemporaryDirectory() as tmp:
    for name, file, make, seed, pre in (("돌갈림", "grind", grind, 5, 0.0), ("돌깨짐", "crack", crack, 21, 0.03), ("무너짐", "fall", fall, 8, 0.05)):
        y, top = make(np.random.default_rng(seed))
        k = int(0.35 * SR)
        y[-k:] *= np.linspace(1, 0, k) ** 2
        y = np.tanh(y / np.abs(y).max() * 1.9) / np.tanh(1.9) * top
        with wave.open(f"{tmp}/a.wav", "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes((y * 32767).astype("<i2").tobytes())
        subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", "64000", f"{tmp}/a.wav", f"{out}/{file}.m4a"], check=True)
        index[name] = [file, pre]
        print(name, round(len(y) / SR, 2), "초", os.path.getsize(f"{out}/{file}.m4a"), "바이트")
json.dump(index, open(out + "/index.json", "w"), ensure_ascii=False, indent=1)
