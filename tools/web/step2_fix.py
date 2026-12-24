"""왕좌 칸 손질: 따로 다시 구운 조각을 합치고, 마지막 칸 바닥 빛에서 주인공 자리의 까만 얼룩을 주변 빛으로 메운다. python step2_fix.py 굽기폴더"""
import sys, os, numpy as np
src = sys.argv[1]
def blur(a, r):
    k = np.exp(-.5*(np.arange(-3*r, 3*r+1)/r)**2); k /= k.sum()
    for ax in (0, 1): a = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 3*r, "edge"), k, "valid"), ax, a)
    return a
p = src+"/throne_part.npy"
if os.path.exists(p): P = np.load(p); m = P[..., 3] > .5; L = np.load(src+"/throne_lit.npy"); L[m] = P[m]; np.save(src+"/throne_lit.npy", L); print("합침", round(m.mean(), 4), np.percentile(P[m][:, :3], (25, 50, 75), axis=0).round(4).tolist())
F = np.load(src+"/end_floor.npy").astype(np.float32); Y, X = slice(330, 630), slice(250, 560); c = F[Y, X, :3]; z = np.zeros(c.shape[:2], np.float32); z[80:215, 85:225] = c[80:215, 85:225].sum(-1) < .02; z = (blur(z, 3) > .02).astype(np.float32); w = 1-z
if z.sum() > 500:
    a = np.stack([blur(c[..., k]*w, 20) for k in range(3)], -1)/np.maximum(blur(w, 20), 1e-4)[..., None]; b = np.maximum(z, np.clip(blur(z, 3)*1.0, 0, 1))[..., None]; F[Y, X, :3] = c*(1-b)+a*b; np.save(src+"/end_floor.npy", F); print("메움", int(z.sum()))
