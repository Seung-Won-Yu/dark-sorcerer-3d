from base import *
R0, Y0 = .085, -.015                                        # 가면 원통 좌표: s = 각도*R0
def m_skin():
    t = T("피부"); p = t.attr("rest", "Vector"); x, y, z = t.xyz(p); ax = t.math("ABSOLUTE", x)
    n1 = t.noise(p, 38, 6, .6); n2 = t.noise(p, 9, 4); n3 = t.noise(p, 260, 4, .6)
    c = t.mix(t.mr(n1, .35, .68), (.610,.410,.315), (.560,.350,.262)); c = t.mix(t.mr(n2, .45, .72, 0, .35), c, (.640,.450,.350))
    g = lambda u, v, w: t.math("EXPONENT", t.math("MULTIPLY", t.math("ADD", t.math("POWER", t.math("DIVIDE", u, w), 2.), t.math("POWER", t.math("DIVIDE", v, w), 2.)), -1.))
    ch = g(t.math("SUBTRACT", ax, .046), t.math("SUBTRACT", z, 1.533), .022); ns = g(x, t.math("SUBTRACT", z, 1.537), .013); ey = g(t.math("SUBTRACT", ax, .033), t.math("SUBTRACT", z, 1.570), .016)
    c = t.mix(t.math("MULTIPLY", t.math("ADD", ch, ns, clamp=True), .38), c, (.52,.215,.165)); c = t.mix(t.math("MULTIPLY", ey, .62), c, (.285,.120,.110))
    sp = t.mr(t.voro(p, 330), .16, .05); c = t.mix(t.math("MULTIPLY", sp, t.mr(t.noise(p, 30, 2), .52, .66, 0, .38)), c, (.23,.095,.055))
    lip = t.attr("lip"); c = t.mix(t.math("MULTIPLY", lip, t.mr(n1, .2, .8, .62, .92)), c, (.375,.165,.140))
    beard = t.attr("beard"); c = t.mix(t.math("MULTIPLY", beard, .20), c, (.200,.165,.155))
    r = t.mixf(t.mr(n2, .3, .7), .43, .54); r = t.mixf(lip, r, .33)
    t.set(Base_Color=c, Roughness=r, Subsurface_Weight=1., Subsurface_Scale=.0036, Subsurface_Radius=(1.,.32,.17), Specular_IOR_Level=.46, Coat_Weight=.06, Coat_Roughness=.28)
    pore = t.mr(t.voro(p, 1050), .0, .55); fine = t.voro(p, 620, "DISTANCE_TO_EDGE"); lipl = t.noise(t.vm(p, (1500, 300, 160)), 1., 3)
    h = t.math("ADD", t.math("MULTIPLY", pore, .55), t.math("ADD", t.math("MULTIPLY", t.mr(fine, 0, .12), .28), t.math("MULTIPLY", n3, .55))); h = t.mixf(lip, h, t.math("MULTIPLY", lipl, 1.6))
    t.set(Normal=t.bump(h, .00026, .85))
