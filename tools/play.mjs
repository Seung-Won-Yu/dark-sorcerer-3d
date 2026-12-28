// 페이지를 진짜 Chrome으로 열어 등장, 동작, 싸움, 네 화면, 되살리기, 휴대폰, 받기 실패를 해 보는 검사.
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
  // 바닥에 비치는 그림에 깨진 수가 하나라도 섞이면 번지면서 검은 얼룩이 된다
  window.stained = () => {
    const { target: t } = demo.mirror, a = new Uint16Array(t.width * t.height * 4);
    demo.render();
    demo.renderer.readRenderTargetPixels(t, 0, 0, t.width, t.height, a);
    return a.some((v) => (v & 0x7c00) === 0x7c00);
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
/** 받는 동안 대역으로 준비한 재질이 진짜와 맞는가. 어긋나면 처음 그릴 때 화면이 멈칫한다(src/warm.js) */
async function smooth(b, where) {
  const n = await b.run('demo.unready()');
  must(!n, `${where}: 미리 준비하지 못한 재질이 ${n}가지 있다`);
}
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
  await smooth(b, '여는 순간');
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
    const hits = await b.run('Object.keys(demo.clips()).filter((n) => n.startsWith("피격"))');
    for (const n of [...acts.filter((n) => !['왕좌', '턱괴기', '피격'].includes(n)), ...hits]) {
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
    const other = await b.run(`(() => {
      const { hero, S, input, attack } = demo, way = (keys, s) => {
        const from = hero.position.clone();
        for (const k of keys) input.keys.add(k);
        go(s);
        input.keys.clear();
        return hero.position.distanceTo(from);
      };
      hero.position.set(0, 0, -11); go(1);
      const back = way(['back'], 3); go(2);
      attack('부양'); go(3);
      const glide = way(['u', 'run'], 3), up = S.fl; go(2);
      attack('부양'); go(4);
      return [back, glide, up, S.fl];
    })()`);
    must(other[0] > 1, `뒷걸음: ${other[0].toFixed(1)} m밖에 가지 않는다`);
    must(other[1] > 3 && other[2] && !other[3], `날기: ${JSON.stringify(other)}`);
    const seat = await b.run(`(() => {
      const { hero, S, attack } = demo;
      hero.position.set(0, 0, -23.2); go(1); attack('왕좌'); go(9);
      const on = S.sit?.m; attack('턱괴기'); go(3); const chin = S.chin; attack('왕좌'); go(6);
      return [on, chin, S.sit];
    })()`);
    must(seat[0] === 'on' && seat[1] && !seat[2], `왕좌에 앉고 일어서기: ${JSON.stringify(seat)}`);
    const stains = await b.run(`(() => {
      const { hero, cam } = demo;
      let n = 0;
      hero.position.set(0, 0, -4);
      for (let i = 0; i < 24; i++) {
        cam.yaw += 0.27; cam.pitch = 0.05 + 0.06 * (i % 5); hero.position.z -= 0.8; go(1 / 30);
        n += stained();
      }
      return n;
    })()`);
    must(!stains, `바닥에 비치는 그림이 24곳 가운데 ${stains}곳에서 깨진다`);
    await smooth(b, '동작을 마친 뒤');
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
    // 멈추거나 처음으로 돌아가면, 미리 틀어 둔 소리도 함께 멈춰야 한다
    for (const [to, button] of [
      ['motion', '#playpause'],
      ['show', '#replay'],
    ]) {
      await b.click(`nav a[href="#${to}"]`);
      await b.run('go(3); window.quiet = 0; (demo.S.att ??= { voice: [] }).voice = [{ stop: () => quiet++ }]; 1');
      await b.click(button);
      must(await b.run('quiet > 0'), `${button}: 눌러도 앞의 소리가 멈추지 않는다`);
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

  /** 뒤쪽 탭에서 열기. 브라우저가 타이머를 1초에 한 번으로 늦추므로, 여는 길에 타이머로 쉬는 곳이 많으면 몇십 초가 걸린다 */
  async 뒤쪽탭(b, site) {
    await b.send('Page.addScriptToEvaluateOnNewDocument', {
      source: `Object.defineProperty(document, 'hidden', { get: () => !window.shown });
        window.naps = 0;
        { const real = setTimeout; window.setTimeout = (f, ms, ...a) => { if (!window.shown) naps++; return real(f, ms, ...a); }; }`,
    });
    await b.open(site.url + '#play');
    const naps = await b.run('naps');
    must(naps < 8, `여는 동안 타이머로 ${naps}번 쉰다. src/base.js의 breathe를 쓴다`);
    await b.run('window.shown = true; document.dispatchEvent(new Event("visibilitychange"))');
    await b.run(KIT);
    await b.run('go(1)');
    await seen(b, '뒤쪽 탭에서 연 뒤');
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
    // 글이 더 긴 영어로, 가장 좁은 휴대폰에서도
    const size = (width, height) =>
      b.send('Emulation.setDeviceMetricsOverride', {
        width,
        height,
        deviceScaleFactor: 1,
        mobile: true,
        screenWidth: width,
        screenHeight: height,
      });
    await b.click('#lang');
    for (const w of [360, 320]) {
      await size(w, 640);
      await b.until(`innerWidth === ${w}`, '좁은 화면', 5e3);
      for (const to of ['show', 'play']) {
        await b.click(`nav a[href="#${to}"]`);
        await b.run('go(3)');
        await fits(`${w}칸 영어 ${to}`);
      }
    }
    await b.click('#lang');
    await size(390, 844);
    await b.until('innerWidth === 390', '되돌리기', 5e3);
    await b.click('.act[data-act="베기"]');
    must(await b.run('demo.S.att?.n === "베기"'), '단추를 만져도 베지 않는다');
    await b.run('go(4)');
    await seen(b, '세로 화면');
    await size(844, 390);
    await b.until('innerWidth === 844', '눕히기', 5e3);
    await b.run('go(1)');
    await fits('가로');
    await seen(b, '가로 화면');
  },

  /** 연결이 나쁠 때: 다시 받아서 열리거나, 이유와 다시 여는 단추가 보여야 한다 */
  async 고장(b, site) {
    const shown = (id) => `document.getElementById('${id}').checkVisibility({ visibilityProperty: true })`;
    await b.send('Network.enable');
    await b.send('Network.setCacheDisabled', { cacheDisabled: true });
    // 큰 자료가 한 번 끊기고, 소리 목록은 아예 오지 않는다
    site.faults.set('assets/hall.bin', { times: 1, half: true });
    site.faults.set('assets/sound/index.json', {});
    await b.open(site.url);
    // 휠로는 들어가지지 않는다. 들어가지면 브라우저가 소리를 막은 채로 시작된다
    await b.send('Input.dispatchMouseEvent', { type: 'mouseWheel', x: 480, y: 100, deltaX: 0, deltaY: 240 });
    await wait(300);
    must(await b.run('document.body.hasAttribute("data-hold")'), '휠만 굴려도 소리 없이 시작된다');
    await wait(3e3); // 소리 목록을 네 번 받아 보고 그만두기까지
    site.faults.clear();
    await b.run('dispatchEvent(new Event("online")); 1');
    for (const end = Date.now() + 10e3; !site.seen.includes('assets/sound/slash1.m4a'); await wait(100))
      must(Date.now() < end, '연결이 돌아와도 효과음을 받지 않는다');
    // 첫 화면으로 들어온 사람에게도 멈췄다는 안내가 보인다. 자료를 받는 중에 미리 눌러 둔다
    site.faults.set('assets/hall.bin', { times: 2 });
    await b.send('Page.navigate', { url: site.url + '?early' });
    await b.until('window.hasSound && !document.body.classList.contains("ready")', '받는 중', 15e3);
    await b.click('#enter');
    await b.until(
      'document.body.classList.contains("ready") && !document.body.hasAttribute("data-hold")',
      '미리 눌러 들어가기',
      60e3,
    );
    const told = await b.run(`(async () => {
      window.old = 1;
      demo.renderer.getContext().getExtension('WEBGL_lose_context').loseContext();
      await new Promise((r) => setTimeout(r, 200));
      return ${shown('load')};
    })()`);
    must(told, '화면이 멈췄는데 안내가 보이지 않는다');
    await b.until('!window.old && document.body.classList.contains("ready")', '멈춘 화면 되살리기', 60e3);
    // 코드 파일 하나를 받지 못한다
    site.faults.set('src/storm.js', {});
    await b.run('sessionStorage.clear(); window.old = 1');
    await b.send('Page.navigate', { url: site.url + '?again' });
    await b.until(`!window.old && ${shown('msg')} && ${shown('again')}`, '코드를 못 받았을 때 이유와 다시 여는 단추', 15e3);
    site.faults.clear();
    await b.click('#again');
    await b.until('document.body.classList.contains("ready")', '눌러서 다시 열기', 60e3);
    must(!b.broken.length, `받지 못했을 때 코드가 멎는다: ${b.broken[0]}`);
    b.errors.length = 0; // 일부러 낸 받기 오류
  },

  /** 그림과 소리를 빠짐없이 펼쳐 본다. 화면이 뜬 뒤에 받는 것은 깨져도 티가 나지 않는다 */
  async 자료(b, site) {
    await b.open(site.url + '#play');
    const bad = await b.run(`(async () => {
      const [{ files }, { TRACKS }] = await Promise.all(['manifest', 'music'].map((n) => import(new URL('src/' + n + '.js', document.baseURI)))),
        ear = new OfflineAudioContext(2, 1, 48000),
        bad = TRACKS.filter((n) => !files['sound/music/' + n + '.m4a']).map((n) => '없는 곡 ' + n);
      for (const n of Object.keys(files)) {
        try {
          const r = await fetch('assets/' + n);
          if (/\\.(avif|webp)$/.test(n)) (await createImageBitmap(await r.blob())).close();
          else if (n.endsWith('.m4a')) await ear.decodeAudioData(await r.arrayBuffer());
        } catch {
          bad.push(n);
        }
      }
      return bad;
    })()`);
    must(!bad.length, `펼쳐지지 않는다: ${bad.join(', ')}`);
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
    const file = join(SHOTS, `${name}.jpg`),
      shoot = () => Promise.race([b.shot(file), wait(5e3).then(() => Promise.reject(new Error('5초 안에 찍히지 않았다')))]);
    // 새로고침하는 사이면 찍히지 않으므로 조금 뒤에 한 번 더 찍는다
    if (b)
      await shoot()
        .catch(() => wait(1e3).then(shoot))
        .then(
          () => console.log(`  그때 화면: ${file}`),
          (e) => console.log(`  화면을 찍지 못했다: ${e.message}`),
        );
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
    for (let n; (n = queue.shift());) results.push(await test(n));
  }),
);
const failed = results.filter((ok) => !ok).length;
console.log(failed ? `${total}가지 가운데 ${failed}가지 실패` : `${total}가지 모두 통과`);
process.exit(failed ? 1 : 0);
