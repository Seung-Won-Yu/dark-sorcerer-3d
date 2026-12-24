"""3단계: 뼈대·동작·천 흔들림을 glb로 내보낸다.
blender -b lite.blend -P step3_export.py -- 출력폴더 동작,동작,… [새동작.npz,…] [망토,치마 모양 수]   → character.glb, clips.json"""
import bpy, sys, os, json, struct, time, numpy as np
from mathutils import Matrix
t0 = time.time(); A = sys.argv[sys.argv.index("--")+1:]; out = A[0]; CL = A[1].split(","); LOOP = {"서있기", "걷기", "뛰기", "앉아있기", "뒷걸음", "부양", "활공", "턱괴기"}; EV = ("불씨", "기운", "충격", "베임", "폭발", "발사", "움켜쥠", "바닥이동"); sc = bpy.context.scene; r = bpy.data.objects["Armature"]; C = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1))); Cn = np.array(C)[:3, :3]
low = {o.name[2:]: o for o in bpy.data.collections["웹"].objects}; BN = [b.name for b in r.data.bones]; par = [BN.index(b.parent.name) if b.parent else -1 for b in r.data.bones]; REST = np.array([np.array(C@b.matrix_local) for b in r.data.bones])
fg = lambda c, n, k, t=np.float32: (lambda a: (c.foreach_get(n, a), a.reshape(-1, k) if k > 1 else a)[1])(np.empty(len(c)*k, t))
# ── 동작 읽기
KEYO = {"망토": "후드와망토", "치마": "타일치마", "부츠": "부츠", "장갑": "장갑"}; src = {k: bpy.data.objects["화면용_"+n].data.shape_keys.key_blocks for k, n in KEYO.items()}; ad = r.animation_data; clips = {}
for o in bpy.data.objects:                                     # 필요한 것만 계산해 빠르게 읽는다
    if o.type == "MESH" and o.name not in {"화면용_"+n for n in KEYO.values()}: o.hide_viewport = True
sc.timeline_markers.clear(); REF = {}; SEAT = (0., 6.25, .64)
BK = {}
if len(A) > 2 and A[2]:                                         # step3_back.py와 step3_hits.py가 만든 새 동작을 메모리에만 더한다
    sys.dont_write_bytecode = True; H_ = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H_+"/../character", H_+"/../shared"]; import anim as AN_
    for p_ in A[2].split(","):
        k_ = os.path.splitext(os.path.basename(p_))[0]; k_ = "뒷걸음" if k_ == "back" else k_
        if k_ not in CL: continue
        Z_ = np.load(p_); BK[k_] = {q: Z_[q] for q in Z_.files}; Z_ = BK[k_]; nb_ = [str(x) for x in Z_["names"]]; F_ = len(Z_["R"]); D_ = [{k: (Z_["R"][f, i], Z_["t"][f, i]) for i, k in enumerate(nb_)} for f in range(F_)]; lp = k_ in LOOP
        AN_.write(r, k_, D_, lp, {**{f"망토{i:02d}": np.zeros(F_) for i in range(84)}, **{f"치마{i:02d}": np.zeros(F_) for i in range(40)}, "발끝.L": Z_["toe"][:, 0], "발끝.R": Z_["toe"][:, 1], "왼손쥐기": Z_["fist"], "불씨": Z_["ember"] if "ember" in Z_ else 1+.08*np.sin(np.arange(F_)/F_*6*np.pi)}, (Z_["move"], -float(Z_["L"])) if lp else (Z_["move"], 0.))