def _vm(s, v, sc): x = s.n("VectorMath", operation="MULTIPLY"); s.l(v, x.inputs[0]); x.inputs[1].default_value = sc; return x.outputs[0]
T.vm = _vm
def m_mask():
    t = T("도자기가면"); p = t.attr("rest", "Vector"); cr = t.attr("crack"); br = t.attr("broken"); bs = t.attr("back")
    w1 = t.noise(p, 260, 4, .6); w2 = t.noise(p, 70, 3); wob = t.math("MULTIPLY", t.math("SUBTRACT", w1, .5), 1.5); wd = t.mr(w2, .3, .7, .55, 1.25)
    gold = t.mr(t.math("ADD", cr, wob), t.math("ADD", wd, .22), wd); gold2 = t.mr(t.math("ADD", br, wob), 1.15, .75); gold = t.math("MAXIMUM", gold, gold2)
    base = t.mix(t.mr(t.noise(p, 22, 7, .65), .3, .72), (.640,.555,.425), (.530,.435,.310)); base = t.mix(t.mr(t.noise(p, 60, 8, .72), .55, .78, 0, .55), base, (.330,.235,.150))
    vd = t.voro(t.wob(p, 40, .004), 135, "DISTANCE_TO_EDGE"); hair = t.math("MULTIPLY", t.mr(vd, .030, .008), t.mr(t.noise(p, 34, 4), .50, .66)); base = t.mix(t.math("MULTIPLY", hair, .42), base, (.150,.090,.050))
    ao = t.n("AmbientOcclusion", samples=8); ao.inputs["Distance"].default_value = .012; base = t.mix(t.mr(ao.outputs["AO"], .95, .35, 0, .75), base, (.170,.105,.065))
    near = t.mr(cr, 5.5, 1.0, 0, .32); base = t.mix(near, base, (.30,.200,.120))
    chip = t.mr(t.math("ADD", br, t.math("MULTIPLY", t.math("SUBTRACT", w2, .5), 5.)), 2.6, 2.2); base = t.mix(t.math("MULTIPLY", chip, .8), base, (.520,.430,.330))
    col = t.mix(gold, base, t.mix(t.mr(w1, .3, .7), (.780,.480,.175), (.560,.300,.090)))
    t.set(Base_Color=col, Metallic=gold, Roughness=t.mixf(gold, t.mixf(chip, t.mr(t.noise(p, 120, 5), .3, .7, .24, .40), .62), t.mr(w1, .3, .7, .22, .42)), Subsurface_Weight=t.mixf(gold, .22, 0.), Subsurface_Scale=.003, Coat_Weight=t.mixf(t.math("MAXIMUM", gold, chip), .45, 0.), Coat_Roughness=.12)
    h = t.math("ADD", t.math("MULTIPLY", gold, .9), t.math("ADD", t.math("MULTIPLY", t.noise(p, 45, 5), .55), t.math("ADD", t.math("MULTIPLY", hair, -.22), t.math("MULTIPLY", chip, -.55)))); t.set(Normal=t.bump(h, .0007, .7))
def _wob(s, p, sc, a):
    n = s.n("TexNoise"); s.l(p, n.inputs[0]); n.inputs["Scale"].default_value = sc; q = s.n("VectorMath", operation="MULTIPLY_ADD"); s.l(n.outputs[1], q.inputs[0]); q.inputs[1].default_value = (a, a, a); s.l(p, q.inputs[2]); return q.outputs[0]
T.wob = _wob
def m_eye():
    t = T("안구"); p = t.n("TexCoord").outputs["Object"]; x, y, z = t.xyz(p); rr = t.math("SQRT", t.math("ADD", t.math("POWER", x, 2.), t.math("POWER", z, 2.))); q = t.math("DIVIDE", rr, .0063)
    ph = t.math("ARCTAN2", z, x); cv = t.n("CombineXYZ"); t.l(t.math("MULTIPLY", t.math("COSINE", ph), 9.), cv.inputs[0]); t.l(t.math("MULTIPLY", t.math("SINE", ph), 9.), cv.inputs[1]); t.l(t.math("MULTIPLY", q, 1.3), cv.inputs[2]); fb = t.noise(cv.outputs[0], 1.6, 5, .65)
    iris = t.mix(t.mr(fb, .34, .66), (.050,.052,.075), (.300,.295,.370)); iris = t.mix(t.mr(q, .60, .36, 0, .65), iris, (.270,.165,.085)); iris = t.mix(t.mr(q, .80, 1.0), iris, (.018,.018,.026)); iris = t.mix(t.mr(q, .325, .300), iris, (0.,0.,0.))
    ve = t.mr(t.voro(t.wob(p, 260, .002), 420, "DISTANCE_TO_EDGE"), .035, .0); sc = t.mix(t.math("MULTIPLY", ve, t.mr(q, 1.15, 1.9, .05, .55)), (.700,.640,.590), (.460,.090,.065)); sc = t.mix(t.mr(q, 1.2, 2.0, 0, .5), sc, (.560,.340,.290))
    ii = t.mr(q, 1.06, .97); t.set(Base_Color=t.mix(ii, sc, iris), Roughness=.32, Subsurface_Weight=t.mixf(ii, .5, 0.), Subsurface_Scale=.0015, Specular_IOR_Level=.3)
    t = T("각막"); g = t.n("BsdfGlass"); g.inputs["Roughness"].default_value = 0.; g.inputs["IOR"].default_value = 1.376; tr = t.n("BsdfTransparent"); lp = t.n("LightPath"); mx = t.n("MixShader"); f = t.math("MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"]); t.l(f, mx.inputs[0]); t.l(g.outputs[0], mx.inputs[1]); t.l(tr.outputs[0], mx.inputs[2]); t.l(mx.outputs[0], t.out.inputs[0])
