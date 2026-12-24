// 동작 섞기와 이음새. 동작이 바뀌는 순간의 자세 차이와 빠르기 차이를 재어 두었다가 스르르 없앤다
import * as THREE from 'three';

const FPS = 30;
const makePose = (nb, nw) => ({ q: new Float32Array(nb * 4), t: new Float32Array(3), w: new Float32Array(nw) });

export class Motion {
  constructor({ clips, bones, nw }) {
    Object.assign(this, { clips, bones, nw, nb: bones.length });
    const pose = () => makePose(this.nb, nw);
    this.out = pose();
    this.tmp = [pose(), pose(), pose(), pose()];
    this.layer = pose();
    const size = this.nb * 3 + 3 + nw;
    // 남은 차이의 값·빠르기·가속도. clock은 이음새가 시작된 뒤 지난 시간, span은 다 사라지는 시간
    this.x = new Float32Array(size);
    this.v = new Float32Array(size);
    this.a = new Float32Array(size);
    this.off = new Float32Array(size);
    this.clock = this.time = 1;
    this.key = null;
    this.last = null;
  }
  dur(n) {
    const c = this.clips[n];
    return (c.loop ? c.frames : c.frames - 1) / FPS;
  }
  /** 목록 W { 이름: [비중, 시각] }을 섞어 p에 적는다 */
  eval(W, p) {
    const { q, t, w } = p;
    q.fill(0);
    t.fill(0);
    w.fill(0);
    let total = 0;
    for (const n in W) {
      const k = W[n][0];
      if (k < 1e-4) continue;
      total += k;
      const c = this.clips[n],
        F = c.frames;
      let x = W[n][1] * FPS;
      if (c.loop) x = ((x % F) + F) % F;
      else x = Math.min(Math.max(x, 0), F - 1.0001);
      const a = Math.floor(x),
        b = c.loop ? (a + 1) % F : Math.min(a + 1, F - 1),
        f = x - a,
        ka = k * (1 - f),
        kb = k * f;
      for (let i = 0, oa = a * this.nb * 4, ob = b * this.nb * 4; i < q.length; i += 4, oa += 4, ob += 4) {
        const Q = c.q,
          s = Q[oa] * Q[ob] + Q[oa + 1] * Q[ob + 1] + Q[oa + 2] * Q[ob + 2] + Q[oa + 3] * Q[ob + 3] < 0 ? -kb : kb;
        const x_ = Q[oa] * ka + Q[ob] * s,
          y_ = Q[oa + 1] * ka + Q[ob + 1] * s,
          z_ = Q[oa + 2] * ka + Q[ob + 2] * s,
          w_ = Q[oa + 3] * ka + Q[ob + 3] * s,
          g = q[i] * x_ + q[i + 1] * y_ + q[i + 2] * z_ + q[i + 3] * w_ < 0 ? -1 : 1;
        q[i] += x_ * g;
        q[i + 1] += y_ * g;
        q[i + 2] += z_ * g;
        q[i + 3] += w_ * g;
      }
      for (let i = 0; i < 3; i++) t[i] += c.t[a * 3 + i] * ka + c.t[b * 3 + i] * kb;
      for (let i = 0, oa = a * w.length, ob = b * w.length; i < w.length; i++) w[i] += c.w[oa + i] * ka + c.w[ob + i] * kb;
    }
    for (let i = 0; i < 3; i++) t[i] /= total;
    for (let i = 0; i < w.length; i++) w[i] /= total;
    for (let i = 0; i < q.length; i += 4) {
      const l = 1 / Math.hypot(q[i], q[i + 1], q[i + 2], q[i + 3]);
      for (let k = 0; k < 4; k++) q[i + k] *= l;
    }
    return p;
  }
  /** 바탕 W 위에 다른 동작을 정한 뼈에만 덮는다(떠 있거나 앉은 채로 주문을 쓸 때). turn은 [뼈, 회전]: 그 뼈가 서 있을 때와 같은 쪽을 보게 돌린다 */
  compose(spec, p) {
    this.eval(spec.W, p);
    if (spec.over) {
      const o = this.eval(spec.over, this.layer);
      for (const b of spec.bones) p.q.set(o.q.subarray(b * 4, b * 4 + 4), b * 4);
      for (const i of spec.shapes) p.w[i] = o.w[i];
      if (spec.turn) {
        const [b, r] = spec.turn;
        Q.fromArray(p.q, b * 4)
          .premultiply(r)
          .toArray(p.q, b * 4);
      }
    }
    return p;
  }
  /** 지난 프레임보다 dt만큼 앞뒤로 옮긴 같은 동작 목록 */
  static shift(spec, dt) {
    const mv = (W) => W && Object.fromEntries(Object.entries(W).map(([n, [k, t, r = 1]]) => [n, [k, t + dt * r, r]]));
    return { ...spec, W: mv(spec.W), over: mv(spec.over) };
  }
  /** key가 바뀌면 이음새를 만든다. time초에 걸쳐 새 동작에 붙는다 */
  step(spec, key, dt, time) {
    if (this.key !== null && key !== this.key && this.last && dt > 0) {
      const h = Math.max(dt, 1 / 120),
        [s0, s1, d0, d1] = this.tmp;
      this.compose(Motion.shift(this.last, dt), s0);
      this.compose(Motion.shift(this.last, dt - h), s1);
      this.compose(spec, d0);
      this.compose(Motion.shift(spec, -h), d1);
      this.clock += dt;
      this.join(s0, s1, d0, d1, h);
      this.clock = 0;
      this.time = time;
    } else this.clock += dt;
    this.key = key;
    this.last = spec;
    this.compose(spec, this.out);
    this.settle();
    return this.out;
  }
  join(s0, s1, d0, d1, h) {
    const { x, v, a, nb } = this,
      p = [0, 0, 0],
      q = [0, 0, 0],
      left = [0, 0, 0];
    // 앞선 이음새가 아직 남아 있으면 그 값·빠르기·가속도를 이어받는다
    for (let i = 0; i < x.length; i++) {
      this.curve(i, left);
      [x[i], v[i], a[i]] = left;
    }
    for (let i = 0; i < nb; i++) {
      between(s0.q, d0.q, i * 4, p);
      between(s1.q, d1.q, i * 4, q);
      for (let k = 0; k < 3; k++) v[i * 3 + k] = clamp(v[i * 3 + k] + (p[k] - q[k]) / h, -9, 9);
      turn(s0.q, i * 4, x[i * 3], x[i * 3 + 1], x[i * 3 + 2]);
      between(s0.q, d0.q, i * 4, p);
      for (let k = 0; k < 3; k++) x[i * 3 + k] = p[k];
    }
    let o = nb * 3;
    for (const [n, lim] of [
      ['t', 2],
      ['w', 40],
    ])
      for (let i = 0; i < s0[n].length; i++, o++) {
        const e = s0[n][i] - d0[n][i];
        x[o] += e;
        v[o] = clamp(v[o] + (e - (s1[n][i] - d1[n][i])) / h, -lim, lim);
      }
  }
  /** 값·빠르기·가속도가 모두 이어진 채 출발해 time초 뒤 셋 다 0이 되는 5차 곡선 */
  curve(i, out) {
    const T = this.time,
      t = this.clock;
    if (t >= T) return (out[0] = out[1] = out[2] = 0);
    const x = this.x[i],
      v = this.v[i] * T,
      a = this.a[i] * T * T,
      s = t / T,
      c3 = -10 * x - 6 * v - 1.5 * a,
      c4 = 15 * x + 8 * v + 1.5 * a,
      c5 = -6 * x - 3 * v - 0.5 * a;
    out[0] = x + s * (v + s * (0.5 * a + s * (c3 + s * (c4 + s * c5))));
    out[1] = (v + s * (a + s * (3 * c3 + s * (4 * c4 + s * 5 * c5)))) / T;
    out[2] = (a + s * (6 * c3 + s * (12 * c4 + s * 20 * c5))) / (T * T);
  }
  /** 남은 차이를 자세에 더한다 */
  settle() {
    if (this.clock >= this.time) return;
    const { off, out, nb } = this,
      c = [0, 0, 0];
    for (let i = 0; i < off.length; i++) {
      this.curve(i, c);
      off[i] = c[0];
    }
    for (let i = 0; i < nb; i++) turn(out.q, i * 4, off[i * 3], off[i * 3 + 1], off[i * 3 + 2]);
    let o = nb * 3;
    for (let i = 0; i < 3; i++) out.t[i] += off[o++];
    for (let i = 0; i < out.w.length; i++) out.w[i] += off[o++];
  }
  cut() {
    this.clock = this.time;
  }
  /** 계산한 자세를 뼈에 옮긴다 */
  write(p = this.out) {
    for (let i = 0; i < this.nb; i++) this.bones[i].quaternion.fromArray(p.q, i * 4);
    this.bones[0].position.fromArray(p.t);
  }
  /** 동작에서 몸이 실제로 움직이기 시작하고 끝나는 때 */
  span(n) {
    const c = this.clips[n],
      A = new THREE.Quaternion(),
      B = new THREE.Quaternion();
    let a = 1e9,
      b = 0;
    for (let i = 0; i < this.nb; i++) {
      A.fromArray(c.q, i * 4);
      for (let f = 0; f < c.frames; f++)
        if (A.angleTo(B.fromArray(c.q, (f * this.nb + i) * 4)) > 0.07) {
          a = Math.min(a, f / FPS);
          b = Math.max(b, f / FPS);
        }
    }
    return [Math.max(a - 0.07, 0), Math.min(b + 0.1, this.dur(n))];
  }
}
const clamp = (x, a, b) => Math.min(Math.max(x, a), b),
  Q = new THREE.Quaternion();
