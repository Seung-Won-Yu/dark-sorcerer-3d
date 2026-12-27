"""가면 뒤에서 울리는 낮은 목소리를 만든다. 녹음한 소리나 음성 합성 서비스를 쓰지 않고, 성대의 떨림과 입안의 울림을 직접 계산한다.
말은 뜻이 없는 지어낸 언어다.

세 마디 모두 새로 만들기:
  uvx --with numpy python tools/web/step8_voice.py assets/sound
직접 녹음한 목소리로 바꾸기(가면 울림과 홀의 잔향은 똑같이 입힌다. 이름은 등장말·주문1·주문2):
  uvx --with numpy python tools/web/step8_voice.py assets/sound 등장말 녹음.wav
끝나면 python3 tools/web/manifest.py
"""
import json
import os
import subprocess
import sys
import tempfile
import wave

import numpy as np

SR, LOW = 44100, 22050
# 소리마다 입안이 울리는 높이(Hz) 셋과, [떨림, 숨, 마찰] 세기. 마찰은 (가운데 높이, 폭)의 잡음
SOUNDS = {
    "a": ((730, 1090, 2440), (1.0, 0.05, 0), None),
    "o": ((570, 840, 2410), (1.0, 0.05, 0), None),
    "u": ((330, 870, 2240), (0.9, 0.05, 0), None),
    "e": ((530, 1740, 2480), (0.95, 0.05, 0), None),
    "i": ((300, 2200, 2950), (0.85, 0.05, 0), None),
    "r": ((480, 1250, 1750), (0.8, 0.05, 0), None),
    "l": ((380, 1000, 2500), (0.7, 0.03, 0), None),
    "m": ((260, 950, 2150), (0.5, 0.0, 0), None),
    "n": ((270, 1500, 2450), (0.5, 0.0, 0), None),
    "v": ((300, 900, 2200), (0.45, 0.08, 0.10), (1800, 1700)),
    "z": ((300, 1500, 2500), (0.45, 0.06, 0.30), (5200, 1600)),
    "zh": ((310, 1700, 2300), (0.40, 0.08, 0.34), (2700, 900)),
    "sh": ((320, 1700, 2300), (0.0, 0.12, 0.50), (2600, 900)),
    "kh": ((560, 1150, 2300), (0.0, 0.45, 0.42), (1250, 420)),
    "th": ((380, 1300, 2500), (0.0, 0.25, 0.12), (3400, 2200)),
    "k": ((330, 1500, 2100), (0.0, 0.0, 0.0), (1500, 500)),
    "d": ((280, 1650, 2550), (0.18, 0.0, 0.0), (3000, 1400)),
    "g": ((280, 1450, 2100), (0.18, 0.0, 0.0), (1400, 500)),
    "_": ((500, 1200, 2400), (0.0, 0.0, 0.0), None),
}
STOPS = {"k": 0.55, "d": 0.30, "g": 0.34}
# (소리, 길이 초, 성대 높이 배율, 세기). 마지막 값은 맞춰야 할 순간인가
LINES = {
    "등장말": dict(
        file="voice1", f0=64, seed=3, hit=0.0, level=0.80,
        say=[("v", .09, 1.0, .8), ("o", .20, 1.05, 1), ("r", .11, 1.02, .9), ("a", .30, 1.0, 1), ("kh", .15, .95, .8), ("_", .16, 1, 0),
             ("m", .11, .98, .9), ("a", .17, 1.0, 1), ("d", .06, .97, .7), ("u", .32, .95, 1), ("r", .16, .9, .8), ("_", .20, 1, 0),
             ("zh", .13, .92, .9), ("a", .16, .97, 1), ("th", .10, .92, .7), ("u", .42, .90, 1), ("l", .26, .80, .8)],
    ),
    "주문1": dict(
        file="voice2", f0=70, seed=11, hit="KH", level=0.86,
        say=[("a", .17, .90, .8), ("z", .12, .92, .8), ("m", .10, .94, .8), ("o", .26, .98, .9), ("r", .14, 1.02, .9), ("e", .20, 1.06, .95), ("n", .13, 1.08, .9),
             ("_", .10, 1, 0), ("KH", .13, 1.1, 1.0), ("a", .62, 1.28, 1.25), ("l", .30, .98, .8)],
    ),
    "주문2": dict(
        file="voice3", f0=66, seed=29, hit="G", level=0.86,
        say=[("sh", .14, .9, .8), ("u", .20, .92, .85), ("l", .10, .95, .8), ("v", .08, .96, .8), ("a", .22, 1.0, .9), ("r", .14, 1.03, .9), ("i", .16, 1.08, .9), ("m", .16, 1.05, .9),
             ("_", .09, 1, 0), ("G", .08, 1.1, .9), ("r", .12, 1.2, 1.1), ("o", .60, 1.26, 1.25), ("m", .34, .92, .8)],
    ),
}