def eyes(target):
    H = head_mat()
    for s, c in EYE.items():
        n, m = 72, 60; vs, vc, fs = [], [], []; ia = math.asin(.0063/ER)
        for i in range(m+1):
            a = math.pi*(i/m)**1.35
            for j in range(n):
                b = 2*math.pi*j/n; r = ER*math.sin(a); y = -ER*math.cos(a)
                if a < ia: y = -ER*math.cos(ia)+.0009*(1-(a/ia)**2)                       # 오목한 홍채
                vs.append((r*math.cos(b), y, r*math.sin(b))); k = 1+.012; bulge = .0013*max(0, 1-(a/(ia*1.18))**2)**1.2 if a < ia*1.18 else 0
                vc.append((r*k*math.cos(b), -ER*k*math.cos(a)-bulge, r*k*math.sin(b)))
        for i in range(m):
            for j in range(n): fs.append((i*n+j, (i+1)*n+j, (i+1)*n+(j+1)%n, i*n+(j+1)%n))
        w = H @ c; d = (V(target)-w).normalized(); rot = d.to_track_quat("-Y", "Z").to_matrix().to_4x4()
        for nm, vv, mt in (("안구", vs, "안구"), ("각막", vc, "각막")):
            me = bpy.data.meshes.new(nm+s); me.from_pydata(vv, [], fs); me.polygons.foreach_set("use_smooth", [True]*len(fs)); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); o = link(nm+s, me, mt); o.matrix_world = M.Translation(w) @ rot
def poly_sd(P, poly):
    d = np.full(len(P), 1e9); inside = np.zeros(len(P), bool); n = len(poly)
    for i in range(n):
        a, b = np.array(poly[i]), np.array(poly[(i+1)%n]); e = b-a; w = P-a; t = np.clip((w@e)/(e@e), 0, 1); d = np.minimum(d, np.linalg.norm(w-t[:, None]*e, axis=1))
        c = (a[1] > P[:, 1]) != (b[1] > P[:, 1]); inside ^= c & (P[:, 0] < (b[0]-a[0])*(P[:, 1]-a[1])/((b[1]-a[1]) if b[1] != a[1] else 1e-12)+a[0])
    return np.where(inside, -d, d)
def line_d(P, line):
    d = np.full(len(P), 1e9)
    for a, b in zip(line[:-1], line[1:]): a, b = np.array(a), np.array(b); e = b-a; w = P-a; t = np.clip((w@e)/(e@e), 0, 1); d = np.minimum(d, np.linalg.norm(w-t[:, None]*e, axis=1))
    return d
def jag(line, R, amp=.0016, k=3, close=False):
    for _ in range(k):
        out = []; L = line+[line[0]] if close else line
        for a, b in zip(L[:-1], L[1:]): l = math.dist(a, b); nx, nz = -(b[1]-a[1])/max(l,1e-9), (b[0]-a[0])/max(l,1e-9); q = R.uniform(-1, 1)*min(amp, l*.22); out += [a, ((a[0]+b[0])/2+nx*q, (a[1]+b[1])/2+nz*q)]
        line = out if close else out+[L[-1]]; amp *= .6
    return line
