"""Blender에서 내보낸 character.glb와 clips.json을 줄여 묶음 하나로 만든다. 이어서 split_hero.mjs가 웹이 받는 두 파일로 나눈다.

uvx --with numpy python tools/web/pack_hero.py 내보낸폴더 임시폴더/hero.bin
uvx --with numpy python tools/web/pack_hero.py 내보낸폴더 임시폴더/hero_s.bin 가볍게     휴대폰용: 면과 천 모양을 줄인다
node tools/web/split_hero.mjs 임시폴더/hero.bin assets/hero
node tools/web/split_hero.mjs 임시폴더/hero_s.bin assets/hero_s

줄이는 방법
- 점마다 적힌 값은 먼저 풀린 이웃 점들의 평균과 다른 만큼만 적는다.
- 천이 흔들리는 모양은 실제로 쓰이는 세기를 보고 오차가 0.25 mm를 넘지 않는 선에서 성글게 적는다.
- 천의 빛 방향은 적지 않는다. 화면에서 매번 새로 계산한다.
- 동작은 앞 두 장면으로 어림한 값과 다른 만큼만 적는다.
푸는 쪽은 split_hero.mjs의 앞부분이다.
"""
import gzip
import json
import os
import struct
import subprocess
import sys
import tempfile

import numpy as np

TYPES = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
SIZE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
src, out = sys.argv[1], sys.argv[2]
LIGHT = len(sys.argv) > 3
CLOTH_TOL = 0.8e-3 if LIGHT else 0.25e-3  # 천 모양 하나가 가장 세게 쓰일 때의 허용 오차(m)
POS_STEP = 0.16e-3 if LIGHT else 0.08e-3
KEEP = {"쇠A": 0.45, "쇠B": 0.42, "부츠": 0.5, "장갑": 0.5, "천C": 0.6, "치마": 0.5, "자락": 0.55, "망토": 0.5}  # 가볍게 할 때 남길 면
MODES = {"망토": 100, "치마": 34, "자락": 34}  # 가볍게 할 때 남길 천 모양. 앞의 것일수록 크게 움직인다
raw = open(src + "/character.glb", "rb").read()
jn = struct.unpack("<I", raw[12:16])[0]
G = json.loads(raw[20 : 20 + jn])
BIN = 28 + jn


def acc(i):
    a = G["accessors"][i]
    v = G["bufferViews"][a["bufferView"]]
    t = np.dtype(TYPES[a["componentType"]])
    k = SIZE[a["type"]]
    s = v.get("byteStride", t.itemsize * k)
    b = np.frombuffer(raw, np.uint8, a["count"] * s, BIN + v.get("byteOffset", 0)).reshape(a["count"], s)
    return np.frombuffer(b[:, : t.itemsize * k].tobytes(), t).reshape(-1, k)


blobs, log = [], {}


def stream(name, a, signed=True):
    """정수들을 부호를 접어 넣고 바이트 자리끼리 모아 적는다"""
    a = np.asarray(a, np.int64).ravel()
    if signed:
        a = np.where(a < 0, -2 * a - 1, 2 * a)
    planes = 1 if a.max(initial=0) < 256 else 2 if a.max() < 65536 else 3
    b = b"".join(((a >> (8 * p)) & 255).astype(np.uint8).tobytes() for p in range(planes))
    log[name] = log.get(name, 0) + len(gzip.compress(b, 9))
    blobs.append(b)
    return [len(a), planes]


def parents(tri, n):
    """점마다 자기보다 먼저 나온 이웃 가운데 번호가 큰 것 넷"""
    nb = [set() for _ in range(n)]
    for a, b, c in tri.tolist():
        nb[a].update((b, c))
        nb[b].update((a, c))
        nb[c].update((a, b))
    return [sorted(q for q in s if q < i)[-4:] for i, s in enumerate(nb)]


