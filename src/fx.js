import * as THREE from 'three';
import { magicU, WITCH } from './magic.js';
import { stormU, STORM } from './storm.js';
const rnd = (a, b) => a + Math.random() * (b - a);

/** 불티: 움직이는 쪽으로 길게 늘어난다. hue 0 불, 1 푸른 번개, 2 녹색 마법. 앞 AMB개는 공중에 떠다닌다 */
export class Sparks {
  constructor(scene, n = 1100, amb = 150) {
    this.n = n;
    this.amb = amb;
    this.next = amb;
    this.p = new Float32Array(n * 3);
    this.v = new Float32Array(n * 3);
    this.i = new Float32Array(n * 2);
    this.life = new Float32Array(n);
    this.max = new Float32Array(n);
    this.g = new Float32Array(n);
    this.pull = new Uint8Array(n);
    this.fresh = true;
    const g = (this.geo = new THREE.InstancedBufferGeometry());
    g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0], 3));
    g.setIndex([0, 1, 2, 0, 2, 3]);
    g.setAttribute('p', new THREE.InstancedBufferAttribute(this.p, 3));
    g.setAttribute('v', new THREE.InstancedBufferAttribute(this.v, 3));
    g.setAttribute('i', new THREE.InstancedBufferAttribute(this.i, 2));
    g.instanceCount = n;
    const m = (this.mesh = new THREE.Mesh(
      g,
      new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        side: THREE.DoubleSide,
        blending: THREE.AdditiveBlending,
        uniforms: { px: { value: 0.001 }, ...magicU },
        vertexShader: `attribute vec3 p, v; attribute vec2 i; uniform float px; uniform vec4 uDawn; varying vec2 u; varying vec2 k; void main(){ k = i; k.x *= min(1., uDawn.y*3.)*smoothstep(uDawn.x-3., uDawn.x+3., p.z); u = position.xy; if(k.x <= .001){ gl_Position = vec4(2., 2., 2., 1.); return; } vec4 a = modelViewMatrix*vec4(p, 1.), b = modelViewMatrix*vec4(p-v*.024, 1.); k.x *= smoothstep(.3, 1.1, -a.z); vec2 d = a.xy/-a.z-b.xy/-b.z; float l = length(d); d = l > 1e-5 ? d/l : vec2(0., 1.); float w = max(.0058, -a.z*px*1.1); vec4 q = mix(b, a, position.y); q.xy += vec2(-d.y, d.x)*position.x*w+d*(position.y*2.-1.)*w; gl_Position = projectionMatrix*q; }`,
        fragmentShader: `${WITCH} varying vec2 u, k; void main(){ float e = exp(-u.x*u.x*3.2)*smoothstep(0., .5, u.y)*(1.-smoothstep(.86, 1., u.y)*.5); vec3 f = mix(vec3(1., .16, .02), vec3(1., .37, .085), k.x), c = k.y > 1.5 ? witchBy(f, 1.) : k.y > .5 ? mix(vec3(.08, .30, 1.), vec3(.40, .70, 1.), k.x) : witch(f); gl_FragColor = vec4(c*e*k.x*1.75, 1.); }`,
      }),
    ));
    m.frustumCulled = false;
    scene.add(m);
  }
  add(x, y, z, vx, vy, vz, life, { hue = 0, g = 6.5, pull = 0 } = {}) {
    const k = (this.next = this.next >= this.n - 1 ? this.amb : this.next + 1),
      o = k * 3;
    this.p[o] = x;
    this.p[o + 1] = y;
    this.p[o + 2] = z;
    this.v[o] = vx;
    this.v[o + 1] = vy;
    this.v[o + 2] = vz;
    this.life[k] = this.max[k] = life;
    this.i[k * 2 + 1] = hue;
    this.g[k] = g;
    this.pull[k] = pull;
  }
  /** 바닥에서 솟는 고리 모양 */
  ring(p, n, up, out, o) {
    for (let i = 0; i < n; i++) {
      const a = rnd(0, 6.283),
        r = rnd(0.2, 1) * out;
      this.add(p.x, p.y + 0.03, p.z, Math.cos(a) * r, rnd(0.3, 1) * up, Math.sin(a) * r, rnd(0.5, 1.5), o);
    }
  }
  /** 사방으로 터진다. dir을 주면 그쪽 원뿔로만 */
  burst(p, n, lo, hi, o = {}, dir = null, cone = 0.3) {
    for (let i = 0; i < n; i++) {
      let x, y, z, l;
      do {
        x = rnd(-1, 1);
        y = rnd(-1, 1);
        z = rnd(-1, 1);
        l = Math.hypot(x, y, z);
      } while (l > 1 || l < 0.05);
      x /= l;
      y /= l;
      z /= l;
      if (dir) {
        x = dir.x + x * cone;
        y = dir.y + y * cone;
        z = dir.z + z * cone;
      }
      const s = rnd(lo, hi);
      this.add(p.x, p.y, p.z, x * s, y * s, z * s, rnd(0.35, 1) * (o.life || 1), o);
    }
  }
  step(dt, t, c, to, px) {
    const { p, v, life, max, g, pull, i: I } = this;
    this.mesh.material.uniforms.px.value = px;
    for (let i = 0; i < this.n; i++) {
      const o = i * 3;
      if (i < this.amb) {
        if (life[i] <= 0) {
          p[o] = c.x + rnd(-5, 5);
          p[o + 1] = c.y + rnd(0, 0.4);
          p[o + 2] = c.z + rnd(-6, 6);
          v[o] = rnd(-0.1, 0.1);
          v[o + 1] = rnd(0.12, 0.45);
          v[o + 2] = rnd(-0.1, 0.1);
          max[i] = life[i] = rnd(4, 10);
          if (this.fresh) {
            life[i] *= Math.random();
            p[o + 1] = rnd(0, 3.2);
          }
        }
        p[o] += (v[o] + Math.sin(t * 0.9 + i) * 0.12) * dt;
        p[o + 1] += v[o + 1] * dt;
        p[o + 2] += (v[o + 2] + Math.cos(t * 0.7 + i * 2) * 0.12) * dt;
      } else if (life[i] > 0) {
        if (pull[i] && to) {
          const x = to.x - p[o],
            y = to.y - p[o + 1],
            z = to.z - p[o + 2],
            l = Math.hypot(x, y, z) + 1e-5,
            q = 1 - Math.exp(-7 * dt),
            s = 3.2 / l;
          v[o] += (x * s - (z / l) * 1.6 - v[o]) * q;
          v[o + 1] += (y * s - v[o + 1]) * q;
          v[o + 2] += (z * s + (x / l) * 1.6 - v[o + 2]) * q;
          if (l < 0.07) life[i] = 0;
        } else {
          v[o + 1] -= g[i] * dt;
          const d = Math.exp(-0.9 * dt);
          v[o] *= d;
          v[o + 1] *= d;
          v[o + 2] *= d;
        }
        for (let k = 0; k < 3; k++) p[o + k] += v[o + k] * dt;
        if (p[o + 1] < 0.012) {
          p[o + 1] = 0.012;
          v[o + 1] *= -0.35;
          v[o] *= 0.6;
          v[o + 2] *= 0.6;
        }
      }
      life[i] -= dt;
      const f = Math.max(life[i], 0) / (max[i] || 1);
      I[i * 2] =
        i < this.amb ? Math.sin(Math.min(f, 1) * Math.PI) * (0.3 + 0.25 * Math.sin(t * 7 + i * 3)) : Math.min(1, f * 1.7);
    }
    this.fresh = false;
    for (const k of ['p', 'v', 'i']) this.geo.attributes[k].needsUpdate = true;
  }
}

