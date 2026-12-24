// 성 안에서 스스로 움직이는 것들: 기둥에 걸린 찢긴 천, 사슬에 매달린 향로, 까마귀
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { magicU, WITCH } from './magic.js';

const rnd = (a, b) => a + Math.random() * (b - a),
  { clamp, smoothstep, damp } = THREE.MathUtils;
/** 바람: 충격이 난 자리에서 퍼지는 돌풍 */
export const windU = { uTime: { value: 0 }, uGust: { value: new THREE.Vector4(0, 0, 0, 99) } };
export const gust = (at, power = 1) => windU.uGust.value.set(at.x, at.z, power, 0);

/** 성 모델에서 기둥에 걸린 천에 속한 점을 찾아 얼마나 흔들릴지 적는다 */
export function markFlags(g) {
  const p = g.attributes.position,
    f = new Float32Array(p.count);
  for (let i = 0; i < p.count; i++) {
    const x = Math.abs(p.getX(i)),
      y = p.getY(i),
      z = p.getZ(i);
    if (x > 3.795 && x < 3.975 && y > 1.88 && y < 6.005 && [0, -5].some((o) => Math.abs(z - o) < 0.605))
      f[i] = clamp((6 - y) / 4.1, 0, 1);
  }
  g.setAttribute('aFlag', new THREE.BufferAttribute(f, 1));
}
export const FLAG_PARS = 'attribute float aFlag; uniform float uTime; uniform vec4 uGust;';
/** 기둥 쪽으로는 파고들지 않게 늘 복도 쪽으로만 부푼다 */
export const FLAG_MOVE = `if(aFlag > 0.){ vec4 o = vec4(0., 0., 0., 1.);
#ifdef USE_INSTANCING
o = instanceMatrix*o;
#endif
float s = -sign(transformed.x), z0 = o.z+transformed.z, f = aFlag*aFlag, a = uTime*.9+z0*1.7+s, d = distance(vec2(transformed.x, z0), uGust.xy), g = uGust.z*exp(-pow((d-uGust.w*9.)*.32, 2.))*exp(-d*.07-uGust.w*.5);
transformed.x += s*f*(.10+.075*sin(a)+.035*sin(a*2.3-transformed.y*2.4)+.028*sin(uTime*3.1-transformed.y*4.2+z0*3.)+g*(.75+.25*sin(uTime*11.-transformed.y*5.))); transformed.z += f*(.055*sin(a*.7+2.)+.03*sin(uTime*2.1-transformed.y*3.)); transformed.y += f*f*g*.22; }`;

