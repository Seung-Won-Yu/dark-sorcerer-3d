"""힘: 동작의 타이밍 값(뼈대의 사용자 속성)에 묶인 효과.
내려찍기 = 바닥 균열·돌 파편·먼지·불티 / 손뻗기 = 손안으로 모이는 불티와 연기, 움켜쥘 때 터짐 / 치켜들기 = 지팡이 폭발·전기 줄기·창밖 번개 / 겨누기 = 앞으로 쏟아지는 불티 / 베기 = 지팡이 끝이 지나간 자리에 남는 불길 / 피격 = 날아와 가슴에 부딪히는 푸른 빛줄기"""
import bpy, math, numpy as np
from mathutils import Matrix as M, Vector as V
from mathutils.geometry import tessellate_polygon
from hall import T, X, FIRE, MOON, vattr, fattr
KEYS = ("충격", "폭발", "발사", "움켜쥠", "베임", "피격", "기운", "번개", "옥좌"); SEC = KEYS[:6]; OFF = -9.
HIT, SURGE, SHOT, GRAB, CUT, HURT = 38, 46, 31, 70, 22, 12
H = np.array([-.475, -.421, 0.]); R_OUT = 1.18
FEET = ((.095, -.62, .285, -.125), (-.275, -.25, -.070, .075)); TIP2 = np.array([-.475, -.301])
def sm(a, b, t): x = np.clip((t-a)/(b-a), 0, 1); return x*x*(3-2*x)
def track(kind, n):
    """동작 종류별 효과 시간표. 터진 뒤 흐른 초(그 밖에는 -9)와 세기(0~1)"""
    t = np.arange(n, dtype=float); d = {k: np.full(n, OFF) for k in SEC}; [d.__setitem__(k, np.zeros(n)) for k in KEYS[6:]]; fl = lambda t0, a, w: a*np.exp(-np.maximum(t-t0, 0)/w)*(t >= t0)
    if kind == "내려찍기": d["충격"] = (t-HIT)/30.; d["번개"] = fl(HIT+3, .30, 2.5)+fl(HIT+8, .20, 4.)
    if kind == "치켜들기": d["폭발"] = (t-SURGE)/30.; d["번개"] = np.minimum(1., fl(SURGE, 1., 2.2)+fl(SURGE+6, .65, 1.8)+fl(SURGE+10, .95, 4.)+fl(SURGE+33, .40, 3.))
    if kind == "겨누기": d["발사"] = (t-SHOT)/30.
    if kind == "베기": d["베임"] = (t-CUT)/30.
    if kind == "피격": d["피격"] = (t-HURT)/30.
    if kind == "왕좌": d["옥좌"] = np.ones(n)
    if kind == "손뻗기": d["움켜쥠"] = (t-GRAB)/30.; d["기운"] = sm(18, 40, t)*(1-sm(GRAB-3, GRAB+1, t))
    return d
# ---- 노드 식: 파이썬 수식처럼 쓴다 ----
class E:
    g = None
    def __init__(s, k): s.k = k
    @property
    def vec(s): return isinstance(s.k, tuple) or getattr(s.k, "type", "") == "VECTOR"
    def __add__(a, b): return op("ADD", a, b)
    def __radd__(a, b): return op("ADD", b, a)
    def __sub__(a, b): return op("SUBTRACT", a, b)
    def __rsub__(a, b): return op("SUBTRACT", b, a)
    def __mul__(a, b): return op("MULTIPLY", a, b)
    __rmul__ = __mul__
    def __truediv__(a, b): return op("DIVIDE", a, b)
def nd(k, **a): q = E.g.nodes.new(k); [setattr(q, i, j) for i, j in a.items()]; return q
def put(i, v):
    v = v.k if isinstance(v, E) else v
    if hasattr(v, "is_output"): E.g.links.new(v, i)
    else: i.default_value = v
def f_(o, *a):
    q = nd("ShaderNodeMath", operation=o); [put(q.inputs[i], v) for i, v in enumerate(a)]; return E(q.outputs[0])
def v_(o, *a): q = nd("ShaderNodeVectorMath", operation=o); [put(q.inputs[i], v) for i, v in enumerate(a)]; return E(q.outputs["Value"] if o in ("LENGTH", "DOT_PRODUCT") else q.outputs[0])
isv = lambda a: a.vec if isinstance(a, E) else isinstance(a, tuple)
def op(o, a, b):
    if isv(a) and isv(b): return v_(o, a, b)
    if isv(a) or isv(b): q = nd("ShaderNodeVectorMath", operation="SCALE"); put(q.inputs[0], a if isv(a) else b); put(q.inputs["Scale"], b if isv(a) else a); return E(q.outputs[0])
    return f_(o, a, b)
ex = lambda a: f_("EXPONENT", a); mn = lambda a, b: f_("MINIMUM", a, b); mxx = lambda a, b: f_("MAXIMUM", a, b); sn = lambda a: f_("SINE", a)
def xyz(a, b, c): q = nd("ShaderNodeCombineXYZ"); [put(q.inputs[i], v) for i, v in enumerate((a, b, c))]; return E(q.outputs[0])
def sep(a): q = nd("ShaderNodeSeparateXYZ"); put(q.inputs[0], a); return [E(o) for o in q.outputs]
def at(n, ty="FLOAT"): q = nd("GeometryNodeInputNamedAttribute", data_type=ty); q.inputs[0].default_value = n; return E(q.outputs[0])
def prop(d, q, e=None):
    d.type = "SCRIPTED" if e else "AVERAGE"; v = d.variables.new(); v.name = "v"; v.type = "SINGLE_PROP"; v.targets[0].id = RIG[0]; v.targets[0].data_path = f'["{q}"]'
    if e: d.expression = e
