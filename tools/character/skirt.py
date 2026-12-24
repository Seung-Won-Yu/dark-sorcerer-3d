"""치마 천 계산: 허리 아래 옷자락과 타일 치마를 둥근 통 모양 격자로 잡아 허벅지·골반·왕좌에 부딪히며 늘어지고 흔들리게 한다."""
import math, numpy as np; import capesim as CS, drape, gait as G, anim as AN, bonefit as BF; from kit import ss
TU, TV, ZA, ZB, YC, ZPIN = 61, 17, 1.150, .640, -.170, 1.085
PARTS = ("자락", "타일치마")
class Tube(CS.Cage):
    """θ: 앞이 0, 뒤가 ±π. 줄: 위(ZA)에서 아래(ZB)로"""
    def __init__(s, P):
        P = P[(P[:, 2] < ZA+.02) & (P[:, 2] > ZB-.02)]; s.z = np.linspace(ZA, ZB, TV); th = np.linspace(-math.pi, math.pi, TU); u, r = s.uv(P); R = np.hypot(P[:, 0], P[:, 1]-YC); i, j = np.round(r).astype(int), np.round((u+1)/2*(TU-1)).astype(int); A = np.zeros((TV, TU)); C = np.full((TV, TU), 1e-6); np.add.at(A, (i, j), R); np.add.at(C, (i, j), 1.); A[:, 0] += A[:, -1]; C[:, 0] += C[:, -1]; A[:, -1], C[:, -1] = A[:, 0], C[:, 0]; w = 6
        for _ in range(3): A, C = (CS.bl(np.concatenate([q[:, -1-w:-1], q, q[:, 1:w+1]], 1), 1, 1.0)[:, w:-w] for q in (A, C)); A, C = (CS.bl(q, 0, .7) for q in (A, C))
        R = A/C; s.R = R; s.X = np.stack([R*np.sin(th)[None], YC-R*np.cos(th)[None], np.repeat(s.z[:, None], TU, 1)], -1)
    def uv(s, P): return np.arctan2(P[:, 0], YC-P[:, 1])/math.pi, np.clip((ZA-P[:, 2])/(ZA-ZB)*(TV-1), 0, TV-1)
    def bary(s, u, r): a = np.clip((u+1)/2*(TU-1)*4, 0, (TU-1)*4-.001); b = np.clip(r*4, 0, (TV-1)*4-.001); return b.astype(int), a.astype(int), (b % 1)[:, None], (a % 1)[:, None]
    def fine(s, X):
        w = 3; E = np.concatenate([X[:, -1-w:-1], X, X[:, 1:w+1]], 1); return drape.up2(drape.up2(E))[:, 4*w:-4*w]
def colliders(tb, D, seat):
    """허벅지·정강이 캡슐(쉬는 자세의 간격까지만 다가온다)과 골반 둘레"""
    b = AN.body(); P0 = tb.X.reshape(-1, 3); C = []
    for sd, q in (("L", np.ones(3)), ("R", G.MX)):
        for n, a, c, r0, r1 in (("Thigh", b.HP, b.KN+(b.KN-b.HP)*.02, .118, .104), ("Shin", b.KN, b.AN, .102, .085)): a, c = a*q, c*q; C.append((n+"."+sd, a, c, r0+.010, r1+.010, np.minimum(1., CS.Bodyc.gap(None, P0, a, c, r0+.010, r1+.010, 0.)*.995)))
    Rq, tq = D["Hips"]; R0 = tb.R*.985; dn = Rq@np.array([0, 0, -1.]); bend = {s: math.degrees(math.acos(np.clip(G.un(D["Thigh."+s][0]@(b.KN-b.HP)*1.)@dn, -1, 1))) for s in "LR"}
    L = [(D[n][0]@a+D[n][1], D[n][0]@c+D[n][1], r0, r1, l, .40*float(ss(35., 80., bend[n[-1]])) if n[0] == "T" else 0.) for n, a, c, r0, r1, l in C]      # 많이 굽히면 허벅지 뿌리가 배 밑으로 접혀 들어간다
    lap = float(ss(35., 80., (bend["L"]+bend["R"])/2))      # 앉으면 배 아래는 허벅지가 받친다
    def f(x, w):
        sh = x.shape; m = (x[:, 0]+x[:, -1])/2; x[:, 0] = x[:, -1] = m; P = x.reshape(-1, 3); hit = np.zeros(len(P), bool); fr = w.ravel() > .5
        q = (P-tq)@Rq; k = np.where(fr & (q[:, 2] > .955+.115*lap*(1-ss(1.2, 2.0, np.abs(np.arctan2(q[:, 0], YC-q[:, 1]))))))[0]; u, r = tb.uv(q[k]); j = (u+1)/2*(TU-1); i0, j0 = np.minimum(r.astype(int), TV-2), np.minimum(j.astype(int), TU-2); a, c = r-i0, j-j0; rr = (R0[i0, j0]*(1-c)+R0[i0, j0+1]*c)*(1-a)+(R0[i0+1, j0]*(1-c)+R0[i0+1, j0+1]*c)*a; h = np.hypot(q[k, 0], q[k, 1]-YC); v = h < rr; k, e = k[v], (rr/np.maximum(h, 1e-6))[v]; q[k, 0] *= e; q[k, 1] = YC+(q[k, 1]-YC)*e; P[k] = q[k]@Rq.T+tq; hit[k] = True
        for a, c, r0, r1, l, k_ in L:
            d = c-a; t = np.clip(((P-a)@d)/(d@d), 0, 1); q = P-a-d*t[:, None]; r = (r0+(r1-r0)*t)*l*(1-k_*(1-ss(.05, .52, t))); h = np.linalg.norm(q, axis=1); k = np.where((h < r) & fr)[0]
            if len(k): P[k] += q[k]/np.maximum(h[k], 1e-6)[:, None]*np.minimum(r[k]-h[k], .02)[:, None]; hit[k] = True
        if seat: hit |= CS.throne(P, fr, .022)
        x[:] = P.reshape(sh); return hit.reshape(sh[:2])
    return f
