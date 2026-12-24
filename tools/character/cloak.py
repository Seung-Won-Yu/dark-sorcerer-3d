"""후드·목 천·망토(가져온 주름 그대로)와 장식판·체인"""
from parts import *
def hem(v, f):
    """망토 옆선·아랫단·후드 앞단까지의 거리. 단 처리 무늬를 여기에 맞춘다. 먼 곳도 자르지 않아야 가벼운 모델의 긴 삼각형에서 끈이 튀지 않는다"""
    from mathutils.kdtree import KDTree
    P = v.astype(float); D = np.full(len(P), .5); gs = lambda a, s: bl(np.asarray(a)[:, None], 0, s)[:, 0]
    def near(C, sel):
        t = np.linspace(0, 1, len(C)); q = np.linspace(0, 1, len(C)*6); C = np.stack([np.interp(q, t, C[:, i]) for i in range(3)], 1); k = KDTree(len(C)); [k.insert(p, i) for i, p in enumerate(C.tolist())]; k.balance()
        for i in np.where(sel)[0]:
            _, j, d = k.find(P[i])
            if 3 < j < len(C)-4: D[i] = min(D[i], d)                # 선이 끝나는 곳을 둥글게 돌지 않게
    zs = np.arange(1.565, .012, -.006); back = P[:, 1] > -.27
    for s in (1, -1):
        C = []
        for z in zs: w = np.where((np.abs(P[:, 2]-z) < .008) & back)[0]; i = w[(P[w, 0]*s).argmax()]; C.append(P[i])
        C = np.array(C); C = np.stack([gs(C[:, 0], 6), gs(C[:, 1], 6), zs], 1); near(C, (np.abs(P[:, 0]-np.interp(P[:, 2], zs[::-1], C[::-1, 0])) < .20) & (P[:, 2] < 1.57) & back)
    D += np.maximum(.06-D, 0)*ss(1.30, 1.46, P[:, 2])                  # 위로 갈수록 끈이 가장자리로 모이며 사라진다
    L = np.where(P[:, 2] < .16)[0]; g = {}; c = .022
    for i in L: k = (int(P[i, 0]//c), int(P[i, 1]//c)); g[k] = min(g.get(k, 9.), P[i, 2])
    K = np.array([[(a+.5)*c, (b+.5)*c, z] for (a, b), z in g.items() if z < .085]); Kz = np.array([(lambda w: (K[:, 2]*w).sum()/w.sum())(np.exp(-((K[:, 0]-q[0])**2+(K[:, 1]-q[1])**2)/.030**2)*np.exp(-np.clip(K[:, 2]-K[np.hypot(K[:, 0]-q[0], K[:, 1]-q[1]) < .05, 2].min(), 0, 1)/.012)) for q in K])
    hz = np.zeros(len(L))
    for q, i in enumerate(L): w = np.exp(-((K[:, 0]-P[i, 0])**2+(K[:, 1]-P[i, 1])**2)/.026**2)+1e-12; hz[q] = (Kz*w).sum()/w.sum()
    ix = np.full(len(P), -1); ix[L] = np.arange(len(L)); E = np.vstack([np.stack([f[:, a], f[:, (a+1) % f.shape[1]]], 1) for a in range(f.shape[1])]); E = ix[E]; E = E[(E >= 0).all(1)]; E = np.vstack([E, E[:, ::-1]]); n_ = np.maximum(np.bincount(E[:, 0], minlength=len(L)), 1)
    for _ in range(140): hz = .4*hz+.6*np.bincount(E[:, 0], hz[E[:, 1]], len(L))/n_      # 단 높이를 천을 따라 고르게 펴 끈이 튀지 않게
    hz_ = np.full(len(P), float(np.median(hz))); hz_[L] = hz; hz_ += (np.median(hz)-hz_)*ss(.10, .16, P[:, 2]); D = np.minimum(D, np.maximum(0., P[:, 2]-hz_))
    H = np.where((P[:, 2] > 1.735) & (P[:, 1] < -.10))[0]; an = np.arctan2(P[H, 0], P[H, 2]-1.80); C = []
    for a in np.radians(np.arange(-112, 113, 2.)): w = H[np.abs(an-a) < .03]; C.append(P[w[P[w, 1].argmin()]] if len(w) else [np.nan]*3)
    C = np.array(C); C = C[~np.isnan(C[:, 0])]; C = np.stack([gs(C[:, i], 2) for i in range(3)], 1); D0 = D.copy(); D[:] = .5; near(C, (P[:, 2] > 1.725) & (P[:, 1] < -.10)); D += np.maximum(.06-D, 0)*ss(1.800, 1.738, P[:, 2]); return np.clip(np.minimum(D, D0), 0, .5), np.maximum(P[:, 2]-hz_, 0)      # 후드 끈도 아래로 가며 가장자리로 모인다
def relief(v, f):
    """겉주름의 등(-1)과 골(+1). 여러 폭으로 매끈하게 한 면과의 차이를 잰다"""
    P = v.astype(float); n = len(P); E = np.vstack([np.stack([f[:, a], f[:, (a+1) % f.shape[1]]], 1) for a in range(f.shape[1])]); E = np.vstack([E, E[:, ::-1]]); c = np.maximum(np.bincount(E[:, 0], minlength=n), 1); N = np.zeros((n, 3)); fn = np.cross(P[f[:, 1]]-P[f[:, 0]], P[f[:, 2]]-P[f[:, 0]]); [np.add.at(N, f[:, i], fn) for i in range(f.shape[1])]; N = un1(N); Q = P.copy(); out = np.zeros(n); k = 0
    av = lambda A: np.stack([np.bincount(E[:, 0], A[E[:, 1], i], n) for i in range(A.shape[1])], 1)/c[:, None]
    for it, w in ((6, .35), (30, .45), (120, .5)):
        while k < it: Q = .35*Q+.65*av(Q); k += 1
        d = ((Q-P)*N).sum(1); out += w*np.clip(d/np.percentile(np.abs(d), 88), -1.6, 1.6)
    for _ in range(3): out = .5*out+.5*av(out[:, None])[:, 0]
    return np.clip(out, -1, 1)
def back_(v, f):
    """등판 바깥쪽만 1: 자수가 안감이나 앞쪽에 비치지 않게"""
    n = np.zeros((len(v), 3)); c = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]]); [np.add.at(n, f[:, i], c) for i in range(f.shape[1])]; n = un1(n); return ((n[:, 1] > 0) & (v[:, 1] > -.12)).astype(float)
