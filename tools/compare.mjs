// 두 판이 똑같이 움직이는지 견준다. 코드를 정리한 뒤 움직임이 그대로인지 볼 때 쓴다.
//   git worktree add ../옛판 main
//   node tools/compare.mjs ../옛판            (전부)
//   node tools/compare.mjs ../옛판 싸움하나,등장  (고른 것만)
// 난수와 시간을 고정하고 같은 조작을 하며, 여섯 장마다 몸·카메라·빛·불티·석상의 값과 낸 소리를 적어 맞대 본다.
// 그림은 보지 않는다. 재질이나 모양을 바꿨으면 화면도 따로 찍어 본다
import { fileURLToPath } from 'node:url';
import { launch, serve } from './browser.mjs';

const [old, only] = process.argv.slice(2);
if (!old) {
  console.log('쓰는 법: node tools/compare.mjs 옛판폴더 [장면,장면]');
  process.exit(1);
}
const INIT = `{ let a = 7; window.reseed = (n) => (a = n); Math.random = () => { a = (a * 16807) % 2147483647; return a / 2147483647; }; window.requestAnimationFrame = () => 0; }`;
const KIT = `
  window.D = demo; window.L = []; window.said = []; window.N = 0;
  { const so = D.sound(), p = so.play; so.play = function (n, o) { said.push([N, n, o ? JSON.stringify(o) : '']); return p?.call(this, n, o); }; }
  { const fl = D.storm.flash; D.storm.flash = function (...x) { said.push([N, 'flash', JSON.stringify(x)]); return fl.apply(this, x); }; }
  window.sum = (arr) => { let h = 0; for (let i = 0; i < arr.length; i++) h = (h * 31 + arr[i] * 1000) % 1e9; return h; };
  window.KEYS = 'fl flW ft mg mgHold gone id v head turn phase idle lean pitch acc attW look nod rest alive tnW bv bp sitW chin chinW words stop bored step t'.split(' ');
  window.snap = () => { const S = D.S, B = D.bones(), d = D.duel(), l = D.L; D.scene.updateMatrixWorld(true);
    return [N, ...KEYS.map((k) => S[k]), S.att?.n, S.att?.t, S.sit?.m, S.sit?.t, S.scene, S.part, ...S.y, ...D.hero.position.toArray(), sum(Object.values(B).flatMap((b) => b.matrixWorld.elements)),
      ...D.camera.matrixWorld.elements, D.camera.fov, D.cam.yaw, D.cam.shake, ...Object.values(l).map((x) => x.intensity ?? x.strength), ...Object.values(D.stage), D.hush.on, D.hush.z, D.hush.r, D.hush.k,
      D.sparks.next, sum(D.sparks.v), sum(D.sparks.life), D.circle.power, D.ring.r, D.ring.y, D.storm.t, D.storm.p, D.storm.next, d.hp, d.scene?.n, ...d.foes.flatMap((f) => [f.mode, f.hp, ...f.root.position.toArray()]),
      sum(D.cape.p ?? D.cape.table ?? []), D.scene.fog.color.getHex(), D.scene.environmentIntensity, document.body.className, sum(D.scene.children.map((c) => (c.visible ? 1 : 0) + c.id * 0.001))]; };
  window.go = (n, dt = 1 / 60) => { for (let i = 0; i < n; i++) { D.tick(dt); N++; if (N % 6 === 0) L.push(snap()); } };
  window.key = (c, up) => dispatchEvent(new KeyboardEvent(up ? 'keyup' : 'keydown', { code: c, bubbles: true }));
  window.hold = (c, n) => { for (const k of [c].flat()) key(k); go(n); for (const k of [c].flat()) key(k, 1); };
  window.tap = (c, n = 0) => { key(c); key(c, 1); go(n); };
  { const q = D.sparks; for (const k in q) if (q[k] instanceof Float32Array && k !== 'uv') q[k].fill(0); }
  reseed(12345);`;
