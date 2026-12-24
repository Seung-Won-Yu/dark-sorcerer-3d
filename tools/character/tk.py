"""기준면(fit)에서 팔다리 중심선과 바깥 반지름을 뽑고, 갑옷에 쓰는 돋을새김을 모아 둔다"""
import sys, os; T_DIR = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [T_DIR, os.path.join(T_DIR, "../shared")]
import kit; from kit import *
import fit, src_parts as P
BASE = ~P.cloth & ~P.slab & ~P.disc & ~P.face; VF, FF_, CF = fit.V_, fit.F_, fit.CEN; MX = np.array([-1., 1, 1])
def trees(keep):
    """왼쪽 면과, 거울로 뒤집은 오른쪽 면"""
    out = []
    for s in (1, -1): q = CF*[s, 1, 1]; k = BASE & keep(q); out.append(BVHTree.FromPolygons((VF*[s, 1, 1]).tolist(), FF_[k].tolist()))
    return out
def Env2(limb, keep, *a, **k): E = [Env(limb, [t], *a, **k) for t in trees(keep)]; E[0].a = (E[0].a+E[1].a)/2; return E[0]
def mid(L, R): return (fit.body(np.array(L, float))+fit.body(np.array(R, float))*MX)/2
PA = mid([(.258,-.157,1.47),(.28,-.157,1.40),(.318,-.14,1.30),(.36,-.155,1.20),(.386,-.186,1.10),(.408,-.213,1.02),(.417,-.23,.95),(.42,-.238,.86)], [(-.222,-.140,1.47),(-.24,-.137,1.40),(-.267,-.13,1.30),(-.316,-.14,1.20),(-.345,-.19,1.10),(-.37,-.217,1.02),(-.38,-.235,.95),(-.395,-.243,.86)])
PL = mid([(.140,-.185,.95),(.161,-.175,.76),(.184,-.15,.62),(.195,-.13,.52),(.20,-.115,.42),(.213,-.105,.30),(.226,-.085,.18),(.236,-.080,.10)], [(-.095,-.185,.95),(-.112,-.175,.76),(-.135,-.16,.62),(-.148,-.145,.52),(-.16,-.13,.42),(-.17,-.12,.30),(-.18,-.10,.18),(-.188,-.095,.10)])
LA = Limb(PA, sm=.02); LL = Limb(PL, sm=.03); hA = lambda z: float(np.interp(-z, -LA.C[:, 2], LA.x)); hL = lambda z: float(np.interp(-z, -LL.C[:, 2], LL.x))      # 높이 → 중심선 위 위치
ZB, YC = .60, -.195; LT = Limb([(0, YC, ZB), (0, YC, 1.70)], sm=0); hz = lambda z: np.asarray(z, float)-ZB
def aside(q): return np.abs(q[:, 0]) < np.interp(q[:, 2], [1.0,1.2,1.3,1.4,1.5,1.62], [.25,.215,.20,.195,.20,.21])      # 팔을 뺀 몸통
EA = Env2(LA, lambda q: (q[:, 0] > np.interp(q[:, 2], [.95,1.2,1.3,1.4,1.5], [.29,.235,.205,.19,.19])) & (q[:, 2] < 1.49) & (q[:, 2] > .95), hA(1.47), hA(1.04), rmax=.14, sm=(4,6), gr=(0,0))
EL = Env2(LL, lambda q: (q[:, 0] > .02) & (q[:, 2] < .74) & (q[:, 2] > .11), hL(.72), hL(.14), rmax=.16, sm=(4,6), gr=(0,0))
ET0 = Env2(LT, lambda q: aside(q) & (q[:, 2] > 1.17) & (q[:, 2] < 1.62), hz(1.19), hz(1.60), rmax=.4, sm=(5,7), gr=(0,0))
ES0 = Env2(LT, lambda q: (np.abs(q[:, 0]) < .30) & (q[:, 2] > .74) & (q[:, 2] < 1.20), hz(.77), hz(1.17), rmax=.45, sm=(4,7), hull=True, gr=(0,0))
sym = lambda a: (a+a[:, (-np.arange(a.shape[1])) % a.shape[1]])/2
ET0.a = sym(ET0.a); ES0.a = sym(ES0.a); ES0.a = bl(np.maximum.accumulate(ES0.a[::-1], 0)[::-1], 0, 260)      # 천은 골반에서 곧게 떨어진다
# ---- 돋을새김 ----
line = lambda U, v, S_, T_, de: groove(de-.0085, .0011, .0009)
def mail(n, row, R=.0046, w=.00135, lean=.24):
    """엮인 쇠고리: 줄마다 반대로 기운 고리를 겹친다. n=한 바퀴 고리 수, row=줄 간격"""
    def f(H, TH, r):
        px = 2*math.pi/n; z = np.full(H.shape, -.0022); k0 = np.floor(H/row)
        for j in (-1, 0, 1):
            k = k0+j; odd = np.mod(k, 2); x = TH/px-odd*.5; i0 = np.floor(x)
            for i in (-1, 0, 1):
                dx = (x-(i0+i+.5))*px*r; dy = H-(k+.5)*row; d = np.hypot(dx, dy)-R; h = np.sqrt(np.clip(w*w-d*d, 0, None)); z = np.where(d*d < w*w, np.maximum(z, h+np.where(odd > 0, 1, -1)*dx*lean+.0002), z)
        return z, np.clip((.0002-z)/.0016, -.6, 1)
    return f
