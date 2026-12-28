// 웹 전용으로 압축한 캐릭터를 받는 대로 푼다. 적는 쪽은 tools/web/split_hero.mjs
// assets/hero.bin에 화면을 여는 데 필요한 것이, hero_more.bin에 자잘한 천 모양이 들었다(휴대폰은 hero_s.bin, hero_s_more.bin)
import * as THREE from 'three';
import { Reader, unwalk, parents, restore, guessNormals, guessTangents } from './codec.js';

function octa(x, y, m, out, o) {
  x /= m;
  y /= m;
  const z = 1 - Math.abs(x) - Math.abs(y);
  if (z < 0) {
    const t = (1 - Math.abs(y)) * (x < 0 ? -1 : 1);
    y = (1 - Math.abs(x)) * (y < 0 ? -1 : 1);
    x = t;
  }
  const l = 127 / Math.hypot(x, y, z);
  out[o] = Math.round(x * l);
  out[o + 1] = Math.round(y * l);
  out[o + 2] = Math.round(z * l);
}
const breathe = () => new Promise((r) => setTimeout(r)); // 푸는 동안 화면과 진행 막대가 멈추지 않게 한 번씩 쉰다
/** 지금까지 나온 가장 큰 번호에서 얼마나 뒤인지로 적힌 번호들 */
function highWater(a) {
  let top = 0;
  for (let i = 0; i < a.length; i++) {
    const v = top - a[i];
    a[i] = v;
    if (v === top) top++;
  }
  return a;
}

/** 천 모양 하나를 읽어 제자리에 적는다 */
async function shape(R, cloth, k, planes) {
  const { count, parents: P, m } = cloth,
    a = await R.next([count * 3, planes]);
  for (let c = 0; c < 3; c++) restore(a, c * count, count, P);
  m.set(a, k * 3 * count);
}
/** 앞 두 장면으로 어림한 값과의 차이로 적힌 움직임. slots: 적힌 줄마다 들어갈 자리, k: 한 장면의 값 개수 */
function track(a, F, slots, k, step, o = new Float32Array(F * k)) {
  slots.forEach((c, i) => {
    let x = a[i * F],
      y = x + a[i * F + 1];
    o[c] = x * step;
    o[k + c] = y * step;
    for (let f = 2; f < F; f++) {
      const z = a[i * F + f] + 2 * y - x;
      x = y;
      y = z;
      o[f * k + c] = z * step;
    }
  });
  return o;
}
const upTo = (n) => Array.from({ length: n }, (_, i) => i);