def blur(a, sg, h):
    k = int(3*sg/h)+1; x = np.arange(-k, k+1)*h; w = np.exp(-.5*(x/sg)**2); w /= w.sum()
    for ax in (0, 1): a = np.apply_along_axis(lambda v: np.convolve(np.pad(v, k, mode="edge"), w, "valid"), ax, a)
    return a
CRACKS = [[(-.0105,1.582),(-.004,1.598),(-.012,1.613),(-.003,1.631),(-.008,1.655)], [(.030,1.487),(.044,1.497),(.052,1.512),(.068,1.519),(.080,1.536),(.115,1.541)], [(.052,1.512),(.049,1.530),(.039,1.545),(.036,1.566)],
    [(-.058,1.552),(-.064,1.572),(-.055,1.590),(-.067,1.608),(-.060,1.632),(-.072,1.655)], [(-.012,1.613),(.012,1.619),(.030,1.611),(.049,1.623),(.060,1.618)], [(.080,1.536),(.084,1.560),(.076,1.580),(.088,1.602)], [(-.055,1.590),(-.040,1.600),(-.030,1.596)]]
def mask(head):
    R = random.Random(8); h = .00055; S_ = np.arange(-.124, .124+h, h); Z = np.arange(1.448, 1.662, h); r = np.zeros((len(Z), len(S_)))
    for i, z in enumerate(Z):
        for j, s in enumerate(S_):
            a = s/R0; d = V((math.sin(a), -math.cos(a), 0)); q = head.ray_cast(V((0, Y0, z))+d*.3, -d); r[i, j] = (.3-q[3]) if q[0] else np.nan
    for i in range(len(Z)): v = r[i]; ok = ~np.isnan(v); r[i] = np.interp(S_, S_[ok], v[ok]) if ok.sum() > 5 else (r[i-1] if i else .09)
    m = np.maximum(blur(r, .0062, h)+.0014, r+.0012); m = blur(m, .0028, h); m = np.maximum(m, r+.0010); m = blur(m, .0011, h)+.0022
    SS, ZZ = np.meshgrid(S_, Z)
    for sg in (1, -1):
        u = (SS*sg-.028); m += .0042*np.exp(-(u/.020)**2)*np.exp(-((ZZ-1.5905-.22*u)/.0062)**2)+.0022*np.exp(-((SS*sg-.044)/.017)**2-((ZZ-1.546+.25*(SS*sg-.044))/.010)**2)
    m += .0016*np.exp(-(SS/.006)**2)*ss(1.535,1.560,ZZ)*ss(1.600,1.580,ZZ)
    P = np.stack([SS.ravel(), ZZ.ravel()], 1); s, z = P.T
    zt = 1.648-6.5*s**2; sm = np.interp(z, [1.448,1.462,1.480,1.505,1.545,1.60,1.64,1.66], [.018,.040,.066,.084,.095,.094,.082,.066]); outer = np.maximum(np.maximum(z-zt, np.abs(s)-sm)*.9, 1.4585+.9*s**2-z)
    f = outer
    for sg in (1, -1):
        u = (s-sg*.0262)*sg; v = z-1.5735-.20*u; hw = .0172; hh = np.where(v > 0, .0080, .0076); f = np.maximum(f, -((np.abs(v)/hh+np.abs(u/hw)**2.2)-1)*.0065)
    bk = jag([(.012,1.5275),(-.008,1.5325),(-.022,1.543),(-.040,1.5365),(-.058,1.552),(-.080,1.547),(-.135,1.562),(-.135,1.435),(.034,1.435),(.027,1.468),(.031,1.487),(.0245,1.500),(.029,1.514)], R, .0022, 3, True); sb = poly_sd(P, bk); f = np.maximum(f, -sb)
    F = f.reshape(SS.shape); gz, gs = np.gradient(F, h); gl = np.sqrt(gz**2+gs**2)+1e-9; keep = F < 0; cell = keep[:-1, :-1] | keep[1:, :-1] | keep[:-1, 1:] | keep[1:, 1:]; use = np.zeros_like(keep)
    use[:-1, :-1] |= cell; use[1:, :-1] |= cell; use[:-1, 1:] |= cell; use[1:, 1:] |= cell; mv = np.where(F > 0, F, 0); s2 = SS-mv*gs/gl**2; z2 = ZZ-mv*gz/gl**2
    fi = np.clip((z2-Z[0])/h, 0, len(Z)-1.001); fj = np.clip((s2-S_[0])/h, 0, len(S_)-1.001); i0 = fi.astype(int); j0 = fj.astype(int); a = fi-i0; b = fj-j0; rr = m[i0,j0]*(1-a)*(1-b)+m[i0+1,j0]*a*(1-b)+m[i0,j0+1]*(1-a)*b+m[i0+1,j0+1]*a*b
    X = np.stack([rr*np.sin(s2/R0), Y0-rr*np.cos(s2/R0), z2], -1); idx = -np.ones(F.shape, int); idx[use] = np.arange(use.sum()); ci, cj = np.nonzero(cell)
    fc = np.stack([idx[ci,cj], idx[ci,cj+1], idx[ci+1,cj+1], idx[ci+1,cj]], 1); rest = X[use]; me = bpy.data.meshes.new("가면"); me.from_pydata(rest.tolist(), [], fc.tolist()); me.polygons.foreach_set("use_smooth", [True]*len(fc))
    P2 = np.stack([s2[use], z2[use]], 1); cr = np.min([line_d(P2, jag(c, R, .0020, 3)) for c in CRACKS], 0)*1000; vattr(me, "rest", rest); fattr(me, "crack", cr); fattr(me, "broken", np.abs(poly_sd(P2, bk))*1000); fattr(me, "back", np.zeros(len(rest)))
    setco(me, deform(rest, False)); o = link("가면", me, "도자기가면"); q = o.modifiers.new("두께", "SOLIDIFY"); q.thickness = .0021; q.offset = -1; q.use_even_offset = False; q = o.modifiers.new("모서리", "BEVEL"); q.width = .00045; q.segments = 2; q.limit_method = "ANGLE"; q.angle_limit = rad(50); print("가면", len(rest)); return o
