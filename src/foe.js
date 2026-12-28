// 왕좌 양옆 석상: 잠들어 서 있다가 깨어나 받침에서 내려와 싸우고, 금이 가다 조각나 무너진다.
// 몸은 주인의 형상을 돌로 깎은 것이라 뼈대와 동작을 함께 쓴다. 자료는 tools/web/step6_foe.*가 만든다
import * as THREE from 'three';
import { Motion } from './motion.js';
import { WITCH, magicU } from './magic.js';
import { STORM, stormU } from './storm.js';
import { skinU } from './skin.js';
import { AT } from './statue.js';
import { triangle } from './warm.js';

const { clamp, damp, smoothstep, lerp } = THREE.MathUtils,
  V3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z),
  rnd = (a, b) => a + Math.random() * (b - a),
  wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const SIZE = 1.92, // 주인의 1.92배, 약 4 m
  STAND = 1.2, // 받침 높이
  TILT = THREE.MathUtils.degToRad(20), // 홀 가운데 쪽으로 튼 각
  BODY = 0.85, // 부딪히는 반지름
  STRIDE = 1.38 * SIZE, // 걷기 한 주기에 나아가는 거리
  COLD = [0.35, 0.66, 1];
/** 석상이 쓰는 동작. rate 빠르기(돌이라 느리다), hit 맞는 때, reach 닿는 거리와 각도, end 끝내는 때 */
const ACTS = {
  베기: { rate: 0.7, hit: [0.733, 1.6], reach: [3.7, 1.05], end: 2.5 },
  내려찍기: { rate: 0.66, hit: [1.3], reach: [3.5, 1.2], end: 2.6 },
  겨누기: { rate: 0.75, hit: [1.033], reach: [17, 0.35], end: 1.95, far: true },
};

/** foe.bin을 푼다. 묶는 쪽은 tools/web/step6_foe.py */
export function unpackFoe(buf) {
  const len = new DataView(buf).getUint32(0, true),
    J = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, len))),
    B = new Uint8Array(buf, 4 + len),
    n = J.points,
    m = J.faces * 3,
    p = new Float32Array(n * 3),
    ix = new Uint16Array(m);
  let o = 0;
  for (let c = 0; c < 3; c++)
    for (let i = 0, v = 0; i < n; i++) {
      const k = c * n + i,
        z = B[k] | (B[k + 3 * n] << 8);
      v += (z >>> 1) ^ -(z & 1);
      p[i * 3 + c] = J.min[c] + v * J.step;
    }
  o += 6 * n;
  for (let i = 0, top = -1; i < m; i++) {
    const v = top + 1 - (B[o + i] | (B[o + m + i] << 8));
    ix[i] = v;
    if (v > top) top = v;
  }
  o += 2 * m;
  const take = (size, Type = Uint8Array) => {
    const a = new Type(n * size);
    for (let c = 0; c < size; c++) for (let i = 0; i < n; i++) a[i * size + c] = B[o++];
    return a;
  };
  const at = (a, size, norm = false) => new THREE.BufferAttribute(a, size, norm),
    base = {
      position: at(p, 3),
      normal: at(take(3, Int8Array), 3, true),
      skinIndex: at(take(4), 4),
      skinWeight: at(take(4), 4, true),
      aAo: at(take(1), 1, true),
      aPiece: at(take(1), 1),
      aEdge: at(take(1), 1, true),
    },
    geometry = [0, 1].map(() => {
      const g = new THREE.BufferGeometry();
      for (const k in base) g.setAttribute(k, base[k]);
      g.setAttribute('aLit', at(take(3), 3, true)); // 받침에 서 있을 때의 구운 빛은 양쪽이 다르다
      g.setIndex(at(ix, 1));
      return g;
    });
  return {
    geometry,
    seeds: J.seeds.map((s) => V3(...s)),
    main: J.bones,
    loose: J.loose,
    flat: J.flat.map((s) => V3(...s)),
    thin: J.thin,
  };
}

