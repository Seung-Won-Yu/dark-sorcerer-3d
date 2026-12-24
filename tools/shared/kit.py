"""판금 제작 도구: 팔다리 곡선을 따라 몸을 감싸는 판을 촘촘한 격자로 만들고 돋을새김·테두리·리벳을 실제 형상으로 넣는다"""
import sys, os; sys.dont_write_bytecode = True; HERE2 = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE2]
from gear import *
BZ = np.load(os.path.join(HERE2, "body.npz")); JJ = {k[2:]: BZ[k] for k in BZ.files if k.startswith("J_")}; FLOOR = float(BZ["v2"][:, 2].min())
def un1(v): return v/(np.linalg.norm(v, axis=-1, keepdims=True)+1e-12)
def part(keep, lv=1):
    """몸에서 조건에 맞는 부분만 떼어 충돌 판정용으로"""
    v, f, r = BZ[f"v{lv}"], BZ[f"f{lv}"], BZ[f"r{lv}"]; k = keep(v, r); q = f[k[f].all(1)]; return BVHTree.FromPolygons(v.tolist(), q.tolist())
class Limb:
    """부드러운 중심선 + 방향틀. 각도 0=앞(A), 90=바깥(B)"""
    def __init__(s, pts, A=(0,-1,0), B=(1,0,0), sm=.03, ext=.12):
        P = np.array(pts, float); P = np.vstack([P[0]-un1(P[1]-P[0])*ext, P, P[-1]+un1(P[-1]-P[-2])*ext]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; s.x = np.arange(0, L[-1], .002); C = np.stack([np.interp(s.x, L, P[:, i]) for i in range(3)], 1); n = int(sm/.002)
        if n:
            k = np.exp(-.5*(np.arange(-3*n, 3*n+1)/n)**2); k /= k.sum(); pad = np.vstack([C[:1]-(C[1]-C[0])*np.arange(3*n, 0, -1)[:, None], C, C[-1:]+(C[-1]-C[-2])*np.arange(1, 3*n+1)[:, None]]); C = np.stack([np.convolve(pad[:, i], k, "valid") for i in range(3)], 1)
        s.x = s.x-ext; s.C = C; T_ = un1(np.gradient(C, axis=0)); A = np.array(A, float); a = un1(A-T_*(T_@A)[:, None]); b = np.cross(T_, a); b *= np.sign((b@np.array(B, float)).mean()); s.T, s.A, s.B = T_, a, b
    def g(s, Q, h): return np.stack([np.interp(h, s.x, Q[:, i]) for i in range(3)], -1)
    def d(s, h, th): return un1(s.g(s.A, h)*np.cos(th)[..., None]+s.g(s.B, h)*np.sin(th)[..., None])
    def pt(s, h, th, r): return s.g(s.C, h)+s.d(h, th)*np.asarray(r)[..., None]
def bl(a, ax, n, wrap=False):
    for _ in range(n):
        u = np.roll(a, 1, ax); d = np.roll(a, -1, ax)
        if not wrap: sl = [slice(None)]*a.ndim; sl[ax] = 0; u[tuple(sl)] = a[tuple(sl)]; sl[ax] = -1; d[tuple(sl)] = a[tuple(sl)]
        a = a*.5+(u+d)*.25
    return a
class Env:
    """중심선에서 본 몸 바깥 반지름 표(부드럽게)"""
    def __init__(s, limb, trees, h0, h1, rmax=.2, nh=64, nt=120, gr=(1,1), sm=(4,5), hull=False):
        s.h = np.linspace(h0, h1, nh); s.t = np.arange(nt)*2*math.pi/nt; a = np.full((nh, nt), np.nan); C = limb.g(limb.C, s.h)
        for i in range(nh):
            D = limb.d(np.full(nt, s.h[i]), s.t)
            for j in range(nt):
                hs = [t.ray_cast(V(C[i]+D[j]*rmax), V(-D[j]), rmax) for t in trees]; hs = [rmax-q[3] for q in hs if q[0] is not None]
                if hs: a[i, j] = max(hs)
            ok = ~np.isnan(a[i])
            if ok.any(): a[i] = np.interp(s.t, s.t[ok], a[i][ok], period=2*math.pi)
            if hull and ok.any():                                         # 두 다리를 함께 감싸는 볼록 윤곽
                x, y = a[i]*np.cos(s.t), a[i]*np.sin(s.t); sup = (x[:, None]*np.cos(s.t)+y[:, None]*np.sin(s.t)).max(0); a[i] = np.array([min(sup[k]/max(math.cos(s.t[k]-t), 1e-3) for k in range(nt) if math.cos(s.t[k]-t) > .05) for t in s.t])
        ok = ~np.isnan(a).any(1); a = np.stack([np.interp(s.h, s.h[ok], a[ok, j]) for j in range(nt)], 1); raw = a.copy()
        for k in range(1, gr[0]+1): a = np.maximum(a, np.maximum(np.vstack([raw[k:], raw[-k:]]), np.vstack([raw[:k], raw[:-k]])))
        for k in range(1, gr[1]+1): a = np.maximum(a, np.maximum(np.roll(raw, k, 1), np.roll(raw, -k, 1)))
        s.a = bl(bl(a, 0, sm[0]**2), 1, sm[1]**2, True); s.nt = nt
    def __call__(s, h, th):
        x = np.clip((h-s.h[0])/(s.h[1]-s.h[0]), 0, len(s.h)-1.001); y = (th/(2*math.pi)*s.nt) % s.nt; i = x.astype(int); j = y.astype(int) % s.nt; fx = x-i; fy = y-np.floor(y); k = (j+1) % s.nt; return (s.a[i, j]*(1-fy)+s.a[i, k]*fy)*(1-fx)+(s.a[i+1, j]*(1-fy)+s.a[i+1, k]*fy)*fx
def fast(name, v, f, mat, uv=None, **at):
    v = np.asarray(v, np.float32); f = np.asarray(f, np.int32); k = f.shape[1]; me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel()); me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, k, dtype=np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(f), bool)); me.update(calc_edges=True)
    if uv is not None: l = me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv", np.asarray(uv, np.float32)[f.ravel()].ravel())
    for n, a in at.items(): (vattr if np.asarray(a).ndim == 2 else fattr)(me, n, a)
    return link(name, me, mat)
