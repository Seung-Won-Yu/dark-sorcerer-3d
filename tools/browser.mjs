// 컴퓨터에 깔린 Chrome을 따로 띄워 페이지를 열고 누르고 재는 도구. 설치할 것은 없다(Node 20 이상).
// play.mjs가 쓴다. 쓰던 Chrome과는 다른 임시 프로필로 떠서 서로 건드리지 않는다
import { execFileSync, spawn, spawnSync } from 'node:child_process';
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { tmpdir } from 'node:os';
import { dirname, extname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

if (!globalThis.WebSocket) {
  // Node 20과 21은 켜 주어야 쓸 수 있다. 이 파일을 불러 쓰는 도구를 통째로 다시 띄운다
  const r = spawnSync(process.execPath, ['--experimental-websocket', '--no-warnings', ...process.argv.slice(1)], {
    stdio: 'inherit',
  });
  process.exit(r.status ?? 1);
}
export const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const TYPE = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript',
  '.css': 'text/css',
  '.avif': 'image/avif',
  '.webp': 'image/webp',
  '.svg': 'image/svg+xml',
  '.m4a': 'audio/mp4',
};
export const wait = (ms) => new Promise((r) => setTimeout(r, ms));

const BASE = '/dark-sorcerer-3d/'; // 공개 주소처럼 한 칸 아래에 둔다. '/assets/…'라고 잘못 적은 것이 여기서 걸린다
/**
 * 저장소를 공개 주소와 같은 모양으로 보여 주는 작은 서버. seen에는 받아 간 파일이 차례로 쌓인다.
 * faults에 적은 파일은 주지 않는다. { times: 1, half: true }면 한 번만, 반을 보내다가 끊는다
 */
export async function serve(dir = root) {
  const seen = [],
    faults = new Map(),
    // 대소문자까지 같은 파일만 준다. Mac은 가리지 않고 열어 주어서, 올린 뒤에야 깨진 것을 알게 된다
    kept = new Set(
      execFileSync('git', ['ls-files', '-coz', '--exclude-standard'], { cwd: dir, encoding: 'utf8' }).split('\0').filter(Boolean),
    ),
    server = createServer((q, r) => {
      const at = decodeURIComponent(new URL(q.url, 'http://x').pathname),
        p = at === BASE ? 'index.html' : at.startsWith(BASE) ? at.slice(BASE.length) : '',
        file = join(dir, p),
        fault = faults.get(p);
      if (!kept.has(p) || !existsSync(file)) return void r.writeHead(404).end();
      const type = { 'content-type': TYPE[extname(file)] ?? 'application/octet-stream' },
        body = readFileSync(file);
      if (fault && (fault.times === undefined || fault.times-- > 0)) {
        if (!fault.half) return void r.destroy();
        r.writeHead(200, { ...type, 'content-length': body.length });
        return void r.write(body.subarray(0, body.length >> 1), () => r.destroy());
      }
      seen.push(p);
      r.writeHead(200, type).end(body);
    });
  await new Promise((ok) => server.listen(0, '127.0.0.1', ok));
  return { url: `http://127.0.0.1:${server.address().port}${BASE}`, seen, faults, close: () => server.close() };
}

const CHROME = [
  process.env.CHROME,
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/usr/bin/google-chrome',
  '/usr/bin/chromium',
].find((p) => p && existsSync(p));