def lapped(tb, D, A):
    """앉을 때 자락이 놓일 자리: 허리띠에서 시작해 허벅지 윗면과 좌판을 따라가다 받쳐 주는 면이 끝나면 아래로 늘어진다"""
    b = AN.body(); u = G.un(b.KN-b.HP); dn = D["Hips"][0]@np.array([0, 0, -1.]); L = [(D["Thigh."+n][0]@(b.HP*q)+D["Thigh."+n][1], D["Shin."+n][0]@(b.KN*q)+D["Shin."+n][1]) for n, q in (("R", G.MX), ("L", np.ones(3)))]; g = float(np.mean([ss(25., 60., math.degrees(math.acos(np.clip(G.un(c-a)@dn, -1, 1)))) for a, c in L]))
    th = np.linspace(-math.pi, math.pi, TU); m = ss(-.35, .35, th)[:, None]; v = G.un(L[0][1]-L[0][0])*(1-m)+G.un(L[1][1]-L[1][0])*m; v = v[:, :2]/np.linalg.norm(v[:, :2], axis=1, keepdims=True); o = np.stack([np.sin(th), -np.cos(th)], -1); e = ss(1.0, 1.9, np.abs(th))[:, None]; v = v*(1-e)+o*e; v /= np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-6)
    def top(q):
        h = np.where((q[:, 1] > .185) & (np.abs(q[:, 0]) < .47), .472, -9.)
        for a, c in L:
            d = (c-a)[:2]; t = ((q-a[:2])@d)/(d@d); tt = np.clip(t, 0, 1.10); r = (.128-.010*tt+.012*ss(.65, .95, tt))*(1-.24*(1-ss(.05, .45, tt)))+.013; k = np.linalg.norm(q-a[:2]-d*tt[:, None], axis=1); h = np.maximum(h, np.where(k < r, a[2]+(c-a)[2]*tt+np.sqrt(np.maximum(r*r-k*k, 0)), -9.))
        return h
    k0 = int(np.argmin(np.abs(tb.z-ZPIN))); P = A.copy(); st = (ZA-ZB)/(TV-1)
    for i in range(k0+1, TV):
        q0 = P[i-1]; q = q0[:, :2]+v*st*.12; new = np.column_stack([q, np.maximum(q0[:, 2]-st*.99, top(q))]); done = np.zeros(TU, bool)      # 받치는 면이 없으면 떨어진다
        for t in np.linspace(1, 0, 25):
            q = q0[:, :2]+v*st*t; h = top(q); ok = (~done) & (q0[:, 2]-math.sqrt(1-t*t)*st <= h) & (np.hypot(st*t, h-q0[:, 2]) <= st*1.06); new[ok] = np.column_stack([q, h])[ok]; done |= ok
        new[:, 0] = np.clip(new[:, 0], -.452, .452); P[i] = new
    w = 6; E = np.concatenate([P[:, -1-w:-1], P, P[:, 1:w+1]], 1); E = CS.bl(CS.bl(E, 1, 1.5), 0, .8)[:, w:-w]; f = ss(k0, k0+2.5, np.arange(TV))[:, None, None]; return A*(1-f)+E*f, g