def folds(v, f):
    """목 천은 양어깨 사이로 둥글게 처지는 주름, 후드는 턱 옆에 모였다가 부채처럼 퍼지는 주름. 안감도 같은 쪽으로 밀어 두께를 지킨다"""
    x, y, z = v.T; crest = lambda d, w: np.exp(-(np.sqrt(d*d+.0022**2)-.0022)/w); wave = lambda q, k, a: a*np.sin(q*k+a*900); up_ = un1(np.stack([x*.55, np.clip(y+.10, -1, -.02), 0*x], 1)); A = np.zeros(len(v)); fr = ss(-.17, -.23, y)
    for z0, k, w, a, x0, sp, tl in ((1.630, 2.5, .0075, .015, .010, .175, .02), (1.662, 2.2, .0065, .018, -.030, .150, -.09), (1.690, 1.7, .0065, .017, .025, .140, .10), (1.716, 1.4, .0060, .013, -.025, .110, -.05)):
        d = z-(z0+k*x*x+tl*x+wave(x, 24., .0040)); A += a*(np.where(d > 0, crest(d, w*1.7), crest(d, w*.55))-.35*np.exp(-((d+w*2.0)/(w*1.1))**2))*np.exp(-(np.abs(x-x0)/sp)**4)
    A *= fr*ss(1.600, 1.622, z)*ss(1.765, 1.735, z); v = v+up_*A[:, None]
    c = np.array([0, -.20, 1.80]); o_ = un1((v-c)*[1, .6, .8]); H = np.zeros(len(v)); hd = ss(1.725, 1.765, z)
    for s, seed in ((1, 0.), (-1, 1.7)):
        dy, dz = y+.265, z-1.700; r = np.hypot(dy, dz); ph = np.degrees(np.arctan2(dz, -dy))+6*np.sin(r*14+seed)      # 0도=얼굴 쪽, 180도=뒤통수 쪽
        for p0, w, a, r0, r1 in ((60+4*seed, .0085, .009, .13, .100), (80-3*seed, .0110, .017, .15, .125), (101+4*seed, .0095, .013, .13, .115), (122-4*seed, .0115, .017, .15, .110), (147+3*seed, .0100, .012, .11, .085)): d = np.radians(ph-p0)*(r+.02); w_ = w*(.55+3.2*r); H += a*(crest(d, w_)-.45*np.exp(-((d-w_*2.1)/(w_*1.3))**2))*np.exp(-np.abs((r-r0)/r1)**4)*ss(.012, .050, x*s)
    A_ = o_*(H*hd)[:, None]; E = np.vstack([np.stack([f[:, a], f[:, (a+1) % f.shape[1]]], 1) for a in range(f.shape[1])]); E = np.vstack([E, E[:, ::-1]]); n = np.maximum(np.bincount(E[:, 0], minlength=len(v)), 1)
    for _ in range(3): A_ = .4*A_+.6*np.stack([np.bincount(E[:, 0], A_[E[:, 1], i], len(v)) for i in range(3)], 1)/n[:, None]
    return v+A_