/** 사슬에 매달린 향로. 길이 8.4 m라 한 번 오가는 데 6초쯤 걸린다 */
export function makeCensers(count) {
  const L = 8.4,
    parts = [],
    keep = (g, glow) => {
      const q = g.index ? g.toNonIndexed() : g,
        n = q.attributes.position.count;
      for (const k of Object.keys(q.attributes)) if (!['position', 'normal', 'uv'].includes(k)) q.deleteAttribute(k);
      q.setAttribute('aGlow', new THREE.BufferAttribute(new Float32Array(n).fill(glow), 1));
      parts.push(q);
    },
    lathe = (pts, seg = 20) =>
      new THREE.LatheGeometry(
        pts.map(([x, y]) => new THREE.Vector2(x, y)),
        seg,
      ),
    at = (g, x, y, z) => g.translate(x, y, z);
  // 그릇과 뚜껑
  keep(
    at(
      lathe([
        [0, -0.2],
        [0.03, -0.19],
        [0.035, -0.15],
        [0.09, -0.12],
        [0.15, -0.05],
        [0.168, 0.03],
        [0.172, 0.05],
        [0.15, 0.05],
      ]),
      0,
      -L,
      0,
    ),
    0,
  );
  keep(
    at(
      lathe([
        [0.165, 0.15],
        [0.17, 0.165],
        [0.13, 0.24],
        [0.07, 0.31],
        [0.035, 0.34],
        [0.03, 0.4],
        [0.012, 0.42],
      ]),
      0,
      -L,
      0,
    ),
    0,
  );
  keep(
    at(
      lathe(
        [
          [0, 0.045],
          [0.12, 0.05],
          [0.125, 0.1],
          [0.07, 0.15],
          [0, 0.17],
        ],
        14,
      ),
      0,
      -L,
      0,
    ),
    1,
  );
  for (let i = 0; i < 10; i++) {
    const a = (i / 10) * 6.2832,
      b = new THREE.CylinderGeometry(0.008, 0.008, 0.12, 5);
    keep(at(b, Math.cos(a) * 0.158, -L + 0.1, Math.sin(a) * 0.158), 0);
  }
  // 그릇에서 모이는 세 줄과 위로 가는 사슬
  const link = (x, y, z, r, turn, tilt = 0) => {
    const g = new THREE.TorusGeometry(r, r * 0.26, 4, 7);
    g.scale(0.72, 1.3, 1);
    g.rotateY(turn);
    g.rotateZ(tilt);
    keep(at(g, x, y, z), 0);
  };
  for (let k = 0; k < 3; k++) {
    const a = (k / 3) * 6.2832 + 0.4;
    for (let i = 0; i < 11; i++) {
      const t = i / 10,
        r = 0.168 * (1 - t);
      link(Math.cos(a) * r, -L + 0.06 + t * 0.72, Math.sin(a) * r, 0.019, i % 2 ? 1.57 + a : a);
    }
  }
  for (let y = -L + 0.8, i = 0; y < 0; y += 0.082, i++) link(0, y, 0, 0.034, i % 2 ? 1.57 : 0);
  const g = mergeGeometries(parts),
    m = new THREE.MeshStandardMaterial({ color: 0x0c0b0a, roughness: 0.62, metalness: 0.55, envMapIntensity: 0.6 });
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, windU, magicU);
    s.vertexShader = s.vertexShader
      .replace(
        '#include <common>',
        '#include <common>\nattribute float aGlow; varying float vGlow; uniform vec4 uDawn; uniform float uTime; uniform vec4 uGust;',
      )
      .replace(
        '#include <begin_vertex>',
        `#include <begin_vertex>
        { vec4 o = instanceMatrix*vec4(0., 0., 0., 1.); float q = o.z*1.3+o.x, d = distance(o.xz, uGust.xy), g = uGust.z*smoothstep(0., .4, uGust.w-d*.09)*exp(-d*.05-uGust.w*.28);
          float a = .055*sin(uTime*1.05+q)+g*.16*sin((uGust.w-d*.09)*1.08), b = .045*sin(uTime*1.05*.97+q*2.1+1.); transformed.x += -a*transformed.y; transformed.z += -b*transformed.y; transformed.y += (a*a+b*b)*-transformed.y*.5; vGlow = aGlow*smoothstep(uDawn.x-3., uDawn.x+3., o.z)*smoothstep(uDawn.w-2., uDawn.w+2., abs(o.z-uDawn.z)); }`,
      );
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>\nvarying float vGlow; uniform float uTime; ${WITCH}`)
      .replace(
        '#include <emissivemap_fragment>',
        '#include <emissivemap_fragment>\ntotalEmissiveRadiance += witch(vec3(1., .22, .02))*vGlow*uDawn.y*(1.5+.35*sin(uTime*2.7)+.2*sin(uTime*7.1));',
      );
  };
  const mesh = new THREE.InstancedMesh(g, m, count);
  mesh.frustumCulled = false;
  return mesh;
}

/** 까마귀 모양: 몸통·머리·부리·꼬리와 두 날개. aWing은 어느 쪽 날개의 어디인지, aRest는 접었을 때의 자리 */
function ravenGeometry() {
  const K = 1.25,
    pos = [],
    rest = [],
    wing = [],
    index = [],
    add = (p, f = p, w = 0) => {
      pos.push(...p.map((v) => v * K));
      rest.push(...f.map((v) => v * K));
      wing.push(w);
      return wing.length - 1;
    };
  // 몸통: 부리 끝(+z)에서 꼬리까지 [z, 높이, 반폭, 반높이]
  const S = [
      [0.318, 0.036, 0.001, 0.001],
      [0.3, 0.046, 0.005, 0.008],
      [0.262, 0.053, 0.01, 0.0145],
      [0.238, 0.056, 0.015, 0.018],
      [0.228, 0.058, 0.026, 0.027],
      [0.2, 0.062, 0.034, 0.034],
      [0.168, 0.056, 0.037, 0.038],
      [0.13, 0.036, 0.044, 0.05],
      [0.08, 0.016, 0.056, 0.062],
      [0.02, 0.006, 0.064, 0.066],
      [-0.05, 0.004, 0.06, 0.058],
      [-0.12, 0.01, 0.042, 0.038],
      [-0.17, 0.015, 0.03, 0.02],
      [-0.22, 0.012, 0.036, 0.009],
      [-0.32, 0.004, 0.056, 0.005],
      [-0.375, 0, 0.044, 0.003],
      [-0.39, -0.001, 0.012, 0.002],
    ],
    N = 14;
  const ring = S.map(([z, y, w, h]) =>
    Array.from({ length: N }, (_, i) => {
      const a = (i / N) * 6.2832;
      return add([Math.cos(a) * w, y + Math.sin(a) * h, z]);
    }),
  );
  for (let k = 0; k < ring.length - 1; k++)
    for (let i = 0; i < N; i++) {
      const j = (i + 1) % N;
      index.push(ring[k][i], ring[k][j], ring[k + 1][j], ring[k][i], ring[k + 1][j], ring[k + 1][i]);
    }
  // 날개: 앞은 팔뼈를 따라 이어진 면, 뒤는 겹친 깃. 끝의 여섯 깃은 손가락처럼 벌어진다
  const strip = (s, a, b, t0, t1, wide) => {
    const M = 5,
      dx = b[0] - a[0],
      dz = b[1] - a[1],
      l = Math.hypot(dx, dz),
      row = [];
    for (let i = 0; i <= M; i++) {
      const u = i / M,
        w = wide * (0.72 + 0.6 * u) * Math.sqrt(Math.max(1 - Math.max(0, (u - 0.72) / 0.28) ** 2, 0.02)),
        t = t0 + (t1 - t0) * u;
      row.push(
        [-1, 1].map((q) => {
          const x = a[0] + dx * u - (dz / l) * w * q,
            z = a[1] + dz * u + (dx / l) * w * q,
            back = 0.1 - 0.4 * t - 0.1 * u * (1 - t);
          return add(
            [s * x, 0.036 - 0.006 * u + 0.002 * q, z],
            [s * (0.06 - 0.028 * t + 0.004 * q), 0.05 - 0.045 * u * (1 - 0.7 * t) - 0.008 * q, back],
            s * (0.001 + t),
          );
        }),
      );
    }
    for (let i = 0; i < M; i++) index.push(row[i][0], row[i][1], row[i + 1][1], row[i][0], row[i + 1][1], row[i + 1][0]);
  };
  for (const s of [1, -1]) {
    const lead = (t) => [0.035 + 0.4 * t, 0.07 + 0.075 * Math.sin(Math.min(t * 1.9, 1.6)) - 0.05 * t];
    strip(s, lead(0), lead(0.55), 0, 0.55, 0.028);
    strip(s, lead(0.5), lead(1), 0.5, 0.95, 0.02);
    for (let i = 0; i < 9; i++) {
      const t = 0.03 + i * 0.066,
        [x, z] = lead(t);
      strip(s, [x, z + 0.01], [x + 0.012 + 0.02 * t, z - 0.2 + 0.012 * Math.sin(i * 2)], t, t + 0.04, 0.0265);
    }
    for (let i = 0; i < 7; i++) {
      const t = 0.62 + i * 0.05,
        [x, z] = lead(t),
        a = 0.28 + i * 0.185,
        l = 0.225 + 0.035 * Math.sin(i * 0.6);
      strip(s, [x, z], [x + Math.sin(a) * l, z - Math.cos(a) * l], t, Math.min(t + 0.3, 1.2), 0.0165);
    }
    // 다리
    const o = [0.004, -0.004].flatMap((d) => [
      add([s * 0.022 + d, -0.045, 0.02]),
      add([s * 0.022 + d, -0.113, 0.036]),
      add([s * 0.022 + d * 2.5, -0.115, 0.07]),
    ]);
    index.push(o[0], o[1], o[4], o[0], o[4], o[3], o[1], o[2], o[5], o[1], o[5], o[4]);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('aRest', new THREE.Float32BufferAttribute(rest, 3));
  g.setAttribute('aWing', new THREE.Float32BufferAttribute(wing, 1));
  g.setIndex(index);
  g.computeVertexNormals();
  return g;
}

/** 까마귀 떼: 바닥에 앉아 있다가 다가가거나 충격이 나면 날아오르고, 저 앞에 다시 내려앉는다. 몇 마리는 늘 높이 맴돈다 */
export class Ravens {
  constructor(scene, n = 11, high = 3) {
    const g = ravenGeometry();
    this.f = new THREE.InstancedBufferAttribute(new Float32Array(n * 2), 2); // [날갯짓 각도, 편 정도]
    g.setAttribute('aFly', this.f);
    const m = new THREE.MeshLambertMaterial({ color: 0x1c1f26, side: THREE.DoubleSide, envMapIntensity: 0.25 });
    m.onBeforeCompile = (s) => {
      s.vertexShader = s.vertexShader
        .replace('#include <common>', '#include <common>\nattribute vec3 aRest; attribute float aWing; attribute vec2 aFly;')
        .replace(
          '#include <begin_vertex>',
          `vec3 transformed = position;
          if(aWing != 0.){ float t = abs(aWing), s = sign(aWing), a = aFly.x*(.55+.6*t), x = abs(position.x)-.05; vec3 o = vec3(s*(.05+x*cos(a)), position.y+x*sin(a), position.z-.05*t*abs(sin(a))); transformed = mix(aRest, o, aFly.y); }`,
        );
    };
    this.mesh = new THREE.InstancedMesh(g, m, n);
    this.mesh.frustumCulled = false;
    this.mesh.castShadow = false;
    scene.add(this.mesh);
    this.o = new THREE.Object3D();
    this.o.rotation.order = 'YXZ';
    this.list = Array.from({ length: n }, (_, i) => ({
      i,
      high: i < high,
      p: new THREE.Vector3(rnd(-3, 3), i < high ? rnd(6, 8.5) : 0, -11 - rnd(-6, 8)),
      v: new THREE.Vector3(0, 0, i < high ? 2 : 0),
      to: new THREE.Vector3(),
      yaw: rnd(0, 6.28),
      m: i < high ? 'soar' : 'sit',
      open: i < high ? 1 : 0,
      ph: rnd(0, 6),
      t: rnd(0, 6),
      size: rnd(0.88, 1.12),
      roll: 0,
      pitch: 0,
      spot: Math.floor((i - high) / 3),
    }));
    this.placed = false;
  }
  /** 앉을 자리: 주인 앞쪽 복도, 기둥과 양탄자 사이 */
  spot(b, hero, ahead, clear) {
    for (let k = 0; k < 24; k++) {
      const side = (b.spot + Math.floor(k / 8)) % 2 ? 1 : -1,
        z = hero.z + ahead * rnd(6.5, 13) + b.spot * ahead * 1.6;
      b.to.set(side * rnd(1.75, 3.0), 0, z);
      if (clear(b.to) && b.to.distanceTo(hero) > 5) return;
    }
  }
  shock(at, r = 13) {
    for (const b of this.list) if (b.m === 'sit' && b.p.distanceTo(at) < r) b.fear = rnd(0.02, 0.4);
  }
  /** face 주인이 보는 쪽(라디안), clear 그 자리에 내려앉을 수 있는지 */
  step(dt, t, hero, face, speed, clear) {
    const ahead = Math.cos(face) > 0 ? 1 : -1;
    for (const b of this.list) {
      if (!this.placed && !b.high) {
        this.spot(b, hero, b.spot % 2 ? 1 : -1, clear);
        b.p.copy(b.to);
      }
      b.t -= dt;
      const d = Math.hypot(b.p.x - hero.x, b.p.z - hero.z);
      if (b.m === 'sit') {
        if (b.fear !== undefined && (b.fear -= dt) <= 0) this.rise(b, hero);
        else if (d < 2.3 + 0.45 * speed && b.fear === undefined) b.fear = rnd(0, 0.16);
        else if (d > 24) {
          this.spot(b, hero, ahead, clear);
          b.p.copy(b.to);
        } else if (b.t < 0) {
          b.t = rnd(0.8, 4.5);
          b.act = Math.random();
          b.at = 0;
          b.y0 = b.yaw;
          b.y1 = b.yaw + rnd(-1.3, 1.3);
        }
        // 폴짝 뛰거나 바닥을 쫀다
        b.at = Math.min((b.at ?? 1) + dt * 2.6, 1);
        const h = Math.sin(b.at * Math.PI);
        if (b.act < 0.45) {
          b.yaw = b.y0 + (b.y1 - b.y0) * smoothstep(b.at, 0, 1);
          b.hop = h * 0.055;
          b.p.x = clamp(b.p.x + Math.sin(b.yaw) * h * dt * 0.35, -3.2, 3.2);
          b.p.z += Math.cos(b.yaw) * h * dt * 0.35;
        } else b.peck = b.act < 0.8 ? h * h * 0.75 : 0;
        b.open = damp(b.open, 0, 9, dt);
        b.pitch = damp(b.pitch, -0.12 + (b.peck || 0), 16, dt);
        b.roll = damp(b.roll, 0, 8, dt);
      } else {
        if (b.m === 'soar') {
          const a = t * 0.24 + b.i * 2.1;
          b.to.set(Math.sin(a) * 4.6, 7.2 + 1.3 * Math.sin(a * 0.7 + b.i), hero.z - 3 + Math.cos(a) * 6.5);
        } else if (b.m === 'up' && (b.t < 0 || b.p.distanceTo(b.to) < 1.2)) {
          this.spot(b, hero, ahead, clear);
          b.land = b.to.clone();
          b.m = 'down';
          b.t = 9;
        }
        if (b.m === 'down') {
          const l = Math.hypot(b.land.x - b.p.x, b.land.z - b.p.z);
          b.to.copy(b.land).setY(Math.min(l * 0.55, 4.5) + 0.02);
          if ((l < 0.35 && b.p.y < 0.35) || b.t < 0) {
            b.p.copy(b.land);
            b.m = 'sit';
            b.t = rnd(1, 4);
            b.fear = undefined;
            b.v.set(0, 0, 0);
          }
        }
        const far = b.p.distanceTo(b.to),
          want = b.m === 'soar' ? 2.6 : b.m === 'up' ? 5.2 : clamp(far * 1.5, 1.1, 4.6);
        V.copy(b.to).sub(b.p).normalize().multiplyScalar(want);
        b.v.lerp(V, 1 - Math.exp(-(b.m === 'soar' ? 1.3 : 3.2) * dt));
        b.p.addScaledVector(b.v, dt);
        b.p.x = clamp(b.p.x, -3.35, 3.35) * (b.p.y > 6.4 ? 1.35 : 1);
        b.p.y = Math.max(b.p.y, 0);
        const yaw = Math.atan2(b.v.x, b.v.z),
          turn = Math.atan2(Math.sin(yaw - b.yaw), Math.cos(yaw - b.yaw));
        b.yaw += turn * (1 - Math.exp(-6 * dt));
        b.roll = damp(b.roll, clamp(-turn * 1.6, -0.9, 0.9), 5, dt);
        b.pitch = damp(b.pitch, clamp(-b.v.y * 0.16, -0.7, 0.5) - (b.m === 'down' && far < 1.6 ? 0.55 : 0), 7, dt);
        b.open = damp(b.open, 1, 14, dt);
        b.hop = 0;
      }
      // 날갯짓: 오를 때는 빠르게, 맴돌 때는 가끔만
      const glide = b.m === 'soar' ? smoothstep(Math.sin(t * 0.8 + b.i * 2), -0.1, 0.5) : 0,
        rate = b.m === 'up' ? 30 : b.m === 'down' ? 24 : 17;
      b.ph += rate * dt * (1 - 0.8 * glide);
      const flap = (0.1 + 0.62 * Math.sin(b.ph)) * (1 - glide) + 0.12 * glide;
      this.f.setXY(b.i, flap, b.open);
      this.o.position.copy(b.p);
      this.o.position.y += 0.145 * b.size + (b.hop || 0);
      this.o.rotation.set(b.pitch, b.yaw, b.roll);
      this.o.scale.setScalar(b.size);
      this.o.updateMatrix();
      this.mesh.setMatrixAt(b.i, this.o.matrix);
    }
    this.placed = true;
    this.f.needsUpdate = this.mesh.instanceMatrix.needsUpdate = true;
  }
  rise(b, hero) {
    b.m = 'up';
    b.t = rnd(2.2, 4);
    b.fear = undefined;
    const x = b.p.x - hero.x,
      z = b.p.z - hero.z,
      l = Math.hypot(x, z) + 0.01;
    b.v.set((x / l) * 1.6, 3.4, (z / l) * 1.6);
    b.to.set(clamp(b.p.x + rnd(-2, 2), -3, 3), rnd(4.2, 7), b.p.z + (z / l) * rnd(5, 9));
  }
}
const V = new THREE.Vector3();