RIG = [None]
def val(p, e=None): q = nd("ShaderNodeValue"); prop(q.outputs[0].driver_add("default_value").driver, p, e); return E(q.outputs[0])
def secs(): return E(nd("GeometryNodeInputSceneTime").outputs["Seconds"])
class GN:
    """점 묶음 하나에 붙는 지오메트리 노드. with 안에서 식을 쓰고 out()으로 끝낸다"""
    def __init__(s, name, P, col, **at_):
        me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(P, float).tolist(), [], []); [(vattr if np.ndim(a) == 2 else fattr)(me, k, a) for k, a in at_.items()]; s.o = bpy.data.objects.new(name, me); col.objects.link(s.o); g = s.g = bpy.data.node_groups.new("힘_"+name, "GeometryNodeTree"); [g.interface.new_socket("Geometry", in_out=q, socket_type="NodeSocketGeometry") for q in ("INPUT", "OUTPUT")]
    def __enter__(s): E.g = s.g; s.i = nd("NodeGroupInput"); s.q = nd("NodeGroupOutput"); return s
    def __exit__(s, *a): m = s.o.modifiers.new("힘", "NODES"); m.node_group = s.g; s.o.visible_shadow = False
    def go(s, pos, inst, scale, rot=None, show=None, real=None, keep=()):
        """점을 pos로 옮기고 inst를 세운다. show: 이 값이 0보다 클 때만, keep: 재질에 넘길 (이름, 값)"""
        sp = nd("GeometryNodeSetPosition"); put(sp.inputs[0], E(s.i.outputs[0])); put(sp.inputs["Position"], pos); geo = E(sp.outputs[0])
        for n, v in keep: a = nd("GeometryNodeStoreNamedAttribute", data_type="FLOAT", domain="POINT"); put(a.inputs[0], geo); a.inputs["Name"].default_value = n; put(a.inputs["Value"], v); geo = E(a.outputs[0])
        ip = nd("GeometryNodeInstanceOnPoints"); put(ip.inputs["Points"], geo); put(ip.inputs["Scale"], scale); rot and put(ip.inputs["Rotation"], rot)
        if show is not None: put(ip.inputs["Selection"], f_("GREATER_THAN", show, 0.))
        if isinstance(inst, bpy.types.Collection): c = nd("GeometryNodeCollectionInfo"); c.inputs[0].default_value = inst; c.inputs[1].default_value = True; put(ip.inputs["Instance"], E(c.outputs[0])); ip.inputs["Pick Instance"].default_value = True
        else: c = nd("GeometryNodeObjectInfo"); c.inputs["Object"].default_value = inst; put(ip.inputs["Instance"], E(c.outputs["Geometry"]))
        geo = E(ip.outputs[0])
        if real: q = nd("GeometryNodeRealizeInstances"); put(q.inputs[0], geo); geo = E(q.outputs[0])
        put(s.q.inputs[0], geo); return s.o
def align(d): q = nd("FunctionNodeAlignRotationToVector", axis="Z"); put(q.inputs["Vector"], d); return E(q.outputs[0])
def tocam(pos, roll):
    """카메라를 바라보는 회전"""
    c = nd("GeometryNodeInputActiveCamera"); i = nd("GeometryNodeObjectInfo", transform_space="RELATIVE"); put(i.inputs["Object"], E(c.outputs[0])); r = align(E(i.outputs["Location"])-pos); a = nd("FunctionNodeAxisAngleToRotation"); a.inputs[0].default_value = (0, 0, 1); put(a.inputs[1], roll); q = nd("FunctionNodeRotateRotation", rotation_space="LOCAL"); put(q.inputs[0], r); put(q.inputs[1], E(a.outputs[0])); return E(q.outputs[0])
# ---- 재질 ----
def m_ember(name, c0, c1, k):
    """불티: 뜨거울수록(ht) 희게, 식을수록 붉게"""
    t = T(name); x = X(t); h = t.attr("ht"); e = t.n("Emission"); t.put(e.inputs[0], t.mix(h, c0, c1)); t.put(e.inputs[1], x.mul(k, x.add(.12, x.mul(h, h)))); t.t.nodes.remove(t.b); t.l(e.outputs[0], t.out.inputs[0]); return t.m
def m_puff(name, col, glow=None, dens=1.):
    """먼지·연기 한 뭉치: 카메라를 보는 판에 뭉게뭉게한 투명도. 바닥에 닿는 곳은 옅어진다"""
    t = T(name); x = X(t); u = t.xyz(t.n("UVMap").outputs[0]); a = t.attr("fa"); s = t.attr("fs"); cx, cy = x.sub(u[0], .5), x.sub(u[1], .5); r = t.math("SQRT", x.add(x.mul(cx, cx), x.mul(cy, cy))); cb = t.n("CombineXYZ"); t.l(x.add(u[0], x.mul(s, 7.3)), cb.inputs[0]); t.l(x.add(u[1], x.mul(s, 3.1)), cb.inputs[1]); t.l(x.add(x.mul(t.attr("ft"), .16), x.mul(s, 5.)), cb.inputs[2]); n = t.noise(cb.outputs[0], 3.1, 5, .58, .7); z = t.xyz(t.n("NewGeometry").outputs["Position"])[2]
    al = x.mul(t.mr(x.add(r, x.mul(x.sub(n, .5), .50)), .47, .10), t.mr(n, .34, .66, .15, 1.), a, t.mr(z, .0, .16), dens); al = t.math("MINIMUM", al, .96); t.t.nodes.remove(t.b); df = t.n("BsdfDiffuse"); df.inputs[0].default_value = (*col, 1); tr_ = t.n("BsdfTranslucent"); tr_.inputs[0].default_value = (*col, 1); m = t.n("MixShader"); m.inputs[0].default_value = .5; t.l(df.outputs[0], m.inputs[1]); t.l(tr_.outputs[0], m.inputs[2]); o = m.outputs[0]
    if glow: e = t.n("Emission"); e.inputs[0].default_value = (*glow[0], 1); t.put(e.inputs[1], x.mul(t.attr("ht"), t.mr(n, .42, .66), glow[1])); ad = t.n("AddShader"); t.l(o, ad.inputs[0]); t.l(e.outputs[0], ad.inputs[1]); o = ad.outputs[0]
    tp = t.n("BsdfTransparent"); m = t.n("MixShader"); t.put(m.inputs[0], al); t.l(tp.outputs[0], m.inputs[1]); t.l(o, m.inputs[2]); t.l(m.outputs[0], t.out.inputs[0]); t.m.surface_render_method = "BLENDED"; return t.m