for n in CL:
    a = bpy.data.actions[n]; ad.action = a; ad.action_slot = a.slots[0]; f1 = int(round(a.frame_range[1])); M, K, E = [], {k: [] for k in src}, []
    for f in range(1, f1+1):
        sc.frame_set(f); M.append([np.array(C@r.pose.bones[b].matrix) for b in BN]); [K[k].append([q.value for q in kb[1:]]) for k, kb in src.items()]; E.append([float(r.get(e, 0.)) for e in EV])
        if (n, f) in (("걷기", 12), ("뛰기", 6), ("베기", 50), ("내려찍기", 60), ("서있기", 30)): REF[n, f] = None
    M = np.array(M); K = {k: np.array(v) for k, v in K.items()}; E = np.array(E)
    if "앉" in n or "일어" in n: M[:, :, :3, 3] -= np.array(C)[:3, :3]@np.array(SEAT)      # 왕좌 앞에 선 자리를 원점으로 옮긴다
    yw = None
    if n == "돌아서기":                                          # 몸이 도는 각은 따로 빼서 웹에서 원하는 만큼 돌린다
        sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))+"/../character"]; import acts as K_; yw = np.array([K_.YAW(t) for t in range(f1)], float); M = np.array([np.array(C@Matrix.Rotation(-np.radians(y), 4, "Z")@C.inverted())@m for y, m in zip(yw, M)])
    clips[n] = dict(yaw=yw, M=M, K=K, E=E, loop=n in LOOP); print("INS 읽음", n, f1, "안 쓰는 모양", float(np.abs(K["망토"][:, :4]).max()).__round__(4), "바닥이동", E[[0, -1], 7].round(3).tolist(), {e: [round(float(E[:, i].max()), 2), int(E[:, i].argmax())+1] for i, e in enumerate(EV[:7]) if E[:, i].max() > .01}, flush=True)
# ── 천 흔들림을 이 동작들에 맞춰 더 적은 모양으로 다시 묶는다
def deltas(o): kb = o.data.shape_keys.key_blocks; b = fg(kb[0].data, "co", 3); return b, np.array([fg(q.data, "co", 3)-b for q in kb[1:]])
def refit(names, key, tol, cap=999):
    B, D = zip(*(deltas(low[n]) for n in names)); X = np.concatenate([d.reshape(len(d), -1) for d in D], 1).astype(float); W = np.vstack([c["K"][key] for c in clips.values()]).astype(float); W = W[:, :len(X)]
    for nk, Z_ in BK.items():                                   # 새 동작의 천 모양은 프레임째로 넣고 함께 묶는다. 다른 모양 묶음(부츠·장갑)은 그대로다
        F_ = len(Z_["R"]); X = np.concatenate([X, np.concatenate([Z_["천_"+n].reshape(F_, -1) for n in names], 1).astype(float)]); W = np.hstack([W, np.zeros((len(W), F_))]); i = 0
        for k_, c_ in clips.items():
            if k_ == nk: W[i:i+F_, :] = 0; W[i:i+F_, -F_:] = np.eye(F_)
            i += len(c_["M"])
    G = X@X.T; ev, U = np.linalg.eigh(G); L = U*np.sqrt(np.maximum(ev, 0)); Z = W@L; mu = 0; hv = np.concatenate([np.full(len(c_["M"]), 1.6 if k_ == "뒷걸음" else 1.) for k_, c_ in clips.items()])[:, None]; u, s, vt = np.linalg.svd(Z*hv, full_matrices=False); inv = np.where(ev > ev.max()*1e-10, 1/np.sqrt(np.maximum(ev, 1e-30)), 0); full = None
    for m in range(6, len(X)+1, 2):
        c = Z@vt[:m].T; T = (vt[:m]*inv)@U.T; mode = T@X; e = 0.
        for i in range(0, len(W), 7): e = max(e, np.linalg.norm((c[i]@mode-W[i]@X).reshape(-1, 3), axis=1).max())
        if e < tol or m >= cap: break
    er = [np.linalg.norm((c[i]@mode-W[i]@X).reshape(-1, 3), axis=1) for i in range(0, len(W), 3)]; ow = np.concatenate([[k_]*len(c_["M"]) for k_, c_ in clips.items()])[::3]; print("INS 묶기 오차 mm(99.9%, 최대)", key, m, {k_: (round(float(np.percentile(np.concatenate([x for x, o_ in zip(er, ow) if o_ == k_]), 99.9))*1000, 1), round(float(max(x.max() for x, o_ in zip(er, ow) if o_ == k_))*1000, 1)) for k_ in clips}, flush=True)
    sc_ = np.abs(mode).max(1); mode /= sc_[:, None]; c = c*sc_; k = 0; res = []
    for d in D: n_ = d.shape[1]*3; res.append(mode[:, k:k+n_].reshape(m, -1, 3)); k += n_
    print("INS 묶기", key, len(X), "→", m, "최대 오차 mm", round(e*1000, 2), flush=True); i = 0
    for q in clips.values(): q["K"][key+"_"] = c[i:i+len(q["M"])]; i += len(q["M"])
    return dict(zip(names, res))
