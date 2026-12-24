"""1단계: 웹용 가벼운 모델. blender -b 걷기_뛰기.blend -P step1_lite.py -- 출력.blend
화면용 모델을 더 줄이고, 재질을 구울 펼친 좌표(web)를 새로 만든다. 원본 파일은 저장하지 않는다."""
import bpy, sys, os, time, numpy as np
from mathutils.bvhtree import BVHTree
t0 = time.time(); out = sys.argv[sys.argv.index("--")+1]; sc = bpy.context.scene; r = bpy.data.objects["Armature"]
# 부품: (목표 삼각형, 묶음, 그림에서 차지할 크기 배율)
P = {"가면": (40000, "A", 1.9), "흉갑": (26000, "A", 1.3), "어깨갑옷": (22000, "A", 1.), "벨트": (12000, "A", 1.), "장식판과체인": (10000, "A", 1.5), "지팡이": (13000, "A", 1.),
     "팔사슬": (12000, "B", .9), "팔보호대": (22500, "B", 1.), "정강이보호대": (24000, "B", 1.), "부츠": (18000, "B", .9), "장갑": (17000, "B", 1.2), "타일치마": (26000, "B", 1.),
     "후드와망토": (34000, "C", 1.), "튜닉": (6000, "C", .8), "자락": (12000, "C", 1.), "가죽바지": (5000, "C", .6)}
co = lambda me: (lambda a: (me.vertices.foreach_get("co", a), a.reshape(-1, 3))[1])(np.empty(len(me.vertices)*3, np.float32))
tri = lambda me: (me.calc_loop_triangles(), (lambda a: (me.loop_triangles.foreach_get("vertices", a), a.reshape(-1, 3))[1])(np.empty(len(me.loop_triangles)*3, np.int32)))[1]
col = bpy.data.collections.new("웹"); sc.collection.children.link(col); made = {}; tot = [0, 0]
for n, (goal, grp, k) in P.items():
    s = bpy.data.objects["화면용_"+n]; c = s.copy(); c.data = s.data.copy(); c.animation_data_clear(); col.objects.link(c); keys = {}
    if c.data.shape_keys:
        kb = c.data.shape_keys.key_blocks; b = np.empty(len(c.data.vertices)*3, np.float32); kb[0].data.foreach_get("co", b); b = b.reshape(-1, 3).copy()
        for q in kb[1:]: a = np.empty(b.size, np.float32); q.data.foreach_get("co", a); keys[q.name] = a.reshape(-1, 3)-b
        c.shape_key_clear(); c.data.vertices.foreach_set("co", b.ravel())
    [c.modifiers.remove(m) for m in list(c.modifiers)]; T0 = tri(c.data); V0 = co(c.data).copy(); m = c.modifiers.new("d", "DECIMATE"); m.ratio = min(1., goal/len(T0)); m.use_collapse_triangulate = True; bpy.context.view_layer.update()
    d = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(c.evaluated_get(d), preserve_all_data_layers=True, depsgraph=d); old = c.data; c.modifiers.clear(); c.data = me; bpy.data.meshes.remove(old); c.name = me.name = "웹_"+n; c["묶음"] = grp; c["배율"] = k; c.parent = None; c.hide_viewport = False; c.hide_render = False; c.hide_select = False
    if [g.name for g in c.vertex_groups] != [g.name for g in s.vertex_groups]: c.vertex_groups.clear(); [c.vertex_groups.new(name=g.name) for g in s.vertex_groups]
    if keys:                                                    # 흔들림 모양은 줄이기 전 면의 가장 가까운 자리에서 읽어 온다
        V = co(me); bv = BVHTree.FromPolygons(V0.tolist(), T0.tolist()); H = [bv.find_nearest(v.tolist()) for v in V]; fi = np.array([h[2] for h in H]); loc = np.array([h[0][:] for h in H]); A, B, C = (V0[T0[fi, i]].astype(float) for i in range(3)); e0, e1, e2 = B-A, C-A, loc-A; d00, d01, d11, d20, d21 = [(x*y).sum(1) for x, y in ((e0, e0), (e0, e1), (e1, e1), (e2, e0), (e2, e1))]; dn = np.maximum(d00*d11-d01*d01, 1e-20); v_ = (d11*d20-d01*d21)/dn; w_ = (d00*d21-d01*d20)/dn; W = np.clip(np.stack([1-v_-w_, v_, w_], 1), 0, 1); W /= W.sum(1, keepdims=True); c.shape_key_add(name="기본")
        G0 = np.zeros((len(V0), len(s.vertex_groups)), np.float32); [G0.__setitem__((v.index, g.group), g.weight) for v in s.data.vertices for g in v.groups]; G1 = (G0[T0[fi]]*W[:, :, None]).sum(1); G1 /= np.maximum(G1.sum(1, keepdims=True), 1e-9)      # 뼈 영향도 같은 자리에서 읽어야 흔들림과 어긋나지 않는다
        for g in c.vertex_groups:
            g.remove(list(range(len(V)))); x = G1[:, g.index]; [g.add([int(i)], float(x[i]), "REPLACE") for i in np.flatnonzero(x > .004)]
        for q, D in keys.items(): a = V+(D[T0[fi]]*W[:, :, None]).sum(1); x = c.shape_key_add(name=q); x.data.foreach_set("co", a.astype(np.float32).ravel()); x.value = 0
    me.shade_smooth(); made[n] = c; tot[0] += len(T0); tot[1] += len(tri(me)); print("INS", n, len(T0), "→", len(tri(me)), "점", len(me.vertices), "모양", len(keys), flush=True)
