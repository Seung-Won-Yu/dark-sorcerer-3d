"""assets/ 안의 파일 크기와 내용 지문을 src/manifest.js로 적는다. 자료를 바꾼 뒤에는 꼭 다시 돌린다.

python3 tools/web/manifest.py
"""
import hashlib
import json
import os

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
found = {}
for d, _, names in os.walk(root + "/assets"):
    for n in names:
        if n.startswith("."):
            continue
        p = os.path.join(d, n)
        b = open(p, "rb").read()
        found[os.path.relpath(p, root + "/assets")] = [len(b), hashlib.sha1(b).hexdigest()[:8]]
lines = ",\n".join(f"  {json.dumps(k)}: {json.dumps(v)}" for k, v in sorted(found.items()))
open(root + "/src/manifest.js", "w").write("// tools/web/manifest.py가 만든다. [크기, 내용 지문]\nexport const files = {\n" + lines + ",\n};\n")
size = lambda pick: round(sum(v[0] for k, v in found.items() if pick(k)) / 1e6, 2)
later = lambda k: k.startswith(("sound/", "tex/hi/"))  # 화면이 뜬 뒤에 받는 것
light = {k.replace("tex/s/", "tex/") for k in found if k.startswith("tex/s/")} | {"hero.bin"}  # 휴대폰은 작은 판으로 바꿔 받는 것
print(len(found), "개", size(lambda k: True), "MB")
print("화면이 뜰 때까지(코드 빼고) PC", size(lambda k: not later(k) and k != "hero_s.bin" and not k.startswith("tex/s/")), "MB, 휴대폰", size(lambda k: not later(k) and k not in light), "MB")