CAP = [int(x) for x in A[3].split(",")] if len(A) > 3 else (999, 999)
MO = {**refit(["후드와망토"], "망토", .007, CAP[0]), **refit(["타일치마", "자락"], "치마", .005, CAP[1]), "부츠": deltas(low["부츠"])[1], "장갑": deltas(low["장갑"])[1]}
for q in clips.values(): q["K"]["부츠_"], q["K"]["장갑_"] = q["K"]["부츠"], q["K"]["장갑"]
KEYOF = {"후드와망토": "망토_", "타일치마": "치마_", "자락": "치마_", "부츠": "부츠_", "장갑": "장갑_"}
# ── 형태: 펼친 좌표가 갈라지는 점만 나눈다
def geo(n):
    o = low[n]; me = o.data; o.shape_key_clear() if me.shape_keys else None; me.uv_layers.active = me.uv_layers["web"]; me.calc_tangents(uvmap="web"); me.calc_loop_triangles(); P = fg(me.vertices, "co", 3); lt = fg(me.loop_triangles, "loops", 3, np.int32); vi = fg(me.loops, "vertex_index", 1, np.int32); N = fg(me.loops, "normal", 3); T = fg(me.loops, "tangent", 3); S = fg(me.loops, "bitangent_sign", 1); uv = fg(me.uv_layers["web"].data, "uv", 2)
    W = np.zeros((len(P), len(BN)), np.float32); gi = [BN.index(g.name) if g.name in BN else -1 for g in o.vertex_groups]
    for i, v in enumerate(me.vertices):
        for g in v.groups:
            if gi[g.group] >= 0: W[i, gi[g.group]] += g.weight
    J = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, J, 1); w /= w.sum(1, keepdims=True); J = np.where(w > 0, J, 0)
    key = np.concatenate([vi[:, None], np.round(uv*32768), np.round(N*40), S[:, None]], 1).astype(np.int64); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); mi = fg(me.loop_triangles, "material_index", 1, np.int32); mn = [m.name for m in me.materials]
    return dict(P=P, V=vi[first], N=N[first], T=T[first], S=S[first], uv=uv[first], J=J[vi[first]], w=w[vi[first]], I=inv[lt], mat=np.array([mn[i] for i in mi]), tri=fg(me.loop_triangles, "vertices", 3, np.int32))
GE = {n: geo(n) for n in low}; print("INS 점", sum(len(g["P"]) for g in GE.values()), "→ 나눈 뒤", sum(len(g["V"]) for g in GE.values()), "삼각형", sum(len(g["I"]) for g in GE.values()), round(time.time()-t0, 1), flush=True)
def vnorm(P, T): a = np.cross(P[T[:, 1]]-P[T[:, 0]], P[T[:, 2]]-P[T[:, 0]]); n = np.stack([sum(np.bincount(T[:, i], a[:, c], len(P)) for i in range(3)) for c in range(3)], 1); return n/np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
def mnorm(n):
    """흔들릴 때 빛을 받는 방향도 함께 변하게: 실제 프레임들에서 가장 잘 맞는 변화량을 푼다"""
    g, D = GE[n], MO[n].astype(float); c = np.vstack([q["K"][KEYOF[n]] for q in clips.values()]).astype(float); ix = np.unique(np.linspace(0, len(c)-1, min(len(c), 220)).astype(int)); c = c[ix]; n0 = vnorm(g["P"].astype(float), g["tri"]); Y = np.array([vnorm(g["P"]+np.tensordot(q, D, 1), g["tri"])-n0 for q in c]).reshape(len(c), -1); H = c.T@c; H += np.eye(len(H))*np.trace(H)/len(H)*2e-3; return np.linalg.solve(H, c.T@Y).reshape(len(D), -1, 3)
