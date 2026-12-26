// 저장소가 어긋나지 않았는지 한 번에 본다. 올릴 때마다 GitHub Actions가 돌리고, 손으로는 이렇게 돌린다:
//   node tools/check.mjs
// 설치할 것은 없다(Node 20 이상, Python 3).
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { dirname, join, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';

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
    for (const [, inside] of code[p].matchAll(/\bt\(([^()]*'[^()]*)\)/g)) for (const [, s] of inside.matchAll(/'([^'\n]*)'/g)) need(s, p);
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
});

if (bad.length) {
  console.error('\n' + bad.join('\n'));
  process.exit(1);
}
console.log(done + '가지 모두 통과');
