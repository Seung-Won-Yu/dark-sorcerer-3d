"""천둥 두 가지를 합성한다. 녹음한 소리는 쓰지 않는다.

uvx --with numpy python tools/web/step4_thunder.py 출력폴더   → 천둥.wav, 먼천둥.wav
이어서 afconvert -f m4af -d aac -b 80000 이름.wav assets/sound/thunder1.m4a (먼천둥은 thunder2)
"""
import sys
import wave

import numpy as np

SR, out = 44100, sys.argv[1]


def band(x, lo, hi):
    """주파수 lo~hi만 남긴다. 가장자리는 완만하게"""
    f = np.fft.rfftfreq(len(x), 1 / SR)
    k = 1 / (1 + (np.maximum(f, 1e-3) / hi) ** 4) * (1 - 1 / (1 + (f / max(lo, 1e-3)) ** 4))
    return np.fft.irfft(np.fft.rfft(x) * k, len(x))


def smooth(r, n, hz):
    """느리게 오르내리는 0~1 곡선"""
    m = int(n / SR * hz) + 4
    return np.interp(np.arange(n) / SR * hz, np.arange(m), r.random(m))


def rumble(r, n, lo, hi, hz):
    """구름 사이를 구르는 소리: 낮은 잡음의 세기가 불규칙하게 뭉쳤다 풀린다"""
    a = smooth(r, n, hz) ** 2.2 * 1.6 + smooth(r, n, hz * 2.7) ** 3 * 0.8
    return band(r.standard_normal(n), lo, hi) * a


def room(r, x, sec, wet):
    """돌로 된 홀의 울림"""
    m = int(sec * SR)
    t = np.arange(m) / SR
    ir = band(r.standard_normal(m), 40, 1400) * np.exp(-t * 6.9 / sec)
    ir /= np.sqrt((ir**2).sum())
    n = 1 << int(np.ceil(np.log2(len(x) + m)))
    return x + wet * np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(ir, n), n)[: len(x)]


def save(name, ch, top):
    y = np.stack(ch, 1)
    k = int(0.9 * SR)
    y[-k:] *= np.linspace(1, 0, k)[:, None] ** 2
    y = np.tanh(y / np.abs(y).max() * 1.7) / np.tanh(1.7) * top
    with wave.open(f"{out}/{name}.wav", "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((y * 32767).astype("<i2").tobytes())
    print(name, round(len(y) / SR, 2), "초, 크기", round(float(np.sqrt((y**2).mean())), 3))


def near(seed):
    """가까운 번개: 찢어지는 소리가 짧게 겹친 뒤 쿵 하고 내려앉아 길게 구른다"""
    r, n = np.random.default_rng(seed), int(6.2 * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for at, g in [(0, 0.8), (0.035, 0.5), (0.08, 1.0), (0.15, 0.55), (0.24, 0.7), (0.41, 0.35)]:
        a = np.maximum(t - at - r.uniform(0, 0.008), 0)
        y += g * band(r.standard_normal(n), 300, 5200) * (a > 0) * np.exp(-a * r.uniform(16, 30)) * 0.55
    a = np.maximum(t - 0.09, 0)
    y += 1.9 * np.sin(2 * np.pi * (34 * a + 26 * (1 - np.exp(-a * 7)) / 7)) * (1 - np.exp(-a * 90)) * np.exp(-a * 2.6)
    y += rumble(r, n, 28, 210, 7) * (1 - np.exp(-a * 9)) * np.exp(-a * 0.62) * 6.5
    y += rumble(r, n, 90, 620, 9) * np.exp(-a * 1.5) * 1.6
    return room(r, y, 2.6, 0.5)


def far(seed):
    """먼 번개: 찢어지는 소리 없이 낮게 부풀었다가 가라앉는다"""
    r, n = np.random.default_rng(seed), int(6.5 * SR)
    t = np.arange(n) / SR
    shape = (1 - np.exp(-t * 2.1)) * np.exp(-np.maximum(t - 1.1, 0) * 0.72)
    return room(r, (rumble(r, n, 26, 130, 4) * 3 + rumble(r, n, 60, 260, 6) * 0.8) * shape, 3.0, 0.6)


save("천둥", [near(5), 0.75 * near(5) + 0.4 * near(9)], 0.92)
save("먼천둥", [far(3), 0.7 * far(3) + 0.5 * far(8)], 0.62)