# ── glb 쓰기
bufs, views, acc = [], [], []; off = 0
def add(a, typ, ct, norm=False, target=None, mm=False):
    global off
    b = np.ascontiguousarray(a).tobytes(); b += b"\0"*(-len(b) % 4); views.append({"buffer": 0, "byteOffset": off, "byteLength": len(b), **({"target": target} if target else {}), **({"byteStride": a.shape[1]*a.itemsize} if target == 34962 and a.ndim > 1 else {})}); off += len(b); bufs.append(b); q = {"bufferView": len(views)-1, "componentType": ct, "count": len(a), "type": typ}; norm and q.update(normalized=True); mm and q.update(min=np.atleast_1d(a.min(0)).tolist(), max=np.atleast_1d(a.max(0)).tolist()); acc.append(q); return len(acc)-1
i8 = lambda v: np.concatenate([np.round(np.clip(v, -1, 1)*127), np.zeros((len(v), 1))], 1).astype(np.int8); i16 = lambda v: np.concatenate([np.round(np.clip(v, -1, 1)*32767), np.zeros((len(v), 1))], 1).astype(np.int16); yup = lambda v: v@Cn.T
NO = {n: mnorm(n) for n in MO}
for k in ("망토_", "치마_", "부츠_", "장갑_"):
    L_ = [n for n in MO if KEYOF[n] == k]; z = np.max([np.maximum(np.abs(MO[n]).max((1, 2)), np.abs(NO[n]).max((1, 2))) for n in L_], 0); print("INS 나눔", k, len(z), round(float(z.max()), 1))
    for n in L_: MO[n] = MO[n]/z[:, None, None]; NO[n] = NO[n]/z[:, None, None]
    for q in clips.values(): q["K"][k] = q["K"][k]*z
GR = {"쇠A": ["가면", "흉갑", "어깨갑옷", "벨트", "장식판과체인", "지팡이"], "쇠B": ["팔사슬", "팔보호대", "정강이보호대"], "부츠": ["부츠"], "장갑": ["장갑"], "천C": ["튜닉", "가죽바지"], "치마": ["타일치마"], "자락": ["자락"], "망토": ["후드와망토"]}; MT = ["A", "B", "C", "눈", "불씨"]; GLOW = {"눈동자": "눈", "불씨": "불씨"}; meshes = []; mkey = []
def strided(a, typ): return add(a, typ, 5120, True, 34962)
for gn, L in GR.items():
    o_ = np.cumsum([0]+[len(GE[n]["V"]) for n in L]); cat = lambda k: np.concatenate([GE[n][k] for n in L]); P = np.concatenate([GE[n]["P"][GE[n]["V"]] for n in L]); at = {"POSITION": add(yup(P).astype(np.float32), "VEC3", 5126, target=34962, mm=True)}
    T = yup(cat("T")); t4 = np.concatenate([np.round(T*127), cat("S")[:, None]*127], 1).astype(np.int8); nn = i8(yup(cat("N"))); at["NORMAL"] = len(acc); add(nn, "VEC3", 5120, True, 34962); at["TANGENT"] = add(t4, "VEC4", 5120, True, 34962); uv = cat("uv").copy(); uv[:, 1] = 1-uv[:, 1]; at["TEXCOORD_0"] = add(np.round(np.clip(uv, 0, 1)*65535).astype(np.uint16), "VEC2", 5123, True, 34962); at["JOINTS_0"] = add(cat("J").astype(np.uint8), "VEC4", 5121, target=34962)
    w = np.round(cat("w")*255).astype(int); w[:, 0] += 255-w.sum(1); at["WEIGHTS_0"] = add(w.astype(np.uint8), "VEC4", 5121, True, 34962); I = np.concatenate([GE[n]["I"]+o_[i] for i, n in enumerate(L)]); mt = np.array([GLOW.get(m, low[L[0]]["묶음"]) for m in cat("mat")]); tg = None
    if L[0] in KEYOF:
        n = L[0]; D, V = MO[n], GE[n]["V"]; dn = NO[n]; tg = [{"POSITION": add(i16(yup(d[V])), "VEC3", 5122, True, 34962, True), "NORMAL": add(i8(yup(q[V])), "VEC3", 5120, True, 34962)} for d, q in zip(D, dn)]
        for t in tg: q = acc[t["POSITION"]]; q["min"], q["max"] = q["min"][:3], q["max"][:3]
    pr = [{"attributes": at, "indices": add(I[mt == m].ravel().astype(np.uint32), "SCALAR", 5125, target=34963), "material": MT.index(m), **({"targets": tg} if tg else {})} for m in MT if (mt == m).any()]; meshes.append({"name": gn, "extras": {"parts": L, "first": [int(x) for x in o_[:-1]]}, "primitives": pr, **({"weights": [0.]*len(tg)} if tg else {})}); mkey.append(KEYOF.get(L[0]))