print("INS 합계", *tot, round(time.time()-t0, 1), flush=True)
bpy.context.view_layer.objects.active = r; r.mode != "OBJECT" and bpy.ops.object.mode_set(mode="OBJECT")
def charts(me, lim=68., it=8, small=24):
    """넓은 면의 방향을 따라 이어진 면을 크게 묶고, 묶음 사이에만 이음새를 둔다"""
    import heapq
    T = tri(me); V = co(me).astype(float); n = np.cross(V[T[:, 1]]-V[T[:, 0]], V[T[:, 2]]-V[T[:, 0]]); a = np.linalg.norm(n, axis=1)/2; N0 = n/np.maximum(2*a, 1e-14)[:, None]; F = len(T); E = np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); fi = np.tile(np.arange(F), 3); k = E[:, 0].astype(np.int64)*len(V)+E[:, 1]; o = np.argsort(k, kind="stable"); ks = k[o]; same = np.flatnonzero(ks[1:] == ks[:-1]); f0, f1 = fi[o[same]], fi[o[same+1]]; ln = np.linalg.norm(V[E[o[same], 0]]-V[E[o[same], 1]], axis=1)
    N = N0*a[:, None]                                          # 새김 같은 잔굴곡을 무시한 큰 방향
    for _ in range(it): M = N.copy(); [np.add.at(M, i, N[j]) for i, j in ((f0, f1), (f1, f0))]; N = M*.5
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-14); nb = [[] for _ in range(F)]; [(nb[i].append((j, l)), nb[j].append((i, l))) for i, j, l in zip(f0.tolist(), f1.tolist(), ln.tolist())]
    lab = np.full(F, -1); c_ = np.cos(np.radians(lim)); nc = 0; NL, AL, N0L = N.tolist(), a.tolist(), N0.tolist()
    for sd in np.argsort(-a).tolist():
        if lab[sd] >= 0: continue
        m = [x*AL[sd] for x in NL[sd]]; lab[sd] = nc; h = [(0., j) for j, _ in nb[sd]]
        while h:
            _, f = heapq.heappop(h)
            if lab[f] >= 0: continue
            l = (m[0]**2+m[1]**2+m[2]**2)**.5 or 1; d = (m[0]*NL[f][0]+m[1]*NL[f][1]+m[2]*NL[f][2])/l; d0 = (m[0]*N0L[f][0]+m[1]*N0L[f][1]+m[2]*N0L[f][2])/l
            if d < c_ or d0 < .05: continue
            lab[f] = nc; m = [x+y*AL[f] for x, y in zip(m, NL[f])]; [heapq.heappush(h, (1-(m[0]*NL[j][0]+m[1]*NL[j][1]+m[2]*NL[j][2]), j)) for j, _ in nb[f] if lab[j] < 0]
        nc += 1
    for _ in range(4):                                          # 자잘한 묶음은 가장 길게 맞닿은 이웃에 붙인다
        sz = np.bincount(lab, minlength=nc); b = lab[f0] != lab[f1]; p, q, l = lab[f0[b]], lab[f1[b]], ln[b]; best = {}
        for x, y, w in zip(np.r_[p, q].tolist(), np.r_[q, p].tolist(), np.r_[l, l].tolist()):
            if sz[x] < small and sz[y] >= sz[x]: d = best.setdefault(x, {}); d[y] = d.get(y, 0)+w
        mp = np.arange(nc); [mp.__setitem__(x, max(d, key=d.get)) for x, d in best.items()]
        for _ in range(6): mp = np.where(mp[mp[mp]] == np.arange(nc), np.minimum(mp, np.arange(nc)), mp[mp])
        lab = mp[lab]
    cut = set(k[o[same[lab[f0] != lab[f1]]]].tolist()); ev = np.empty(len(me.edges)*2, np.int32); me.edges.foreach_get("vertices", ev); ev = np.sort(ev.reshape(-1, 2), 1); ek = ev[:, 0].astype(np.int64)*len(V)+ev[:, 1]; me.edges.foreach_set("use_seam", np.isin(ek, np.fromiter(cut, np.int64, len(cut)))); return len(np.unique(lab))
