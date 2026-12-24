"""가져온 모델을 사람 비율로 맞춘 기준면: 몸 중심은 x=0, 바닥은 z=0. 갑옷은 모두 이 면을 따라 만든다."""
import os, numpy as np, shape as G, src_parts as P
H0 = os.path.dirname(os.path.abspath(__file__)); OFF = np.array([G.X0, 0, G.GND])
def body(p):
    p = np.asarray(p, float); q = p.copy()
    for s in (1, -1): k = (np.sign(p[..., 0]-G.X0) == s) & (p[..., 2] < .26); q[k] = G.foot(p[k], s)
    return G.F(q)-OFF
def cape_len(q, lo=.262, to=.012, top=1.22):
    """망토 자락을 바닥까지 늘이고 끝을 바깥으로 퍼뜨린다"""
    q = q.copy(); z = q[..., 2]; t = np.clip((top-z)/(top-lo), 0, None); b = np.clip(t, 0, 1.15); q[..., 2] = np.maximum(z-(lo-to)*b**1.5, .006+.15*np.clip(z-(lo-.03), 0, .05)); q[..., 0] *= 1+.16*b**2; k = np.clip((q[..., 1]+.03)/.10, 0, 1); q[..., 1] += .085*b**2.2*k; return q
def cloth():
    Z = np.load(os.path.join(H0, "cloth.npz")); return cape_len(G.F(Z["v"].astype(float))-OFF), Z["q"]
V_ = body(P.v); F_ = P.f; CEN = V_[F_].mean(1)
def bones(): Z = np.load(os.path.join(H0, "src.npz")); return [str(n) for n in Z["bn"]], G.F(Z["bh"])-OFF*[0, 0, 1], G.F(Z["bt"])-OFF*[0, 0, 1]
