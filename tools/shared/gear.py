"""장갑·부츠·바지·허리띠·지팡이·코트 조립"""
from dress import *
import dress, face as FC, mathutils.bvhtree
from rigpose import *
def fcs(me): return np.array([tuple(p.vertices) for p in me.polygons])
def grid_uv(nu, nv, wu, wv, closed):
    n = nu if closed else nu-1; q = lambda j, i: (j/(nu if closed else nu-1)*wu, i/(nv-1)*wv); return np.array([c for i in range(nv-1) for j in range(n) for c in (q(j,i), q(j,i+1), q(j+1,i+1), q(j+1,i))], np.float32)
def cloth_obj(name, v, f, uv, mats, thick, sub=1, edge=None, sm=2):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(v).tolist(), [], np.asarray(f).tolist()); me.polygons.foreach_set("use_smooth", [True]*len(f)); l = me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv", np.asarray(uv, np.float32).ravel()); fattr(me, "edge", edge if edge is not None else np.full(len(v), 9.)); o = link(name, me); [me.materials.append(bpy.data.materials[m]) for m in mats]
    if sm: m = o.modifiers.new("부드럽게", "SMOOTH"); m.factor = .5; m.iterations = sm
    m = o.modifiers.new("세분", "SUBSURF"); m.levels = m.render_levels = sub; m = o.modifiers.new("두께", "SOLIDIFY"); m.thickness = thick; m.offset = 0; m.material_offset = len(mats)-1; m.material_offset_rim = 0; return o
def metric_uv(me):
    """몸 모델의 UV를 실제 길이(m) 단위로"""
    uv = np.empty(len(me.loops)*2, np.float32); me.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2); f = fcs(me); p = co(me); q = uv.reshape(-1, 4, 2); a3 = np.linalg.norm(np.cross(p[f[:,2]]-p[f[:,0]], p[f[:,3]]-p[f[:,1]]), axis=1)/2; d1 = q[:,2]-q[:,0]; d2 = q[:,3]-q[:,1]; a2 = np.abs(d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0])/2; return uv*math.sqrt(np.median(a3/np.maximum(a2, 1e-12)))
def lap(p, f, n, w=.5, fix=None):
    e = np.unique(np.sort(np.concatenate([f[:,[0,1]], f[:,[1,2]], f[:,[2,3]], f[:,[3,0]]]), 1), axis=0); dg = np.maximum(np.bincount(e.ravel(), minlength=len(p)), 1)[:, None]
    for _ in range(n):
        a = np.stack([np.bincount(e[:,0], p[e[:,1], k], len(p))+np.bincount(e[:,1], p[e[:,0], k], len(p)) for k in range(3)], 1); q = p+(a/dg-p)*w
        if fix is not None: q[fix] = p[fix]
        p = q
    return p
def nrm(p, f): n = np.cross(p[f[:,2]]-p[f[:,0]], p[f[:,3]]-p[f[:,1]]); a = np.stack([sum(np.bincount(f[:,i], n[:,k], len(p)) for i in range(4)) for k in range(3)], 1); return a/(np.linalg.norm(a, axis=1)[:, None]+1e-12)
def crop(me, keep, *arrs):
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep[v.index]], context="VERTS"); bm.to_mesh(me); bm.free(); return [a[keep] if len(a) == len(keep) else a for a in arrs]
def rim(f, p, pick=max):
    """열린 가장자리 고리(순서대로)"""
    from collections import Counter, defaultdict
    c = Counter(tuple(sorted((int(q[i]), int(q[(i+1)%4])))) for q in f for i in range(4)); nb = defaultdict(list)
    for (a, b), k in c.items():
        if k == 1: nb[a].append(b); nb[b].append(a)
    L = []; seen = set()
    for s in list(nb):
        if s in seen: continue
        lp = [s]; seen.add(s)
        while True:
            n = [x for x in nb[lp[-1]] if x not in seen]
            if not n: break
            lp.append(n[0]); seen.add(n[0])
        L.append(lp)
    return [p[l] for l in L if len(l) > 12]
