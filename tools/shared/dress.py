from face import *
def m_fabric(name, warp, weft, thread, motif=None, silk=(.2,.02,.03), hem=.0, rough=.88, sheen=.35, tint=(1,1,1), depth=.00055, wear=.35, gap=(.002,.002,.002), var=.35):
    """실 한 올씩 교차하는 능직(2/2 twill). 무늬는 실 단위로 끊어 실제 직조처럼"""
    t = T(name); uv = t.n("UVMap").outputs[0]; u, v, _ = t.xyz(uv); wb = t.noise(uv, 14, 3); u = t.math("ADD", u, t.math("MULTIPLY", wb, .0035)); v = t.math("ADD", v, t.math("MULTIPLY", t.noise(uv, 11, 3), .0035)); U = t.math("DIVIDE", u, thread); Vv = t.math("DIVIDE", v, thread)
    fu, fv = t.math("FRACT", U), t.math("FRACT", Vv); iu, iv = t.math("FLOOR", U), t.math("FLOOR", Vv); mo = 0.
    if motif:
        cx = t.math("MULTIPLY", iu, thread/motif); cy = t.math("MULTIPLY", iv, thread/motif); row = t.math("FLOOR", cy); cx = t.math("ADD", cx, t.math("MULTIPLY", row, .5)); qx = t.math("SUBTRACT", t.math("FRACT", cx), .5); qy = t.math("SUBTRACT", t.math("FRACT", cy), .5)
        ln = lambda a, b: t.math("SQRT", t.math("ADD", t.math("POWER", t.math("SUBTRACT", qx, a), 2.), t.math("POWER", t.math("SUBTRACT", qy, b), 2.))); cres = t.math("MULTIPLY", t.math("LESS_THAN", ln(0, 0), .30), t.math("GREATER_THAN", ln(0, .11), .235)); dot = t.math("LESS_THAN", ln(0, .10), .055)
        an = t.math("ARCTAN2", qy, qx); ray = t.math("MULTIPLY", t.math("GREATER_THAN", t.math("COSINE", t.math("MULTIPLY", an, 12.)), .55), t.math("MULTIPLY", t.math("GREATER_THAN", ln(0, 0), .345), t.math("LESS_THAN", ln(0, 0), .425))); mo = t.math("MAXIMUM", t.math("MAXIMUM", cres, dot), ray)
    tw = t.math("ADD", iu, iv) if not motif else t.math("ADD", iu, t.math("MULTIPLY", iv, t.mixf(mo, 1., -1.))); par = t.math("LESS_THAN", t.math("FLOORED_MODULO", tw, 4.), 2.)
    arc = lambda f: t.math("SQRT", t.math("MAXIMUM", t.math("SUBTRACT", 1., t.math("POWER", t.math("SUBTRACT", t.math("MULTIPLY", f, 2.), 1.), 2.)), .0)); h = t.mixf(par, arc(fv), arc(fu)); c2 = t.n("CombineXYZ"); t.l(iu, c2.inputs[0]); t.l(iv, c2.inputs[1]); wn = t.n("TexWhiteNoise"); t.l(c2.outputs[0], wn.inputs[0]); rn = wn.outputs["Value"]
    c = t.mix(par, weft, warp)
    if motif: c = t.mix(mo, c, t.mix(par, tuple(q*.7 for q in silk), silk))
    c = t.mix(t.math("MULTIPLY", rn, var), c, tuple(q*.45 for q in warp)); c = t.mix(t.mr(h, .55, .0, 0, .8), c, gap); c = t.mix(t.math("MULTIPLY", t.mr(t.noise(uv, 5, 7, .65), .50, .75), wear), c, tuple(min(1, q*2.1+.012) for q in warp))
    if hem:
        e = t.attr("edge"); st = t.math("MULTIPLY", t.math("LESS_THAN", t.math("ABSOLUTE", t.math("SUBTRACT", e, hem)), .0009), t.math("LESS_THAN", t.math("FRACT", t.math("DIVIDE", u, .0062)), .62)); h = t.math("ADD", h, t.math("ADD", t.math("MULTIPLY", t.mr(e, hem+.0012, hem-.0006), 1.6), t.math("MULTIPLY", st, 1.2))); c = t.mix(st, c, (.30,.20,.10))
    fib = t.noise(uv, 1500, 3, .7); h2 = t.math("ADD", h, t.math("MULTIPLY", fib, .55)); t.set(Base_Color=c, Roughness=t.mixf(mo, rough, .52) if motif else rough, Sheen_Weight=sheen, Sheen_Roughness=.45, Sheen_Tint=(*tint, 1.), Specular_IOR_Level=.28, Normal=t.bump(h2, depth, .9)); return t
