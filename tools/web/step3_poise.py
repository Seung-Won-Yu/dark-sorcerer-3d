"""3단계 앞: 몸짓 세 가지(턱괴기·망토젖히기·불끄기). 자세와 바람만 여기 적고, 그림·천 계산·저장은 step3_magic.py가 맡는다.
blender -b lite.blend -P step3_magic.py -- 턱괴기 출력.npz        blender … -- 턱괴기,불끄기 그림폴더 pose"""
import math

import numpy as np

import acts as K_
import capesim as CS
import drape
import gait as G
from gait import TAU, sm

trk, ring, add = K_.trk, K_.ring, K_.add
LEN = {"턱괴기": 236, "망토젖히기": 112, "불끄기": 108}
LOOP = {"턱괴기"}
CUT = {"턱괴기": (112, 107, 17)}      # 천이 가라앉은 뒤의 한 바퀴만 쓴다: 시작, 길이, 앞뒤를 섞는 폭
SHOTS = {"턱괴기": (40, 64, 78, 120, 160), "망토젖히기": (6, 14, 20, 26, 32, 38, 50, 66, 88), "불끄기": (10, 20, 34, 41, 47, 60, 76, 92)}
un = G.un

# ── 턱 괴기: 왼 팔꿈치를 팔걸이에 얹고 주먹에 턱을 기댄 채 내려다본다. 각도는 팔꿈치와 턱이 함께 닿도록 푼 값이다
LEAN = dict(hip=(0.058, 0.0, 0.0), pel=(0.961, 10.107, -0.061), chest=(8.604, 24.324, 0.488), head=(6.708, 10.416, 0.962), clav=(4.233, 0.0))
JAW, OUT, NEAR = np.array([0.035, -0.285, 1.722]), un(np.array([0.55, -0.25, -0.80])), 0.053      # 턱의 닿는 자리와 그 바깥 방향(쉬는 자세의 머리 좌표)
ELBOW = np.array([0.29, -0.553, -0.781])
FIST = 0.075      # 손목에서 주먹 가운데까지


def chin(b, t):
    o = K_.seat(b, t if t < 100 else 100 + (t - 100) % 107)
    w = float(sm(52, 88, t))
    if w <= 0:
        return o
    s = lambda k, d=0.0: math.sin(TAU * k * (t / 107.0 - d))
    for k, v in LEAN.items():
        add(o, k, tuple(x * w for x in v))
    add(o, "head", (w * (0.5 * s(1, 0.2)), w * 0.3 * s(1, 0.4), w * (1.1 * s(1, 0.1) - 3.2 * s(1, 0.33))))      # 턱을 괸 머리는 거의 돌지 않는다
    k, tip, grip = o["staff"]
    o["staff"] = (k, tip, grip + np.array([0.075, 0.0]) * w)      # 몸이 왼쪽으로 기운 만큼 지팡이도 따라 기울어 손에서 떨어지지 않는다
    o["fist"] = o["fist"] * (1 - w) + w
    a = o["armL"]
    a["tw"] += w * TWIST[0]
    a["hand"] = (a["hand"][0] * (1 - w) + w * TWIST[1], a["hand"][1] * (1 - w) + w * TWIST[2])
    q = dict(o, rest=(0,), st=G.staffpose(b, o["staff"]))
    d = G.solve(b, q, min(o["hip"][2], G.hipmax(b, o)))
    at = lambda n, p: d[n][0] @ p + d[n][1]
    S, T = at("Shoulder.L", b.SH), at("Head", JAW) + d["Head"][0] @ OUT * NEAR
    E, T = G.ik(S, T, b.a1, b.a2 + FIST, ELBOW)
    W = E + un(T - E) * b.a2
    r0, p0, e0 = o["rest"]
    o["rest"] = (max(r0, w), np.asarray(p0) * (1 - w) + W * w + np.array([0.03, -0.05, 0.02]) * math.sin(math.pi * w), np.asarray(e0) * (1 - w) + ELBOW * w)
    return o


TWIST = (0.0, 0.0, 0.0)

