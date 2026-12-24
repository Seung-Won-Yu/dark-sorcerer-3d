"""망토 천 계산. 등 뒤 자락을 격자로 잡아 바람·관성·몸과의 부딪힘을 계산하고, 결과를 적은 수의 모양(셰이프 키)으로 줄여 동작에 담는다."""
import bpy, math, numpy as np; import drape, gait as G, bonefit as BF, staff as SF, anim as AN; from kit import co, ss
def bl(a, ax, sg):
    """표준편차 sg칸의 부드럽게 하기(가장자리는 늘려서)"""
    n = int(math.ceil(sg*3)); k = np.exp(-.5*(np.arange(-n, n+1)/sg)**2); k /= k.sum(); a = np.moveaxis(np.asarray(a, float), ax, 0); E = np.concatenate([np.repeat(a[:1], n, 0), a, np.repeat(a[-1:], n, 0)]); return np.moveaxis(sum(w*E[i:i+len(a)] for i, w in enumerate(k)), 0, ax)
NU, NV, ZT, ZP = 35, 38, 1.575, 1.475
# ---- 이중 사원수 스키닝(블렌더의 부피 유지와 같은 식) ----
def quat(R):
    t = np.trace(R); i = int(np.argmax(np.diag(R)))
    if t > 0: s = math.sqrt(t+1)*2; q = [s/4, (R[2,1]-R[1,2])/s, (R[0,2]-R[2,0])/s, (R[1,0]-R[0,1])/s]
    else: j, k = (i+1) % 3, (i+2) % 3; s = math.sqrt(1+R[i,i]-R[j,j]-R[k,k])*2; q = [0]*4; q[0] = (R[k,j]-R[j,k])/s; q[i+1] = s/4; q[j+1] = (R[j,i]+R[i,j])/s; q[k+1] = (R[k,i]+R[i,k])/s
    q = np.array(q); return q if q[0] >= 0 else -q
def qmul(a, b): w, v = a[..., :1], a[..., 1:]; x, u = b[..., :1], b[..., 1:]; return np.concatenate([w*x-(v*u).sum(-1, keepdims=True), w*u+x*v+np.cross(v, u)], -1)
def blend(D, W):
    """점마다의 강체 변환 (q, t). W: {뼈: 비율}"""
    Q = 0; E = 0
    for n, w in W.items(): R, t = D[n]; q = quat(R); e = .5*qmul(np.r_[0., t], q); Q = Q+w[:, None]*q; E = E+w[:, None]*e
    l = np.linalg.norm(Q, axis=1, keepdims=True); Q = Q/l; E = E/l; t = 2*qmul(E, Q*[1, -1, -1, -1])[:, 1:]; return Q, t
def qrot(q, v): u = q[:, 1:]; return v+2*np.cross(u, np.cross(u, v)+q[:, :1]*v)
def weights(o):
    N = len(o.data.vertices); W = {g.name: np.zeros(N) for g in o.vertex_groups}; nm = [g.name for g in o.vertex_groups]
    for i, v in enumerate(o.data.vertices):
        for g in v.groups: W[nm[g.group]][i] = g.weight
    s = sum(W.values()); return {k: w/s for k, w in W.items() if w.any()}