def m_gold():
    t = T("고금"); p = t.n("TexCoord").outputs["Object"]; n = t.noise(p, 90, 6, .65); ao = t.n("AmbientOcclusion", samples=6); ao.inputs["Distance"].default_value = .006; d = t.math("MULTIPLY", t.mr(ao.outputs["AO"], .95, .5), .85, clamp=True); d = t.math("MAXIMUM", d, t.mr(n, .56, .74, 0, .7))
    t.set(Base_Color=t.mix(d, (.690,.430,.170), (.110,.060,.026)), Metallic=1., Roughness=t.mixf(d, t.mr(n, .3, .7, .20, .38), .58), Normal=t.bump(t.math("ADD", t.noise(p, 260, 4), t.math("MULTIPLY", t.voro(p, 330), .8)), .00022, .8))
def m_hair(name, col, r=.26):
    t = T(name); h = t.n("BsdfHairPrincipled"); h.parametrization = "COLOR"; rn = t.n("HairInfo").outputs["Random"]; t.l(t.mix(rn, tuple(c*.62 for c in col), tuple(min(1, c*1.18) for c in col)), h.inputs["Color"])
    for k, v in {"Roughness": r, "Radial Roughness": .42, "Random Roughness": .25}.items():
        if k in h.inputs: h.inputs[k].default_value = v
    t.l(h.outputs[0], t.out.inputs[0])
def wrap(name, a, nu, nv, mat, wu, wv, thick, sub=1):
    fc = [(i*nu+j, (i+1)*nu+j, (i+1)*nu+(j+1)%nu, i*nu+(j+1)%nu) for i in range(nv-1) for j in range(nu)]; me = bpy.data.meshes.new(name); me.from_pydata(a.tolist(), [], fc); me.polygons.foreach_set("use_smooth", [True]*len(fc)); uv = me.uv_layers.new(name="UVMap")
    q = np.array([[(j/nu*wu, i/(nv-1)*wv), (j/nu*wu, (i+1)/(nv-1)*wv), ((j+1)/nu*wu, (i+1)/(nv-1)*wv), ((j+1)/nu*wu, i/(nv-1)*wv)] for i in range(nv-1) for j in range(nu)], np.float32); uv.data.foreach_set("uv", q.ravel())
    e = np.repeat(np.minimum(np.arange(nv), nv-1-np.arange(nv))/(nv-1)*wv, nu); fattr(me, "edge", e); o = link(name, me, mat); m = o.modifiers.new("부드럽게", "SMOOTH"); m.factor = .5; m.iterations = 2; m = o.modifiers.new("세분", "SUBSURF"); m.levels = m.render_levels = sub; m = o.modifiers.new("두께", "SOLIDIFY"); m.thickness = thick; m.offset = 0; m = o.modifiers.new("끝단", "BEVEL"); m.width = thick*.42; m.segments = 2; m.limit_method = "ANGLE"; m.angle_limit = rad(60); return o
def curves(name, P, rad0, mat, taper=True):
    """P: (가닥, 점, 3)"""
    N, K, _ = P.shape; h = bpy.data.hair_curves.new(name); h.add_curves([K]*N); h.attributes["position"].data.foreach_set("vector", P.astype(np.float32).ravel()); t = np.linspace(0, 1, K); r = (rad0*(1-.75*t**3) if taper else np.full(K, rad0)); at = h.attributes.get("radius") or h.attributes.new("radius", "FLOAT", "POINT"); at.data.foreach_set("value", np.tile(r, N).astype(np.float32)); h.materials.append(bpy.data.materials[mat]); o = bpy.data.objects.new(name, h); bpy.context.scene.collection.objects.link(o); return o