def act(L):
    bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in L]; bpy.context.view_layer.objects.active = L[0]
sp = {}; ds = {}
for g in "ABC":
    L = [c for c in made.values() if c["묶음"] == g]
    for c in L: u = c.data.uv_layers.new(name="web"); c.data.uv_layers.active = u; u.active_render = True
    nch = {c.name[2:]: charts(c.data) for c in L}; act(L); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.unwrap(method="ANGLE_BASED", fill_holes=True, correct_aspect=False, margin=0.); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode="OBJECT")
    for c in L: a = np.empty(len(c.data.loops)*2, np.float32); u = c.data.uv_layers["web"].data; u.foreach_get("uv", a); u.foreach_set("uv", a*c["배율"])
    act(L); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="ADD", margin=.0009, shape_method="CONVEX"); bpy.ops.object.mode_set(mode="OBJECT"); ar = 0.; lo, hi = 9., -9.
    for c in L:
        a = np.empty(len(c.data.loops)*2, np.float32); c.data.uv_layers["web"].data.foreach_get("uv", a); a = a.reshape(-1, 3, 2); e, f = a[:, 1]-a[:, 0], a[:, 2]-a[:, 0]; x_ = (e[:, 0]*f[:, 1]-e[:, 1]*f[:, 0])/2; ar += np.abs(x_).sum(); V_ = co(c.data); T_ = tri(c.data); a3 = np.linalg.norm(np.cross(V_[T_[:, 1]]-V_[T_[:, 0]], V_[T_[:, 2]]-V_[T_[:, 0]]), axis=1)/2; q_ = np.sqrt(np.abs(x_)/np.maximum(a3, 1e-12))*4096/1000; ds[c.name[2:]] = [nch[c.name[2:]], "뒤집힘", round(float(a3[x_ < 0].sum()/a3.sum()), 4), "점/mm", *[round(float(np.average(q_ < z, weights=a3)), 3) if z else round(float(np.median(q_)), 2) for z in (0, .4)]]; lo, hi = min(lo, a.min()), max(hi, a.max())
    for c in L:                                                 # 펼친 좌표가 갈라져 늘어나는 점
        q = np.empty(len(c.data.loops)*2, np.float32); c.data.uv_layers["web"].data.foreach_get("uv", q); vi = np.empty(len(c.data.loops), np.int32); c.data.loops.foreach_get("vertex_index", vi); sp[c.name[2:]] = [len(c.data.vertices), len(np.unique(np.concatenate([vi[:, None], np.round(q.reshape(-1, 2)*32768)], 1).astype(np.int64), axis=0))]
    print("INS 묶음", g, "채움", round(float(ar), 3), "범위", round(float(lo), 3), round(float(hi), 3), round(time.time()-t0, 1), flush=True)
print("INS 갈라짐", sum(v[1] for v in sp.values()), sp); print("INS 조각", ds); k_ = [k for k in bpy.data.shape_keys if k.user is None]; k_ and bpy.data.batch_remove(k_); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True, copy=True); print("INS 저장", round(time.time()-t0, 1))