// ───────── 돌 재질: 잠들어 있을 때는 구운 빛 그대로, 깨어나면 방의 불빛을 받는다
const VERT = (n) => `#include <common>
attribute float aAo, aPiece, aEdge; attribute vec3 aLit; uniform vec4 uPq[${n}], uPt[${n}]; varying vec3 vRp, vRn, vLit, vWq, vWn, vK;
vec3 turnBy(vec4 q, vec3 v){ return v+2.*cross(q.xyz, cross(q.xyz, v)+q.w*v); }`;
const MOVE = `#include <skinning_vertex>
{ int i = int(aPiece+.5); transformed = turnBy(uPq[i], transformed)+uPt[i].xyz; if(uPt[i].w < .5) transformed = vec3(0., -60., 0.); vRp = position; vRn = normal; vLit = aLit; vK = vec3(aAo, aEdge*.1-.02, uPt[i].w-1.); }`;
const FRAG = `#include <common>
varying vec3 vRp, vRn, vLit, vWq, vWn, vK; uniform sampler2D uTx; uniform vec4 uFace; uniform vec3 uTint; uniform float uWake, uHeat; ${WITCH} ${STORM}
vec4 tri(vec3 p, float s){ vec3 n = abs(vRn), x = dFdx(p)*s, y = dFdy(p)*s; p *= s; return n.z >= n.x && n.z >= n.y ? textureGrad(uTx, p.xy, x.xy, y.xy) : n.x >= n.y ? textureGrad(uTx, p.zy, x.zy, y.zy) : textureGrad(uTx, p.xz, x.xz, y.xz); }
vec3 eyeLight(){ vec3 d = vWq-uFace.xyz; return uTint*uFace.w*exp(-dot(d, d)*26.); }
vec3 asleep(float n){ vec3 c = pow(vLit, vec3(3.5))*6.8*(.30+1.4*n*n+.35*n)+vec3(.0040, .0062, .0088)*(.45+1.1*n); c = witch(c)*dawn(vWq.z);
  if(uSky.x > .003){ vec3 N = normalize(vWn)*(gl_FrontFacing ? 1. : -1.); float k = dot(N, uSkyL); if(k > .02) k *= panes(vWq+N*.03, uSkyL, .09); c += pow(vLit, vec3(1.6))*(.7+.6*n)*SKYC*uSky.x*(.20+5.5*max(k, 0.)); }
  return c+pow(vLit, vec3(1.4))*eyeLight()*.9; }`;
const GRAIN = `vec4 ga = tri(vRp, 1.9), gb = tri(vRp, 6.5); float gn = ga.g*.5+gb.g*.3+gb.a*.2;`;
function materials(pieces, uniforms) {
  const wire = (m, key, frag) => {
    m.customProgramCacheKey = () => key + pieces;
    m.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, magicU, stormU, { uTx: skinU.uTx }, uniforms);
      s.vertexShader = s.vertexShader
        .replace('#include <common>', VERT(pieces))
        .replace(
          '#include <skinnormal_vertex>',
          '#include <skinnormal_vertex>\nobjectNormal = turnBy(uPq[int(aPiece+.5)], objectNormal);',
        )
        .replace('#include <skinning_vertex>', MOVE)
        .replace(
          '#include <project_vertex>',
          '#include <project_vertex>\nvWq = (modelMatrix*vec4(transformed, 1.)).xyz; vWn = mat3(modelMatrix)*objectNormal;',
        );
      s.fragmentShader = frag(s.fragmentShader.replace('#include <common>', FRAG));
    };
    return m;
  };
  const sleep = wire(new THREE.MeshBasicMaterial({ side: THREE.DoubleSide }), 'foe-sleep', (f) =>
    f.replace('#include <map_fragment>', GRAIN + ' diffuseColor.rgb = asleep(gn);'),
  );
  const awake = wire(new THREE.MeshStandardMaterial({ roughness: 0.9, metalness: 0, side: THREE.DoubleSide }), 'foe-awake', (f) =>
    f
      .replace(
        '#include <map_fragment>',
        `${GRAIN} float ed = abs(vK.y+(ga.g-.5)*.010+(gb.a-.5)*.004), cut = vK.z*smoothstep(.0075, .0015, ed), core = vK.z*smoothstep(.0034, .0, ed)*smoothstep(.25, .7, gb.g*.6+ga.a*.4), top = smoothstep(.2, .9, normalize(vWn).y);
          diffuseColor.rgb = mix(vec3(.100, .101, .104), vec3(.150, .146, .138), top*gb.g)*(.62+.72*gn)*mix(.45, 1., vK.x)*(1.-.88*cut)*(gl_FrontFacing ? 1. : .55);`,
      )
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = .80+.18*gn;')
      .replace(
        '#include <normal_fragment_maps>',
        `{ float h = ga.g*.0075+gb.g*.0022-cut*.006; vec3 X = dFdx(-vViewPosition), Y = dFdy(-vViewPosition), R1 = cross(Y, normal), R2 = cross(normal, X); float t = dot(X, R1)*faceDirection, m = .7*max(length(X), length(Y)); vec2 g = clamp(vec2(dFdx(h), dFdy(h)), -m, m); normal = normalize(abs(t)*normal-sign(t)*(g.x*R1+g.y*R2)); }`,
      )
      .replace(
        '#include <emissivemap_fragment>',
        'totalEmissiveRadiance += uTint*(core*uHeat*2.6+cut*uHeat*.16)+diffuseColor.rgb*eyeLight()*1.5;',
      )
      .replace(
        '#include <lights_fragment_end>',
        '#include <lights_fragment_end>\n{ float o = mix(.22, 1., smoothstep(.1, .8, vK.x)); reflectedLight.directDiffuse *= o; reflectedLight.directSpecular *= o*.6; reflectedLight.indirectDiffuse *= vK.x; reflectedLight.indirectSpecular *= vK.x*.5; }',
      )
      .replace(
        '#include <opaque_fragment>',
        'if(uWake < .999) outgoingLight = mix(asleep(gn), outgoingLight, uWake);\n#include <opaque_fragment>',
      ),
  );
  return { sleep, awake };
}

