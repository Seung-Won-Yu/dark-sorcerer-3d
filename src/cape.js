// 살아 있는 망토: 동작마다 미리 계산해 둔 천 모양 위에, 지금 이 순간의 움직임을 얹는다.
// 망토를 성긴 그물로 나눠 매듭마다 관성·공기 저항·돌풍을 셈하고, 셰이더가 그 어긋남을 매끄럽게 이어 읽는다.
// 곧게 걷고 뛰는 동안의 나부낌은 이미 천 모양에 들어 있으므로, 여기서는 그보다 더하거나 덜한 만큼만 다룬다
import * as THREE from 'three';
import { windU } from './life.js';

const COLS = 9,
  ROWS = 14,
  N = COLS * ROWS,
  TOP = 1.5, // 이 높이부터 아래로 움직인다
  FIXED = 2, // 어깨에 붙어 움직이지 않는 줄 수
  MID = 0.02,
  WIDE = [0.32, 0.145]; // 펼친 천의 반폭: 맨 위의 값과 1 m 내려올 때 느는 양
const G = 9.8,
  FACE = 0.85, // 천 면이 바람을 받는 정도
  SKIN = 0.16, // 천을 스치는 바람에 끌리는 정도
  LAG = 2.2, // 몸을 따라오게 하는 정도(1/초)
  SIDE = 55, // 옆 매듭과 함께 움직이는 정도
  STEP = 1 / 90;
const { clamp, smoothstep, lerp } = THREE.MathUtils;

const table = () => {
  const t = new THREE.DataArrayTexture(new Uint16Array(N * 4 * 2), COLS, ROWS, 2);
  Object.assign(t, { format: THREE.RGBAFormat, type: THREE.HalfFloatType, internalFormat: 'RGBA16F' });
  t.minFilter = t.magFilter = THREE.LinearFilter;
  t.needsUpdate = true;
  return t;
};
/** 첫 장은 매듭이 어긋난 거리, 둘째 장은 천이 돌아간 정도 */
export const capeU = { uCape: { value: table() } };

/** 셰이더: 재질이 CAPE를 정해 두면 뼈를 따라간 다음에 불린다 */
export const CAPE_PARS = `
#ifdef CAPE
uniform highp sampler2DArray uCape; vec4 capeQ;
vec2 capeAt(){ float w = ${WIDE[0].toFixed(3)}+${WIDE[1].toFixed(3)}*(${TOP.toFixed(2)}-position.y);
  return clamp(vec2((position.x-${MID.toFixed(3)})/w*.5+.5, (${TOP.toFixed(2)}-position.y)/${TOP.toFixed(2)}), 0., 1.)*vec2(${COLS - 1}., ${ROWS - 1}.); }
vec3 cape(float layer){ vec2 p = capeAt(), i = floor(p), f = p-i, g = 1.-f, s = vec2(${COLS}., ${ROWS}.);
  vec2 a = g*g*g/6., b = 2./3.-.5*f*f*(2.-f), c = 2./3.-.5*g*g*(2.-g), d = f*f*f/6., k = a+b, l = c+d;
  vec2 lo = (clamp(i-1.+b/k, vec2(0.), s-1.)+.5)/s, hi = (clamp(i+1.+d/l, vec2(0.), s-1.)+.5)/s;
  return (texture(uCape, vec3(lo, layer)).xyz*k.x+texture(uCape, vec3(hi.x, lo.y, layer)).xyz*l.x)*k.y
    +(texture(uCape, vec3(lo.x, hi.y, layer)).xyz*k.x+texture(uCape, vec3(hi, layer)).xyz*l.x)*l.y; }
vec3 capeTurn(vec3 v){ return v+2.*cross(capeQ.xyz, cross(capeQ.xyz, v)+capeQ.w*v); }
#endif`;
export const CAPE_NORMAL = `
#ifdef CAPE
capeQ.xyz = cape(1.)*CAPE; capeQ.w = sqrt(max(1.-dot(capeQ.xyz, capeQ.xyz), 0.)); objectNormal = capeTurn(objectNormal);
#ifdef USE_TANGENT
objectTangent = capeTurn(objectTangent);
#endif
#endif`;
// 망토 안쪽의 옷자락(CAPE < 1)은 다리에 붙어 있어 조금만, 앞쪽은 뒤로 밀리지 않게 움직인다
export const CAPE_MOVE = `
#ifdef CAPE
{ vec3 d = cape(0.)*CAPE; if(CAPE < 1.){ d.z *= smoothstep(.28, .12, position.z); d *= min(1., .08/max(length(d), 1e-4)); }
  transformed += d; transformed.y = max(transformed.y, .012); }
#endif`;