/** 번개 줄기: 한 점에서 몇 가닥이 갈라지며 몇 장마다 모양이 바뀐다 */
export class Bolts {
  constructor(scene, n = 8, s = 11) {
    this.n = n;
    this.s = s;
    this.t = 0;
    this.len = 0;
    this.tick = 0;
    const c = n * s * 2,
      ix = [];
    this.pos = new Float32Array(c * 3);
    this.a = new Float32Array(c);
    for (let b = 0; b < n; b++)
      for (let i = 0; i < s - 1; i++) {
        const o = (b * s + i) * 2;
        ix.push(o, o + 1, o + 2, o + 1, o + 3, o + 2);
      }
    const g = (this.geo = new THREE.BufferGeometry());
    g.setAttribute('position', new THREE.BufferAttribute(this.pos, 3));
    g.setAttribute('a', new THREE.BufferAttribute(this.a, 1));
    g.setIndex(ix);
    this.mesh = new THREE.Mesh(
      g,
      new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        side: THREE.DoubleSide,
        blending: THREE.AdditiveBlending,
        uniforms: { c: { value: new THREE.Color() } },
        vertexShader:
          'attribute float a; varying float k; void main(){ k = a; gl_Position = projectionMatrix*modelViewMatrix*vec4(position, 1.); }',
        fragmentShader: 'uniform vec3 c; varying float k; void main(){ gl_FragColor = vec4(c*k, 1.); }',
      }),
    );
    this.mesh.frustumCulled = false;
    this.mesh.visible = false;
    scene.add(this.mesh);
  }
  fire(len, sec, hue, down = false) {
    this.t = this.sec = sec;
    this.len = len;
    this.down = down;
    this.tick = 0;
    this.mesh.material.uniforms.c.value.setRGB(
      ...[
        [3.4, 1.35, 0.38],
        [1.0, 2.0, 3.4],
        [0.55, 3.3, 1.05],
      ][hue],
    );
  }
  step(dt, at, cam) {
    this.t -= dt;
    this.mesh.visible = this.t > 0 && !!at;
    if (!this.mesh.visible) return;
    this.tick -= dt;
    if (this.tick > 0) return;
    this.tick = 0.045;
    const f = this.t / this.sec,
      V = (x, y, z) => new THREE.Vector3(x, y, z),
      side = V();
    for (let b = 0; b < this.n; b++) {
      const d = V(rnd(-1, 1), this.down ? rnd(-1, 0.7) : rnd(-0.35, 1.1), rnd(-1, 1))
          .normalize()
          .multiplyScalar((this.len * rnd(0.45, 1)) / (this.s - 1)),
        p = at.clone(),
        on = Math.random() < 0.45 + f * 0.5 ? 1 : 0,
        w = rnd(0.004, 0.009);
      for (let i = 0; i < this.s; i++) {
        const o = (b * this.s + i) * 2,
          k = 1 - i / (this.s - 1);
        side
          .copy(p)
          .sub(cam)
          .cross(d)
          .normalize()
          .multiplyScalar(w * (0.35 + k));
        side
          .clone()
          .add(p)
          .toArray(this.pos, o * 3);
        p.clone()
          .sub(side)
          .toArray(this.pos, o * 3 + 3);
        this.a[o] = this.a[o + 1] = on * (0.25 + 0.75 * k) * (0.3 + 0.7 * f);
        const j = d.length() * 0.85;
        p.add(d).add(V(rnd(-j, j), rnd(-j, j), rnd(-j, j)));
      }
    }
    this.geo.attributes.position.needsUpdate = this.geo.attributes.a.needsUpdate = true;
  }
}

