"""석상 만들기 2/2: step6_foe.mjs가 꺼낸 모양을 줄이고, 조각으로 나누고, 그늘과 구운 빛을 점마다 적어 임시폴더/foe.bin으로 묶는다.

ffmpeg -i assets/tex/throne_lit.avif 임시폴더/lit.png
Blender -b --factory-startup -P tools/web/step6_foe.py -- 임시폴더 임시폴더/foe.bin
node tools/web/pack_room.mjs 임시폴더 assets
python3 tools/web/manifest.py
"""
import gzip
import json
import math
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

src, out = sys.argv[sys.argv.index("--") + 1 :][:2]
FACES = 36000
CHUNKS = 36
SCALE = 1.92  # 석상은 인물의 1.92배
rd = lambda n, *s: np.fromfile(f"{src}/{n}.f32", np.float32).reshape(*s)
I = json.load(open(src + "/info.json"))
nb = len(I["bones"])
P, F, L = rd("pos", -1, 3), rd("index", -1, 3).astype(int), rd("label", -1).astype(int)
J, W = rd("skin", -1, 4).astype(int), rd("weight", -1, 4)
M = rd("posed", nb, 4, 4).transpose(0, 2, 1)  # 쉬는 자세 -> 서 있는 자세
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
bone = {n: i for i, n in enumerate(I["bones"])}
full = np.zeros((len(P), nb), np.float32)
np.add.at(full, (np.repeat(np.arange(len(P)), 4), J.ravel()), W.ravel())
# 돌옷은 펄럭이지 않는다. 걸을 때 다리가 뚫고 나오지 않게 허벅지를 조금 따라가게만 한다
for name, top, k in (("치마", 1.02, 0.7), ("자락", 1.02, 0.7), ("망토", 0.95, 0.22)):
    m = L == I["names"].index(name)
    a = ss(top, top - 0.42, P[m, 1]) * k
    left = ss(-0.13, 0.13, P[m, 0])
    full[m] *= (1 - a)[:, None]
    full[m, bone["ThighL"]] += a * left
    full[m, bone["ThighR"]] += a * (1 - left)
full /= full.sum(1, keepdims=True)


def mesh(p, f):
    me = bpy.data.meshes.new("m")
    me.from_pydata(p.tolist(), [], f.tolist())
    o = bpy.data.objects.new("m", me)
    bpy.context.collection.objects.link(o)
    return o


