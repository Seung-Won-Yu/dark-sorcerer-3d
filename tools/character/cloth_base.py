"""후드·목 천·망토: 가져온 면을 그대로 따라가며 찢어진 곳을 메운다 → cloth.npz"""
import sys, os, time, numpy as np, openvdb as vdb; T_ = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [T_]; import src_parts as P, sdf
def udf(v, f, h, band):
    """면까지의 거리(부호 없음)"""
    k = {"quads" if f.shape[1] == 4 else "triangles": f.astype(np.uint32)}; g = vdb.FloatGrid.createLevelSetFromPolygons(v.astype(np.float32), transform=vdb.createLinearTransform(h), halfWidth=band/h+1, **k); return g
def dense(g, a, n, fill): A = np.full(n, np.float32(fill), np.float32); g.copyToArray(A, ijk=tuple(int(q) for q in a)); return A
def quads(A, a, h, iso=0.): g = vdb.FloatGrid(float(A.max())); g.copyFromArray(A, ijk=tuple(int(q) for q in a)); g.transform = vdb.createLinearTransform(h); return g.convertToQuads(iso)
def closed(v, f, h, r, t):
    """틈이 2r보다 좁으면 메운다. 값 = 메운 면까지 거리 - t (안쪽이 음수)"""
    u = np.unique(f); lo = np.floor(v[u].min(0)/h).astype(int)-int(r/h)-6; n = np.ceil(v[u].max(0)/h).astype(int)+int(r/h)+7-lo; D = np.abs(dense(udf(v, f, h, r+3*h), lo, n, r+3*h)); pv, pq = quads(D, lo, h, r); E = np.abs(dense(udf(pv, pq, h, r+2*h), lo, n, r+2*h)); return np.where(D < r, (r-t)-E, E+(r-t)), lo, n        # 부풀린 면에서 다시 r-t 만큼 안으로
def cut(X, Y, Z):
    """목 천 앞단과 어깨 천 단을 매끈한 선으로 자른다(값이 +면 잘려 나간다)"""
    a = np.abs(X-.018); fr = 1.496+1.95*np.clip(a-.02, 0, .30)**1.55; sh = 1.592+.10*np.clip(a-.20, 0, .2); lo_ = np.where(a < .165, np.minimum(fr, sh), sh); up_ = lo_-Z; bk = -.066-Y-.35*np.clip(Z-1.47, 0, .12); el = (1-np.sqrt(((X-.032)/.081)**2+((Z-1.728)/np.where(Z > 1.728, .115, .088))**2))*.081; return np.maximum(np.minimum(up_, bk)*.8, np.minimum(el, -.17-Y))      # 뒤쪽 항: 얼굴이 드러나는 타원
