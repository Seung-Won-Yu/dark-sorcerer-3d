"""구운 그림(webp)을 두 벌의 avif로 바꾼다.

assets/tex/     처음 화면이 쓰는 반 크기
assets/tex/hi/  PC에서 화면이 뜬 뒤 뒤에서 갈아 끼우는 원래 크기
assets/tex/s/   휴대폰이 쓰는 4분의 1 크기. 얼굴이 든 A는 가까이에서 보므로 반 크기를 그대로 쓴다

uvx --from pillow python tools/web/textures.py 원본폴더 [이름,이름,…] [hi,s 가운데 만들 크기]
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "tex")
# 종류: (반 크기 품질, 원래 크기 품질)
QUALITY = {"color": (58, 56), "normal": (58, 56), "orm": (56, 58), "rough": (52, 54), "lit": (64, 62), "win": (58, 60), "light": (64, None), "floor": (64, None)}

SMALL = ("B_color", "B_normal", "C_color", "C_normal", "hall_lit", "throne_lit", "end_lit")


def kind(name):
    return next(k for k in QUALITY if name.startswith(k) or name.endswith(k))


def save(job):
    src, name, size = job
    hi = size == "hi"
    q = QUALITY[kind(name)][hi]
    if q is None:
        return f"{name}: 한 벌만"
    im = Image.open(os.path.join(src, name + ".webp"))
    if not hi and q and QUALITY[kind(name)][1]:
        k = 4 if size == "s" else 2
        im = im.resize((im.width // k, im.height // k), Image.LANCZOS)
    path = os.path.join(OUT, size, name + ".avif")
    im.save(path, quality=q, speed=5, subsampling="4:4:4" if kind(name) == "normal" else "4:2:0", max_threads=2)
    return f"{os.path.join(size, name)} {im.size} {os.path.getsize(path) // 1024} KB"


if __name__ == "__main__":
    src = sys.argv[1]
    names = sys.argv[2].split(",") if len(sys.argv) > 2 else sorted(f[:-5] for f in os.listdir(src) if f.endswith(".webp"))
    sizes = sys.argv[3].split(",") if len(sys.argv) > 3 else ["", "hi", "s"]
    for z in sizes:
        os.makedirs(os.path.join(OUT, z), exist_ok=True)
    with ProcessPoolExecutor(4) as pool:
        for line in pool.map(save, [(src, n, z) for z in sizes for n in names if z != "s" or n in SMALL]):
            print(line, flush=True)
