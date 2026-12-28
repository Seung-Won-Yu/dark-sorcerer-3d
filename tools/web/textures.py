"""구운 그림(webp)을 세 벌의 avif로 바꾼다.

assets/tex/s/   화면을 열 때 쓰는 4분의 1 크기
assets/tex/     화면이 뜬 뒤 갈아 끼우는 반 크기. 휴대폰은 여기까지, 그것도 가까이에서 보는 것만(src/assets.js)
assets/tex/hi/  그다음 PC에서 갈아 끼우는 원래 크기

uvx --from pillow python tools/web/textures.py 원본폴더 [이름,이름,…] [hi,s 가운데 만들 크기]

원본(webp)이 없으면 원래 크기 avif에서 줄일 수 있다: textures.py assets/tex/hi A_color,A_orm s
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "tex")
# 종류: (반 크기 품질, 원래 크기 품질)
QUALITY = {"color": (58, 56), "normal": (58, 56), "orm": (56, 58), "rough": (52, 54), "lit": (64, 62), "win": (58, 60), "light": (64, None), "floor": (64, None)}


def kind(name):
    return next(k for k in QUALITY if name.startswith(k) or name.endswith(k))


def save(job):
    src, name, size = job
    hi = size == "hi"
    q = QUALITY[kind(name)][hi]
    if q is None or (size == "s" and QUALITY[kind(name)][1] is None):
        return f"{name}: 한 벌만"
    im = Image.open(next(p for p in (os.path.join(src, name + e) for e in (".webp", ".avif")) if os.path.exists(p)))
    if not hi and q and QUALITY[kind(name)][1]:
        k = 4 if size == "s" else 2
        im = im.resize((im.width // k, im.height // k), Image.LANCZOS)
    path = os.path.join(OUT, size, name + ".avif")
    im.save(path, quality=q, speed=5, subsampling="4:4:4" if kind(name) == "normal" else "4:2:0", max_threads=2)
    return f"{os.path.join(size, name)} {im.size} {os.path.getsize(path) // 1024} KB"


if __name__ == "__main__":
    src = sys.argv[1]
    names = sys.argv[2].split(",") if len(sys.argv) > 2 else sorted(f[:-5] for f in os.listdir(src) if f.endswith((".webp", ".avif")))
    sizes = sys.argv[3].split(",") if len(sys.argv) > 3 else ["", "hi", "s"]
    for z in sizes:
        os.makedirs(os.path.join(OUT, z), exist_ok=True)
    with ProcessPoolExecutor(4) as pool:
        for line in pool.map(save, [(src, n, z) for z in sizes for n in names]):
            print(line, flush=True)