/** 자료를 받는 동안 돌 재질을 미리 준비할 대역(body.js의 bodyDoubles와 같다). 조각의 수가 foe.bin과 같아야 그대로 쓴다 */
export function foeDoubles(pieces = 36) {
  const g = triangle({
      ...{
        position: [Float32Array, 3],
        normal: [Int8Array, 3, true],
        skinIndex: [Uint8Array, 4],
        skinWeight: [Uint8Array, 4, true],
      },
      ...{ aAo: [Uint8Array, 1, true], aPiece: [Uint8Array, 1], aEdge: [Uint8Array, 1, true], aLit: [Uint8Array, 3, true] },
    }),
    group = new THREE.Group(),
    skeleton = new THREE.Skeleton([new THREE.Bone()]),
    list = () => ({ value: Array.from({ length: pieces }, () => new THREE.Vector4()) });
  for (const m of Object.values(
    materials(pieces, {
      ...{ uPq: list(), uPt: list(), uFace: { value: new THREE.Vector4() }, uTint: { value: new THREE.Color() } },
      ...{ uWake: { value: 0 }, uHeat: { value: 0 } },
    }),
  )) {
    const o = new THREE.SkinnedMesh(g, m);
    o.bind(skeleton, new THREE.Matrix4());
    group.add(o);
  }
  return group;
}

/** 튀는 돌조각. 바닥에 굴러 멈췄다가 천천히 가라앉는다 */
export class Rubble {
  constructor(scene, n = 90) {
    const g = new THREE.IcosahedronGeometry(1, 0),
      p = g.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const [x, y, z] = [p.getX(i), p.getY(i), p.getZ(i)],
        k = 0.65 + 0.5 * Math.abs(Math.sin(x * 4.7 + y * 6.1 + z * 3.3));
      p.setXYZ(i, x * k, y * k * 0.7, z * k * 0.85);
    }
    g.computeVertexNormals();
    this.mesh = new THREE.InstancedMesh(
      g,
      new THREE.MeshStandardMaterial({ color: 0x55565a, roughness: 0.92, metalness: 0, flatShading: true }),
      n,
    );
    this.mesh.frustumCulled = false;
    this.mesh.visible = false;
    scene.add(this.mesh);
    this.list = Array.from({ length: n }, () => ({ life: 0, p: V3(), v: V3(), q: new THREE.Quaternion(), w: V3(), s: 0.05 }));
    this.k = 0;
    this.o = new THREE.Object3D();
    this.q = new THREE.Quaternion();
    this.clear();
  }
  burst(at, n, power, dir, big = 0.07) {
    for (let i = 0; i < n; i++) {
      const c = this.list[(this.k = (this.k + 1) % this.list.length)];
      c.life = rnd(7, 11);
      c.p.copy(at).add(V3(rnd(-0.2, 0.2), rnd(-0.2, 0.2), rnd(-0.2, 0.2)));
      c.v.set(rnd(-1, 1), rnd(-0.1, 1.2), rnd(-1, 1)).multiplyScalar(power);
      if (dir) c.v.addScaledVector(dir, power * rnd(0.4, 1.4));
      c.w.set(rnd(-9, 9), rnd(-9, 9), rnd(-9, 9));
      c.s = big * (0.3 + 1.1 * Math.random() ** 2.4);
    }
  }
  clear() {
    this.o.matrix.makeScale(0, 0, 0);
    this.list.forEach((c, i) => {
      c.life = 0;
      this.mesh.setMatrixAt(i, this.o.matrix); // 남겨 두면 다음에 조각이 튈 때 함께 보인다
    });
    this.mesh.instanceMatrix.needsUpdate = true;
    this.mesh.visible = false;
  }
  step(dt) {
    let live = false;
    this.list.forEach((c, i) => {
      if (c.life <= 0) return;
      c.life -= dt;
      live = true;
      const floor = c.s * 0.45 - 1.3 * c.s * smoothstep(1 - c.life, 0, 1);
      c.v.y -= 9.8 * dt;
      c.p.addScaledVector(c.v, dt);
      if (c.p.y < floor) {
        c.p.y = floor;
        const hard = -c.v.y;
        c.v.y = hard > 0.6 ? hard * 0.28 : 0;
        const f = Math.exp(-(hard > 0.6 ? 2 : 7) * dt * 6);
        c.v.x *= f;
        c.v.z *= f;
        c.w.multiplyScalar(f);
      }
      const a = c.w.length() * dt;
      if (a > 1e-4) c.q.premultiply(this.q.setFromAxisAngle(this.o.position.copy(c.w).normalize(), a));
      this.o.position.copy(c.p);
      this.o.quaternion.copy(c.q);
      this.o.scale.setScalar(c.life > 0 ? c.s : 0);
      this.o.updateMatrix();
      this.mesh.setMatrixAt(i, this.o.matrix);
    });
    this.mesh.visible = live;
    if (live) this.mesh.instanceMatrix.needsUpdate = true;
  }
}

