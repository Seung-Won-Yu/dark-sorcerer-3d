"""조각난 면 → 거리장 → 틈을 메운 깨끗한 면. numpy만 쓴다."""
import numpy as np
def samples(v, f, sp):
    """삼각형 위에 sp 간격으로 점을 뿌린다"""
    p = v[f]; e = np.linalg.norm(p-np.roll(p, 1, 1), axis=2).max(1); n = np.maximum(1, np.ceil(e/sp).astype(int)); out = []
    for k in np.unique(n): a, b = np.meshgrid(np.arange(k+1), np.arange(k+1), indexing="ij"); m = a+b <= k; w = np.stack([a[m], b[m], k-a[m]-b[m]], 1)/k; out.append(np.einsum("wi,tij->twj", w, p[n == k]).reshape(-1, 3))
    return np.vstack(out)
def spread(d2, R, h):
    """축마다 창을 밀어 가장 가까운 거리의 제곱을 퍼뜨린다"""
    for ax in range(3):
        o = d2.copy()
        for k in range(1, R+1):
            c = np.float32((k*h)**2); s0 = [slice(None)]*3; s1 = [slice(None)]*3; s0[ax] = slice(k, None); s1[ax] = slice(None, -k); np.minimum(o[tuple(s0)], d2[tuple(s1)]+c, out=o[tuple(s0)]); np.minimum(o[tuple(s1)], d2[tuple(s0)]+c, out=o[tuple(s1)])
        d2 = o
    return d2
def blur(a, n=1):
    for _ in range(n):
        for ax in range(3): b = a.copy(); s0 = [slice(None)]*3; s1 = [slice(None)]*3; sm = [slice(None)]*3; s0[ax] = slice(2, None); s1[ax] = slice(None, -2); sm[ax] = slice(1, -1); b[tuple(sm)] = .5*a[tuple(sm)]+.25*(a[tuple(s0)]+a[tuple(s1)]); a = b
    return a
def near(P, lo, n, h, R, mx):
    """점 구름까지의 정확한 거리(R칸 안쪽만)"""
    d2 = np.full(int(np.prod(n)), np.float32(mx*mx)); g = ((P-lo)/h).astype(np.float32); i0 = np.round(g).astype(np.int32); st = np.array([n[1]*n[2], n[2], 1]); b = i0@st; f = i0-g; w = np.arange(-R, R+1)
    for a in w:
        for c in w:
            q = (f[:, 0]+a)**2+(f[:, 1]+c)**2
            for e in w:
                if a*a+c*c+e*e <= (R+.9)**2: np.minimum.at(d2, b+a*st[0]+c*st[1]+e, (q+(f[:, 2]+e)**2)*np.float32(h*h))
    return np.sqrt(d2).reshape(tuple(n))
def cross(F, lo, h):
    """F=0 인 면 위의 점들"""
    I = F > 0; out = []
    for ax in range(3): s0 = [slice(None)]*3; s1 = [slice(None)]*3; s0[ax] = slice(None, -1); s1[ax] = slice(1, None); X = np.argwhere(I[tuple(s0)] != I[tuple(s1)]); a0 = F[tuple(X.T)]; Y = X.copy(); Y[:, ax] += 1; a1 = F[tuple(Y.T)]; X = X.astype(np.float32); X[:, ax] += a0/(a0-a1); out.append(X*h+lo)
    return np.vstack(out)
def grid(v, f, h, m): p = v[np.unique(f)]; lo = p.min(0)-m; return lo, np.ceil((p.max(0)+m-lo)/h).astype(int)+1
def big(V, Q, least): p = pieces(Q, len(V)); u, c = np.unique(p, return_counts=True); k = np.isin(p[Q[:, 0]], u[c > least]); ids, inv = np.unique(Q[k], return_inverse=True); return V[ids], inv.reshape(-1, 4)
def smooth(v, q, n, lam=.5, mu=-.53, keep=None):
    """부피를 유지하며 매끈하게"""
    e = np.vstack([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]]); e = np.vstack([e, e[:, ::-1]]); d = np.bincount(e[:, 0], minlength=len(v)).astype(float)[:, None]
    for i in range(2*n): s = np.stack([np.bincount(e[:, 0], v[e[:, 1], a], minlength=len(v)) for a in range(3)], 1)/d; k = (lam if i % 2 == 0 else mu); v = v+(s-v)*(k if keep is None else k*keep[:, None])
    return v
def pieces(q, n):
    p = np.arange(n); e = np.vstack([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]]])
    while True:
        a = np.minimum(p[e[:, 0]], p[e[:, 1]]); r = p.copy(); np.minimum.at(r, e[:, 0], a); np.minimum.at(r, e[:, 1], a); r = r[r]
        if (r == p).all(): return p
        p = r