/** 몸짓에 따라 바뀌는 매듭의 자리를 셈할 수 있게, 매듭 둘레 점들의 모양을 미리 평균해 둔다 */
function knots(geometry, cloth) {
  const { weld, count, modes } = cloth,
    { position: p, skinIndex: si, skinWeight: sw } = geometry.attributes,
    near = [], // [매듭, 합친 점, 비중]
    sum = new Float32Array(N),
    base = new Float32Array(N * 3),
    move = new Float32Array(modes * N * 3),
    skin = Array.from({ length: N }, () => new Map());
  // 겹친 점은 한 번만 세고, 촘촘한 어깨 쪽은 셋 가운데 하나만 본다
  const seen = new Uint8Array(count);
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i),
      y = p.getY(i);
    if (y > TOP + 0.08 || seen[weld[i]] || (y > 1.2 && weld[i] % 3)) continue;
    seen[weld[i]] = 1;
    const c = (((x - MID) / (WIDE[0] + WIDE[1] * (TOP - y))) * 0.5 + 0.5) * (COLS - 1),
      r = ((TOP - y) / TOP) * (ROWS - 1);
    for (let a = Math.max(0, Math.ceil(r - 1.4)); a <= Math.min(ROWS - 1, r + 1.4); a++)
      for (let b = Math.max(0, Math.ceil(c - 1.4)); b <= Math.min(COLS - 1, c + 1.4); b++) {
        const n = a * COLS + b,
          w = Math.exp(-2.2 * ((r - a) ** 2 + (c - b) ** 2));
        sum[n] += w;
        base[n * 3] += w * x;
        base[n * 3 + 1] += w * y;
        base[n * 3 + 2] += w * p.getZ(i);
        near.push([n, weld[i], w]);
        for (let k = 0; k < 4; k++) {
          const v = sw.getComponent(i, k);
          if (v > 0.02) skin[n].set(si.getComponent(i, k), (skin[n].get(si.getComponent(i, k)) ?? 0) + v * w);
        }
      }
  }
  for (let n = 0; n < N; n++) for (let q = 0; q < 3; q++) base[n * 3 + q] /= sum[n];
  /** k번째 천 모양이 매듭을 옮기는 만큼 */
  const learn = (k) => {
    move.fill(0, k * N * 3, (k + 1) * N * 3);
    for (const [n, i, w] of near)
      for (let q = 0; q < 3; q++) move[(k * N + n) * 3 + q] += (w * cloth.scale[k] * cloth.m[(k * 3 + q) * count + i]) / sum[n];
  };
  for (let k = 0; k < cloth.have; k++) learn(k);
  const bones = new Set();
  const hold = skin.map((s) => {
    const top = [...s].sort((a, b) => b[1] - a[1]).slice(0, 3),
      all = top.reduce((a, [, w]) => a + w, 0);
    return top.map(([b, w]) => (bones.add(b), [b, w / all]));
  });
  return { base, move, hold, learn, bones: [...bones] };
}

const cross = (o, a, b, c, d, e, f) => {
  o[0] = b * f - c * e;
  o[1] = c * d - a * f;
  o[2] = a * e - b * d;
};
const unit = (o) => {
  const l = Math.hypot(o[0], o[1], o[2]) || 1;
  o[0] /= l;
  o[1] /= l;
  o[2] /= l;
};