def sample(me, rest, ok, n, rng):
    """면적 비례로 표면 점 뽑기 → (rest 좌표, 법선)"""
    me.calc_loop_triangles(); T_ = np.empty(len(me.loop_triangles)*3, int); me.loop_triangles.foreach_get("vertices", T_); T_ = T_.reshape(-1, 3); a, b, c = (rest[T_[:, i]] for i in range(3)); T_ = T_[ok((a+b+c)/3)]; a, b, c = (rest[T_[:, i]] for i in range(3)); nn = np.cross(b-a, c-a); ar = np.linalg.norm(nn, axis=1); k = rng.choice(len(T_), n, p=ar/ar.sum()); r1 = np.sqrt(rng.random(n))[:, None]; r2 = rng.random(n)[:, None]
    return a[k]*(1-r1)+b[k]*r1*(1-r2)+c[k]*r1*r2, nn[k]/ar[k][:, None], T_[k]
def hairline(y): return np.interp(y, [-.13,-.100,-.075,-.055,-.040,-.028,.0,.030,.055,.080,.10], [1.650,1.640,1.632,1.610,1.594,1.584,1.590,1.556,1.522,1.505,1.50])
def hair(me, rest, colliders, n_g=1700, n_c=64000, K=46, L=.44):
    rng = np.random.default_rng(5); ok = lambda c: (c[:, 2] > hairline(c[:, 1])+.003*np.sin(c[:, 0]*400)) & ~((np.abs(c[:, 0]) > .0775) & (c[:, 2] < 1.625)) & (c[:, 2] > 1.49)
    g, gn, _ = sample(me, rest, ok, n_g, rng); HR = np.array(HEAD_ROT); w = deform(g, False); wn = gn @ HR.T; sd = np.sign(g[:, 0]+1e-6); ax = np.abs(g[:, 0]); top = ss(1.625, 1.665, g[:, 2]); fr = ss(-.03, -.09, g[:, 1])
    flow = np.stack([g[:, 0]*2.4+.015*sd, np.full(n_g, .95), .20*top+.32*fr-.62*(1-top)*(1-.6*fr)], 1) @ HR.T; fwd = (rng.random(n_g) < np.where((g[:, 1] < .045) & (g[:, 2] < 1.64), .55, .10)); fall = np.stack([sd*np.where(fwd, .09, .0)+rng.normal(0, .045, n_g), np.where(fwd, -.14, .10)+rng.normal(0, .04, n_g), np.full(n_g, -1.)], 1)
    d = wn*(.30+.18*fr)[:, None]+flow; d /= np.linalg.norm(d, axis=1)[:, None]; p = w.copy(); lay = .0025+.0085*rng.random(n_g)**1.4+.0035*top; path = [p.copy()]; ds = L*rng.uniform(.80, 1.08, n_g)/(K-1); trans = np.where(fwd, .30, .36)*L/.44
    for k in range(1, K):
        s = k/(K-1); b = ss(trans*.45, trans*1.15, np.full(n_g, s))[:, None]; des = flow/np.linalg.norm(flow, axis=1)[:, None]*(1-b)+fall/np.linalg.norm(fall, axis=1)[:, None]*b; d = d*.74+des*.26; d /= np.linalg.norm(d, axis=1)[:, None]; p = p+d*ds[:, None]; of = lay*min(1, k/5)
        for i in range(n_g):
            q = V(p[i])
            for t in colliders:
                h = t.find_nearest(q, .05)
                if h[0] is None: continue
                e = (q-h[0]).dot(h[1]); lim = of[i]
                if e < lim: q = q+h[1]*(lim-e); dn = V(d[i]).dot(h[1]); d[i] = np.array(V(d[i])-h[1]*min(0, dn))
            p[i] = q
        path.append(p.copy())
    G = np.stack(path, 1); G[:, 1:-1] = .25*G[:, :-2]+.5*G[:, 1:-1]+.25*G[:, 2:]
    c, cn, _ = sample(me, rest, ok, n_c, rng); cw = deform(c, False); from mathutils.kdtree import KDTree; kd = KDTree(n_g); [kd.insert(w[i], i) for i in range(n_g)]; kd.balance(); I = np.zeros((n_c, 3), int); D = np.zeros((n_c, 3))
    for i in range(n_c):
        for j, (_, a, dd) in enumerate(kd.find_n(cw[i], 3)): I[i, j] = a; D[i, j] = dd
    ww = 1/(D+.0015)**1.5; ww /= ww.sum(1)[:, None]; same = np.linalg.norm(G[I[:, :1], -1]-G[I, -1], axis=2) < .05; ww *= same; ww /= ww.sum(1)[:, None]; off = G-G[:, :1]; t = np.linspace(0, 1, K)[None, :, None]; C = cw[:, None]+(off[I]*ww[:, :, None, None]).sum(1); cl = (.50+.45*rng.random(n_c))[:, None, None]*np.clip(t*2.2, 0, 1)**.8; near = G[I[:, 0]]; C = C*(1-cl)+(near+(C-near)*.16)*cl
    ph = rng.random((n_c, 3))*6.28; fq = rng.uniform(3, 9, (n_c, 3)); fly = np.where(rng.random(n_c) < .05, 6., 1.)[:, None, None]; C += np.sin(t*fq[:, None]*3.+ph[:, None])*.0011*t**.8*fly; lk = rng.random((n_g, 3))*6.28; C += np.sin(t*15+lk[I[:, 0]][:, None])*.0036*t**1.4; C += cn[:, None] @ HR.T*0; print("머리카락", C.shape); return curves("은발", C, 4.6e-5, "은발")