# ---- 바닥 균열 ----
def cells(rng):
    """타격점을 둘러싼 돌판 조각들: 안쪽은 잘게, 바깥은 크게. 옆 조각과 들쭉날쭉한 변을 그대로 나눠 가진다"""
    S = [np.zeros(2)]
    for r, n in ((.085, 6), (.18, 9), (.30, 11), (.46, 13), (.66, 15), (.90, 17)): a0 = rng.uniform(0, 6.28); S += [np.array([math.cos(a), math.sin(a)])*r*rng.uniform(.88, 1.12) for a in a0+np.arange(n)/n*2*math.pi+rng.normal(0, .10, n)]
    k = len(S); a0 = rng.uniform(0, 6.28); S += [np.array([math.cos(a), math.sin(a)])*rng.uniform(1.14, 1.26) for a in a0+np.arange(20)/20*2*math.pi]; S += [np.array([math.cos(a), math.sin(a)])*1.9 for a in np.arange(24)/24*2*math.pi]; S = np.array(S); C = []
    for i in range(k):
        P = [np.array(q, float) for q in ((-3, -3), (3, -3), (3, 3), (-3, 3))]
        for j in np.argsort(((S-S[i])**2).sum(1))[1:40]:
            m, d = (S[i]+S[j])/2, S[j]-S[i]; Q = []
            for a, b in zip(P, P[1:]+P[:1]):
                fa, fb = (a-m)@d, (b-m)@d
                if fa <= 0: Q.append(a)
                if fa*fb < 0: Q.append(a+(b-a)*fa/(fa-fb))
            P = Q
        C.append(P)
    ed, use, out = {}, {}, []; key = lambda p: (round(p[0], 5), round(p[1], 5))
    for i, P in enumerate(C):
        P = [p for p, q in zip(P, P[1:]+P[:1]) if np.linalg.norm(p-q) > 2e-5]; L = []
        for a, b in zip(P, P[1:]+P[:1]):
            ka, kb = key(a), key(b); rv = ka > kb; k_ = (kb, ka) if rv else (ka, kb)
            if k_ not in ed: p, q = np.array(k_[0]), np.array(k_[1]); l = np.linalg.norm(q-p); n = max(1, int(round(l/.022))); u = np.arange(n+1)/n; w = np.cumsum(rng.normal(0, 1, n+1)); w = (w-w[0]-(w[-1]-w[0])*u)*.0042; ed[k_] = p+(q-p)*u[:, None]+np.array([-(q-p)[1], (q-p)[0]])/max(l, 1e-9)*w[:, None]
            use.setdefault(k_, []).append(rv); e = ed[k_]; L += list((e[::-1] if rv else e)[:-1])
        out.append(np.array(L))
    B = {}                                                            # 바깥 테두리: 한 조각만 쓰는 변을 이어 붙인다
    for k_, rv in use.items():
        if len(rv) == 1: e = ed[k_][::-1] if rv[0] else ed[k_]; B[key(e[0])] = e
    s0 = next(iter(B)); L, s = [], s0
    while True:
        e = B[s]; L += list(e[:-1]); s = key(e[-1])
        if s == s0: break
    assert len(L) == sum(len(e)-1 for e in B.values()), "테두리가 하나로 이어지지 않음"
    return S[:k], out, np.array(L)
def calm(c):
    """발밑, 지팡이가 다시 짚을 자리, 망토 자락 밑은 들썩이지 않는다"""
    p = c+H[:2]; d = min(math.hypot(max(x0-p[0], 0, p[0]-x1), max(y0-p[1], 0, p[1]-y1)) for x0, y0, x1, y1 in FEET); d = min(d, max(0, np.linalg.norm(p-TIP2)-.02), max(0, np.linalg.norm(c)-.03)); k = sm(.03, .13, d)
    return float(k*(1-.92*sm(-.10, .12, p[1])*sm(.62, .50, abs(p[0]))))
HEAT = "(v>=0)*(26*exp(-3.2*max(v,0))+7.5*exp(-.62*max(v,0)))"
def m_edge():
    """깨진 단면: 속으로 갈수록 벌겋게 달아 있다가 식는다"""
    t = T("균열단면"); x = X(t); p = t.n("NewGeometry").outputs["Position"]; X_, Y_, Z_ = t.xyz(t.attr("rest", "Vector")); dx, dy = x.sub(X_, H[0]), x.sub(Y_, H[1]); r = t.math("SQRT", x.add(x.mul(dx, dx), x.mul(dy, dy))); n = t.noise(p, 9., 4, .65); h = t.n("Value"); prop(h.outputs[0].driver_add("default_value").driver, "충격", HEAT); k = x.mul(h.outputs[0], t.math("EXPONENT", x.mul(r, -2.3)), t.mr(n, .32, .60, .06, 1.), t.mr(Z_, -.001, -.022, .10, 1.)); t.set(Base_Color=t.mix(n, (.018,.017,.016), (.060,.056,.050)), Roughness=.9, Emission_Color=t.mix(t.mr(k, .5, 8.), (1.,.050,.004), (1.,.30,.05)), Emission_Strength=k); return t.m
