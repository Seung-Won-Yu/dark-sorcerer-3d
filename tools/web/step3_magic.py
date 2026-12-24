"""3단계 앞: 마법 동작 네 가지(마법진·부양·활공·순간이동)를 새로 만든다. 자세와 천은 character의 계산을 그대로 쓰고, 원본 파일은 건드리지 않는다.
blender -b lite.blend -P step3_magic.py -- 동작이름 출력.npz        blender … -- 전부 그림폴더 pose   (pose: 천 계산 없이 자세만 그림으로)"""
import bpy, sys, os, math, time, numpy as np

t0 = time.time()
sys.dont_write_bytecode = True
H = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [H, H + "/../character", H + "/../shared"]
import anim as AN, gait as G, capesim as CS, skirt as SK, acts as K_, step3_poise as PO
from kit import co, ss
from gait import TAU, sm

trk, ring, plant, step, add, idle = K_.trk, K_.ring, K_.plant, K_.step, K_.add, K_.idle
FL, FR = K_.FL, K_.FR_
LEN = {"마법진": 132, "부양": 120, "활공": 80, "순간이동": 84}
LOOP = {"부양", "활공"}


def keyed(b, t, T, idle_len=120.0):
    """숨쉬기 자세 위에 열쇠 값들을 얹는다"""
    o = idle(b, t / idle_len)
    g = {k: f(t) for k, f in T.items()}
    z = lambda k: g.get(k, 0.0)
    add(o, "hip", (z("hx"), z("hy"), z("hz")))
    add(o, "pel", (z("px"), z("py"), z("pz")))
    add(o, "spine", (z("cx") * 0.2, z("cy") * 0.35, 0))
    add(o, "chest", (z("cx"), z("cy"), z("cz")))
    add(o, "head", (z("nx"), z("ny"), z("nz")))
    add(o, "clav", (z("kL"), z("kR")))
    a = o["armL"]
    for k in ("sw", "ab", "fl", "tw"):
        a[k] += z(k)
    a["hand"] = (a["hand"][0], a["hand"][1] + z("ex"))
    o["fist"] = min(1.0, max(0.0, o["fist"] + z("fi")))
    _, P, W = o["staff"]
    o["staff"] = ("tip", P + np.array([z("rx"), z("ry"), max(0.0, z("rz"))]), W + np.array([z("gx"), z("gy")]))
    return o, z


# ── 마법진: 기운을 가슴 앞에 모았다가 지팡이로 바닥을 찍고, 왼손을 천천히 들어 올려 바닥의 힘을 끌어낸다
CAST = 36
RITE = dict(
    hx=trk((0, 0), (14, -0.012), (CAST, 0.014), (60, 0.006), (96, 0.004), (124, 0)),
    hy=trk((0, 0), (16, 0.020), (CAST + 1, -0.040), (62, -0.012), (96, -0.010), (126, 0)),
    hz=trk((0, 0), (16, -0.030), (28, -0.012), (CAST + 3, -0.092), (50, -0.080), (72, -0.004), (98, -0.004), (112, -0.016), (128, 0)),
    px=trk((0, 0), (16, 4), (CAST, 8), (52, 7), (72, -3), (98, -4), (126, 0)),
    pz=trk((0, 0), (16, -5), (CAST, 6), (70, 2), (124, 0)),
    cx=trk((0, 0), (16, 9), (28, 1), (CAST + 1, 18), (50, 15), (74, -10), (98, -12), (114, -2), (130, 0)),
    cy=trk((0, 0), (CAST, -3), (74, 3), (98, 3), (126, 0)),
    cz=trk((0, 0), (16, -9), (CAST, 9), (54, 7), (76, -4), (98, -5), (126, 0)),
    nx=trk((0, 0), (16, 15), (28, 8), (CAST + 2, 12), (52, 13), (70, 2), (80, -4), (98, -5), (128, 0)),
    nz=trk((0, 0), (CAST, 4), (76, -3), (126, 0)),
    kL=trk((0, 0), (16, 5), (CAST, 2), (76, 15), (98, 16), (126, 0)),
    kR=trk((0, 0), (28, 9), (CAST + 1, 0), (76, 3), (126, 0)),
    tw=trk((4, 0), (18, 30), (CAST, -10), (74, 78), (98, 82), (128, 0)),
    ex=trk((4, 0), (CAST, -42), (52, -36), (74, -34), (98, -30), (126, 0)),
    fi=trk((2, 0), (16, -0.10), (CAST, -0.70), (70, -0.62), (92, -0.50), (100, -0.36), (126, 0)),
    rz=trk((4, 0), (18, 0.17), (28, 0.20), (CAST - 4, 0.17)),
    ry=trk((4, 0), (28, -0.045), (CAST, -0.075), (98, -0.075), (124, 0)),
    gy=trk((4, 0), (28, -0.020), (CAST, -0.055), (98, -0.060), (124, 0)),
)
HX = trk((6, 0.16), (18, 0.10), (28, 0.24), (CAST, 0.44), (52, 0.50), (76, 0.63), (98, 0.64), (112, 0.52))
HY = trk((6, -0.42), (18, -0.50), (28, -0.52), (CAST, -0.50), (52, -0.44), (76, -0.33), (98, -0.31), (112, -0.34))
HZ = trk((6, 1.10), (18, 1.30), (28, 1.26), (CAST, 0.93), (50, 0.98), (76, 1.62), (98, 1.66), (112, 1.30))