def m_leather(name, col, r=(.36,.56), grain=430, tint=2.6):
    t = T(name); p = t.attr("rest", "Vector"); g = t.n("NewGeometry").outputs["Pointiness"]; w = t.noise(p, 26, 6, .62); n = t.noise(p, 9, 4); wr = t.mr(g, .505, .56); cr = t.mr(g, .495, .44)
    c = t.mix(t.mr(n, .3, .7), col, tuple(q*.62 for q in col)); c = t.mix(t.math("MULTIPLY", wr, t.mr(w, .40, .62, .15, .85)), c, tuple(q*tint+.012 for q in col)); c = t.mix(t.math("MULTIPLY", cr, .7), c, (.003,.0025,.002)); c = t.mix(t.mr(w, .60, .78, 0, .35), c, tuple(q*1.9+.008 for q in col))
    v1 = t.mr(t.voro(p, grain, "DISTANCE_TO_EDGE"), 0, .10); fold = t.math("ABSOLUTE", t.math("SUBTRACT", t.noise(t.vm(p, (55, 55, 150)), 1., 4, .6, 1.2), .5)); fold = t.mr(fold, 0, .07); h = t.math("ADD", t.math("MULTIPLY", v1, .35), t.math("ADD", t.math("MULTIPLY", fold, .9), t.math("MULTIPLY", w, .6)))
    t.set(Base_Color=c, Roughness=t.math("ADD", t.mr(w, .3, .7, *r), t.math("MULTIPLY", wr, -.06)), Specular_IOR_Level=.5, Coat_Weight=.12, Coat_Roughness=.35, Normal=t.bump(h, .00034, .8))