loc = lambda M: np.array([M[i] if p < 0 else np.linalg.inv(M[p])@M[i] for i, p in enumerate(par)])
def trs(m): t, q, s = Matrix(m.tolist()).decompose(); return t[:], (q.x, q.y, q.z, q.w), s[:]
nodes = [{"name": b, "children": [j for j, p in enumerate(par) if p == i]} for i, b in enumerate(BN)]
for i, m in enumerate(loc(REST)): t, q, s = trs(m); nodes[i].update(translation=list(t), rotation=list(q)); nodes[i]["children"] or nodes[i].pop("children")
nb = len(BN); nodes += [{"name": m["name"], "mesh": i, "skin": 0} for i, m in enumerate(meshes)]; nodes.append({"name": "캐릭터", "children": [par.index(-1), *range(nb, nb+len(meshes))]}); ibm = np.linalg.inv(REST).transpose(0, 2, 1).astype(np.float32).reshape(-1, 16); skin = {"joints": list(range(nb)), "inverseBindMatrices": add(ibm, "MAT4", 5126), "skeleton": par.index(-1)}; anims, meta = [], {}
for n, c in clips.items():
    F = len(c["M"]); ix = list(range(F))+([0] if c["loop"] else []); tm = add((np.arange(len(ix))/sc.render.fps).astype(np.float32), "SCALAR", 5126, mm=True); L = np.array([loc(m) for m in c["M"]]); ch, sm = [], []; Q = np.array([[trs(m)[1] for m in f] for f in L]); T = L[:, :, :3, 3]
    for f in range(1, F): Q[f] *= np.sign((Q[f]*Q[f-1]).sum(1, keepdims=True)+1e-12)
    def track(v, typ, node, path): sm.append({"input": tm, "output": add(v.astype(np.float32), typ, 5126), "interpolation": "LINEAR"}); ch.append({"sampler": len(sm)-1, "target": {"node": node, "path": path}})
    for b in range(nb):
        q = Q[ix, b]; q = np.concatenate([q[:-1], q[-1:]*np.sign((q[-1]*q[-2]).sum())]); track(q, "VEC4", b, "rotation")
        if np.abs(T[:, b]-loc(REST)[b, :3, 3]).max() > 1e-4: track(T[ix, b], "VEC3", b, "translation")
    for i, k in enumerate(mkey):
        if k: track(c["K"][k][ix].ravel(), "SCALAR", nb+i, "weights")
    anims.append({"name": n, "channels": ch, "samplers": sm}); meta[n] = {**({"yaw": c["yaw"].round(2).tolist()} if c["yaw"] is not None else {}), "frames": F, "loop": c["loop"], **{e: c["E"][:, i].round(4).tolist() for i, e in enumerate(EV) if np.abs(c["E"][:, i]).max() > .003}}