def crack(col):
    rng = np.random.default_rng(11); S, C, B = cells(rng); fl = bpy.data.objects["바닥"]; X0 = np.array([v.co[:2] for v in fl.data.vertices]); lo, hi = X0.min(0), X0.max(0); mat = fl.data.materials[0]
    o_ = [V((*p, 0)) for p in ((lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1]))]; hb = [V((*(p+H[:2]), 0)) for p in B]; tr = tessellate_polygon([o_, hb]); al = o_+hb; me = bpy.data.meshes.new("바닥"); F = [(a, b, c) if (al[b]-al[a]).cross(al[c]-al[a]).z > 0 else (a, c, b) for a, b, c in tr]; me.from_pydata([tuple(v) for v in al], [], F); me.materials.append(mat); fl.data = me
    P, Q, F, G_ = [], [], [], []; TH = .055
    for c, L in zip(S, C):
        n = len(L); i0 = len(P); d = np.linalg.norm(c); k = calm(c); c3 = np.array([*c, 0]); g = .0035+.0125*math.exp(-d/.42); sz = np.sqrt(((L-c)**2).sum(1)).mean(); s = 1-g/max(sz, .02); u = c/d if d > .01 else np.array([1., 0]); ax = V((-u[1], u[0], 0)); tl = -math.radians(max(0, rng.normal(9.5, 3.5)))*math.exp(-((d-.26)/.30)**2)*k; R = np.array(M.Rotation(tl, 3, ax) @ M.Rotation(math.radians(rng.normal(0, 3.2))*k*math.exp(-d/.6), 3, V((u[0], u[1], 0)))); lz = (.026*math.exp(-((d-.22)/.24)**2)*rng.uniform(.5, 1.3)+rng.normal(0, .0035)*math.exp(-d/.7))*k; sh = u*.012*math.exp(-d/.3)*k
        for w, z in ((1., 0.), (.93, -TH)):
            for p in L: a = np.array([*(c+(p-c)*w), z]); P.append(a+H); Q.append(c3+R@((a-c3)*[s, s, 1])+[sh[0], sh[1], lz]+H)
        F.append(tuple(range(i0, i0+n))); F += [(i0+j, i0+n+j, i0+n+(j+1) % n, i0+(j+1) % n) for j in range(n)]; G_ += [d]*(2*n)
    P, Q, G_ = np.array(P), np.array(Q), np.array(G_); me = bpy.data.meshes.new("돌판조각"); me.from_pydata(P.tolist(), [], F); me.materials.append(mat); me.materials.append(m_edge()); me.polygons.foreach_set("material_index", [0 if len(f) != 4 or f[1]-f[0] == 1 else 1 for f in F]); o = bpy.data.objects.new("돌판조각", me); col.objects.link(o); vattr(me, "rest", P); o.shape_key_add(name="기본", from_mix=False)
    for i, (a, b) in enumerate(((0, .24), (.24, .54), (.54, .80), (.80, 9))): m = (G_ >= a) & (G_ < b); k = o.shape_key_add(name=f"깨짐{i}", from_mix=False); k.data.foreach_set("co", np.where(m[:, None], Q, P).astype(np.float32).ravel()); k.slider_max = 2.; k.value = 0; dl = (0, .035, .085, .14)[i]; prop(k.driver_add("value").driver, "충격", f"min(max((v-{dl})*16,0),1)*(1+{(.9, .7, .5, .3)[i]}*exp(-max(v-{dl},0)*7)*cos(max(v-{dl},0)*18))")
    t = T("균열빛"); x = X(t); p = t.n("TexCoord").outputs["Object"]; X_, Y_, Z_ = t.xyz(p); r = t.math("SQRT", x.add(x.mul(X_, X_), x.mul(Y_, Y_))); n = t.noise(p, 7., 4, .65); h = t.n("Value"); prop(h.outputs[0].driver_add("default_value").driver, "충격", HEAT); k = x.mul(h.outputs[0], t.math("EXPONENT", x.mul(r, -2.6)), t.mr(n, .30, .62, .10, 1.)); t.set(Base_Color=(.010,.008,.007), Roughness=1., Emission_Color=t.mix(t.mr(k, .5, 9.), (1.,.055,.004), (1.,.32,.055)), Emission_Strength=k); a = np.linspace(0, 2*math.pi, 33)[:-1]; me = bpy.data.meshes.new("균열속"); me.from_pydata([(1.45*math.cos(q), 1.45*math.sin(q), 0) for q in a], [], [tuple(range(32))]); me.materials.append(t.m); q = bpy.data.objects.new("균열속", me); col.objects.link(q); q.location = (H[0], H[1], -.058); q.visible_shadow = False
    print("INS 균열 조각", len(S), "점", len(P)); return o
# ---- 알갱이 ----
def shapes(col):
    """돌 파편 네 가지, 불티 알, 먼지 판. 원본은 숨겨 둔다"""
    lib = bpy.data.collections.new("힘_재료"); rk = bpy.data.collections.new("힘_돌파편"); rng = np.random.default_rng(3); st = bpy.data.materials["돌단"]; import bmesh
    for i in range(5):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.); s = rng.uniform(.55, 1.15, 3); N = [V(rng.normal(0, 1, 3)).normalized() for _ in range(9)]; D = rng.uniform(.45, .8, 9)
        for v in bm.verts:
            for n, d in zip(N, D): e = v.co.dot(n)-d; v.co -= n*max(e, 0)
            v.co = V(np.array(v.co)*s)
        me = bpy.data.meshes.new(f"돌파편{i}"); bm.to_mesh(me); bm.free(); me.materials.append(st); rk.objects.link(bpy.data.objects.new(f"돌파편{i}", me))
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.); me = bpy.data.meshes.new("불티알"); bm.to_mesh(me); bm.free(); me.materials.append(m_ember("불티_힘", (1., .06, .004), (1., .40, .10), 24.)); em = bpy.data.objects.new("불티알", me)
    def card(n, m): me = bpy.data.meshes.new(n); me.from_pydata([(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)], [], [(0, 1, 2, 3)]); me.uv_layers.new(name="UVMap").data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1]); me.materials.append(m); return bpy.data.objects.new(n, me)
    return rk, em, card("먼지판", m_puff("먼지", (.46, .39, .32), None, 1.5)), card("연기판", m_puff("검은연기", (.030, .027, .028), ((1., .10, .010), .55)))
def only_cam(o): [setattr(o, "visible_"+k, False) for k in ("diffuse", "glossy", "transmission", "shadow", "volume_scatter")]; return o
def chips(col, rk):
    """깨진 돌이 튀어 올랐다가 한 번 튕기고 바닥에 남는다"""
    n = 210; r = np.random.default_rng(5); a = r.uniform(0, 2*math.pi, n); d = r.uniform(.02, .34, n); s = np.clip(r.lognormal(-4.55, .66, n), .0030, .036); hv = r.uniform(.35, 2.0, n)*(.010/s)**.18; vz = r.uniform(.8, 3.1, n)*(.010/s)**.22; w = r.normal(0, 1, (n, 3)); w /= np.linalg.norm(w, axis=1, keepdims=True)
    with GN("돌파편", np.stack([H[0]+d*np.cos(a), H[1]+d*np.sin(a), 0*a+.006], 1), col, vh=np.stack([hv*np.cos(a), hv*np.sin(a), 0*a], 1), vz=vz, sz=s, ax=w, sp=r.uniform(6, 22, n)) as g:
        t = val("충격"); vz, s, vh = at("vz"), at("sz"), at("vh", "FLOAT_VECTOR"); tl = vz*(2/9.81); t1 = mn(mxx(t, 0.), tl); t2 = mn(mxx(t-tl, 0.), tl*.34); z = vz*t1-t1*t1*4.905+vz*.34*t2-t2*t2*4.905+s*.35; p = E(nd("GeometryNodeInputPosition").outputs[0])+vh*(t1+t2*.45); p = p+xyz(0., 0., z); q = nd("FunctionNodeAxisAngleToRotation"); put(q.inputs[0], at("ax", "FLOAT_VECTOR")); put(q.inputs[1], at("sp")*(t1+t2*.5)+at("sz")*400.); o = g.go(p, rk, s, E(q.outputs[0]), t)
    o.visible_shadow = True; return o
