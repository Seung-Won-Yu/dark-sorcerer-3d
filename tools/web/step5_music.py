"""등장 곡과 배경 음악 세 겹을 합성한다. 녹음한 소리나 남의 곡은 쓰지 않는다.

uvx --with numpy python tools/web/step5_music.py 출력폴더   → entrance.wav base.wav power.wav dark.wav
이어서 afconvert -f m4af -d aac -b 80000 base.wav assets/sound/music/base.m4a (entrance는 -b 128000, dark는 -b 48000)

레단조(D minor), 여덟 화음, 화음마다 6초. 세 겹은 길이가 같거나 절반이라 언제 섞어도 박자와 화음이 맞는다.
모든 소리를 고리 모양 버퍼에 적고 울림도 고리로 계산해, 끝과 처음이 저절로 이어진다.
파일에는 앞뒤로 PAD초를 더 붙인다. 압축하면서 생기는 앞뒤의 빈틈을 피해 가운데만 되풀이해 튼다.
"""
import sys
import wave

import numpy as np

SR, CHORD, PAD = 44100, 6.0, 0.25
BEAT = CHORD / 4
L = int(CHORD * 8 * SR)
NOTE = dict(C=0, Db=1, D=2, Eb=3, E=4, F=5, Gb=6, G=7, Ab=8, A=9, Bb=10, B=11)
rng = np.random.default_rng(1224)

# 화음: 낮은 음부터. 레 음이 바닥에 버티다가 마지막 두 화음에서만 내려간다
CHORDS = [
    ["D1", "D2", "A2", "D3", "F3"],
    ["D1", "D2", "A2", "E3", "F3"],
    ["D1", "D2", "Bb2", "D3", "F3"],
    ["D1", "D2", "Bb2", "D3", "G3"],
    ["D1", "D2", "Bb2", "Eb3", "G3"],
    ["D1", "D2", "A2", "D3", "F3"],
    ["G1", "G2", "Bb2", "D3", "E3"],
    ["A1", "A2", "Db3", "E3", "G3"],
]
# 가락: (박, 음, 길이). 다섯 음을 뛰어올랐다가 반음씩 내려앉는다
TUNE = [
    (0, "D3", 1.5), (1.5, "A3", 2.5), (4, "Bb3", 1), (5, "A3", 1), (6, "F3", 4),
    (16, "G3", 2), (18, "Eb3", 2), (20, "F3", 1), (21, "E3", 1), (22, "D3", 2.5),
    (25, "Bb3", 1.5), (26.5, "G3", 1.5), (28, "A3", 2), (30, "E3", 2.2),
]


def hz(n):
    return 440 * 2 ** ((NOTE[n[:-1]] - 9) / 12 + int(n[-1]) - 4)


def drift(n, rate):
    """-1~1을 느리게 떠도는 값"""
    m = int(n / SR * rate) + 4
    p = rng.uniform(-1, 1, m)
    x = np.arange(n) / SR * rate
    i = x.astype(int)
    f = x - i
    f = f * f * (3 - 2 * f)
    return p[i] * (1 - f) + p[i + 1] * f


def saw(freq):
    """각진 모서리를 둥글린 톱니파. freq는 순간 주파수"""
    d = freq / SR
    p = (rng.random() + np.cumsum(d)) % 1.0
    y = 2 * p - 1
    a, b = p < d, p > 1 - d
    t = p[a] / d[a]
    y[a] -= t + t - t * t - 1
    t = (p[b] - 1) / d[b]
    y[b] -= t * t + t + t + 1
    return y


def shape(n, up, down):
    """부드럽게 커졌다가 사라지는 곡선. n은 전체 길이"""
    t = np.arange(n) / SR
    e = n / SR
    s = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
    return s(t / up) * s((e - t) / down)


def put(bus, y, at, pan=0.0, gain=1.0):
    """고리 버퍼에 더한다. pan -1 왼쪽, 1 오른쪽"""
    n = bus.shape[0]
    i = (int(at * SR) + np.arange(len(y))) % n
    a = (pan + 1) * np.pi / 4
    np.add.at(bus[:, 0], i, y * gain * np.cos(a))
    np.add.at(bus[:, 1], i, y * gain * np.sin(a))


def eq(x, curve):
    """고리 버퍼 전체에 주파수 곡선을 건다. curve(f)는 크기"""
    n = x.shape[0]
    f = np.maximum(np.fft.rfftfreq(n, 1 / SR), 1e-3)
    return np.fft.irfft(np.fft.rfft(x, axis=0) * curve(f).reshape(-1, *[1] * (x.ndim - 1)), n, axis=0)


def low(f, c, k=2):
    return 1 / np.sqrt(1 + (f / c) ** (2 * k))


def high(f, c, k=2):
    return 1 / np.sqrt(1 + (c / f) ** (2 * k))


def peak(f, c, q, g):
    return g / np.sqrt(1 + (q * (f / c - c / f)) ** 2)