def face(target):
    me = body(3); p = co(me).copy(); bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < CROP[0] or abs(v.co.x) > CROP[1]], context="VERTS"); bm.to_mesh(me); bm.free(); p = co(me).copy(); H0 = bvh(me)
    prof = [(z, H0.ray_cast(V((0,-1,z)), V((0,1,0)))[0].y) for z in np.arange(1.45,1.56,.004)]; print("옆선", [(round(float(z),3), round(y,4)) for z, y in prof])
    x, y, z = p.T; mz = MOUTH; hh = np.where(z > mz, .0112-.0014*np.exp(-(x/.0035)**2), .0118); front = ss(-.085, -.100, y); lip = ss(1.12, .84, (np.abs(z-mz)/hh)**1.3+(np.abs(x)/.0262)**2.4)*front
    beard = np.clip(ss(1.548,1.520,z+.10*np.abs(x))*ss(.02,-.03,y)*ss(1.425,1.455,z-.5*y-.03)*(1-lip), 0, 1)*(1-np.exp(-((np.abs(x)-.03)/.012)**2-((z-1.516)/.010)**2)*.6)
    for sg, c in ((1, EYE['L']), (-1, EYE['R'])):
        c = np.array(c); q = p-c; w = np.exp(-(q[:,0]/.0125)**2)*ss(-.0005,.0030,q[:,2])*ss(.0155,.0060,q[:,2])*ss(.004,-.002,q[:,1]); p[:,2] -= .0030*w; q = p-c; d = np.linalg.norm(q, axis=1); m2 = (w > .02) & (d < ER+.0009); p[m2] = c+q[m2]/d[m2][:,None]*(ER+.0009)
    vattr(me, "rest", p); fattr(me, "lip", lip); fattr(me, "beard", beard); setco(me, deform(p)); me.polygons.foreach_set("use_smooth", [True]*len(me.polygons)); o = link("얼굴", me, "피부"); return o, H0, p, beard
MOUTH = 1.5022
CROP = [1.24, .27]                                        # 전신판은 목 위만 남긴다
