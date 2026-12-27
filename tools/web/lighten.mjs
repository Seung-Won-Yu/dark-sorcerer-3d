// 면 줄이기: 점을 새로 만들지 않고 있던 점 가운데서만 골라 남긴다. 그래서 펼친 그림, 뼈 비중, 천 모양이 그대로 맞는다.
// pack_hero.py가 부른다. node tools/web/lighten.mjs 들어온파일 나갈파일
//   들어온 파일: 설명(JSON 길이 4바이트 + JSON) + 자세마다의 점 자리(f32) + 점의 빛 방향(f32) + 점의 중요도(f32) + 번호(u32) + 면마다의 무리(u32)
//   나갈 파일: 남은 면의 원래 번호(u32) + 그 면의 점 번호 셋(u32)
import { readFileSync, writeFileSync } from 'node:fs';

const raw = readFileSync(process.argv[2]),
  buf = raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength),
  len = new DataView(buf).getUint32(0, true),
  { points: n, faces, poses, keep, shade } = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, len)));
let at = 4 + len;
const take = (Type, k) => {
  const a = new Type(buf.slice(at, at + k * 4));
  at += k * 4;
  return a;
};
const P = Array.from({ length: poses }, () => take(Float32Array, n * 3)),
  L = take(Float32Array, n * 3),
  care = take(Float32Array, n),
  I = take(Uint32Array, faces * 3),
  group = take(Uint32Array, faces);

// 갈라진 점(같은 자리, 같은 무리)을 하나로 본다. W: 점 → 합친 점
const W = new Uint32Array(n).fill(0xffffffff),
  seen = new Map(),
  first = [];
for (let f = 0; f < faces; f++)
  for (let k = 0; k < 3; k++) {
    const v = I[f * 3 + k];
    if (W[v] !== 0xffffffff) continue;
    const p = P[0],
      key = `${p[v * 3]},${p[v * 3 + 1]},${p[v * 3 + 2]},${group[f]}`;
    let w = seen.get(key);
    if (w === undefined) {
      seen.set(key, (w = first.length));
      first.push(v);
    }
    W[v] = w;
  }
const N = first.length,
  X = P.map((p) => {
    const o = new Float64Array(N * 3);
    for (let w = 0; w < N; w++) for (let k = 0; k < 3; k++) o[w * 3 + k] = p[first[w] * 3 + k];
    return o;
  });

const alive = new Uint8Array(faces).fill(1),
  faceOf = Array.from({ length: N }, () => []);
let left = faces;
for (let f = 0; f < faces; f++) {
  const a = W[I[f * 3]],
    b = W[I[f * 3 + 1]],
    c = W[I[f * 3 + 2]];
  if (a === b || b === c || a === c) {
    alive[f] = 0;
    left--;
    continue;
  }
  faceOf[a].push(f);
  faceOf[b].push(f);
  faceOf[c].push(f);
}

// 점마다 '둘레 면에서 얼마나 벗어나는가'를 재는 식(자세마다 하나)
const Q = X.map(() => new Float64Array(N * 10));
const plane = (q, w, x, y, z, d, k) => {
  const o = w * 10;
  q[o] += k * x * x;
  q[o + 1] += k * x * y;
  q[o + 2] += k * x * z;
  q[o + 3] += k * x * d;
  q[o + 4] += k * y * y;
  q[o + 5] += k * y * z;
  q[o + 6] += k * y * d;
  q[o + 7] += k * z * z;
  q[o + 8] += k * z * d;
  q[o + 9] += k * d * d;
};
const cross = (x, a, b, c) => {
  const [ax, ay, az, bx, by, bz] = [
    x[b * 3] - x[a * 3],
    x[b * 3 + 1] - x[a * 3 + 1],
    x[b * 3 + 2] - x[a * 3 + 2],
    x[c * 3] - x[a * 3],
    x[c * 3 + 1] - x[a * 3 + 1],
    x[c * 3 + 2] - x[a * 3 + 2],
  ];
  return [ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx];
};
const edges = new Map(), // 모서리 → [쓰는 면의 수, 갈라졌는가]
  EK = (a, b) => (a < b ? a * N + b : b * N + a);
