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
print(len(found), "개", round(sum(v[0] for v in found.values()) / 1e6, 2), "MB, 처음에 받는 것", round(sum(v[0] for k, v in found.items() if "/hi/" not in k and "/music/" not in k) / 1e6, 2), "MB")