/** 장면마다 [여는 화면, 하는 조작]. go(장수), hold(자판, 장수), tap(자판, 뒤에 기다릴 장수) */
const RUN = {
  걷기와공격: [
    '#play',
    `go(60); hold('KeyW', 90); hold(['KeyW', 'ShiftLeft'], 150); hold('KeyS', 160); hold('KeyA', 60); hold(['KeyD', 'ShiftLeft'], 80); go(60); hold('KeyX', 120); hold(['KeyX', 'KeyA'], 60); go(200);
    for (const c of ['KeyJ', 'KeyK', 'KeyL', 'KeyU', 'KeyI', 'KeyO', 'KeyE', 'KeyV', 'KeyG']) { tap(c, 60); tap(c === 'KeyJ' ? 'KeyJ' : 'KeyX', 190); } tap('KeyG', 200); for (let i = 0; i < 12; i++) tap('KeyH', 170);
    tap('Space', 80); hold('KeyW', 120); hold(['KeyW', 'ShiftLeft'], 100); tap('KeyJ', 100); tap('KeyU', 140); tap('KeyE', 140); tap('KeyH', 60); tap('KeyK', 200); go(1500);`,
  ],
  왕좌와불: [
    '#play',
    `tap('KeyF', 1100); tap('KeyT', 200); tap('KeyG', 260); tap('KeyT', 200); go(700); tap('KeyF', 260); tap('KeyT', 1200); tap('KeyF', 300); hold('KeyW', 30); D.thunder(true); go(200); D.thunder(false); go(200); tap('KeyF', 300); hold('KeyW', 60); go(100); D.attack('피격옆'); go(200);`,
  ],
  싸움하나: [
    '#play',
    `D.S.head = 0; tap('KeyR', 300); for (let i = 0; i < 70 && !D.duel().scene; i++) { tap(['KeyJ', 'KeyK', 'KeyU', 'KeyO', 'KeyI', 'KeyL'][i % 6], 90); } go(900); tap('KeyR', 200); go(400);`,
  ],
  싸움둘: [
    '#play',
    `D.duel().level = 2; tap('KeyR', 200); go(3600); tap('KeyR', 300); hold('KeyW', 300); tap('KeyF', 300); go(600);`,
  ],
  전시: [
    '#show',
    `go(200); D.views().show.enter(); go(900); for (let i = 0; i < 5; i++) { document.querySelector('#next').click(); go(200); } document.querySelector('#stops button').click(); go(200); key('ArrowRight'); go(120);`,
  ],
  등장: ['', `go(120); D.views().show.enter(); go(1100); go(300);`],
  시선: [
    '#play',
    `D.cam.yaw = D.cam.dy = 0; go(60); for (const [x, y] of [[100, 100], [800, 60], [450, 500]]) { dispatchEvent(new PointerEvent('pointermove', { pointerType: 'mouse', clientX: x, clientY: y })); go(120); } D.cam.yaw = D.cam.dy = 3.1; dispatchEvent(new PointerEvent('pointermove', { pointerType: 'mouse', clientX: 700, clientY: 200 })); go(200);`,
  ],
  끊고잇기: [
    '#play',
    `const J = (x, y, run) => (D.input.joy = x === null ? null : { x, y, run }); J(0.3, -0.35); go(120); J(-0.9, 0.2, true); go(100); J(null); go(60); tap('KeyF', 90); tap('KeyJ', 30); tap('KeyK', 160); tap('KeyF', 60); hold('KeyD', 40); go(60); tap('KeyT', 500); tap('KeyT', 300); tap('KeyT', 300); tap('KeyI', 40); tap('KeyG', 90); tap('KeyG', 300); D.attack('피격무릎'); go(200); D.attack('피격'); D.attack('피격'); go(300); tap('Space', 100); hold('KeyS', 100); tap('KeyO', 260); tap('Space', 60); tap('KeyF', 40); tap('KeyE', 100); D.attack('베기'); D.attack('순간이동'); go(300); hold('KeyS', 200); hold('KeyA', 400);`,
  ],
  동작보기: [
    '#motion',
    `for (const b of [...document.querySelectorAll('button')].filter((b) => b.querySelector('i') && b.querySelector('span'))) { b.click(); go(130); } key('Space'); go(30); key('ArrowRight'); go(20); D.views().go?.('model'); go(120); D.views().go?.('play'); go(300);`,
  ],
  동작보기단추: [
    '#motion',
    `for (const c of ['Space', 'Space', 'ArrowDown', 'ArrowDown', 'ArrowUp', 'ArrowRight', 'ArrowLeft']) { tap(c, 40); } for (const q of ['[data-speed]', '[data-angle]', '#loop', '#path', '#playpause']) for (const b of document.querySelectorAll(q)) { b.click(); go(30); } const k = document.querySelector('#seek'); k.value = 400; k.dispatchEvent(new Event('input')); go(10); k.dispatchEvent(new Event('change')); go(60); for (const h of ['model', 'motion', 'show', 'play', 'motion', 'show']) { document.querySelector('[data-view-to=' + h + ']').click(); go(80); said.push([N, location.hash, document.querySelector('main, body').innerText.length]); }`,
  ],
  모델링보기: [
    '#model',
    `go(60); for (const b of [...document.querySelectorAll('button')].filter((b) => b.getClientRects().length && b.closest('nav, aside, section, div')?.id).slice(0, 60)) { if (/GitHub|English|사진|음악|소리|보기|조작/.test(b.textContent)) continue; b.click(); go(25); } go(100);`,
  ],
};