for (let f = 0; f < faces; f++) {
  if (!alive[f]) continue;
  const v = [I[f * 3], I[f * 3 + 1], I[f * 3 + 2]],
    w = v.map((i) => W[i]);
  X.forEach((x, p) => {
    const c = cross(x, ...w),
      l = Math.hypot(...c);
    if (l < 1e-14) return;
    const [nx, ny, nz] = c.map((q) => q / l),
      d = -(nx * x[w[0] * 3] + ny * x[w[0] * 3 + 1] + nz * x[w[0] * 3 + 2]);
    for (const i of [0, 1, 2]) plane(Q[p], w[i], nx, ny, nz, d, l * 0.5 * care[v[i]]);
  });
  for (const [i, j] of [
    [0, 1],
    [1, 2],
    [2, 0],
  ]) {
    const k = EK(w[i], w[j]),
      e = edges.get(k),
      ends = w[i] < w[j] ? v[i] * n + v[j] : v[j] * n + v[i];
    if (!e) edges.set(k, { count: 1, ends, seam: false, f, a: w[i], b: w[j] });
    else {
      e.count++;
      if (e.ends !== ends) e.seam = true;
    }
  }
}
// 가장자리와 그림이 갈라지는 선은 옆으로 밀리지 않게 붙든다
const rim = new Uint8Array(N);
for (const e of edges.values()) {
  const open = e.count !== 2;
  if (!open && !e.seam) continue;
  if (open) {
    rim[e.a]++;
    rim[e.b]++;
  }
  const w = [0, 1, 2].map((k) => W[I[e.f * 3 + k]]);
  X.forEach((x, p) => {
    const c = cross(x, ...w),
      d = [0, 1, 2].map((k) => x[e.b * 3 + k] - x[e.a * 3 + k]),
      s = [c[1] * d[2] - c[2] * d[1], c[2] * d[0] - c[0] * d[2], c[0] * d[1] - c[1] * d[0]],
      l = Math.hypot(...s);
    if (l < 1e-14) return;
    const u = s.map((q) => q / l),
      o = -(u[0] * x[e.a * 3] + u[1] * x[e.a * 3 + 1] + u[2] * x[e.a * 3 + 2]),
      k = (d[0] ** 2 + d[1] ** 2 + d[2] ** 2) * (open ? 6 : 1.5);
    plane(Q[p], e.a, ...u, o, k);
    plane(Q[p], e.b, ...u, o, k);
  });
}
const isRim = (a, b) => {
  let c = 0;
  for (const f of faceOf[a]) if (W[I[f * 3]] === b || W[I[f * 3 + 1]] === b || W[I[f * 3 + 2]] === b) c++;
  return c === 1;
};

/** a를 b로 옮길 때 생기는 어긋남 */
function cost(a, b) {
  let s = 0;
  for (let p = 0; p < poses; p++) {
    const q = Q[p],
      x = X[p][b * 3],
      y = X[p][b * 3 + 1],
      z = X[p][b * 3 + 2];
    for (const o of [a * 10, b * 10])
      s +=
        q[o] * x * x +
        2 * (q[o + 1] * x * y + q[o + 2] * x * z + q[o + 3] * x) +
        q[o + 4] * y * y +
        2 * (q[o + 5] * y * z + q[o + 6] * y) +
        q[o + 7] * z * z +
        2 * q[o + 8] * z +
        q[o + 9];
  }
  const l =
    (X[0][a * 3] - X[0][b * 3]) ** 2 + (X[0][a * 3 + 1] - X[0][b * 3 + 1]) ** 2 + (X[0][a * 3 + 2] - X[0][b * 3 + 2]) ** 2;
  return Math.max(s / poses, 0) + 3e-7 * l * care[first[a]]; // 평평한 데서는 짧은 모서리부터 줄여 면의 크기를 고르게 한다
}
// 값이 작은 것부터 꺼내는 더미
const hc = [],
  hd = [];
function push(c, d) {
  let i = hc.length;
  hc.push(c);
  hd.push(d);
  while (i) {
    const u = (i - 1) >> 1;
    if (hc[u] <= c) break;
    hc[i] = hc[u];
    hd[i] = hd[u];
    i = u;
  }
  hc[i] = c;
  hd[i] = d;
}
function pop() {
  const d = hd[0],
    c = hc.pop(),
    e = hd.pop(),
    m = hc.length;
  if (m) {
    let i = 0;
    for (;;) {
      let k = 2 * i + 1;
      if (k >= m) break;
      if (k + 1 < m && hc[k + 1] < hc[k]) k++;
      if (hc[k] >= c) break;
      hc[i] = hc[k];
      hd[i] = hd[k];
      i = k;
    }
    hc[i] = c;
    hd[i] = e;
  }
  return d;
}
const stamp = new Uint32Array(N),
  gone = new Uint8Array(N),
  offer = (a, b) => push(cost(a, b), [a, b, stamp[a], stamp[b]]),
  around = (a) => {
    const s = new Set();
    for (const f of faceOf[a]) for (let k = 0; k < 3; k++) s.add(W[I[f * 3 + k]]);
    s.delete(a);
    return s;
  };
for (const e of edges.values()) {
  offer(e.a, e.b);
  offer(e.b, e.a);
}
edges.clear();

