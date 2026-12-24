"""격자 천 계산기(위치 기반 동역학). 가로·세로·대각 실과 굽힘을 번갈아 맞추고, 매달린 점에서의 거리를 제한해 늘어나지 않게 한다."""
import numpy as np
def _pairs(n, k):
    """서로 겹치지 않는 짝 묶음: 한 번에 계산할 수 있다"""
    return [np.concatenate([np.arange(s+o, n-k, 2*k) for o in range(k)]) for s in (0, k)] if n > k else []
class Cloth:
    def __init__(s, X, pin, bend=(.10, .05), shear=.35, thick=.010, rest=None):
        s.x = X.copy(); s.v = np.zeros_like(X); s.w = 1-np.clip(pin, 0, 1); s.pin = pin; s.a = X.copy(); s.th = thick; R = X if rest is None else rest; s.C = []; nv, nu = X.shape[:2]
        def add(di, dj, k):
            I = _pairs(nv, di) if di else [np.arange(nv)]; J = _pairs(nu, dj) if dj else [np.arange(nu)]
            for sg in ((1, -1) if di and dj else (1,)):
                for i in I:
                    if di and dj: Js = [np.arange(max(0, -dj*sg), min(nu, nu-dj*sg))]
                    else: Js = J
                    for j in Js:
                        a = np.ix_(i, j); b = np.ix_(i+di, j+dj*sg); L = np.linalg.norm(R[b]-R[a], axis=2); s.C.append((a, b, L, k))
        add(1, 0, 1.); add(0, 1, 1.); add(1, 1, shear); add(0, 2, bend[0]); add(2, 0, bend[0]); add(0, 4, bend[1]); add(4, 0, bend[1])
        d = np.linalg.norm(np.diff(R, axis=0), axis=2); s.cum = np.vstack([np.zeros((1, nu)), np.cumsum(d, 0)]); s.top = np.argmax(s.pin < .98, axis=0)-1; s.j = np.arange(nu); s.row = np.arange(nv)[:, None]
    def solve(s, coll, it):
        x, w = s.x, s.w
        for _ in range(it):
            for a, b, L, k in s.C:
                wa, wb = w[a], w[b]; d = x[b]-x[a]; l = np.sqrt((d*d).sum(2))+1e-9; q = (k*(l-L)/(l*(wa+wb+1e-9)))[..., None]*d; x[a] += q*wa[..., None]; x[b] -= q*wb[..., None]
            A = x[s.top, s.j]; d = x-A[None]; l = np.sqrt((d*d).sum(2))+1e-9; m = (s.cum-s.cum[s.top, s.j][None])*1.004; f = np.where((s.row > s.top[None]) & (l > m), m/l, 1.)[..., None]; x[:] = A[None]+d*f
            hit = coll(x, w) if coll else None
        return hit
    def step(s, h, coll=None, g=9.81, damp=.6, it=2, fr=.5, wind=None):
        s.v *= max(0, 1-damp*h); s.v[..., 2] -= g*h*(s.w > 0)
        if wind is not None: s.v += wind*h*s.w[..., None]
        p = s.x.copy(); s.x += s.v*h*(s.w > 0)[..., None]; s.x += (s.a-s.x)*(s.pin**2)[..., None]; hit = s.solve(coll, it); s.v = (s.x-p)/h
        if hit is not None: s.v[hit] *= 1-fr
        sp = np.linalg.norm(s.v, axis=2, keepdims=True); s.v *= np.minimum(1, 6./np.maximum(sp, 1e-9))
class Shell:
    """등 뒤 윤곽(높이판): 천은 이 면보다 뒤에 있어야 한다"""
    def __init__(s, xs, zs, a, m): s.x0, s.z0, s.dx, s.dz, s.a, s.m = xs[0], zs[0], xs[1]-xs[0], zs[1]-zs[0], a, m; s.gz, s.gx = np.gradient(a, s.dz, s.dx)
    def at(s, T, x, z): fx = np.clip((x-s.x0)/s.dx, 0, T.shape[1]-1.001); fz = np.clip((z-s.z0)/s.dz, 0, T.shape[0]-1.001); i, j = fz.astype(int), fx.astype(int); fx = fx-j; fz = fz-i; return (T[i, j]*(1-fx)+T[i, j+1]*fx)*(1-fz)+(T[i+1, j]*(1-fx)+T[i+1, j+1]*fx)*fz
    def __call__(s, X, w):
        x, y, z = X[..., 0], X[..., 1], X[..., 2]; gx, gz = s.at(s.gx, x, z), s.at(s.gz, x, z); n = np.sqrt(1+gx*gx+gz*gz); d = (y-s.at(s.a, x, z))/n-s.m; hit = (d < 0) & (w > .5); e = np.where(hit, -d, 0)/n; X[..., 0] -= e*gx; X[..., 1] += e; X[..., 2] -= e*gz; return hit
def selfpush(x, w, r, KDTree, skip=3):
    """접힌 천끼리 파고들지 않게 밀어낸다"""
    nv, nu = x.shape[:2]; P = x.reshape(-1, 3); kd = KDTree(len(P)); [kd.insert(p, i) for i, p in enumerate(P.tolist())]; kd.balance(); D = np.zeros_like(P); n = 0
    for i, p in enumerate(P.tolist()):
        for q, j, d in kd.find_range(p, r):
            if abs(i//nu-j//nu) <= skip and abs(i % nu-j % nu) <= skip: continue
            if d > 1e-6: D[i] += (P[i]-P[j])*(.5*(r-d)/d); n += 1
    x += D.reshape(x.shape)*w[..., None]; return n
def up2(X):
    """격자를 두 배로 촘촘하게(매끈한 보간)"""
    for ax in (0, 1):
        X = np.moveaxis(X, ax, 0); n = len(X); E = np.concatenate([2*X[:1]-X[1:2], X, 2*X[-1:]-X[-2:-1]]); m = (-E[:-3]+9*E[1:-2]+9*E[2:-1]-E[3:])/16; Y = np.empty((2*n-1, *X.shape[1:])); Y[::2] = X; Y[1::2] = m; X = np.moveaxis(Y, 0, ax)
    return X