/** 숨결: 가면 틈으로 새는 차가운 김 */
export class Breath {
  constructor(scene, n = 18) {
    this.n = n;
    this.k = 0;
    this.wait = 1.5;
    this.out = 0;
    this.gap = 0;
    this.p = new Float32Array(n * 3);
    this.i = new Float32Array(n * 3);
    this.v = new Float32Array(n * 3);
    this.life = new Float32Array(n);
    const g = (this.geo = new THREE.InstancedBufferGeometry());
    g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3));
    g.setIndex([0, 1, 2, 0, 2, 3]);
    g.setAttribute('p', new THREE.InstancedBufferAttribute(this.p, 3));
    g.setAttribute('i', new THREE.InstancedBufferAttribute(this.i, 3));
    g.instanceCount = n;
    const m = (this.mesh = new THREE.Mesh(
      g,
      new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        vertexShader:
          'attribute vec3 p, i; varying vec2 u; varying vec2 k; void main(){ u = position.xy; k = i.yz; vec4 c = modelViewMatrix*vec4(p, 1.); c.xy += position.xy*i.x; c.z += .05; gl_Position = i.y > 0. ? projectionMatrix*c : vec4(2., 2., 2., 1.); }',
        fragmentShader:
          'varying vec2 u, k; float h(vec2 p){ return fract(sin(dot(p, vec2(41.3, 289.1)))*43758.5453); } float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(h(i), h(i+vec2(1, 0)), f.x), mix(h(i+vec2(0, 1)), h(i+vec2(1, 1)), f.x), f.y); } void main(){ float r = dot(u, u), a = n(u*1.6+k.y)*.6+n(u*3.7+k.y*2.)*.4; a = smoothstep(.30, .85, a)*pow(max(0., 1.-r), 1.6)*k.x; gl_FragColor = vec4(vec3(.060, .070, .085), a*.7); }',
      }),
    ));
    m.frustumCulled = false;
    m.renderOrder = 5;
    scene.add(m);
  }
  /** at 입 자리, d 내쉬는 방향, every 숨 사이 간격(초) */
  step(dt, at, d, every, on) {
    this.wait -= dt;
    if (this.wait <= 0) {
      this.wait = every;
      this.out = on ? 0.75 : 0;
    }
    if (this.out > 0) {
      this.out -= dt;
      this.gap -= dt;
      if (this.gap <= 0) {
        this.gap = 0.085;
        const k = (this.k = (this.k + 1) % this.n),
          o = k * 3;
        this.life[k] = 1;
        this.i[o + 2] = rnd(0, 50);
        for (const [j, a] of ['x', 'y', 'z'].entries()) {
          this.p[o + j] = at[a] + rnd(-0.008, 0.008);
          this.v[o + j] = d[a] * rnd(0.22, 0.34) + rnd(-0.025, 0.025);
        }
      }
    }
    for (let k = 0; k < this.n; k++) {
      const o = k * 3;
      if (this.life[k] <= 0) {
        this.i[o + 1] = 0;
        continue;
      }
      this.life[k] -= dt / 1.7;
      const t = 1 - this.life[k],
        q = Math.exp(-1.9 * dt);
      for (let j = 0; j < 3; j++) {
        this.v[o + j] *= q;
        this.p[o + j] += this.v[o + j] * dt;
      }
      this.p[o + 1] += 0.05 * dt;
      this.i[o] = 0.022 + 0.13 * Math.sqrt(t);
      this.i[o + 1] = Math.min(1, t * 9) * this.life[k] * this.life[k] * 0.34;
    }
    for (const a of ['p', 'i']) this.geo.attributes[a].needsUpdate = true;
  }
}