def leather_obj(name, p, f, rest, mat, thick=.0018, uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata(p.tolist(), [], np.asarray(f).tolist()); me.polygons.foreach_set("use_smooth", [True]*len(f)); vattr(me, "rest", rest); o = link(name, me, mat); q = o.modifiers.new("두께", "SOLIDIFY"); q.thickness = thick; q.offset = -1; q = o.modifiers.new("모서리", "BEVEL"); q.width = thick*.4; q.segments = 2; q.limit_method = "ANGLE"; q.angle_limit = rad(55); return o
def gloves(o):
    a = evaluated(o, 3, False); rest = co(a).astype(float); me = evaluated(o, 3, True); p = co(me).astype(float); d = J["wrist"]-J["elbow"]; L = np.linalg.norm(d); q = rest.copy(); q[:,0] = np.abs(q[:,0]); t = (q-J["elbow"])@(d/L)
    for s in (1, -1):
        k = (rest[:,0]*s > .25) & (t > .60*L) & (rest[:,2] < 1.02); m = me.copy(); pp, rr, tt = crop(m, k, p, rest, t); f = fcs(m); pp = lap(pp, f, 16); c = ss(.93*L, .60*L, tt); n = nrm(pp, f); wr = .0007*np.sin(tt*520+3*np.sin(rr[:,0]*160+rr[:,1]*90))*np.exp(-((tt-.97*L)/.022)**2); pp = pp+n*(.0014+.0225*c**1.1+wr)[:, None]
        leather_obj("장갑"+("L" if s > 0 else "R"), pp, f, rr, "가죽_장갑"); ls = max(rim(f, pp), key=len); ls = np.array([ls[i] for i in range(0, len(ls), 2)]); add([tube(ls, .0021, 8, True)], "장갑테"+("L" if s > 0 else "R"), "고금")
def ring_r(T_, z, cx, cy, n=160, tilt=(0,0), rmax=.6, sg=2.5):
    r = []
    for i in range(n):
        a = 2*math.pi*i/n; d = V((math.cos(a), math.sin(a), 0)); zz = z+tilt[0]*d.x+tilt[1]*d.y; hs = [t.ray_cast(V((cx,cy,zz))+d*rmax, -d) for t in T_]; h = [rmax-q[3] for q in hs if q[0] is not None]; r.append(max(h) if h else np.nan)
    r = np.array(r); ok = ~np.isnan(r); r = np.interp(np.arange(n), np.arange(n)[ok], r[ok]); k = np.exp(-.5*(np.arange(-12,13)/sg)**2); k /= k.sum(); mx = np.array([max(r[(i+j)%n] for j in (-2,-1,0,1,2)) for i in range(n)]); return np.array([sum(k[j+12]*mx[(i+j)%n] for j in range(-12,13)) for i in range(n)])
def band(name, T_, z, h, cx, cy, mat, off=.002, thick=.0036, tilt=(0,0), n=160, rmax=.6):
    r = np.maximum(ring_r(T_, z-h*.42, cx, cy, n, tilt, rmax), ring_r(T_, z+h*.42, cx, cy, n, tilt, rmax))+off; a = np.arange(n)*2*math.pi/n; v = []; e = []
    for i, k in enumerate((-.5,-.42,-.2,0,.2,.42,.5)):
        for j in range(n): c, s = math.cos(a[j]), math.sin(a[j]); rr = r[j]+.0008*math.cos(k*math.pi); v.append((cx+rr*c, cy+rr*s, z+h*k+tilt[0]*c+tilt[1]*s)); e.append((r[j]*a[j], 0, h*k))
    f = np.array([(i*n+j, i*n+(j+1)%n, (i+1)*n+(j+1)%n, (i+1)*n+j) for i in range(6) for j in range(n)]); o = leather_obj(name, np.array(v), f, np.array(v), mat, thick); o.modifiers["두께"].offset = 1; return lambda ang: V((cx+(r[int(ang/360*n)%n]+thick)*math.cos(rad(ang)), cy+(r[int(ang/360*n)%n]+thick)*math.sin(rad(ang)), z+tilt[0]*math.cos(rad(ang))+tilt[1]*math.sin(rad(ang))))
def ribbon(name, T_, pts, w, mat, off=.0015, thick=.0022, taper=False):
    P = [V((x, 0, z)) for x, z in pts]; Q = []
    for a, b in zip(P[:-1], P[1:]): n = max(1, int((b-a).length/.006)); Q += [a.lerp(b, i/n) for i in range(n)]
    Q.append(P[-1]); v = []; rs = []
    for i, q in enumerate(Q):
        t = (Q[min(i+1,len(Q)-1)]-Q[max(i-1,0)]).normalized(); s = V((-t.z, 0, t.x)); ww = w*(1 if not taper else min(1, (len(Q)-1-i)/6*.8+.2)); ys = []
        for k in (-.5,-.25,0,.25,.5): c = q+s*ww*k; hs = [T1.ray_cast(V((c.x,-1.2,c.z)), V((0,1,0))) for T1 in T_]; h = [x[0].y for x in hs if x[0] is not None]; ys.append(min(h) if h else -.13)
        m = min(ys); [v.append((q.x+s.x*ww*k, (y*.45+m*.55)-off, q.z+s.z*ww*k)) or rs.append((ww*k, 0, i*.006)) for k, y in zip((-.5,-.25,0,.25,.5), ys)]
    v = np.array(v); 
    for _ in range(3): u = v.reshape(-1,5,3); u[1:-1] = u[1:-1]*.5+(u[:-2]+u[2:])*.25; v = u.reshape(-1,3)
    f = np.array([(i*5+j, i*5+j+1, (i+1)*5+j+1, (i+1)*5+j) for i in range(len(Q)-1) for j in range(4)]); n = nrm(v, f)
    if n[:,1].mean() > 0: f = f[:, ::-1]
    o = leather_obj(name, v, f, v, mat, thick); o.modifiers["두께"].offset = 1; return v.reshape(-1,5,3)
def crescent(m, r, t, a0=-130, a1=130, n=40): return tube([m @ V((r*math.sin(a), 0, r*math.cos(a))) for a in np.linspace(rad(a0), rad(a1), n)], [t*max(0, math.cos((i/(n-1)*2-1)*1.42))**.75+t*.10 for i in range(n)], 12)
def sph(r, loc, s=(1,1,1), u=20, v=12): b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=u, v_segments=v, radius=r); b.transform(M.LocRotScale(V(loc), None, V(s))); return b
def lathe(prof, loc=(0,0,0), n=32):
    bm = bmesh.new(); g = [[bm.verts.new((r*math.cos(2*math.pi*j/n), r*math.sin(2*math.pi*j/n), z)) for j in range(n)] for r, z in prof]
    for a, b in zip(g[:-1], g[1:]):
        for j in range(n): bm.faces.new((a[j], a[(j+1)%n], b[(j+1)%n], b[j]))
    bm.faces.new(g[0][::-1]); bm.faces.new(g[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.transform(M.Translation(V(loc))); return bm
def boots(o):
    a = evaluated(o, 2, False); rest = co(a).astype(float); me = evaluated(o, 2, True); p = co(me).astype(float); lo = 9; feet = []
    for s in (1, -1):
        sd = "L" if s > 0 else "R"; k = (rest[:,0]*s > 0) & (rest[:,2] < .415); m = me.copy(); crop(m, k); bm = bmesh.new(); bm.from_mesh(m); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bm.to_mesh(m); bm.free(); m.attributes.remove(m.attributes[".sculpt_face_set"]) if ".sculpt_face_set" in m.attributes else None
        t = link("t", m); q = t.modifiers.new("d", "DISPLACE"); q.strength = .0065; q.mid_level = 0; q = t.modifiers.new("r", "REMESH"); q.mode = "VOXEL"; q.voxel_size = .0040; q = t.modifiers.new("s", "SMOOTH"); q.iterations = 26; q.factor = .5; bpy.context.view_layer.update(); e = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(t)
        v = co(e).astype(float); f = fcs(e); n = nrm(v, f); z0 = v[:,2].min(); h = v[:,2]-z0; an = np.array([POSE[sd]["ankle"][0], POSE[sd]["ankle"][1]]); ph = np.arctan2(v[:,1]-an[1], v[:,0]-an[0]); wr = (np.sin(h*260+2.2*np.sin(ph*1.5)+1.1*np.sin(ph*3+h*60)))*np.exp(-((h-.135)/.045)**2)*.0030+np.sin(h*120+1.8*np.sin(ph*2))*.0014*ss(.14,.24,h)
        v = v+n*(.0035+.0045*ss(.12,.36,h)+wr)[:, None]; leather_obj("부츠"+sd, v, f, v, "가죽_부츠", .001).modifiers.clear(); feet.append((sd, v, z0, h)); lo = min(lo, z0)
    for sd, v, z0, h in feet:
        q = v[h < .030][:, :2]; c = (q.max(0)+q.min(0))/2; g = np.arctan2(*(q-c).T[::-1]); d = np.linalg.norm(q-c, axis=1); th = np.linspace(-math.pi, math.pi, 72, endpoint=False); rd_ = np.array([d[np.abs((g-t+math.pi)%(2*math.pi)-math.pi) < .06].max(initial=0) for t in th]); rd_ = np.where(rd_ > 0, rd_, np.roll(rd_, 1)); hl = c+np.stack([np.cos(th), np.sin(th)], 1)*rd_[:, None]; per = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([hl, hl[:1]]), axis=0), axis=1))]); u = np.linspace(0, per[-1], 90, endpoint=False); hh = np.vstack([hl, hl[:1]]); lp = np.stack([np.interp(u, per, hh[:,i]) for i in (0,1)], 1); lp = sum(np.roll(lp, k, 0) for k in range(-2,3))/5; dr = lp-c; lp = lp+dr/np.linalg.norm(dr, axis=1)[:, None]*-.0025; lp = sum(np.roll(lp, k, 0) for k in range(-3,4))/7
        bm = bmesh.new(); g = [[bm.verts.new((c[0]+(x-c[0])*k, c[1]+(y-c[1])*k, zz)) for x, y in lp] for zz, k in ((lo-.014,.985),(lo-.012,1.),(z0+.003,1.),(z0+.006,.985))]
        for A, C in zip(g[:-1], g[1:]):
            for j in range(90): bm.faces.new((A[j], A[(j+1)%90], C[(j+1)%90], C[j]))
        bm.faces.new(g[0][::-1]); bm.faces.new(g[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); add([bm], "밑창"+sd, "밑창"); fl = bpy.data.meshes["밑창"+sd]; [setattr(x, "use_smooth", False) for x in fl.polygons]
        T_ = [bvh(bpy.data.meshes["부츠"+sd])]
        for zz, w, tl in ((.120,.020,(.0,.018)), (.275,.022,(0,-.006)), (.355,.024,(0,.004))):
            cen = v[np.abs(h-zz) < .012].mean(0); at = band(f"부츠끈{sd}{zz}", T_, z0+zz, w, cen[0], cen[1], "가죽_띠", .0012, .0026, tl, 90, .16); b = at(-62 if sd == "L" else -118); d = (b-V((cen[0], cen[1], b.z))).normalized(); m = M.Translation(b+d*.001) @ d.to_track_quat("-Y","Z").to_matrix().to_4x4(); add([tube([m @ V((x*.0145, 0, y*w*.68)) for x, y in ((-1,-1),(1,-1),(1,1),(-1,1))], .0020, 8, True), tube([m @ V((-.0145,-.001,0)), m @ V((.012,-.002,0))], .0014, 8)], f"부츠버클{sd}{zz}", "고금")
    return lo-.014
def staff(floor):
    x, y, _ = POSE["R"]["grip"]; top = 1.86; R = np.random.default_rng(3); pr = []
    for z in np.linspace(floor+.05, top, 120): k = (z-floor)/(top-floor); pr.append((.0128+.0016*math.sin(k*9+1)*k+.0009*math.sin(k*41)+.0012*math.exp(-((z-1.42)/.02)**2)+.0014*math.exp(-((z-.62)/.025)**2), z))
    b = lathe(pr, (x,y,0), 28); add([b], "지팡이대", "흑단"); c = V((x, y, top+.128)); F_ = M.Translation(c) @ M.Rotation(rad(-14), 4, "Z")
    g = [lathe([(.0145,top-.12),(.0185,top-.114),(.0165,top-.105),(.0160,top-.060),(.0195,top-.052),(.0165,top-.042),(.0175,top-.01),(.0235,top+.004),(.0175,top+.018),(.0125,top+.034)], (x,y,0)), lathe([(.004,floor),(.0135,floor+.012),(.0165,floor+.05),(.0185,floor+.058),(.0150,floor+.066)], (x,y,0)), crescent(F_ @ M.Rotation(math.pi, 4, "Y"), .092, .0115, -140, 140, 60)]
    for s in (1, -1): g.append(tube([F_ @ V((s*.004,0,-.086)), F_ @ V((s*.020,0,-.062)), F_ @ V((s*.030,-.004,-.036)), F_ @ V((s*.0335,-.004,-.006))], [.0042,.0034,.0026,.0012], 10)); g.append(tube([F_ @ V((0,s*.004,-.086)), F_ @ V((0,s*.022,-.060)), F_ @ V((0,s*.033,-.030)), F_ @ V((0,s*.0335,-.002))], [.0042,.0034,.0026,.0012], 10))
    for z in (1.42, .62): g.append(lathe([(.0138,z-.012),(.0168,z-.009),(.0168,z+.009),(.0138,z+.012)], (x,y,0)))
    g.append(tube([V((x+.0162*math.cos(a), y+.0162*math.sin(a), z)) for a, z in zip(np.linspace(0, 26, 300), np.linspace(1.46, 1.70, 300))], .0011, 6)); add(g, "지팡이장식", "고금"); add([sph(.0325, c-V((0,0,.004)), (1,1,1), 40, 24)], "월장석", "월장석")
def m_misc():
    t = T("흑단"); p = t.n("TexCoord").outputs["Object"]; n = t.noise(t.vm(p, (90, 90, 5)), 1., 7, .62, .6); t.set(Base_Color=t.mix(t.mr(n, .35, .68), (.012,.008,.006), (.060,.036,.022)), Roughness=t.mr(n, .3, .7, .28, .50), Coat_Weight=.25, Coat_Roughness=.22, Normal=t.bump(n, .0005, .6))
    t = T("월장석"); p = t.n("TexCoord").outputs["Object"]; n = t.noise(p, 45, 5, .6, .8); t.set(Base_Color=t.mix(t.mr(n, .35, .7), (.60,.64,.74), (.34,.36,.52)), Roughness=.10, Subsurface_Weight=1., Subsurface_Scale=.02, Subsurface_Radius=(.6,.8,1.), Coat_Weight=1., Coat_Roughness=.03, Emission_Color=(.45,.55,1.), Emission_Strength=.22)
    t = T("밑창"); t.set(Base_Color=(.012,.010,.009), Roughness=.7)
    m_leather("가죽_장갑", (.024,.0165,.0125), (.38,.56), 760, 1.7); m_leather("가죽_부츠", (.030,.019,.013), (.32,.54), 520, 1.9); m_leather("가죽_띠", (.046,.022,.012), (.34,.52), 620, 1.5)
def dress_body(o):
    z = {k: np.load(os.path.join(HERE, f"sim_{k}.npz")) for k in ("coat","skirt","cloak","cowl")}
    a = evaluated(o, 1, False); p = co(a).astype(float); ax = np.abs(p[:,0]); d = J["wrist"]-J["elbow"]; L = np.linalg.norm(d); q = p.copy(); q[:,0] = ax; t = (q-J["elbow"])@(d/L); keep = ((ax < .215) & (p[:,2] > .930) & (p[:,2] < 1.456)) | ((ax >= .20) & (t < .97*L) & (p[:,2] > .85)); crop(a, keep); assert np.array_equal(fcs(a), z["coat"]["f"]); uv = metric_uv(a)
    ct = cloth_obj("코트", z["coat"]["v"], z["coat"]["f"], uv, ["코트직물"], .0024, 1, None, 1); nu, nv = z["skirt"]["n"]; J_, I_ = np.meshgrid(np.arange(nu), np.arange(nv)); e = np.minimum(np.minimum(J_, nu-1-J_)*1.6/nu, (nv-1-I_)*.735/nv).ravel(); sk = cloth_obj("코트자락", z["skirt"]["v"], z["skirt"]["f"], grid_uv(nu, nv, 1.6, .735, False), ["코트직물","안감"], .0026, 1, e)
    nu, nv = z["cloak"]["n"]; J_, I_ = np.meshgrid(np.arange(nu), np.arange(nv)); e = np.minimum(np.minimum(J_, nu-1-J_)*1.7/nu, (nv-1-I_)*1.58/nv).ravel(); cl = cloth_obj("망토", z["cloak"]["v"], z["cloak"]["f"], grid_uv(nu, nv, 1.7, 1.58, False), ["망토직물","안감"], .0032, 1, e); nu, nv = z["cowl"]["n"]; cw = wrap("두르개", z["cowl"]["v"], nu, nv, "두르개직물", 1.05, .30, .0034, 2)
    bpy.context.view_layer.update(); ev = lambda x: bvh(bpy.data.meshes.new_from_object(x.evaluated_get(bpy.context.evaluated_depsgraph_get()))); TC, TS, TL, TW = ev(ct), ev(sk), ev(cl), ev(cw)
    # 바지
    a = evaluated(o, 1, False); r0 = co(a).astype(float); m = evaluated(o, 1, True); p = co(m).astype(float); k = (r0[:,2] > .37) & (r0[:,2] < .96) & (np.abs(r0[:,0]) < .24); uv = None; m2 = m; pp, = crop(m2, k, p); f = fcs(m2); pp = lap(pp, f, 10); pp = pp+nrm(pp, f)*(.008+.002*np.sin(pp[:,2]*150+4*np.sin(pp[:,0]*40))[:, None]); cloth_obj("바지", pp, f, metric_uv(m2), ["코트직물"], .002, 1, None, 0)
    # 앞섶·단추·파이핑
    cr = z["coat"]["rest"]; fm = (np.abs(cr[z["coat"]["f"]][:, :, 0]) < .185).all(1); TT = mathutils.bvhtree.BVHTree.FromPolygons(z["coat"]["v"].astype(float).tolist(), z["coat"]["f"][fm].tolist())      # 소매를 뺀 몸통만
    v = ribbon("앞섶", [TT], [(.034,1.40),(.030,1.25),(.022,1.10),(.014,1.02)], .034, "앞섶띠", .0010, .0020); bt = []
    for i in range(6): zz = 1.375-.066*i; q = v[np.argmin(np.abs(v[:,2,2]-zz)), 2]; bt += [sph(.0072, (q[0], q[1]-.0035, q[2]), (1,.55,1)), tube([V((q[0]+.0078*math.cos(x), q[1]-.0025, q[2]+.0078*math.sin(x))) for x in np.linspace(0, 2*math.pi, 20, endpoint=False)], .0011, 6, True)]
    add(bt, "단추", "고금"); nu, nv = z["skirt"]["n"]; sv = z["skirt"]["v"].reshape(nv, nu, 3); pe = np.array([q_-(0, .0052, 0) for q_ in sv[2:, -1]]); pe[1:-1] = (pe[:-2]+pe[1:-1]*2+pe[2:])/4; add([tube([V(x) for x in pe], .0021, 8)], "자락파이핑", "고금"); nu, nv = z["cloak"]["n"]; cv = z["cloak"]["v"].reshape(nv, nu, 3); k0 = int(np.argmax(cv[:, 0, 2] < 1.335)); add([tube([V(x) for x in cv[k0:, 0]], .0030, 8), tube([V(x) for x in cv[-1, ::1]], .0026, 8), tube([V(x) for x in cv[6:, -1]], .0030, 8)], "망토선", "자수줄")
    # 허리띠
    at = band("허리띠", [TT, TS], 1.004, .046, 0, -.012, "가죽_띠", .0022, .0042, (0,-.006)); b2 = band("비낀띠", [TT, TS], .972, .022, 0, -.012, "가죽_부츠", .0075, .0032, (-.040,-.014)); q = at(-96); d = (q-V((0,-.012,q.z))).normalized(); m = M.Translation(q+d*.004) @ d.to_track_quat("-Y","Z").to_matrix().to_4x4(); add([crescent(m @ M.Rotation(rad(-90),4,"Y"), .036, .0062, -135, 135, 44), tube([m @ V((.0355*math.cos(x), .0012, .0355*math.sin(x))) for x in np.linspace(0,2*math.pi,48,endpoint=False)], .0022, 8, True), tube([m @ V((-.034,-.004,0)), m @ V((0,-.0055,0)), m @ V((.036,-.003,0))], [.0030,.0026,.0018], 10), sph(.0052, m @ V((-.034,-.004,0)))], "허리버클", "고금")
    v = ribbon("가슴띠", [TT], [(-.108,1.398),(-.068,1.300),(.022,1.150),(.128,1.022)], .034, "가죽_띠", .0022, .0030); q = V(v[int(len(v)*.52), 2]); t_ = V(v[int(len(v)*.52)+3, 2])-V(v[int(len(v)*.52)-3, 2]); t_.normalize(); y_ = V((0,1,0)); y_ = (y_-t_*y_.dot(t_)).normalized(); x_ = y_.cross(t_); m = M.Translation(q-y_*.0045) @ M((x_, y_, t_)).transposed().to_4x4()
    add([tube([m @ V((a*.0215, 0, b*.0145)) for a, b in ((-1,-1),(1,-1),(1,1),(-1,1))], .0024, 8, True), tube([m @ V((0,-.001,-.0145)), m @ V((0,-.0028,.0165))], .0017, 8)]+[sph(.0032, V(v[i, 2])-y_*.0032, (1,.6,1), 12, 8) for i in range(6, len(v)-3, 7) if abs(i-len(v)*.52) > 6], "가슴띠버클", "고금")
    ribbon("허리띠끝", [TS], [(-.052,.985),(-.058,.90),(-.056,.80),(-.060,.735)], .036, "가죽_띠", .0045, .0030, True); return dict(coat=TC, skirt=TS, cloak=TL, cowl=TW), cw, cl, ct
