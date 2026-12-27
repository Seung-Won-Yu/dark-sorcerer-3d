"""index.html이 미리 받을 코드 목록을 main.js가 실제로 부르는 파일에 맞춘다. 코드 파일을 더하거나 뺀 뒤에 돌린다.

python3 tools/web/preload.py          고쳐 적기
python3 tools/web/preload.py --check  맞는지만 보기
"""
import os
import re
import sys

root = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
seen = []


def walk(path):
    if path in seen:
        return
    seen.append(path)
    text = open(os.path.join(root, path)).read()
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    for m in re.findall(r"""(?:^|\n)\s*(?:import|export)[^;'"]*?from\s*['"]([^'"]+)['"]""", text):
        if m == "three":
            walk("lib/three.module.js")
        elif m.startswith("three/addons/"):
            walk(m.replace("three/addons/", "lib/jsm/"))
        else:
            walk(os.path.normpath(os.path.join(os.path.dirname(path), m)))


walk("src/main.js")
order = ["lib/three.core.js", "lib/three.module.js", "src/main.js"]
lines = "".join(f'    <link rel="modulepreload" href="./{p}" />\n' for p in order + sorted(p for p in seen if p not in order))
page = open(root + "/index.html").read()
fixed = re.sub(r'(?:    <link rel="modulepreload" [^\n]*\n)+', lambda _: lines, page, count=1)
if page.index('type="importmap"') > page.index('rel="modulepreload"'):
    sys.exit("index.html의 importmap은 미리 받기 목록보다 앞에 있어야 한다. 뒤에 있으면 새로고침할 때 열리지 않는다")
if "--check" in sys.argv:
    sys.exit(0 if fixed == page else "index.html의 미리 받기 목록이 코드와 다르다. python3 tools/web/preload.py 를 돌린다")
open(root + "/index.html", "w").write(fixed)
print(len(seen), "개")
