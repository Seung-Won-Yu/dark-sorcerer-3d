// 석상 만들기 1/2: 공개된 자료에서 돌로 깎을 모양과, 왕좌 칸에 붙박이로 서 있던 옛 석상을 꺼낸다.
// 옛 석상은 구운 빛을 옮겨 오는 데 쓰고, 왕좌 칸에서는 떼어 낸다. 이어서 step6_foe.py와 pack_room.mjs를 돌린다.
//   git show 7dbbcd8:assets/throne.bin > 임시폴더/throne_old.bin
//   (pack_scene.py로 왕좌 칸을 새로 만들었으면 위 줄 대신 그 throne.bin을 임시폴더/throne_old.bin으로)
//   node tools/web/step6_foe.mjs 임시폴더
import { register } from 'node:module';
import { gunzipSync, gzipSync } from 'node:zlib';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '../..'),
  out = process.argv[2];
if (!out) throw new Error('결과를 둘 폴더를 적어 주세요');
mkdirSync(out, { recursive: true });
// 브라우저의 importmap과 같은 일을 한다
const hook = `const at = ${JSON.stringify('file://' + root.split('/').map(encodeURIComponent).join('/') + '/lib/')};
export const resolve = (s, c, n) => s === 'three' ? { url: at + 'three.module.js', format: 'module', shortCircuit: true } : n(s, c);
export const load = async (u, c, n) => u.endsWith('.js') && !u.includes('node_modules') ? { ...(await n(u, { ...c, format: 'module' })), format: 'module' } : n(u, c);`;
register('data:text/javascript,' + encodeURIComponent(hook));
globalThis.self = globalThis;
globalThis.matchMedia = () => ({ matches: false });
globalThis.screen = { width: 1, height: 1 };
globalThis.navigator ??= { userAgent: 'node' };
const THREE = await import('three'),
  { unpackHero, unpackMore, whole } = await import(path.join(root, 'src/pack.js')),
  { unplane } = await import('./pack.mjs'),
  { Motion } = await import(path.join(root, 'src/motion.js'));
const raw = (file) => {
  const b = gunzipSync(readFileSync(file));
  return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength);
};

const H = await unpackHero(whole(raw(path.join(root, 'assets/hero.bin'))));
await unpackMore(H, whole(raw(path.join(root, 'assets/hero_more.bin'))));
const stand = H.clips['서있기'],
  from = {};
let at = 0;
for (const n of H.order) {
  from[n] = at;
  at += H.meshes.find((m) => m.name === n).targets;
}
from['자락'] = from['치마'];
const body = new THREE.Group();
body.add(H.bones[0]);
body.updateMatrixWorld(true);
const rest = H.bones.map((b) => b.matrixWorld.clone());
const pos = [],
  skin = [],
  weight = [],
  index = [],
  label = [],
  names = [];
for (const { name, parts, cloth, targets } of H.meshes) {
  const g = parts[0].geometry.attributes,
    n = g.position.count,
    base = pos.length / 3,
    p = Float32Array.from(g.position.array);
  // 서 있을 때의 천 모양과 쥔 손을 굳힌다
  for (let k = 0; k < targets; k++) {
    const w = stand.w[from[name] + k];
    if (!w) continue;
    if (cloth) {
      const { weld, count, scale, m } = cloth;
      for (let c = 0; c < 3; c++) for (let i = 0; i < n; i++) p[i * 3 + c] += w * scale[k] * m[(k * 3 + c) * count + weld[i]];
    } else {
      const d = parts[0].geometry.morphAttributes.position[k].array;
      for (let i = 0; i < p.length; i++) p[i] += w * d[i];
    }
  }
  names.push(name);
  for (const v of p) pos.push(v);
  for (const v of g.skinIndex.array) skin.push(v);
  for (const v of g.skinWeight.array) weight.push(v / 255);
  for (let i = 0; i < n; i++) label.push(names.length - 1);
  for (const { mat, geometry } of parts) if (mat !== '눈') for (const v of geometry.index.array) index.push(base + v);
}
// 받침 위에 선 자세
new Motion(H).write(
  new Motion(H).eval(
    { 서있기: [1, 0] },
    { q: new Float32Array(H.bones.length * 4), t: new Float32Array(3), w: new Float32Array(H.nw) },
  ),
);
body.updateMatrixWorld(true);
const posed = H.bones.map((b, i) => b.matrixWorld.clone().multiply(rest[i].clone().invert()).elements).flat();