def hall(x, sec=5.5, dry=1.0, wet=0.8, seed=3):
    """돌로 된 큰 홀. 높은 소리일수록 빨리 사라진다"""
    r = np.random.default_rng(seed)
    n, m = x.shape[0], int(sec * 1.25 * SR)
    t = np.arange(m) / SR
    ir = np.zeros((n, 2))
    f = np.maximum(np.fft.rfftfreq(m, 1 / SR), 1e-3)
    for lo, hi, k in [(60, 250, 1.0), (250, 900, 0.9), (900, 2600, 0.62), (2600, 7000, 0.3)]:
        for c in range(2):
            z = np.fft.irfft(np.fft.rfft(r.standard_normal(m)) * low(f, hi, 3) * high(f, lo, 3), m)
            ir[:m, c] += z * np.exp(-6.9 * t / (sec * k))
    ir[:m] *= (1 - np.exp(-t / 0.045))[:, None]  # 벽이 멀어 울림이 한 박자 늦게 찬다
    ir = np.roll(ir, int(0.03 * SR), 0)
    ir /= np.sqrt((ir**2).sum() / 2)
    mid = np.stack([0.75 * x[:, 0] + 0.25 * x[:, 1], 0.25 * x[:, 0] + 0.75 * x[:, 1]], 1)
    return dry * x + wet * np.fft.irfft(np.fft.rfft(mid, axis=0) * np.fft.rfft(ir, axis=0), n, axis=0)


def strings(bus, note, at, dur, gain, pan=0.0, voices=6, up=1.4, down=1.8, vib=0.004, spread=0.35):
    """여럿이 함께 긋는 현. 사람마다 음과 세기가 조금씩 흔들린다"""
    n = int((dur + down) * SR)
    for v in range(voices):
        t = np.arange(n) / SR
        f = hz(note) * 2 ** (rng.normal(0, 4.5) / 1200 + 3.0 * drift(n, 0.7) / 1200)
        f = f * (1 + vib * np.clip(t / 1.5, 0, 1) * np.sin(2 * np.pi * (rng.uniform(4.6, 5.6) * t + rng.random())))
        y = saw(f) * (1 + 0.22 * drift(n, 2.3)) * shape(n, up * rng.uniform(0.8, 1.25), down)
        put(bus, y, at + rng.uniform(-0.05, 0.05), pan + spread * (2 * (v + 0.5) / voices - 1), gain / np.sqrt(voices))


def choir(bus, note, at, dur, gain, voices=8, up=1.1, down=1.6, pan=0.0):
    """저음 합창의 목청 소리. 입 모양은 나중에 버스 전체에 건다"""
    n = int((dur + down) * SR)
    t = np.arange(n) / SR
    for v in range(voices):
        cents = rng.normal(0, 9) + 7 * drift(n, 1.1) - 45 * np.exp(-t * rng.uniform(5, 9))  # 살짝 아래에서 음을 잡는다
        f = hz(note) * 2 ** (cents / 1200)
        f = f * (1 + 0.0095 * np.clip((t - 0.5) / 1.4, 0, 1) * np.sin(2 * np.pi * (rng.uniform(4.7, 5.9) * t + rng.random())))
        y = saw(f) + 0.05 * rng.standard_normal(n)
        y *= (1 + 0.18 * drift(n, 3.1)) * shape(n, up * rng.uniform(0.75, 1.3), down)
        put(bus, y, at + rng.uniform(-0.09, 0.09), pan + 0.8 * (2 * (v + 0.5) / voices - 1), gain / np.sqrt(voices))


def mouth(f, kind, up=1.0):
    """모음: 우/오/아. 목청 소리에 거는 울림통. up을 올리면 여자 목소리처럼 울림통이 작아진다"""
    src = low(f, 210 * up**4, 1) * low(f, 5200 * up, 2)
    f = f / up
    form = {
        "우": [(330, 5, 1.0), (720, 7, 0.32), (2350, 9, 0.05), (2900, 9, 0.04)],
        "오": [(430, 5, 1.0), (790, 7, 0.55), (2450, 9, 0.09), (2950, 10, 0.07)],
        "아": [(640, 5, 1.0), (1060, 7, 0.72), (2550, 9, 0.2), (3050, 10, 0.15)],
    }[kind]
    return src * (sum(peak(f, c, q, g) for c, q, g in form) + 0.05) * high(f, 70, 2)


def brass(bus, note, at, dur, gain, pan=0.0, voices=3, hit=0, edge=0.0):
    """금관. 세게 불수록 밝아진다. hit는 부풀리지 않고 바로 터뜨릴 때 차오르는 시간(초), edge는 있는 힘껏 불 때의 쇳소리"""
    n = int((dur + 1.2) * SR)
    t = np.arange(n) / SR
    if hit:
        e = np.clip(t / hit, 0, 1) * (0.72 + 0.28 * np.exp(-t * 2.4)) * np.clip((dur + 0.5 - t) / 0.5, 0, 1) ** 1.5
    else:
        e = np.clip(t / (dur * 0.55), 0, 1) ** 1.6 * shape(n, 0.25, 1.6)
    f0 = np.maximum(np.fft.rfftfreq(n, 1 / SR), 1e-3)
    for v in range(voices):
        y = saw(hz(note) * 2 ** ((rng.normal(0, 4) + 3 * drift(n, 0.9)) / 1200))
        s = np.fft.rfft(y)
        dark, mid, bright, top = (np.fft.irfft(s * low(f0, c, 2), n) for c in (260, 700, 1900, 5200))
        y = dark * e + (mid - dark) * e**1.8 + (bright - mid) * e**3.2 * 0.8 + (top - bright) * e**4 * edge
        put(bus, y, at + rng.uniform(-0.03, 0.03), pan + 0.25 * (v - (voices - 1) / 2), gain / np.sqrt(voices))


