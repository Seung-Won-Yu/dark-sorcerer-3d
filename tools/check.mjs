// 저장소가 어긋나지 않았는지 한 번에 본다. 올릴 때마다 GitHub Actions가 돌리고, 손으로는 이렇게 돌린다:
//   node tools/check.mjs
// 설치할 것은 없다(Node 20 이상, Python 3).
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { basename, dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { gunzipSync } from 'node:zlib';

const root = join(dirname(fileURLToPath(import.meta.url)), '..'),
  read = (p) => readFileSync(join(root, p), 'utf8'),
  list = (d) =>
    readdirSync(join(root, d), { recursive: true, withFileTypes: true })
      .filter((e) => e.isFile() && !e.name.startsWith('.'))
      .map((e) => join(e.parentPath ?? e.path, e.name).slice(root.length + 1)),
  hangul = /[가-힣]/,
  bad = [];
let done = 0;
function check(name, run) {
  const n = bad.length;
  try {
    run((text) => bad.push(`${name}: ${text}`));
  } catch (e) {
    bad.push(`${name}: ${(e.stderr?.toString() || e.message).trim()}`);
  }
  done++;
  console.log(bad.length === n ? '통과' : '실패', name);
}
const src = list('src').filter((p) => p.endsWith('.js')),
  code = Object.fromEntries(src.map((p) => [p, read(p)])),
  page = read('index.html');

check('코드 문법과 파일끼리 주고받는 이름', () => {
  // main.js부터 부르는 파일을 모두 브라우저처럼 이어 본다. 실행하지는 않는다
  const link = `
    import vm from 'node:vm';
    import { readFileSync } from 'node:fs';
    const made = new Map(), at = (n, from) => n === 'three' ? 'lib/three.module.js' : n.startsWith('three/addons/') ? n.replace('three/addons/', 'lib/jsm/') : new URL(n, 'file:///' + from).pathname.slice(1);
    const get = (p) => made.get(p) ?? made.set(p, new vm.SourceTextModule(readFileSync(p, 'utf8'), { identifier: p })).get(p);
    await get('src/main.js').link((n, from) => get(at(n, from.identifier)));
    const left = ${JSON.stringify(src)}.filter((p) => !made.has(p));
    if (left.length) throw Error('아무도 부르지 않는 파일: ' + left.join(', '));`;
  execFileSync(process.execPath, ['--experimental-vm-modules', '--no-warnings', '--input-type=module', '-e', link], {
    cwd: root,
    stdio: 'pipe',
  });
});

check('제작 도구 문법', () => {
  // Blender 없이 돌릴 수 없는 것이 많아 문법만 본다
  const made = list('tools');
  execFileSync(
    'python3',
    [
      '-c',
      'import ast, sys\nfor p in sys.argv[1:]: ast.parse(open(p, encoding="utf-8").read(), p)',
      ...made.filter((p) => p.endsWith('.py')),
    ],
    { cwd: root, stdio: 'pipe' },
  );
  const parse = `import vm from 'node:vm'; import { readFileSync } from 'node:fs';
    for (const p of ${JSON.stringify(made.filter((p) => p.endsWith('.mjs')))}) new vm.SourceTextModule(readFileSync(p, 'utf8'), { identifier: p });`;
  execFileSync(process.execPath, ['--experimental-vm-modules', '--no-warnings', '--input-type=module', '-e', parse], {
    cwd: root,
    stdio: 'pipe',
  });
});

check('미리 받을 코드 목록', () => execFileSync('python3', ['tools/web/preload.py', '--check'], { cwd: root, stdio: 'pipe' }));

check('자료 목록', (no) => {
  const kept = JSON.parse(code['src/manifest.js'].replace(/^[\s\S]*?= /, '').replace(/,\s*\};\s*$/, '}')),
    now = Object.fromEntries(
      list('assets').map((p) => {
        const b = readFileSync(join(root, p));
        return [p.slice('assets/'.length), [b.length, createHash('sha1').update(b).digest('hex').slice(0, 8)]];
      }),
    );
  for (const k of new Set([...Object.keys(kept), ...Object.keys(now)]))
    if (String(kept[k]) !== String(now[k])) no(`${k}가 다르다. python3 tools/web/manifest.py 를 돌린다`);
});

check('화면을 여는 데 받는 양', (no) => {
  // 늘리면 그만큼 늦게 열린다. 꼭 늘려야 하면 여는 시간을 다시 재고 여기 숫자도 고친다
  const files = Object.fromEntries(list('assets').map((p) => [p.slice('assets/'.length), readFileSync(join(root, p)).length])),
    small = (k) => k.replace(/^tex\/(?!s\/)/, 'tex/s/'),
    later = (k) => /^(sound|tex\/hi)\/|_more\.bin$/.test(k) || (small(k) !== k && small(k) in files); // 작은 그림이 있으면 그것으로 먼저 연다
  for (const [who, skip, most] of [
    ['PC', 'hero_s.bin', 5.3],
    ['휴대폰', 'hero.bin', 3.9],
  ]) {
    let sum = 0;
    for (const k in files) if (k !== skip && !later(k)) sum += files[k] / 1e6;
    if (sum > most) no(`${who} ${sum.toFixed(2)} MB. ${most} MB를 넘지 않게 한다`);
  }
});