def follow(tb, D):
    """뼈만 따라갈 때의 자락 모양과, 허벅지를 들수록 그 모양을 더 따르게 하는 세기"""
    P = tb.X.reshape(-1, 3); b = AN.body(); W = BF.skirt(P); B, K = [], []
    for d in D:
        q, t = CS.blend(d, W); B.append((CS.qrot(q, P)+t).reshape(TV, TU, 3)); dn = d["Hips"][0]@np.array([0, 0, -1.]); e = [float(ss(18., 55., math.degrees(math.acos(np.clip(G.un(d["Thigh."+s][0]@((b.KN-b.HP)*m))@dn, -1, 1))))) for s, m in (("L", np.ones(3)), ("R", G.MX))]; m = ss(-.10, .10, tb.X[..., 0]); K.append(.010+.085*(e[0]*m+e[1]*(1-m)))
    return np.array(B), CS.bl(np.array(K), 0, 1.5)
def simulate(tb, c, loop, sub=10, warm=2):
    X0 = tb.X.reshape(-1, 3); D = c["D"]; n = len(D); A = [(X0@d["Hips"][0].T+d["Hips"][1]).reshape(TV, TU, 3) for d in D]; co_ = [colliders(tb, d, c.get("seat", False)) for d in D]
    sit = bool(c.get("seat")); T, W = (list(q) for q in zip(*[lapped(tb, d, a) for d, a in zip(D, A)])) if sit else (A, [0.]*n)
    if sit: T = CS.bl(np.array(T), 0, 1.6)      # 앉을 때는 천이 허벅지를 따라 앞으로 펴져 놓인다
    pin = np.repeat(ss(ZPIN-.03, ZPIN, tb.z)[:, None], TU, 1); B, KF = follow(tb, D); cl = drape.Cloth(B[0], pin, bend=(.30, .16), shear=.50, rest=tb.X); seq = list(range(n))*(warm+1) if loop else [0]*24+list(range(n)); out = []; h = 1/G.FPS/sub; th = np.linspace(-math.pi, math.pi, TU)
    for q, f in enumerate(seq):
        g = seq[q-1] if q else f; v, w_, p = float(c["v"][f]), float(c["w"][f]), c["ph"][f]*G.TAU
        for i in range(sub):
            s = (i+1)/sub; cl.a = A[g]*(1-s)+A[f]*s; tg = T[g]*(1-s)+T[f]*s; gw = W[g]*(1-s)+W[f]*s; U = np.gradient(cl.x, axis=1); V = np.gradient(cl.x, axis=0); N = np.cross(U, V); N = N/np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9); gu = np.sin(2*p+th[None]*2+tb.z[:, None]*9)*(.12+.2*w_); air = np.stack([0*gu, v*.8*(1+gu), 0*gu], -1); rel = air-cl.v; vn = (rel*N).sum(-1, keepdims=True); a = (.55*vn*np.abs(vn)*N+.30*rel)*(.25 if c.get("seat") else 1.)
            if "om" in c: om = c["om"][g]*(1-s)+c["om"][f]*s; al = c["al"][g]*(1-s)+c["al"][f]*s; x_, y_ = cl.x[..., 0], cl.x[..., 1]; a[..., 0] += om*om*x_+al*y_+2*om*cl.v[..., 1]; a[..., 1] += om*om*y_-al*x_-2*om*cl.v[..., 0]
            a[..., :2] += (1-gw)*14.*(cl.a-cl.x)[..., :2]*np.clip(1.6-np.linalg.norm(cl.a-cl.x, axis=-1, keepdims=True)*8, 0, 1); cl.step(h, None if gw > .6 else co_[f] if i >= sub/2 else co_[g], damp=4.5 if c.get("seat") else 1.6, it=3, fr=.22, wind=a)
            k = (KF[g]*(1-s)+KF[f]*s)[..., None]*(1-pin[..., None])*(1-gw); cl.x += (B[g]*(1-s)+B[f]*s-cl.x)*k; cl.v += ((B[f]-B[g])*G.FPS-cl.v)*k      # 든 허벅지 밑으로 감겨 들지 않게 붙든다
            if gw > 0: k = (.5*gw**3)*(1-pin[..., None]); cl.x += (tg-cl.x)*k; cl.v += ((T[f]-T[g])*G.FPS-cl.v)*k      # 앉아 있는 동안은 놓일 자리에 붙인다
        out.append(cl.x.copy())
    X = np.array(out)
    if not loop: return X[24:]
    a, b = X[-2*n:-n], X[-n:]; s_ = (np.arange(n)/n)[:, None, None, None]; return b*(1-s_)+a*s_
