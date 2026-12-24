// 어둠의 마법: 바닥에 그려지는 마법진, 떠오르는 돌 조각, 불빛을 녹색으로 바꾸는 규칙
import * as THREE from 'three';

/** uMg: 마법의 기운(0~1). 이 값 하나로 방 안의 모든 불빛이 주황에서 녹색으로 넘어간다.
    uDawn: [불이 켜진 데까지의 z, 방의 밝기, 불을 끈 자리의 z, 거기서부터 꺼진 거리]. 앞의 둘은 전시 화면, 뒤의 둘은 불 끄기가 바꾼다 */
export const magicU = { uMg: { value: 0 }, uDawn: { value: new THREE.Vector4(-1e3, 1, 0, -9) } };
/** 주황빛이 도는 만큼만 녹색으로 돌린다. 달빛과 회색 돌은 그대로 둔다 */
export const WITCH =
  'uniform float uMg; vec3 witchBy(vec3 c, float m){ return c+max(c.r-c.b, 0.)*m*vec3(-.82, .42, .10); } vec3 witch(vec3 c){ return witchBy(c, uMg); } uniform vec4 uDawn; vec3 dawn(float z){ return uDawn.y*smoothstep(uDawn.x-3., uDawn.x+3., z)*mix(vec3(.13, .20, .31), vec3(1.), smoothstep(uDawn.w-3., uDawn.w+3., abs(z-uDawn.z))); }';
export function tint(color, [r, g, b], k = magicU.uMg.value) {
  const w = Math.max(r - b, 0) * k;
  return color.setRGB(r - 0.82 * w, g + 0.42 * w, b + 0.1 * w);
}

/** 마법진 그림. 새 글자는 정해진 규칙으로 획을 조합해 만든다(어느 문자도 아니다) */
function drawCircle(N = 1024) {
  const c = document.createElement('canvas');
  c.width = c.height = N;
  const g = c.getContext('2d'),
    R = N / 2 - 6;
  let s = 20261224;
  const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
  g.fillStyle = '#000';
  g.fillRect(0, 0, N, N);
  g.translate(N / 2, N / 2);
  g.strokeStyle = g.fillStyle = '#fff';
  g.lineCap = 'round';
  g.lineJoin = 'round';
  const ring = (r, w) => {
      g.lineWidth = w;
      g.beginPath();
      g.arc(0, 0, r * R, 0, 7);
      g.stroke();
    },
    star = (n, k, r, w, turn = 0) => {
      g.lineWidth = w;
      for (let i = 0; i < n; i++) {
        const a = (i / n) * 6.2832 + turn,
          b = ((i + k) / n) * 6.2832 + turn;
        g.beginPath();
        g.moveTo(Math.cos(a) * r * R, Math.sin(a) * r * R);
        g.lineTo(Math.cos(b) * r * R, Math.sin(b) * r * R);
        g.stroke();
      }
    },
    glyph = (r, a, h, w) => {
      g.save();
      g.rotate(a);
      g.translate(0, -r * R);
      g.scale(h * R, h * R);
      g.lineWidth = w / (h * R);
      g.beginPath();
      const x0 = rnd() < 0.6 ? 0 : -0.22;
      g.moveTo(x0, -0.5);
      g.lineTo(x0, 0.5);
      for (let k = 0, n = 2 + Math.floor(rnd() * 3); k < n; k++) {
        const y = [-0.5, -0.2, 0.1, 0.5][Math.floor(rnd() * 4)],
          d = rnd() < 0.5 ? -1 : 1;
        g.moveTo(x0, y);
        g.lineTo(x0 + d * 0.34, y + (rnd() < 0.5 ? 0.24 : -0.2));
      }
      g.stroke();
      if (rnd() < 0.35) {
        g.beginPath();
        g.arc(x0 + 0.3, 0.36, 0.06, 0, 7);
        g.fill();
      }
      g.restore();
    };
  ring(0.985, 5);
  ring(0.945, 2);
  for (let i = 0; i < 72; i++) {
    const a = (i / 72) * 6.2832,
      l = i % 6 ? 0.018 : 0.035;
    g.lineWidth = i % 6 ? 1.5 : 3;
    g.beginPath();
    g.moveTo(Math.cos(a) * 0.945 * R, Math.sin(a) * 0.945 * R);
    g.lineTo(Math.cos(a) * (0.945 - l) * R, Math.sin(a) * (0.945 - l) * R);
    g.stroke();
  }
  for (let i = 0; i < 40; i++) glyph(0.845, (i / 40) * 6.2832, 0.088, 3);
  ring(0.765, 4);
  ring(0.735, 1.5);
  star(7, 3, 0.735, 3);
  star(7, 2, 0.735, 1.4);
  for (let i = 0; i < 7; i++) {
    const a = ((i + 0.5) / 7) * 6.2832;
    g.save();
    g.translate(Math.cos(a) * 0.635 * R, Math.sin(a) * 0.635 * R);
    g.fillStyle = '#000';
    g.beginPath();
    g.arc(0, 0, 0.052 * R, 0, 7);
    g.fill();
    g.fillStyle = '#fff';
    g.lineWidth = 2.5;
    g.stroke();
    g.beginPath();
    g.arc(0, 0, 0.012 * R, 0, 7);
    g.fill();
    g.restore();
  }
  g.fillStyle = '#000';
  g.beginPath();
  g.arc(0, 0, 0.4 * R, 0, 7);
  g.fill();
  g.fillStyle = '#fff';
  ring(0.4, 4);
  ring(0.375, 1.5);
  for (let i = 0; i < 18; i++) glyph(0.32, (i / 18) * 6.2832, 0.066, 2.4);
  ring(0.262, 2);
  // 가운데: 가시 돋은 관과 지팡이
  g.lineWidth = 4;
  g.beginPath();
  g.moveTo(-0.15 * R, 0.09 * R);
  for (const [x, y] of [
    [-0.18, -0.08],
    [-0.085, 0],
    [0, -0.2],
    [0.085, 0],
    [0.18, -0.08],
    [0.15, 0.09],
  ])
    g.lineTo(x * R, y * R);
  g.closePath();
  g.stroke();
  g.beginPath();
  g.moveTo(0, -0.06 * R);
  g.lineTo(0, 0.2 * R);
  g.stroke();
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.NoColorSpace;
  t.anisotropy = 8;
  return t;
}

