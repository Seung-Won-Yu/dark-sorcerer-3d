// 왕좌 양옆 석상의 눈: 주인이 다가오거나 앉거나 불을 끄면 뜨고, 번개가 친 뒤 잠깐 남는다
import * as THREE from 'three';
import { clamp, damp } from './base.js';
import { WITCH, magicU } from './magic.js';

const A = THREE.MathUtils.degToRad(20); // 석상이 홀 가운데 쪽으로 튼 각
/** 두 석상 눈의 밝기와, 주인에게 맞서는 푸른빛의 정도 [왼쪽(-x), 오른쪽(+x)] */
export const statueU = { uEyes: { value: new THREE.Vector2() }, uFoe: { value: new THREE.Vector2() } };
export const AT = [-1, 1].map((s) => new THREE.Vector3(s * 4.15, 4.71, -27.75));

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
    const g = (this.geo = new THREE.InstancedBufferGeometry());
    g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3));
    g.setIndex([0, 1, 2, 0, 2, 3]);
    const at = (name, a) => g.setAttribute(name, new THREE.InstancedBufferAttribute(new Float32Array(a), 3));
    at('aAt', n);
    at('aF', f);
    at('aR', r);
    at('aK', k);
    g.instanceCount = 8;
    this.rest = { aAt: Float32Array.from(n), aF: Float32Array.from(f), aR: Float32Array.from(r) }; // 받침에 서 있을 때의 자리
    this.mesh = new THREE.Mesh(
      g,
      new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
        uniforms: { ...magicU, ...statueU },
        // 눈구멍 안의 길쭉한 빛(aK.z = 0)과, 멀리서도 보이게 카메라 쪽으로 당겨 놓은 둥근 번짐(1)
        vertexShader: `attribute vec3 aAt, aF, aR, aK; uniform vec2 uEyes, uFoe; varying vec2 q; varying vec3 k; varying float foe;
          void main(){ q = position.xy; foe = aK.x < .5 ? uFoe.x : uFoe.y; vec3 v = cameraPosition-aAt; float far = length(v); v /= far; k = vec3(aK.yz, (aK.x < .5 ? uEyes.x : uEyes.y)*smoothstep(-.1, .4, dot(v, aF))); vec3 p;
            if(aK.z < .5) p = aAt+aR*q.x*.047+vec3(0., q.y*.026, 0.);
            else { vec3 r = normalize(cross(vec3(0., 1., 0.), v)), u = cross(v, r); k.z *= smoothstep(-.5, -.12, dot(v, aR*aK.y)); // 두건에 가린 쪽 눈의 번짐은 새어 나오지 않는다
              float s = .10+.006*far; p = aAt+v*min(.22, far*.3)+(r*q.x+u*q.y)*s; }
            gl_Position = projectionMatrix*viewMatrix*vec4(p, 1.); }`,
        fragmentShader: `${WITCH} varying vec2 q; varying vec3 k; varying float foe;
          void main(){ if(k.z < .003) discard; vec3 c;
            if(k.y < .5){ float x = q.x*k.x, y = q.y-x*.34+.10, e = 1.-smoothstep(.55, 1., length(vec2(q.x*1.05, y*(2.1+.7*x)))); c = mix(vec3(1., .16, .02), vec3(1., .62, .26), e*e)*e*7.5; }
            else { float d = length(q); c = vec3(1., .20, .03)*(exp(-d*d*9.)*.42+exp(-d*d*60.)*.9)*(1.-smoothstep(.8, 1., d)); }
            c = mix(witch(c), c.bgr*vec3(2.2, 1.25, 1.1), foe); gl_FragColor = vec4(c*k.z, 1.); }`,
      }),
    );
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 4;
    scene.add(this.mesh);
    this.v = [0, 0]; // 눈을 뜬 정도
    this.after = 0; // 번개가 지나간 뒤 남은 빛
  }
  /** i번째 석상의 머리가 받침에 있을 때로부터 m만큼 옮겨 갔다 */
  carry(i, m) {
    const a = this.geo.attributes,
      v = new THREE.Vector3();
    for (let k = i * 4; k < i * 4 + 4; k++) {
      v.fromArray(this.rest.aAt, k * 3)
        .applyMatrix4(m)
        .toArray(a.aAt.array, k * 3);
      for (const n of ['aF', 'aR'])
        v.fromArray(this.rest[n], k * 3)
          .transformDirection(m)
          .toArray(a[n].array, k * 3);
    }
    for (const n in this.rest) a[n].needsUpdate = true;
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