export class Cape {
  /** hero: 몸이 달린 물체, skeleton: 뼈대, weights: 망토 모양마다의 지금 세기 */
  constructor(hero, skeleton, geometry, cloth, weights) {
    Object.assign(this, knots(geometry, cloth), { hero, skeleton, weights });
    this.rest = new Float32Array(N * 3); // 동작이 정한 매듭의 자리(몸 기준)
    this.off = new Float32Array(N * 3); // 거기서 어긋난 거리(세상 기준)
    this.vel = new Float32Array(N * 3);
    this.out = new Float32Array(N * 3); // 천 면이 바깥을 보는 방향(세상 기준)
    this.len = new Float32Array(N); // 바로 위 매듭까지의 길이
    this.air = new Float32Array(N * 3);
    this.was = new THREE.Matrix4();
    this.mats = this.bones.map(() => new THREE.Matrix4());
    this.v = new THREE.Vector3();
    this.t = 0;
    this.fresh = true;
  }
  /** 지금 자세에서 매듭이 있어야 할 자리 */
  place() {
    const { base, move, hold, rest, weights: w, bones, mats, skeleton, hero } = this,
      at = place_;
    at.set(base);
    for (let k = 0; k < w.length; k++) {
      const v = w[k];
      if (Math.abs(v) < 1e-4) continue;
      for (let i = 0, f = k * N * 3; i < N * 3; i++) at[i] += v * move[f + i];
    }
    inv.copy(hero.matrixWorld).invert();
    bones.forEach((b, i) => mats[i].multiplyMatrices(inv, skeleton.bones[b].matrixWorld).multiply(skeleton.boneInverses[b]));
    for (let n = 0; n < N; n++) {
      const o = n * 3,
        [x, y, z] = [at[o], at[o + 1], at[o + 2]];
      rest[o] = rest[o + 1] = rest[o + 2] = 0;
      for (const [b, v] of hold[n]) {
        const e = mats[bones.indexOf(b)].elements;
        rest[o] += v * (e[0] * x + e[4] * y + e[8] * z + e[12]);
        rest[o + 1] += v * (e[1] * x + e[5] * y + e[9] * z + e[13]);
        rest[o + 2] += v * (e[2] * x + e[6] * y + e[10] * z + e[14]);
      }
    }
  }
  /** 발을 구르거나 부딪힌 충격 */
  jolt(power) {
    for (let n = FIXED * COLS; n < N; n++) {
      const s = Math.floor(n / COLS) / (ROWS - 1);
      for (let q = 0; q < 3; q++) this.vel[n * 3 + q] += power * s * s * this.out[n * 3 + q];
    }
  }
  /** calm: 0이면 바람이 없다(움직임 줄이기), magic: 큰 마법의 기운, fade: 앉아 있으면 0 */
  step(dt, { calm = 1, magic = 0, fade = 1 } = {}) {
    if (dt <= 0) return;
    const { rest, off, vel, out, len, air, hero, was, v } = this,
      M = hero.matrixWorld.elements,
      O = was.elements;
    this.place();
    const jump = Math.hypot(M[12] - O[12], M[13] - O[13], M[14] - O[14]);
    if (this.fresh || jump > 0.4 + 14 * dt) {
      // 순간이동하거나 화면이 바뀌면 망토도 함께 옮긴다
      if (this.fresh) off.fill(0);
      was.copy(hero.matrixWorld);
      vel.fill(0);
      v.set(0, 0, 0);
      this.fresh = false;
    }
    this.t += dt;
    const t = this.t,
      k = 1 - Math.exp(-dt * 14);
    v.x += ((M[12] - O[12]) / dt - v.x) * k;
    v.y += ((M[13] - O[13]) / dt - v.y) * k;
    v.z += ((M[14] - O[14]) / dt - v.z) * k;
    // 천 모양에 이미 들어 있는 바람: 앞으로 곧게 나아가는 만큼
    const fw = Math.hypot(M[8], M[10]) || 1,
      ahead = (v.x * M[8] + v.z * M[10]) / fw,
      sx = (ahead * M[8]) / fw,
      sz = (ahead * M[10]) / fw,
      speed = Math.min(Math.abs(ahead), 8);
    // 매듭마다: 옛 자리와 새 자리, 바깥 방향, 지금 부는 바람
    for (let n = 0; n < N; n++) {
      const o = n * 3,
        [x, y, z] = [rest[o], rest[o + 1], rest[o + 2]];
      for (let q = 0; q < 3; q++) {
        from[o + q] = O[q] * x + O[4 + q] * y + O[8 + q] * z + O[12 + q];
        to[o + q] = M[q] * x + M[4 + q] * y + M[8 + q] * z + M[12 + q];
      }
    }
    for (let r = 0; r < ROWS; r++)
      for (let c = 0; c < COLS; c++) {
        const n = r * COLS + c,
          o = n * 3,
          a = (n - (c > 0)) * 3,
          b = (n + (c < COLS - 1)) * 3,
          d = (n - (r > 0 ? COLS : 0)) * 3,
          e = (n + (r < ROWS - 1 ? COLS : 0)) * 3;
        cross(
          tmp,
          to[b] - to[a],
          to[b + 1] - to[a + 1],
          to[b + 2] - to[a + 2],
          to[e] - to[d],
          to[e + 1] - to[d + 1],
          to[e + 2] - to[d + 2],
        );
        unit(tmp);
        out[o] = tmp[0];
        out[o + 1] = tmp[1];
        out[o + 2] = tmp[2];
        len[n] = r ? Math.hypot(to[o] - to[d], to[o + 1] - to[d + 1], to[o + 2] - to[d + 2]) : 0;
      }
    this.blow(calm, magic, speed);
    const steps = Math.min(8, Math.ceil(dt / STEP)),
      h = dt / steps,
      pull = ((G + 0.55 * speed * speed) * (ROWS - 1)) / TOP, // 아래에 매달린 천의 무게만큼 당긴다
      up = [G * M[4], G * (M[5] - 1), G * M[6]];
    // 어긋난 거리는 옛 자리를 기준으로 재고, 자리는 한 걸음마다 새 자리로 옮겨 간다
    for (let s = 0; s < steps; s++) {
      const u = 1 / steps;
      for (let i = 0; i < N * 3; i++) off[i] -= (to[i] - from[i]) * u; // 몸이 가 버린 만큼 뒤처진다
      for (let r = FIXED; r < ROWS; r++)
        for (let c = 0; c < COLS; c++) {
          const n = r * COLS + c,
            o = n * 3,
            above = pull * (ROWS - r),
            below = r < ROWS - 1 ? pull * (ROWS - r - 1) : 0,
            l = c ? o - 3 : o,
            m = c < COLS - 1 ? o + 3 : o;
          const wx = air[o] - vel[o],
            wy = air[o + 1] - vel[o + 1],
            wz = air[o + 2] - vel[o + 2],
            f = wx * out[o] + wy * out[o + 1] + wz * out[o + 2],
            f0 = -(sx * out[o] + sz * out[o + 2]),
            press = FACE * (f * Math.abs(f) - f0 * Math.abs(f0) - (f0 > 0.5 ? this.rough : 0)),
            rub = SKIN * Math.hypot(wx, wy, wz),
            rub0 = SKIN * speed;
          for (let q = 0; q < 3; q++) {
            const w = q === 0 ? wx : q === 1 ? wy : wz,
              w0 = q === 0 ? -sx : q === 1 ? 0 : -sz,
              e = off[o + q];
            acc[o + q] =
              above * (off[o - COLS * 3 + q] - e) +
              (below ? below * (off[o + COLS * 3 + q] - e) : 0) +
              SIDE * (off[l + q] + off[m + q] - 2 * e) +
              press * out[o + q] +
              rub * w -
              rub0 * w0 +
              up[q] -
              LAG * (vel[o + q] - (to[o + q] - from[o + q]) / dt);
          }
        }
      for (let n = FIXED * COLS; n < N; n++)
        for (let o = n * 3; o < n * 3 + 3; o++) {
          vel[o] += acc[o] * h;
          off[o] += vel[o] * h;
        }
      this.hold_(from, to, (s + 1) * u, h);
    }
    was.copy(hero.matrixWorld);
    this.write(fade);
  }
  /** 천은 늘어나지 않고, 몸과 바닥을 뚫지 않는다 */
  hold_(from, to, k, h) {
    const { off, vel, out, len } = this;
    off.fill(0, 0, FIXED * COLS * 3);
    for (let r = FIXED; r < ROWS; r++)
      for (let c = 0; c < COLS; c++) {
        const o = (r * COLS + c) * 3,
          p = o - COLS * 3,
          s = r / (ROWS - 1);
        const old = [off[o], off[o + 1], off[o + 2]];
        for (let q = 0; q < 3; q++) {
          at_[q] = lerp(from[o + q], to[o + q], k);
          tmp[q] = at_[q] + off[o + q] - lerp(from[p + q], to[p + q], k) - off[p + q];
        }
        const l = Math.hypot(tmp[0], tmp[1], tmp[2]),
          max = len[o / 3] * 1.01;
        if (l > max) for (let q = 0; q < 3; q++) off[o + q] -= tmp[q] * (1 - max / l);
        const into = off[o] * out[o] + off[o + 1] * out[o + 1] + off[o + 2] * out[o + 2] + 0.012 + 0.035 * s * s;
        if (into < 0) for (let q = 0; q < 3; q++) off[o + q] -= into * out[o + q];
        if (at_[1] + off[o + 1] < 0.015) off[o + 1] = Math.max(0.015 - at_[1], Math.min(off[o + 1], 0));
        // 막힌 만큼 빠르기도 줄인다. 다 돌려주면 끝이 채찍처럼 튄다
        for (let q = 0; q < 3; q++) vel[o + q] += clamp((off[o + q] - old[q]) / h, -9, 9) * 0.85;
      }
  }
  /** 매듭마다 부는 바람(세상 기준, m/s) */
  blow(calm, magic, speed) {
    const { air, out, t } = this,
      g = windU.uGust.value,
      hall = 0.42 + 0.3 * Math.sin(t * 0.6) * Math.sin(t * 0.23),
      turn = 0.9 * Math.sin(t * 0.17) + 0.5 * Math.sin(t * 0.41 + 1),
      hx = hall * Math.sin(turn),
      hz = hall * Math.cos(turn);
    const wild = 0.45 + 0.4 * speed + 3.2 * magic;
    this.rough = 0.26 * (0.4 * speed) ** 2; // 저항은 빠르기의 제곱이라, 고르게 흔들어도 평균은 바깥으로 치우친다
    for (let r = 0; r < ROWS; r++)
      for (let c = 0; c < COLS; c++) {
        const o = (r * COLS + c) * 3,
          s = r / (ROWS - 1);
        // 결을 따라 위에서 아래로 내려가는 잔물결. 빠를수록 세고 잦다
        const f =
            Math.sin(s * 6.5 - t * (2.3 + 1.5 * speed) + c * 0.9) * 0.6 +
            Math.sin(s * 11 - t * (3.7 + 2.6 * speed) - c * 1.7 + 2) * 0.4,
          flap = f * wild;
        let x = hx,
          y = 0,
          z = hz;
        const dx = to[o] - g.x,
          dz = to[o + 2] - g.y,
          d = Math.hypot(dx, dz) || 1,
          late = g.w - d / 9;
        if (g.w < 4) {
          // 충격이 난 자리에서 밀려온 바람. 지나간 뒤에도 잠시 일렁인다
          const p =
            g.z *
            Math.exp(-d * 0.07) *
            (3.1 * Math.exp(-((late * 5) ** 2)) + (late > 0 ? 1.3 * Math.exp(-late * 1.9) * (1 + f) : 0));
          x += (dx / d) * p;
          z += (dz / d) * p;
          y += 0.35 * p;
        }
        const lift = 2.6 * magic + clamp(-this.v.y * 0.8, 0, 2.5), // 치솟는 기운과 내려올 때 받는 바람
          q = flap + lift;
        air[o] = calm * (x + out[o] * q);
        air[o + 1] = calm * (y + out[o + 1] * q + 0.5 * lift);
        air[o + 2] = calm * (z + out[o + 2] * q);
      }
  }
  /** 셰이더가 읽을 그림에 적는다: 어긋난 거리와, 그 때문에 천이 돌아간 정도(몸 기준) */
  write(fade) {
    const { off, rest, hero } = this,
      M = hero.matrixWorld.elements,
      half = THREE.DataUtils.toHalfFloat,
      data = capeU.uCape.value.image.data;
    for (let n = 0; n < N; n++) {
      const [x, y, z] = [off[n * 3], off[n * 3 + 1], off[n * 3 + 2]];
      for (let q = 0; q < 3; q++) {
        const d = fade * (M[q * 4] * x + M[q * 4 + 1] * y + M[q * 4 + 2] * z);
        moved[n * 3 + q] = rest[n * 3 + q] + d;
        data[n * 4 + q] = half(d);
      }
    }
    for (let n = 0; n < N; n++) {
      const c = n % COLS,
        a = (n - (c > 0)) * 3,
        b = (n + (c < COLS - 1)) * 3,
        d = (n < COLS ? n : n - COLS) * 3,
        e = (n < N - COLS ? n + COLS : n) * 3,
        o = (N + n) * 4;
      if (n < FIXED * COLS) continue;
      frame(F0, rest, a, b, d, e);
      frame(F1, moved, a, b, d, e);
      // 두 틀 사이의 회전을 사원수로
      for (let i = 0; i < 3; i++)
        for (let j = 0; j < 3; j++) R[i * 3 + j] = F1[0][i] * F0[0][j] + F1[1][i] * F0[1][j] + F1[2][i] * F0[2][j];
      const w = 0.5 * Math.sqrt(Math.max(1 + R[0] + R[4] + R[8], 0.04));
      data[o] = half(clamp((R[7] - R[5]) / (4 * w), -0.8, 0.8));
      data[o + 1] = half(clamp((R[2] - R[6]) / (4 * w), -0.8, 0.8));
      data[o + 2] = half(clamp((R[3] - R[1]) / (4 * w), -0.8, 0.8));
    }
    capeU.uCape.value.needsUpdate = true;
  }
}
const place_ = new Float32Array(N * 3),
  from = new Float32Array(N * 3),
  to = new Float32Array(N * 3),
  acc = new Float32Array(N * 3),
  moved = new Float32Array(N * 3),
  inv = new THREE.Matrix4(),
  tmp = [0, 0, 0],
  at_ = [0, 0, 0],
  R = new Float32Array(9),
  F0 = [[], [], []],
  F1 = [[], [], []];
/** 매듭 둘레로 세운 직각 틀: 내려가는 방향, 면의 방향, 나머지 하나 */
function frame(f, p, a, b, d, e) {
  const [v, n, u] = f;
  for (let q = 0; q < 3; q++) v[q] = p[e + q] - p[d + q];
  unit(v);
  cross(n, p[b] - p[a], p[b + 1] - p[a + 1], p[b + 2] - p[a + 2], v[0], v[1], v[2]);
  unit(n);
  cross(u, v[0], v[1], v[2], n[0], n[1], n[2]);
}