const noise =
  'float h(vec2 p){ return fract(sin(dot(p, vec2(41.3, 289.1)))*43758.5453); } float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(h(i), h(i+vec2(1, 0)), f.x), mix(h(i+vec2(0, 1)), h(i+vec2(1, 1)), f.x), f.y); }';
let drawing = null;
/** 바닥의 마법진 하나. grow 0~1 그려진 정도, power 밝기 */
export class Circle {
  constructor(scene) {
    drawing ||= drawCircle();
    this.u = { map: { value: drawing }, uT: { value: 0 }, uK: { value: 0 }, uI: { value: 0 } };
    const make = (geometry, vertexShader, fragmentShader) => {
      const m = new THREE.Mesh(
        geometry,
        new THREE.ShaderMaterial({
          uniforms: this.u,
          transparent: true,
          depthWrite: false,
          side: THREE.DoubleSide,
          blending: THREE.AdditiveBlending,
          polygonOffset: true,
          polygonOffsetFactor: -4,
          polygonOffsetUnits: -4,
          vertexShader,
          fragmentShader,
        }),
      );
      m.frustumCulled = false;
      m.renderOrder = 2;
      return m;
    };
    const flat = new THREE.PlaneGeometry(2, 2);
    flat.rotateX(-Math.PI / 2);
    const wall = new THREE.CylinderGeometry(0.985, 1.03, 1, 72, 1, true);
    wall.translate(0, 0.5, 0);
    this.mesh = new THREE.Group();
    this.mesh.add(
      make(
        flat,
        'varying vec2 p; void main(){ p = position.xz; gl_Position = projectionMatrix*modelViewMatrix*vec4(position, 1.); }',
        `uniform sampler2D map; uniform float uT, uK, uI; varying vec2 p; ${noise}
        void main(){ float r = length(p); if(r > 1.) discard; float a = atan(p.y, p.x), z = r < .4 ? -.34 : r < .75 ? .2 : -.12, t = uT*z+(r < .4 ? 1. : r < .75 ? 2. : 0.); vec2 q = mat2(cos(t), -sin(t), sin(t), cos(t))*p*.5+.5;
          float line = texture2D(map, q).r, halo = texture2D(map, q, 3.5).r*.6+texture2D(map, q, 5.5).r*.5;
          // 바깥 고리부터 돌아가며 그려지고 안쪽으로 채워진다
          float turn = fract(a/6.2832+r*.35), head = uK*2.4-(1.-r)*1.1-turn*.45, on = smoothstep(0., .12, head), hot = on*exp(-max(head, 0.)*7.);
          float f = .72+.28*n(p*6.+uT*vec2(.6, -.9)), beat = .85+.15*sin(uT*3.1+r*5.);
          float worn = smoothstep(.18, .62, n(p*17.)*.6+n(p*41.)*.4);   // 돌바닥에 새긴 것처럼 군데군데 옅다
          vec3 c = (vec3(.035, 1., .20)*line*(.35+1.9*worn)+vec3(.012, .30, .075)*halo)*f*beat*on+vec3(.35, 1., .5)*hot*(line*3.4+halo*.4); c += vec3(.004, .05, .016)*exp(-r*r*2.6)*on; gl_FragColor = vec4(c*uI*smoothstep(1., .985, r), 1.); }`,
      ),
      make(
        wall,
        'varying vec2 u; void main(){ u = uv; gl_Position = projectionMatrix*modelViewMatrix*vec4(position, 1.); }',
        `uniform float uT, uK, uI; varying vec2 u; ${noise}
        void main(){ float y = u.y, s = n(vec2(u.x*46., uT*.5))*.6+n(vec2(u.x*150., y*2.-uT*1.6))*.4, e = pow(max(1.-y, 0.), 3.)*smoothstep(.46, .98, s+.2*(1.-y)); gl_FragColor = vec4(vec3(.03, .75, .19)*e*uI*smoothstep(.5, 1., uK)*.34, 1.); }`,
      ),
    );
    this.mesh.visible = false;
    this.grow = this.power = 0;
    scene.add(this.mesh);
  }
  set(at, radius, y) {
    this.mesh.position.set(at.x, y + 0.012, at.z);
    this.mesh.scale.set(radius, radius * 0.62, radius);
  }
  step(dt, t) {
    this.u.uT.value = t;
    this.u.uK.value = this.grow;
    this.u.uI.value = this.power;
    this.mesh.visible = this.power > 0.004;
  }
}