/** 발밑 먼지: 디딜 때 낮게 퍼진다 */
export class Dust {
  constructor(scene, n = 36) {
    this.n = n;
    this.k = 0;
    this.p = new Float32Array(n * 3);
    this.i = new Float32Array(n * 3);
    this.v = new Float32Array(n * 3);
    this.life = new Float32Array(n);
    this.sz = new Float32Array(n);
    this.al = new Float32Array(n);
    const g = (this.geo = new THREE.InstancedBufferGeometry());
    g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3));
    g.setIndex([0, 1, 2, 0, 2, 3]);
    g.setAttribute('p', new THREE.InstancedBufferAttribute(this.p, 3));
    g.setAttribute('i', new THREE.InstancedBufferAttribute(this.i, 3));
    g.instanceCount = n;
    const m = (this.mesh = new THREE.Mesh(
      g,
      new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        vertexShader:
          'attribute vec3 p, i; varying vec2 u; varying vec2 k; varying float y; void main(){ u = position.xy; k = i.yz; vec4 c = modelViewMatrix*vec4(p, 1.); c.xy += position.xy*i.x*vec2(1., .55); y = p.y+position.y*i.x*.55; gl_Position = i.y > 0. ? projectionMatrix*c : vec4(2., 2., 2., 1.); }',
        fragmentShader:
          'varying vec2 u, k; varying float y; float h(vec2 p){ return fract(sin(dot(p, vec2(41.3, 289.1)))*43758.5453); } float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(h(i), h(i+vec2(1, 0)), f.x), mix(h(i+vec2(0, 1)), h(i+vec2(1, 1)), f.x), f.y); } void main(){ float a = smoothstep(.25, .9, n(u*1.7+k.y)*.6+n(u*4.1+k.y*2.)*.4)*pow(max(0., 1.-dot(u, u)), 1.5)*k.x*smoothstep(0., .07, y); gl_FragColor = vec4(vec3(.062, .046, .034), a); }',
      }),
    ));
    m.frustumCulled = false;
    m.renderOrder = 4;
    scene.add(m);
  }
  add(x, y, z, vx, vy, vz, size, alpha) {
    const k = (this.k = (this.k + 1) % this.n),
      o = k * 3;
    this.life[k] = 1;
    this.sz[k] = size;
    this.al[k] = alpha;
    this.i[o + 2] = rnd(0, 50);
    this.p[o] = x;
    this.p[o + 1] = y;
    this.p[o + 2] = z;
    this.v[o] = vx;
    this.v[o + 1] = vy;
    this.v[o + 2] = vz;
  }
  /** 한 발 디딤. power 1 걷기, 2 뛰기, 4 내려찍기 */
  step1(p, y, power) {
    for (let i = 0, n = Math.round(3 + power * 1.5); i < n; i++) {
      const a = rnd(0, 6.283),
        r = rnd(0.15, 0.5) * (0.5 + 0.4 * power);
      this.add(
        p.x + Math.cos(a) * 0.07,
        y + 0.035,
        p.z + Math.sin(a) * 0.07,
        Math.cos(a) * r,
        rnd(0.03, 0.14),
        Math.sin(a) * r,
        rnd(0.12, 0.2) * (0.8 + 0.25 * power),
        Math.min(0.7, 0.3 + 0.14 * power),
      );
    }
  }
  step(dt) {
    for (let k = 0; k < this.n; k++) {
      const o = k * 3;
      if (this.life[k] <= 0) {
        this.i[o + 1] = 0;
        continue;
      }
      this.life[k] -= dt / 1.5;
      const t = 1 - this.life[k],
        q = Math.exp(-3.2 * dt);
      for (let j = 0; j < 3; j++) {
        this.v[o + j] *= q;
        this.p[o + j] += this.v[o + j] * dt;
      }
      this.i[o] = this.sz[k] * (0.5 + 2.1 * Math.sqrt(t));
      this.i[o + 1] = Math.max(1e-4, Math.min(1, t * 12) * this.life[k] * this.life[k] * this.al[k]);
    }
    for (const a of ['p', 'i']) this.geo.attributes[a].needsUpdate = true;
  }
}

