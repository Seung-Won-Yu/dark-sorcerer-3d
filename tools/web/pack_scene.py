"""성·왕좌 모델과 반사용 배경, 소리를 웹용으로 압축해 assets/에 넣는다.
성과 왕좌는 원본폴더에 hall.bin, throne.bin으로 두므로, 이어서 step6_foe.*와 pack_room.mjs로 assets/에 줄여 적는다.

uvx --with numpy --with pillow python tools/web/pack_scene.py 원본폴더 assets

소리를 step2_sound.py로 다시 만들었으면 먼저 m4a로 바꿔 원본폴더에 둔다:
  for f in 임시폴더/*.wav; do afconvert -f m4af -d aac -b 96000 "$f" "원본폴더/s_$(basename "$f" .wav).m4a"; done
"""
import gzip
import json
import os
import shutil
import struct
import sys

import numpy as np

src, out = sys.argv[1], sys.argv[2]
SIZE = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
COMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
SOUND = {"치켜들기": "raise", "내려찍기": "slam", "손뻗기": "gather", "겨누기": "bolt", "베기1": "slash1", "베기2": "slash2", "피격": "hit", "앉음": "sit", "짚음": "plant", "발1": "step1", "발2": "step2", "발3": "step3", "발4": "step4", "천": "cloth", "바탕": "ambience"}
missing = [p for p in ["hall.glb", "throne.glb", "env.hdr", "sound.json"] + [f"s_{n}.m4a" for n in SOUND] if not os.path.exists(f"{src}/{p}")]
assert not missing, f"{src}에 없는 것: {', '.join(missing)}"  # 반만 덮어쓴 채로 멈추지 않게 먼저 본다


def save(name, data, out=out):
    body = gzip.compress(data, 9, mtime=0)
    open(f"{out}/{name}", "wb").write(body)
    print(name, f"{len(data) / 1e6:.2f} → {len(body) / 1e6:.2f} MB")


def planes(b):
    """glb 안의 숫자들을 바이트 자리끼리 모은다. 푸는 쪽은 pack.mjs의 unplane"""
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20 : 20 + n])
    body = bytearray(b[28 + n :])
    first = {}
    for a in j["accessors"]:
        first.setdefault(a.get("bufferView"), a)
    for i, v in enumerate(j["bufferViews"]):
        a = first.get(i)
        s = v.get("byteStride") or (a and COMP[a["type"]] * SIZE[a["componentType"]]) or 1
        o, m = v.get("byteOffset", 0), v["byteLength"] // s
        if s > 1:
            body[o : o + m * s] = np.frombuffer(bytes(body[o : o + m * s]), np.uint8).reshape(m, s).T.tobytes()
    return b[: 28 + n] + bytes(body)


def rgbe(path):
    """Radiance HDR 한 장을 읽어 [높이, 폭, 4] 바이트로"""
    f = open(path, "rb").read()
    k = f.index(b"\n\n") + 2
    e = f.index(b"\n", k)
    _, h, _, w = f[k:e].split()
    h, w, p = int(h), int(w), e + 1
    img = np.zeros((h, 4, w), np.uint8)
    for y in range(h):
        assert f[p] == 2 and f[p + 1] == 2
        p += 4
        for c in range(4):
            x = 0
            while x < w:
                n = f[p]
                if n > 128:
                    img[y, c, x : x + n - 128] = f[p + 1]
                    x, p = x + n - 128, p + 2
                else:
                    img[y, c, x : x + n] = np.frombuffer(f[p + 1 : p + 1 + n], np.uint8)
                    x, p = x + n, p + 1 + n
    return img.transpose(0, 2, 1)


for n in ("hall", "throne"):
    save(n + ".bin", planes(open(f"{src}/{n}.glb", "rb").read()), src)
# 반사용 배경은 흐리게 번진 채로만 쓰여서, 밝기를 로그로 눌러 색마다 10비트면 충분하다
im = rgbe(src + "/env.hdr").astype(np.float64)
lin = im[..., :3] * np.exp2(im[..., 3:] - 136)
lin = (lin[::2, ::2] + lin[1::2, ::2] + lin[::2, 1::2] + lin[1::2, 1::2]) / 4
top = float(lin.max())
q = np.round(np.log2(1 + lin * 256) / np.log2(1 + top * 256) * 1023).astype(np.int64)
d = q.copy()
d[:, 1:] -= q[:, :-1]
d[1:, 0] -= q[:-1, 0]
z = np.where(d < 0, -2 * d - 1, 2 * d).transpose(2, 0, 1).ravel()
save("env.bin", struct.pack("<IIf", lin.shape[1], lin.shape[0], top) + (z & 255).astype(np.uint8).tobytes() + (z >> 8).astype(np.uint8).tobytes())
back = (np.exp2(q / 1023 * np.log2(1 + top * 256)) - 1) / 256
print("반사 배경 오차 %", round(float(np.abs(back - lin).sum() / lin.sum()) * 100, 2), "가장 밝은 값", round(top, 1))
pre = json.load(open(src + "/sound.json"))
for n, f in SOUND.items():
    shutil.copy(f"{src}/s_{n}.m4a", f"{out}/sound/{f}.m4a")
index = json.load(open(out + "/sound/index.json"))  # 천둥·돌 소리·목소리는 다른 스크립트가 적어 둔 그대로 둔다
index |= {n: [f, pre.get(n, 0)] for n, f in SOUND.items()}
json.dump(index, open(out + "/sound/index.json", "w"), ensure_ascii=False, indent=1)
