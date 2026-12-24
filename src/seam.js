// 갑옷 틈의 빛: 마법을 쓰면 갑옷 안에 찬 기운이 판과 판 사이로 새어 나온다.
// 틈의 자리는 따로 그리지 않고 구운 그늘 그림에서 가장 어두운 자리를 쓴다. 팔 안쪽처럼 틈이 아닌데 넓게 어두운 곳은 뺀다
import * as THREE from 'three';
import { magicU, tint } from './magic.js';

const { damp, clamp, smoothstep } = THREE.MathUtils,
  rnd = (a, b) => a + Math.random() * (b - a);
/** 부품마다 빛이 새는 정도. 없는 부품은 새지 않는다. 가면은 양 볼의 홈에서만 샌다 */
const LEAK = {
  가면: 1.5,
  흉갑: 1.5,
  어깨갑옷: 1.2,
  벨트: 0.6,
  팔사슬: 0.5,
  팔보호대: 1.2,
  정강이보호대: 0.7,
  부츠: 0.45,
  장갑: 0.6,
};
/** 몸의 자리는 모두 뼈를 움직이기 전의 좌표(m)다 */
const AT = { 왼손: [0.37, 1.0, 0.24], 오른손: [-0.37, 1.0, 0.24], 가슴: [0, 1.36, 0.28], 발: [0, 0, 0.18] };
/** 동작마다 기운이 차고 빠지는 때. at: 퍼지는 곳, k: [동작 시각, 밝기], r: [동작 시각, 퍼진 거리], ring: [동작 시각, 지나가는 띠의 거리] */
const FLOW = {
  손뻗기: {
    at: '왼손',
    k: [
      [0.3, 0],
      [1.7, 0.42],
      [2.28, 0.6],
      [2.36, 0.95],
      [2.75, 0.8],
      [3.3, 0.3],
      [3.9, 0],
    ],
    ring: [
      [0.5, 1.7],
      [2.3, 0],
    ],
  },
  치켜들기: {
    at: '오른손',
    k: [
      [0.2, 0],
      [1.4, 0.5],
      [1.5, 0.6],
      [1.58, 1.2],
      [2.1, 0.7],
      [2.75, 0.75],
      [3.6, 0],
    ],
    ring: [
      [0.3, 1.8],
      [1.5, 0],
    ],
  },
  겨누기: {
    at: '오른손',
    k: [
      [0.25, 0],
      [0.95, 0.5],
      [1.05, 1.1],
      [1.5, 0.5],
      [2.1, 0],
    ],
    ring: [
      [0.3, 1.1],
      [1, 0],
    ],
  },
  내려찍기: {
    at: '오른손',
    k: [
      [1.24, 0],
      [1.32, 1],
      [1.8, 0.4],
      [2.5, 0],
    ],
    r: [
      [1.25, 0],
      [1.6, 2.2],
    ],
  },
  마법진: {
    at: '발',
    k: [
      [1.1, 0],
      [1.28, 0.9],
      [2.4, 0.55],
      [3.15, 0.75],
      [3.3, 0.9],
      [3.7, 1.15],
      [4.4, 0.6],
      [5, 0.3],
    ],
    r: [
      [1.15, 0],
      [2.3, 2.4],
    ],
  },
  순간이동: {
    at: '가슴',
    k: [
      [0.05, 0],
      [0.6, 1],
      [0.8, 1.4],
      [1.5, 0.5],
      [2.1, 0],
    ],
    r: [
      [0.05, 0],
      [0.55, 1.7],
    ],
  },
  전시: {
    at: '가슴',
    k: [
      [0, 0],
      [1.3, 0.62],
      [2.3, 0.5],
      [4.2, 0],
    ],
    r: [
      [0, 0],
      [2, 1.3],
    ],
  }, // 가슴 갑옷을 보여 주는 자리에서 한 번 차올랐다 식는다
  불끄기: {
    at: '왼손',
    k: [
      [1.42, 0],
      [1.56, 1.1],
      [2.5, 0.55],
      [3.4, 0.1],
    ],
    r: [
      [1.42, 0],
      [2.4, 2.2],
    ],
  },
};
/** uSeam: [퍼지는 밝기, 퍼진 거리, 지나가는 띠의 거리, 띠의 밝기], uSeamB: 온몸에 고르게 밴 밝기, uSeamC·uSeamH: 가장자리와 가운데의 색 */
export const seamU = {
  uSeam: { value: new THREE.Vector4(0, 9, 0, 0) },
  uSeamB: { value: 0 },
  uSeamAt: { value: new THREE.Vector3() },
  uSeamC: { value: new THREE.Color() },
  uSeamH: { value: new THREE.Color() },
  uSeamT: { value: 0 },
  uSeamW: { value: new Float32Array(16) },
};
/** 부품 이름의 순서를 알게 된 뒤에 한 번 부른다 */
export const setLeak = (parts) => parts.forEach((p, i) => (seamU.uSeamW.value[i] = LEAK[p.name] ?? 0));