def predict(Q, par):
    """Q: 점×값(정수). 먼저 나온 이웃의 평균, 이웃이 없으면 바로 앞 점과의 차이"""
    R = np.empty_like(Q)
    for i, p in enumerate(par):
        if not p:
            p = [i - 1] if i else []
        R[i] = Q[i] - ((Q[p].sum(0) + len(p) // 2) // len(p) if p else 0)
    return R


def octa(v, m):
    v = v / np.maximum(np.abs(v).sum(1, keepdims=True), 1e-9)
    s = np.where(v[:, :2] < 0, -1.0, 1.0)
    xy = np.where(v[:, 2:] < 0, (1 - np.abs(v[:, 1::-1])) * s, v[:, :2])
    return np.round(xy * m).astype(np.int64)


def lighten(name, X, N, I, group):
    """X: 자세마다의 점 자리, N: 빛 방향. 남은 면의 번호와 그 점들을 돌려준다"""
    y, z = X[0][:, 1], X[0][:, 2]
    care = np.where((y > 1.6) & (z > 0.05), 6.0, 1.0)  # 얼굴은 가까이에서 본다
    info = json.dumps({"points": len(X[0]), "faces": len(I) // 3, "poses": len(X), "keep": KEEP[name], "shade": 0.002 if name in MODES else 0.005}).encode()
    with tempfile.TemporaryDirectory() as d:
        a, b = os.path.join(d, "a"), os.path.join(d, "b")
        with open(a, "wb") as f:
            f.write(struct.pack("<I", len(info)) + info + b"".join(np.asarray(x, np.float32).tobytes() for x in X))
            f.write((N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)).astype(np.float32).tobytes())
            f.write(care.astype(np.float32).tobytes() + I.astype(np.uint32).tobytes() + group.astype(np.uint32).tobytes())
        print(name, subprocess.run(["node", os.path.join(os.path.dirname(os.path.abspath(__file__)), "lighten.mjs"), a, b], check=True, capture_output=True, text=True).stdout.strip(), flush=True)
        r = np.fromfile(b, np.uint32).astype(np.int64)
    k = len(r) // 4
    return r[:k], r[k:]


def far_apart(W, n=7):
    """세기들 가운데 서로 가장 다른 장면 몇 개"""
    pick = [int(np.abs(W).sum(1).argmax())]
    d = np.linalg.norm(W - W[pick[0]], axis=1)
    while len(pick) < n:
        pick.append(int(d.argmax()))
        d = np.minimum(d, np.linalg.norm(W - W[pick[-1]], axis=1))
    return pick


head = {"meshes": [], "clips": {}}
# ── 뼈대
joints = G["skins"][0]["joints"]
names = [G["nodes"][j]["name"] for j in joints]
parent = {c: i for i, j in enumerate(joints) for c in G["nodes"][j].get("children", [])}
head["bones"] = [{"name": n.replace(".", ""), "parent": parent.get(j, -1), "t": [round(x, 6) for x in G["nodes"][j]["translation"]], "q": [round(x, 7) for x in G["nodes"][j]["rotation"]]} for n, j in zip(names, joints)]
nodeof = {n.get("mesh"): n["name"] for n in G["nodes"] if "mesh" in n}

# ── 동작: 뼈 회전, 골반 자리, 모양 세기
META = json.load(open(src + "/clips.json"))
weights = {}  # 메시 이름 → 동작 이름 → 장면×모양
raw_clips = {}
for an in G["animations"]:
    n, F = an["name"], META[an["name"]]["frames"]
    q, t = np.zeros((F, len(joints), 4)), np.zeros((F, 3))
    for c in an["channels"]:
        v, node, path = acc(an["samplers"][c["sampler"]]["output"]), c["target"]["node"], c["target"]["path"]
        if path == "rotation":
            q[:, joints.index(node)] = v[:F]
        elif path == "translation":
            assert joints.index(node) == 0, "골반 말고 자리가 움직이는 뼈가 있다"
            t[:] = v[:F]
        else:
            weights.setdefault(G["nodes"][node]["name"], {})[n] = v.reshape(-1, len(G["meshes"][G["nodes"][node]["mesh"]]["primitives"][0]["targets"]))[:F]
    raw_clips[n] = (q, t)
peak = {m: np.max([np.abs(w).max(0) for w in c.values()], 0) for m, c in weights.items()}
if "자락" in peak:
    assert all(np.array_equal(weights["치마"][n], weights["자락"][n]) for n in weights["치마"])

# ── 형태
for mi, m in enumerate(G["meshes"]):
    name, at = nodeof[mi], m["primitives"][0]["attributes"]
    P0, N0, T0, UV, J, W = (acc(at[k]) for k in ("POSITION", "NORMAL", "TANGENT", "TEXCOORD_0", "JOINTS_0", "WEIGHTS_0"))
    parts = [(G["materials"][p["material"]]["name"], acc(p["indices"]).ravel().astype(np.int64)) for p in m["primitives"]]
    I = np.concatenate([p[1] for p in parts])
    first_vertex = np.array(m["extras"]["first"])
    owner = np.searchsorted(first_vertex, I[::3], "right") - 1  # 면마다의 부품
    stuff = np.repeat(np.arange(len(parts)), [len(p[1]) // 3 for p in parts])  # 면마다의 재질
    tg = m["primitives"][0].get("targets")
    if tg and name in MODES and LIGHT:
        tg = tg[: MODES[name]]
    if LIGHT:
        X = [P0]
        if tg:
            D = np.array([acc(k["POSITION"]) for k in tg]).astype(np.float32) / 32767
            if name in MODES:
                w = np.concatenate(list(weights[name].values()))[:, : len(tg)]
                X += [P0 + np.tensordot(w[f].astype(np.float32), D, 1) for f in far_apart(w)]
            else:
                X += [P0 + d for d in D]
        face, I = lighten(name, X, N0[:, :3].astype(float), I, stuff * 100 + owner)
        owner, stuff = owner[face], stuff[face]
    # 삼각형에서 처음 쓰이는 차례로 점 번호를 다시 매긴다
    used, first = np.unique(I, return_index=True)
    order = used[np.argsort(first)]
    rank = np.full(len(P0), -1)
    rank[order] = np.arange(len(order))
    I = rank[I]
    P, N, T, UV, J, W = P0[order], N0[order].astype(float), T0[order].astype(float), UV[order].astype(np.int64), J[order], W[order]
    par = parents(I.reshape(-1, 3), len(P))
    lo = P.min(0)
    pieces = []  # 재질마다 [부품 이름, 번호 개수]. 부품끼리는 원래부터 이어져 있다
    for q in range(len(parts)):
        k = np.repeat(owner[stuff == q], 3)
        cut = np.flatnonzero(np.diff(k)) + 1
        pieces.append([[m["extras"]["parts"][k[x]], int(y - x)] for x, y in zip([0, *cut], [*cut, len(k)])])
    e = {"name": name, "count": len(P), "parts": [[k, sum(c for _, c in q), q] for (k, _), q in zip(parts, pieces)], "min": [float(x) for x in lo], "step": POS_STEP, "s": {}}
    s = e["s"]
    top = np.maximum.accumulate(I)
    s["i"] = stream("면", np.concatenate([[0], top[:-1] + 1]) - I + 0 * I if I[0] == 0 else None, False)
    s["p"] = stream("자리", predict(np.round((P.astype(float) - lo) / POS_STEP).astype(np.int64), par).T)
    s["n"] = stream("빛 방향", predict(octa(N, 127), par).T)
    s["t"] = stream("결 방향", predict(np.concatenate([octa(T[:, :3], 63), (T[:, 3:] > 0).astype(np.int64)], 1), par).T)
    s["u"] = stream("펼친 자리", predict((UV * 16383 + 32767) // 65535, par).T)
    s["j"] = stream("뼈 번호", J.T, False)
    s["w"] = stream("뼈 비중", W.T, False)
    if tg and name in ("부츠", "장갑"):  # 몇 개뿐인 모양은 그대로
        e["targets"] = len(tg)
        s["dp"] = stream("작은 모양", np.concatenate([np.round(acc(k["POSITION"])[order] / 32767 / POS_STEP).astype(np.int64).T.ravel() for k in tg]))
        s["dn"] = stream("작은 모양", np.concatenate([acc(k["NORMAL"])[order].astype(np.int64).T.ravel() for k in tg]))
    elif tg:  # 천: 갈라진 점을 다시 합쳐 한 번만 적는다
        u, f, inv = np.unique(P, axis=0, return_index=True, return_inverse=True)
        o = np.argsort(f)
        rk = np.empty(len(u), int)
        rk[o] = np.arange(len(u))
        weld, f = rk[inv.ravel()], f[o]
        M = np.array([acc(k["POSITION"])[order] for k in tg]).astype(float) / 32767
        assert np.abs(M - M[:, f][:, weld]).max() < 1e-4, "겹친 두 점이 따로 움직인다"
        st = np.maximum(CLOTH_TOL / np.maximum(peak[name][: len(tg)], 1e-6), 1 / 32000)
        Q = np.round(M[:, f] / st[:, None, None]).astype(np.int64)  # 모양×점×3
        wp = parents(weld[I].reshape(-1, 3), len(f))
        R = predict(np.moveaxis(Q, 1, 0).reshape(len(f), -1), wp).reshape(len(f), len(M), 3)
        e.update(weld=len(f), modes=len(M), scale=[float(x) for x in st])
        top = np.maximum.accumulate(weld)
        s["weld"] = stream("합친 점", np.concatenate([[0], top[:-1] + 1]) - weld, False)
        s["m"] = stream("천 모양", np.transpose(R, (1, 2, 0)))
    head["meshes"].append(e)


def motion(v, step):
    """시간 방향으로 앞 두 장면을 이어 어림한 값과의 차이"""
    Q = np.round(v / step).astype(np.int64)
    R = Q.copy()
    R[1] = Q[1] - Q[0]
    R[2:] = Q[2:] - 2 * Q[1:-1] + Q[:-2]
    return R.T


head["order"] = ["망토", "치마", "부츠", "장갑"]
head["steps"] = [1 / 16383, 0.05e-3, 1e-4]
for n, (q, t) in raw_clips.items():
    F = META[n]["frames"]
    for f in range(1, F):
        q[f] *= np.sign((q[f] * q[f - 1]).sum(1, keepdims=True) + 1e-12)
    w = np.concatenate([weights[k][n][:, : MODES.get(k) if LIGHT else None] for k in head["order"]], 1)
    c = {k: v for k, v in META[n].items()}
    c["q"] = stream("동작", motion(q.reshape(F, -1), head["steps"][0]))
    c["t"] = stream("동작", motion(t, head["steps"][1]))
    c["w"] = stream("천 세기", motion(w, head["steps"][2]))
    head["clips"][n] = c
h = json.dumps(head, ensure_ascii=False, separators=(",", ":")).encode()
body = gzip.compress(struct.pack("<I", len(h)) + h + b"".join(blobs), 9, mtime=0)
open(out, "wb").write(body)
print({k: f"{v / 1e6:.2f} MB" for k, v in log.items()})
print(f"{len(raw) / 1e6:.1f} MB → {len(body) / 1e6:.2f} MB, 설명 {len(h) // 1024} KB")