/** d에서 s로 가는 회전을 회전축×각도로 */
function between(s, d, i, out) {
  const [ax, ay, az, aw] = [s[i], s[i + 1], s[i + 2], s[i + 3]],
    [bx, by, bz, bw] = [-d[i], -d[i + 1], -d[i + 2], d[i + 3]];
  let x = aw * bx + ax * bw + ay * bz - az * by,
    y = aw * by - ax * bz + ay * bw + az * bx,
    z = aw * bz + ax * by - ay * bx + az * bw,
    w = aw * bw - ax * bx - ay * by - az * bz;
  if (w < 0) [x, y, z, w] = [-x, -y, -z, -w];
  const l = Math.hypot(x, y, z),
    k = l < 1e-7 ? 2 : (2 * Math.atan2(l, w)) / l;
  out[0] = x * k;
  out[1] = y * k;
  out[2] = z * k;
}
function turn(q, i, x, y, z) {
  const a = Math.hypot(x, y, z);
  if (a < 1e-7) return;
  const s = Math.sin(a / 2) / a,
    rw = Math.cos(a / 2),
    rx = x * s,
    ry = y * s,
    rz = z * s,
    [bx, by, bz, bw] = [q[i], q[i + 1], q[i + 2], q[i + 3]];
  q[i] = rw * bx + rx * bw + ry * bz - rz * by;
  q[i + 1] = rw * by - rx * bz + ry * bw + rz * bx;
  q[i + 2] = rw * bz + rx * by - ry * bx + rz * bw;
  q[i + 3] = rw * bw - rx * bx - ry * by - rz * bz;
}