def run(h=.0028, t_=.0030):
    t = time.time(); f = P.f[P.cloth]; A, lo, n = closed(P.v, f, h, .0085, t_); c = P.v[f].mean(1); k = (c[:, 2] < 1.56) & (c[:, 1] > -.12); G, l2, n2 = closed(P.v, f[k], h, .0185, t_)
    a = np.maximum(lo, l2); b = np.minimum(lo+n, l2+n2); sa = tuple(slice(p, q) for p, q in zip(a-lo, b-lo)); sb = tuple(slice(p, q) for p, q in zip(a-l2, b-l2)); Z = h*np.arange(a[2], b[2]); w = np.clip((Z-1.22)*.07, 0, .02)[None, None]; A[sa] = np.minimum(A[sa], G[sb]+w)
    k = (c[:, 2] > 1.50) & (c[:, 1] < -.16); G, l2, n2 = closed(P.v, f[k], h, .0150, t_); a = np.maximum(lo, l2); b = np.minimum(lo+n, l2+n2); sa = tuple(slice(p, q) for p, q in zip(a-lo, b-lo)); sb = tuple(slice(p, q) for p, q in zip(a-l2, b-l2)); Yg = h*np.arange(a[1], b[1])[None, :, None]; Zg = h*np.arange(a[2], b[2])[None, None]; A[sa] = np.minimum(A[sa], G[sb]+np.clip((Yg+.20)*.5, 0, .02)+np.clip((1.53-Zg)*.5, 0, .02))      # 후드 앞테와 목 천의 틈
    for (x0, x1, z0, z1), r in (((.055, .175, 1.700, 1.870), .030), ((-.075, .140, 1.545, 1.665), .026)):          # 후드 안쪽 옆 구멍, 턱 밑 천의 파임
        k = (c[:, 0] > x0-.04) & (c[:, 0] < x1+.04) & (c[:, 2] > z0-.04) & (c[:, 2] < z1+.04) & (c[:, 1] < -.15); G, l2, n2 = closed(P.v, f[k], h, r, t_); a = np.maximum(lo, l2); b = np.minimum(lo+n, l2+n2); sa = tuple(slice(p, q) for p, q in zip(a-lo, b-lo)); sb = tuple(slice(p, q) for p, q in zip(a-l2, b-l2)); xg, yg, zg = (h*np.arange(a[i], b[i]) for i in range(3)); w = np.maximum(np.maximum(np.maximum(x0-xg, xg-x1)[:, None, None], np.maximum(z0-zg, zg-z1)[None, None]), (yg+.20)[None, :, None]); A[sa] = np.minimum(A[sa], G[sb]+np.clip((w+.012)*.7, 0, .03))
    x0, x1, z0, z1, r = .115, .255, .70, 1.62, .034; k = (c[:, 0] > x0-.05) & (c[:, 0] < x1+.05) & (c[:, 2] > z0-.05) & (c[:, 2] < z1) & (c[:, 1] > -.10)      # 등 왼쪽의 깊은 접힘: 위에서 아래로 서서히 얕아진다
    G, l2, n2 = closed(P.v, f[k], h, r, t_); a = np.maximum(lo, l2); b = np.minimum(lo+n, l2+n2); sa = tuple(slice(p, q) for p, q in zip(a-lo, b-lo)); sb = tuple(slice(p, q) for p, q in zip(a-l2, b-l2)); xg, zg = h*np.arange(a[0], b[0]), h*np.arange(a[2], b[2]); w = np.clip(np.maximum(x0-xg, xg-x1), 0, None)[:, None, None]*.6+(np.clip(zg-1.18, 0, None)*.075+np.clip(z0+.15-zg, 0, None)*.12)[None, None]; A[sa] = np.minimum(A[sa], G[sb]+w)
    X, Y, Zv = (h*np.arange(lo[i], lo[i]+n[i]).astype(np.float32) for i in range(3)); X, Y, Zv = X[:, None, None], Y[None, :, None], Zv[None, None]; A = np.where(Zv > 1.40, np.maximum(A, cut(X, Y, Zv)), A)
    yl = -.002-.053*np.clip(((X-.022)/1.07-.19)/.055, 0, 1); A = np.maximum(A, np.minimum(np.minimum(np.minimum(yl-Y, .892-Zv), Zv-.600), np.minimum(X-.165, .287-X)))      # 왼 무릎 뒤로 튀어나온 자투리 겹
    V, Q = quads(A, lo, h); Q = Q.astype(np.int64); V = V.astype(float); p = sdf.pieces(Q, len(V)); u, cnt = np.unique(p, return_counts=True); print("INS 조각", sorted(cnt.tolist(), reverse=True)[:8]); V, Q = sdf.big(V, Q, 20000); V = sdf.smooth(V, Q, 14); m = np.exp(-((V[:, 0]-.187)/.045)**2-((V[:, 2]-1.40)/.13)**2)*(V[:, 1] > -.10); V = sdf.smooth(V, Q, 60, mu=-.35, keep=m); print("INS 천", len(V), "점", round(time.time()-t, 1), "초"); return V, Q
if __name__ == "__main__": V, Q = run(); np.savez_compressed(os.path.join(T_, "cloth.npz"), v=V.astype(np.float32), q=Q.astype(np.int32))