def pleat(amp, fr=38, sd=9, hemw=.012): return lambda U, v, S_, T_, de: amp*(vnz(np.stack([U*fr, v*5.5, U*0], -1), 1., sd)-.5)*ss(0, .02, de)+amp*.35*(vnz(np.stack([U*fr*2.6, v*13, U*0], -1), 1., sd+1)-.5)+.0011*np.clip(1-np.abs(2*np.clip(de/hemw, 0, 1)-1)**6, 0, 1)-.0008*np.exp(-((de-hemw)/.0009)**2)
def move(fn, W):
    """fn이 만든 부품(원래 좌표)을 W로 옮긴다"""
    old = {o.data.name for o in bpy.data.objects if o.type == "MESH"}; nr, np_ = len(RIV), len(PROXY); fn()
    for me in {o.data for o in bpy.data.objects if o.type == "MESH" and o.data.name not in old}: setco(me, W(co(me).astype(float)))
    for i in range(nr, len(RIV)): x, y, r, m, nm = RIV[i]; q = W(np.stack([x, x+np.asarray(y)*.01])); RIV[i] = (q[0], un1(q[1]-q[0]), r*np.linalg.norm(q[1]-q[0])/.01, m, nm)
    for i in range(np_, len(PROXY)):
        q, f = PROXY[i]
        if len(q): s = np.sign(np.asarray(q)[:, 0].mean()); PROXY[i] = (W(np.asarray(q)*[s, 1, 1])*[s, 1, 1], f)
def frame(d, p): d = un1(np.array(d, float)); p = np.array(p, float); p = un1(p-d*p.dot(d)); return np.stack([d, p, np.cross(d, p)], 1)
# ---- 망토 안쪽 여유: 몸통 뒤쪽은 이 면을 넘지 않는다 ----
def shaped():
    """비율 보정 + 바닥까지 끌리는 자락"""
    p = os.path.join(T_DIR, "cloth_fit.npz"); srcs = [os.path.join(T_DIR, n) for n in ("cloth.npz", "shape.py", "fit.py")]
    if os.path.exists(p) and os.path.getmtime(p) > max(map(os.path.getmtime, srcs)): Z = np.load(p); return Z["v"], Z["f"]
    v, q = fit.cloth(); v[:, 0] -= .010*ss(1.62, 1.75, v[:, 2]); o = fast("t", v, q, None); m = o.modifiers.new("d", "DECIMATE"); m.ratio = .20; me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); a = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get("co", a); me.calc_loop_triangles(); f = np.empty(len(me.loop_triangles)*3, np.int32); me.loop_triangles.foreach_get("vertices", f); a = a.reshape(-1, 3).copy(); f = f.reshape(-1, 3).copy(); bpy.data.objects.remove(o); np.savez_compressed(p, v=a, f=f); return a, f
class Inner:
    def __init__(s, nh=70, nt=180):
        v, f = shaped(); t = BVHTree.FromPolygons(v.tolist(), f.tolist()); s.h = np.linspace(hz(.60), hz(1.70), nh); s.t = np.arange(nt)*2*math.pi/nt; s.nt = nt; a = np.full((nh, nt), .6); C = LT.g(LT.C, s.h)
        for i in range(nh):
            D = LT.d(np.full(nt, s.h[i]), s.t)
            for j in range(nt):
                if math.cos(s.t[j]) < -.05: q = t.ray_cast(V(C[i]+D[j]*.05), V(D[j]), .5); a[i, j] = .6 if q[0] is None else q[3]+.05
        for k in (1, 2, 3): a = np.minimum(a, np.minimum(np.roll(a, 1, 1), np.roll(a, -1, 1))); a[1:-1] = np.minimum(a[1:-1], np.minimum(a[2:], a[:-2]))
        s.a = bl(bl(a, 0, 2), 1, 3, True)
    __call__ = Env.__call__
CAPE = Inner()
def under(R, m): return lambda h, t: np.minimum(R(h, t), CAPE(h, t)-m)