# ── 망토 젖히기: 허리 옆의 망토 자락을 쥐어 앞으로 당겼다가, 팔을 크게 돌려 등 뒤로 떨친다
GRAB, FREE = 13, 35
TOSS = dict(
    hx=trk((0, 0), (14, -0.008), (30, 0.018), (52, 0.012), (96, 0)),
    hy=trk((0, 0), (18, -0.014), (36, 0.016), (60, 0.006), (98, 0)),
    hz=trk((0, 0), (17, -0.026), (34, 0.002), (44, -0.012), (90, 0)),
    px=trk((0, 0), (17, 3), (36, -2), (90, 0)),
    pz=trk((0, 0), (17, -7), (35, 9), (56, 6), (100, 0)),
    cx=trk((0, 0), (17, 7), (36, -7), (56, -4), (100, 0)),
    cy=trk((0, 0), (14, 3), (34, -3), (96, 0)),
    cz=trk((0, 0), (10, 6), (19, -13), (35, 19), (54, 13), (102, 0)),
    nx=trk((0, 0), (12, 7), (22, 3), (38, -6), (60, -4), (104, 0)),
    nz=trk((0, 0), (11, 15), (22, -4), (32, 12), (46, -8), (70, -4), (104, 0)),
    kL=trk((0, 0), (19, 5), (34, 13), (52, 9), (96, 0)),
    kR=trk((0, 0), (34, -2), (90, 0)),
    tw=trk((0, 0), (12, 10), (20, 16), (33, 46), (52, 34), (94, 0)),
    ex=trk((0, 0), (12, -8), (28, 6), (36, -30), (50, -16), (92, 0)),
    fi=trk((3, 0), (9, -0.50), (GRAB + 1, 0.30), (FREE - 1, 0.30), (FREE + 5, -0.62), (54, -0.44), (90, 0)),
)
TX = trk((0, 0.355), (GRAB, 0.385), (19, 0.330), (26, 0.480), (32, 0.690), (37, 0.725), (50, 0.690), (66, 0.560), (86, 0.420))
TY = trk((0, -0.255), (GRAB, -0.125), (19, -0.400), (26, -0.560), (32, -0.400), (37, -0.130), (50, -0.075), (66, -0.150), (86, -0.230))
TZ = trk((0, 1.030), (GRAB, 1.070), (19, 1.110), (26, 1.300), (32, 1.480), (37, 1.500), (50, 1.380), (66, 1.180), (86, 1.040))


def toss(keyed):
    def f(b, t):
        o, _ = keyed(b, t, TOSS)
        w = 0.98 * float(sm(0, 9, t) * (1 - sm(70, 98, t)))
        e = float(sm(20, 34, t) * (1 - sm(50, 84, t)))
        o["rest"] = (w, (TX(t), TY(t), TZ(t)), (0.60 + 0.30 * e, 0.75 - 0.75 * e, -0.45))
        return o

    return f


# ── 불 끄기: 펼친 손을 천천히 들어 올렸다가 움켜쥔다. 쥐는 순간 성의 불이 꺼진다
SHUT = 45
SNUFF = dict(
    hx=trk((0, 0), (28, 0.010), (SHUT, 0.006), (74, 0.004), (102, 0)),
    hy=trk((0, 0), (30, -0.012), (SHUT + 2, 0.010), (72, 0.004), (102, 0)),
    hz=trk((0, 0), (12, -0.010), (34, 0.004), (SHUT + 4, -0.022), (66, -0.010), (100, 0)),
    pz=trk((0, 0), (32, 5), (SHUT + 2, 2), (72, 1), (102, 0)),
    cx=trk((0, 0), (12, 3), (34, -8), (SHUT + 2, 4), (66, 2), (102, 0)),
    cz=trk((0, 0), (34, 7), (SHUT + 3, 0), (68, 0), (102, 0)),
    nx=trk((0, 0), (14, 4), (36, -6), (SHUT + 3, 7), (68, 4), (84, -2), (104, 0)),
    nz=trk((0, 0), (30, 9), (SHUT + 6, 5), (74, -3), (104, 0)),
    kL=trk((0, 0), (34, 12), (SHUT + 2, 5), (70, 3), (100, 0)),
    tw=trk((2, 0), (26, 84), (SHUT - 3, 92), (SHUT + 3, 60), (68, 50), (100, 0)),
    ex=trk((2, 0), (28, -34), (SHUT - 4, -28), (SHUT + 2, 10), (68, 6), (98, 0)),
    fi=trk((2, 0), (20, -0.62), (SHUT - 6, -0.66), (SHUT, 0.30), (72, 0.30), (98, 0)),
)
SX = trk((0, 0.36), (16, 0.44), (32, 0.55), (SHUT - 4, 0.56), (SHUT + 2, 0.50), (66, 0.49), (84, 0.43))
SY = trk((0, -0.26), (16, -0.48), (32, -0.50), (SHUT - 4, -0.50), (SHUT + 2, -0.46), (66, -0.45), (84, -0.36))
SZ = trk((0, 1.03), (16, 1.20), (32, 1.52), (SHUT - 4, 1.55), (SHUT + 2, 1.42), (66, 1.40), (84, 1.15))


