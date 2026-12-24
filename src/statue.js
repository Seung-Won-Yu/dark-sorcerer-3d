// 왕좌 양옆 석상의 눈: 주인이 다가오거나 앉거나 불을 끄면 뜨고, 번개가 친 뒤 잠깐 남는다
import * as THREE from 'three';
import { WITCH, magicU } from './magic.js';

const { damp, clamp } = THREE.MathUtils,
  A = THREE.MathUtils.degToRad(20); // 석상이 홀 가운데 쪽으로 튼 각
/** 두 석상 눈의 밝기 [왼쪽(-x), 오른쪽(+x)] */
export const statueU = { uEyes: { value: new THREE.Vector2() } };
export const AT = [-1, 1].map((s) => new THREE.Vector3(s * 4.15, 4.71, -27.75));
/** 눈빛이 얼굴과 두건 안쪽에 번지는 빛. 돌 재질이 가져다 쓴다 */
export const STATUE = `uniform vec2 uEyes; vec3 eyeGlow(vec3 p){ float l = 0.; for(float i = 0.; i < 2.; i++){ float s = i*2.-1.; vec3 d = p-vec3(s*${(4.15 - Math.sin(A) * 0.68 + Math.cos(A) * 0.07).toFixed(4)}, 4.70, ${(-27.75 + Math.cos(A) * 0.68 + Math.sin(A) * 0.07).toFixed(4)}); float k = i < .5 ? uEyes.x : uEyes.y; if(k > .003) l += k*exp(-dot(d, d)*17.); } return witch(vec3(1., .26, .05))*l; }`;

export class Statues {
  constructor(scene) {
    const n = [],
      f = [],
      r = [],
      k = [];
    for (const [i, s] of [-1, 1].entries())
      for (const [u, out] of [
        [0.01, -1],
        [0.136, 1],
      ])
        for (const halo of [0, 1]) {
          const F = [-s * Math.sin(A), 0, Math.cos(A)],
            R = [F[2], 0, -F[0]],
            c = AT[i],
            d = 0.6;
          n.push(c.x + F[0] * d + R[0] * u * s, c.y + 0.004, c.z + F[2] * d + R[2] * u * s);
          f.push(...F);
          r.push(...R);
          k.push(i, out * s, halo);
        }
    const g = new THREE.InstancedBufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3));
    g.setIndex([0, 1, 2, 0, 2, 3]);
    const at = (name, a) => g.setAttribute(name, new THREE.InstancedBufferAttribute(new Float32Array(a), 3));
    at('aAt', n);
    at('aF', f);
    at('aR', r);
    at('aK', k);
    g.instanceCount = 8;
    this.mesh = new THREE.Mesh(
      g,
      new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
        uniforms: { ...magicU, ...statueU },
        // 눈구멍 안의 길쭉한 빛(aK.z = 0)과, 멀리서도 보이게 카메라 쪽으로 당겨 놓은 둥근 번짐(1)
        vertexShader: `attribute vec3 aAt, aF, aR, aK; uniform vec2 uEyes; varying vec2 q; varying vec3 k;
          void main(){ q = position.xy; vec3 v = cameraPosition-aAt; float far = length(v); v /= far; k = vec3(aK.yz, (aK.x < .5 ? uEyes.x : uEyes.y)*smoothstep(-.1, .4, dot(v, aF))); vec3 p;
            if(aK.z < .5) p = aAt+aR*q.x*.047+vec3(0., q.y*.026, 0.);
            else { vec3 r = normalize(cross(vec3(0., 1., 0.), v)), u = cross(v, r); float s = .10+.006*far; p = aAt+v*min(.22, far*.3)+(r*q.x+u*q.y)*s; }
            gl_Position = projectionMatrix*viewMatrix*vec4(p, 1.); }`,
        fragmentShader: `${WITCH} varying vec2 q; varying vec3 k;
          void main(){ if(k.z < .003) discard; vec3 c;
            if(k.y < .5){ float x = q.x*k.x, y = q.y-x*.34+.10, e = 1.-smoothstep(.55, 1., length(vec2(q.x*1.05, y*(2.1+.7*x)))); c = mix(vec3(1., .16, .02), vec3(1., .62, .26), e*e)*e*7.5; }
            else { float d = length(q); c = vec3(1., .20, .03)*(exp(-d*d*9.)*.42+exp(-d*d*60.)*.9)*(1.-smoothstep(.8, 1., d)); }
            gl_FragColor = vec4(witch(c)*k.z, 1.); }`,
      }),
    );
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 4;
    scene.add(this.mesh);
    this.v = [0, 0]; // 눈을 뜬 정도
    this.after = 0; // 번개가 지나간 뒤 남은 빛
  }
  /** 번개가 친 뒤 어둠이 돌아올 때 눈빛만 남는다 */
  flare(p) {
    this.after = Math.max(this.after, p);
  }
  /** want(i): i번째 석상이 눈을 얼마나 떠야 하는가(0~1.2) */
  step(dt, t, want) {
    this.after *= Math.exp(-0.95 * dt);
    if (this.after < 0.01) this.after = 0;
    const u = statueU.uEyes.value;
    for (const i of [0, 1]) {
      const to = clamp(want(i) + this.after * 0.8, 0, 1.4),
        now = (this.v[i] = damp(this.v[i], to, to > this.v[i] ? 3.4 : 1.3, dt)),
        f = 0.9 + 0.07 * Math.sin(t * 2.3 + i * 1.9) + 0.05 * Math.sin(t * 11.3 + i * 4) * Math.sin(t * 3.1 + i);
      u.setComponent(i, now < 0.004 ? 0 : now * f);
    }
    this.mesh.visible = u.x + u.y > 0;
  }
}