# ---- 격자와 점의 짝 ----
class Cage:
    def __init__(s, P):
        s.z = np.linspace(ZT, 0., NV); u = s.u = np.linspace(-1.04, 1.04, NU); zc = np.linspace(.02, ZT, 60); H = [P[np.abs(P[:, 2]-z) < .02] for z in zc]; f = lambda g: bl(np.array([g(q[q[:, 1] > -.30]) for q in H])[:, None], 0, 2.5)[:, 0]; s.zc, s.xl, s.xr = zc, f(lambda q: q[:, 0].min()), f(lambda q: q[:, 0].max()); m = P[:, 2] < ZT+.02; uu, r = s.uv(P[m]); S = np.zeros((NV, NU)); C = np.zeros((NV, NU)); i = np.clip(np.round(r).astype(int), 0, NV-1); j = np.clip(np.round((uu+1.04)/2.08*(NU-1)).astype(int), 0, NU-1); E = np.full((NV, NU), -9.); np.maximum.at(E, (i, j), P[m][:, 1]); w = np.maximum(ss(.055, .025, E[i, j]-P[m][:, 1]), 1e-4); np.add.at(S, (i, j), w*P[m][:, 1]); np.add.at(C, (i, j), w)      # 안으로 접힌 겹은 빼고 겉면만
        S, C = (bl(bl(q, 0, 1.6), 1, 1.6) for q in (S, C)); Y = S/np.maximum(C, 1e-6); xl, xr = np.interp(s.z, zc, s.xl), np.interp(s.z, zc, s.xr); X = (xl+xr)[:, None]/2+(xr-xl)[:, None]/2*u[None]; s.X = np.stack([X, Y, np.repeat(s.z[:, None], NU, 1)], -1)
        uu, r = s.uv(P[m]); q = s.fine(s.X); B = s.bary(uu, r); d = P[m][:, 1]-s.at(q, B)[:, 1]; s.inn = np.zeros((NV, NU)); np.maximum.at(s.inn, (i, j), -d); s.inn = np.clip(bl(bl(s.inn, 0, 1.), 1, 1.), 0, .06)
    def uv(s, P): xl, xr = np.interp(P[:, 2], s.zc, s.xl), np.interp(P[:, 2], s.zc, s.xr); return np.clip((2*P[:, 0]-xl-xr)/(xr-xl), -1.04, 1.04), np.clip((ZT-P[:, 2])/ZT*(NV-1), 0, NV-1)
    def fine(s, X): return drape.up2(drape.up2(X))
    def bary(s, u, r): a = np.clip((u+1.04)/2.08*(NU-1)*4, 0, (NU-1)*4-.001); b = np.clip(r*4, 0, (NV-1)*4-.001); return b.astype(int), a.astype(int), (b % 1)[:, None], (a % 1)[:, None]
    def at(s, F, B): i, j, b, a = B; return (F[i, j]*(1-a)+F[i, j+1]*a)*(1-b)+(F[i+1, j]*(1-a)+F[i+1, j+1]*a)*b
    def frames(s, F): U = np.gradient(F, axis=1); V = np.gradient(F, axis=0); e_ = lambda q: q/np.maximum(np.linalg.norm(q, axis=-1, keepdims=True), 1e-9); U = e_(U); N = e_(np.cross(U, V)); return np.stack([U, np.cross(N, U), N], -1)
    def bind(s, P): B = s.bary(*s.uv(P)); F = s.fine(s.X); d = P-s.at(F, B); K = s.at(s.frames(F).reshape(*F.shape[:2], 9), B).reshape(-1, 3, 3); return B, np.einsum("nji,nj->ni", K, d)
    def thin(s, bd, z, lim=.012, k=.08):
        """좁은 틈에 끼는 자리에서 안쪽으로 접힌 겹을 바깥 겹에 붙인다. z: 점의 쉬는 높이"""
        B, d = bd; d = d.copy(); w = ss(1.25, 1.05, z); n = d[:, 2]; m = np.where(n < -lim, -lim+(n+lim)*k, n); d[:, 2] = n*(1-w)+m*w; return B, d
    def deform(s, X, bd): B, d = bd; F = s.fine(X); K = s.at(s.frames(F).reshape(*F.shape[:2], 9), B).reshape(-1, 3, 3); return s.at(F, B)+np.einsum("nij,nj->ni", K, d)