// 지금까지 서 있던 석상: 구운 빛을 옮겨 오는 데 쓴다
const T = unplane(raw(path.join(out, 'throne_old.bin'))),
  n = new DataView(T).getUint32(12, true),
  J = JSON.parse(new TextDecoder().decode(new Uint8Array(T, 20, n))),
  read = (i) => {
    const a = J.accessors[i],
      v = J.bufferViews[a.bufferView],
      size = { SCALAR: 1, VEC2: 2, VEC3: 3 }[a.type],
      Type = { 5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array }[
        a.componentType
      ],
      step = v.byteStride || size * Type.BYTES_PER_ELEMENT,
      o = 28 + n + (v.byteOffset || 0) + (a.byteOffset || 0),
      full = { 5120: 127, 5121: 255, 5122: 32767, 5123: 65535 }[a.componentType],
      r = new Float32Array(a.count * size);
    for (let k = 0; k < a.count; k++)
      r.set(new Type(T.slice(o + k * step, o + k * step + size * Type.BYTES_PER_ELEMENT)), k * size);
    if (a.normalized) for (let k = 0; k < r.length; k++) r[k] /= full;
    return r;
  };
const tp = [],
  tu = [],
  ti = [],
  M = new THREE.Matrix4(),
  V = new THREE.Vector3();
