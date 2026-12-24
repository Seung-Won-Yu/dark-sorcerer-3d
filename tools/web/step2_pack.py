"""2단계 뒷정리: 빈자리를 이웃 색으로 채우고 웹 그림(webp)으로 저장. python step2_pack.py 굽기폴더 출력폴더"""
import sys, os, numpy as np
from PIL import Image
src, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
def fill(a, m):
    """그림 조각 바깥을 이웃 값으로 채운다. 작게 볼 때 이음새가 검게 비치지 않는다"""
    lv = [(a*m[..., None], m.astype(np.float32))]
    while lv[-1][0].shape[0] > 4:
        x, w = lv[-1]; h = x.shape[0]//2; w2 = w.reshape(h, 2, h, 2).sum((1, 3)); x2 = x.reshape(h, 2, h, 2, -1).sum((1, 3)); q = np.maximum(w2, 1e-6)[..., None]; on = (w2 > 0).astype(np.float32); lv.append((x2/q*on[..., None], on))
    cur = lv[-1][0]
    for x, w in lv[-2::-1]: up = cur.repeat(2, 0).repeat(2, 1); cur = np.where(w[..., None] > 0, x, up)
    return cur
srgb = lambda x: np.where(x <= .0031308, 12.92*x, 1.055*np.power(np.maximum(x, 1e-8), 1/2.4)-.055)
for g in "ABC":
    L = {k: np.load(f"{src}/{g}_{k}.npy").astype(np.float32) for k in ("color", "rm", "normal", "ao")}; L = {k: v[::-1] for k, v in L.items()}      # 그림 파일은 위에서 아래로
    F = {k: fill(v[..., :3], v[..., 3] > .5) for k, v in L.items()}; ao = np.clip(F["ao"][..., :1], 0, 1); c8 = lambda x: (np.clip(x, 0, 1)*255+.5).astype(np.uint8); al = F["rm"][..., :1]
    col = c8(srgb(F["color"])); n = F["normal"]*2-1; n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)
    Image.fromarray(np.concatenate([col, c8(al)], 2) if g == "C" else col).save(f"{out}/{g}_color.webp", quality=86, method=4)
    Image.fromarray(c8(np.concatenate([ao, F["rm"][..., 1:3]], 2))).resize((2048, 2048), Image.BOX).save(f"{out}/{g}_orm.webp", quality=88, method=4); Image.fromarray(c8(n*.5+.5)).save(f"{out}/{g}_normal.webp", quality=66 if g == "C" else 73, method=4)
    print(g, "투명", round(float((al < .5).mean()), 4), "ao", round(float(ao[L['ao'][..., 3] > .5].mean()), 3), [round(os.path.getsize(f"{out}/{g}_{k}.webp")/1e6, 1) for k in ("color", "orm", "normal")], flush=True)