# ---- 몸: 등 윤곽 높이판과 팔다리 캡슐 ----
class Bodyc:
    def __init__(s, cage, parts):
        T = np.vstack(parts); s.xs, s.zs = np.arange(-.46, .461, .02), np.arange(.70, 1.60, .02); A = np.full((len(s.zs), len(s.xs)), -.60); m = (T[:, 2] > .69) & (T[:, 2] < 1.60) & (np.abs(T[:, 0]) < .46); i, j = np.round((T[m][:, 2]-.70)/.02).astype(int).clip(0, len(s.zs)-1), np.round((T[m][:, 0]+.46)/.02).astype(int); np.maximum.at(A, (i, j), T[m][:, 1]); s.A = bl(bl(A, 0, .8), 1, .8)
        P = cage.X.reshape(-1, 3); s.m = np.minimum(cage.inn.ravel()+.006, P[:, 1]-s.hy(P)-.001); b = AN.body(); J = b.J; s.cap = []
        un = G.un; hl = b.AN-b.fd*.045+np.array([0, 0, -.045]); ba = b.AN+b.fd*.17+np.array([0, 0, -.075])
        for sd, q in (("L", np.ones(3)), ("R", G.MX)):
            for n, a, c, r0, r1 in (("Thigh", b.HP, b.KN, .115, .088), ("Shin", b.KN, b.AN, .092, .072), ("Foot", hl, ba, .082, .060), ("UpperArm", b.SH, b.EL, .095, .092), ("Forearm", b.EL, b.WR, .085, .062), ("Hand", b.WR, b.WR+un(b.WR-b.EL)*.13, .055, .050)):
                a, c = a*q, c*q; r = cage.inn.ravel()+(.030 if n in ("Shin", "Foot") else .010); s.cap.append((n+"."+sd, a, c, r0, r1, r))
        s.st = ((b.C0-b.U*b.LB)*G.MX, (b.C0+b.U*.93)*G.MX); s.lim = [np.minimum(1., s.gap(P, a, c, r0, r1, r)) for _, a, c, r0, r1, r in s.cap]
    def hy(s, P): fx = np.clip((P[:, 0]+.46)/.02, 0, len(s.xs)-1.001); fz = np.clip((P[:, 2]-.70)/.02, 0, len(s.zs)-1.001); i, j = fz.astype(int), fx.astype(int); fx, fz = fx-j, fz-i; A = s.A; y = (A[i, j]*(1-fx)+A[i, j+1]*fx)*(1-fz)+(A[i+1, j]*(1-fx)+A[i+1, j+1]*fx)*fz; return np.where((P[:, 2] < .70) | (np.abs(P[:, 0]) > .46), -9., y)
    def gap(s, P, a, c, r0, r1, m): t = np.clip(((P-a)@(c-a))/((c-a)@(c-a)), 0, 1); return np.linalg.norm(P-a-(c-a)*t[:, None], axis=1)/(r0+(r1-r0)*t+m)
    def coll(s, D, seat=False):
        C = [(D[n][0]@a+D[n][1], D[n][0]@c+D[n][1], r0, r1, m*0+.012 if seat and n[:4] in ("Shin", "Foot") else m, l) for (n, a, c, r0, r1, m), l in zip(s.cap, s.lim)]; Rc, tc = D["Spine"]; Rh, th = D["Chest"]; Rq, tq = D["Hips"]; R, t = D["Hand.R"]; sa, sc = R@s.st[0]+t, R@s.st[1]+t
        def f(x, w):
            sh = x.shape; P = x.reshape(-1, 3); hit = np.zeros(len(P), bool); fr = w.ravel() > .5
            for (Rm, tm), sel in (((Rh, th), P[:, 2]-tc[2]*0 > 1.30), ((Rq, tq), P[:, 2] <= 1.30)):
                k = np.where(sel & fr)[0]; L = (P[k]-tm)@Rm; e = s.hy(L)+s.m[k]-L[:, 1]; h = e > 0; L[h, 1] += e[h]; P[k[h]] = L[h]@Rm.T+tm; hit[k[h]] = True
            for a, c, r0, r1, m, l in C:                 # 팔다리는 천을 뒤쪽으로 민다
                d = c-a; T_ = np.clip(((P-a)@d)/(d@d), 0, 1); q = P-a-d*T_[:, None]; r = (r0+(r1-r0)*T_+m)*np.minimum(l, 1.); dd = np.einsum("ij,ij->i", q, q)
                if seat and r0 > .07 and abs(d[1]) > .5*abs(d[2]):      # 앉은 허벅지는 천을 아래로 누른다
                    k = np.where((dd < r*r) & fr)[0]; n_ = np.sqrt(np.maximum(r[k]**2-q[k, 0]**2-q[k, 1]**2, 0)); P[k, 2] -= np.minimum(np.maximum(n_+q[k, 2], 0), .03); hit[k] = True; continue
                k = np.where((dd < r*r) & fr & (q[:, 1] > -.10))[0]
                if len(k): qx = q[k, 0]**2+q[k, 2]**2; P[k, 1] += np.minimum(np.sqrt(np.maximum(r[k]**2-qx, 0))-q[k, 1], .03); hit[k] = True
            d = sc-sa; T_ = np.clip(((P-sa)@d)/(d@d), 0, 1); q = P-sa-d*T_[:, None]; r = .030+s.cap[0][5]; k = np.where((np.einsum("ij,ij->i", q, q) < r*r) & fr)[0]
            if len(k): P[k, 0] += np.minimum(np.sqrt(np.maximum(r[k]**2-q[k, 1]**2-q[k, 2]**2, 0))-q[k, 0], .02); hit[k] = True
            if seat: hit |= throne(P, fr)
            f_ = P[:, 2] < .014; P[f_, 2] = .014; hit |= f_; x[:] = P.reshape(sh); return hit.reshape(sh[:2])
        return f
