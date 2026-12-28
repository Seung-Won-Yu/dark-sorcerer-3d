// pack_hero.py가 만든 캐릭터 묶음을 웹이 받는 두 파일로 나눈다.
//   node tools/web/split_hero.mjs 묶음.bin assets/hero      → assets/hero.bin, assets/hero_more.bin
//   node tools/web/split_hero.mjs 묶음_s.bin assets/hero_s  → 휴대폰용
//
// 앞 파일: 화면을 여는 데 필요한 것. 형태와 동작, 크게 움직이는 천 모양. 받는 대로 풀 수 있게 푸는 차례로 적는다.
// 뒤 파일: 화면이 뜬 뒤 채우는 자잘한 천 모양과 그 세기.
// 면은 이웃으로 건너가며 적고, 빛 방향과 결 방향은 형태에서 어림한 값과의 차이만 적는다. 푸는 쪽은 src/codec.js와 src/pack.js
import { gunzipSync, gzipSync } from 'node:zlib';
import { readFileSync, writeFileSync } from 'node:fs';
import { Reader, unwalk, parents, mean, restore, guessNormals, guessTangents } from '../../src/codec.js';

const [from, to] = process.argv.slice(2);
if (!to) throw new Error('쓰는 법: node tools/web/split_hero.mjs 묶음.bin assets/hero');
const FIRST = { 망토: 40, 치마: 16, 자락: 16 }; // 앞 파일에 넣을 천 모양의 수. 치마와 자락은 세기를 함께 쓰므로 같아야 한다

/** 지금까지 나온 가장 큰 번호에서 얼마나 뒤인지로 적힌 번호들 */
const highWater = (a) => {
  let top = 0;
  return a.map((d) => {
    const v = top - d;
    if (v === top) top++;
    return v;
  });
};
const fallBehind = (a) => {
  let top = 0;
  return a.map((v) => (v === top ? (top++, 0) : top - v));
};
const key = (a, b) => a * 4194304 + b;
/** 조각마다 이웃을 따라 걷는다. order는 새 번호 → 옛 번호 */
function walk(I, pieces, n) {
  const sym = [],
    ref = [],
    order = [],
    rank = new Int32Array(n).fill(-1),
    next = new Int32Array(n).fill(-1),
    prev = new Int32Array(n).fill(-1);
  let base = 0;
  const name = (v) => {
    rank[v] = order.length;
    order.push(v);
  };
  for (const count of pieces) {
    const T = count / 3,
      done = new Uint8Array(T),
      where = new Map(),
      used = new Set();
    for (let t = 0; t < T; t++)
      for (let k = 0; k < 3; k++) where.set(key(I[base + t * 3 + k], I[base + t * 3 + ((k + 1) % 3)]), t * 3 + k);
    const use = (x, y, z) => used.add(key(x, y)).add(key(y, z)).add(key(z, x));
    for (let s = 0; s < T; s++) {
      if (done[s]) continue;
      done[s] = 1;
      const [a, b, c] = [0, 1, 2].map((k) => I[base + s * 3 + k]);
      for (const v of [a, b, c])
        if (rank[v] < 0) {
          ref.push(0);
          name(v);
        } else ref.push(order.length - rank[v]);
      use(a, b, c);
      [next[a], next[b], next[c], prev[b], prev[c], prev[a]] = [b, c, a, a, b, c];
      const stack = [
        [c, a],
        [b, c],
        [a, b],
      ];
      while (stack.length) {
        const [p, q] = stack.pop();
        if (used.has(key(q, p))) continue;
        const e = where.get(key(q, p)),
          t = Math.floor(e / 3);
        if (e === undefined || done[t]) {
          sym.push(4);
          continue;
        }
        done[t] = 1;
        const v = I[base + t * 3 + ((e + 2) % 3)];
        if (rank[v] < 0) {
          sym.push(0);
          name(v);
          [next[p], prev[v], next[v], prev[q]] = [v, p, q, v];
        } else if (v === next[q]) {
          sym.push(1);
          [next[p], prev[v]] = [v, p];
        } else if (v === prev[p]) {
          sym.push(2);
          [next[v], prev[q]] = [q, v];
        } else {
          sym.push(3);
          ref.push(order.length - rank[v]);
          [next[p], prev[q]] = [v, v];
        }
        use(q, p, v);
        stack.push([p, v], [v, q]);
      }
    }
    base += count;
  }
  return { sym, ref, order, rank };
}

const file = () => {
  const blobs = [];
  return {
    blobs,
    /** 정수들을 부호를 접어 넣고 바이트 자리끼리 모아 적는다 */
    put(a, signed = true) {
      const z = Array.from(a, (v) => (signed ? (v < 0 ? -2 * v - 1 : 2 * v) : v)),
        most = z.reduce((x, y) => Math.max(x, y), 0),
        planes = most < 256 ? 1 : most < 65536 ? 2 : 3,
        b = Buffer.alloc(planes * z.length);
      for (let q = 0; q < planes; q++) for (let i = 0; i < z.length; i++) b[q * z.length + i] = z[i] >>> (8 * q);
      blobs.push(b);
      return [z.length, planes];
    },
  };
};
/** 이웃 평균과의 차이. 뒤에서부터 빼면 앞의 값이 아직 그대로다 */
const lessen = (a, at, n, P) => {
  for (let v = n - 1; v > 0; v--) a[at + v] -= mean(a, at, v, P);
};
const slice = (a, size, picks) => {
  const out = new Int32Array(size * picks.length);
  picks.forEach((k, i) => out.set(a.subarray(k * size, k * size + size), i * size));
  return out;
};
const range = (a, b) => Array.from({ length: b - a }, (_, i) => a + i);

