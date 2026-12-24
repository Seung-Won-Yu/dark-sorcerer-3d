"""성 그림을 웹 그림으로 저장한다. python step2_packhall.py 굽기폴더 출력폴더"""
import sys, os, numpy as np
from PIL import Image
src, out = sys.argv[1:3]; code = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "step2_pack.py")).read(); exec(code[code.index("def fill"):code.index("for g in")])
L = lambda n: np.load(f"{src}/{n}.npy").astype(np.float32)[::-1]; c8 = lambda x: (np.clip(x, 0, 1)*255+np.random.default_rng(1).random(x.shape)*.999).astype(np.uint8)
def put(n, a, q=88): Image.fromarray(a).save(f"{out}/{n}.webp", quality=q, method=5); print(n, a.shape, round(os.path.getsize(f"{out}/{n}.webp")/1e6, 2))
cap = lambda x: np.maximum(x, 0)*np.minimum(1, 4/np.maximum(x.max(-1, keepdims=True), 1e-6))      # 밝은 불빛도 색을 지킨다
# 바닥: 위아래 1.6 m를 겹쳐 이음새 없이 되풀이되게 한다
H = 2048
def loop(a): a = a[::-1]; fd = len(a)-H; w = np.linspace(0, 1, fd)[:, None, None]; w = w*w*(3-2*w); r = a[:H].copy(); r[:fd] = a[:fd]*w+a[H:H+fd]*(1-w); return r[::-1]
fc, fr, fn = (loop(L("floor_"+k)[..., :3]) for k in ("color", "rough", "normal")); put("floor_color", c8(srgb(fc))); put("floor_rough", c8(fr), 76); n = fn*2-1; n /= np.linalg.norm(n, axis=2, keepdims=True); put("floor_normal", c8(n*.5+.5), 74)
li = L("floor_light")[..., :3]; k = np.exp(-np.linspace(-2, 2, 9)**2); k /= k.sum()
for ax, m in ((0, "wrap"), (1, "edge")): p = np.pad(li, [(4, 4) if i == ax else (0, 0) for i in range(3)], m); li = sum(np.take(p, range(i, i+li.shape[ax]), ax)*k[i] for i in range(9))
put("floor_light", c8(srgb(li)), 95)
h = L("hall_lit"); a = h[..., 3] > .5; al = L("hall_alpha"); al = np.where(al[..., 3] > .5, al[..., 0], 1.).repeat(2, 0).repeat(2, 1); c = fill(cap(h[..., :3]), a); print("성 밝기", np.percentile(h[..., :3][a], (50, 95, 99.5)).round(3)); put("hall_lit", np.concatenate([c8((c/4)**(1/3.5)), c8(al)[..., None]], 2), 93)
for s in "LR": w = L("win_"+s)[..., :3]; print("창", s, w.mean().round(3), w.max().round(2)); put("win_"+s, c8(srgb(w/2)))
# 왕좌 칸
if os.path.exists(src+"/throne_lit.npy") and os.path.exists(src+"/end_lit.npy"):
    for n, alpha in (("throne_lit", None), ("end_lit", al)): h = L(n); a = h[..., 3] > .5; print(n, np.percentile(h[..., :3][a], (50, 95, 99.5)).round(3)); c = c8((fill(cap(h[..., :3]), a)/4)**(1/3.5)); put(n, c if alpha is None else np.concatenate([c, c8(alpha)[..., None]], 2), 92)
    li = L("end_floor")[..., :3]
    for ax in (0, 1): p = np.pad(li, [(4, 4) if i == ax else (0, 0) for i in range(3)], "edge"); li = sum(np.take(p, range(i, i+li.shape[ax]), ax)*k[i] for i in range(9))
    put("end_floor", c8(srgb(li)), 95); w = L("win_big")[..., :3]; put("win_big", c8(srgb(w/2)))