def throne(P, fr, mg=.012):
    """왕좌(단 위 좌표): 좌판·팔걸이·등받이 안으로 들어온 점을 가까운 겉면으로 내보낸다"""
    x, y, z = P.T; hit = np.zeros(len(P), bool); f0, top = .185, .455
    k = np.where(fr & (np.abs(x) < .64) & (y > .070) & (z < .125+mg))[0]                                   # 받침
    a, b = z[k]-(.125+mg), (.070-mg)-y[k]; u = -a < y[k]-.070+mg; P[k[u], 2] = .125+mg; P[k[~u], 1] = .070-mg; hit[k] = True
    k = np.where(fr & (np.abs(x) < .50) & (y > f0-mg) & (z < top+mg))[0]; dz, dy = top+mg-P[k, 2], P[k, 1]-f0+mg; r = .045; e = np.where(dy < r, r-np.sqrt(np.maximum(r*r-(r-np.minimum(dy, r))**2, 0)), 0.); u = dz-e < dy; P[k[u], 2] = np.maximum(P[k[u], 2], top+mg-e[u]); P[k[~u], 1] = f0-mg; hit[k] = True      # 좌판: 앞 모서리는 둥글다
    s = np.sign(P[:, 0]); k = np.where(fr & (np.abs(P[:, 0]) > .47-mg) & (np.abs(P[:, 0]) < .78) & (P[:, 1] > .015) & (P[:, 2] < .762+mg))[0]; dx, dz, dy = np.abs(P[k, 0])-.47+mg, .762+mg-P[k, 2], P[k, 1]-.015; m = np.argmin(np.stack([dx, dz, dy]), 0); P[k[m == 0], 0] = s[k[m == 0]]*(.47-mg); P[k[m == 1], 2] = .762+mg; P[k[m == 2], 1] = .015; hit[k] = True
    k = np.where(fr & (P[:, 1] > 1.02))[0]; P[k, 1] = 1.02; hit[k] = True; return hit
