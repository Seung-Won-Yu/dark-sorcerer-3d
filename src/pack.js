// 웹 전용으로 압축한 캐릭터(assets/hero.bin, 휴대폰은 hero_s.bin)를 푼다. 적는 쪽은 tools/web/pack_hero.py
import * as THREE from 'three';

export const gunzip = (stream) => new Response(stream.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();

/** 바이트 자리끼리 모아 둔 정수들을 순서대로 읽는다 */
class Reader {
  constructor(buf) {
    const n = new DataView(buf).getUint32(0, true);
    this.head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n)));
    this.bytes = new Uint8Array(buf);
    this.at = 4 + n;
  }
  next([n, planes], signed = true) {
    const out = new Int32Array(n),
      b = this.bytes;
    let o = this.at;
    this.at += n * planes;
    if (planes === 1) for (let i = 0; i < n; i++) out[i] = b[o + i];
    else if (planes === 2) for (let i = 0; i < n; i++) out[i] = b[o + i] | (b[o + n + i] << 8);
    else for (let i = 0; i < n; i++) out[i] = b[o + i] | (b[o + n + i] << 8) | (b[o + 2 * n + i] << 16);
    if (signed) for (let i = 0; i < n; i++) out[i] = (out[i] >>> 1) ^ -(out[i] & 1);
    return out;
  }
}

/** 점마다 자기보다 먼저 나온 이웃 가운데 번호가 큰 것 넷. 적을 때와 같은 규칙이어야 한다 */
function parents(index, n) {
  const P = new Int32Array(n * 4).fill(-1),
    put = (v, p) => {
      if (p >= v) return;
      const o = v * 4;
      for (let k = 0; k < 4; k++) {
        const q = P[o + k];
        if (q === p) return;
        if (q < p) {
          for (let j = 3; j > k; j--) P[o + j] = P[o + j - 1];
          P[o + k] = p;
          return;
        }
      }
    };
  for (let i = 0; i < index.length; i += 3) {
    const a = index[i],
      b = index[i + 1],
      c = index[i + 2];
    put(a, b);
    put(a, c);
    put(b, a);
    put(b, c);
    put(c, a);
    put(c, b);
  }
  for (let v = 1; v < n; v++) if (P[v * 4] < 0) P[v * 4] = v - 1; // 이웃이 없으면 바로 앞 점
  return P;
}
/** 이웃 평균과의 차이로 적힌 값 n개를 제자리에서 되돌린다 */
function restore(a, from, n, P) {
  for (let v = 0, o = 0; v < n; v++, o += 4) {
    const p = P[o];
    if (p < 0) continue;
    let s = a[from + p],
      c = 1;
    for (let k = 1; k < 4 && P[o + k] >= 0; k++, c++) s += a[from + P[o + k]];
    a[from + v] += Math.floor((s + (c >> 1)) / c);
  }
}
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
const breathe = () => new Promise((r) => setTimeout(r)); // 푸는 동안 진행 막대가 멈추지 않게 한 번씩 쉰다

export async function unpackHero(buf) {
  const R = new Reader(buf),
    H = R.head,
    meshes = [],
    labels = [];
  for (const e of H.meshes) {
    const n = e.count,
      s = e.s,
      g = new THREE.BufferGeometry(),
      col = (a, k) => a.subarray(k * n, k * n + n),
      attr = (name, array, size, norm) => g.setAttribute(name, new THREE.BufferAttribute(array, size, norm));
    const index = new Uint32Array(highWater(R.next(s.i, false))),
      P = parents(index, n);
    const p = R.next(s.p),
      nn = R.next(s.n),
      tt = R.next(s.t),
      uv = R.next(s.u);
    for (const [a, k] of [
      [p, 3],
      [nn, 2],
      [tt, 3],
      [uv, 2],
    ])
      for (let i = 0; i < k; i++) restore(a, i * n, n, P);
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
      const a = R.next(s[key], false),
        o = new Uint8Array(n * 4);
      for (let k = 0; k < 4; k++) for (let i = 0; i < n; i++) o[i * 4 + k] = a[k * n + i];
      attr(name, o, 4, key === 'w');
    }
    let cloth = null;
    if (e.targets) {
      const dp = R.next(s.dp),
        dn = R.next(s.dn);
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
      const weld = highWater(R.next(s.weld, false)),
        wi = new Uint32Array(index.length);
      for (let i = 0; i < wi.length; i++) wi[i] = weld[index[i]];
      const m = R.next(s.m),
        W = parents(wi, e.weld);
      for (let k = 0; k < e.modes * 3; k++) restore(m, k * e.weld, e.weld, W);
      cloth = { weld, index: wi, count: e.weld, modes: e.modes, scale: e.scale, m };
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
    clips = {};
  const track = (d, F, k, step) => {
    const a = R.next(d),
      o = new Float32Array(F * k);
    for (let c = 0; c < k; c++) {
      let x = a[c * F],
        y = x + a[c * F + 1];
      o[c] = x * step;
      o[k + c] = y * step;
      for (let f = 2; f < F; f++) {
        const z = a[c * F + f] + 2 * y - x;
        x = y;
        y = z;
        o[f * k + c] = z * step;
      }
    }
    return o;
  };
  const nw = H.order.reduce((a, k) => a + meshes.find((m) => m.name === k).targets, 0);
  for (const n in H.clips) {
    const { q, t, w, ...meta } = H.clips[n];
    clips[n] = {
      ...meta,
      q: track(q, meta.frames, nb * 4, sq),
      t: track(t, meta.frames, 3, st),
      w: track(w, meta.frames, nw, sw),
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
  return { meshes, clips, bones, order: H.order, nw, parts: labels };
}
