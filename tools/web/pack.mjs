// 웹용 자료를 적는 쪽의 공통 규칙: 면을 이웃으로 건너가며 적기, 이웃 평균과의 차이로 적기. 푸는 쪽은 src/codec.js
import { gzipSync } from 'node:zlib';
import { writeFileSync } from 'node:fs';
import { mean } from '../../src/codec.js';

/** 지금까지 나온 가장 큰 번호에서 얼마나 뒤인지로 적힌 번호들 */
export const highWater = (a) => {
  let top = 0;
  return a.map((d) => {
    const v = top - d;
    if (v === top) top++;
    return v;
  });
};
export const fallBehind = (a) => {
  let top = 0;
  return a.map((v) => (v === top ? (top++, 0) : top - v));
};
const key = (a, b) => a * 4194304 + b;
/** 조각마다 이웃을 따라 걷는다. order는 새 번호 → 옛 번호 */
export function walk(I, pieces, n) {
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

export const file = () => {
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
export const lessen = (a, at, n, P) => {
  for (let v = n - 1; v > 0; v--) a[at + v] -= mean(a, at, v, P);
};
/** 머리말과 숫자들을 이어 압축해 쓴다. head가 없으면 숫자만 */
export function save(name, blobs, head) {
  const top = [];
  if (head) {
    const text = Buffer.from(JSON.stringify(head)),
      size = Buffer.alloc(4);
    size.writeUInt32LE(text.length);
    top.push(size, text);
  }
  const z = gzipSync(Buffer.concat([...top, ...blobs]), { level: 9 });
  writeFileSync(name, z);
  console.log(name, Math.round(z.length / 1e3), 'KB');
}
/** 압축이 잘되게 바이트 자리끼리 모아 둔 glb를 원래 순서로 되돌린다. 모으는 쪽은 tools/web/pack_scene.py */
export function unplane(buf) {
  const n = new DataView(buf).getUint32(12, true),
    j = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 20, n))),
    U = new Uint8Array(buf, 28 + n),
    first = {},
    comp = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 },
    size = { 5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4 };
  for (const a of j.accessors) first[a.bufferView] ??= a;
  j.bufferViews.forEach((v, i) => {
    const a = first[i],
      s = v.byteStride || (a && comp[a.type] * size[a.componentType]) || 1,
      o = v.byteOffset || 0,
      m = Math.floor(v.byteLength / s),
      q = U.slice(o, o + m * s);
    if (s > 1) for (let k = 0; k < s; k++) for (let x = 0, p = o + k, r = k * m; x < m; x++, p += s, r++) U[p] = q[r];
  });
  return buf;
}