/** 석상 하나. app은 main.js가 넘겨주는 방과 주인, 효과들 */
export class Foe {
  constructor(app, kit, i) {
    Object.assign(this, { app, kit, i, side: i ? 1 : -1 });
    const { seeds } = kit,
      n = seeds.length;
    this.root = new THREE.Group();
    const hips = app.bones[0].clone(true),
      by = {};
    hips.traverse((b) => (by[b.name] = b));
    this.bones = app.bones.map((b) => by[b.name]);
    this.by = by;
    this.uPq = Array.from({ length: n }, () => new THREE.Vector4(0, 0, 0, 1));
    this.uPt = Array.from({ length: n }, () => new THREE.Vector4(0, 0, 0, 1));
    this.u = {
      uPq: { value: this.uPq },
      uPt: { value: this.uPt },
      uFace: { value: new THREE.Vector4() },
      uTint: { value: new THREE.Color(1, 0.26, 0.05) },
      uWake: { value: 0 },
      uHeat: { value: 0 },
    };
    this.mats = materials(n, this.u);
    this.mesh = new THREE.SkinnedMesh(kit.geometry[i], this.mats.sleep);
    this.mesh.boundingSphere = new THREE.Sphere(V3(0, 1.05, 0), 1.9);
    const skeleton = new THREE.Skeleton(this.bones, app.inverses);
    this.root.add(hips, this.mesh);
    this.mesh.bind(skeleton, new THREE.Matrix4());
    app.patchSkeleton(skeleton, this.mesh);
    const update = skeleton.update;
    skeleton.update = () => {
      if (!this.still || this.mode !== 'sleep') update.call(skeleton);
      this.still = this.mode === 'sleep'; // 잠든 동안에는 자세가 바뀌지 않는다
    };
    app.scene.add(this.root);
    this.motion = new Motion({ clips: app.clips, bones: this.bones, nw: app.nw });
    this.pieces = seeds.map(() => ({
      c: V3(),
      d: V3(),
      v: V3(),
      q: new THREE.Quaternion(),
      w: V3(),
      crack: 0,
      to: 0,
      gone: false,
    }));
    this.tip = V3();
    this.chest = V3();
    this.face = new THREE.Matrix4();
    this.home();
    this.asleep = this.by.Head.matrixWorld.clone().invert();
    const sn = Math.sin(TILT),
      cs = Math.cos(TILT);
    this.eye = AT[i].clone().add(V3(this.side * (0.07 * cs - 0.68 * sn), 0, 0.68 * cs + 0.07 * sn)); // 두 눈 사이
  }
  /** 받침 위 제자리에 잠든다 */
  home() {
    const { root } = this;
    root.position.set(this.side * 4.15, STAND, -27.75);
    this.head = -this.side * TILT;
    root.rotation.set(0, this.head, 0);
    root.scale.set(-this.side * SIZE, SIZE, SIZE);
    Object.assign(this, {
      mode: 'sleep',
      t: 0,
      hp: 100,
      v: 0,
      turn: 0,
      phase: 0,
      idle: 0,
      w: 0,
      cool: 0,
      quiet: 9, // 때리고 난 뒤로 흐른 시간
      poise: 0,
      freeze: 0,
      away: 0,
      drops: 0,
      landed: false,
      a: null,
    });
    this.mesh.frustumCulled = true;
    this.motion.cut();
    this.motion.key = null;
    this.motion.write(this.motion.eval({ 서있기: [1, 0] }, this.motion.out));
    root.updateMatrixWorld(true);
    this.mesh.material = this.mats.sleep;
    this.still = false;
    this.u.uWake.value = this.u.uHeat.value = 0;
    this.pieces.forEach((p, k) => {
      Object.assign(p, { crack: 0, to: 0, gone: false });
      this.uPq[k].set(0, 0, 0, 1);
      this.uPt[k].set(0, 0, 0, 1);
    });
  }
  get up() {
    return this.mode !== 'sleep' && this.mode !== 'ruin' && this.mode !== 'mend';
  }
  /** 때리고 맞을 수 있는가 */
  get fights() {
    return this.mode === 'hunt' || this.mode === 'act' || this.mode === 'stun';
  }
  to(mode) {
    this.mode = mode;
    this.t = 0;
  }
  play(n, t, rate, key, blend, dt) {
    this.motion.write(this.motion.step({ W: { [n]: [1, t, rate] } }, key, dt, blend));
  }
  wake() {
    this.to('wake');
    this.mesh.material = this.mats.awake;
    const { sound, storm } = this.app;
    sound('돌갈림', { gain: 1.1 });
    sound('먼천둥', { gain: 0.5, rate: 0.7, delay: 0.2 });
    storm?.flash?.([[0.05, 0.7]], { bolt: 0.6 });
  }
  step(dt) {
    if (this.mode === 'sleep') return;
    if (this.freeze > 0) {
      this.freeze -= dt;
      dt *= 0.06;
    }
    this.t += dt;
    this[this.mode + '_'](dt);
    if (this.mode === 'sleep') return;
    const { root, u, app } = this;
    if (this.mode !== 'ruin') {
      root.rotation.y = this.head;
      root.updateMatrixWorld(true);
    }
    this.tip.copy(app.tipL).applyMatrix4(this.by.HandR.matrixWorld);
    this.chest.set(0, 0.1, 0.1).applyMatrix4(this.by.Chest.matrixWorld);
    this.face.multiplyMatrices(this.by.Head.matrixWorld, this.asleep);
    this.pieces.forEach((p, k) => {
      if (p.crack !== p.to) p.crack = Math.abs(p.to - p.crack) < 0.01 ? p.to : damp(p.crack, p.to, 9, dt);
      this.uPt[k].w = p.gone ? 0 : 1 + p.crack;
    });
    const hot =
      { buckle: 1.4 + 2.2 * this.t, ruin: 2.4 * Math.exp(-0.9 * this.t), mend: 0 }[this.mode] ?? 0.75 + 0.9 * (1 - this.hp / 100);
    u.uHeat.value = damp(u.uHeat.value, hot * (0.85 + 0.15 * Math.sin(app.S.t * 9 + this.i)), 6, dt);
  }
  // ───────── 상태마다 하는 일
  wake_(dt) {
    const { app, root, u } = this,
      t = this.t;
    u.uWake.value = smoothstep(t, 0.1, 1.5);
    const k = Math.min(t * 1.4, 1) * (t < 2 ? 1 : 0) * 0.008;
    root.position.set(this.side * 4.15 + rnd(-k, k), STAND, -27.75 + rnd(-k, k));
    this.idle += dt * smoothstep(t, 1, 2.4);
    this.play('서있기', this.idle, 1, 'ground', 0.5, dt);
    if (Math.random() < dt * 34 * (1 - smoothstep(t, 1.4, 2.2))) {
      const p = this.pick(V3());
      app.dust.add(p.x, p.y, p.z, rnd(-0.1, 0.1), rnd(-0.7, -0.2), rnd(-0.1, 0.1), rnd(0.12, 0.3), 0.5);
      if (Math.random() < 0.6) app.rubble.burst(p, 1, 0.25, null, 0.035);
    }
    if (t < 2) app.shake(0.22 * Math.min(t, 1), root.position);
    if (t > 2.35) {
      this.to('leap');
      app.sound('천', { gain: 1.2, rate: 0.5, delay: 0.1 });
    }
  }
  /** 계단과 화로를 넘어 홀 가운데 길로 뛰어내린다 */
  leap_(dt) {
    const { root, app } = this,
      D = 0.95,
      k = Math.min(this.t / D, 1),
      R = 0.72,
      c = 1.13 - D * R + this.t * R;
    root.position.set(
      lerp(this.side * 4.15, this.side * 1.5, k),
      STAND * (1 - k * k) + 3.4 * k * (1 - k),
      lerp(-27.75, -22.1, k),
    );
    this.head = lerp(-this.side * TILT, 0, k);
    this.play('피격무릎', c, R, 'leap', 0.35, dt);
    if (k === 1 && !this.landed) {
      this.landed = true;
      this.pound(root.position, 1.6);
      app.sound('내려찍기', { gain: 1.1, rate: 0.66 });
      app.rubble.burst(root.position, 14, 1.6, null, 0.09);
    }
    if (c > 2.75) {
      this.landed = false;
      this.cool = 0.5;
      this.to('hunt');
    }
  }
  hunt_(dt) {
    const { app, root } = this,
      h = app.hero.position,
      dx = h.x - root.position.x,
      dz = h.z - root.position.z,
      d = Math.hypot(dx, dz),
      mine = app.may(this), // 다른 석상이 때리는 동안에는 한 걸음 물러서서 기다린다
      near = mine ? 3 : 4.3,
      way = Math.atan2(dx, dz) + app.around(root.position, dx / d, dz / d, BODY, d) + app.apart(this), // 기둥과 화로를 비껴간다
      off = wrap(way - this.head);
    this.turn = damp(this.turn, clamp(off * 2.4, -1.35, 1.35), 5, dt);
    this.head = wrap(this.head + this.turn * dt);
    const go = d > near && Math.abs(off) < 0.9 ? Math.min(1.65, (d - near + 0.3) * 1.3) : 0;
    this.quiet += dt;
    this.v += clamp(go - this.v, -2.4 * dt, 1.5 * dt);
    root.position.x += Math.sin(this.head) * this.v * dt;
    root.position.z += Math.cos(this.head) * this.v * dt;
    app.collide(root.position, BODY);
    this.w = damp(
      this.w,
      Math.max(clamp(this.v / 1.1, 0, 1), this.v < 0.3 ? 0.55 * clamp(Math.abs(this.turn) / 0.8, 0, 1) : 0),
      7,
      dt,
    );
    const was = this.phase,
      beat = Math.max(this.v, 0.95 * this.w) / STRIDE;
    this.phase = (this.phase + beat * dt) % 1;
    this.idle += dt;
    const len = app.dur('걷기');
    this.motion.write(
      this.motion.step(
        { W: { 서있기: [1 - this.w, this.idle, 1], 걷기: [this.w, this.phase * len, beat * len] } },
        'ground',
        dt,
        0.55,
      ),
    );
    if (this.w > 0.3)
      app.contact().forEach((c, i) => {
        if (was <= this.phase ? c > was && c <= this.phase : c > was || c <= this.phase) {
          const f = this.by[i ? 'FootR' : 'FootL'].getWorldPosition(V3());
          app.dust.step1(f, 0, 2.6);
          app.sound('발' + (1 + i + 2 * (Math.random() < 0.5)), { gain: 1.25 * this.near(), rate: 0.55 });
          app.sound('짚음', { gain: 0.55 * this.near(), rate: 0.62 });
          app.shake(0.3 * this.w, f);
        }
      });
    this.away = d > 24 ? this.away + dt : 0;
    if (this.away > 7) return this.retire();
    this.cool -= dt;
    if (this.cool > 0 || !mine) return;
    if (d < 3.7 && Math.abs(off) < 0.6) this.start(Math.random() < (this.last === '베기' ? 0.35 : 0.65) ? '베기' : '내려찍기');
    else if (d > 6.5 && d < 17 && Math.abs(off) < 0.2) {
      if (Math.random() < 0.5) this.start('겨누기');
      else this.cool = 1.6; // 더 다가간다
    }
  }
  start(n) {
    const A = ACTS[n];
    this.last = n;
    this.a = {
      ...A,
      n,
      c: this.app.clips[n].span?.[0] ?? 0,
      id: (this.id = (this.id || 0) + 1),
      warned: A.hit.map(() => false),
      done: A.hit.map(() => false),
    };
    this.v = 0;
    this.to('act');
    this.app.sound('돌갈림', { gain: 0.45 * this.near(), rate: 1.7 });
  }
  act_(dt) {
    const { app, a, root } = this,
      h = app.hero.position,
      dx = h.x - root.position.x,
      dz = h.z - root.position.z,
      d = Math.hypot(dx, dz),
      off = wrap(Math.atan2(dx, dz) - this.head);
    a.c += dt * a.rate;
    if (a.c < a.hit.at(-1) - 0.2) this.head = wrap(this.head + clamp(off * 3, -0.95, 0.95) * dt); // 휘두르는 동안에도 천천히 따라 돈다
    this.play(a.n, a.c, a.rate, a.n + a.id, 0.5, dt);
    root.rotation.y = this.head;
    root.updateMatrixWorld(true);
    a.hit.forEach((t, k) => {
      const lead = (a.far ? 0.4 : 0.22) * a.rate; // 주인의 맞는 동작이 이만큼 먼저 시작해야 닿는 순간이 맞는다
      if (!a.warned[k] && a.c > t - (a.far ? 0 : lead)) {
        a.warned[k] = true;
        if (d < a.reach[0] && Math.abs(off) < a.reach[1]) app.hurt(this, a);
      }
      if (!a.done[k] && a.c > t) {
        a.done[k] = true;
        this.tip.copy(app.tipL).applyMatrix4(this.by.HandR.matrixWorld);
        if (a.n === '내려찍기') {
          const at = app.butt.clone().applyMatrix4(this.by.HandR.matrixWorld).setY(0);
          this.pound(at, 1.5);
          app.floorHit(at);
          app.sound('내려찍기', { gain: 1.1 * this.near(), rate: 0.74 });
        } else if (a.far) {
          app.cold(this.tip);
          app.sound('겨누기', { gain: 0.9 * this.near(), rate: 0.7 });
        } else {
          app.sound('베기' + (k + 1), { gain: 1.1 * this.near(), rate: 0.62 });
          app.shake(0.35, root.position);
        }
      }
    });
    if (a.c > a.end) {
      this.cool = rnd(0.7, 1.5) + (this.hp < 40 ? -0.3 : 0.2);
      this.quiet = 0;
      this.to('hunt');
    }
  }
  stun_(dt) {
    this.st.c += dt * 0.85;
    this.v = 0;
    this.play(this.st.n, this.st.c, 0.85, 'stun' + this.st.id, 0.22, dt);
    this.app.collide(this.root.position, BODY);
    if (this.st.c > 1.5) {
      this.cool = 0.35;
      this.to('hunt');
    }
  }
  buckle_(dt) {
    const c = 0.25 + this.t * 0.78;
    this.play('피격무릎', c, 0.78, 'buckle', 0.4, dt);
    if (Math.random() < dt * 40) this.app.rubble.burst(this.pick(V3()), 1, 0.7, null, 0.06);
    if (c > 1.15) this.fall();
  }
  ruin_(dt) {
    if (this.t > 6) return;
    const G = 9.8 / SIZE;
    this.pieces.forEach((p, k) => {
      if (p.gone) return;
      p.v.y -= G * dt;
      p.d.addScaledVector(p.v, dt);
      const r = Math.hypot(p.d.x, p.d.z),
        lie = this.kit.thin[k] * 0.8 + p.heap * Math.max(0, 1 - r / 0.6);
      if (p.d.y < lie) {
        const hard = -p.v.y;
        p.d.y = lie;
        p.v.y = hard > 0.5 ? hard * 0.16 : 0;
        const f = Math.exp(-dt * (hard > 0.5 ? 14 : 5.5));
        p.v.x *= f;
        p.v.z *= f;
        p.w.multiplyScalar(f);
        // 넘어져 얇은 쪽으로 눕는다
        VV.copy(p.flat).applyQuaternion(p.q);
        QQ.setFromUnitVectors(VV, UP.set(0, VV.y < 0 ? -1 : 1, 0));
        p.q.premultiply(ZERO.identity().slerp(QQ, 1 - Math.exp(-6 * dt)));
        if (hard > 1.1) {
          const w = this.root.localToWorld(p.d.clone());
          this.app.dust.step1(w, 0, 2.4);
          if (Math.random() < 0.5) this.app.sound('짚음', { gain: rnd(0.4, 0.9) * this.near(), rate: rnd(0.55, 0.9) });
        }
      }
      const a = p.w.length() * dt;
      if (a > 1e-5) p.q.premultiply(QQ.setFromAxisAngle(VV.copy(p.w).normalize(), a));
      this.lay(k);
    });
  }
  /** 흩어진 조각이 받침으로 되돌아가 다시 선다 */
  mend_(dt) {
    const { u } = this;
    this.play('서있기', 0, 0, 'mend', 1.4, dt);
    this.root.updateMatrixWorld(true);
    this.middle();
    let left = false;
    this.pieces.forEach((p, k) => {
      const s = clamp((this.t - p.wait) / 1.15, 0, 1),
        e = s * s * (3 - 2 * s);
      if (s < 1) left = true;
      p.d.copy(p.d0).lerp(p.c, e);
      p.d.y += 0.55 * Math.sin(Math.PI * s);
      p.q.copy(p.q0).slerp(QQ.identity(), e);
      p.to = 1 - smoothstep(this.t, p.wait + 1, p.wait + 1.5);
      this.lay(k);
      if (s > 0 && s < 1 && Math.random() < dt * 9) {
        const w = this.root.localToWorld(VV.copy(p.d));
        this.app.sparks.add(w.x, w.y, w.z, rnd(-0.3, 0.3), rnd(0, 0.5), rnd(-0.3, 0.3), rnd(0.3, 0.7), { hue: 2, g: -0.3 });
      }
    });
    u.uWake.value = 1 - smoothstep(this.t, 1.9, 3.1);
    if (!left && this.t > 3.2) this.home();
  }
  // ───────── 맞고 무너지기
  /** at에서 dir쪽으로 n만큼 맞는다 */
  damage(n, at, dir, heavy) {
    if (!this.fights) return;
    const { app } = this;
    this.hp = Math.max(0, this.hp - n);
    this.poise += n;
    // 맞은 자리에서 가까운 조각부터 금이 간다
    const local = this.root.worldToLocal(at.clone());
    this.middle();
    const want = Math.round((1 - this.hp / 100) * this.pieces.length * 1.05);
    let have = this.pieces.filter((p) => p.to).length;
    for (const p of [...this.pieces].sort((a, b) => a.c.distanceTo(local) - b.c.distanceTo(local))) {
      if (have >= want) break;
      if (!p.to) {
        p.to = 1;
        have++;
      }
    }
    app.rubble.burst(at, Math.round(4 + n * 0.7), 1.3 + n * 0.06, dir, 0.05 + n * 0.0022);
    for (let i = 0; i < 4; i++)
      app.dust.add(
        at.x,
        at.y,
        at.z,
        dir.x * rnd(0.2, 1.2) + rnd(-0.4, 0.4),
        rnd(-0.2, 0.5),
        dir.z * rnd(0.2, 1.2) + rnd(-0.4, 0.4),
        rnd(0.2, 0.42),
        0.6,
      );
    app.sound('돌깨짐', { gain: 0.6 + n * 0.02, rate: rnd(0.85, 1.12) });
    this.freeze = heavy ? 0.09 : 0.05;
    while (this.drops < 3 && this.hp < [72, 48, 24][this.drops]) this.drop(this.kit.loose[this.drops++]);
    if (this.hp <= 0) {
      this.pieces.forEach((p) => (p.to = 1));
      this.a = null;
      this.to('buckle');
      app.sound('돌갈림', { gain: 1.2, rate: 1.2 });
    } else if (heavy || this.poise > 26) {
      this.poise = 0;
      this.a = null;
      const n = ['피격머리', '피격옆', '피격'][Math.floor(Math.random() * 3)];
      this.st = { n, c: 0.22, id: (this.id = (this.id || 0) + 1) };
      this.to('stun');
    }
  }
  /** 옷자락 한 조각이 떨어져 나간다 */
  drop(k) {
    const p = this.pieces[k];
    if (!p || p.gone) return;
    p.gone = true;
    this.app.rubble.burst(this.root.localToWorld(p.c.clone()), 12, 1.2, null, 0.17);
    this.app.sound('돌깨짐', { gain: 1, rate: 0.7, delay: 0.05 });
  }
  /** 조각마다 지금 자세에서의 가운데를 잰다 */
  middle() {
    INV.copy(this.root.matrixWorld).invert();
    this.pieces.forEach((p, k) => {
      const b = this.kit.main[k];
      p.c
        .copy(this.kit.seeds[k])
        .applyMatrix4(MM.multiplyMatrices(INV, this.bones[b].matrixWorld).multiply(this.app.inverses[b]));
    });
  }
  /** 조각 하나의 자리와 방향을 재질에 적는다: q(x-c)+d */
  lay(k) {
    const p = this.pieces[k];
    this.uPq[k].copy(p.q);
    VV.copy(p.c).applyQuaternion(p.q);
    Object.assign(this.uPt[k], { x: p.d.x - VV.x, y: p.d.y - VV.y, z: p.d.z - VV.z });
  }
  fall(soft) {
    const { app, root } = this;
    root.updateMatrixWorld(true);
    this.middle();
    const push = V3().subVectors(root.position, app.hero.position).setY(0).normalize().transformDirection(INV);
    for (const [k, p] of this.pieces.entries()) {
      p.d.copy(p.c);
      p.q.identity();
      p.flat = this.kit.flat[k]
        .clone()
        .transformDirection(
          MM.multiplyMatrices(INV, this.bones[this.kit.main[k]].matrixWorld).multiply(app.inverses[this.kit.main[k]]),
        );
      p.v.set(p.c.x, 0, p.c.z).multiplyScalar(rnd(0.8, 2.4)).addScaledVector(push, rnd(0, 0.7));
      p.v.y = rnd(-0.2, 0.7) * (soft ? 0.3 : 1);
      p.w.set(rnd(-3, 3), rnd(-2, 2), rnd(-3, 3));
      p.heap = rnd(0, 0.16);
      p.to = 1;
    }
    this.to('ruin');
    for (let i = 0; i < 16; i++) {
      const p = this.pick(V3());
      app.dust.add(p.x, p.y * rnd(0.2, 1), p.z, rnd(-1.2, 1.2), rnd(-0.6, 0.4), rnd(-1.2, 1.2), rnd(0.35, 0.7), 0.75);
      app.rubble.burst(p, 3, 1.7, null, 0.13);
    }
    this.pound(root.position, 2);
    app.sound('무너짐', { gain: 1.15 * this.near() });
    app.sparks.burst(V3().copy(this.eye).applyMatrix4(this.face), 60, 0.8, 4, { hue: 1, g: 3, life: 0.8 }); // 눈빛이 흩어진다
    app.fell(this, soft);
  }
  retire() {
    this.fall(true);
  }
  /** 무너진 석상을 다시 세운다 */
  mend() {
    if (this.mode !== 'ruin') return;
    const { root } = this,
      old = root.matrixWorld.clone();
    this.mesh.frustumCulled = false; // 몸은 받침으로 옮겨도 조각은 아직 멀리 흩어져 있다
    root.position.set(this.side * 4.15, STAND, -27.75);
    this.head = -this.side * TILT;
    root.rotation.set(0, this.head, 0);
    root.updateMatrixWorld(true);
    // 바닥에 놓인 조각을 새 자리에서 본 자리로 옮겨 적는다
    const move = root.matrixWorld.clone().invert().multiply(old),
      shift = new THREE.Quaternion();
    move.decompose(V3(), shift, V3());
    this.middle();
    for (const p of this.pieces) {
      if (p.gone) p.d.copy(p.c).add(V3(rnd(-0.8, 0.8), -p.c.y, rnd(-0.8, 0.8)));
      p.gone = false;
      p.d0 = p.d.clone().applyMatrix4(move);
      p.q0 = p.q.clone().premultiply(shift);
      p.wait = 0.2 + clamp(p.c.y / 2, 0, 1) * 1.1 + rnd(0, 0.3);
    }
    this.to('mend');
    this.app.sound('돌갈림', { gain: 1, rate: 0.85 });
    this.app.sound('손뻗기', { gain: 0.8, rate: 0.7, delay: 0.6 });
  }
  /** 몸 어딘가의 한 점 */
  pick(o) {
    const k = Math.floor(Math.random() * this.pieces.length),
      b = this.kit.main[k];
    return o.copy(this.kit.seeds[k]).applyMatrix4(MM.multiplyMatrices(this.bones[b].matrixWorld, this.app.inverses[b]));
  }
  /** 주인과 가까울수록 1에 가깝다: 소리 크기 */
  near() {
    return clamp(1.25 - this.root.position.distanceTo(this.app.hero.position) / 22, 0.15, 1);
  }
  pound(at, power) {
    const { app } = this;
    app.sparks.ring(at, Math.round(40 * power), 2.6, 3.2 * power, { hue: 1, g: 6 });
    app.dust.step1(at, 0, 4.5 * power);
    app.shake(0.55 * power, at);
    app.gust(at, 0.5 * power);
    app.ravens.shock(at, 9 * power);
  }
}
const QQ = new THREE.Quaternion(),
  VV = V3(),
  MM = new THREE.Matrix4(),
  INV = new THREE.Matrix4(),
  UP = V3(),
  ZERO = new THREE.Quaternion();
export { COLD, BODY };