def burst(col, em, name, key, pos, dr, sp, n, v0, life, seed, g=1.1, k=2.4, size=-6.2, floor=False, r0=.02):
    """한 점에서 불티가 터져 나와 공기에 느려지며 식는다. 빠를 때는 줄기로 늘어난다"""
    r = np.random.default_rng(seed); d = np.array(dr, float); q = r.normal(0, 1, (n, 3)); q /= np.linalg.norm(q, axis=1, keepdims=True); u = d+q*sp; u /= np.linalg.norm(u, axis=1, keepdims=True); sp_ = v0*r.uniform(.22, 1., n)**1.3
    with GN(name, np.array(pos)+q*r0, col, vl=u*sp_[:, None], sz=np.clip(r.lognormal(size, .45, n), .0008, .0050), lf=life*r.uniform(.35, 1., n), ph=r.uniform(0, 6.28, n)) as G_:
        t = val(key); tt = mxx(t, 0.); dec = ex(tt*-k); vl, ph, lf = at("vl", "FLOAT_VECTOR"), at("ph"), at("lf"); p = E(nd("GeometryNodeInputPosition").outputs[0])+vl*((1.-dec)*(1/k)); wb = xyz(sn(tt*5.+ph), sn(tt*4.3+ph*1.7), sn(tt*3.1+ph*2.3))*(tt*.085); p = p+wb+xyz(0., 0., tt*tt*(-.5*g))
        if floor: x, y, z = sep(p); p = xyz(x, y, mxx(z, .004))
        h = mxx(1.-tt/lf, 0.); s = at("sz")*f_("POWER", h, .5); ln = 1.+v_("LENGTH", vl)*dec*7.; G_.go(p, em, xyz(s, s, s*ln), align(vl), t*h, True, (("ht", h),))
    return only_cam(G_.o)
def dust(col, cd):
    """충격파에 밀려 나가는 먼지 고리와 가운데서 솟는 기둥"""
    n, m = 58, 14; r = np.random.default_rng(8); a = np.r_[np.arange(n)/n*2*math.pi+r.normal(0, .09, n), r.uniform(0, 6.28, m)]; sp = np.r_[r.uniform(1.5, 3.1, n), r.uniform(.10, .45, m)]; up = np.r_[r.uniform(.04, .34, n), r.uniform(.35, 1.15, m)]
    with GN("충격먼지", np.stack([H[0]+.10*np.cos(a), H[1]+.10*np.sin(a), 0*a+.07], 1), col, vl=np.stack([sp*np.cos(a), sp*np.sin(a), up], 1), sz=np.r_[r.uniform(.34, .72, n), r.uniform(.28, .60, m)], fs=r.uniform(0, 9, n+m), de=np.r_[r.uniform(.45, 1., n), r.uniform(.30, .65, m)]) as g:
        t = val("충격"); tt = mxx(t, 0.); p = E(nd("GeometryNodeInputPosition").outputs[0])+at("vl", "FLOAT_VECTOR")*((1.-ex(tt*-2.3))*(1/2.3)); s = at("sz")*(.30+(1.-ex(tt*-2.0))*1.05); fa = mn(tt*14., 1.)*ex(tt*-1.25)*at("de"); g.go(p, cd, s, tocam(p, at("fs")), t, True, (("fa", fa), ("ft", tt)))
    return only_cam(g.o)
def catmull(P, n):
    """프레임마다 잰 자리를 잇는 매끄러운 곡선: 한 프레임을 n칸으로"""
    P = np.asarray(P, float); Q = np.concatenate([P[:1]*2-P[1:2], P, P[-1:]*2-P[-2:-1]]); u = (np.arange(n)/n)[:, None]; return np.concatenate([.5*(2*Q[i]+(Q[i+1]-Q[i-1])*u+(2*Q[i-1]-5*Q[i]+4*Q[i+1]-Q[i+2])*u**2+(3*Q[i]-Q[i-1]-3*Q[i+1]+Q[i+2])*u**3) for i in range(1, len(Q)-2)]+[P[-1:]])
def trail(col, em, A, B, t0):
    """지팡이 끝이 휩쓴 면에 남는 불길. A, B: 안쪽·바깥쪽 끝이 프레임마다 지나간 자리, t0: 첫 프레임의 시각(초)"""
    m = 10; A, B = catmull(A, m), catmull(B, m); n, R_ = len(A), 9; tm = t0+np.arange(n)/m/30.; sp = np.linalg.norm(np.gradient((A+B)/2, axis=0), axis=1)*m*30; ln = np.r_[0, np.cumsum(np.linalg.norm(np.diff(B, axis=0), axis=1))]; w = np.linspace(0, 1, R_); P = A[:, None]*(1-w)[None, :, None]+B[:, None]*w[None, :, None]; k = np.arange(n-1)[:, None]*R_+np.arange(R_-1)[None]
    me = bpy.data.meshes.new("베기불길"); me.from_pydata(P.reshape(-1, 3).tolist(), [], np.stack([k, k+1, k+R_+1, k+R_], -1).reshape(-1, 4).tolist()); fattr(me, "tm", np.repeat(tm, R_)); fattr(me, "w", np.tile(w, n)); fattr(me, "ln", np.repeat(ln, R_)); fattr(me, "fast", np.repeat(sm(3.5, 11., sp), R_))
    t = T("베기불길"); x = X(t); q = t.n("Value"); prop(q.outputs[0].driver_add("default_value").driver, "베임"); age = x.sub(q.outputs[0], t.attr("tm")); on = t.math("GREATER_THAN", age, 0.); ag = t.math("MAXIMUM", age, 0.); w_ = t.attr("w"); cb = t.n("CombineXYZ"); t.l(x.mul(t.attr("ln"), 1.6), cb.inputs[0]); t.l(x.add(x.mul(w_, 4.2), x.mul(ag, -2.2)), cb.inputs[1]); t.l(x.mul(ag, 2.6), cb.inputs[2]); nz = t.noise(cb.outputs[0], 2.1, 5, .62, .8)
    bd = x.mul(t.mr(w_, 0., .45), t.mr(w_, 1., .90)); bite = t.mr(x.sub(nz, x.mul(ag, .85)), .30, .56); k_ = x.mul(on, t.attr("fast"), bd, bite, t.math("EXPONENT", x.mul(ag, -7.5)), 30.); e = t.n("Emission"); t.put(e.inputs[0], t.mix(t.mr(k_, .5, 14.), (1., .075, .006), (1., .52, .17))); t.put(e.inputs[1], k_); tp = t.n("BsdfTransparent"); ad = t.n("AddShader"); t.t.nodes.remove(t.b); t.l(tp.outputs[0], ad.inputs[0]); t.l(e.outputs[0], ad.inputs[1]); t.l(ad.outputs[0], t.out.inputs[0]); t.m.surface_render_method = "BLENDED"; me.materials.append(t.m); o = bpy.data.objects.new("베기불길", me); col.objects.link(o); only_cam(o); o.visible_glossy = True
    r = np.random.default_rng(41); f = sm(3.5, 11., sp); f = f/f.sum(); i = r.choice(n-1, 300, p=(f[:-1]/f[:-1].sum())); u = r.uniform(.35, 1., 300)[:, None]; p0 = A[i]*(1-u)+B[i]*u; vv = np.gradient(B, axis=0)[i]*m*30*r.uniform(.05, .34, 300)[:, None]+r.normal(0, .42, (300, 3))
    with GN("베기불티", p0, col, vl=vv, tb=tm[i], sz=np.clip(r.lognormal(-6.3, .45, 300), .0008, .0048), lf=r.uniform(.35, 1.15, 300), ph=r.uniform(0, 6.28, 300)) as g:
        t = val("베임")-at("tb"); tt = mxx(t, 0.); dec = ex(tt*-2.6); vl, ph = at("vl", "FLOAT_VECTOR"), at("ph"); p = E(nd("GeometryNodeInputPosition").outputs[0])+vl*((1.-dec)*(1/2.6))+xyz(sn(tt*5.+ph), sn(tt*4.3+ph*1.7), sn(tt*3.1+ph*2.3))*(tt*.085)+xyz(0., 0., tt*tt*-.45); h = mxx(1.-tt/at("lf"), 0.); s = at("sz")*f_("POWER", h, .5); ln_ = 1.+v_("LENGTH", vl)*dec*7.; g.go(p, em, xyz(s, s, s*ln_), align(vl), t*h, True, (("ht", h),))
    only_cam(g.o)