g = {"asset": {"version": "2.0", "generator": "web/step3_export.py"}, "extensionsUsed": ["KHR_mesh_quantization"], "extensionsRequired": ["KHR_mesh_quantization"], "scene": 0, "scenes": [{"nodes": [len(nodes)-1]}], "nodes": nodes, "meshes": meshes, "skins": [skin], "materials": [{"name": m, "pbrMetallicRoughness": {}} for m in MT], "animations": anims, "accessors": acc, "bufferViews": views, "buffers": [{"byteLength": off}]}
j = json.dumps(g, ensure_ascii=False, separators=(",", ":")).encode(); j += b" "*(-len(j) % 4); B = b"".join(bufs); os.makedirs(out, exist_ok=True)
with open(out+"/character.glb", "wb") as f: f.write(struct.pack("<III", 0x46546C67, 2, 28+len(j)+len(B))+struct.pack("<II", len(j), 0x4E4F534A)+j+struct.pack("<II", len(B), 0x004E4942)+B)
json.dump(meta, open(out+"/clips.json", "w"), ensure_ascii=False); print("INS glb MB", round((len(j)+len(B))/1e6, 1), round(time.time()-t0, 1), flush=True)
# ── 확인: 웹에서 계산할 위치(뼈 선형 섞기)를 Blender가 실제로 움직인 모델과 비교한다
from mathutils.bvhtree import BVHTree
def dqs(SK, J, w, v):
    """Blender의 부피 유지 관절 계산(이중 사원수). 웹 화면에서도 같은 식을 쓴다"""
    q0, qe = [], []
    for m in SK: t, q, _ = Matrix(m.tolist()).decompose(); a = np.array([q.x, q.y, q.z, q.w]); q0.append(a); qe.append(.5*np.array([t.x*a[3]+t.y*a[2]-t.z*a[1], -t.x*a[2]+t.y*a[3]+t.z*a[0], t.x*a[1]-t.y*a[0]+t.z*a[3], -t.x*a[0]-t.y*a[1]-t.z*a[2]]))
    q0, qe = np.array(q0), np.array(qe); R = q0[J]; sg = np.sign((R*R[:, :1]).sum(2)+1e-12)*w; r_, d_ = (R*sg[..., None]).sum(1), (qe[J]*sg[..., None]).sum(1); l = np.linalg.norm(r_, axis=1, keepdims=True); r_, d_ = r_/l, d_/l; u, s = r_[:, :3], r_[:, 3:]; return v+2*np.cross(u, np.cross(u, v)+s*v)+2*(s*d_[:, :3]-d_[:, 3:]*u+np.cross(u, d_[:, :3]))
for (n, f) in REF:
    a = bpy.data.actions[n]; ad.action = a; ad.action_slot = a.slots[0]
    for o in bpy.data.objects:
        if o.name.startswith("화면용_"): o.hide_viewport = False
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); c = clips[n]; SK = np.array([m@np.linalg.inv(q) for m, q in zip(c["M"][f-1], REST)]); res = {}
    for p, g_ in GE.items():
        P = g_["P"].astype(float); k = KEYOF.get(p); P = P+np.tensordot(c["K"][k][f-1], MO[p], 1) if k else P; J = np.zeros((len(P), 4), int); w = np.zeros((len(P), 4)); J[g_["V"]] = g_["J"]; w[g_["V"]] = g_["w"]; h = np.concatenate([yup(P), np.ones((len(P), 1))], 1); X = dqs(SK, J, w, h[:, :3])@Cn; e = bpy.data.objects["화면용_"+p].evaluated_get(dg); me = e.data; V = fg(me.vertices, "co", 3); me.calc_loop_triangles(); bv = BVHTree.FromPolygons(V.tolist(), fg(me.loop_triangles, "vertices", 3, np.int32).tolist()); d = np.array([bv.find_nearest(x)[3] for x in X[::5].tolist()]); res[p] = (round(float(np.percentile(d, 95))*1000, 1), round(float(d.max())*1000, 1))
    print("INS 비교 mm(95%, 최대)", n, f, res, flush=True)