def rite(b, t):
    o, z = keyed(b, t, RITE)
    r = lambda a, u=5.0, v=7.0: a * ring(t, CAST, u, v)
    tr = float(sm(60, 76, t) * (1 - sm(96, 106, t)))
    if CAST - 4 < t < CAST:
        o["staff"][1][2] = 0.17 * max(0.0, 1 - ((t - CAST + 4) / 4.0) ** 2)
    elif t >= CAST:
        o["staff"][1][2] = 0.0
    if 112 < t < 126:
        o["staff"][1][2] = 0.030 * math.sin(math.pi * (t - 112) / 14.0) ** 1.5
    o["hip"][2] += r(0.006)
    add(o, "chest", (r(2.0) + tr * 0.35 * math.sin(t * 2.1), 0, 0))
    add(o, "head", (r(1.6), 0, 0))
    q = tr * (0.004 * math.sin(t * 2.6) + 0.003 * math.sin(t * 4.1 + 1))      # 힘을 끌어올릴 때의 떨림
    w = float(sm(2, 16, t) * (1 - sm(102, 126, t))) * 0.98
    e = float(sm(CAST, 74, t))
    o["rest"] = (w, (HX(t), HY(t), HZ(t) + q), (0.80, 0.55 - 0.35 * e, -0.55 + 0.15 * e))
    return o


# ── 부양: 발끝을 늘어뜨린 채 떠서 숨 쉬듯 오르내린다. 빈손은 아래로 펴 땅을 누르듯 든다
UP = 0.34


def hover(b, t):
    p = t / LEN["부양"]
    c = lambda k, d=0.0: math.cos(TAU * k * (p - d))
    s = lambda k, d=0.0: math.sin(TAU * k * (p - d))
    lift = UP + 0.030 * s(1)
    o = idle(b, p)
    o["hip"] = np.array([-0.008 + 0.010 * s(1, 0.2), 0.010 * s(1, 0.35), lift - 0.004])
    o["pel"] = (4.0 + 1.0 * s(1, 0.1), -1.2 + 0.8 * s(1, 0.3), -5.0 + 1.5 * s(1, 0.15))
    o["spine"] = (0.0, 0.4, 0.0)
    o["chest"] = (-6.0 - 1.6 * c(1, 0.1), 0.8, -2.0 + 1.6 * s(1, 0.2))
    o["head"] = (5.0 + 1.2 * c(1, 0.15), 0.4 * s(1, 0.3), 1.0 + 1.6 * s(1, 0.3))
    o["knee"] = 0.10
    o["clav"] = (5.0 + 1.0 * s(1, 0.1), 4.0 + 1.0 * s(1, 0.1))

    def hang_(fx, y, th, yaw, dz):
        A = b.ankle(fx, y, th, yaw)
        A[2] += dz
        return A, th, yaw, 0.0

    o["feet"] = [
        hang_(0.100, -0.070 + 0.014 * s(1, 0.30), 44 + 3 * s(1, 0.25), 8.0, lift - 0.030),
        hang_(0.085, 0.110 + 0.020 * s(1, 0.36), 58 + 4 * s(1, 0.3), 14.0, lift + 0.020),
    ]
    a = o["armL"]
    a.update(sw=-3 + 2.5 * s(1, 0.2), ab=37 + 3 * s(1, 0.12), fl=20 + 3 * s(1, 0.25), tw=34.0, el=0.0, hand=(-6.0, -30 + 4 * s(1, 0.3)))
    o["fist"] = 0.16 + 0.05 * s(1, 0.4)
    T = K_.TIP + np.array([-0.085, -0.060 + 0.010 * s(1, 0.3), lift + 0.055])
    o["staff"] = ("tip", T, K_.GRIP + np.array([-0.030, 0.000 + 0.006 * s(1, 0.3)]))
    return o


