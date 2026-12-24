import * as THREE from 'three';
import { seamU, SEAM, LEAKING } from './seam.js';
/** 인물 재질의 잔결: 천의 올·물 빠짐·흙먼지, 쇠의 잔긁힘·그을음. 그림 파일 없이 켤 때 만들어 쓴다 */
export const skinU = {
  uTx: { value: null },
  uEye: { value: 1 },
  uEyeC: { value: new THREE.Color(1, 0.1, 0.008) },
  uGone: { value: 0 }, // 순간이동 때 흩어진 정도 0~1
};
/** 모델링 보기에서 부품을 벌리고 감추는 값. 부품 번호는 pack.js가 aPart에 적는다 */
export const partU = {
  uOff: { value: Array.from({ length: 16 }, () => new THREE.Vector3()) },
  uEx: { value: 0 },
  uHide: { value: 0 },
};
const N = 512;
function noise(cells, seed) {
  const g = new Float32Array(cells * cells);
  let s = seed;
  for (let i = 0; i < g.length; i++) {
    s = (s * 16807) % 2147483647;
    g[i] = s / 2147483647;
  }
  return (x, y) => {
    x *= cells;
    y *= cells;
    const i = Math.floor(x),
      j = Math.floor(y);
    let u = x - i,
      v = y - j;
    u = u * u * (3 - 2 * u);
    v = v * v * (3 - 2 * v);
    const G = (a, b) => g[(((b % cells) + cells) % cells) * cells + (((a % cells) + cells) % cells)];
    return (G(i, j) * (1 - u) + G(i + 1, j) * u) * (1 - v) + (G(i, j + 1) * (1 - u) + G(i + 1, j + 1) * u) * v;
  };
}
/** R 올의 높이, G 얼룩, B 긁힌 자국, A 고운 알갱이. 네 변이 이어진다 */
export function detailTexture() {
  const d = new Uint8Array(N * N * 4),
    L = [
      [4, 0.42],
      [9, 0.27],
      [19, 0.17],
      [41, 0.14],
    ].map(([c, w], i) => [noise(c, 11 + i * 97), w]),
    w1 = noise(6, 5),
    w2 = noise(7, 9),
    fine = noise(170, 77),
    T = 36,
    B = new Float32Array(N * N);
  let s = 4321;
  const R = () => (s = (s * 16807) % 2147483647) / 2147483647;
  for (let k = 0; k < 260; k++) {
    let x = R() * N,
      y = R() * N;
    const a = R() < 0.7 ? (R() - 0.5) * 0.7 + 0.6 : R() * Math.PI,
      l = 8 + R() * R() * 150,
      p = 0.25 + R() * 0.75,
      c = (R() - 0.5) * 0.01;
    for (let i = 0; i < l; i++) {
      const q = a + c * i,
        f = p * Math.min(1, i / 6, (l - i) / 6),
        o = ((((y | 0) % N) + N) % N) * N + ((((x | 0) % N) + N) % N);
      B[o] = Math.max(B[o], f);
      x += Math.cos(q);
      y += Math.sin(q);
    }
  }
  for (let j = 0; j < N; j++)
    for (let i = 0; i < N; i++) {
      const x = i / N,
        y = j / N,
        u = x * T + (w1(x, y) - 0.5) * 0.9,
        v = y * T + (w2(x, y) - 0.5) * 0.9,
        fu = u - Math.floor(u),
        fv = v - Math.floor(v),
        odd = (Math.floor(u) + Math.floor(v)) & 1,
        sn = (z) => Math.sin(Math.PI * z),
        h = odd ? sn(fu) * (0.45 + 0.55 * sn(fv)) : sn(fv) * (0.45 + 0.55 * sn(fu));
      let c = 0;
      for (const [n, w] of L) c += n(x, y) * w;
      const o = (j * N + i) * 4;
      d[o] = 255 * h;
      d[o + 1] = 255 * Math.min(1, Math.max(0, (c - 0.5) * 1.7 + 0.5));
      d[o + 2] = 255 * B[j * N + i];
      d[o + 3] = 255 * fine(x, y);
    }
  const t = new THREE.DataTexture(d, N, N);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.magFilter = THREE.LinearFilter;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = 8;
  t.needsUpdate = true;
  return t;
}
const HEAD = `#include <common>
varying vec3 vRp, vRn; varying float vSt; uniform sampler2D uTx; uniform float uEye, uGone; uniform vec3 uEyeC; float dH = 0., dK = 1., dG = 0.;
vec4 tri(vec3 p, float s){ vec3 n = abs(vRn), x = dFdx(p)*s, y = dFdy(p)*s; p *= s; return n.z >= n.x && n.z >= n.y ? textureGrad(uTx, p.xy, x.xy, y.xy) : n.x >= n.y ? textureGrad(uTx, p.zy, x.zy, y.zy) : textureGrad(uTx, p.xz, x.xz, y.xz); }`;
const CLOTH = `{ vec4 a = tri(vRp, 19.), b = tri(vRp, 1.9), c = tri(vRp+.37, .62); vec3 q = diffuseColor.rgb; float n = b.g*.4+c.g*.6, l = dot(q, vec3(.3, .6, .1)), gr = smoothstep(.95, 1.25, q.g/(q.r+.002));
  q = mix(q, clamp(pow(l/.022, .55), .35, 1.7)*vec3(.0125, .0330, .0120), gr*.92); q *= mix(.84, 1.16, smoothstep(.25, .72, n)); q *= .92+.16*a.r;
  float d = smoothstep(.22, .0, vRp.y+(b.g-.5)*.16); q *= 1.-.45*d; diffuseColor.rgb = q; dH = a.r*.00007; dSh = gr;
  #ifdef HOOD
  vec3 o = vRp-vec3(0., 1.80, .15); float side = dot(normalize(o), normalize(vRn))*(gl_FrontFacing ? 1. : -1.); dK = mix(1., .16, smoothstep(.15, -.35, side)*smoothstep(1.60, 1.70, vRp.y));
  #endif
}`;
const METAL = `{ vec4 a = tri(vRp, 5.), b = tri(vRp, 1.7), c = tri(vRp+.21, .6); float n = b.g*.4+c.g*.6, l = dot(diffuseColor.rgb, vec3(.3, .6, .1)); dMe = smoothstep(.35, .75, texture2D(metalnessMap, vMetalnessMapUv).b);
  // 강철의 실제 반사율로 맞춘다. 구운 그림의 밝은 테두리와 검은 때는 도색한 모형처럼 보여서 명암 차이를 눌러 쓴다
  float ch = smoothstep(.172, .160, abs(vRp.x))*smoothstep(1.10, 1.13, vRp.y)*smoothstep(1.64, 1.62, vRp.y)*step(.12, vRp.z), bt = smoothstep(.175, .160, vRp.y)*(1.-vSt); dMe = max(dMe, bt);   // 가슴판은 녹청 낀 놋쇠, 장화는 검은 강철, 지팡이는 무쇠
  vec3 steel = mix(mix(mix(vec3(.218, .198, .173), vec3(.140, .134, .084), ch), vec3(.150, .138, .125), bt), vec3(.085, .076, .068), vSt)*clamp(pow(l/.045, .30), .62, 1.12)*mix(.88, 1.08, smoothstep(.3, .7, n)); float d = smoothstep(.16, .0, vRp.y+(b.g-.5)*.10);
  diffuseColor.rgb = mix(diffuseColor.rgb*.5, steel*(1.-.45*d), dMe); dRn = mix(.31, .45, smoothstep(.25, .75, n))+.10*a.b+.12*d+.13*ch+.10*bt; dH = (c.g*.0011+b.g*.00035)*dMe;
  #ifdef MASK
  float f = smoothstep(1.62, 1.70, vRp.y)*smoothstep(.15, .11, abs(vRp.x))*smoothstep(.05, .10, vRp.z)*smoothstep(.36, .33, vRp.z); dK = mix(1., mix(.22, 1.1, smoothstep(1.93, 1.80, vRp.y))*mix(.35, 1., smoothstep(.17, .27, vRp.z)), f);
  vec3 e = vec3(abs(vRp.x)-.040, vRp.y-1.834, vRp.z-.305); dE = f*exp(-dot(e, e)*4200.);
  #endif
}`;
/** 발끝부터 재처럼 흩어진다. 경계는 녹색으로 탄다 */
const VANISH = `if(uGone > 0.){ float n = tri(vRp, 1.6).g*.6+tri(vRp, 7.).a*.4, e = n*.5+vRp.y*.30-mix(-.12, 1.32, uGone); if(e < 0.) discard; dG = smoothstep(.085, 0., e); }`;
const BUMP = `#include <normal_fragment_maps>
{ vec3 X = dFdx(-vViewPosition), Y = dFdy(-vViewPosition), R1 = cross(Y, normal), R2 = cross(normal, X), n0 = normal; float t = dot(X, R1)*faceDirection, m = .55*max(length(X), length(Y)); vec2 g = clamp(vec2(dFdx(dH), dFdy(dH)), -m, m); normal = normalize(abs(t)*normal-sign(t)*(g.x*R1+g.y*R2));
}`;
const LIT = `#include <lights_fragment_end>
{ float o = texture2D(aoMap, vAoMapUv).r, k = mix(.35, 1., smoothstep(.05, .65, o))*dK; reflectedLight.directDiffuse *= k; reflectedLight.directSpecular *= k; reflectedLight.indirectDiffuse *= dK; reflectedLight.indirectSpecular *= dK*mix(.45, 1., smoothstep(.1, .8, o)); }`;
/** kind: 'cloth' | 'metal'. opt.hood 두건 안쪽을 어둡게, opt.mask 가면 위쪽을 어둡게 하고 눈빛을 번지게 한다 */
export function dress(m, kind, opt = {}) {
  const before = m.onBeforeCompile,
    cloth = kind === 'cloth';
  m.defines = { ...m.defines, ...(opt.hood ? { HOOD: 1 } : {}), ...(opt.mask ? { MASK: 1 } : {}) };
  m.customProgramCacheKey = () => 'skin' + kind;
  m.onBeforeCompile = (s, r) => {
    before?.call(m, s, r);
    Object.assign(s.uniforms, skinU, partU, seamU);
    s.vertexShader = s.vertexShader
      .replace(
        '#include <common>',
        '#include <common>\nattribute float aSt; uniform float uSeamW[16]; varying float vSt, vSe; varying vec3 vRp, vRn;',
      )
      .replace(
        '#include <begin_vertex>',
        '#include <begin_vertex>\nvRp = position; vRn = normal; vSt = aSt; vSe = uSeamW[int(aPart+.5)];',
      );
    s.fragmentShader = s.fragmentShader
      .replace(
        '#include <common>',
        HEAD + SEAM + (cloth ? '\nfloat dSh = 0.;' : '\nvarying float vSe; float dMe = 0., dRn = .4, dE = 0.;'),
      )
      .replace('#include <map_fragment>', '#include <map_fragment>\n' + VANISH + '\n' + (cloth ? CLOTH : METAL))
      .replace(
        '#include <emissivemap_fragment>',
        '#include <emissivemap_fragment>\ntotalEmissiveRadiance += vec3(.06, 1., .22)*dG*dG*3.6;' +
          (cloth
            ? '\nif(uSeamB+uSeam.x > .003) totalEmissiveRadiance += diffuseColor.rgb*spill(vRp, gl_FrontFacing ? vRn : -vRn)*5.;'
            : '\n' + LEAKING),
      )
      .replace('#include <normal_fragment_maps>', BUMP)
      .replace(
        '#include <lights_fragment_end>',
        LIT +
          (cloth
            ? '\n{ float h = pow(1.-saturate(dot(normal, normalize(vViewPosition))), 2.2)*dSh; reflectedLight.directDiffuse *= .92+2.6*h; reflectedLight.indirectDiffuse *= 1.+2.*h; reflectedLight.directSpecular *= .16; reflectedLight.indirectSpecular *= .35; }'
            : '\nreflectedLight.indirectSpecular *= mix(1., .62, dMe);'),
      );
    if (!cloth)
      s.fragmentShader = s.fragmentShader
        .replace(
          '#include <roughnessmap_fragment>',
          '#include <roughnessmap_fragment>\nroughnessFactor = clamp(mix(roughnessFactor*.9, dRn+(roughnessFactor-.5)*.22, dMe), .16, 1.);',
        )
        .replace(
          '#include <metalnessmap_fragment>',
          '#include <metalnessmap_fragment>\nmetalnessFactor = max(metalnessFactor, dMe);',
        )
        .replace(
          '#include <emissivemap_fragment>',
          '#include <emissivemap_fragment>\ntotalEmissiveRadiance += uEyeC*dE*uEye*.20;',
        );
  };
  return m;
}
/** 눈: 가운데만 뜨겁고 가장자리로 갈수록 식어 붉어지는 불 */
export function eyes(m) {
  m.customProgramCacheKey = () => 'skineyes';
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, skinU, partU);
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vRp;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvRp = position;');
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vRp; uniform float uGone;')
      .replace(
        '#include <emissivemap_fragment>',
        'if(uGone > .8) discard; vec2 e = vec2((abs(vRp.x)-.0370)/.0115, (vRp.y-1.8368)/.0062); float r = exp(-dot(e, e)); totalEmissiveRadiance *= mix(vec3(.10, .05, .04), vec3(1., 1., 1.), r);',
      );
  };
  return m;
}