/** F: 받는 중인 파일(assets.js의 flow) */
export async function unpackHero(F) {
  const R = new Reader(F),
    H = await R.head(),
    meshes = [],
    labels = [];
  for (const e of H.meshes) {
    const n = e.count,
      s = e.s,
      g = new THREE.BufferGeometry(),
      attr = (name, array, size, norm) => g.setAttribute(name, new THREE.BufferAttribute(array, size, norm));
    const pieces = e.parts.flatMap(([, , q]) => q.map(([, c]) => c)),
      sym = await R.next(s.f, false),
      index = unwalk(sym, await R.next(s.r, false), pieces, n),
      P = parents(index, n);
    const p = await R.next(s.p);
    for (let k = 0; k < 3; k++) restore(p, k * n, n, P);
    const nn = await R.next(s.n),
      gn = guessNormals(p, index, n);
    for (let i = 0; i < 2 * n; i++) nn[i] += gn[i];
    const uv = await R.next(s.u);
    for (let k = 0; k < 2; k++) restore(uv, k * n, n, P);
    const tt = await R.next(s.t),
      gt = guessTangents(p, uv, nn, index, n);
    for (let i = 0; i < 2 * n; i++) tt[i] += gt[i];
    restore(tt, 2 * n, n, P);
    const pos = new Float32Array(n * 3),
      nor = new Int8Array(n * 4),
      tan = new Int8Array(n * 4),
      uvs = new Uint16Array(n * 2);
    for (let i = 0; i < n; i++) {
      for (let k = 0; k < 3; k++) pos[i * 3 + k] = e.min[k] + p[k * n + i] * e.step;
      octa(nn[i], nn[n + i], 127, nor, i * 4);
      octa(tt[i], tt[n + i], 63, tan, i * 4);
      tan[i * 4 + 3] = tt[2 * n + i] ? 127 : -127;
      uvs[i * 2] = Math.round((uv[i] * 65535) / 16383);
      uvs[i * 2 + 1] = Math.round((uv[n + i] * 65535) / 16383);
    }
    attr('position', pos, 3);
    g.setAttribute('normal', new THREE.InterleavedBufferAttribute(new THREE.InterleavedBuffer(nor, 4), 3, 0, true));
    attr('tangent', tan, 4, true);
    attr('uv', uvs, 2, true);
    for (const [name, key] of [
      ['skinIndex', 'j'],
      ['skinWeight', 'w'],
    ]) {
      const a = await R.next(s[key], false),
        o = new Uint8Array(n * 4);
      for (let k = 0; k < 4; k++) for (let i = 0; i < n; i++) o[i * 4 + k] = a[k * n + i];
      attr(name, o, 4, key === 'w');
    }
    let cloth = null;
    if (e.targets) {
      const dp = await R.next(s.dp),
        dn = await R.next(s.dn);
      g.morphTargetsRelative = true;
      for (const [name, a, scale] of [
        ['position', dp, e.step],
        ['normal', dn, 1 / 127],
      ])
        g.morphAttributes[name] = Array.from({ length: e.targets }, (_, m) => {
          const o = new Float32Array(n * 3);
          for (let k = 0; k < 3; k++) for (let i = 0, f = (m * 3 + k) * n; i < n; i++) o[i * 3 + k] = a[f + i] * scale;
          return new THREE.BufferAttribute(o, 3);
        });
    } else if (e.modes) {
      const weld = highWater(await R.next(s.weld, false)),
        wi = index.map((v) => weld[v]);
      cloth = {
        ...{ weld, index: wi, count: e.weld, modes: e.modes, scale: e.scale },
        ...{ m: new Int16Array(e.modes * 3 * e.weld), parents: parents(wi, e.weld), planes: s.m },
        have: e.first, // 지금 들어 있는 모양의 수. 나머지는 unpackMore가 채운다
      };
      for (let k = 0; k < e.first; k++) await shape(R, cloth, k, s.m[k]);
    }
    // 부품 번호를 점마다 적고, 부품마다 삼각형을 센다
    const id = new Uint8Array(n);
    let from = 0;
    for (const [, , pieces] of e.parts)
      for (const [label, count] of pieces) {
        let k = labels.findIndex((l) => l.name === label);
        if (k < 0) k = labels.push({ name: label, triangles: 0 }) - 1;
        labels[k].triangles += count / 3;
        for (const end = from + count; from < end; from++) id[index[from]] = k;
      }
    attr('aPart', id, 1);
    from = 0;
    const parts = e.parts.map(([mat, count]) => {
      const q = e.parts.length > 1 ? g.clone() : g; // 점은 함께 쓰고 면만 나눈다
      if (q !== g) for (const k in g.attributes) q.setAttribute(k, g.attributes[k]);
      q.setIndex(new THREE.BufferAttribute(index.slice(from, (from += count)), 1));
      return { mat, geometry: q };
    });
    meshes.push({ name: e.name, parts, cloth, targets: e.targets || e.modes || 0 });
    await breathe();
  }
  // 동작
  const nb = H.bones.length,
    [sq, st, sw] = H.steps,
    clips = {},
    early = [],
    late = [];
  let nw = 0;
  for (const n of H.order) {
    const { targets, cloth } = meshes.find((m) => m.name === n);
    for (let i = 0; i < targets; i++) (i < (cloth?.have ?? targets) ? early : late).push(nw + i);
    nw += targets;
  }
  for (const n in H.clips) {
    const { q, t, w, later, ...meta } = H.clips[n],
      F = meta.frames;
    clips[n] = {
      ...meta,
      q: track(await R.next(q), F, upTo(nb * 4), nb * 4, sq),
      t: track(await R.next(t), F, upTo(3), 3, st),
      w: track(await R.next(w), F, early, nw, sw),
      later,
    };
  }
  // 뼈대
  const bones = H.bones.map((b) => {
    const o = new THREE.Bone();
    o.name = b.name;
    o.position.fromArray(b.t);
    o.quaternion.fromArray(b.q);
    return o;
  });
  H.bones.forEach((b, i) => b.parent >= 0 && bones[b.parent].add(bones[i]));
  return { meshes, clips, bones, order: H.order, nw, parts: labels, late, step: sw };
}
/** 뒤 파일의 자잘한 천 모양과 그 세기를 채운다. done(이름, 번호)는 모양 하나를 채울 때마다 부른다 */
export async function unpackMore(H, F, done = () => {}) {
  const R = new Reader(F);
  for (const { name, cloth } of H.meshes)
    for (; cloth && cloth.have < cloth.modes; cloth.have++) {
      await shape(R, cloth, cloth.have, cloth.planes[cloth.have]);
      done(name, cloth.have);
      if (cloth.have % 4 === 3) await breathe();
    }
  for (const n in H.clips) {
    const c = H.clips[n];
    track(await R.next(c.later), c.frames, H.late, H.nw, H.step, c.w);
    await breathe();
  }
}
/** 이미 다 받아 푼 파일(도구에서 쓴다) */
export const whole = (buf) => ({ buf: new Uint8Array(buf), upTo: async () => {} });
