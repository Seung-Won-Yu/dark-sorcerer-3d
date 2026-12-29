from face import *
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