def make():
    v, f = shaped(); v = v.copy(); d = np.linalg.norm((v-[-.348, -.085, 1.605])/[1, 1, 1.3], axis=1); v[:, 1] += .032*np.exp(-(d/.080)**2); v[:, 0] -= .008*np.exp(-(d/.080)**2)      # 오른쪽 어깨판 뒤 모서리를 덮는다
    D, B = hem(v, f); q = folds(v, f); fast("후드망토", q, f, "초록천", None, rest=v, cav=relief(q, f), hemi=.06-D, hemb=.30-np.minimum(B, .30), emb=back_(v, f)); print("INS 천 점", len(v)); return v, f
def ntube(P, r, m=12):
    P = np.asarray(P, float); n = len(P); t = un1(np.roll(P, -1, 0)-np.roll(P, 1, 0)); a = np.cross(t[0], [.31, .52, .79]); N = []
    for i in range(n): a = a-t[i]*a.dot(t[i]); a = a/np.linalg.norm(a); N.append(a)
    N = np.array(N); Bn = np.cross(t, N); th = np.arange(m)*2*math.pi/m; v = P[:, None]+(N[:, None]*np.cos(th)[None, :, None]+Bn[:, None]*np.sin(th)[None, :, None])*r; return v.reshape(-1, 3), np.array([(i*m+j, i*m+(j+1) % m, ((i+1) % n)*m+(j+1) % m, ((i+1) % n)*m+j) for i in range(n) for j in range(m)])