check('소리 목록', (no) => {
  // 없는 소리는 오류 없이 조용히 넘어가므로 여기서 맞춰 본다
  const index = JSON.parse(read('assets/sound/index.json')),
    left = new Set(list('assets/sound').filter((p) => dirname(p) === 'assets/sound' && p.endsWith('.m4a')));
  for (const [n, [f]] of Object.entries(index)) if (!left.delete(`assets/sound/${f}.m4a`)) no(`${n}이 가리키는 ${f}.m4a가 없다`);
  for (const p of left) no(`${basename(p)}가 index.json에 없어 나지 않는다`);
  for (const p of src)
    for (const [, n] of code[p].matchAll(/(?:sound(?:\(\))?\??\.play|\bsay|\.sound|\beffect)\('([가-힣]+\d?)'(?=[,)])/g))
      if (!(n in index)) no(`${p}에서 트는 '${n}'이 index.json에 없다`);
});

check('PC용과 휴대폰용 캐릭터', (no) => {
  const [big, small] = ['hero.bin', 'hero_s.bin'].map((f) => {
    const b = gunzipSync(readFileSync(join(root, 'assets', f))),
      { clips, bones } = JSON.parse(b.subarray(4, 4 + b.readUInt32LE(0)));
    return { 동작: Object.entries(clips).map(([n, c]) => `${n} ${c.frames}장`), 뼈: bones.map((x) => x.name) };
  });
  for (const k of Object.keys(big)) if (String(big[k]) !== String(small[k])) no(`${k}이 서로 다르다. 둘 다 다시 만든다`);
});

check('영어 표', (no) => {
  const EN = new Function('return ' + code['src/lang.js'].match(/const EN = (\{[\s\S]*?\n\});/)[1])(),
    seen = new Map(),
    need = (s, where) => hangul.test(s) && !(s in EN) && no(`${where}의 "${s}"가 표에 없다`),
    clean = (s) => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&').trim();
  for (const [ko, en] of Object.entries(EN)) {
    if (hangul.test(en)) no(`"${ko}"의 영어에 한글이 있다`);
    if (seen.has(en)) no(`"${ko}"와 "${seen.get(en)}"의 영어가 같아 한국어로 되돌릴 수 없다`);
    seen.set(en, ko);
  }
  const body = page
    .slice(page.indexOf('<body'))
    .replace(/<!--[\s\S]*?-->|<(script|noscript|style)\b[\s\S]*?<\/\1\s*>|<(\w+)[^>]* translate="no"[^>]*>[^<]*<\/\2>/g, '');
  for (const [, s] of body.matchAll(/>([^<>]+)</g)) need(clean(s), 'index.html');
  for (const [, s] of body.matchAll(/aria-(?:label|valuetext)="([^"]*)"/g)) need(clean(s), 'index.html');
  for (const [, en, ko] of page.matchAll(/data-en="([^"]*)"[^>]*>([^<]*)</g))
    if (EN[clean(ko)] !== clean(en)) no(`index.html의 data-en "${en}"이 표와 다르다`);
  for (const p of src) {
    for (const [, inside] of code[p].matchAll(/\bt\(([^()]*'[^()]*)\)/g))
      for (const [, s] of inside.matchAll(/'([^'\n]*)'/g)) need(s, p);
    // 낱말 하나는 동작 이름일 수 있어 넘기고, 띄어쓰기가 있는 글만 본다. either(…)는 두 말을 함께 적으므로 뺀다
    const text = code[p].replace(/\/\*[\s\S]*?\*\/|(?<![:'"`\w])\/\/.*$/gm, '').replace(/either\((?:'[^']*'|`[^`]*`)/g, '');
    if (p !== 'src/lang.js') for (const [, s] of text.matchAll(/'([^'\n]*[가-힣] [^'\n]*)'/g)) need(s, p);
  }
});

check('소개 문서의 연결', (no) => {
  for (const p of readdirSync(root).filter((n) => n.endsWith('.md')))
    for (const [, a, b] of read(p).matchAll(/\]\(([^)\s]+)\)|(?:src|href)="([^"]+)"/g)) {
      const to = (a ?? b).split('#')[0];
      if (to && !/^[a-z]+:/i.test(to) && !existsSync(join(root, decodeURIComponent(to)))) no(`${p}에서 가리키는 ${to}가 없다`);
    }
  for (const [, to] of page.matchAll(/content="https:\/\/[^"/]+\/dark-sorcerer-3d\/([^"]+)"/g))
    if (!existsSync(join(root, to))) no(`index.html의 공유 그림 ${to}가 없다`);
});

if (bad.length) {
  console.error('\n' + bad.join('\n'));
  process.exit(1);
}
console.log(done + '가지 모두 통과');