def struck(col, p, src):
    """어둠 속에서 날아온 푸른 빛줄기가 갑옷에 부딪혀 부서진다"""
    import bmesh; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.); me = bpy.data.meshes.new("푸른불티알"); bm.to_mesh(me); bm.free(); me.materials.append(m_ember("푸른불티", (.10, .32, 1.), (.62, .85, 1.), 30.)); e2 = bpy.data.objects.new("푸른불티알", me); d = np.array(src, float)-p; L_ = np.linalg.norm(d); d /= L_
    burst(col, e2, "피격불티", "피격", p, d*.30+np.array([.55, 0, .62]), .60, 170, 6.4, .80, 35, g=3.4, k=3.6, size=-6.55, r0=.035); burst(col, e2, "피격불티2", "피격", p, d*.8+np.array([-.25, 0, -.2]), .9, 90, 2.6, 1.1, 36, g=3.0, k=2.6, size=-6.75, r0=.04); a = 10; w = np.linspace(0, 1, 15); rr = .016*np.sin(np.pi*np.clip(w, .02, .98)**.45); q = V(d.tolist()).to_track_quat("Z", "Y").to_matrix(); th = np.arange(a)/a*2*math.pi; P = [np.array(q@V((r_*math.cos(h), r_*math.sin(h), z*1.15))) for z, r_ in zip(w, rr) for h in th]
    me = bpy.data.meshes.new("푸른빛줄기"); me.from_pydata([v.tolist() for v in P], [], [(i*a+j, i*a+(j+1) % a, (i+1)*a+(j+1) % a, (i+1)*a+j) for i in range(14) for j in range(a)]); fattr(me, "w", np.repeat(w, a)); t = T("푸른빛줄기"); x = X(t); e = t.n("Emission"); e.inputs[0].default_value = (.22, .52, 1., 1); t.put(e.inputs[1], x.mul(60., t.mr(t.attr("w"), 1., .0))); t.t.nodes.remove(t.b); t.l(e.outputs[0], t.out.inputs[0]); me.materials.append(t.m); o = bpy.data.objects.new("푸른빛줄기", me); col.objects.link(o); only_cam(o); o.visible_glossy = True
    for i in range(3): prop(o.driver_add("location", i).driver, "피격", f"{p[i]:.4f}+{d[i]*30:.4f}*min(max(-v,0),.24)"); prop(o.driver_add("scale", i).driver, "피격", "v>-.24 and v<=.001")
    for n, off, e in (("피격빛", d*.16, "(v>=0)*(95*exp(-11*max(v,0))+6*exp(-2.2*max(v,0)))"),): l = bpy.data.lights.new(n, "POINT"); l.color = (.30, .58, 1.); l.shadow_soft_size = .05; q = bpy.data.objects.new(n, l); col.objects.link(q); q.location = (p+off).tolist(); prop(l.driver_add("energy").driver, "피격", e)
def court(col, par):
    """왕좌에 앉았을 때만 켜지는 조명: 불빛 쪽은 따뜻하게, 반대편 윤곽은 달빛으로"""
    for n, p, g, c, e, z in (("옥좌빛", (-2.4, 3.2, 2.9), (0, 6.6, 1.5), (1., .62, .34), 170., .8), ("옥좌윤곽", (2.6, 6.8, 3.6), (0, 6.7, 1.7), (.50, .66, 1.), 150., .7)):
        for w in (0, 1): l = bpy.data.lights.new(("창_" if w else "")+n, "AREA"); l.shape = "DISK"; l.size = z; l.color = c; l.use_shadow = not w; o = bpy.data.objects.new(l.name, l); (bpy.data.collections["화면용조명"] if w else col).objects.link(o); o.location = p; o.rotation_euler = (V(g)-V(p)).to_track_quat("-Z", "Y").to_euler(); o.parent = par; o.hide_render = bool(w); o.hide_viewport = not w; prop(l.driver_add("energy").driver, "옥좌", f"{e*(.8 if w else 1.)}*v")
