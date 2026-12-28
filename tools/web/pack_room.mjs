// 성 한 칸, 왕좌 칸, 석상의 형태를 웹이 받는 assets/hall.bin, throne.bin, foe.bin으로 줄여 적는다.
//   node tools/web/pack_room.mjs 임시폴더 assets
// 임시폴더에는 hall.bin(pack_scene.py), throne.bin(step6_foe.mjs), foe.bin(step6_foe.py)이 있어야 한다.
// 새로 만들지 않은 것은 옛 기록에서 꺼낸다: git show 137d763:assets/hall.bin > 임시폴더/hall.bin
// 푸는 쪽은 src/pack.js의 unpackRoom과 unpackFoe
import { gunzipSync } from 'node:zlib';
import { readFileSync } from 'node:fs';
import { parents, guessNormals } from '../../src/codec.js';
import { walk, file, lessen, save, unplane } from './pack.mjs';

const [from, to] = process.argv.slice(2);
if (!to) throw new Error('쓰는 법: node tools/web/pack_room.mjs 임시폴더 assets');
const raw = (n) => {
    const b = gunzipSync(readFileSync(`${from}/${n}.bin`));
    return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength);
  },
  STEP = 1 / 8192, // 자리의 눈금(m)
  UV = 1 / 16384; // 그림 자리의 눈금
/** 값마다 따로 모아(xx…yy…) 새 차례로 옮긴다 */
const move = (n, size, order, get) => {
  const o = new Int32Array(n * size);
  for (let c = 0; c < size; c++) for (let i = 0; i < n; i++) o[c * n + i] = get(order[i], c);
  return o;
};
const less = (a, n, size, P) => {
  const o = a.slice();
  for (let c = 0; c < size; c++) lessen(o, c * n, n, P);
  return o;
};
/** 면을 적고, 점의 새 차례와 이웃을 돌려준다 */
function faces(f, index, n, e) {
  const { sym, ref, order, rank } = walk(index, [index.length], n);
  if (order.length !== n) throw new Error('어느 면에도 없는 점이 있다');
  const now = Array.from(index, (v) => rank[v]);
  Object.assign(e, { count: n, index: index.length, f: f.put(sym, false), r: f.put(ref, false) });
  return { order, now, P: parents(now, n) };
}

for (const name of ['hall', 'throne']) {
  const f = file(),
    buf = unplane(raw(name)),
    size = new DataView(buf).getUint32(12, true),
    J = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 20, size))),
    { attributes, indices } = J.meshes[0].primitives[0],
    read = (i, k, Type) => {
      const a = J.accessors[i],
        o = 28 + size + (J.bufferViews[a.bufferView].byteOffset || 0) + (a.byteOffset || 0);
      return new Type(buf.slice(o, o + a.count * k * Type.BYTES_PER_ELEMENT));
    },
    p = read(attributes.POSITION, 3, Float32Array),
    uv = read(attributes.TEXCOORD_0, 2, Float32Array),
    n = p.length / 3,
    e = { step: STEP, uv: UV },
    { order, P } = faces(f, read(indices, 1, Uint16Array), n, e);
  e.p = f.put(
    less(
      move(n, 3, order, (v, c) => Math.round(p[v * 3 + c] / STEP)),
      ...[n, 3, P],
    ),
  );
  e.u = f.put(
    less(
      move(n, 2, order, (v, c) => Math.round(uv[v * 2 + c] / UV)),
      ...[n, 2, P],
    ),
  );
  save(`${to}/${name}.bin`, f.blobs, e);
}
{
  const f = file(),
    buf = raw('foe'),
    len = new DataView(buf).getUint32(0, true),
    { points: n, faces: count, min, step, ...rest } = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, len))),
    B = new Uint8Array(buf, 4 + len),
    m = count * 3,
    p = new Int32Array(3 * n),
    index = new Uint16Array(m);
  for (let c = 0; c < 3; c++)
    for (let i = 0, v = 0; i < n; i++) {
      const k = c * n + i,
        z = B[k] | (B[k + 3 * n] << 8);
      p[k] = v += (z >>> 1) ^ -(z & 1);
    }
  let o = 6 * n;
  for (let i = 0, top = -1; i < m; i++) {
    index[i] = top + 1 - (B[o + i] | (B[o + m + i] << 8));
    top = Math.max(top, index[i]);
  }
  o += 2 * m;
  const e = { ...rest, min, step },
    { order, now, P } = faces(f, index, n, e),
    q = move(n, 3, order, (v, c) => p[c * n + v]),
    take = (size, Type = Uint8Array) => {
      const a = new Type(buf, 4 + len + o, n * size);
      o += n * size;
      return move(n, size, order, (v, c) => a[c * n + v]);
    };
  e.p = f.put(less(q, n, 3, P));
  // 빛 방향은 팔면체로 접어 형태에서 어림한 값과의 차이만
  const N = take(3, Int8Array),
    g = guessNormals(q, now, n),
    d = new Int32Array(2 * n);
  for (let i = 0; i < n; i++) {
    let [x, y, z] = [N[i], N[n + i], N[2 * n + i]];
    const s = Math.abs(x) + Math.abs(y) + Math.abs(z) || 1;
    x /= s;
    y /= s;
    if (z < 0) [x, y] = [(1 - Math.abs(y)) * (x < 0 ? -1 : 1), (1 - Math.abs(x)) * (y < 0 ? -1 : 1)];
    d[i] = Math.round(x * 63) - Math.round((g[i] * 63) / 127);
    d[n + i] = Math.round(y * 63) - Math.round((g[n + i] * 63) / 127);
  }
  e.n = f.put(d);
  for (const [k, size] of [
    ['j', 4],
    ['w', 4],
    ['ao', 1],
    ['piece', 1],
    ['edge', 1],
  ])
    e[k] = f.put(take(size), false);
  e.lit = [less(take(3), n, 3, P), less(take(3), n, 3, P)].map((a) => f.put(a)); // 받침에 서 있을 때의 구운 빛은 양쪽이 다르다
  save(`${to}/foe.bin`, f.blobs, e);
}