def snuff(keyed):
    def f(b, t):
        o, _ = keyed(b, t, SNUFF)
        r = lambda a: a * ring(t, SHUT, 4.0, 6.0)
        q = float(sm(SHUT, SHUT + 4, t) * (1 - sm(60, 72, t)))      # 움켜쥔 주먹의 떨림
        add(o, "chest", (r(1.4), 0, 0))
        o["rest"] = (0.98 * float(sm(2, 16, t) * (1 - sm(74, 100, t))), (SX(t), SY(t), SZ(t) + q * 0.003 * math.sin(t * 2.7)), (0.85, 0.35, -0.60))
        return o

    return f


def motions(keyed):
    return {"턱괴기": chin, "망토젖히기": toss(keyed), "불끄기": snuff(keyed)}


def dress(n, t, c):
    """동작마다의 바람과, 앉은 자세에서 쓰는 천 계산 조건"""
    if n == "턱괴기":
        c.update(ph=t / 107.0, vh=0.32 + 0.60 * sm(8, 26, t), seat=True)
    if n == "망토젖히기":
        a = np.exp(-(((t - 41) / 8.0) ** 2))
        c.update(v=c["v"] + 2.3 * a, w=0.55 * a, hold=hold(c["D"], t))
    if n == "불끄기":
        k = np.exp(-np.maximum(t - SHUT, 0) / 9.0) * (t >= SHUT)
        c.update(v=c["v"] + 1.5 * k, w=0.40 * k)
    return c


# ── 망토 자락을 손에 붙이기
PALM = np.array([0.352, -0.222, 0.940])      # 쉬는 자세에서 주먹 가운데
ROW, COL = 11.5, CS.NU - 1.0


def hold(D, t):
    """프레임마다 (쥔 자리, 쥔 세기)"""
    p = np.array([d["Hand.L"][0] @ PALM + d["Hand.L"][1] for d in D])
    return p, np.asarray(sm(GRAB - 1, GRAB + 3, t) * (1 - sm(FREE - 1, FREE + 1, t)))


def gripping(c, cage, sub=12, lead=30):
    """capesim이 쓰는 천을, 손이 쥔 동안 가장자리가 손을 따라가는 천으로 바꾼 것"""
    P, K = c["hold"]
    i, j = np.mgrid[0 : CS.NV, 0 : CS.NU].astype(float)
    m = np.exp(-(((i - ROW) / 1.7) ** 2 + ((j - COL) / 1.5) ** 2) / 2.0)
    m[m < 0.06] = 0
    g0 = cage.X[int(ROW), int(COL)]
    off = (cage.X - g0) * 0.55      # 쥔 천은 주름지며 모인다

    class Held(drape.Cloth):
        k = 0

        def step(s, h, coll=None, **q):
            x = max(0.0, s.k / sub - lead)
            s.k += 1
            a = min(int(x), len(P) - 1)
            e = min(a + 1, len(P) - 1)
            f = x - int(x)
            g = K[a] * (1 - f) + K[e] * f
            if g < 1e-3:
                return super().step(h, coll, **q)
            T, w = P[a] * (1 - f) + P[e] * f + off, (m * g)[..., None]

            def both(X, W):
                hit = coll(X, W) if coll else np.zeros(X.shape[:2], bool)
                X += (T - X) * w
                return hit

            return super().step(h, both, **q)

    return Held


def close(n, *L):
    """긴 계산에서 한 바퀴를 잘라 내고 이음매를 섞는다"""
    a, N, e = CUT[n]
    out = []
    for X in L:
        X = np.asarray(X)
        Y = X[a : a + N].copy()
        s = (np.arange(e) + 0.5) / e
        s = (s * s * (3 - 2 * s)).reshape(-1, *[1] * (X.ndim - 1))
        Y[:e] = X[a + N : a + N + e] * (1 - s) + Y[:e] * s
        out.append(Y)
    return out


def ember(n, t):
    if n == "턱괴기":
        return 1.05 + 0.10 * np.sin(t / 107.0 * 2 * TAU)
    if n == "망토젖히기":
        return 1 + 1.1 * np.exp(-(((t - 38) / 9.0) ** 2))
    return 1 + 0.35 * np.asarray(sm(10, 34, t)) * (1 - np.asarray(sm(90, 107, t))) + 1.9 * np.exp(-np.maximum(t - SHUT, 0) / 11.0) * (t >= SHUT)