def grasp(col, em, sk, r):
    """손안으로 소용돌이치며 빨려드는 불티와 연기. 왼손 뼈에 붙어 다닌다"""
    rg = np.random.default_rng(21); q = lambda n: (lambda v: v/np.linalg.norm(v, axis=1, keepdims=True))(rg.normal(0, 1, (n, 3))*[1., .7, 1.]); out = []
    def swirl(pw, tw):
        f = f_("FRACT", secs()*at("fq")+at("ph")); v = nd("ShaderNodeVectorRotate", rotation_type="AXIS_ANGLE"); put(v.inputs["Vector"], at("dr", "FLOAT_VECTOR")); v.inputs["Axis"].default_value = (.25, -.94, -.22); put(v.inputs["Angle"], f*tw); return f, E(v.outputs[0])*(at("rd")*f_("POWER", 1.-f, pw)+.012)
    n = 190
    with GN("손불티", np.zeros((n, 3)), col, dr=q(n), rd=rg.uniform(.10, .46, n), fq=rg.uniform(.7, 1.7, n), ph=rg.uniform(0, 1, n), sz=np.clip(rg.lognormal(-6.35, .42, n), .0008, .0036)) as g: k = val("기운"); f, p = swirl(1.25, 3.4); h = mn(f*4., 1.)*(f*.8+.2); s = at("sz")*k*mn(f*6., 1.); g.go(p, em, s, None, k-.02, True, (("ht", h),))
    out.append(only_cam(g.o)); n = 16
    with GN("손연기", np.zeros((n, 3)), col, dr=q(n), rd=rg.uniform(.10, .30, n), fq=rg.uniform(.30, .62, n), ph=rg.uniform(0, 1, n), sz=rg.uniform(.20, .38, n), fs=rg.uniform(0, 9, n)) as g: k = val("기운"); f, p = swirl(1.1, 2.6); g.go(p, sk, at("sz")*(1.15-f*.85), tocam(p, at("fs")+f*2.), k-.02, True, (("fa", k*sn(f*math.pi)*.62), ("ft", secs()), ("ht", f)))
    out.append(only_cam(g.o)); la = bpy.data.lights.new("손빛", "POINT"); la.color = (1., .27, .06); la.shadow_soft_size = .035; lo = bpy.data.objects.new("손빛", la); col.objects.link(lo); d = la.driver_add("energy").driver; prop(d, "기운", "7.5*v*v"); out.append(lo)
    bpy.context.view_layer.update(); hb = r.matrix_world@r.pose.bones["Hand.L"].matrix
    for o in out: o.parent = r; o.parent_type = "BONE"; o.parent_bone = "Hand.L"; o.matrix_parent_inverse = M.Identity(4); b = r.pose.bones["Hand.L"]; o.matrix_basis = (r.matrix_world@b.matrix@M.Translation((0, b.length, 0))).inverted()@M.Translation(PALM)
    return out
PALM = (.392, -.895, 1.640)
def arcs(col, pos):
    """지팡이 끝에서 튀는 전기 줄기: 프레임마다 모양이 바뀐다"""
    n = 11; r = np.random.default_rng(4); d = r.normal(0, 1, (n, 3)); d[:, 2] = np.abs(d[:, 2])*.7-.2; d /= np.linalg.norm(d, axis=1, keepdims=True); L = r.uniform(.16, .46, n); K = 18; u = np.linspace(0, 1, K); P = (np.array(pos)+d[:, None]*(L[:, None]*u)[..., None]).reshape(-1, 3); me = bpy.data.meshes.new("전기줄기"); me.from_pydata(P.tolist(), [(i*K+j, i*K+j+1) for i in range(n) for j in range(K-1)], []); fattr(me, "u", np.tile(u, n)); fattr(me, "id_", np.repeat(np.arange(n), K)); fattr(me, "L", np.repeat(L, K)); o = bpy.data.objects.new("전기줄기", me); col.objects.link(o); g = bpy.data.node_groups.new("힘_전기줄기", "GeometryNodeTree"); [g.interface.new_socket("Geometry", in_out=q, socket_type="NodeSocketGeometry") for q in ("INPUT", "OUTPUT")]; E.g = g; i, out = nd("NodeGroupInput"), nd("NodeGroupOutput")
    t = val("폭발"); fr = f_("FLOOR", E(nd("GeometryNodeInputSceneTime").outputs["Frame"])*.5); u_, id__ = at("u"), at("id_"); p = E(nd("GeometryNodeInputPosition").outputs[0]); env = f_("POWER", u_, .6)*at("L")
    def nz(sc_, k): q = nd("ShaderNodeTexNoise", noise_dimensions="4D"); put(q.inputs["Vector"], p*sc_+xyz(id__*3.7, 0., 0.)); put(q.inputs["W"], fr*1.37+k); q.inputs["Scale"].default_value = 1.; q.inputs["Detail"].default_value = 3.; q.inputs["Roughness"].default_value = .7; return E(q.outputs[1])-E((.5, .5, .5))
    sp = nd("GeometryNodeSetPosition"); put(sp.inputs[0], E(i.outputs[0])); put(sp.inputs["Offset"], (nz(9., 0.)*1.0+nz(34., 9.)*.30)*env); wn = nd("ShaderNodeTexWhiteNoise", noise_dimensions="2D"); put(wn.inputs["Vector"], xyz(id__, fr, 0.)); on = f_("LESS_THAN", E(wn.outputs[0]), ex(mxx(t, 0.)*-1.7)*.80)*f_("GREATER_THAN", t, 0.)
    dl = nd("GeometryNodeDeleteGeometry", domain="POINT"); put(dl.inputs[0], E(sp.outputs[0])); put(dl.inputs[1], 1.-on); mc = nd("GeometryNodeMeshToCurve"); put(mc.inputs[0], E(dl.outputs[0])); pr = nd("GeometryNodeCurvePrimitiveCircle"); pr.inputs["Resolution"].default_value = 5; pr.inputs["Radius"].default_value = 1.; cm = nd("GeometryNodeCurveToMesh"); put(cm.inputs[0], E(mc.outputs[0])); put(cm.inputs["Profile Curve"], E(pr.outputs[0])); put(cm.inputs["Scale"], (1.12-u_)*.0021); mt = nd("GeometryNodeSetMaterial"); t2 = T("전기"); e = t2.n("Emission"); e.inputs[0].default_value = (1., .50, .20, 1); e.inputs[1].default_value = 34.; t2.t.nodes.remove(t2.b); t2.l(e.outputs[0], t2.out.inputs[0]); mt.inputs["Material"].default_value = t2.m; me.materials.append(t2.m); put(mt.inputs[0], E(cm.outputs[0])); put(out.inputs[0], E(mt.outputs[0])); m = o.modifiers.new("힘", "NODES"); m.node_group = g; return only_cam(o)