class Thighs(CS.Legs):
    """허벅지 판과 가죽의 실제 겉면을 허벅지 축 둘레의 반지름 표로"""
    def __init__(s, P):
        b = AN.body(); P = P[(P[:, 0] > 0) & (P[:, 2] > .60) & (P[:, 2] < .97)]; a, c = b.HP, b.KN; e = G.un(c-a); u = G.un(np.cross(e, np.array([0, 1., 0]))); w = np.cross(e, u); q = P-a; h = q@e; h0, h1 = h.min(), h.max(); H = np.zeros((30, 40)); i = np.clip(((h-h0)/(h1-h0)*29).round().astype(int), 0, 29); j = ((np.arctan2(q@w, q@u)/G.TAU % 1)*40).astype(int) % 40; np.maximum.at(H, (i, j), np.hypot(q@u, q@w))
        for _ in range(2): E = np.pad(np.concatenate([H[:, -1:], H, H[:, :1]], 1), ((1, 1), (0, 0)), "edge"); H = np.max([E[x:x+30, y:y+40] for x in range(3) for y in range(3)], 0)
        s.M = {"Thigh.": (a, e, u, w, h0, h1, H)}
def clear(tb, X, D, loop, P, legs, seat=False, mg=.006):
    """허벅지 판이 자락 바깥으로 비치지 않게 실제 겉면만큼 밀어낸다. 쉬는 자세에서 이미 닿아 있던 만큼은 봐주고, 앉은 동안은 허벅지 위에 얹힌 앞·옆만 본다"""
    X = np.array(X, float); q = P[(P[:, 2] < 1.0) & (P[:, 2] > ZB)]; bd = tb.bind(q); u, r = tb.uv(q); i = np.round(r).astype(int); j = np.round((u+1)/2*(TU-1)).astype(int); I0 = {n: (np.eye(3), np.zeros(3)) for n in D[0]}; free = np.linalg.norm(legs.push(q, I0, mg), axis=1); hist = []; g_ = np.array([lapped(tb, d, tb.X)[1] if seat else 0. for d in D]); lim = ss(1.06, .99, tb.z)[None, :, None, None]; side = ss(112., 88., np.abs(np.degrees(np.arctan2(q[:, 0], YC-q[:, 1]))))
    pad = lambda E, f: f(np.concatenate([E[:, :, -7:-1], E, E[:, :, 1:7]], 2))[:, :, 6:-6]
    for it in range(6):
        E = np.zeros_like(X); big = 0.
        for f, d in enumerate(D):
            O = legs.push(tb.deform(X[f], bd), d, mg); l = np.linalg.norm(O, axis=1); m = np.maximum(l-free, 0)*(1-min(1., g_[f]*2)*(1-side)); O *= (m/np.maximum(l, 1e-9))[:, None]; big = max(big, m.max()); k = np.argsort(m); k = k[m[k] > 0]; E[f][i[k], j[k]] = O[k]
        E[:, :, 0] = E[:, :, -1] = np.where(np.linalg.norm(E[:, :, :1], axis=-1, keepdims=True) > np.linalg.norm(E[:, :, -1:], axis=-1, keepdims=True), E[:, :, :1], E[:, :, -1:])[:, :, 0]; hist.append(round(float(big*1000), 1))
        if it == 5: break
        bl2 = lambda q: CS.bl(CS.bl(q, 1, 1.0), 2, 1.2); w = pad((np.linalg.norm(E, axis=-1) > 0)*1., bl2); S_ = pad(E, bl2)/np.maximum(w, .40)[..., None]; S_ = CS.bl(np.concatenate([S_[-9:], S_, S_[:9]]), 0, 1.0)[9:-9] if loop else CS.bl(S_, 0, 1.0); X += S_*lim
    print("INS 치마 비키기 mm 되풀이마다", hist); return X
def offsets(o, tb, C, X, kinds):
    """점마다 뼈가 움직이기 전 공간에서의 이동량"""
    Q = CS.co(o.data).astype(float); id_ = np.where(Q[:, 2] < 1.115)[0]; q = Q[id_]; W = {k: w[id_] for k, w in CS.weights(o).items()}; bd = tb.bind(q); om = ss(1.115, 1.050, q[:, 2])[:, None]
    def gen():
        for k in kinds:
            for d, x in zip(C[k]["D"], X[k]): rq, t = CS.blend(d, W); yield (CS.qrot(rq*[1, -1, -1, -1], tb.deform(x, bd)-t)-q)*om
    return Q, id_, gen