# 그림을 펴느라 갈라 둔 점을 붙이고 면을 줄인다. 부품마다 따로 줄여야 얇은 천과 지팡이가 뭉개지지 않는다
KEEP = {"쇠A": 1.0, "쇠B": 0.95, "부츠": 1.15, "장갑": 1.15, "천C": 0.8, "치마": 0.9, "자락": 0.9, "망토": 1.1}
total = sum(KEEP[n] * math.sqrt((L[F[:, 0]] == i).sum()) for i, n in enumerate(I["names"]))
vs, fs, ws, at = [], [], [], 0
for i, n in enumerate(I["names"]):
    f = F[L[F[:, 0]] == i]
    u, inv = np.unique(f, return_inverse=True)
    f = inv.reshape(-1, 3)
    _, first, inv = np.unique(np.round(P[u] * 20000).astype(int), axis=0, return_index=True, return_inverse=True)
    f = inv.ravel()[f]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    p, w = P[u][first], full[u][first]
    o = mesh(p, f)
    for b in range(nb):
        k = np.nonzero(w[:, b] > 1e-3)[0]
        if len(k):
            g = o.vertex_groups.new(name=str(b))
            for v in k:
                g.add([int(v)], float(w[v, b]), "REPLACE")
    want = FACES * KEEP[n] * math.sqrt((L[F[:, 0]] == i).sum()) / total
    d = o.modifiers.new("d", "DECIMATE")
    d.ratio = min(1, want / len(f))
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = e.to_mesh()
    me.calc_loop_triangles()
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", v)
    t = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", t)
    g = np.zeros((len(me.vertices), nb), np.float32)
    for q in me.vertices:
        for x in q.groups:
            g[q.index, int(o.vertex_groups[x.group].name)] = x.weight
    vs.append(v.reshape(-1, 3))
    fs.append(t.reshape(-1, 3) + at)
    ws.append(g)
    at += len(v) // 3
    print(n, len(f), "->", len(t) // 3)
V, T, G = np.concatenate(vs), np.concatenate(fs), np.concatenate(ws)
G /= np.maximum(G.sum(1, keepdims=True), 1e-6)
order = np.argsort(-G, 1)[:, :4]
w4 = np.take_along_axis(G, order, 1)
w4 /= w4.sum(1, keepdims=True)
# 서 있는 자세
h = np.concatenate([V, np.ones((len(V), 1), np.float32)], 1)
S = np.einsum("vk,vkij,vj->vi", w4, M[order], h)[:, :3]


def normals(p, f):
    n = np.zeros_like(p)
    c = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    for k in range(3):
        np.add.at(n, f[:, k], c)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


N, NS = normals(V, T), normals(S, T)
# 그늘: 서 있는 자세에서 점마다 64쪽을 내다본다
tree = BVHTree.FromPolygons(S.tolist(), T.tolist())
g = (1 + 5**0.5) / 2
i = np.arange(64)
z = 1 - (i + 0.5) / 64
ball = np.stack([np.cos(2 * np.pi * i / g) * np.sqrt(1 - z * z), np.sin(2 * np.pi * i / g) * np.sqrt(1 - z * z), z], 1)
ball = ball[np.argsort(-z)]
ao = np.empty(len(S), np.float32)
for v in range(len(S)):
    n = NS[v]
    if not n.any():  # 넓이가 없는 면에만 쓰인 점
        ao[v] = 1
        continue
    a = np.array([0, 1, 0]) if abs(n[1]) < 0.9 else np.array([1, 0, 0])
    x = np.cross(a, n)
    x /= np.linalg.norm(x)
    y = np.cross(n, x)
    o = Vector((S[v] + n * 0.006).tolist())
    s = 0.0
    for q in ball[::2]:
        r = tree.ray_cast(o, Vector((x * q[0] + y * q[1] + n * q[2]).tolist()), 0.6)
        s += 1.0 if r[0] is None else min(1.0, (r[3] / 0.6) ** 0.6)
    ao[v] = s / 32
# 구운 빛: 지금까지 서 있던 석상에서 가장 가까운 자리의 색
tp, tu, ti = rd("tp", -1, 3), rd("tu", -1, 2), rd("ti", -1, 3).astype(int)
img = bpy.data.images.load(src + "/lit.png")
img.colorspace_settings.name = "Non-Color"
w_, h_ = img.size
px = np.empty(w_ * h_ * 4, np.float32)
img.pixels.foreach_get(px)
px = px.reshape(h_, w_, 4)[::-1, :, :3]  # glTF의 v는 위에서 아래로
light = []
# 이웃한 점끼리 빛을 나눈다. 갈라진 점과 겹쳐 놓인 부품도 가까우면 이웃으로 친다
near = KDTree(len(S))
for v, p in enumerate(S):
    near.insert(Vector(p.tolist()), v)
near.balance()
mates = np.array([[j for _, j, _ in near.find_n(Vector(p.tolist()), 10)] for p in S])
same = np.clip((NS[mates] * NS[:, None]).sum(2), 0, 1) + 0.05
same /= same.sum(1, keepdims=True)
for s in (-1, 1):
    c = tp[ti].mean(1)
    m = (np.abs(c[:, 0] - s * 4.15) < 1.45) & (c[:, 1] > 1.21) & (np.abs(c[:, 2] + 7.75) < 1.35)
    f = ti[m]
    old = BVHTree.FromPolygons(tp.tolist(), f.tolist())
    a = -s * math.radians(20)  # 홀 가운데 쪽으로 튼 각
    q = S * SCALE * np.array([-s, 1, 1])
    q = np.stack([q[:, 0] * math.cos(a) + q[:, 2] * math.sin(a), q[:, 1] + 1.2, -q[:, 0] * math.sin(a) + q[:, 2] * math.cos(a)], 1) + np.array([s * 4.15, 0, -7.75])
    e = np.empty(len(q))
    col = np.empty((len(q), 3), np.float32)
    trust = np.empty(len(q))
    face = NS * np.array([-s, 1, 1])
    face = np.stack([face[:, 0] * math.cos(a) + face[:, 2] * math.sin(a), face[:, 1], -face[:, 0] * math.sin(a) + face[:, 2] * math.cos(a)], 1)
    for v, p in enumerate(q):
        hit, side, k, d = old.find_nearest(Vector(p.tolist()))
        trust[v] = math.exp(-((d / 0.03) ** 2)) * max(float(np.dot(face[v], side)) - 0.2, 0) + 0.004  # 멀거나 다른 쪽을 보는 면에서 가져온 색은 믿지 않는다
        A, B, C = (tp[j] for j in f[k])
        T_ = np.stack([B - A, C - A], 1)
        uv = np.linalg.lstsq(T_, np.array(hit) - A, rcond=None)[0]
        t = tu[f[k][0]] * (1 - uv.sum()) + tu[f[k][1]] * uv[0] + tu[f[k][2]] * uv[1]
        x, y = np.clip(t % 1.0, 0, 1) * (w_ - 1, h_ - 1)
        col[v] = px[int(y), int(x)]
        e[v] = d
    print("석상", s, "옛 면", len(f), "가운데 거리(m)", round(float(np.median(e)), 4), "95%", round(float(np.quantile(e, 0.95)), 3))
    mixed = col.copy()
    for _ in range(60):
        mixed = (col * trust[:, None] + 0.12 * (mixed[mates] * same[..., None]).sum(1)) / (trust[:, None] + 0.12)
    # 새로 생긴 주름과 틈은 그늘로 눌러 준다(밝기는 3.5제곱으로 풀린다)
    light.append(np.clip(mixed * (0.80 + 0.22 * ao[:, None]), 0, 1).astype(np.float32))
# 무너질 때의 조각: 서로 가장 먼 점들을 씨로 삼아 가까운 씨끼리 묶는다
c = V[T].mean(1)
seed = [int(np.argmax(c[:, 1]))]
d = np.linalg.norm(c - c[seed[0]], axis=1)
while len(seed) < CHUNKS:
    seed.append(int(np.argmax(d)))
    d = np.minimum(d, np.linalg.norm(c - c[seed[-1]], axis=1))
seeds = c[seed]
for _ in range(6):  # 크기를 고르게
    k = np.argmin(((c[:, None] - seeds[None]) ** 2).sum(2), 1)
    seeds = np.stack([c[k == i].mean(0) if (k == i).any() else seeds[i] for i in range(CHUNKS)])
k = np.argmin(((c[:, None] - seeds[None]) ** 2).sum(2), 1)
pair = T.ravel().astype(np.int64) * CHUNKS + np.repeat(k, 3)
u, inv = np.unique(pair, return_inverse=True)
vid, piece = u // CHUNKS, u % CHUNKS
T = inv.reshape(-1, 3)
# 처음 쓰이는 차례로 번호를 다시 매긴다
flat = T.ravel()
_, first = np.unique(flat, return_index=True)
rank = np.empty(len(vid), int)
rank[flat[np.sort(first)]] = np.arange(len(vid))
T = rank[T]
inv = np.argsort(rank)
vid, piece = vid[inv], piece[inv]
# 금: 점마다 제 조각의 경계 평면까지 거리. 면 안에서 곧게 이어지므로 화면에서 가는 금을 그릴 수 있다
dv = np.linalg.norm(V[vid][:, None] - seeds[None], axis=2)
gap = np.linalg.norm(seeds[piece][:, None] - seeds[None], axis=2)
gap[np.arange(len(vid)), piece] = np.inf
own = dv[np.arange(len(vid)), piece][:, None]
edge = np.where(np.isinf(gap), np.inf, (dv**2 - own**2) / (2 * np.maximum(gap, 1e-6))).min(1)
# 맞으면 먼저 떨어져 나가도 되는 조각: 옷자락과 망토
cloth = np.isin(np.concatenate([np.full(len(v), i) for i, v in enumerate(vs)]), [I["names"].index(n) for n in ("망토", "치마", "자락")])
soft = np.array([cloth[vid[piece == i]].mean() for i in range(CHUNKS)])
size = np.array([np.linalg.norm(V[vid[piece == i]] - seeds[i], axis=1).mean() for i in range(CHUNKS)])
# 바닥에 넘어지면 누울 방향: 조각마다 가장 얇은 쪽과 그 두께의 절반
flat, thin = [], []
for i in range(CHUNKS):
    x = V[vid[piece == i]] - seeds[i]
    n = np.linalg.eigh(x.T @ x)[1][:, 0]
    flat.append(np.round(n, 3).tolist())
    thin.append(round(float(np.quantile(np.abs(x @ n), 0.8)), 3))
loose = [int(i) for i in np.argsort(-soft) if soft[i] > 0.9]
lo = V.min(0)
step = 0.0002
planes = lambda a, n: b"".join(((a >> (8 * p)) & 255).astype(np.uint8).tobytes() for p in range(n))
z = lambda a: np.where(a < 0, -2 * a - 1, 2 * a)
q = np.round((V[vid] - lo) / step).astype(int)
main = np.stack([np.bincount(order[vid[piece == i]].ravel(), w4[vid[piece == i]].ravel(), nb) for i in range(CHUNKS)]).argmax(1)
top = -1
hw = np.empty(T.size, int)
for i, v in enumerate(T.ravel()):
    hw[i] = top + 1 - v
    top = max(top, v)
b = [
    planes(z(np.diff(q, axis=0, prepend=0)).T.ravel(), 2),
    planes(hw, 2),
    np.round(N[vid] * 127).astype(np.int8).T.tobytes(),
    order[vid].astype(np.uint8).T.tobytes(),
    np.round(w4[vid] * 255).astype(np.uint8).T.tobytes(),
    np.round(ao[vid] * 255).astype(np.uint8).tobytes(),
    piece.astype(np.uint8).tobytes(),
    np.round(np.clip(edge / 0.1 + 0.2, 0, 1) * 255).astype(np.uint8).tobytes(),
    *[np.round(l[vid] * 255).astype(np.uint8).T.tobytes() for l in light],
]
head = json.dumps({"points": len(vid), "faces": len(T), "min": lo.tolist(), "step": step, "seeds": np.round(seeds, 4).tolist(), "bones": main.tolist(), "size": np.round(size, 3).tolist(), "loose": loose, "flat": flat, "thin": thin}).encode()
head += b" " * (-len(head) % 4)
blob = gzip.compress(np.uint32(len(head)).tobytes() + head + b"".join(b), 9, mtime=0)
open(out, "wb").write(blob)
print("먼저 떨어질 조각", loose)
print("점", len(vid), "면", len(T), "조각", CHUNKS, "크기", len(blob))