/** a를 b로 합쳐도 되는가. 되면 a쪽 점마다 옮겨 갈 b쪽 점을 돌려준다 */
function plan(a, b) {
  const to = new Map();
  let shared = 0;
  for (const f of faceOf[a]) {
    let va = -1,
      vb = -1;
    for (let k = 0; k < 3; k++) {
      const v = I[f * 3 + k];
      if (W[v] === a) va = v;
      else if (W[v] === b) vb = v;
    }
    if (vb < 0) continue;
    shared++;
    if (to.has(va) && to.get(va) !== vb) return null; // b쪽이 갈라져 있어 어느 쪽으로 갈지 정할 수 없다
    to.set(va, vb);
  }
  if (!shared || shared > 2) return null;
  if (rim[a] && (rim[a] !== 2 || !isRim(a, b))) return null; // 가장자리는 가장자리를 따라서만
  if (shared === 1 && !rim[a]) return null;
  let common = 0;
  const na = around(a);
  for (const x of around(b)) if (na.has(x)) common++;
  if (common !== shared) return null; // 구멍이나 겹친 면이 생긴다
  for (const f of faceOf[a]) {
    const w = [W[I[f * 3]], W[I[f * 3 + 1]], W[I[f * 3 + 2]]];
    if (w.includes(b)) continue;
    for (let k = 0; k < 3; k++) if (W[I[f * 3 + k]] === a && !to.has(I[f * 3 + k])) return null;
    const u = w.map((x) => (x === a ? b : x));
    for (const x of X) {
      const o = cross(x, ...w),
        m = cross(x, ...u),
        lo = Math.hypot(...o),
        lm = Math.hypot(...m);
      if (lm < 1e-12 || (lo > 1e-12 && o[0] * m[0] + o[1] * m[1] + o[2] * m[2] < 0.35 * lo * lm)) return null; // 면이 뒤집힌다
    }
  }
  return to;
}
/** a를 옮긴 뒤 a가 있던 자리의 빛 방향이 얼마나 달라지는가. 구운 굴곡 그림은 원래 빛 방향에 맞춰져 있어, 틀어지면 쇠가 번들거린다 */
function tilt(a, to) {
  let worst = 0,
    area = 0;
  for (const [va, vb] of to) {
    let near = Infinity,
      off = 0;
    for (const f of faceOf[a]) {
      const v = [I[f * 3], I[f * 3 + 1], I[f * 3 + 2]];
      if (v.includes(vb) || !v.includes(va)) continue;
      const u = v.map((x) => (x === va ? vb : x)),
        w = u.map((x) => W[x]),
        x = X[0],
        full = cross(x, ...w),
        ll = full[0] ** 2 + full[1] ** 2 + full[2] ** 2;
      area += Math.sqrt(ll) / 6;
      if (ll < 1e-24) continue;
      // a의 옛 자리를 새 면 위의 무게로 나타낸다
      const k = [
        [w[1], w[2]],
        [w[2], w[0]],
        [w[0], w[1]],
      ].map(([p, q]) => {
        const c = cross(x, a, p, q);
        return (c[0] * full[0] + c[1] * full[1] + c[2] * full[2]) / ll;
      });
      const out = Math.max(0, -Math.min(...k));
      if (out >= near) continue;
      near = out;
      const e = k.map((q) => Math.max(q, 0)),
        m = [0, 1, 2].map((c) => e[0] * L[u[0] * 3 + c] + e[1] * L[u[1] * 3 + c] + e[2] * L[u[2] * 3 + c]),
        l = Math.hypot(...m) || 1;
      off = (m[0] / l - L[va * 3]) ** 2 + (m[1] / l - L[va * 3 + 1]) ** 2 + (m[2] / l - L[va * 3 + 2]) ** 2;
    }
    worst = Math.max(worst, off);
  }
  return worst * area * shade * shade * care[first[a]];
}
const debt = new Float64Array(N); // 먼저 합친 점들의 빛 방향 어긋남
const goal = Math.round(faces * keep);
while (left > goal && hc.length) {
  const [a, b, sa, sb, known] = pop();
  if (gone[a] || gone[b] || stamp[a] !== sa || stamp[b] !== sb) continue;
  const to = plan(a, b);
  if (!to) continue;
  if (known === undefined) {
    const t = tilt(a, to) + debt[a];
    push(cost(a, b) + t, [a, b, sa, sb, t]); // 빛 방향까지 넣은 값으로 다시 줄을 세운다
    continue;
  }
  debt[b] += known;
  for (const f of faceOf[a]) {
    const w = [W[I[f * 3]], W[I[f * 3 + 1]], W[I[f * 3 + 2]]];
    if (w.includes(b)) {
      alive[f] = 0;
      left--;
      for (const x of w) if (x !== a) faceOf[x].splice(faceOf[x].indexOf(f), 1);
    } else {
      for (let k = 0; k < 3; k++) if (W[I[f * 3 + k]] === a) I[f * 3 + k] = to.get(I[f * 3 + k]);
      faceOf[b].push(f);
    }
  }
  faceOf[a] = [];
  gone[a] = 1;
  for (const q of Q) for (let k = 0; k < 10; k++) q[b * 10 + k] += q[a * 10 + k];
  stamp[b]++;
  for (const x of around(b)) {
    offer(b, x);
    offer(x, b);
  }
}
const out = new Uint32Array(left * 4);
for (let f = 0, i = 0; f < faces; f++)
  if (alive[f]) {
    out[i] = f;
    out.set(I.subarray(f * 3, f * 3 + 3), left + i * 3);
    i++;
  }
writeFileSync(process.argv[3], out);
console.log(`면 ${faces} → ${left}`);