def simulate(cage, bc, c, loop, sub=12, cd=.95, warm=3):
    """걸음 한 벌에 대한 격자 위치. 반복 동작은 몇 바퀴 돌린 뒤 이음매를 섞는다"""
    X0 = cage.X.reshape(-1, 3); W = BF.cape(X0); W = {k: np.asarray(w, float) for k, w in W.items() if np.any(w)}; t_ = sum(W.values()); W = {k: w/t_ for k, w in W.items()}; D = c["D"]; n = len(D); sk = lambda d: (lambda q: qrot(q[0], X0)+q[1])(blend(d, W)).reshape(NV, NU, 3); A = [sk(d) for d in D]; co_ = [bc.coll(d, c.get("seat", False)) for d in D]; pin = np.repeat((cage.z > ZP).astype(float)[:, None], NU, 1); cl = drape.Cloth(A[0], pin, bend=(.22, .10), shear=.45, rest=cage.X); C0 = cl.C; seq = list(range(n))*(warm+1) if loop else [0]*30+list(range(n)); out = []; h = 1/G.FPS/sub; tt = 0.; k0 = seq[0]; ph = np.arange(NU)*.55
    for q, f in enumerate(seq):
        sf = float(ss(24, 40, f)*(1-ss(236, 266, f))) if c.get("seat") else 0.; cl.C = C0 if not sf else [(p_, q_, L_, k_*(1-1.*sf) if k_ in (.22, .10) else k_) for p_, q_, L_, k_ in C0]; g = seq[q-1] if q else f; v = float(c["v"][f]); w_ = float(c["w"][f]); p = c["ph"][f]*2*math.pi
        for i in range(sub):
            s_ = (i+1)/sub; cl.a = A[g]*(1-s_)+A[f]*s_; U = np.gradient(cl.x, axis=1); V = np.gradient(cl.x, axis=0); N = np.cross(U, V); N = N/np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9); r_ = cage.z[:, None]; gust = np.sin(2*p+ph[None]*1.0+r_*3.)*(.10+.26*w_)+np.sin(1*p-ph[None]*.6+r_*5.)*(.10+.16*w_); air = np.stack([.25*w_*np.sin(p+r_*2)+0*gust, np.full_like(gust, v*(1+.05*w_))*(1+gust*.55), .45*w_*v*.35+0*gust], -1); rel = air-cl.v; vn = (rel*N).sum(-1, keepdims=True); a = cd*vn*np.abs(vn)*N+.35*rel; ks = 26.
            if "om" in c:                                    # 몸과 함께 도는 좌표: 공기는 반대로 흐르고, 천은 원심력으로 퍼진다
                om, al = (c[k_][g]*(1-s_)+c[k_][f]*s_ for k_ in ("om", "al")); x_, y_ = cl.x[..., 0], cl.x[..., 1]; rel = rel+np.stack([om*y_, -om*x_, 0*x_], -1); vn = (rel*N).sum(-1, keepdims=True); a = cd*vn*np.abs(vn)*N+.35*rel; vx, vy = cl.v[..., 0], cl.v[..., 1]; q_ = min(1., abs(om)/2.); a[..., 0] += 1.7*om*om*x_+al*y_+2*om*vy; a[..., 1] += 1.7*om*om*(y_+.05)-al*x_-2*om*vx; a[..., 2] += 1.3*q_; ks = 26.*(1-.82*q_)
            a[..., 0] += ks*(cl.a[..., 0]-cl.x[..., 0]); cl.step(h, co_[f] if i >= sub/2 else co_[g], damp=.35, it=3, fr=.25+.45*sf, wind=a)
        out.append(cl.x.copy())
    X = np.array(out)
    if not loop: return X[30:]
    a, b = X[-2*n:-n], X[-n:]; s_ = (np.arange(n)/n)[:, None, None, None]; return b*(1-s_)+a*s_
class Legs:
    """부츠와 정강이 보호대의 실제 겉면을 다리 축 둘레의 반지름 표로 만들어 둔다(왼쪽 기준)"""
    def __init__(s, P):
        b = AN.body(); P = P[P[:, 0] > 0]; s.M = {}
        for n, sel, a, c in (("Shin.", P[:, 2] > .10, b.KN, b.AN), ("Foot.", P[:, 2] < .15, b.AN-b.fd*.05+np.array([0, 0, -.045]), b.AN+b.fd*.17+np.array([0, 0, -.070]))):
            e = G.un(c-a); u = G.un(np.cross(e, np.array([0, 1., 0]) if n == "Shin." else np.array([0, 0, 1.]))); w = np.cross(e, u); q = P[sel]-a; h = q@e; k = (h > -.08) & (h < np.linalg.norm(c-a)+.08); q, h = q[k], h[k]; h0, h1 = h.min(), h.max(); H = np.zeros((30, 40)); i = np.clip(((h-h0)/(h1-h0)*29).round().astype(int), 0, 29); j = ((np.arctan2(q@w, q@u)/G.TAU % 1)*40).astype(int) % 40; np.maximum.at(H, (i, j), np.hypot(q@u, q@w))
            for _ in range(2): E = np.pad(np.concatenate([H[:, -1:], H, H[:, :1]], 1), ((1, 1), (0, 0)), "edge"); H = np.max([E[x:x+30, y:y+40] for x in range(3) for y in range(3)], 0)
            s.M[n] = (a, e, u, w, h0, h1, H)
    def push(s, P, d, mg):
        """점마다 겉면 밖으로 나가야 할 양(무대 좌표)"""
        O = np.zeros_like(P)
        for n, (a, e, u, w, h0, h1, H) in s.M.items():
            for sd, m in (("L", np.ones(3)), ("R", G.MX)):
                R, t = d[n+sd]; q = ((P-t)@R)*m-a; h = q@e; x, y = q@u, q@w; r = np.hypot(x, y); k = np.where((h > h0) & (h < h1) & (r < H.max()+mg))[0]
                if not len(k): continue
                i = (h[k]-h0)/(h1-h0)*29; i0 = np.minimum(i.astype(int), 28); f = i-i0; j = (np.arctan2(y[k], x[k])/G.TAU % 1)*40-.5; j0 = np.floor(j).astype(int); g = j-j0; j1 = (j0+1) % 40; j0 = j0 % 40; z = (H[i0, j0]*(1-g)+H[i0, j1]*g)*(1-f)+(H[i0+1, j0]*(1-g)+H[i0+1, j1]*g)*f; o = z+mg-r[k]; v = o > 0; k, o = k[v], o[v]
                if len(k): D = ((x[k]/r[k])[:, None]*u+(y[k]/r[k])[:, None]*w)*m@R.T; D[:, 2] = np.maximum(D[:, 2], 0); D = G.un(D+1e-9)*o[:, None]; b_ = np.linalg.norm(D, axis=1) > np.linalg.norm(O[k], axis=1); O[k[b_]] = D[b_]
        return O