def bolt(col, par, name, x0, x1, seed, rule):
    """큰 창 너머 번개 줄기. 번쩍일 때만 나타난다"""
    r = np.random.default_rng(seed); Vt, Ft = [], []
    def seg(P, w):
        P = np.array(P); k = len(Vt); m = len(P)
        for j, p in enumerate(P): d = P[min(j+1, m-1)]-P[max(j-1, 0)]; s = np.array([-d[1], d[0]])/max(np.linalg.norm(d), 1e-9)*w*(1-.75*j/(m-1)); Vt.extend([(p[0]-s[0], 0, p[1]-s[1]), (p[0]+s[0], 0, p[1]+s[1])])
        Ft.extend([(k+2*j, k+2*j+1, k+2*j+3, k+2*j+2) for j in range(m-1)])
    def path(a, b, n, am):
        P = [np.array(a, float), np.array(b, float)]
        for _ in range(n): Q = []; [Q.extend([p, (p+q)/2+r.normal(0, am, 2)*np.linalg.norm(q-p)]) for p, q in zip(P, P[1:])]; P = Q+[P[-1]]
        return P
    A = path((x0, 12.3), (x1, 2.0), 6, .11); seg(A, .035); [seg(path(A[i], np.array(A[i])+np.array([r.choice((-1, 1))*r.uniform(.5, 1.5), -r.uniform(.8, 2.2)]), 4, .12), .014) for i in r.integers(8, 48, 6)]
    me = bpy.data.meshes.new(name); me.from_pydata(Vt, [], Ft); t = bpy.data.materials.get("번개빛")
    if not t: q = T("번개빛"); e = q.n("Emission"); e.inputs[0].default_value = (.62, .80, 1., 1); e.inputs[1].default_value = 26.; q.t.nodes.remove(q.b); q.l(e.outputs[0], q.out.inputs[0]); t = q.m
    me.materials.append(t); o = bpy.data.objects.new(name, me); col.objects.link(o); o.location = (0, 12.02, 0); o.parent = par; [prop(o.driver_add("scale", i).driver, "번개", rule) for i in range(3)]; return only_cam(o)
def flash(col):
    """번개: 유리창과 달빛·창빛이 함께 번쩍인다"""
    for m in [m for m in bpy.data.materials if m.name.startswith("유리_")]:
        nt = m.node_tree; k = 5.5 if "그늘" not in m.name else 9.
        for e in [n for n in nt.nodes if n.type == "EMISSION" and n.inputs[1].links and n.inputs[0].links]: s = e.inputs[1].links[0].from_socket; q = nt.nodes.new("ShaderNodeMath"); q.operation = "MULTIPLY"; q.name = "번개"; nt.links.new(s, q.inputs[0]); nt.links.new(q.outputs[0], e.inputs[1]); prop(q.inputs[1].driver_add("default_value").driver, "번개", f"1+{k}*v")
    for n, k in (("달빛", 5.), ("큰창빛", 9.), ("달윤곽R", 1.5), ("바닥빛", 2.2)):
        for o in (bpy.data.objects.get(n), bpy.data.objects.get("창_"+n)):
            if o: prop(o.data.driver_add("energy").driver, "번개", f"{o.data.energy:.4f}*(1+{k}*v)")
def make(sc, r, view):
    """view(프레임): 전체보기의 그 프레임으로 옮긴다. 자리를 재서 효과를 앉힌다"""
    RIG[0] = r; col = bpy.data.collections.new("효과"); sc.collection.children.link(col); rk, em, cd, sk = shapes(col); crack(col); chips(col, rk); dust(col, cd)
    head = lambda: np.array((r.matrix_world@r.pose.bones["Hand.R"].matrix@r.data.bones["Hand.R"].matrix_local.inverted())@V(bpy.data.objects["불씨빛"].location))
    view("내려찍기", HIT); burst(col, em, "충격불티", "충격", H+[0, 0, .02], (0, 0, 1.), .95, 210, 4.2, 1.5, 31, g=3.2, k=1.9, floor=True)
    view("치켜들기", SURGE); p1 = head(); burst(col, em, "폭발불티", "폭발", p1, (0, 0, .25), 1.6, 260, 3.4, 1.7, 32, g=.9, k=2.6, r0=.05); arcs(col, p1)
    view("겨누기", SHOT); a = np.array(r.matrix_world@r.pose.bones["Hand.R"].head); p2 = head(); d = p2-a; d /= np.linalg.norm(d); burst(col, em, "발사불티", "발사", p2, d, .30, 230, 6.5, 1.3, 33, g=1.2, k=2.2, r0=.04)
    view("손뻗기", GRAB); q = r.matrix_world@r.pose.bones["Hand.L"].matrix; p3 = np.array(q@V((0, r.pose.bones["Hand.L"].length*.62, 0))); burst(col, em, "움켜쥠불티", "움켜쥠", p3, (0, -.55, .10), 1.1, 130, 2.7, 1.2, 34, g=.8, k=2.8, size=-6.75, r0=.075); view("손뻗기", 52); grasp(col, em, sk, r)
    for n, e, c, rad_, p in (("충격빛", "(v>=0)*(70*exp(-9*max(v,0))+7*exp(-1.1*max(v,0)))", (1., .33, .08), .09, H+[0, 0, .16]), ("움켜쥠빛", "(v>=0)*26*exp(-6*max(v,0))", (1., .30, .07), .04, p3+[0, -.05, .02])): l = bpy.data.lights.new(n, "POINT"); l.color = c; l.shadow_soft_size = rad_; o = bpy.data.objects.new(n, l); col.objects.link(o); o.location = p.tolist(); prop(l.driver_add("energy").driver, n[:-1], e)
    hm = lambda: np.array(r.matrix_world@r.pose.bones["Hand.R"].matrix@r.data.bones["Hand.R"].matrix_local.inverted()); e0 = np.array(bpy.data.objects["불씨빛"].location); u0 = e0-np.array(r.matrix_world@r.data.bones["Hand.R"].head_local); u0 /= np.linalg.norm(u0); A_, B_ = [], []
    for f in range(14, 50): view("베기", f); h_ = hm(); A_.append(h_[:3, :3]@(e0-u0*.17)+h_[:3, 3]); B_.append(h_[:3, :3]@(e0+u0*.17)+h_[:3, 3])
    trail(col, em, A_, B_, (14-CUT)/30.); view("피격", HURT); c_ = r.matrix_world@r.pose.bones["Chest"].matrix@r.data.bones["Chest"].matrix_local.inverted(); struck(col, np.array(c_@V((.105, -.345, 1.405))), (1.9, -6.5, 1.9)); court(col, bpy.data.objects["왕좌흐름"])
    E2 = bpy.data.objects["왕좌흐름"]; bolt(col, E2, "번개L", -2.1, -1.0, 2, "v>.62"); bolt(col, E2, "번개R", 2.2, 1.3, 6, "v>.42 and v<.80"); flash(col); print("INS 효과 자리 폭발", p1.round(3), "발사", p2.round(3), "방향", d.round(2), "움켜쥠", p3.round(3)); return col