const buf = gunzipSync(readFileSync(from)),
  R = new Reader({ buf, upTo: async () => {} }),
  H = await R.head(),
  one = file(),
  two = file(),
  meshes = [];
for (const e of H.meshes) {
  const { s, count: n, ...rest } = e,
    I = highWater(await R.next(s.i, false)),
    P = parents(I, n),
    old = {};
  for (const [k, c] of [
    ['p', 3],
    ['n', 2],
    ['t', 3],
    ['u', 2],
  ]) {
    old[k] = await R.next(s[k]);
    for (let i = 0; i < c; i++) restore(old[k], i * n, n, P);
  }
  old.j = await R.next(s.j, false);
  old.w = await R.next(s.w, false);
  const pieces = e.parts.flatMap(([, , q]) => q.map(([, c]) => c)),
    { sym, ref, order, rank } = walk(I, pieces, n),
    index = I.map((v) => rank[v]);
  if (order.length !== n) throw new Error(`${e.name}: 어느 면에도 없는 점이 있다`);
  const again = unwalk(sym, ref, pieces, n),
    faces = (a) => {
      // 조각마다 삼각형의 묶음이 같은지 본다. 삼각형의 차례와 시작점은 바뀐다
      let at = 0;
      return pieces.map((c) => {
        const L = [];
        for (const end = at + c; at < end; at += 3) {
          const t = [a[at], a[at + 1], a[at + 2]],
            k = t.indexOf(Math.min(...t));
          L.push([t[k], t[(k + 1) % 3], t[(k + 2) % 3]].join());
        }
        return L.sort().join(' ');
      });
    };
  if (faces(index).some((v, i) => v !== faces(again)[i])) throw new Error(`${e.name}: 면이 원래와 다르게 풀린다`);
  const move = (a, c) => {
      const o = new Int32Array(a.length);
      for (let k = 0; k < c; k++) for (let i = 0; i < n; i++) o[k * n + i] = a[k * n + order[i]];
      return o;
    },
    Q = parents(again, n),
    p = move(old.p, 3),
    u = move(old.u, 2),
    nn = move(old.n, 2),
    tt = move(old.t, 3),
    gn = guessNormals(p, again, n),
    gt = guessTangents(p, u, nn, again, n),
    S = { f: one.put(sym, false), r: one.put(ref, false) },
    less = (a, c) => {
      const o = a.slice();
      for (let k = 0; k < c; k++) lessen(o, k * n, n, Q);
      return o;
    };
  S.p = one.put(less(p, 3));
  S.n = one.put(nn.map((v, i) => v - gn[i]));
  S.u = one.put(less(u, 2));
  const side = tt.slice(2 * n); // 그림이 뒤집힌 쪽인지
  lessen(side, 0, n, Q);
  S.t = one.put([...tt.subarray(0, 2 * n).map((v, i) => v - gt[i]), ...side]);
  S.j = one.put(move(old.j, 4), false);
  S.w = one.put(move(old.w, 4), false);
  if (e.targets) {
    S.dp = one.put(move(await R.next(s.dp), 3 * e.targets));
    S.dn = one.put(move(await R.next(s.dn), 3 * e.targets));
  } else if (e.modes) {
    const weld = highWater(await R.next(s.weld, false)),
      m = await R.next(s.m),
      W = parents(
        I.map((v) => weld[v]),
        e.weld,
      ),
      first = FIRST[e.name];
    for (let k = 0; k < e.modes * 3; k++) restore(m, k * e.weld, e.weld, W);
    // 합친 점도 새 차례로
    const to = new Int32Array(e.weld).fill(-1),
      back = [];
    for (const v of order) if (to[weld[v]] < 0) to[weld[v]] = back.push(weld[v]) - 1;
    const now = Int32Array.from(order, (v) => to[weld[v]]),
      X = parents(
        again.map((v) => now[v]),
        e.weld,
      );
    S.weld = one.put(fallBehind(now), false);
    S.m = range(0, e.modes).map((k) => {
      const a = new Int32Array(e.weld * 3);
      for (let c = 0; c < 3; c++) for (let i = 0; i < e.weld; i++) a[c * e.weld + i] = m[(k * 3 + c) * e.weld + back[i]];
      for (let c = 0; c < 3; c++) lessen(a, c * e.weld, e.weld, X);
      return (k < first ? one : two).put(a)[1];
    });
    rest.first = first;
  }
  meshes.push({ ...rest, count: n, s: S });
}
// 동작: 세기는 앞 파일이 가진 모양의 것만 앞에
const early = [],
  late = [];
let at = 0;
for (const n of H.order) {
  const { targets, modes, first = targets } = meshes.find((m) => m.name === n),
    all = targets ?? modes;
  early.push(...range(at, at + first));
  late.push(...range(at + first, at + all));
  at += all;
}
if (meshes.find((m) => m.name === '치마').first !== meshes.find((m) => m.name === '자락').first)
  throw new Error('치마와 자락의 수가 다르다');
const clips = {};
for (const n in H.clips) {
  const c = H.clips[n],
    q = await R.next(c.q),
    t = await R.next(c.t),
    w = await R.next(c.w);
  clips[n] = {
    ...c,
    q: one.put(q),
    t: one.put(t),
    w: one.put(slice(w, c.frames, early)),
    later: two.put(slice(w, c.frames, late)),
  };
}
const head = Buffer.from(JSON.stringify({ ...H, meshes, clips })),
  size = Buffer.alloc(4);
size.writeUInt32LE(head.length);
for (const [name, parts] of [
  [to + '.bin', [size, head, ...one.blobs]],
  [to + '_more.bin', two.blobs],
]) {
  const z = gzipSync(Buffer.concat(parts), { level: 9 });
  writeFileSync(name, z);
  console.log(name, Math.round(z.length / 1e3), 'KB');
}