const walk = (i, P) => {
  const o = J.nodes[i],
    m = new THREE.Matrix4();
  if (o.matrix) m.fromArray(o.matrix);
  else
    m.compose(
      V.clone().fromArray(o.translation ?? [0, 0, 0]),
      new THREE.Quaternion().fromArray(o.rotation ?? [0, 0, 0, 1]),
      new THREE.Vector3().fromArray(o.scale ?? [1, 1, 1]),
    );
  m.premultiply(P);
  if (o.mesh !== undefined)
    for (const q of J.meshes[o.mesh].primitives) {
      const base = tp.length / 3,
        p = read(q.attributes.POSITION),
        uv = read(q.attributes.TEXCOORD_0),
        X = J.materials?.[q.material]?.pbrMetallicRoughness?.baseColorTexture?.extensions?.KHR_texture_transform;
      for (let k = 0; k < p.length; k += 3)
        tp.push(
          ...V.set(p[k], p[k + 1], p[k + 2])
            .applyMatrix4(m)
            .toArray(),
        );
      for (let k = 0; k < uv.length; k += 2)
        tu.push(uv[k] * (X?.scale?.[0] ?? 1) + (X?.offset?.[0] ?? 0), uv[k + 1] * (X?.scale?.[1] ?? 1) + (X?.offset?.[1] ?? 0));
      for (const v of read(q.indices)) ti.push(base + v);
    }
  for (const c of o.children ?? []) walk(c, m);
};
for (const i of J.scenes[J.scene ?? 0].nodes) walk(i, M);
// 옛 석상을 뺀 왕좌 칸
{
  const SIZE = { 5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4 },
    COMP = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 },
    P = J.meshes.flatMap((m) => m.primitives);
  if (P.length !== 1) throw new Error('왕좌 칸이 한 덩어리가 아닙니다');
  const statue = (t) => {
      const c = [0, 1, 2].map((k) => (tp[ti[t] * 3 + k] + tp[ti[t + 1] * 3 + k] + tp[ti[t + 2] * 3 + k]) / 3);
      return Math.abs(Math.abs(c[0]) - 4.15) < 1.45 && c[1] > 1.21 && Math.abs(c[2] + 7.75) < 1.35;
    },
    to = new Map(),
    ix = [];
  for (let t = 0; t < ti.length; t += 3)
    if (!statue(t)) for (let k = 0; k < 3; k++) ix.push(to.get(ti[t + k]) ?? (to.set(ti[t + k], to.size), to.size - 1));
  const views = [],
    parts = [];
  let size = 0;
  const put = (bytes, view) => {
    views.push({ buffer: 0, byteOffset: size, byteLength: bytes.length, ...view });
    const pad = Buffer.alloc(Math.ceil(bytes.length / 4) * 4);
    pad.set(bytes);
    parts.push(pad);
    size += pad.length;
    return views.length - 1;
  };
  for (const i of Object.values(P[0].attributes)) {
    const a = J.accessors[i],
      v = J.bufferViews[a.bufferView],
      w = COMP[a.type] * SIZE[a.componentType],
      step = v.byteStride || w,
      slot = Math.ceil(w / 4) * 4,
      b = new Uint8Array(T, 28 + n + (v.byteOffset || 0) + (a.byteOffset || 0)),
      q = Buffer.alloc(slot * to.size);
    for (const [from, k] of to) q.set(b.subarray(from * step, from * step + w), k * slot);
    Object.assign(a, { bufferView: put(q, { byteStride: slot, target: 34962 }), byteOffset: 0, count: to.size });
  }
  const a = J.accessors[P[0].indices],
    I = to.size > 65535 ? Uint32Array : Uint16Array;
  Object.assign(a, {
    bufferView: put(Buffer.from(new I(ix).buffer), { target: 34963 }),
    byteOffset: 0,
    count: ix.length,
    componentType: I === Uint32Array ? 5125 : 5123,
  });
  J.bufferViews = views;
  J.buffers = [{ byteLength: size }];
  let json = Buffer.from(JSON.stringify(J));
  json = Buffer.concat([json, Buffer.alloc(-json.length & 3, 32)]);
  const bin = Buffer.concat(parts);
  // 바이트 자리끼리 모은다(pack.mjs의 unplane이 되돌린다)
  for (const v of views) {
    const acc = J.accessors.find((x) => views[x.bufferView] === v),
      s = v.byteStride || COMP[acc.type] * SIZE[acc.componentType],
      m = Math.floor(v.byteLength / s),
      q = Buffer.from(bin.subarray(v.byteOffset, v.byteOffset + m * s));
    for (let k = 0; k < s; k++) for (let x = 0; x < m; x++) bin[v.byteOffset + k * m + x] = q[x * s + k];
  }
  const head = Buffer.alloc(20),
    mid = Buffer.alloc(8);
  [0x46546c67, 2, 28 + json.length + bin.length, json.length, 0x4e4f534a].forEach((x, i) => head.writeUInt32LE(x, i * 4));
  [bin.length, 0x4e4942].forEach((x, i) => mid.writeUInt32LE(x, i * 4));
  const z = gzipSync(Buffer.concat([head, json, mid, bin]), { level: 9 });
  writeFileSync(path.join(out, 'throne.bin'), z);
  console.log('왕좌 칸 면', ti.length / 3, '→', ix.length / 3, '크기', z.length);
}
const arrays = { pos, skin, weight, index, label, posed, tp, tu, ti };
for (const k in arrays) writeFileSync(path.join(out, k + '.f32'), Buffer.from(new Float32Array(arrays[k]).buffer));
writeFileSync(path.join(out, 'info.json'), JSON.stringify({ names, bones: H.bones.map((b) => b.name), order: H.order }));
console.log('인물 점', pos.length / 3, '면', index.length / 3, '· 왕좌 칸 점', tp.length / 3, '면', ti.length / 3);