/** 바닥에 깔린 안개: 얇은 세 겹. 지나가면 갈라지고, 화로 가까이는 붉게 물든다 */
export class Mist {
  constructor(scene, tx, fires) {
    this.u = {
      uTx: { value: tx },
      uT: { value: 0 },
      uHero: { value: new THREE.Vector3() },
      uWake: { value: new THREE.Vector3() },
      uFire: { value: fires },
      ...magicU,
      ...stormU,
    };
    const g = new THREE.InstancedBufferGeometry(),
      S = 13;
    g.setAttribute('position', new THREE.Float32BufferAttribute([-S, 0, -S, S, 0, -S, S, 0, S, -S, 0, S], 3));
    g.setIndex([0, 2, 1, 0, 3, 2]);
    g.setAttribute('h', new THREE.InstancedBufferAttribute(new Float32Array([0.05, 0.15, 0.27]), 1));
    g.instanceCount = 3;
    const m = (this.mesh = new THREE.Mesh(
      g,
      new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        side: THREE.DoubleSide,
        uniforms: this.u,
        vertexShader:
          'attribute float h; uniform vec3 uHero; varying vec3 w; varying float k; void main(){ k = h; w = vec3(position.x+uHero.x*.0, h, position.z+uHero.z); gl_Position = projectionMatrix*viewMatrix*vec4(w, 1.); }',
        fragmentShader: `${WITCH} ${STORM} uniform sampler2D uTx; uniform float uT; uniform vec3 uHero, uWake, uFire[4]; varying vec3 w; varying float k;
      void main(){ vec2 d = w.xz-uHero.xz, b = w.xz-uWake.xz; float r = length(d), near = exp(-r*r*1.3), wake = exp(-dot(b, b)*.9); vec2 q = w.xz+vec2(-d.y, d.x)*near*1.2+normalize(b+1e-4)*wake*.5; float a = texture2D(uTx, q*.075+vec2(uT*.011, uT*.006)+k*3.1).g*.62+texture2D(uTx, q*.21-vec2(uT*.017, -uT*.012)+k*7.).g*.38; a = smoothstep(.36, .86, a);
        a *= (1.-.80*exp(-r*r*3.2))*(1.-.45*wake)*smoothstep(12.5, 5., r)*smoothstep(.5, 2.2, distance(w, cameraPosition))*mix(1., .55, k*3.); vec3 c = vec3(.030, .041, .054); if(uSky.x > .003 && a > .01) c += SKYC*uSky.x*(.10+.62*panes(w, uSkyL, .35)); for(int i = 0; i < 4; i++){ vec2 f = w.xz-uFire[i].xz; c += witch(vec3(.17, .055, .013))*exp(-dot(f, f)*.55); } c += vec3(.004, .085, .026)*uMg*exp(-r*r*.16); gl_FragColor = vec4(c*dawn(w.z), a*.42); }`,
      }),
    ));
    m.frustumCulled = false;
    m.renderOrder = 3;
    scene.add(m);
  }
  step(dt, t, hero) {
    this.u.uT.value = t;
    this.u.uHero.value.copy(hero);
    this.u.uWake.value.lerp(hero, 1 - Math.exp(-1.3 * dt));
  }
}