PROXY = []; LOC = [None]; RIV = []; ITEMS = {}; RQ = 1.5
def flip(o, name=None):
    """반대쪽: 같은 메시를 거울로"""
    q = bpy.data.objects.new((name or o.name[:-1])+"R", o.data); bpy.context.scene.collection.objects.link(q); q.scale = (-1, 1, 1); return q
def cn(v): return v if callable(v) else (lambda x: np.full_like(np.asarray(x, float), v))
def grid_n(P): a = np.gradient(P, axis=1); b = np.gradient(P, axis=0); return un1(np.cross(a, b))
def plate(name, L, R, th, hh, off=0., res=.0012, thick=.0028, rim=(.0048,.0015), relief=None, prof=None, corner=.012, mat="판금", riv=(), mir=True, attrs=None, proxy=True, hem=.014, band=None, dec=None, rq=None, tip=False):
    res = res*(rq or (RQ if res > .0008 else 1)); a0, a1 = cn(th[0]), cn(th[1]); h0, h1 = cn(hh[0]), cn(hh[1]); m = np.array([.5]); tm = np.radians(a0(m)+(a1(m)-a0(m))*np.linspace(0, 1, 40)); hm = np.full(40, float((h0(m)+h1(m))[0]/2)); W_ = np.linalg.norm(np.diff(L.pt(hm, tm, R(hm, tm)+off), axis=0), axis=1).sum(); Hl = float(np.abs(h1(m)-h0(m))[0]); nu, nv = max(8, int(W_/res)), max(6, int(Hl/res))
    S_, T_ = np.meshgrid(np.linspace(0, 1, nu), 1-(1-np.linspace(0, 1, nv))**2 if tip else np.linspace(0, 1, nv)); TH = np.radians(a0(T_)+(a1(T_)-a0(T_))*S_); x = np.minimum(S_, 1-S_)*W_; ci = np.where(x < corner, corner-np.sqrt(np.maximum(corner**2-(corner-x)**2, 0)), 0) if corner else 0; sg = np.sign(h1(m)-h0(m))[0]; A, B_ = h0(S_)+ci*sg, h1(S_)-ci*sg; H = A+(B_-A)*T_; r = R(H, TH)+off
    if prof: r = r+prof(S_, T_, TH, H)
    P = L.pt(H, TH, r); u = np.concatenate([np.zeros((nv, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1); v = np.concatenate([np.zeros((1, nu)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), 0)], 0); de = np.minimum(np.minimum(u, u[:, -1:]-u), np.minimum(v, v[-1:]-v)); U = u-u[:, -1:]/2
    N = grid_n(P); fl = (N*L.d(H, TH)).sum(-1).mean() < 0; N = -N if fl else N; N = un1(bl(bl(N, 0, 2), 1, 2)); Z = np.zeros_like(U)
    if rim: rw, rh = rim; q = de/rw; Z += rh*np.clip(1-np.abs(2*q-1)**3.2, 0, 1)*(q < 1)-.0006*np.exp(-((de-rw-.0011)/.0007)**2)
    else: rr = .0011; Z -= (u[:, -1:] > .03)*np.where(de < rr, rr-np.sqrt(np.maximum(rr*rr-(rr-de)**2, 0)), 0)
    ex = {"trim": 1-ss(rim[0]*.92, rim[0]*1.08, de) if rim else np.zeros_like(U)}
    if dec and not dec[1]:                                         # 문장 가운데서 잰 표면 거리(면이 휘어도 찌그러지지 않게)
        i_ = int(np.argmin(np.abs(v[:, nu//2]-v[:, nu//2].max()*dec[2]))); j_ = nu//2; tu = un1(P[i_, j_+1]-P[i_, j_-1]); tv = P[i_+1, j_]-P[i_-1, j_]; tv = un1(tv-tu*tv.dot(tu)); D3 = P-P[i_, j_]; px_, py_ = D3@tu, D3@tv; k_ = np.linalg.norm(D3, axis=-1)/np.maximum(np.hypot(px_, py_), 1e-6); LOC[0] = (px_*k_, py_*k_)
    if relief:
        q = relief(U, v, S_, T_, de); q, e2 = q if isinstance(q, tuple) else (q, {}); Z = Z+q; ex["trim"] = np.maximum(ex["trim"], e2.pop("trim", 0)); ex.update(e2)
    vec = {}
    if band:                                                       # 덩굴 띠: (폭, 두를 가장자리, 테두리에서 띈 거리)
        bw, be, b0 = band; far = np.full_like(U, 9.); D_ = dict(s0=u, s1=u[:, -1:]-u, t0=v, t1=v[-1:]-v); du = np.minimum(D_["s0"] if "s0" in be else far, D_["s1"] if "s1" in be else far); dv = np.minimum(D_["t0"] if "t0" in be else far, D_["t1"] if "t1" in be else far); vec["bnd"] = np.stack([du-b0, dv-b0, np.full_like(U, bw)], -1)
    if dec: k_, uc, vc, su, sv_ = dec; xl_, yl_ = LOC[0] if not uc else (np.abs(U)-uc, v-v.max()*vc); vec["orn"] = np.stack([xl_/su, yl_/sv_, np.full_like(U, k_+.5)], -1)
    P = P+N*Z[..., None]; cav = np.clip((bl(bl(Z, 0, 9), 1, 9)-Z)/.00042, -1, 1); uv = np.stack([U, v], -1); N2 = grid_n(P); N2 = -N2 if fl else N2
    idx = np.arange(nu*nv).reshape(nv, nu); F = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4); lp = np.r_[idx[0, :], idx[1:, -1], idx[-1, -2::-1], idx[-2:0:-1, 0]]; inn = np.r_[idx[3, :], idx[1:, -4], idx[-4, -2::-1], idx[-2:0:-1, 3]]; p = P.reshape(-1, 3); nb = un1(bl(N.reshape(-1, 3)[lp], 0, 4, True)); E0 = p[lp]-p[inn]; pl = bl(p[lp], 0, 2, True); E = np.cross(nb, np.roll(pl, -2, 0)-np.roll(pl, 2, 0)); E = E*np.sign((E*E0).sum()); E = un1(bl(un1(E), 0, 3, True)); E = un1(E-nb*(E*nb).sum(1)[:, None]); E[np.linalg.norm(np.roll(pl, -2, 0)-np.roll(pl, 2, 0), axis=1) < .0012] = 0; E = E*np.clip(np.repeat(u[:, -1:], nu, 1).ravel()[lp]/.16, 0, 1)[:, None]**1.5 if tip else E; n0 = nu*nv; k = len(lp)
    rings = [p[lp]-nb*thick*.4+E*thick*.22, p[lp]-nb*thick, p[lp]-nb*(thick+.0004)-E*hem]; V_ = np.vstack([p]+rings); ids = [lp]+[n0+i*k+np.arange(k) for i in range(3)]; SK = np.vstack([np.stack([a, b, np.roll(b, -1), np.roll(a, -1)], -1) for a, b in zip(ids[:-1], ids[1:])]); F = np.vstack([F, SK]); F = F[:, ::-1] if fl else F
    ext = lambda a, c: np.r_[np.asarray(a).ravel(), np.tile(np.asarray(a).ravel()[lp], 2), np.full(k, c)]
    o = fast(name, V_, F, mat, np.vstack([uv.reshape(-1, 2)]+[uv.reshape(-1, 2)[lp]]*3), cav=np.r_[cav.ravel(), np.full(k, -.55), np.full(k, .2), np.full(k, .8)], edge=ext(de, 0), rest=V_, **{n: ext(a, 0) for n, a in {**ex}.items()}, **{n: np.stack([ext(a[..., i], a[0, 0, i] if n == "bnd" and i == 2 else -9.) for i in range(3)], -1) for n, a in vec.items()})
    for e, ins, sp, rad_ in riv:                                       # 가장자리를 따라 리벳
        ar, tot = (v, v[-1:]) if e[0] == "t" else (u, u[:, -1:])
        if e[0] == "t": ii = np.argmin(np.abs((ar if e[1] == "0" else tot-ar)-ins), 0); q = np.stack([ii, np.arange(nu)], 1)
        else: jj = np.argmin(np.abs((ar if e[1] == "0" else tot-ar)-ins), 1); q = np.stack([np.arange(nv), jj], 1)
        X = P[q[:, 0], q[:, 1]]; Y = N[q[:, 0], q[:, 1]]; s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]; g0 = ins*1.05+.002; c = max(2, int(round((s_[-1]-2*g0)/sp))+1)
        for w in np.linspace(g0, s_[-1]-g0, c): i = np.searchsorted(s_, w); RIV.append((X[min(i, len(X)-1)], Y[min(i, len(X)-1)], rad_, mir, name))
    if proxy: st = max(1, int(.009/res)); a, b = np.unique(np.r_[np.arange(0, nv, st), nv-1]), np.unique(np.r_[np.arange(0, nu, st), nu-1]); q = P[np.ix_(a, b)]; i2 = np.arange(len(a)*len(b)).reshape(len(a), len(b)); f2 = np.stack([i2[:-1, :-1], i2[:-1, 1:], i2[1:, 1:], i2[1:, :-1]], -1).reshape(-1, 4); f2 = f2[:, ::-1] if fl else f2; PROXY.append((q.reshape(-1, 3), f2)); mir and PROXY.append((q.reshape(-1, 3)*[-1, 1, 1], f2[:, ::-1]))
    if mir: flip(o)
    ITEMS[name] = dict(P=P, N=N2, U=U, V=v, o=o); return ITEMS[name]
def tubeg(name, L, R, h0, h1, res, mat, relief, th=(0, 360), mir=True, proxy=True, tilt=None, ends=.006):
    """팔다리를 한 바퀴 감싸는 천 통"""
    hs = np.arange(h0, h1, res); W_ = 2*math.pi*float(np.mean(R(np.full(8, (h0+h1)/2), np.arange(8)*.78))); nu = int(W_/res); TH, H = np.meshgrid(np.arange(nu)*2*math.pi/nu, hs)
    if tilt: H = H+tilt(TH)
    r = R(H, TH); z, cav = relief(H, TH, r); e = np.minimum(np.arange(len(hs)), len(hs)-1-np.arange(len(hs)))[:, None]*res; z = z-np.where(e < ends, ends-np.sqrt(np.maximum(ends**2-(ends-e)**2, 0)), 0); P = L.pt(H, TH, r+z); n = len(hs); f = np.array([(i*nu+j, i*nu+(j+1) % nu, (i+1)*nu+(j+1) % nu, (i+1)*nu+j) for i in range(n-1) for j in range(nu)]); N = grid_n(P); f = f[:, ::-1] if (N*L.d(H, TH)).sum(-1).mean() < 0 else f
    uv = np.stack([TH*W_/(2*math.pi), H], -1).reshape(-1, 2); o = fast(name, P.reshape(-1, 3), f, mat, uv, cav=cav.ravel(), rest=P.reshape(-1, 3), edge=np.broadcast_to(e, H.shape).ravel())
    l = np.array([o.data.loops[i].vertex_index for i in range(0)]) if False else None; me = o.data; u_ = me.uv_layers[0]; a = np.empty(len(me.loops)*2, np.float32); u_.data.foreach_get("uv", a); a = a.reshape(-1, 4, 2); w = (a[..., 0].max(1)-a[..., 0].min(1)) > W_*.5; a[w, :, 0] = np.where(a[w, :, 0] < W_*.5, a[w, :, 0]+W_, a[w, :, 0]); u_.data.foreach_set("uv", a.ravel())
    if proxy: st = max(1, int(.012/res)); q = P[::st, ::st]; a_, b_ = q.shape[:2]; f2 = np.array([(i*b_+j, i*b_+(j+1) % b_, (i+1)*b_+(j+1) % b_, (i+1)*b_+j) for i in range(a_-1) for j in range(b_)]); PROXY.append((q.reshape(-1, 3), f2)); mir and PROXY.append((q.reshape(-1, 3)*[-1, 1, 1], f2[:, ::-1]))
    if mir: flip(o)
    return o
# ---- 돋을새김 ----
def starz(x, y, R, r2, b1, b2, h):
    """능선이 선 팔각별(형상)"""
    r = np.hypot(x, y); an = np.arctan2(y, x); f = lambda q, tip, b: np.where(r*np.cos(q) < tip, np.clip(b*(1-r*np.cos(q)/tip)-r*np.sin(q), 0, None), 0); a4 = np.abs(np.angle(np.exp(4j*an)))/4; a8 = np.abs(np.angle(np.exp(4j*(an+math.pi/4))))/4; return np.maximum(np.maximum(f(a4, R, b1)/b1, f(a8, r2, b2)/b2*.85)*h, np.sqrt(np.clip(1-(r/(b1*.85))**2, 0, 1))*h*1.1)
def flute(S_, n, v, lo, hi, d, arch=.012):
    """날이 선 세로 홈(플루팅): 양 끝은 둥글게 닫힌다"""
    q = 2*np.abs((S_*n) % 1-.5); return -d*(1-q**2)*ss(0, .012, v-lo-arch*q**2)*ss(0, .012, hi-arch*q**2-v)
def box(u, v, w, h, r=0.): a = np.abs(u)-w+r; b = np.abs(v)-h+r; return np.minimum(np.maximum(a, b), 0)+np.hypot(np.maximum(a, 0), np.maximum(b, 0))-r
def up(d, h, w=.0008): return h*(1-ss(-w, w, d))
def groove(d, w, h): return -h*(1-ss(w*.35, w, np.abs(d)))
def vnz(p, sc, seed=0):
    """3차원 값 잡음"""
    q = np.asarray(p)*sc; i = np.floor(q).astype(np.int64); f = q-i; f = f*f*(3-2*f); r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): n = (i[..., 0]+a)*73856093 ^ (i[..., 1]+b)*19349663 ^ (i[..., 2]+c)*83492791 ^ (seed*2654435761); n = (n*(n*n*15731+789221)+1376312589) & 0x7fffffff; r = r+(n/0x7fffffff)*(f[..., 0] if a else 1-f[..., 0])*(f[..., 1] if b else 1-f[..., 1])*(f[..., 2] if c else 1-f[..., 2])
    return r
def bars(u, v, n, gap, w, h, dz, depth, slope=.55):
    """이 인물의 문장: 가운데가 가장 긴 세로 틈 묶음"""
    z = np.zeros_like(u)
    for i in range(n): c = (i-(n-1)/2)*gap; k = abs(c); z = z+groove(np.maximum(box(u-c, v+k*slope*0, w, h-k*slope, w), 0), w*.55, depth)*1.
    return z+0*dz
GROUP = [("마스크", ("마스크", "투구")), ("속두건", ("속두건",)), ("어깨갑옷", ("견갑",)), ("팔보호대", ("상완갑", "팔꿈치", "완갑", "손목판", "손등판")), ("장갑", ("장갑",)), ("팔속옷", ("팔감은천", "아마띠")), ("흉갑", ("튜닉", "가슴판", "조각가슴", "끈가슴", "목")), ("하의갑옷", ("속자락", "겉자락", "치마판", "뒤치마판", "조각치마", "끈치마", "옆판")), ("벨트", ("벨트", "버클")), ("가죽바지", ("다리",)), ("정강이보호대", ("무릎", "정강이")), ("부츠", ("발", "뒤꿈치", "밑창")), ("장식판과체인", ("장식판", "체인")), ("후드", ("후드", "어깨천")), ("망토", ("망토",))]
def group(n): n = n[3:] if n.startswith("리벳_") else n; return next((g for g, k in GROUP if n.startswith(k)), None)
def rivets():
    pr = [(1., -.25), (1.02, .05), (.95, .30), (.72, .58), (.38, .76), (.0, .82)]; m = 12; ang = np.arange(m)*2*math.pi/m; by = {}
    for x, y, r, mir, nm in RIV: by.setdefault(group(nm), []).append((x, y, r, mir, nm))
    for g, L in by.items():
        VV, FF, n, SR = [], [], 0, []
        for x, y, r, mir, nm in L:
            y = y/np.linalg.norm(y); a = np.cross(y, [.3, .5, .8]); a /= np.linalg.norm(a); b = np.cross(y, a)
            for s in ((1, -1) if mir else (1,)):
                pts = np.vstack([x+(a*np.cos(t)+b*np.sin(t))*r*k+y*r*h for k, h in pr for t in ang])*[s, 1, 1]; fc = np.array([(i*m+j, i*m+(j+1) % m, (i+1)*m+(j+1) % m, (i+1)*m+j) for i in range(len(pr)-1) for j in range(m)])+n; FF.append(fc[:, ::-1] if s < 0 else fc); VV.append(pts); n += len(pts); SR.append((nm, len(pts)))
        v = np.vstack(VV); fast("리벳_"+dict(GROUP)[g][0], v, np.vstack(FF), "리벳쇠", rest=v, cav=np.full(len(v), -.3)); RSRC["리벳_"+dict(GROUP)[g][0]] = SR
RSRC = {}
def assemble(skin=None, rig=None, bind=None):
    """부위마다 오브젝트 하나로 합친다"""
    dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene; by = {}; rng = random.Random(7)
    for o in list(sc.objects):
        g = group(o.name) if o.type == "MESH" else None
        if g: by.setdefault(g, []).append(o)
    for g, L in by.items():
        T_ = []
        for o in L:
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); mw = o.matrix_world.copy(); me.transform(mw)
            if mw.determinant() < 0: me.flip_normals()
            fattr(me, "rnd", np.full(len(me.vertices), rng.random()))
            if skin:
                P_ = co(me).astype(float); wd = {}; i0 = 0
                for nm, k_ in RSRC.get(o.name, [(o.name, len(P_))]):
                    for b_, w_ in skin(nm, P_[i0:i0+k_]).items(): wd.setdefault(b_, np.zeros(len(P_)))[i0:i0+k_] = w_
                    i0 += k_
                for b_, w_ in wd.items(): fattr(me, "w:"+b_, w_)
            if skin:                                      # 체형 변형: 가중치를 정한 뒤 모든 부품을 같은 규칙으로 옮긴다
                import warp; Q_ = warp.W(P_); me.vertices.foreach_set("co", (warp.rigid(P_, Q_) if o.name.startswith(("장식판", "조각", "팔꿈치원반", "무릎원반", "정강이잠금", "발목원반")) else Q_).astype(np.float32).ravel()); me.update()
            q = bpy.data.objects.new("t", me); sc.collection.objects.link(q); T_.append(q)
        for o in L: bpy.data.objects.remove(o)
        bpy.ops.object.select_all(action="DESELECT"); [q.select_set(True) for q in T_]; bpy.context.view_layer.objects.active = T_[0]; bpy.ops.object.join(); q = bpy.context.view_layer.objects.active; q.name = g; q.data.name = g; print("부위", g, len(L), "조각 →", len(q.data.vertices))
    for m in list(bpy.data.meshes):
        if not m.users: bpy.data.meshes.remove(m)
    used = {n.attribute_name for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes if n.type == "ATTRIBUTE"}
    for g in by:                                             # 재질이 쓰지 않는 정보는 버려 용량을 줄인다
        me = bpy.data.objects[g].data; [me.attributes.remove(me.attributes[n]) for n in [a.name for a in me.attributes if a.domain == "POINT" and not a.is_required and not a.is_internal and a.name not in used and not a.name.startswith("w:")]]
        if bind: bind(bpy.data.objects[g], rig)
def disc(name, pos, nor, prof, mat, n=56, mir=True):
    b = lathe(prof, n=n); z = V(nor).normalized(); o = add([b], name, mat, M.Translation(V(pos)) @ z.to_track_quat("Z", "Y").to_matrix().to_4x4()); me = o.data; me.transform(o.matrix_world); o.matrix_world = M(); p = co(me); vattr(me, "rest", p); fattr(me, "cav", np.zeros(len(p))); q = o.modifiers.new("모서리", "BEVEL"); q.width = .0009; q.segments = 3; q.limit_method = "ANGLE"; q.angle_limit = rad(28)
    if mir: flip(o)
    return o
# ---- 재질 ----
IMG = {}
def tex(t, im, u, v, ext="REPEAT", interp="Linear"):
    x = t.n("TexImage"); x.image = im; x.extension = ext; x.interpolation = interp; c = t.n("CombineXYZ"); t.put(c.inputs[0], u); t.put(c.inputs[1], v); t.l(c.outputs[0], x.inputs[0]); s = t.n("SeparateColor"); t.l(x.outputs[0], s.inputs[0]); return s.outputs
def engrave(t):
    """가장자리 덩굴 띠와 문장을 읽어 (높이, 금, 어두운 바탕)으로 돌려준다. 모서리는 작은 별 문장으로 맺는다."""
    if not IMG: import ornament; IMG.update(ornament.images())
    M_ = t.math; mul = lambda *a: a[0] if len(a) == 1 else M_("MULTIPLY", a[0], mul(*a[1:])); gt = lambda a, b: M_("GREATER_THAN", a, b); lt = lambda a, b: M_("LESS_THAN", a, b)
    du, dv, bn = t.xyz(t.attr("bnd", "Vector")); ox, oy, ok = t.xyz(t.attr("orn", "Vector")); uv = t.xyz(t.n("UVMap").outputs[0]); on = gt(bn, .0005); w = M_("MAXIMUM", bn, .001); i_ = M_("FLOOR", ok); k3 = gt(i_, 2.5)
    by = t.mixf(k3, M_("DIVIDE", M_("MINIMUM", du, dv), w), oy); bx = t.mixf(k3, M_("DIVIDE", t.mixf(lt(dv, du), uv[1], uv[0]), M_("MULTIPLY", w, 2.)), ox); cor = mul(on, lt(du, w), lt(dv, w), gt(du, 0.), gt(dv, 0.)); inb = mul(M_("MAXIMUM", on, k3), gt(by, 0.), lt(by, 1.), M_("SUBTRACT", 1., cor))
    x = t.mixf(cor, ox, M_("SUBTRACT", M_("MULTIPLY", M_("DIVIDE", du, w), 2.), 1.)); y = t.mixf(cor, oy, M_("SUBTRACT", M_("MULTIPLY", M_("DIVIDE", dv, w), 2.), 1.)); i2 = t.mixf(cor, i_, 1.); sx = M_("ADD", M_("MULTIPLY", x, .5), .5); au = t.mixf(gt(i2, 1.5), M_("MULTIPLY", sx, 2/3), M_("ADD", M_("DIVIDE", sx, 3.), 2/3)); dm = mul(lt(M_("ABSOLUTE", x), .995), lt(M_("ABSOLUTE", y), .995), gt(i2, .5), lt(i2, 2.5))
    a = tex(t, IMG["band"], bx, by); b = tex(t, IMG["atlas"], au, M_("ADD", M_("MULTIPLY", y, .5), .5), "EXTEND"); return [M_("ADD", mul(a[i], inb), mul(b[i], dm), clamp=True) for i in range(3)]
class Screen:
    """같은 재질 안에 작업 창(EEVEE) 전용의 가벼운 출력을 하나 더 만든다"""
    def __init__(s, t): s.t = t
    def __enter__(s): t = s.t; t.out.target = "CYCLES"; s.b, s.o = t.b, t.out; t.out = t.n("OutputMaterial"); t.out.target = "EEVEE"; t.out.name = "창_출력"; t.b = t.n("BsdfPrincipled"); t.b.name = "창_면"; t.l(t.b.outputs[0], t.out.inputs[0]); return t
    def __exit__(s, *a): s.t.b, s.t.out = s.b, s.o
def grain(t, sc=4.): u = t.xyz(t.n("UVMap").outputs[0]); r = t.attr("rnd"); return tex(t, IMG["grain"], t.math("ADD", t.math("MULTIPLY", u[0], sc), r), t.math("ADD", t.math("MULTIPLY", u[1], sc), t.math("MULTIPLY", r, 3.7)))
def m_plate(name, base, worn, dark=(.012,.010,.009), r=(.30,.50), wear=1., scr=1., base2=None, worn2=None, brush=1.):
    t = T(name); p0 = t.attr("rest", "Vector"); oi = t.attr("rnd"); ad = t.n("VectorMath", operation="ADD"); t.l(p0, ad.inputs[0]); cb = t.n("CombineXYZ"); t.l(t.math("MULTIPLY", oi, 7.), cb.inputs[0]); t.l(cb.outputs[0], ad.inputs[1]); p = ad.outputs[0]; eh, eg, eb = engrave(t); cv0 = t.attr("cav"); cav = t.math("ADD", cv0, t.math("MULTIPLY", eb, .95)); n1 = t.noise(p, 11, 6, .62); n2 = t.noise(p, 70, 5, .65); n3 = t.noise(p, 330, 3, .6)
    ed = t.math("MULTIPLY", t.mr(t.math("ADD", t.math("MULTIPLY", cav, -1.), t.math("MULTIPLY", t.math("SUBTRACT", n2, .5), .9)), .10, .62), wear, clamp=True); di = t.mr(t.math("ADD", cav, t.math("MULTIPLY", t.math("SUBTRACT", n2, .5), .7)), .05, .75); bl_ = t.mr(n1, .42, .70)
    s1 = t.n("TexNoise"); s1.inputs["Scale"].default_value = 1.; s1.inputs["Detail"].default_value = 3; mp = t.n("Mapping"); t.l(p, mp.inputs["Vector"]); mp.inputs["Scale"].default_value = (900, 60, 34); mp.inputs["Rotation"].default_value = (.5, .4, .7); t.l(mp.outputs[0], s1.inputs["Vector"]); sc = t.math("MULTIPLY", t.mr(s1.outputs[0], .655, .74), t.math("MULTIPLY", t.mr(n1, .44, .66), .42*scr))
    tr = t.math("MAXIMUM", t.attr("trim"), eg); base2 = base2 or base; worn2 = worn2 or worn
    c = t.mix(tr, t.mix(bl_, base, tuple(q*.76 for q in base)), t.mix(bl_, base2, tuple(q*.72 for q in base2))); c = t.mix(t.math("MULTIPLY", t.mr(n2, .52, .72), .45), c, t.mix(tr, tuple(q*1.5 for q in base), tuple(q*1.4 for q in base2))); c = t.mix(t.math("MAXIMUM", ed, sc), c, t.mix(tr, worn, worn2)); c = t.mix(t.math("MULTIPLY", di, .88), c, dark)
    bn = t.n("TexNoise"); bn.inputs["Scale"].default_value = 1.; bn.inputs["Detail"].default_value = 4; bm_ = t.n("Mapping"); t.l(p, bm_.inputs["Vector"]); bm_.inputs["Scale"].default_value = (22, 22, 1500); t.l(bm_.outputs[0], bn.inputs["Vector"]); br = t.math("MULTIPLY", t.math("SUBTRACT", bn.outputs[0], .5), brush); c = t.mix(t.math("MULTIPLY", br, .9, clamp=True), c, tuple(min(1, q*1.45) for q in base)); ro = t.math("ADD", t.math("ADD", t.mr(n2, .3, .72, *r), t.math("MULTIPLY", br, .30)), t.math("MULTIPLY", bl_, .08)); ro = t.mixf(ed, ro, .24); ro = t.mixf(t.math("MULTIPLY", di, .8), ro, .72); h = t.math("ADD", t.math("MULTIPLY", t.noise(p, 34, 2, .5), 1.), t.math("ADD", t.math("MULTIPLY", n3, .16), t.math("ADD", t.math("MULTIPLY", sc, -.15), t.math("MULTIPLY", br, .10)))); t.set(Base_Color=c, Metallic=t.mixf(t.math("MULTIPLY", di, .5), 1., .55), Roughness=ro, Normal=t.bump(eh, .0010, .9, t.bump(h, .0011, .55)))
    with Screen(t):
        g = grain(t); w = t.mr(cv0, -.15, -.85); d = t.mr(cav, .12, .80); c = t.mix(g[0], t.mix(tr, tuple(q*1.10 for q in base), base2), t.mix(tr, tuple(q*.86 for q in base), tuple(q*.76 for q in base2))); c = t.mix(w, c, t.mix(tr, worn, worn2)); c = t.mix(t.math("MULTIPLY", d, .86), c, dark); q = t.math("SUBTRACT", g[2], .5); t.set(Base_Color=c, Metallic=1., Roughness=t.math("ADD", t.math("ADD", t.mr(g[1], .1, .9, r[0]-.02, r[1]-.07), t.math("MULTIPLY", q, .22)), t.math("MULTIPLY", d, .25)), Normal=t.bump(eh, .0010, .9))
    return t
def m_tool(name, col, worn, r=(.40,.62), grain=520, dk=.16, var=.55, inlay=None):
    """가죽: 문양 골에는 때, 모서리는 닳음"""
    t = T(name); ad = t.n("VectorMath", operation="ADD"); t.l(t.attr("rest", "Vector"), ad.inputs[0]); cb = t.n("CombineXYZ"); t.l(t.math("MULTIPLY", t.attr("rnd"), 9.), cb.inputs[1]); t.l(cb.outputs[0], ad.inputs[1]); p = ad.outputs[0]; cav = t.attr("cav"); n1 = t.noise(p, 14, 6, .6); n2 = t.noise(p, 90, 5, .65); ed = t.mr(t.math("ADD", t.math("MULTIPLY", cav, -1.), t.math("SUBTRACT", n2, .5)), .16, .8); di = t.mr(t.math("ADD", cav, t.math("MULTIPLY", t.math("SUBTRACT", n2, .5), .6)), .05, .8); c = t.mix(t.mr(n1, .35, .68), col, tuple(q*var for q in col)); c = t.mix(t.math("MULTIPLY", ed, .75), c, worn); c = t.mix(t.math("MULTIPLY", di, .85), c, tuple(q*dk for q in col))
    vo = t.mr(t.voro(p, grain, "DISTANCE_TO_EDGE"), 0, .12); h = t.math("ADD", t.math("MULTIPLY", vo, .4), t.math("MULTIPLY", n2, .6)); ro = t.mixf(ed, t.mr(n2, .3, .7, *r), r[0]*.85)
    if inlay: tr = t.attr("trim"); c = t.mix(tr, c, t.mix(t.math("MULTIPLY", di, .8), inlay, tuple(q*.12 for q in inlay))); ro = t.mixf(tr, ro, .34); t.set(Metallic=tr)      # 금 상감
    t.set(Base_Color=c, Roughness=ro, Specular_IOR_Level=.45, Normal=t.bump(h, .00034, .8))
    with Screen(t):
        c = t.mix(t.mr(cav, -.2, -1.), col, worn); c = t.mix(t.math("MULTIPLY", t.mr(cav, .05, .8), .85), c, tuple(q*dk for q in col)); t.set(Roughness=sum(r)/2, Specular_IOR_Level=.45)
        if inlay: c = t.mix(t.attr("trim"), c, inlay); t.set(Metallic=t.attr("trim"), Roughness=t.mixf(t.attr("trim"), sum(r)/2, .36))
        t.set(Base_Color=c)
    return t
GOLD1, GOLD2 = (.36,.25,.10), (.78,.60,.31)
def rich(t, plain, tile=.27):
    """천에 금실 자수(띠·문장)와 은은한 다마스크를 얹는다. 작업 창용 출력도 같은 문양을 쓴다."""
    eh, eg, eb = engrave(t); u = t.xyz(t.n("UVMap").outputs[0]); dm = tex(t, IMG["damask"], t.math("DIVIDE", u[0], tile), t.math("DIVIDE", u[1], tile)) if tile else None; ng = t.math("SUBTRACT", 1., eg); src = t.b.inputs["Base Color"].links[0].from_socket; nl = t.b.inputs["Normal"].links; no = nl[0].from_socket if nl else None; c = src
    if dm: dk = t.math("MULTIPLY", dm[1], ng); c = t.mix(t.math("MULTIPLY", dk, .50), c, tuple(q*.84 for q in plain)); ro0 = t.mixf(dk, .95, .66)
    else: ro0 = .95
    nz = t.noise(t.n("UVMap").outputs[0], 1100, 2, .6); c = t.mix(t.math("MULTIPLY", eb, .30), c, tuple(q*.45 for q in plain)); t.set(Base_Color=t.mix(eg, c, t.mix(nz, GOLD1, GOLD2)), Metallic=t.math("MULTIPLY", eg, .85), Roughness=t.mixf(eg, ro0, .42)); h = t.math("ADD", eh, t.math("MULTIPLY", nz, t.math("MULTIPLY", eg, .25))); t.set(Normal=t.bump(h, .0016, .9, no) if no else t.bump(h, .0016, .9))
    with Screen(t):
        c = t.mix(t.math("MULTIPLY", t.math("MULTIPLY", dm[1], ng), .5), plain, tuple(q*.89 for q in plain)) if dm else plain; c = t.mix(t.math("MULTIPLY", eb, .30), c, tuple(q*.45 for q in plain)); t.set(Base_Color=t.mix(eg, c, (.56,.415,.19)), Metallic=t.math("MULTIPLY", eg, .85), Roughness=t.mixf(eg, ro0, .42), Specular_IOR_Level=.25, Sheen_Weight=.10, Normal=t.bump(eh, .0016, .9))
    return t