# ── 활공: 몸을 앞으로 기울이고 다리를 뒤로 늘어뜨린 채 미끄러지듯 나아간다. 망토는 뒤로 길게 흐른다
def glide(b, t):
    p = t / LEN["활공"]
    s = lambda k, d=0.0: math.sin(TAU * k * (p - d))
    lift = UP + 0.020 + 0.022 * s(1)
    o = idle(b, p)
    o["hip"] = np.array([0.012 * s(1, 0.2), -0.050, lift - 0.030])
    o["pel"] = (22.0 + 1.5 * s(1, 0.1), 0.8 * s(1, 0.3), -7.0 + 2.0 * s(1, 0.15))
    o["spine"] = (3.0, 0.0, 0.0)
    o["chest"] = (19.0 + 1.4 * s(1, 0.2), 0.0, -6.0 + 1.8 * s(1, 0.2))
    o["head"] = (-1.0 + 1.0 * s(1, 0.25), 0.0, 0.0)
    o["knee"] = 0.06
    o["clav"] = (3.0, 5.0)

    def trail(fx, y, th, yaw, dz):
        A = b.ankle(fx, y, th, yaw)
        A[2] += dz
        return A, th, yaw, 0.0

    o["feet"] = [
        trail(0.095, 0.300 + 0.020 * s(1, 0.30), 66 + 3 * s(1, 0.25), 6.0, lift - 0.010),
        trail(0.080, 0.420 + 0.026 * s(1, 0.38), 76 + 3 * s(1, 0.3), 9.0, lift + 0.090),
    ]
    a = o["armL"]
    a.update(sw=-30 + 3 * s(1, 0.2), ab=30 + 3 * s(1, 0.12), fl=16 + 3 * s(1, 0.25), tw=20.0, el=0.0, hand=(-4.0, -20.0 + 4 * s(1, 0.3)))
    o["fist"] = 0.22
    o["staff"] = ("axis", G.un(np.array([0.02, -0.52, 0.85])), np.array([-0.455, -0.310, lift + 1.02 + 0.010 * s(1, 0.2)]))
    return o


# ── 순간이동: 망토를 끌어당겨 몸을 감싸며 웅크리고 사라졌다가, 다른 자리에서 팔을 떨쳐 펼치며 나타난다
GONE = 20
WARP = dict(
    hx=trk((0, 0), (GONE, -0.018), (30, -0.014), (46, 0.006), (74, 0)),
    hy=trk((0, 0), (7, -0.010), (GONE, 0.030), (29, 0.026), (42, -0.046), (74, 0)),
    hz=trk((0, 0), (7, 0.004), (GONE, -0.150), (28, -0.150), (42, -0.020), (52, -0.030), (76, 0)),
    px=trk((0, 0), (GONE, 12), (28, 12), (42, -2), (76, 0)),
    pz=trk((0, 0), (7, 6), (GONE, -14), (28, -13), (42, 6), (76, 0)),
    cx=trk((0, 0), (7, -5), (GONE, 27), (28, 26), (41, -10), (52, -6), (78, 0)),
    cz=trk((0, 0), (7, 13), (GONE, -26), (28, -24), (41, 16), (54, 9), (80, 0)),
    nx=trk((0, 0), (7, -3), (GONE, 26), (28, 25), (42, -3), (56, -4), (80, 0)),
    nz=trk((0, 0), (7, 8), (GONE, -10), (28, -8), (42, 4), (80, 0)),
    kL=trk((0, 0), (7, 8), (GONE, 10), (28, 9), (41, 9), (78, 0)),
    kR=trk((0, 0), (GONE, 8), (28, 8), (44, 2), (76, 0)),
    tw=trk((0, 0), (GONE, -20), (28, -20), (41, 36), (58, 30), (80, 0)),
    ex=trk((0, 0), (GONE, 8), (28, 8), (41, -24), (58, -12), (80, 0)),
    fi=trk((0, 0), (7, -0.40), (GONE - 4, 0.28), (28, 0.28), (38, -0.60), (56, -0.40), (80, 0)),
    gy=trk((0, 0), (GONE, -0.030), (28, -0.030), (44, 0.004), (76, 0)),
)
WX = trk((0, 0.40), (7, 0.58), (13, 0.36), (GONE, -0.02), (28, 0.00), (34, 0.34), (41, 0.70), (54, 0.62), (66, 0.46))
WY = trk((0, -0.20), (7, -0.24), (13, -0.60), (GONE, -0.56), (28, -0.56), (34, -0.68), (41, -0.36), (54, -0.32), (66, -0.26))
WZ = trk((0, 1.00), (7, 1.34), (13, 1.44), (GONE, 1.36), (28, 1.34), (34, 1.36), (41, 1.34), (54, 1.18), (66, 1.00))