def band(x, lo, hi, sr=SR):
    f = np.fft.rfftfreq(len(x), 1 / sr)
    k = 1 / (1 + (np.maximum(f, 1e-3) / hi) ** 4) * (1 - 1 / (1 + (f / max(lo, 1e-3)) ** 4))
    return np.fft.irfft(np.fft.rfft(x) * k, len(x))


def glide(times, values, t, blur):
    """마디마다 정해진 값을 이어, 입이 움직이는 만큼 부드럽게 옮겨 간다"""
    y = np.interp(t, times, values)
    m = max(3, int(blur / (t[1] - t[0])) | 1)
    w = np.hanning(m + 2)[1:-1]
    return np.convolve(np.pad(y, m // 2, mode="edge"), w / w.sum(), "valid")


def tract(x, formants, wide):
    """입안: 울림통 다섯을 줄지어 지난다. 높이가 시시각각 바뀌므로 표본마다 계산한다"""
    y = x.tolist()
    for f, b in zip(formants, wide):
        r = np.exp(-np.pi * b / LOW)
        B = (2 * r * np.cos(2 * np.pi * f / LOW)).tolist()
        c = -r * r
        a = [1 - q - c for q in B]
        p = q1 = 0.0
        for i, v in enumerate(y):
            o = a[i] * v + B[i] * p + c * q1
            q1, p = p, o
            y[i] = o
    return np.array(y)


def folds(r, f0, gain, rough):
    """성대: 열렸다 닫히는 바람. 한 번 걸러 약하게 떨려 낮게 으르렁거린다"""
    n = len(f0)
    ph = np.cumsum(f0 * (1 + 0.012 * np.interp(np.arange(n), np.arange(0, n + 400, 400), r.standard_normal(n // 400 + 2))) / LOW)
    k = np.floor(ph).astype(int)
    u = ph - k
    open_ = 0.62
    g = np.where(u < open_, (u / open_) ** 2 * (1 - u / open_) * 6.75, 0)
    beat = (1 - rough * (k % 2)) * (1 + 0.10 * r.standard_normal(k.max() + 2)[k])
    flow = g * beat
    return np.diff(flow, prepend=0) * 9 * gain, flow


def speak(line):
    r = np.random.default_rng(line["seed"])
    say = [(p.lower(), d, f, a, p.isupper()) for p, d, f, a in line["say"]]
    lead = 0.12
    n = int((lead + sum(s[1] for s in say) + 0.25) * LOW)
    t = np.arange(n) / LOW
    at, mid, hit = lead, [], 0.0
    tracks = [[], [], [], [], [], []]  # 울림 셋, 떨림, 숨, 마찰
    pitch, bursts, trills = [], [], []
    for p, d, f, a, mark in say:
        F, (av, ah, af), _ = SOUNDS[p]
        if mark:
            hit = at
        for x in (at + d * 0.25, at + d * 0.75):
            mid.append(x)
            for q, v in zip(tracks, (*F, av * a, ah * a, af * a)):
                q.append(v)
            pitch.append(f)
        if p in STOPS:
            bursts.append((at + d * 0.92, STOPS[p] * a, SOUNDS[p][2]))
        if p == "r":
            trills.append((at, at + d))
        at += d
    F1, F2, F3 = (glide(mid, q, t, 0.055) for q in tracks[:3])
    av, ah = (glide(mid, q, t, 0.035) for q in tracks[3:5])
    edge = np.clip(t / lead, 0, 1) * np.clip((at + 0.16 - t) / 0.3, 0, 1)
    av, ah = av * edge, ah * edge
    for a, b in trills:  # 굴리는 소리: 혀가 1초에 스물네 번 막았다 연다
        w = np.clip((t - a) / 0.03, 0, 1) * np.clip((b + 0.02 - t) / 0.03, 0, 1)
        av = av * (1 - 0.72 * w * (0.5 + 0.5 * np.cos(2 * np.pi * 24 * (t - a))) ** 2)
    f0 = line["f0"] * glide(mid, pitch, t, 0.12) * (1 + 0.010 * np.sin(2 * np.pi * 4.6 * t))
    out = np.zeros(n)
    noise = r.standard_normal(n)
    for scale, turn, rough, g in ((0.86, 1.0, 0.28, 1.0), (0.80, 0.502, 0.12, 0.85), (0.89, 1.009, 0.40, 0.45)):
        src, flow = folds(r, f0 * turn, av, rough)
        src = src + noise * ah * 0.16 * (0.35 + flow)
        fs = [F1 * scale, F2 * scale, F3 * scale, np.full(n, 3300 * scale), np.full(n, 3900 * scale)]
        out += g * tract(src, fs, (85, 105, 150, 230, 300))
    whisper = tract(noise * (av * 0.5 + ah) * 0.10, [F1 * 0.92, F2 * 0.92, F3 * 0.92, np.full(n, 3100.0)], (130, 150, 210, 300))
    out = out / np.abs(out).max() + 0.32 * whisper / np.abs(whisper).max()
    # 마찰과 터짐은 원래 표본 수로
    x = np.fft.irfft(np.concatenate([np.fft.rfft(out), np.zeros(n - n // 2 - 1 + n // 2)]), 2 * n) * 2
    T, at = np.arange(len(x)) / SR, lead
    for p, d, f, a, _ in say:
        af, shape = SOUNDS[p][1][2], SOUNDS[p][2]
        if shape and af:
            w = np.clip((T - at + 0.02) / 0.05, 0, 1) * np.clip((at + d + 0.02 - T) / 0.05, 0, 1)
            x += band(r.standard_normal(len(x)), shape[0] - shape[1], shape[0] + shape[1]) * w * af * a * 0.8
        at += d
    for b, g, shape in bursts:
        a = np.maximum(T - b, 0)
        x += band(r.standard_normal(len(x)), shape[0] - shape[1], shape[0] + shape[1]) * (T >= b) * np.exp(-a * 95) * g * 1.6
    return x, hit


def mask(x, r):
    """쇠 가면 안에서 울리고, 돌로 된 홀에 퍼진다"""
    x = np.concatenate([x, np.zeros(int(2.6 * SR))])
    x = band(x, 45, 6500)
    f = np.maximum(np.fft.rfftfreq(len(x), 1 / SR), 1)
    x = np.fft.irfft(np.fft.rfft(x) * (1 + 2.6 * (f / 1500) ** 2 / (1 + (f / 1500) ** 2)), len(x))  # 또렷하게 들리는 높은 쪽을 살린다
    x = np.tanh(x / np.abs(x).max() * 2.0) / np.tanh(2.0)
    f = np.maximum(np.fft.rfftfreq(len(x), 1 / SR), 1)
    shell = 1 + sum(g / (1 + ((f - c) / w) ** 2) for c, w, g in ((410, 60, 0.7), (1130, 70, 0.9), (1890, 90, 0.6), (3050, 160, 0.5)))
    shell = shell * (1 + 0.9 / (1 + (f / 150) ** 2))  # 가슴의 낮은 울림
    X = np.fft.rfft(x) * shell
    for sec, g in ((0.0017, 0.34), (0.0029, 0.24)):  # 입 앞의 쇠판에서 되돌아오는 소리
        X = X * (1 + g * np.exp(-2j * np.pi * f * sec))
    x = np.fft.irfft(X, len(x))
    m = int(2.6 * SR)
    t = np.arange(m) / SR
    n = 1 << int(np.ceil(np.log2(len(x) + m)))
    both = []
    for _ in range(2):
        ir = (band(r.standard_normal(m), 60, 900) * np.exp(-t * 3.4) + 0.5 * band(r.standard_normal(m), 600, 3400) * np.exp(-t * 4.6)) * np.clip((t - 0.028) / 0.01, 0, 1)
        ir /= np.sqrt((ir**2).sum())
        both.append(x + 0.24 * np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(ir, n), n)[: len(x)])
    return np.stack(both, 1)


def record(path):
    """직접 녹음한 파일. 조금 낮추고 앞뒤의 빈 곳을 자른다"""
    with wave.open(path) as w:
        assert w.getsampwidth() == 2, "16비트 wav로 저장해 주세요"
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float).reshape(-1, w.getnchannels()).mean(1)
        rate = w.getframerate()
    x = np.interp(np.arange(0, len(x), 0.84 * rate / SR), np.arange(len(x)), x)
    loud = np.flatnonzero(np.abs(x) > 0.03 * np.abs(x).max())
    return np.concatenate([np.zeros(int(0.05 * SR)), x[loud[0] : loud[-1] + int(0.1 * SR)]])


if __name__ == "__main__":
    out, only, mine = (sys.argv[1:] + [None, None])[:3]
    assert not only or only in LINES, f"'{only}'은 없는 대사입니다. 있는 것: {', '.join(LINES)}"
    index = json.load(open(out + "/index.json"))
    for name, line in LINES.items():
        if only and name != only:
            continue
        x, hit = (record(mine), index.get(name, [0, 0])[1]) if mine else speak(line)
        y = mask(x, np.random.default_rng(line["seed"] + 100))
        k = int(1.2 * SR)
        y[-k:] *= np.linspace(1, 0, k)[:, None] ** 2
        y = y / np.abs(y).max() * line["level"]
        with tempfile.TemporaryDirectory() as tmp:
            wav = os.environ.get("KEEP", tmp) + f"/{line['file']}.wav"
            with wave.open(wav, "wb") as w:
                w.setnchannels(2)
                w.setsampwidth(2)
                w.setframerate(SR)
                w.writeframes((y * 32767).astype("<i2").tobytes())
            subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", "64000", wav, f"{out}/{line['file']}.m4a"], check=True)
        index[name] = [line["file"], round(hit, 3)]
        print(name, round(len(y) / SR, 2), "초, 맞는 순간", round(hit, 2), "크기", round(float(np.sqrt((y**2).mean())), 3), os.path.getsize(f"{out}/{line['file']}.m4a"), "바이트")
    json.dump(index, open(out + "/index.json", "w"), ensure_ascii=False, indent=1)