const sites = [await serve(old), await serve(fileURLToPath(new URL('..', import.meta.url)))];
async function record(site, name) {
  const b = await launch({ width: 900, height: 560 });
  try {
    await b.send('Page.addScriptToEvaluateOnNewDocument', { source: INIT });
    await b.open(site.url + RUN[name][0]);
    await b.run(KIT + ';0');
    await b.run(RUN[name][1] + ';0');
    if (b.errors.length) throw new Error(b.errors[0]);
    return { frames: JSON.parse(await b.run('JSON.stringify(L)')), sounds: JSON.parse(await b.run('JSON.stringify(said)')) };
  } finally {
    await b.close();
  }
}
/** 처음 어긋난 곳을 한 줄로. 똑같으면 null */
function differ(a, b) {
  for (const [what, of] of [
    ['장면', 'frames'],
    ['소리', 'sounds'],
  ]) {
    const i = b[of].findIndex((r, i) => JSON.stringify(r) !== JSON.stringify(a[of][i]));
    if (i >= 0)
      return `${b[of][i][0]}번째 장의 ${what}: ${b[of][i]
        .flatMap((v, k) => (v !== a[of][i]?.[k] ? `[${k}] ${a[of][i]?.[k]} → ${v}` : []))
        .slice(0, 4)
        .join(', ')}`;
    if (a[of].length !== b[of].length) return `${what}의 수: ${a[of].length} → ${b[of].length}`;
  }
  return null;
}
const queue = Object.keys(RUN).filter((n) => !only || only.split(',').includes(n));
let bad = queue.length ? 0 : 1;
await Promise.all(
  [0, 1, 2].map(async () => {
    for (let name; (name = queue.shift());) {
      let gap;
      // 자료가 도착하는 차례가 드물게 난수를 어긋나게 한다. 같은 판끼리도 그럴 수 있어 세 번까지 해 보고, 늘 다를 때만 다르다고 한다
      for (let k = 0; k < 3 && gap !== null; k++)
        try {
          const [a, b] = await Promise.all(sites.map((s) => record(s, name)));
          gap = differ(a, b);
          if (gap === null)
            console.log(`같음 ${name} (${b.frames.length}번 적음, 소리 ${b.sounds.length}번${k ? `, ${k + 1}번째에` : ''})`);
        } catch (e) {
          gap = String(e).slice(0, 300);
        }
      if (gap !== null) {
        bad++;
        console.log(`다름 ${name} ${gap}`);
      }
    }
  }),
);
sites.forEach((s) => s.close());
console.log(bad ? `${bad}가지가 다릅니다` : '모두 똑같이 움직입니다');
process.exit(bad ? 1 : 0);
