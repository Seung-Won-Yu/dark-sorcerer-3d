// 처음 온 사람이 3D를 볼 때까지 걸리는 시간을 잰다.
//   node tools/load.mjs                 (지금 판, 조건마다 세 번)
//   node tools/load.mjs ../옛판 휴대폰 5  (다른 폴더, 조건, 횟수)
// 공개 서버처럼 HTTP/2와 gzip으로 내주고, 그래픽카드가 재질을 처음 준비하는 시간까지 넣는다.
// 컴퓨터가 한가할 때, 두 판을 번갈아 재서 비교한다. 인증서를 만드는 데 openssl을 쓴다
import { createSecureServer } from 'node:http2';
import { execFileSync } from 'node:child_process';
import { createHash, X509Certificate } from 'node:crypto';
import { existsSync, mkdtempSync, readFileSync, rmSync, statSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { extname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { gzipSync } from 'node:zlib';
import { launch } from './browser.mjs';

const [dir = fileURLToPath(new URL('..', import.meta.url)), names = 'PC,빠른PC,휴대폰', times = '3'] = process.argv.slice(2);
/** mbps 받는 속도, rtt 오가는 시간(ms), cpu 처리를 몇 배 늦출지 */
const LINES = {
  PC: { mbps: 20, rtt: 40, cpu: 1 },
  빠른PC: { mbps: 300, rtt: 15, cpu: 1 },
  휴대폰: { mbps: 12, rtt: 70, cpu: 4, phone: true },
};
const TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript',
  '.css': 'text/css',
  '.avif': 'image/avif',
  '.webp': 'image/webp',
  '.svg': 'image/svg+xml',
  '.m4a': 'audio/mp4',
  '.json': 'application/json',
};

const tmp = mkdtempSync(join(tmpdir(), 'sorcerer-load-')),
  pem = { key: join(tmp, 'k.pem'), cert: join(tmp, 'c.pem') };
execFileSync(
  'openssl',
  ['req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-keyout', pem.key, '-out', pem.cert, '-days', '2', '-subj', '/CN=localhost'],
  { stdio: 'ignore' },
);
const key = readFileSync(pem.key),
  cert = readFileSync(pem.cert),
  trust = createHash('sha256')
    .update(new X509Certificate(cert).publicKey.export({ type: 'spki', format: 'der' }))
    .digest('base64');
rmSync(tmp, { recursive: true });
const kept = new Map();
function file(p) {
  if (!kept.has(p)) {
    const f = join(dir, p);
    if (!existsSync(f) || !statSync(f).isFile()) return null;
    const raw = readFileSync(f),
      zip = /\.(html|js|css|svg|json|bin)$/.test(p);
    kept.set(p, { body: zip ? gzipSync(raw, { level: 6 }) : raw, zip });
  }
  return kept.get(p);
}
const server = createSecureServer({ key, cert, allowHTTP1: true, settings: { maxConcurrentStreams: 500 } }, (q, r) => {
  const p = decodeURIComponent(q.url.split('?')[0]).slice(1) || 'index.html',
    f = p.includes('..') ? null : file(p);
  if (!f) {
    r.writeHead(404);
    return r.end();
  }
  r.writeHead(200, {
    'content-type': TYPES[extname(p)] ?? 'application/octet-stream',
    'cache-control': 'max-age=600',
    'content-length': f.body.length,
    ...(f.zip && { 'content-encoding': 'gzip' }),
  });
  r.end(f.body);
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));

/** 화면이 열린 때를 적어 둔다 */
const WATCH = `new MutationObserver(() => { if (!window.openedAt && document.body?.classList.contains('ready')) window.openedAt = performance.now(); }).observe(document, { subtree: true, attributes: true, childList: true, attributeFilter: ['class'] });`;
/** 셰이더마다 아무 일도 하지 않는 줄을 다르게 넣어, 그래픽카드가 전에 만들어 둔 것을 다시 쓰지 못하게 한다 */
const COLD = (r) =>
  `(()=>{const P=WebGL2RenderingContext.prototype,o=P.shaderSource,ty=P.getShaderParameter;P.shaderSource=function(s,t){const f=ty.call(this,s,this.SHADER_TYPE)===this.FRAGMENT_SHADER;if(f||/^#version 300/.test(t.trim()))t=t.replace(/void\\s+main\\s*\\(\\s*(void)?\\s*\\)\\s*\\{/,m=>m+(f?'if(gl_FragCoord.x<-${(1000 + r * 1e5).toFixed(3)})discard;':'if(gl_VertexID<-${Math.floor(1000 + r * 1e8)}){gl_Position=vec4(0.);return;}'));return o.call(this,s,t)}})()`;
const READ = `(() => { const got = performance.getEntriesByType('resource').filter((e) => e.responseEnd <= openedAt + 5);
  return { open: openedAt, first: performance.getEntriesByName('first-contentful-paint')[0]?.startTime, mb: got.reduce((a, e) => a + e.transferSize, 0) / 1e6, files: got.length }; })()`;
const middle = (a) => a.toSorted((x, y) => x - y)[a.length >> 1],
  sec = (ms) => (ms / 1000).toFixed(1);
for (const name of names.split(',')) {
  const c = LINES[name],
    runs = [];
  for (let k = 0; k < +times; k++) {
    const b = await launch({
      ...(c.phone ? { width: 390, height: 844, scale: 2, phone: true } : { width: 1440, height: 900 }),
      args: [`--ignore-certificate-errors-spki-list=${trust}`],
    });
    try {
      await b.send('Network.enable');
      await b.send('Page.addScriptToEvaluateOnNewDocument', { source: WATCH + COLD(Math.random()) });
      await b.send('Network.emulateNetworkConditions', {
        offline: false,
        latency: c.rtt,
        downloadThroughput: c.mbps * 125e3,
        uploadThroughput: c.mbps * 60e3,
      });
      if (c.cpu > 1) await b.send('Emulation.setCPUThrottlingRate', { rate: c.cpu });
      await b.open(`https://localhost:${server.address().port}/`);
      runs.push(await b.run(READ));
      if (b.errors.length) console.log('  경고', b.errors.slice(0, 3));
    } finally {
      await b.close();
    }
  }
  const of = (k) => runs.map((r) => r[k]);
  console.log(
    `${name}: ${sec(middle(of('open')))}초 [${of('open').map(sec).join(' ')}], 첫 그림 ${sec(middle(of('first')))}초, 받은 양 ${middle(of('mb')).toFixed(1)} MB(${middle(of('files'))}개)`,
  );
}
server.close();
process.exit(0);