def lashes(H0):
    rng = random.Random(2); P = []
    for sg, c in ((1, EYE["L"]), (-1, EYE["R"])):
        for up, n, l in ((1, 120, .0082), (-1, 70, .0046)):
            for i in range(n):
                u = -1+2*(i+rng.random())/n; x = c.x+.0128*u; z = c.z-.0008; hit = None
                for k in range(70):
                    z += up*.00015; h = H0.ray_cast(V((x, -.3, z)), V((0,1,0)))
                    if h[0] is not None and (h[0]-c).length > ER-.0004 and h[0].y < c.y+.004: hit = h[0]; break
                if hit is None: continue
                ln = l*(1-.45*abs(u))*rng.uniform(.75,1.1); d = V((u*.55+rng.uniform(-.12,.12), -1, .15*up)).normalized(); q = [hit+V((0,.0004,0))+d*ln*t+V((0,0,up*ln*.75*t*t)) for t in (0,.25,.5,.75,1)]; P.append(q)
    P = np.array(P); K = P.shape; P = deform(P.reshape(-1, 3), False).reshape(K); curves("속눈썹", P, 4.5e-5, "속눈썹")
def stubble(me, rest, beard, n=9000):
    rng = np.random.default_rng(1); a, nn, tri = sample(me, rest, lambda c: (c[:, 2] > 1.40) & (c[:, 2] < 1.56) & (c[:, 1] < .03), n*3, rng); b = beard[tri].mean(1); k = rng.random(len(b)) < b*.9; a, nn = a[k], nn[k]; d = nn*.8+np.array([0,-.15,-.75])+rng.normal(0,.22,nn.shape); d /= np.linalg.norm(d, axis=1)[:, None]; l = rng.uniform(.0008,.0026,len(a))[:, None, None]; t = np.linspace(0,1,4)[None, :, None]; P = a[:, None]+d[:, None]*l*t; s = P.shape; curves("수염", deform(P.reshape(-1,3), False).reshape(s), 3.6e-5, "수염"); print("수염", len(a))
def fuzz(o, n, mat, l=(.002,.007), seed=0):
    rng = np.random.default_rng(seed); dg = bpy.context.evaluated_depsgraph_get(); m = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); a, nn, _ = sample(m, co(m).astype(float), lambda c: (c[:, 2] > 1.12) & (c[:, 1] < .12), n, rng); d = nn*.55+rng.normal(0,.6,nn.shape); d /= np.linalg.norm(d, axis=1)[:, None]; e = d+rng.normal(0,.7,d.shape); L = rng.uniform(*l, n)[:, None, None]*np.where(rng.random(n) < .06, 1.9, 1)[:, None, None]; t = np.linspace(0,1,5)[None, :, None]; curves(o.name+"_보풀", a[:, None]+(d[:, None]*t+e[:, None]*.5*t*t)*L, 1.5e-5, mat, False); bpy.data.meshes.remove(m)