def links(name, CP, g, mir=False, out=None):
    """곡선을 따라 고리를 번갈아 눕히며 엮는다"""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(CP, axis=0), axis=1))]; pitch = .0205*g/1.30; nl = int(s[-1]//pitch); q = np.linspace(0, s[-1], nl+1); q = (q[1:]+q[:-1])/2; VV, FF, k = [], [], 0; ph = np.arange(28)*2*math.pi/28
    for i, d in enumerate(q):
        p = np.array([np.interp(d, s, CP[:, a]) for a in range(3)]); t = un1(np.array([np.interp(d+.003, s, CP[:, a])-np.interp(d-.003, s, CP[:, a]) for a in range(3)])); o_ = np.array([0, -1., 0]) if not mir else un1(p*[1, 1, 0]-[0, YC, 0]); b = un1(np.cross(t, o_)); nn = np.cross(b, t); an = rad(32 if i % 2 else -52); w = b*math.cos(an)+nn*math.sin(an); st = np.clip(np.cos(ph)*1.5, -1, 1)*.0061*g; loop = p+t[None]*(st+np.cos(ph)*.0052*g)[:, None]+w[None]*(np.sin(ph)*.0066*g)[:, None]; v, f = ntube(loop, .0021*g); VV.append(v); FF.append(f+k); k += len(v)
    v = np.vstack(VV); o = fast(name, v, np.vstack(FF), "판금", None, rest=v, cav=np.full(len(v), -.15)); mir and flip(o); return o
def discs():
    v, f = shaped(); v = folds(v, f); dg = bpy.context.evaluated_depsgraph_get(); TT = [BVHTree.FromPolygons(v.tolist(), f.tolist())]+[BVHTree.FromPolygons(np.asarray(p).tolist(), np.asarray(q).tolist()) for p, q in PROXY if len(p) and len(q)]+[BVHTree.FromPolygons([o.matrix_world @ V(c) for c in co(o.data).tolist()], [tuple(p.vertices) for p in o.data.polygons]) for o in bpy.data.objects if o.name.startswith("조각가슴")]
    def front(x, z): h = [t.ray_cast(V((x, -1., z)), V((0, 1, 0))) for t in TT]; h = [q[0].y for q in h if q[0] is not None]; return min(h) if h else 0.
    XD, ZD, RD = .176, 1.628, .054; nd = V((.26, -1, .16)).normalized(); e1 = V((0, 0, 1)).cross(nd).normalized(); e2 = nd.cross(e1); PD = V((XD, -.36, ZD)); y = min(front(s*q.x, q.z)-q.y for s in (1, -1) for q in [PD+(e1*math.cos(a)+e2*math.sin(a))*k for k in (.0, .02, .038, RD) for a in np.arange(16)*math.pi/8]); PD.y += y-.0015; print("INS 장식판 y", round(PD.y, 3)); medal("장식판", np.array(PD), nd, RD)
    P0 = np.array(PD)+np.array(nd)*.0040-np.array(e1)*(RD-.010)-np.array(e2)*.004; xs = np.linspace(-P0[0], P0[0], 260); c = 6.; zz = np.cosh(c*xs)-np.cosh(c*P0[0]); zz = P0[2]+zz/abs(zz.min())*.040; yy = np.array([min(front(x+dx, z+dz) for dx in (-.009, 0, .009) for dz in (-.010, 0, .010)) for x, z in zip(xs, zz)])-.0100; yy = bl(np.minimum(yy, bl(yy[:, None], 0, 10)[:, 0])[:, None], 0, 8)[:, 0]; e = ss(.030, .0, P0[0]-np.abs(xs)); yy = yy*(1-e)+np.minimum(yy, P0[1])*e; CP = np.stack([xs, yy, zz], 1); links("체인", CP, 1.30)
    for i, (a0, a1, dp, g) in enumerate(((24., 72., .085, 1.02), (30., 64., .052, .86))):      # 벨트에 늘어뜨린 사슬 두 줄
        t = np.radians(np.linspace(a0, a1, 160)); q = np.linspace(-1, 1, 160); z = 1.146-dp*(np.cosh(1.4)-np.cosh(1.4*q))/(np.cosh(1.4)-1); h = hz(z); r = np.maximum(SC(h, t)+.0215+.016*(1-np.clip((z-.70)/.50, 0, 1))**1.3+.0050*np.sin(10*t+1)*(1-np.clip((z-.70)/.50, 0, 1))**.8, SC(h, t)+.026)+.0125+.004*i; k = ss(1.128, 1.146, z); r = r*(1-k)+(RB(h, t)+.006)*k; links(f"벨트사슬{i}L", LT.pt(h, t, bl(r[:, None], 0, 5)[:, 0]), g, True)