const TR = 48; // 궤적을 이루는 마디 수
/** 베기 궤적: 지팡이가 지나간 자리에 남는 불 */
export class Trail {
  constructor(scene) {
    const g = new THREE.BufferGeometry(),
      ix = [];
    this.at = new Float32Array(TR * 6);
    this.power = new Float32Array(TR * 2);
    this.past = [];
    for (let i = 0; i < TR - 1; i++) ix.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2);
    g.setIndex(ix);
    g.setAttribute('position', new THREE.BufferAttribute(this.at, 3));
    g.setAttribute('a', new THREE.BufferAttribute(this.power, 1));
    this.mesh = new THREE.Mesh(
      g,
      new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        side: THREE.DoubleSide,
        blending: THREE.AdditiveBlending,
        uniforms: { ...magicU },
        vertexShader:
          'attribute float a; varying float vA; void main(){ vA = a; gl_Position = projectionMatrix*modelViewMatrix*vec4(position, 1.); }',
        fragmentShader:
          WITCH +
          'varying float vA; void main(){ float k = clamp(vA, 0., 1.); gl_FragColor = vec4(witch(mix(vec3(1., .08, .01), vec3(1., .52, .18), k*k))*(k*k*k*.9+pow(k, 14.)*3.2), 1.); }',
      }),
    );
    this.mesh.frustumCulled = false;
    scene.add(this.mesh);
  }
  /** a에서 b까지가 지금 지팡이의 자리, k는 휘두르는 세기, t는 지금 시각 */
  step(a, b, k, t) {
    const { past, at, power } = this,
      { attributes } = this.mesh.geometry;
    past.unshift([a.clone(), b.clone(), k, t]);
    if (past.length > TR) past.pop();
    for (let i = 0; i < TR; i++) {
      const h = past[Math.min(i, past.length - 1)];
      h[0].toArray(at, i * 6);
      h[1].toArray(at, i * 6 + 3);
      power[i * 2] = 0;
      power[i * 2 + 1] = h[2] * Math.pow(Math.max(0, 1 - (t - h[3]) / 0.26), 1.5);
    }
    attributes.position.needsUpdate = attributes.a.needsUpdate = true;
  }
  cut() {
    this.past.length = 0;
  }
}