/** 바닥에서 떠올라 주인 둘레를 도는 돌 조각 */
export class Shards {
  constructor(scene, n = 30) {
    const g = new THREE.IcosahedronGeometry(1, 0),
      p = g.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const [x, y, z] = [p.getX(i), p.getY(i), p.getZ(i)],
        k = 0.7 + 0.45 * Math.abs(Math.sin(x * 5.1 + y * 3.7 + z * 7.3));
      p.setXYZ(i, x * k * 0.62, y * k * 1.15, z * k * 0.72);
    }
    g.computeVertexNormals();
    this.mesh = new THREE.InstancedMesh(
      g,
      new THREE.MeshStandardMaterial({ color: 0x24262a, roughness: 0.82, metalness: 0, flatShading: true }),
      n,
    );
    this.mesh.frustumCulled = false;
    this.mesh.visible = false;
    this.mesh.castShadow = false;
    scene.add(this.mesh);
    const r = (a, b) => a + Math.random() * (b - a);
    this.list = Array.from({ length: n }, (_, i) => ({
      a: (i / n) * 6.2832 * 3 + r(-0.3, 0.3),
      r: r(0.85, 2.35),
      h: r(0.25, 2.5) * (0.6 + 0.4 * Math.random()),
      w: r(0.25, 0.6) * (i % 5 ? 1 : -0.6),
      s: 0.022 + 0.075 * Math.random() ** 2.2,
      spin: new THREE.Vector3(r(-1, 1), r(-1, 1), r(-1, 1)).normalize(),
      q: r(0, 6),
      lag: r(0, 0.55),
      y: -0.15,
      v: 0,
      x: 0,
      z: 0,
    }));
    this.at = new THREE.Vector3();
    this.o = new THREE.Object3D();
  }
  /** up 0~1 떠오른 정도, center 가운데 */
  step(dt, t, up, center, floor) {
    const live = up > 0.01 || this.list.some((s) => s.y > -0.1);
    this.mesh.visible = live;
    if (!live) {
      this.at.copy(center);
      return;
    }
    this.at.lerp(center, 1 - Math.exp(-3.2 * dt));
    this.list.forEach((s, i) => {
      const k = THREE.MathUtils.clamp((up - s.lag) / (1 - s.lag), 0, 1),
        to = k > 0 ? s.h * k + 0.07 * Math.sin(t * 1.3 + i * 2.1) : -0.15;
      if (k > 0) s.v += ((to - s.y) * 14 - s.v * 5.2) * dt;
      else {
        s.v -= 7.5 * dt;
        if (s.y < s.s * 0.4 && s.v < 0 && s.y > -0.02) s.v = Math.max(s.v, -0.12); // 떨어진 조각은 바닥에서 가라앉듯 사라진다
      }
      s.y = Math.max(s.y + s.v * dt, -0.15);
      s.a += s.w * (0.35 + k) * dt;
      s.q += (0.3 + k) * dt;
      this.o.position.set(this.at.x + Math.cos(s.a) * s.r, floor + s.y, this.at.z + Math.sin(s.a) * s.r);
      this.o.quaternion.setFromAxisAngle(s.spin, s.q);
      this.o.scale.setScalar(s.s);
      this.o.updateMatrix();
      this.mesh.setMatrixAt(i, this.o.matrix);
    });
    this.mesh.instanceMatrix.needsUpdate = true;
  }
}