def clear(cage, X, D, loop, P, legs, mg=.007):
    """부츠·정강이에 닿는 자락을 비켜 가게 한다. 실제 천의 점으로 재고, 민 양은 격자 위에서 옆 칸과 앞뒤 프레임으로 부드럽게 번진다"""
    X = np.array(X, float); q = P[P[:, 2] < .95]; bd = cage.bind(q); u, r = cage.uv(q); i = np.round(r).astype(int); j = np.clip(np.round((u+1.04)/2.08*(NU-1)).astype(int), 0, NU-1); hist = []
    for it in range(6):
        E = np.zeros_like(X); big = 0.
        for f, d in enumerate(D):
            T = cage.deform(X[f], bd); O = legs.push(T, d, mg); l = np.linalg.norm(O, axis=1); big = max(big, l.max()); k = np.argsort(l); k = k[l[k] > 0]; E[f][i[k], j[k]] = O[k]                     # 같은 칸에서는 가장 많이 나가야 할 점이 남는다
        hist.append(round(float(big*1000), 1))
        if it == 5: break
        g = np.linalg.norm(E, axis=-1); w = bl(bl((g > 0)*1., 1, 1.3), 2, 1.0); S_ = bl(bl(E, 1, 1.3), 2, 1.0)/np.maximum(w, .35)[..., None]; k_ = 5; S_ = bl(np.concatenate([S_[-3*k_:], S_, S_[:3*k_]]), 0, 1.3)[3*k_:-3*k_] if loop else bl(S_, 0, 1.3); X += S_
    print("INS 다리 비키기 mm 되풀이마다", hist); return X
def hang(X, v, top=11, slope=.02, wide=4, sg=2.2):
    """멈춰 있을 때 천이 다리에 감겨 몸 윤곽이 드러나지 않게, 가장 튀어나온 곳에서 바로 아래로 떨어지는 모양으로 다듬는다. X: 프레임×줄×칸×3, v: 프레임별 바람(서 있을 때 .32)"""
    X = np.array(X, float); s_ = ss(.85, .38, np.asarray(v, float)); s_ = np.minimum(s_, bl(s_, 0, 5.))[:, None, None]; Y = X[:, top:, :, 1]; dz = (np.arange(NV-top)*ZT/(NV-1)*slope)[None, :, None]; T = np.maximum.accumulate(Y+dz, 1)-dz; E = np.concatenate([np.repeat(T[:, :, :1], wide, 2), T, np.repeat(T[:, :, -1:], wide, 2)], 2); T = bl(np.max([E[:, :, i:i+NU]-abs(i-wide)*.006 for i in range(2*wide+1)], 0), 2, sg); T = bl(np.maximum(T, Y), 1, 1.); g = np.clip(np.arange(NV-top)/4, 0, 1)[None, :, None]; X[:, top:, :, 1] = Y+.12*np.tanh(np.maximum(T-Y, 0)/.12)*s_*g; return X
