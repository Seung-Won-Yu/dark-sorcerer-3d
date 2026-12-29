"""장갑·부츠·바지·허리띠·지팡이·코트 조립"""
from dress import *
import dress, face as FC, mathutils.bvhtree
from rigpose import *
def lap(p, f, n, w=.5, fix=None):
    e = np.unique(np.sort(np.concatenate([f[:,[0,1]], f[:,[1,2]], f[:,[2,3]], f[:,[3,0]]]), 1), axis=0); dg = np.maximum(np.bincount(e.ravel(), minlength=len(p)), 1)[:, None]
    for _ in range(n):
        a = np.stack([np.bincount(e[:,0], p[e[:,1], k], len(p))+np.bincount(e[:,1], p[e[:,0], k], len(p)) for k in range(3)], 1); q = p+(a/dg-p)*w
        if fix is not None: q[fix] = p[fix]
        p = q
    return p
def nrm(p, f): n = np.cross(p[f[:,2]]-p[f[:,0]], p[f[:,3]]-p[f[:,1]]); a = np.stack([sum(np.bincount(f[:,i], n[:,k], len(p)) for i in range(4)) for k in range(3)], 1); return a/(np.linalg.norm(a, axis=1)[:, None]+1e-12)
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
def crescent(m, r, t, a0=-130, a1=130, n=40): return tube([m @ V((r*math.sin(a), 0, r*math.cos(a))) for a in np.linspace(rad(a0), rad(a1), n)], [t*max(0, math.cos((i/(n-1)*2-1)*1.42))**.75+t*.10 for i in range(n)], 12)
def sph(r, loc, s=(1,1,1), u=20, v=12): b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=u, v_segments=v, radius=r); b.transform(M.LocRotScale(V(loc), None, V(s))); return b
def lathe(prof, loc=(0,0,0), n=32):
    bm = bmesh.new(); g = [[bm.verts.new((r*math.cos(2*math.pi*j/n), r*math.sin(2*math.pi*j/n), z)) for j in range(n)] for r, z in prof]
    for a, b in zip(g[:-1], g[1:]):
        for j in range(n): bm.faces.new((a[j], a[(j+1)%n], b[(j+1)%n], b[j]))
    bm.faces.new(g[0][::-1]); bm.faces.new(g[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.transform(M.Translation(V(loc))); return bm
def staff(floor):
    x, y, _ = POSE["R"]["grip"]; top = 1.86; R = np.random.default_rng(3); pr = []
    for z in np.linspace(floor+.05, top, 120): k = (z-floor)/(top-floor); pr.append((.0128+.0016*math.sin(k*9+1)*k+.0009*math.sin(k*41)+.0012*math.exp(-((z-1.42)/.02)**2)+.0014*math.exp(-((z-.62)/.025)**2), z))
    b = lathe(pr, (x,y,0), 28); add([b], "지팡이대", "흑단"); c = V((x, y, top+.128)); F_ = M.Translation(c) @ M.Rotation(rad(-14), 4, "Z")
    g = [lathe([(.0145,top-.12),(.0185,top-.114),(.0165,top-.105),(.0160,top-.060),(.0195,top-.052),(.0165,top-.042),(.0175,top-.01),(.0235,top+.004),(.0175,top+.018),(.0125,top+.034)], (x,y,0)), lathe([(.004,floor),(.0135,floor+.012),(.0165,floor+.05),(.0185,floor+.058),(.0150,floor+.066)], (x,y,0)), crescent(F_ @ M.Rotation(math.pi, 4, "Y"), .092, .0115, -140, 140, 60)]
    for s in (1, -1): g.append(tube([F_ @ V((s*.004,0,-.086)), F_ @ V((s*.020,0,-.062)), F_ @ V((s*.030,-.004,-.036)), F_ @ V((s*.0335,-.004,-.006))], [.0042,.0034,.0026,.0012], 10)); g.append(tube([F_ @ V((0,s*.004,-.086)), F_ @ V((0,s*.022,-.060)), F_ @ V((0,s*.033,-.030)), F_ @ V((0,s*.0335,-.002))], [.0042,.0034,.0026,.0012], 10))
    for z in (1.42, .62): g.append(lathe([(.0138,z-.012),(.0168,z-.009),(.0168,z+.009),(.0138,z+.012)], (x,y,0)))
    g.append(tube([V((x+.0162*math.cos(a), y+.0162*math.sin(a), z)) for a, z in zip(np.linspace(0, 26, 300), np.linspace(1.46, 1.70, 300))], .0011, 6)); add(g, "지팡이장식", "고금"); add([sph(.0325, c-V((0,0,.004)), (1,1,1), 40, 24)], "월장석", "월장석")