export const SEAM = `uniform vec4 uSeam; uniform float uSeamB, uSeamT; uniform vec3 uSeamAt, uSeamC, uSeamH;
/** 이 자리에 기운이 얼마나 와 있는가. 퍼지는 앞쪽 가장자리가 가장 밝다 */
float flow(vec3 p){ float d = distance(p, uSeamAt), n = tri(p+vec3(uSeamT*.013, -uSeamT*.05, uSeamT*.021), 1.35).g, q = d+(n-.5)*.35, a = (q-uSeam.z)*5.5;
  return (uSeamB+uSeam.x*(smoothstep(uSeam.y+.14, uSeam.y-.14, q)+.8*exp(-pow((q-uSeam.y)*7., 2.)))+uSeam.w*exp(-a*a))*mix(.18, 1.3, smoothstep(.32, .68, n)); }
/** 가슴 앞 틈에서 나온 빛이 턱 밑, 두건 안쪽, 옷에 번지는 양 */
vec3 spill(vec3 p, vec3 n){ vec3 v = vec3(p.x*.45, 1.37, .43)-p; float d = dot(v, v), e = uSeamB+uSeam.x*smoothstep(uSeam.y+.2, uSeam.y-.2, distance(vec3(0., 1.37, .30), uSeamAt)); return uSeamC*e*max(dot(n, v)/sqrt(d), 0.)*.030/(d+.030); }`;
/** 쇠 재질의 빛나는 값에 더한다. o 이 자리의 그늘(0이면 완전히 가려진 틈), s 몸 쪽을 보는 정도 */
export const LEAKING = `if(vSe > 0. && uSeamB+uSeam.x+uSeam.w > .003){ float o = texture2D(aoMap, vAoMapUv, -.6).r, s = -sign(vRp.x)*normalize(vRn).x, g = vSe*(1.-.92*smoothstep(.19, .23, abs(vRp.x))*smoothstep(.0, .45, s))*(1.-step(abs(vRp.x), .245)*step(1.03, vRp.y)*step(vRp.y, 1.26)*max(smoothstep(.17, .20, abs(vRp.x)), step(vRp.y, 1.135)));
  #ifdef MASK
  if(vRp.y > 1.61 && abs(vRp.x) < .115 && vRp.z > .1) g *= smoothstep(.054, .062, abs(vRp.x))*smoothstep(1.67, 1.69, vRp.y)*smoothstep(1.80, 1.785, vRp.y);
  #endif
  float core = smoothstep(.55, .10, o), k = flow(vRp)*g, h = core*core*k;
  totalEmissiveRadiance += (mix(uSeamC, uSeamH, clamp(h*1.1-.15, 0., 1.))*core*core*14.+uSeamC*smoothstep(1., .45, o)*.10)*k;
}
if(uSeamB+uSeam.x > .003) totalEmissiveRadiance += diffuseColor.rgb*spill(vRp, vRn)*2.2;`;

