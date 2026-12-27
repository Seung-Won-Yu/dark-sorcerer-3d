// 페이지를 진짜 Chrome으로 열어 등장, 동작, 싸움, 네 화면, 되살리기, 휴대폰을 차례로 해 보는 검사.
// 쓰는 법: node tools/play.mjs [검사 이름…]   이름이 없으면 모두 한다.
// 시간은 손으로 돌려서(demo.tick) 컴퓨터가 느려도 결과가 같다. 걸리면 그때 화면을 SHOTS 폴더에 남긴다
import { spawnSync } from 'node:child_process';
import { mkdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { serve, launch, wait } from './browser.mjs';

if (!globalThis.WebSocket) {
  // Node 20과 21은 켜 주어야 쓸 수 있다
  const r = spawnSync(process.execPath, ['--experimental-websocket', '--no-warnings', ...process.argv.slice(1)], {
    stdio: 'inherit',
  });
  process.exit(r.status ?? 1);
}

const SHOTS = process.env.SHOTS ?? join(tmpdir(), 'sorcerer-shots'),
  LIMIT = 150e3, // 한 검사에 줄 수 있는 시간
  TOGETHER = 3; // 한꺼번에 띄우는 창
const must = (ok, what) => {
  if (!ok) throw new Error(what);
};

/** 페이지 안에서 쓸 도구: 시간 돌리기, 깨진 숫자 찾기, 그려진 화면의 밝기 재기 */
const KIT = `(() => {
  demo.manual(true);
  const { hero, camera, tick, S } = demo;
  const whole = (a) => { for (let i = 0; i < a.length; i++) if (!Number.isFinite(a[i])) return false; return true; };
  window.sane = () => {
    if (!whole([...hero.position, ...camera.position, S.head, S.v])) return '주인이나 카메라의 자리';
    const b = Object.values(demo.bones()).find((b) => !whole(b.matrixWorld.elements));
    if (b) return '뼈 ' + b.name;
    if (!whole(demo.cape.off)) return '망토';
    return '';
  };
  window.go = (s, stop) => {
    for (let i = 0; i < s * 60; i++) {
      tick(1 / 60);
      if (i % 10 === 0) { const bad = sane(); if (bad) throw new Error('숫자가 깨졌다: ' + bad); }
      if (stop?.()) return i / 60;
    }
    return -1;
  };
  window.look = () => {
    demo.render();
    const c = Object.assign(document.createElement('canvas'), { width: 64, height: 36 }), x = c.getContext('2d');
    x.drawImage(demo.renderer.domElement, 0, 0, 64, 36);
    const d = x.getImageData(0, 0, 64, 36).data, l = [];
    for (let i = 0; i < d.length; i += 4) l.push(0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2]);
    const mean = l.reduce((a, b) => a + b) / l.length;
    return { mean, spread: Math.sqrt(l.reduce((a, b) => a + (b - mean) ** 2, 0) / l.length), white: l.filter((v) => v > 245).length / l.length };
  };
  return 1;
})()`;
/** 화면이 까맣거나 하얗거나 밋밋하지 않은가 */
async function seen(b, where) {
  const { mean, spread, white } = await b.run('look()');
  must(
    mean > 4 && mean < 130 && spread > 4 && white < 0.2,
    `${where}: 화면이 이상하다. 밝기 ${mean.toFixed(1)}, 차이 ${spread.toFixed(1)}`,
  );
}
const enter = async (b, url) => {
  await b.open(url);
  await b.run(KIT);
};

const TESTS = {
  async 등장(b, site) {
    await enter(b, site.url);
    must(await b.run('document.body.hasAttribute("data-hold")'), '들어가기 전에 기다리지 않는다');
    await b.click('#enter');
    await b.until('!document.body.hasAttribute("data-hold")', '들어가기 단추');
    await b.run('go(6); window.G = demo.views().show.G; 1');
    must(await b.run('G.phase === "intro"'), '등장 장면이 시작되지 않는다');
    await seen(b, '등장 장면');
    must((await b.run('go(40, () => G.phase === "stop")')) > 0, '등장 장면이 끝나지 않는다');
    await b.run('go(2)');
    await seen(b, '전시 화면');
    await b.click('#next');
    must(await b.run('G.i === 1'), '다음 자리로 넘어가지 않는다');
  },

  async 동작(b, site) {
    await enter(b, site.url + '#play');
    const acts = await b.run('[...new Set([...document.querySelectorAll("[data-act]")].map((e) => e.dataset.act))]');
    must(acts.length >= 12, `단추가 ${acts.length}개뿐이다`);
    for (const n of acts.filter((n) => n !== '왕좌' && n !== '턱괴기')) {
      const did = await b.run(
        `(() => { demo.attack(${JSON.stringify(n)}); const did = demo.S.att?.n || demo.S.fl; go(7); return !!did; })()`,
      );
      must(did, `${n}: 눌러도 움직이지 않는다`);
      if (n === '부양') await b.run('demo.attack("부양"); go(3)');
      if (n === '불끄기') await b.run('demo.attack("불끄기"); go(5)');
      must(await b.run('!demo.S.att && !demo.S.fl'), `${n}: 끝나도 제자리로 돌아오지 않는다`);
    }
    await seen(b, '동작을 마친 뒤');
    const far = await b.run(`(() => {
      const { hero, S, input } = demo, from = hero.position.clone();
      for (const k of ['u', 'run']) input.keys.add(k);
      go(3); input.keys.clear(); go(2);
      return [hero.position.distanceTo(from), S.v];
    })()`);
    must(far[0] > 4 && far[1] < 0.05, `뛰다가 멈추기: ${far[0].toFixed(1)} m, 남은 빠르기 ${far[1].toFixed(2)}`);
    const seat = await b.run(`(() => {
      const { hero, S, attack } = demo;
      hero.position.set(0, 0, -23.2); go(1); attack('왕좌'); go(9);
      const on = S.sit?.m; attack('턱괴기'); go(3); const chin = S.chin; attack('왕좌'); go(6);
      return [on, chin, S.sit];
    })()`);
    must(seat[0] === 'on' && seat[1] && !seat[2], `왕좌에 앉고 일어서기: ${JSON.stringify(seat)}`);
  },

  async 싸움(b, site) {
    await enter(b, site.url + '#play');
    await b.run(`(() => {
      const D = (window.D = demo.duel());
      window.brawl = (stop) => go(240, () => {
        D.hp = Math.max(D.hp, 60); // 규칙이 아니라 흐름을 보는 검사라 지지 않게 둔다
        if (D.foe?.fights && !demo.S.att) demo.attack(['베기', '내려찍기', '치켜들기', '마법진', '겨누기'][Math.floor(Math.random() * 5)]);
        return stop();
      });
      return 1;
    })()`);
    await b.click('#wakefoe');
    must(await b.run('D.in.length === 1 && go(12, () => D.foe?.fights) > 0'), '석상이 깨어나 덤비지 않는다');
    must((await b.run('brawl(() => D.level === 2)')) > 0, '석상 하나가 무너지지 않는다');
    await b.run('go(2); demo.attack("석상")');
    must(await b.run('D.in.length === 2 && go(20, () => D.foes.every((f) => f.fights)) > 0'), '두 석상이 함께 깨어나지 않는다');
    await seen(b, '두 석상과 싸우기');
    const lost = await b.run('go(240, () => { window.both ||= D.foes.every((f) => f.mode === "act"); return D.scene; })');
    must(lost > 0 && (await b.run('D.scene?.n === "lose" && D.hp === 0')), '가만히 서 있어도 지지 않는다');
    must(!(await b.run('!!window.both')), '두 석상이 한꺼번에 때린다');
    await b.run('go(2.5)');
    must(await b.run('demo.S.att?.n === "피격무릎" && D.ui.fate.classList.contains("on")'), '진 장면이 나오지 않는다');
    await b.until('getComputedStyle(document.getElementById("retry")).visibility === "visible"', '다시 싸우기 단추', 5e3);
    await b.click('#retry');
    must(
      await b.run('go(20, () => D.in.length === 2 && D.foes.every((f) => f.fights)) > 0 && D.hp === 100'),
      '다시 싸우기가 안 된다',
    );
    must((await b.run('brawl(() => D.scene)')) > 0, '두 석상이 무너지지 않는다');
    await b.run('go(3)');
    must(await b.run('D.scene?.n === "win" && +localStorage.getItem("best") > 0'), '이긴 장면이나 기록이 없다');
    await seen(b, '이긴 장면');
    must(await b.run('go(8); !D.scene && !demo.S.scene && !demo.S.att'), '이긴 뒤 조작으로 돌아오지 않는다');
    // 쓰러질 만큼 맞은 직후에 남은 석상을 모두 끝냈으면 이긴 것이다
    const tie = await b.run(`(() => {
      D.call();
      go(30, () => D.in.length === 2 && D.foes.every((f) => f.fights));
      D.hp = 1;
      D.safe = 0;
      demo.S.att = null;
      D.hurt(D.foes[0], { n: '베기' });
      if (!D.late.length) return '맞지 않았다';
      for (const f of D.foes) (f.hp = 1), f.damage(50, f.chest.clone(), f.chest.clone().set(0, 0, 1), true);
      go(3, () => D.scene);
      return D.scene?.n;
    })()`);
    must(tie === 'win', `먼저 이기고도 진다: ${tie}`);
  },

  async 화면(b, site) {
    await enter(b, site.url + '?lang=en#play');
    for (const [to, name] of [
      ['motion', '동작 보기'],
      ['model', '모델링 보기'],
      ['show', '전시 보기'],
      ['play', '조작하기'],
    ]) {
      await b.click(`nav a[href="#${to}"]`);
      await b.until(`document.body.dataset.view === '${to}'`, name, 5e3);
      await b.run('go(3)');
      await seen(b, name);
      // 언어를 바꾸는 단추 말고는 한글이 보이면 안 된다
      const left =
        await b.run(`[...document.querySelectorAll('body *')].filter((e) => e.getClientRects().length && !e.closest('[lang="ko"], script, style')
        && [...e.childNodes].some((n) => n.nodeType === 3 && /[가-힣]/.test(n.data))).map((e) => e.textContent.trim()).filter((s) => s !== '한국어').slice(0, 3)`);
      must(!left.length, `${name}: 영어 화면에 한글이 남았다. ${left.join(' / ')}`);
    }
  },

  async 되살리기(b, site) {
    const lose = 'window.old = 1; demo.renderer.getContext().getExtension("WEBGL_lose_context").loseContext(); 1',
      back = '!window.old && document.body.classList.contains("ready")';
    await b.open(site.url + '#play');
    await b.run('demo.hero.position.set(1.2, 0, -9); 1');
    await wait(300);
    await b.run(lose);
    await b.until(back, '멈춘 화면 되살리기', 60e3);
    const [x, , z] = await b.run('demo.hero.position.toArray()');
    must(Math.hypot(x - 1.2, z + 9) < 0.3, `있던 자리로 돌아오지 않았다: ${x.toFixed(1)}, ${z.toFixed(1)}`);
    must(site.seen.includes('assets/hero_s.bin'), '되살릴 때 가벼운 캐릭터를 받지 않는다');
    await b.run(lose);
    await b.until('!document.getElementById("again").hidden', '또 멈췄을 때 다시 열기 단추', 10e3);
    await b.click('#again');
    await b.until(back, '눌러서 다시 열기', 60e3);
    b.errors.length = 0; // 화면이 멈출 때 브라우저가 남기는 경고
    // 느린 기기에서 받아 둔 코드로 다시 열 때 순서가 꼬이지 않는가
    await b.send('Emulation.setCPUThrottlingRate', { rate: 6 });
    for (let i = 0; i < 6; i++) {
      await b.run('window.old = 1');
      await b.send('Page.reload');
      // 시간으로 기다리지 않는다. 앞의 것이 시작되기 전에 또 시키면 브라우저가 거절한다
      await b.until('!window.old && document.readyState === "complete"', '새로고침하면 열리지 않는다', 60e3);
      must(!b.errors.length, `새로고침하면 열리지 않는다: ${b.errors[0]}`);
    }
  },

  async 휴대폰(b, site) {
    await enter(b, site.url + '#play');
    must(site.seen.includes('assets/hero_s.bin') && !site.seen.includes('assets/hero.bin'), '휴대폰이 무거운 캐릭터를 받는다');
    must(
      site.seen.some((p) => p.startsWith('assets/tex/s/')),
      '휴대폰이 큰 그림을 받는다',
    );
    const fits = async (how) => {
      const out = await b.run(`(() => {
        const bad = [...document.querySelectorAll('button, a, #stick')].filter((e) => getComputedStyle(e).visibility === 'visible' && e.getClientRects().length).filter((e) => {
          const r = e.getBoundingClientRect();
          return r.left < -1 || r.right > innerWidth + 1 || r.top < -1 || r.bottom > innerHeight + 1;
        }).map((e) => e.textContent.trim() || e.id);
        return document.documentElement.scrollWidth > innerWidth ? ['가로로 넘침', ...bad] : bad;
      })()`);
      must(!out.length, `${how}: 화면 밖에 있다. ${out.join(', ')}`);
    };
    await fits('세로');
    await b.click('.act[data-act="베기"]');
    must(await b.run('demo.S.att?.n === "베기"'), '단추를 만져도 베지 않는다');
    await b.run('go(4)');
    await seen(b, '세로 화면');
    await b.send('Emulation.setDeviceMetricsOverride', {
      width: 844,
      height: 390,
      deviceScaleFactor: 1,
      mobile: true,
      screenWidth: 844,
      screenHeight: 390,
    });
    await b.until('innerWidth === 844', '눕히기', 5e3);
    await b.run('go(1)');
    await fits('가로');
    await seen(b, '가로 화면');
  },
};
const WINDOW = { 휴대폰: { width: 390, height: 844, phone: true } };

async function test(name) {
  const site = await serve(),
    from = Date.now();
  let b, timer;
  try {
    b = await launch(WINDOW[name] ?? { width: 960, height: 540 });
    await Promise.race([
      TESTS[name](b, site),
      new Promise((_, no) => (timer = setTimeout(() => no(new Error(`${LIMIT / 1e3}초가 지나도 끝나지 않는다`)), LIMIT))),
    ]);
    must(!b.errors.length, `화면 오류: ${b.errors.slice(0, 3).join(' / ')}`);
    console.log(`통과 ${name} (${((Date.now() - from) / 1e3).toFixed(0)}초)`);
    return true;
  } catch (e) {
    console.log(`실패 ${name}: ${e.message}`);
    mkdirSync(SHOTS, { recursive: true });
    const file = join(SHOTS, `${name}.jpg`);
    await Promise.race([b?.shot(file).then(() => console.log(`  그때 화면: ${file}`)), wait(5e3)]).catch(() => {});
    return false;
  } finally {
    clearTimeout(timer);
    await b?.close();
    site.close();
  }
}
const names = process.argv.slice(2),
  strange = names.filter((n) => !TESTS[n]);
if (strange.length) {
  console.error(`없는 검사: ${strange.join(', ')}. 있는 것: ${Object.keys(TESTS).join(', ')}`);
  process.exit(2);
}
const queue = names.length ? names : Object.keys(TESTS),
  total = queue.length,
  results = [];
await Promise.all(
  Array.from({ length: TOGETHER }, async () => {
    for (let n; (n = queue.shift()); ) results.push(await test(n));
  }),
);
const failed = results.filter((ok) => !ok).length;
console.log(failed ? `${total}가지 가운데 ${failed}가지 실패` : `${total}가지 모두 통과`);
process.exit(failed ? 1 : 0);
