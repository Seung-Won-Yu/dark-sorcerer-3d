// 성 짓기: 되풀이되는 홀 아홉 칸과 왕좌가 있는 마지막 칸
import * as THREE from 'three';
import { scene } from './screen.js';
import { TZ, BAY } from './base.js';
import { magicU, WITCH } from './magic.js';
import { skyGlass, stormU, STORM } from './storm.js';
import { makeCensers, markFlags, FLAG_PARS, FLAG_MOVE, windU } from './life.js';
import { floorU, floorMaterial, planeUV } from './floor.js';
import { flameMat } from './flame.js';
import { triangle } from './warm.js';

const FLOOR_L = 10.56; // 바닥 그림 한 장이 덮는 길이(m)
/** 창유리 재질과 밝기 */
export const panes = [];
const bays = [];
let bayAt = 1e9,
  flames,
  censers;
const m4 = new THREE.Matrix4();
/** 홀은 아홉 칸만 두고, 걸어가는 만큼 뒤 칸을 앞으로 옮긴다 */
export function placeBays(z) {
  const k = Math.round(-z / BAY - 0.5);
  if (k === bayAt) return;
  bayAt = k;
  const n = 9,
    none = m4.clone().makeScale(0, 0, 0),
    gone = m4.clone().makeTranslation(0, -60, 0); // 불꽃은 크기를 안 보므로 땅 밑으로 치운다
  for (const [b, last] of bays) {
    for (let i = 0; i < n; i++) {
      const o = -(k + i - 4) * BAY;
      b.setMatrixAt(i, o < TZ + (last ? 0 : 1) ? none : m4.makeTranslation(0, 0, o));
    }
    b.instanceMatrix.needsUpdate = true;
  }
  for (let i = 0; i < n; i++) {
    const o = -(k + i - 4) * BAY;
    flames.setMatrixAt(i * 2, o < TZ ? gone : m4.makeTranslation(-3.35, 1.18, o - 2.5));
    flames.setMatrixAt(i * 2 + 1, o < TZ ? gone : m4.makeTranslation(3.35, 1.18, o - 7.5));
    censers.setMatrixAt(i * 2, o < TZ ? gone : m4.makeTranslation(-2.5, 12.1, o - 7.5));
    censers.setMatrixAt(i * 2 + 1, o < TZ ? gone : m4.makeTranslation(2.5, 12.1, o - 2.5));
  }
  censers.instanceMatrix.needsUpdate = true;
  for (const [i, x] of [
    [18, -1.65],
    [19, 1.65],
  ])
    flames.setMatrixAt(i, m4.makeTranslation(x, 1.8, TZ - 6.32));
  flames.instanceMatrix.needsUpdate = true;
}
/** 성을 세운다. 벽과 왕좌의 형태는 나중에 오므로 삼각형 하나로 세워 두고 fill로 채운다. tx: 벽·창·바닥 그림 */
export function buildHall(tx) {
  const [lit, wl, wr, fc, fr, fnm, fli, tlit, elit, efl, wbig] = tx;
  const blank = triangle({ position: [Float32Array, 3], uv: [Float32Array, 2] }),
    walls = [],
    seat = [];
  markFlags(blank);
  const NOISE = `#include <common>
    float wh(vec2 p){ return fract(sin(dot(p, vec2(41.3, 289.1)))*43758.5453); } float wn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(wh(i), wh(i+vec2(1, 0)), f.x), mix(wh(i+vec2(0, 1)), wh(i+vec2(1, 1)), f.x), f.y); } varying vec3 vWq; uniform vec3 uHero; ${WITCH} ${STORM}`;
  /** 구운 빛을 그대로 쓰는 돌. shade면 인물 발밑을 어둡게 한다 */
  const stone = (map, gain, floorLevel = 0, amb = 1, flags = false) => {
    const m = new THREE.MeshBasicMaterial({ map, alphaTest: 0.5, side: THREE.DoubleSide });
    m.customProgramCacheKey = () => 'stone' + gain + floorLevel + amb + flags;
    m.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, magicU, windU, stormU, { uHero: floorU.uHero });
      s.vertexShader = s.vertexShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vWq;' + (flags ? FLAG_PARS : ''))
        .replace('#include <begin_vertex>', '#include <begin_vertex>\n' + (flags ? FLAG_MOVE : ''))
        .replace(
          '#include <project_vertex>',
          `#include <project_vertex>
    { vec4 w = vec4(transformed, 1.);
    #ifdef USE_INSTANCING
    w = instanceMatrix*w;
    #endif
    vWq = (modelMatrix*w).xyz; }`,
        );
      s.fragmentShader = s.fragmentShader.replace('#include <common>', NOISE).replace(
        '#include <map_fragment>',
        `{ vec4 t = texture2D(map, vMapUv); vec2 g = vMapUv*900.; float n = wn(g)*.5+wn(g*2.3)*.3+wn(g*5.1)*.2; vec3 c = pow(t.rgb, vec3(3.5))*4.*${gain.toFixed(2)}*(.72+.56*n)+vec3(.0050, .0078, .0110)*${amb.toFixed(2)}*(.45+1.1*n);
    ${floorLevel ? 'if(vWq.y < .8 && uHero.y > .01){ vec2 d = vWq.xz-uHero.xz; c *= 1.-.62*exp(-dot(d, d)*4.5); }' : ''} c = witch(c)*dawn(vWq.z);
    if(uSky.x > .003){ vec3 N = cross(dFdx(vWq), dFdy(vWq)); N *= sign(dot(N, cameraPosition-vWq))/max(length(N), 1e-9); float k = dot(N, uSkyL); if(k > .02) k *= panes(vWq+N*.03, uSkyL, .09); c += pow(t.rgb, vec3(1.6))*(.7+.6*n)*SKYC*uSky.x*(.20+5.5*max(k, 0.)); }
    diffuseColor = vec4(c, t.a); }`,
      );
    };
    return m;
  };
  const still = (o, z = TZ) => {
    o.position.z = z;
    o.updateMatrixWorld(true);
    scene.add(o);
    return o;
  };
  {
    const m = new THREE.InstancedMesh(blank, stone(lit, 2.7, 0, 1, true), 9);
    m.frustumCulled = false;
    bays.push([m, false]);
    walls.push(m, still(new THREE.Mesh(blank, stone(elit, 2.4, 0, 1, true))));
    seat.push(still(new THREE.Mesh(blank, stone(tlit, 1.7, 1, 0.8))));
  }
  {
    const m = skyGlass(wbig);
    panes.push([m, 2.6]);
    const w = new THREE.Mesh(new THREE.PlaneGeometry(6.9, 10.5), m);
    w.position.y = 7.2;
    still(w, TZ - 12.08);
  }
  for (const [t, x] of [
    [wl, -8.78],
    [wr, 8.78],
  ]) {
    const g = new THREE.PlaneGeometry(BAY, 6.1);
    g.rotateY(x < 0 ? Math.PI / 2 : -Math.PI / 2);
    const uv = g.attributes.uv,
      p = g.attributes.position;
    for (let i = 0; i < uv.count; i++) uv.setXY(i, 0.5 - p.getZ(i) / BAY, 0.5 + p.getY(i) / 6.1);
    g.translate(x, 4.95, -BAY / 2);
    const mt = skyGlass(t, THREE.DoubleSide);
    panes.push([mt, 3.6]);
    const m = new THREE.InstancedMesh(g, mt, 9);
    m.frustumCulled = false;
    bays.push([m, true]);
  }
  {
    const g = new THREE.ShapeGeometry(
      [-2.5, -7.5].map((z) => {
        const h = new THREE.Shape(),
          y = 6.1,
          r = 1.377,
          o = 0.577,
          t = Math.acos(o / r);
        h.moveTo(z - 1.15, y);
        h.lineTo(z - 1.15, 7.6);
        h.lineTo(z + 1.15, 7.6);
        h.lineTo(z + 1.15, y);
        h.lineTo(z + r - o, y);
        h.absarc(z - o, y, r, 0, t, false);
        h.absarc(z + o, y, r, Math.PI - t, Math.PI, false);
        return h;
      }),
      10,
    );
    g.rotateY(-Math.PI / 2);
    g.translate(-8.34, 0, 0); // 그늘쪽 벽은 창 구멍 위가 네모라, 아치 밖 모서리를 막는다
    const m = new THREE.InstancedMesh(g, new THREE.MeshBasicMaterial({ color: 0x0a0f16, side: THREE.DoubleSide }), 9);
    m.frustumCulled = false;
    bays.push([m, true]);
  }
  censers = makeCensers(18);
  bays.forEach(([b]) => scene.add(b));
  scene.add(censers);
  const fg = new THREE.PlaneGeometry(1, 1);
  fg.translate(0, 0.5, 0);
  flames = new THREE.InstancedMesh(fg, flameMat, 20);
  flames.frustumCulled = false;
  scene.add(flames);
  fli.channel = efl.channel = 1;
  const ground = (z0, z1, light, fv) => {
    const m = new THREE.Mesh(
      planeUV(-8.6, 8.6, z0, z1, (x, z) => [(x + 8.6) / 17.2, (-z + 20) / FLOOR_L], fv),
      floorMaterial({ color: fc, rough: fr, normal: fnm, light }),
    );
    m.receiveShadow = true;
    m.frustumCulled = false;
    scene.add(m);
  };
  ground(TZ + 10, 440, fli, (x, z) => [(x + 8.6) / 17.2, -z / BAY]);
  ground(TZ - 12, TZ + 10, efl, (x, z) => [(x + 8.6) / 17.2, (TZ - z + 10) / 22]);
  return {
    flames,
    /** 받아 온 벽과 왕좌(GLTF)를 넣는다 */
    fill(hall, throne) {
      for (const [from, list] of [
        [hall, walls],
        [throne, seat],
      ])
        from.scene.traverse((o) => {
          if (!o.isMesh) return;
          if (list === walls) markFlags(o.geometry);
          for (const m of list) m.geometry = o.geometry;
        });
    },
  };
}