/** 꺾은선 위의 값 */
function track(list, t, before = list[0][1]) {
  if (t <= list[0][0]) return before;
  for (let i = 1; i < list.length; i++)
    if (t < list[i][0]) {
      const [a, x] = list[i - 1],
        [b, y] = list[i];
      return x + ((y - x) * (t - a)) / (b - a);
    }
  return list.at(-1)[1];
}
/** 불티가 새어 나오는 뼈와 그 앞의 자리 */
const VENTS = [
  ['Chest', 0.13, 0, 0.17],
  ['Chest', -0.13, -0.08, 0.17],
  ['Spine', 0.05, 0.05, 0.16],
  ['UpperArmL', 0.02, -0.12, 0.09],
  ['UpperArmR', -0.02, -0.12, 0.09],
  ['ForearmL', 0, -0.1, 0.07],
  ['ForearmR', 0, -0.1, 0.07],
];
export class Seams {
  constructor(sparks, bones) {
    Object.assign(this, { sparks, bones });
    this.k = this.b = this.s = this.g = 0;
    this.own = null; // 동작 없이 혼자 차오르는 빛
    this.v = new THREE.Vector3();
    seamU.uSeam.value.set(0, 9, 0, 0);
  }
  /** S: 인물 상태, dark: 불이 꺼진 정도, still: 시간을 멈추고 한 장씩 보는 중인가 */
  step(dt, S, { dark = 0, still = false } = {}) {
    if (this.own && ((this.own.t += dt) > 4.2 || S.att)) this.own = null;
    const A = S.att && !S.att.out ? S.att : this.own,
      F = A && FLOW[A.n],
      u = seamU.uSeam.value,
      to = F ? track(F.k, A.t, 0) : 0,
      breath = 0.8 + 0.2 * Math.sin(S.t * 1.7) + 0.06 * Math.sin(S.t * 7.1) * Math.sin(S.t * 2.9);
    // 그만둔 동작의 빛은 그 자리에서 서서히 식는다
    this.k = still ? to : damp(this.k, to, to > this.k ? 16 : F ? 9 : 2.6, dt);
    if (F) {
      seamU.uSeamAt.value.set(...AT[F.at]);
      u.y = F.r ? track(F.r, A.t) : 9;
      u.z = F.ring ? track(F.ring, A.t) : 0;
    }
    const ring = F?.ring && A.t > F.ring[0][0] && A.t < F.ring[1][0] ? 0.9 : 0;
    this.s = still ? ring : damp(this.s, ring, 7, dt);
    const base = Math.max(S.fl ? 0.5 : 0, 0.2 * S.mg, 0.17 * dark) * (1 - S.gone);
    this.b = damp(this.b, base, base > this.b ? 2.2 : 1.4, dt);
    this.g = A?.n === '순간이동' ? 1 : damp(this.g, 0, 1.2, dt);
    const z = (v) => (v < 0.004 ? 0 : v),
      green = Math.max(magicU.uMg.value, this.g);
    u.x = z(this.k);
    u.w = z(this.s);
    seamU.uSeamB.value = z(this.b * breath);
    seamU.uSeamT.value = S.t % 1000;
    tint(seamU.uSeamC.value, [1, 0.2, 0.025], green);
    tint(seamU.uSeamH.value, [1, 0.6, 0.25], green);
    // 센 기운은 불티로도 새어 나온다
    const heat = clamp(u.x - 0.35, 0, 1) * (1 - S.gone) * smoothstep(dt, 0, 0.004);
    if (Math.random() < heat * dt * 60) {
      const [n, x, y, d] = VENTS[Math.floor(Math.random() * VENTS.length)],
        p = this.v.set(x + rnd(-0.05, 0.05), y + rnd(-0.05, 0.05), d).applyMatrix4(this.bones[n].matrixWorld);
      this.sparks.add(p.x, p.y, p.z, rnd(-0.35, 0.35), rnd(0.3, 1.1), rnd(-0.35, 0.35), rnd(0.35, 0.9), {
        hue: green > 0.5 ? 2 : 0,
        g: 0.4,
      });
    }
  }
  /** 몸짓 없이 가슴에서부터 한 번 차오른다 */
  swell() {
    this.own ??= { n: '전시', t: 0 };
  }
  clear() {
    this.own = null;
    this.k = this.b = this.s = this.g = 0;
    seamU.uSeam.value.set(0, 9, 0, 0);
    seamU.uSeamB.value = 0;
  }
}