def warp(b, t):
    o, z = keyed(b, t, WARP)
    o["knee"] = 0.16 + 0.10 * float(sm(8, GONE, t) * (1 - sm(28, 44, t)))
    o["rest"] = (0.98 * float(sm(0, 8, t) * (1 - sm(52, 74, t))), (WX(t), WY(t), WZ(t)), (0.85, 0.10, -0.35))
    return o


ACT = {"마법진": rite, "부양": hover, "활공": glide, "순간이동": warp, **PO.motions(keyed)}
LEN.update(PO.LEN)
JN = lambda b: (("Hips", b.J["Hips"][0]), ("Head", b.J["Head"][0]), ("Foot.L", b.AN), ("Foot.R", b.AN * G.MX), ("Hand.L", b.WR), ("Hand.R", b.WR * G.MX))


def clip(b, n):
    N, lp = LEN[n], n in LOOP
    t = np.arange(N, dtype=float)
    O = [ACT[n](b, x) for x in t]
    for o in O:
        o["st"] = G.staffpose(b, o["staff"])
    z = G.smoothmin(np.array([o["hip"][2] for o in O]), np.array([G.hipmax(b, o) for o in O]), True)
    D = [G.solve(b, o, h) for o, h in zip(O, z)]
    v, w = np.full(N, 0.32), np.zeros(N)
    if n == "마법진":      # 바닥에서 솟는 바람이 망토를 부풀린다
        k = np.array([float(sm(CAST, 62, x) * (1 - sm(92, 122, x))) for x in t])
        v, w = v + 1.15 * k, 0.55 * k
    if n == "부양":
        v, w = np.full(N, 0.95), np.full(N, 0.34)
    if n == "활공":
        v, w = np.full(N, 3.0), np.full(N, 0.40)
    if n == "순간이동":
        a, c = np.exp(-(((t - 14) / 5.0) ** 2)), np.exp(-(((t - 39) / 6.0) ** 2))
        v, w = v - 1.1 * a + 2.0 * c, 0.5 * a + 0.5 * c
    P = np.array([[d[n_][0] @ q + d[n_][1] for n_, q in JN(b)] for d in D])
    Q = np.concatenate([P[-1:], P, P[:1]]) if lp else P
    ac = np.linalg.norm(Q[2:] - 2 * Q[1:-1] + Q[:-2], axis=2)
    print("INS", n, "골반 높이", z.min().round(3), z.max().round(3), "손 벌어짐 mm", round(max(d["_gap"] for d in D) * 1000, 1), "팔꿈치", round(min(d["_ang"] for d in D)), round(max(d["_ang"] for d in D)),
          "최대 변화 cm(프레임)", [(q, round(float(ac[:, i].max()) * 100, 1), int(ac[:, i].argmax())) for i, (q, _) in enumerate(JN(b))], "발 높이", P[:, 2:4, 2].min().round(3), flush=True)
    return PO.dress(n, t, dict(D=D, ph=t / N, w=w, z=z - (UP if lp else 0.0), dist=np.zeros(N), v=v, O=O))


