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
later = lambda k: k.startswith(("sound/", "tex/hi/")) or k.endswith("_more.bin")  # 화면이 뜬 뒤에 받는 것
big = {k.replace("tex/s/", "tex/") for k in found if k.startswith("tex/s/")}  # 작은 그림으로 먼저 열고 나중에 바꾸는 것
opening = lambda skip: size(lambda k: not later(k) and k not in big and k != skip)
print(len(found), "개", size(lambda k: True), "MB")
print("화면이 뜰 때까지(코드 빼고) PC", opening("hero_s.bin"), "MB, 휴대폰", opening("hero.bin"), "MB")