/** 창 하나를 띄운다. phone이면 손가락으로 만지는 작은 화면으로 꾸민다. soft면 그래픽카드 없이 그린다 */
export async function launch({
  width = 1280,
  height = 720,
  scale = 1,
  phone = false,
  soft = !!process.env.CI && process.platform === 'linux',
  args = [],
} = {}) {
  if (!CHROME) throw new Error('Chrome을 찾지 못했습니다. CHROME에 실행 파일의 자리를 적어 주세요');
  const home = mkdtempSync(join(tmpdir(), 'sorcerer-')),
    child = spawn(
      CHROME,
      [
        ...['--headless=new', '--no-first-run', '--no-default-browser-check', '--disable-background-networking', '--mute-audio'],
        ...(soft ? ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] : ['--enable-gpu']),
        ...(!soft && process.platform === 'darwin' ? ['--use-angle=metal'] : []),
        ...(process.env.CI && process.platform === 'linux' ? ['--no-sandbox'] : []),
        ...['--remote-debugging-port=0', `--user-data-dir=${home}`, `--window-size=${width},${height}`, ...args, 'about:blank'],
      ],
      { stdio: 'ignore' },
    ),
    gone = new Promise((r) => child.once('exit', r)),
    close = async () => {
      child.kill();
      await gone;
      rmSync(home, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
    };
  try {
    const mark = join(home, 'DevToolsActivePort');
    for (let i = 0; i < 300 && !existsSync(mark); i++) await wait(100);
    if (!existsSync(mark)) throw new Error('Chrome이 30초 안에 뜨지 않았다');
    const port = readFileSync(mark, 'utf8').split('\n')[0],
      tab = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((t) => t.type === 'page'),
      ws = new WebSocket(tab.webSocketDebuggerUrl),
      asked = new Map(),
      errors = [], // 화면에 찍힌 경고까지 모두
      broken = []; // 코드가 멎은 것만
    let id = 0;
    await new Promise((ok, no) => Object.assign(ws, { onopen: ok, onerror: no }));
    ws.onmessage = ({ data }) => {
      const m = JSON.parse(data);
      if (m.id) {
        const [ok, no, method] = asked.get(m.id);
        asked.delete(m.id);
        if (m.error) no(new Error(`${method}: ${m.error.message}`));
        else ok(m.result);
      } else if (m.method === 'Runtime.exceptionThrown') {
        const e = m.params.exceptionDetails;
        broken.push(e.exception?.description ?? e.text);
        errors.push(broken.at(-1));
      } else if (m.method === 'Runtime.consoleAPICalled' && ['error', 'warning', 'assert'].includes(m.params.type))
        errors.push(m.params.args.map((a) => a.value ?? a.description).join(' '));
      else if (m.method === 'Log.entryAdded' && m.params.entry.level === 'error')
        errors.push(`${m.params.entry.text} ${m.params.entry.url ?? ''}`);
    };
    const send = (method, params = {}) =>
      new Promise((ok, no) => {
        asked.set(++id, [ok, no, method]);
        ws.send(JSON.stringify({ id, method, params }));
      });
    /** 페이지 안에서 식 하나를 셈해 값을 받는다 */
    const run = async (expression) => {
      const r = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
      if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? r.exceptionDetails.text);
      return r.result.value;
    };
    /** 식이 참이 될 때까지 기다린다 */
    const until = async (expression, what, ms = 90e3) => {
      for (const end = Date.now() + ms; Date.now() < end; await wait(100)) {
        const v = await run(expression).catch(() => null); // 페이지가 바뀌는 사이에는 답이 없다
        if (v) return v;
        if (broken.length) throw new Error(`${what}: ${broken[0]}`); // 코드가 멎었으면 더 기다리지 않는다
      }
      throw new Error(`${what}: ${ms / 1e3}초를 기다려도 되지 않았다. ${errors.slice(-2).join(' / ')}`);
    };
    const open = async (url) => {
      await send('Page.navigate', { url });
      const id = (n) => `document.getElementById('${n}')`,
        end = await until(
          `document.body?.classList.contains('ready') ? 'ready' : ${id('again')}?.hidden === false && ${id('msg')}.textContent`,
          '화면 열기',
        );
      if (end !== 'ready') throw new Error(`화면 열기: ${end}`);
    };
    const click = async (selector) => {
      const [x, y] = await run(
        `(() => { const r = [...document.querySelectorAll(${JSON.stringify(selector)})].find((e) => e.getClientRects().length).getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; })()`,
      );
      if (phone) {
        await send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y }] });
        await send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
      } else
        for (const type of ['mousePressed', 'mouseReleased'])
          await send('Input.dispatchMouseEvent', { type, x, y, button: 'left', clickCount: 1 });
    };
    const shot = async (file, quality = 88) => {
      const r = await send('Page.captureScreenshot', { format: 'jpeg', quality });
      writeFileSync(file, Buffer.from(r.data, 'base64'));
    };
    for (const d of ['Runtime', 'Log', 'Page']) await send(d + '.enable');
    await send('Emulation.setDeviceMetricsOverride', {
      width,
      height,
      deviceScaleFactor: scale,
      mobile: phone,
      screenWidth: width,
      screenHeight: height,
    });
    // 서버로 쓰는 컴퓨터는 움직임 줄이기가 켜져 있기도 하다
    await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: 'no-preference' }] });
    if (phone) await send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 });
    return { send, run, until, open, click, shot, errors, broken, close };
  } catch (e) {
    await close();
    throw e;
  }
}