b = AN.body()
A = sys.argv[sys.argv.index("--") + 1 :]
r = bpy.data.objects["Armature"]
if len(A) > 2:      # 자세만: 여러 순간을 나란히 그린다
    from mathutils import Vector

    names = list(ACT) if A[0] == "전부" else A[0].split(",")
    sc = bpy.context.scene
    sc.timeline_markers.clear()
    web = {o for o in bpy.data.objects if o.name.startswith("화면용_")}
    for o in bpy.data.objects:
        if o.type in ("MESH", "CURVE", "LIGHT") and o not in web:
            o.hide_render = True
    cam = bpy.data.objects.new("미리", bpy.data.cameras.new("미리"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = "ORTHO"
    AT = [float(x) for x in A[3].split(",")] if len(A) > 3 else (0, -0.2, 1.15, 2.75)      # 볼 자리 x,y,z와 폭
    cam.data.ortho_scale = AT[3]
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "OBJECT"
    sc.display.shading.show_cavity = True
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 300, 400, 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.film_transparent = False
    for o in web:
        o.hide_render = o.hide_viewport = False
        o.hide_set(False)
        o.color = (0.10, 0.30, 0.12, 1) if any(k in o.name for k in ("망토", "치마", "자락", "튜닉")) else (0.62, 0.62, 0.64, 1)
    for n in names:
        c = clip(b, n)
        AN.write(r, n, c["D"], False, {"발끝.L": np.radians([o["feet"][0][3] for o in c["O"]]), "발끝.R": np.radians([o["feet"][1][3] for o in c["O"]]), "왼손쥐기": np.array([o["fist"] for o in c["O"]])}, None)
        a = bpy.data.actions[n]
        r.animation_data.action = a
        r.animation_data.action_slot = a.slots[0]
        F = [int(x) for x in A[4].split(",")] if len(A) > 4 else {"마법진": (8, 18, 28, 36, 46, 58, 76, 96, 114), "부양": (0, 30, 60, 90), "활공": (0, 20, 40, 60), "순간이동": (4, 8, 14, 20, 28, 34, 41, 52, 66), **PO.SHOTS}[n]
        for i, f in enumerate(F):
            sc.frame_set(f + 1)
            for k, (px, py) in enumerate(((0.0, -8.0), (6.4, -4.8), (-5.0, -6.0)) if len(A) > 3 else ((0.0, -8.0), (6.4, -4.8))):
                cam.location = (AT[0] + px, AT[1] + py, AT[2])
                cam.rotation_euler = (Vector(AT[:3]) - cam.location).to_track_quat("-Z", "Y").to_euler()
                sc.render.filepath = f"{A[1]}/{n}_{k}_{i}.png"
                bpy.ops.render.render(write_still=True)
    sys.exit()

# ── 천
n = A[0]
lp, N = n in LOOP, LEN[n]
c = clip(b, n)
D = c["D"]
mesh = lambda k: co(bpy.data.objects["화면용_" + k].data).astype(float)
P = mesh("후드와망토")
g = lambda *q: np.vstack([mesh(k) for k in q])
cage = CS.Cage(P)
PLAIN = CS.drape.Cloth


def soft(X, sg):
    """시간 방향으로 다듬는다. 되풀이하는 동작은 이음매까지 잇는다"""
    a, z = (X[-9:], X[:9]) if lp else (np.repeat(X[:1], 9, 0), np.repeat(X[-1:], 9, 0))
    return CS.bl(np.concatenate([a, X, z]), 0, sg)[9:-9]


bc = CS.Bodyc(cage, [mesh(k) for k in ("튜닉", "흉갑", "벨트", "타일치마", "자락", "어깨갑옷")])
if "hold" in c:
    CS.drape.Cloth = PO.gripping(c, cage)
X = soft(CS.simulate(cage, bc, c, lp), 1.6 if lp else 1.1)
CS.drape.Cloth = PLAIN
if lp:
    X = CS.hang(X, c["v"])
elif c.get("seat"):
    X = CS.hang(X, c["vh"])
else:
    k = ss(0.10, 0.30, -c["z"])[:, None, None, None]
    X = CS.hang(X, c["v"]) * (1 - k) + X * k
lg = CS.Legs(g("부츠", "정강이보호대"))
if c.get("seat"):      # 앉으면 천이 다리 밑에 깔린다. 다리에서 비키는 대신 좌판과 등받이 겉에 놓는다
    for x in X:
        q = x.reshape(-1, 3).copy()
        CS.throne(q, np.ones(len(q), bool))
        x[:] = q.reshape(x.shape)
else:
    X = soft(CS.clear(cage, X, D, lp, P, lg), 1.2)
    X = CS.clear(cage, X, D, lp, P, lg, 0.004)
if "hold" in c:      # 크게 휘둘린 자락 끝에 남는 뾰족한 자국을 편다
    k = (sm(12, 20, np.arange(N)) * (1 - sm(62, 84, np.arange(N))))[:, None, None, None]
    X = X * (1 - k) + CS.bl(CS.bl(X, 1, 0.9), 2, 0.9) * k
X = soft(X, 0.7)
print("INS 망토", X.shape, "아랫단 y", X[:, -1, :, 1].min().round(2), X[:, -1, :, 1].max().round(2), "아랫단 z", X[:, -1, :, 2].min().round(2), round(time.time() - t0, 1), flush=True)
tube = SK.Tube(g(*SK.PARTS))
Y = soft(SK.simulate(tube, c, lp), 1.2 if lp else 0.9)
Y = SK.clear(tube, Y, D, lp, mesh("자락"), SK.Thighs(g("정강이보호대", "가죽바지")), bool(c.get("seat")))
print("INS 치마", Y.shape, round(time.time() - t0, 1), flush=True)
if n in PO.CUT:      # 되풀이할 한 바퀴만 남긴다
    i_, N, _ = PO.CUT[n]
    X, Y = PO.close(n, X, Y)
    D = D[i_ : i_ + N]
    c = {**c, "D": D, "O": c["O"][i_ : i_ + N], "dist": c["dist"][:N], "ph": c["ph"][i_ : i_ + N], "v": c["v"][i_ : i_ + N], "w": c["w"][i_ : i_ + N]}
lay = lambda z: np.where(z < 0.055, 0.009 + 0.046 * np.exp(np.minimum(z - 0.055, 0) / 0.046), z)
out = {}
low = {q.name[2:]: q for q in bpy.data.collections["웹"].objects}
o = low["후드와망토"]
Q = co(o.data).astype(float)
id_ = np.where(Q[:, 2] < 1.545)[0]
q = Q[id_]
W = {k: w[id_] for k, w in CS.weights(o).items()}
bd = cage.bind(q)
if c.get("seat"):
    bd = cage.thin(bd, q[:, 2])
om = ss(1.545, 1.485, q[:, 2])[:, None]
E = np.zeros((N, len(Q), 3), np.float32)
for f, (d, x) in enumerate(zip(D, X)):
    rq, t = CS.blend(d, W)
    T = cage.deform(x, bd)
    T[:, 2] = lay(T[:, 2])
    E[f, id_] = (CS.qrot(rq * [1, -1, -1, -1], T - t) - q) * om
out["후드와망토"] = E
for m in SK.PARTS:
    Q, id_, gen = SK.offsets(low[m], tube, {n: c}, {n: Y}, (n,))
    E = np.zeros((N, len(Q), 3), np.float32)
    for f, d in enumerate(gen()):
        E[f, id_] = d
    out[m] = E
t = np.arange(N, dtype=float)
if n in PO.LEN:
    e = PO.ember(n, t)
elif lp:
    e = 1.25 + 0.14 * np.sin(t / N * 2 * TAU)
elif n == "마법진":
    e = np.array([1 + 0.4 * float(sm(6, 26, x)) + 1.9 * float(sm(CAST - 1, CAST + 1, x)) * math.exp(-max(x - CAST, 0) / 14.0) + 1.2 * float(sm(CAST, 70, x)) for x in t]) * (1 - 0.0) - np.array([1.6 * float(sm(98, 130, x)) for x in t])
else:
    e = 1 - 0.8 * np.exp(-(((t - 22) / 8.0) ** 2)) + 1.6 * np.exp(-(((t - 38) / 7.0) ** 2))
BNM = [q.name for q in r.data.bones]
np.savez(A[1], R=np.array([[d[k][0] for k in BNM] for d in D]), t=np.array([[d[k][1] for k in BNM] for d in D]), names=np.array(BNM), toe=np.radians([[o["feet"][i][3] for i in (0, 1)] for o in c["O"]]), fist=np.array([o["fist"] for o in c["O"]]),
         ember=np.maximum(e, 0.2), move=c["dist"], L=0.0, **{"천_" + k: v for k, v in out.items()})
print("INS 저장", n, {k: round(float(np.abs(v).max()), 3) for k, v in out.items()}, round(time.time() - t0, 1))