def drum(bus, at, gain, pitch=52.0, pan=0.0, body=1.5):
    """큰북: 가죽이 울리는 낮은 음과 채가 닿는 둔한 소리"""
    n = int(3.2 * SR)
    t = np.arange(n) / SR
    f = np.maximum(np.fft.rfftfreq(n, 1 / SR), 1e-3)
    skin = np.sin(2 * np.pi * (pitch * t + pitch * 0.55 * (1 - np.exp(-t * 22)) / 22)) * np.exp(-t * 3.2 / body)
    skin += 0.42 * np.sin(2 * np.pi * pitch * 1.59 * t + 1) * np.exp(-t * 5.4) + 0.2 * np.sin(2 * np.pi * pitch * 2.14 * t) * np.exp(-t * 8)
    hit = np.fft.irfft(np.fft.rfft(rng.standard_normal(n) * np.exp(-t * 42)) * low(f, 900, 2) * high(f, 90, 1), n)
    put(bus, (skin * (1 - np.exp(-t * 700)) + 1.5 * hit) * shape(n, 0.0005, 1.0), at, pan, gain)


def bell(bus, note, at, gain, pan=0.0):
    """멀리서 한 번 치는 종. 종의 배음은 정수배가 아니다"""
    n = int(14 * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for r, a, d in [(0.5, 0.8, 0.22), (1, 1, 0.34), (1.19, 0.7, 0.5), (1.5, 0.35, 0.7), (2, 0.75, 0.62), (2.52, 0.3, 1.1), (2.67, 0.24, 1.3), (3.01, 0.3, 1.5), (4.1, 0.16, 2.3), (5.4, 0.08, 3.4)]:
        for s in (-0.0009, 0.0011):
            y += a * 0.5 * np.sin(2 * np.pi * (hz(note) * r * (1 + s) * t + rng.random())) * np.exp(-t * d)
    put(bus, y * (1 - np.exp(-t * 260)) * shape(n, 0.001, 4.0), at, pan, gain)


def organ(bus, note, at, dur, gain, up=0.09, down=0.35, pan=0.0):
    """파이프 오르간: 관마다 배음 하나씩. 조금씩 어긋난 두 벌이 겹쳐 넓게 울린다"""
    n = int((dur + down) * SR)
    t = np.arange(n) / SR
    env = np.clip(t / up, 0, 1) * np.clip((dur + down - t) / down, 0, 1)
    for r, a in [(0.5, 0.5), (1, 1.0), (2, 0.8), (3, 0.34), (4, 0.5), (6, 0.2), (8, 0.24), (12, 0.1), (16, 0.07)]:
        if hz(note) * r > 6500:
            continue
        for side in (-1, 1):
            y = np.sin(2 * np.pi * (hz(note) * r * (1 + side * rng.uniform(0.0006, 0.0016)) * t + rng.random()))
            put(bus, y * env, at, np.clip(pan + side * 0.75, -1, 1), a * gain * 0.5)


def boom(bus, at, gain, top=78.0, floor=36.0):
    """바닥이 꺼지는 듯한 한 방. 일부러 찌그러뜨려 배음을 만들어서 작은 스피커에서도 들린다"""
    n = int(3.6 * SR)
    t = np.arange(n) / SR
    y = np.sin(2 * np.pi * (floor * t + (top - floor) * (1 - np.exp(-t * 7)) / 7)) * np.exp(-t * 1.7)
    put(bus, np.tanh(4.5 * y) * np.exp(-t * 0.9) * (1 - np.exp(-t * 400)) * shape(n, 0.001, 1.0), at, 0, gain)


def crash(bus, at, gain, sec=1.0, swell=0.0):
    """큰 심벌: 높은 소리일수록 먼저 사라진다. swell초를 주면 거꾸로 차올라 at에서 끊긴다"""
    n = int((swell or 7 * sec) * SR)
    t = np.arange(n) / SR
    f = np.maximum(np.fft.rfftfreq(n, 1 / SR), 1e-3)
    for pan in (-0.8, 0.0, 0.8):
        z = np.fft.rfft(rng.standard_normal(n))
        y = np.zeros(n)
        for lo, hi, a, d in [(280, 700, 0.5, 0.8), (700, 1800, 0.8, 1.1), (1800, 4200, 1.0, 1.7), (4200, 8500, 0.8, 2.8)]:
            k = np.clip(t / swell, 0, 1) ** (2 + d) if swell else np.exp(-t * d / sec)
            y += a * np.fft.irfft(z * high(f, lo, 3) * low(f, hi, 3), n) * k
        y *= np.clip((n / SR - t) / 0.02, 0, 1) if swell else (1 - np.exp(-t * 500))
        put(bus, y, at - swell, pan, gain)


def gong(bus, at, gain, pitch=62.0):
    """징: 처음엔 낮게 울리고 한 박자 늦게 높은 소리가 피어난다"""
    n = int(9 * SR)
    t = np.arange(n) / SR
    r = np.random.default_rng(int(pitch * 10))
    for k in range(46):
        f = pitch * (1 + 0.62 * k + r.uniform(-0.25, 0.25)) if k else pitch
        y = np.sin(2 * np.pi * (f * t + r.random())) * np.exp(-t * (0.32 + f / 2600)) * (1 - np.exp(-t / (0.004 + f / 5200)))
        put(bus, y, at, r.uniform(-0.8, 0.8), gain * (1 / (1 + k * 0.16)))


def ensemble(bus, at, gain, pitch=52.0, body=1.4):
    """북 여럿이 함께 친다. 사람마다 조금씩 늦고 북마다 높이가 달라 넓고 두껍다"""
    for pan, k, g in [(0, 1, 1), (-0.6, 1.21, 0.62), (0.6, 1.34, 0.58), (-0.3, 1.9, 0.34), (0.35, 2.1, 0.32)]:
        drum(bus, at + abs(rng.normal(0, 0.007)), gain * g, pitch * k, pan, body)


def new(n=L):
    return np.zeros((n, 2))


def rms(x):
    return np.sqrt((x**2).mean())


def level(x, db):
    return x * 10 ** (db / 20) / rms(x)


def save(name, x, db, loop=True):
    """크기를 맞춰 적는다. 되풀이할 것은 앞뒤로 PAD초씩 이어 붙인다"""
    x = eq(x, lambda f: high(f, 34, 3) * low(f, 9000, 2))
    x = level(x, db)
    x = np.tanh(x * 1.2) / 1.2
    p = int(PAD * SR)
    y = np.concatenate([x[-p:], x, x[:p]]) if loop else x
    with wave.open(f"{sys.argv[1]}/{name}.wav", "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())
    print(name, len(y) / SR, "초, 최대", round(float(np.abs(y).max()), 2), flush=True)


def up8(note):
    """한 옥타브 위"""
    return note[:-1] + str(int(note[-1]) + 1)


def bow(f):
    """현악기 몸통의 울림"""
    return low(f, 950, 1) * low(f, 3400, 2) * (0.7 + peak(f, 270, 2.2, 0.7) + peak(f, 480, 3, 0.5) + peak(f, 1150, 3, 0.35))


def base():
    """늘 깔리는 겹: 콘트라베이스와 첼로의 긴 화음, 먼 합창, 첼로 가락과 그것을 받는 호른, 오르간의 낮은 버팀음, 마디 머리의 먼 북과 종"""
    st, ch, hc, solo, hn, og, dr, bl = (new() for _ in range(8))
    for i, c in enumerate(CHORDS):
        at = i * CHORD - 0.7
        w = [0.6, 0.75, 1.1, 0.9, 1.3, 0.85, 0.8, 1.1][i]  # 두 번 부풀었다 가라앉는다
        strings(st, c[0], at, CHORD + 0.6, 0.8 * w, voices=3, spread=0.12, vib=0.001)
        strings(st, c[1], at, CHORD + 0.6, 0.9 * w, pan=0.1, voices=4, spread=0.25, vib=0.002)
        strings(st, c[2], at + 0.1, CHORD + 0.4, 0.55 * w, pan=-0.25)
        strings(st, c[3], at + 0.2, CHORD + 0.3, 0.38 * w * w, pan=0.3)
        strings(st, c[4], at + 0.35, CHORD + 0.1, 0.34 * w * w, pan=-0.1)
        k = [0.2, 0.55, 1, 0.85, 1.3, 0.6, 0.85, 1.15][i]
        for j, g in [(1, 0.9), (2, 1.0), (3, 0.85), (4, 0.7)]:
            choir(ch, c[j], at + 0.4, CHORD - 0.3, g * k, voices=6)
        for j in (3, 4):  # 한 옥타브 위의 높은 합창은 부풀 때만 얇게
            choir(hc, up8(c[j]), at + 0.7, CHORD - 0.6, k * k, voices=6, up=1.8)
        organ(og, c[1], at + 0.7, CHORD - 0.35, 1.0, up=0.8, down=0.7)
        organ(og, c[2], at + 0.7, CHORD - 0.35, 0.45 * k, up=1.2, down=0.7)
        drum(dr, i * CHORD, 1.0 if i % 4 == 0 else 0.55, 50, -0.15, 1.6)
        if i % 4 == 3:
            for q, g in [(3, 0.3), (3.5, 0.45)]:
                drum(dr, i * CHORD + q * BEAT, g, 56, 0.2, 1.0)
    for b, n, d in TUNE:
        strings(solo, n, b * BEAT, d * BEAT * 0.92, 1.0, pan=-0.18, voices=3, up=0.38, down=0.7, vib=0.007, spread=0.12)
        brass(hn, n, b * BEAT, d * BEAT * 0.95, 0.35 if b < 16 else 1.0, 0.35, voices=3, hit=0.35)  # 뒤쪽 절반에서 호른이 가락을 받는다
    bell(bl, "D3", 0.0, 1.0, 0.45)
    bell(bl, "D3", 24.0, 0.7, 0.5)
    st, solo = eq(st, bow), eq(solo, lambda f: (bow(f) + peak(f, 1700, 2, 0.12)) * high(f, 120, 1))
    ch = eq(ch, lambda f: mouth(f, "우") + 0.6 * mouth(f, "오"))
    hc = eq(hc, lambda f: mouth(f, "우", 1.17) + 0.8 * mouth(f, "아", 1.17))
    hn = eq(hn, lambda f: high(f, 90, 1) * low(f, 1500, 1) * (0.6 + peak(f, 380, 1.6, 0.8)))
    og = eq(og, lambda f: low(f, 900, 1))
    return (
        hall(level(st, -20), 5.0, 0.8, 0.55)
        + hall(level(ch, -23), 6.5, 0.35, 1.0, 5)
        + hall(level(hc, -29), 7.0, 0.2, 1.0, 19)
        + hall(level(solo, -22), 5.5, 0.55, 0.8, 7)
        + hall(level(hn, -25), 6.5, 0.35, 0.95, 11)
        + hall(level(og, -26), 6.0, 0.6, 0.7, 17)
        + hall(level(dr, -28), 6.0, 0.4, 0.9, 13)
        + hall(level(bl, -32), 7.0, 0.3, 1.0, 9)
    )


def power():
    """마법을 쓸 때 올라오는 겹: 바탕의 가락을 한 옥타브 위에서 금관과 높은 합창이 부르고, 그 밑을 합창·오르간·북·쉬지 않고 긋는 현이 받친다"""
    ch, hc, br, tp, og, dr, cy, os = (new() for _ in range(8))
    sub = {"D1": "D2", "G1": "G2", "A1": "A2"}
    unit = CHORD / 16
    for i, c in enumerate(CHORDS):
        at = i * CHORD
        for j, g, o in [(1, 0.8, 0), (2, 0.9, 0), (3, 1.0, 0), (4, 1.0, 0)]:
            choir(ch, c[j], at - 0.3, CHORD - 0.3, g, voices=7, up=0.6)
        for j in (2, 3, 4):
            choir(hc, up8(c[j]), at - 0.25, CHORD - 0.35, 0.75, voices=6, up=0.6)
        root = sub[c[0]]
        for m, g, p in [(root, 1.0, 0.25), (c[2], 0.8, -0.3), (c[3], 0.6, 0.1), (c[4], 0.6, -0.1)]:
            brass(br, m, at - 0.02, CHORD * 0.42, g, p, hit=0.09)
            brass(br, m, at + 2 * BEAT, CHORD * 0.48, 0.8 * g, p)  # 뒤 절반은 부풀어 오른다
        for m, g in [(c[1], 1.0), (c[2], 0.6), (c[3], 0.6), (c[4], 0.6), (up8(c[3]), 0.35)]:
            organ(og, m, at - 0.02, CHORD - 0.2, g, up=0.12, down=0.4)
        # 셋·셋·둘로 묶인 박: 앞으로 쏠리며 걸어간다
        for q in range(16):
            strong = q % 8 in (0, 3, 6)
            m = {"D": "Eb", "G": "Ab", "A": "Bb"}[root[:-1]] + root[-1] if q == 14 else root
            for o, g in [(0, 1.0), (1, 0.6)]:
                strings(os, m if not o else up8(m), at + q * unit, 0.12, g * (1.0 if strong else 0.5), voices=3, up=0.03, down=0.2, vib=0, spread=0.35, pan=-0.1 + 0.2 * o)
            if strong:
                ensemble(dr, at + q * unit, {0: 1.15, 8: 0.85}.get(q, 0.55), 50 if q % 8 == 0 else 57, 1.5 if q % 8 == 0 else 1.0)
        if i % 4 == 3:
            for q, g in [(13, 0.3), (14, 0.42), (15, 0.55), (15.5, 0.6)]:
                ensemble(dr, at + q * unit, g, 60, 0.8)
            crash(cy, at + CHORD, 0.8, swell=1.8)
        if i % 4 == 0:
            crash(cy, at, 1.0, 1.1)
            gong(cy, at, 0.12)
    for b, m, d in TUNE:
        for n, g, p in [(m, 0.8, 0.3), (up8(m), 1.0, -0.2)]:
            brass(tp, n, b * BEAT - 0.02, d * BEAT * 0.93, g, p, voices=4, hit=0.1, edge=0.3)
        choir(hc, up8(m), b * BEAT - 0.12, d * BEAT * 0.93, 1.5, voices=8, up=0.25, down=0.5)
    ch = eq(ch, lambda f: mouth(f, "아") + 0.5 * mouth(f, "오"))
    hc = eq(hc, lambda f: mouth(f, "아", 1.17))
    br = eq(br, lambda f: high(f, 60, 1) * (0.6 + peak(f, 420, 1.6, 0.8)))
    tp = eq(tp, lambda f: high(f, 120, 1) * (0.7 + peak(f, 900, 1.4, 0.7)))
    os = eq(os, lambda f: bow(f) + peak(f, 2400, 1.2, 0.1))
    return (
        hall(level(ch, -21.5), 5.5, 0.5, 0.85, 5)
        + hall(level(hc, -23), 6.5, 0.4, 0.95, 19)
        + hall(level(br, -22.5), 5.0, 0.65, 0.6, 11)
        + hall(level(tp, -23.5), 5.5, 0.6, 0.7, 23)
        + hall(level(og, -25), 6.0, 0.6, 0.7, 17)
        + hall(level(dr, -22), 4.5, 0.95, 0.5, 13)
        + hall(level(cy, -33), 5.0, 0.8, 0.5, 15)
        + hall(level(os, -25), 3.6, 0.85, 0.4, 7)
    )


def dark():
    """불이 꺼졌을 때의 겹(절반 길이): 유리 긋는 듯한 높은 현, 숨소리, 느린 심장 박동. 바탕에 버티는 레 음과 그 반음 위, 라 음만 쓴다"""
    n = L // 2
    hi, br, ht = new(n), new(n), new(n)
    for at, note, d, g, p in [(0, "D5", 9, 1, -0.5), (5, "Eb5", 7, 0.5, 0.5), (11, "D5", 10, 0.9, 0.35), (14, "A5", 6, 0.35, -0.55), (18, "Eb5", 5, 0.45, -0.3), (2, "D4", 20, 0.8, 0)]:
        strings(hi, note, at, d, g, pan=p, voices=5, up=3.0, down=3.0, vib=0.001, spread=0.3)
    t = np.arange(int(5 * SR)) / SR
    for at, g, p in [(1.5, 1, -0.4), (9.2, 0.7, 0.5), (16.4, 0.9, 0.1)]:
        put(br, rng.standard_normal(len(t)) * np.sin(np.pi * t / 5) ** 2, at, p, g)
    for k in range(8):
        drum(ht, k * 3.0, 1.0, 56, 0, 0.8)
        drum(ht, k * 3.0 + 0.42, 0.6, 52, 0, 0.7)
    hi = eq(hi, lambda f: high(f, 260, 1) * low(f, 1100, 1) * low(f, 2600, 2) * (0.5 + peak(f, 1250, 4, 0.4)))
    br = eq(br, lambda f: mouth(f, "오") / low(f, 210, 1) * high(f, 250, 1))
    ht = eq(ht, lambda f: low(f, 190, 2))
    return hall(level(hi, -24), 7.0, 0.25, 1.0, 5) + hall(level(br, -31), 6.0, 0.4, 0.9, 7) + hall(level(ht, -24), 4.0, 0.9, 0.4, 9)


# 등장 장면의 때(초). src/show.js의 EYES·CUT·FIRES·RISE와 맞춘다. HOME에서 배경 음악의 첫 박이 시작된다
EYES, CUT, FIRES, RISE, HOME = 0.5, 2.3, [2.6, 3.1, 3.8, 4.5], 6.9, 11.2


def entrance():
    """등장 곡: 어둠 속 눈빛 → 홀이 드러나는 큰 타격 → 화로마다 북과 금관 → 오르간과 합창이 한 계단씩 차오름 → 일어설 때 온 악기와 합창이 가락을 부르고, 배경 음악의 첫 박에서 으뜸화음으로 닫는다"""
    n = int(24 * SR)
    t = np.arange(n) / SR
    fr = np.maximum(np.fft.rfftfreq(n, 1 / SR), 1e-3)
    lowst, trem, ch, hc, oh, br, tp, og, dr, bm, cy, bl, air = (new(n) for _ in range(13))
    ramp = lambda a, b, k=2.0: np.where((t >= a) & (t < b), np.clip((t - a) / (b - a), 0, 1) ** k, 0) * np.clip((b + 0.03 - t) / 0.03, 0, 1)

    # 어둠: 바닥을 긁는 낮은 현과 입을 다문 합창, 숨을 들이마시듯 커지는 바람
    strings(lowst, "D1", 0, CUT + 0.4, 0.5, voices=4, up=1.6, down=0.9, spread=0.2, vib=0)
    choir(oh, "D2", EYES, 1.9, 0.8, up=0.6, down=0.8)
    choir(oh, "A2", EYES + 0.3, 1.5, 0.45, up=0.7, down=0.6)
    choir(oh, "Eb3", EYES + 0.8, 1.1, 0.4, up=0.7, down=0.5)
    bell(bl, "D3", EYES, 0.6, -0.2)
    crash(cy, CUT, 0.5, swell=1.5)
    for c in range(2):
        z = rng.standard_normal(n)
        for a, b, g in [(0.7, CUT, 1.0), (5.4, RISE, 0.9)]:
            air[:, c] += np.fft.irfft(np.fft.rfft(z * ramp(a, b, 3.2)) * high(fr, 500, 1) * low(fr, 3200, 1), n) * g

    # 홀이 드러난다: 온 악기로 레단조 화음 한 방
    boom(bm, CUT, 1.0)
    ensemble(dr, CUT, 1.7, 46, 1.9)
    crash(cy, CUT, 1.0, 1.0)
    gong(cy, CUT, 0.3)
    for m, g, p in [("D1", 0.8, 0), ("D2", 1, 0.2), ("A2", 0.9, -0.3), ("D3", 0.9, 0.3), ("F3", 0.7, -0.1)]:
        brass(br, m, CUT - 0.02, 1.4, g, p, voices=4, hit=0.05, edge=0.35)
        organ(og, m, CUT - 0.01, 1.3, 0.8 * g, up=0.03, down=0.6)
    for m in ("D3", "A3", "D4", "F4"):
        choir(ch if m[-1] == "3" else hc, m, CUT - 0.06, 0.85, 1.1, voices=8, up=0.1, down=0.5)
    strings(lowst, "D1", CUT, 2.4, 1.0, voices=4, up=0.08, down=0.8, vib=0)
    strings(lowst, "D2", CUT, 2.4, 0.8, voices=4, up=0.08, down=0.8, vib=0.002)
    # 화로가 하나씩 타오를 때마다 북과 짧은 금관. 갈수록 두꺼워진다
    for i, (at, notes) in enumerate(zip(FIRES, [["D2", "A2"], ["D2", "A2"], ["Eb2", "Bb2", "Eb3"], ["D2", "A2", "D3"]])):
        ensemble(dr, at, 0.6 + 0.17 * i, 50 + 2 * i, 1.2)
        for m in notes:
            brass(br, m, at - 0.02, 0.32, 0.55 + 0.13 * i, 0.2 * (-1) ** i, hit=0.04, edge=0.2)

    # 일어서기 전: 시 플랫 → 솔단조 → 라 화음. 맨 윗소리가 레 미 파 솔 라 도샤프로 올라간다
    for a, b, notes in [(3.6, 4.9, ["Bb1", "Bb2", "D3", "F3"]), (4.8, 5.8, ["G1", "G2", "Bb2", "D3", "G3"]), (5.7, RISE, ["A1", "A2", "Db3", "E3", "A3"])]:
        for j, m in enumerate(notes):
            strings(trem, m, a, b - a, 0.8 if j else 1.0, pan=0.5 * (j / 2 - 1), voices=5, up=0.5, down=0.2, vib=0.002)
            organ(og, m, a, b - a, 0.16 + 0.2 * (a - 3.6), up=0.4, down=0.12)
            if j:
                choir(ch, m, a + 0.05, b - a - 0.1, 0.5, voices=6, up=0.5, down=0.2)
    for a, b, m in [(3.6, 4.3, "D4"), (4.3, 4.85, "E4"), (4.85, 5.3, "F4"), (5.3, 5.75, "G4"), (5.75, 6.3, "A4"), (6.3, RISE, "Db5")]:
        choir(hc, m, a, b - a, 0.95, voices=7, up=0.16, down=0.15)
        strings(trem, m, a, b - a, 0.6, voices=5, up=0.12, down=0.12)
    trem *= (0.62 + 0.38 * np.sin(2 * np.pi * 10.5 * t + 1.5 * drift(n, 2)))[:, None] * np.interp(t, [3.6, 5.6, RISE, RISE + 0.1], [0.25, 0.6, 1.4, 0])[:, None]
    lift = np.interp(t, [CUT + 1.2, 3.6, 5.6, RISE], [1, 0.3, 0.6, 1.2])[:, None]
    ch, hc = ch * lift, hc * lift
    for k in range(17):  # 북이 굴러 들어온다
        drum(dr, RISE - 1.5 + 1.5 * (k / 17) ** 0.86, 0.06 + 0.4 * (k / 17) ** 1.6, 57 + 20 * (k % 2), 0.4 * (-1) ** k, 0.6)
    crash(cy, RISE, 1.0, swell=1.7)

    # 일어선다: 가락은 금관과 합창이 함께, 그 밑으로 화음. 마지막에 미가 레로 풀리며 배경 음악으로 이어진다
    step = 0.5
    for b, m, d in [(0, "D", 1.5), (1.5, "A", 2.5), (4, "Bb", 1), (5, "A", 1), (6, "F", 1.5), (7.5, "E", 1.1)]:
        at, dur = RISE + b * step, d * step
        for o, g, p in [(2, 0.8, 0.3), (3, 1.0, 0.0), (4, 0.75, -0.3)]:
            brass(tp, m + str(o), at - 0.02, dur * 0.97, g, p, voices=4, hit=0.06, edge=0.45)
        choir(ch, m + "3", at - 0.1, dur + 0.05, 1.3, voices=9, up=0.18, down=0.4)
        for o, g in [(4, 1.4), (5, 0.5 if m in "DEF" else 0)]:
            if g:
                choir(hc, m + str(o), at - 0.1, dur + 0.05, g, voices=9, up=0.18, down=0.4)
    for b, d, notes in [
        (0, 4, ["D1", "D2", "A2", "D3", "F3", "A3", "D4"]),
        (4, 1, ["G1", "G2", "Bb2", "D3", "G3", "Bb3", "D4"]),
        (5, 1, ["F1", "F2", "A2", "C3", "F3", "A3", "C4"]),
        (6, 1.5, ["Bb1", "Bb2", "D3", "F3", "Bb3", "D4"]),
        (7.5, 1.1, ["A1", "A2", "Db3", "E3", "A3", "Db4"]),
    ]:
        at, dur = RISE + b * step, d * step
        for j, m in enumerate(notes):
            p = 0.8 * (j / (len(notes) - 1) - 0.5)
            strings(lowst, m, at, dur + 0.1, [1, 1, 0.9, 0.8, 0.8, 0.7, 0.7][j], pan=p, voices=5, up=0.08, down=0.6, vib=0.004)
            organ(og, m, at - 0.01, dur - 0.02, [1, 1, 0.7, 0.7, 0.7, 0.6, 0.6][j], up=0.04, down=0.3)
            if j < 5:
                brass(br, m, at - 0.02, dur * 0.95, 0.85, p, voices=3, hit=0.07, edge=0.25)
            if m[-1] in "34":
                choir(ch if m[-1] == "3" else hc, m, at - 0.08, dur + 0.05, 0.6, voices=6, up=0.18, down=0.4)
    for b, g in [(0, 1.8), (0.75, 0.5), (1.5, 1.0), (2.25, 0.5), (3, 0.8), (3.5, 0.6), (4, 1.2), (4.5, 0.5), (5, 1.0), (5.5, 0.5), (6, 1.35), (6.75, 0.5), (7.5, 1.0), (7.9, 0.5), (8.25, 0.7)]:
        ensemble(dr, RISE + b * step, g, 47 if g >= 1 else 55, 1.7 if g >= 1 else 1.0)
    # 닫는 화음: 배경 음악의 첫 박과 함께
    for j, m in enumerate(["D1", "D2", "A2", "D3", "F3", "A3", "D4"]):
        strings(lowst, m, HOME, 1.8, 0.7, pan=0.8 * (j / 6 - 0.5), voices=5, up=0.06, down=1.6, vib=0.004)
        organ(og, m, HOME, 1.5, 0.75, up=0.04, down=1.4)
        if j < 5:
            brass(br, m, HOME - 0.02, 1.2, 0.8, 0.6 * (j / 4 - 0.5), voices=3, hit=0.06, edge=0.25)
        if j > 2:
            choir(ch if m[-1] == "3" else hc, m, HOME - 0.08, 1.6, 1.0, voices=8, up=0.15, down=1.2)
    for at, g in [(RISE, 1.0), (HOME, 0.8)]:
        boom(bm, at, g)
        crash(cy, at, 1.2 * g, 1.2)
        gong(cy, at, 0.32 * g, 58)
    ensemble(dr, HOME, 1.6, 46, 1.9)

    # 큰 타격 직전에 숨을 멈춘다. 울림은 남는다
    hush = np.interp(t, [CUT - 0.3, CUT - 0.1, CUT - 0.03, RISE - 0.3, RISE - 0.12, RISE - 0.04], [1, 0.12, 1, 1, 0.06, 1])[:, None]
    for b in (lowst, trem, ch, hc, oh, og, air):
        b *= hush
    ch = eq(ch, lambda f: mouth(f, "아") + 0.5 * mouth(f, "오"))
    hc = eq(hc, lambda f: mouth(f, "아", 1.17))
    oh = eq(oh, lambda f: mouth(f, "우"))
    lowst, trem = eq(lowst, bow), eq(trem, lambda f: bow(f) + peak(f, 2200, 1.2, 0.1))
    br = eq(br, lambda f: high(f, 55, 1) * (0.6 + peak(f, 420, 1.6, 0.8)))
    tp = eq(tp, lambda f: high(f, 110, 1) * (0.7 + peak(f, 900, 1.4, 0.7)))
    y = (
        hall(level(lowst, -24), 3.8, 0.9, 0.38)
        + hall(level(trem, -31), 4.0, 0.7, 0.6, 7)
        + hall(level(ch, -23), 4.6, 0.7, 0.62, 5)
        + hall(level(hc, -23.5), 5.0, 0.65, 0.68, 19)
        + hall(level(oh, -34), 6.0, 0.4, 1.0, 5)
        + hall(level(br, -23), 4.0, 0.95, 0.36, 11)
        + hall(level(tp, -23.5), 4.2, 0.88, 0.42, 23)
        + hall(level(og, -26), 4.4, 0.85, 0.42, 17)
        + hall(level(dr, -20.5), 4.0, 1.0, 0.45, 13)
        + hall(level(bm, -27), 3.0, 1.0, 0.2, 21)
        + hall(level(cy, -31), 5.0, 0.9, 0.45, 15)
        + hall(level(bl, -38), 7.0, 0.3, 1.0, 9)
        + hall(level(air, -36), 3.0, 0.6, 0.6, 25)
    )
    # 큰 흐름(dB): 두 타격이 앞의 소리보다 분명히 크고, 일어선 뒤가 가장 크다. 오르는 자리는 숨을 멈춘 틈이라 티가 나지 않는다
    y *= 10 ** (np.interp(t, [0, CUT - 0.1, CUT - 0.04, CUT + 0.5, CUT + 1.5, RISE - 0.12, RISE - 0.05, HOME + 0.6, HOME + 3], [-4, -4, 3.5, 2, -3, -2, 4.5, 4.5, 2]) / 20)[:, None]
    m = int(17.5 * SR)  # 배경 음악이 이어받은 뒤 울림만 남기고 사라진다
    return y[:m] * np.interp(t[:m], [0, 0.02, HOME + 1.5, 17.4], [0, 1, 1, 0])[:, None]


if __name__ == "__main__":
    todo = {"entrance": (entrance, -15.5), "base": (base, -19.0), "power": (power, -18.0), "dark": (dark, -21.0)}
    for name in sys.argv[2:] or todo:
        f, db = todo[name]
        save(name, f(), db, name != "entrance")