def tube(P, r, n=10, closed=False):
    P = [V(p) for p in P]; bm = bmesh.new(); g = []; up = V((.1,.2,.97)); N = len(P)
    for i, p in enumerate(P):
        t = (P[(i+1)%N] if closed else P[min(i+1,N-1)])-(P[i-1] if closed else P[max(i-1,0)]); t.normalize(); x = (up-t*up.dot(t)).normalized(); up = x; y = t.cross(x); q = r[i] if hasattr(r, "__len__") else r; g.append([bm.verts.new(p+(x*math.cos(2*math.pi*j/n)+y*math.sin(2*math.pi*j/n))*q) for j in range(n)])
    for i in range(N if closed else N-1):
        for j in range(n): bm.faces.new((g[i][j], g[i][(j+1)%n], g[(i+1)%N][(j+1)%n], g[(i+1)%N][j]))
    if not closed: bm.faces.new(g[0][::-1]); bm.faces.new(g[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
def add(bms, name, mat, m=None):
    me = bpy.data.meshes.new(name); out = bmesh.new(); tmp = bpy.data.meshes.new("t")
    for b in bms: b.to_mesh(tmp); out.from_mesh(tmp); b.free()
    bpy.data.meshes.remove(tmp)
    for f in out.faces: f.smooth = True
    out.to_mesh(me); out.free(); o = link(name, me, mat)
    if m: o.matrix_world = m
    return o
def crown():
    """가는 후광 관: 뒤통수를 감싸는 고리 + 바늘 햇살"""
    c = V((0,.046,1.610)); r = .118; tilt = M.Translation(c) @ M.Rotation(rad(-9), 4, "X"); f = lambda a, q, y=0: tilt @ V((q*math.sin(a), y, q*math.cos(a))); A = [rad(a) for a in np.linspace(-118, 118, 90)]; b = [tube([f(a, r) for a in A], .0019), tube([f(a, r+.0085) for a in A], .0012), tube([f(a, r+.0042+.0022*math.sin(a*46), -.0004) for a in np.linspace(rad(-117), rad(117), 420)], .0007, 6)]
    for k in range(-9, 10):
        a = rad(k*11.6); L = (.118 if k == 0 else .086 if k % 3 == 0 else .058 if k % 3 in (1,) else .044)*(1-.028*abs(k)); b.append(tube([f(a, r+.008+L*t) for t in (0,.06,.12,.2,.5,.8,1)], [.0017,.0026,.0017,.0020,.0014,.0007,.0002], 8)); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=.0030); bm.transform(M.Translation(f(a, r+.0045))); b.append(bm)
    for s in (1, -1): b.append(tube([f(s*rad(118), r), V((s*.092,.020,1.553)), V((s*.086,-.005,1.560))], .0017))
    add(b, "후광관", "고금", head_mat())
def hooks(cloth_t):
    """목 두르개를 여미는 초승달 고리"""
    b = []
    for i in range(5):
        x = .030+.021*i; z = 1.392-.036*i; h = cloth_t.ray_cast(V((x,-.6,z)), V((0,1,0)))
        if h[0] is None: continue
        n = h[1] if h[1].y < 0 else -h[1]; n = (n+V((0,-1.2,0))).normalized(); m = M.Translation(h[0]+n*.0035) @ n.to_track_quat("-Y","Z").to_matrix().to_4x4() @ M.Rotation(rad(-38), 4, "Y"); q = tube([m @ V((.0105*math.sin(a), 0, .0105*math.cos(a))) for a in np.linspace(rad(-128), rad(128), 30)], [.0022*math.cos(a/rad(128)*1.35)**.7+.0003 for a in np.linspace(rad(-128), rad(128), 30)], 10); b.append(q); s = bmesh.new(); bmesh.ops.create_uvsphere(s, u_segments=14, v_segments=8, radius=.0034); s.transform(m @ M.Translation((0,.001,-.0035))); b.append(s); b.append(tube([m @ V((-.0105,.002,-.004)), m @ V((0,.0005,-.0040)), m @ V((.0105,.002,-.004))], .0009, 8))
    if b: add(b, "초승달고리", "고금")
