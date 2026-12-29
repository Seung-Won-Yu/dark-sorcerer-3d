// 모델링 보기: 성을 치우고 인물만 세워, 재질·면·뼈대를 나눠 보고 부품을 벌려 본다
import * as THREE from 'three';
import { $, clamp, damp, lessMotion } from './base.js';
import { view, scene, camera, renderer, hero } from './screen.js';
import { rig, key, moon, fireRim, low, blast, ember, torch, throneLight, braziers } from './light.js';
import { cam, ptr } from './follow.js';
import { partU } from './skin.js';
import { S, motion, clips, cape, dur, put } from './hero.js';
import { t } from './lang.js';

/** 부품마다 화면 이름과 벌어지는 방향(m). x는 몸 바깥쪽 */
const PARTS = {
  가면: ['가면', [0, 0.42, 0.42]],
  흉갑: ['가슴 갑옷', [0, 0.14, 0.85]],
  어깨갑옷: ['어깨 갑옷', [0.42, 0.34, 0]],
  벨트: ['벨트', [0, 0.02, 0.95]],
  장식판과체인: ['장식판과 사슬', [0, 0.02, 1.3]],
  지팡이: ['지팡이', [1.15, 0, 0.15]],
  팔사슬: ['팔 사슬', [0.32, 0, 0]],
  팔보호대: ['팔 보호대', [0.62, -0.03, 0.06]],
  정강이보호대: ['정강이 보호대', [0.4, 0.04, 0.4]],
  부츠: ['장화', [0.4, 0, -0.1]],
  장갑: ['장갑', [0.86, -0.12, 0]],
  튜닉: ['속옷', [0, 0, -0.12]],
  가죽바지: ['가죽 바지', [0, 0, -0.12]],
  타일치마: ['가죽 치마', [0, 0, 0.5]],
  자락: ['옷자락', [0, 0, -0.62]],
  후드와망토: ['두건과 망토', [0, 0.18, -1.35]],
};

/** 이 화면에서는 끄는 빛 */
const DIM = [blast, ember, torch, throneLight, ...braziers],
  /** 성을 치워도 남는 것 */
  ROOM = [hero, rig, torch.target, ...DIM];

/** sk: 몸을 이루는 그물, parts: 부품마다 이름과 삼각형 수 */
export function setupModelView(sk, parts) {
  const P = { look: 'final', ex: 0, exTo: 0, light: 0, spin: !lessMotion.matches, only: -1 },
    byName = parts.map((p, i) => ({ ...p, i, label: PARTS[p.name][0] }));
  byName.forEach((p) => partU.uOff.value[p.i].set(...PARTS[p.name][1]));
  const total = byName.reduce((a, p) => a + p.triangles, 0),
    points = [...new Set(sk.map((o) => o.geometry.attributes.position))].reduce((a, p) => a + p.count, 0),
    K = (n) => n.toLocaleString('ko-KR');
  $('stats').innerHTML = [
    ['삼각형', K(total)],
    ['점', K(points)],
    ['뼈', motion.nb],
    ['부품', byName.length],
    ['동작', Object.keys(clips).length],
  ]
    .map(([k, v]) => `<div><dt>${t(k)}</dt><dd>${v}</dd></div>`)
    .join('');
  for (const p of [...byName].sort((a, b) => b.triangles - a.triangles)) {
    const b = document.createElement('button');
    b.className = 'row';
    b.dataset.part = p.i;
    b.innerHTML = `<span>${t(p.label)}</span><i>${K(p.triangles)}</i>`;
    b.addEventListener('click', () => {
      P.only = P.only === p.i ? -1 : p.i;
      paintModel();
    });
    $('parts').append(b);
  }
  // 보기 방식마다 재질을 따로 만들어 두고 갈아 끼운다. 천의 움직임과 부품 벌리기는 모든 재질이 같이 쓴다
  const own = new Map(sk.map((o) => [o, o.material])),
    made = {},
    hues = byName.map((_, i) => new THREE.Color().setHSL((i * 0.381) % 1, 0.42, 0.42));
  const FRAG = {
    clay: '#include <map_fragment>\nif(tex.a < .5) discard; diffuseColor.rgb = vec3(.34, .335, .32);',
    part: '#include <map_fragment>\nif(tex.a < .5) discard; diffuseColor.rgb = uHue[int(vPart+.5)];',
    wire: '#include <map_fragment>\nif(tex.a < .5) discard; diffuseColor.rgb = vec3(.012, .014, .016);',
  };
  function lookMaterial(o, kind) {
    const base = own.get(o),
      key = kind + sk.indexOf(o);
    if (made[key]) return made[key];
    const defines = { ...base.defines, PARTS: 1 },
      map = base.map,
      cut = map && base.alphaTest ? 0.5 : 0,
      side = base.side;
    let m;
    if (kind === 'color')
      m = new THREE.MeshBasicMaterial({ map, side, alphaTest: cut, color: map ? 0xffffff : base.emissive, toneMapped: false });
    else if (kind === 'bend') m = new THREE.MeshNormalMaterial({ normalMap: base.normalMap || null, side, alphaTest: 0 });
    else if (kind === 'rough')
      m = new THREE.MeshBasicMaterial({ map: base.roughnessMap || null, side, color: 0xffffff, toneMapped: false });
    else
      m = new THREE.MeshStandardMaterial({
        roughness: kind === 'wire' ? 0.9 : 0.72,
        metalness: 0,
        side,
        shadowSide: side,
        envMapIntensity: kind === 'wire' ? 0.2 : 0.7,
        aoMap: kind === 'clay' ? base.aoMap : null,
        polygonOffset: kind === 'wire',
        polygonOffsetFactor: 1,
        polygonOffsetUnits: 1,
      });
    m.defines = { ...m.defines, ...defines };
    delete m.defines.HOOD;
    delete m.defines.MASK;
    m.customProgramCacheKey = () => 'look' + kind + !!map + cut;
    m.onBeforeCompile = (s) => {
      const extra = {};
      base.onBeforeCompile({ uniforms: extra, vertexShader: '', fragmentShader: '' }, renderer); // 천 그림과 부품 값을 그대로 물려받는다
      Object.assign(s.uniforms, extra, partU, { uHue: { value: hues }, uCut: { value: map || null } });
      if (kind in FRAG) {
        const alpha = cut > 0;
        s.vertexShader = s.vertexShader
          .replace('#include <common>', '#include <common>\nvarying float vPart; varying vec2 vQ;')
          .replace('#include <begin_vertex>', '#include <begin_vertex>\nvPart = aPart; vQ = uv;');
        s.fragmentShader = s.fragmentShader
          .replace(
            '#include <common>',
            `#include <common>\nvarying float vPart; varying vec2 vQ; uniform vec3 uHue[16]; uniform sampler2D uCut;`,
          )
          .replace('#include <map_fragment>', `vec4 tex = ${alpha ? 'texture2D(uCut, vQ)' : 'vec4(1.)'};\n` + FRAG[kind]);
        if (!s.vertexShader.includes('attribute vec2 uv') && !m.aoMap) m.defines.USE_UV = '';
      }
      if (kind === 'rough')
        s.fragmentShader = s.fragmentShader.replace(
          '#include <map_fragment>',
          '#include <map_fragment>\ndiffuseColor.rgb = vec3(.02, diffuseColor.g*.55, diffuseColor.b*.62)+vec3(diffuseColor.g*.35);',
        );
    };
    return (made[key] = m);
  }
  const wires = sk.map((o) => {
    const w = new THREE.SkinnedMesh(o.geometry, null);
    w.bind(o.skeleton, o.bindMatrix);
    w.frustumCulled = false;
    w.visible = false;
    w.renderOrder = 1;
    o.parent.add(w);
    return w;
  });
  function wireMaterial(o) {
    const key = 'line' + sk.indexOf(o);
    if (made[key]) return made[key];
    const base = own.get(o),
      m = new THREE.MeshBasicMaterial({
        color: 0x9fd8a8,
        wireframe: true,
        transparent: true,
        opacity: 0.2,
        depthWrite: false,
        toneMapped: false,
      });
    m.defines = { ...base.defines };
    delete m.defines.HOOD;
    delete m.defines.MASK;
    m.customProgramCacheKey = () => 'wire';
    m.onBeforeCompile = (s) => {
      const extra = {};
      base.onBeforeCompile({ uniforms: extra, vertexShader: '', fragmentShader: '' }, renderer);
      Object.assign(s.uniforms, extra, partU);
    };
    return (made[key] = m);
  }
  // 뼈대: 관절마다 마름모꼴 뼈
  const rigView = new THREE.Group();
  rigView.visible = false;
  hero.add(rigView);
  {
    const g = new THREE.OctahedronGeometry(1, 0);
    g.translate(0, 1, 0);
    const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const y = p.getY(i);
      p.setXYZ(i, p.getX(i) * 0.085, y > 1.5 ? 1 : y < 0.5 ? 0 : 0.16, p.getZ(i) * 0.085);
    }
    const mat = new THREE.MeshBasicMaterial({
        color: 0x8dffb0,
        wireframe: true,
        depthTest: false,
        transparent: true,
        toneMapped: false,
      }),
      fill = new THREE.MeshBasicMaterial({
        color: 0x2f9a55,
        depthTest: false,
        transparent: true,
        opacity: 0.34,
        toneMapped: false,
      }),
      dot = new THREE.MeshBasicMaterial({ color: 0xffb070, depthTest: false, transparent: true, toneMapped: false }),
      ball = new THREE.SphereGeometry(0.017, 12, 8),
      end = { Head: [0, 0.24, 0], HandL: [0, 0.15, 0], HandR: [0, 0.15, 0], FootL: [0, 0.16, 0], FootR: [0, 0.16, 0] };
    for (const b of motion.bones) {
      const d = new THREE.Mesh(ball, dot);
      d.renderOrder = 12;
      d.userData.at = b;
      rigView.add(d);
      const kids = b.children.filter((c) => c.isBone);
      for (const k of kids.length ? kids : [null]) {
        if (!k && !end[b.name]) continue;
        const to = k ? null : new THREE.Vector3(...end[b.name]);
        for (const m of [fill, mat]) {
          const o = new THREE.Mesh(g, m);
          o.renderOrder = 11;
          o.userData.from = b;
          o.userData.to = k || to;
          rigView.add(o);
        }
      }
    }
    rigView.traverse((o) => (o.frustumCulled = false));
  }
  const A = new THREE.Vector3(),
    B = new THREE.Vector3(),
    inv = new THREE.Matrix4(),
    UP = new THREE.Vector3(0, 1, 0);
  function poseRig() {
    inv.copy(hero.matrixWorld).invert();
    for (const o of rigView.children) {
      const { at, from, to } = o.userData;
      if (at) {
        at.getWorldPosition(o.position).applyMatrix4(inv);
        continue;
      }
      from.getWorldPosition(A).applyMatrix4(inv);
      if (to.isBone) to.getWorldPosition(B);
      else B.copy(to).applyMatrix4(from.matrixWorld);
      B.applyMatrix4(inv).sub(A);
      const l = B.length();
      o.position.copy(A);
      o.scale.setScalar(l);
      o.quaternion.setFromUnitVectors(UP, B.divideScalar(l));
    }
  }
  // 받침대
  const stand = new THREE.Mesh(
    new THREE.CircleGeometry(3.4, 96).rotateX(-Math.PI / 2),
    new THREE.MeshStandardMaterial({ color: 0x15181a, roughness: 0.6, metalness: 0, transparent: true, envMapIntensity: 0.25 }),
  );
  stand.material.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec2 vR;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvR = position.xz;');
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec2 vR;')
      .replace(
        '#include <map_fragment>',
        'float r = length(vR), a = atan(vR.y, vR.x), tick = step(.985, cos(a*36.))*smoothstep(.02, .0, abs(r-1.24)-.03); diffuseColor.a *= smoothstep(3.3, 1.1, r); diffuseColor.rgb += .10*(smoothstep(.006, .0, abs(r-1.2))+tick);',
      );
  };
  stand.receiveShadow = true;
  stand.visible = false;
  scene.add(stand);
  const keep = new Set([...ROOM, stand]);
  let saved = null;
  function studio(on) {
    if (on && !saved) {
      saved = [];
      for (const o of scene.children) if (!keep.has(o) && !o.isLight) saved.push([o, o.visible]);
      saved.forEach(([o]) => (o.visible = false));
      stand.visible = true;
      scene.background.setRGB(0.012, 0.0145, 0.0165);
    } else if (!on && saved) {
      saved.forEach(([o, v]) => (o.visible = v));
      saved = null;
      stand.visible = false;
      scene.background.copy(scene.fog.color);
      partU.uEx.value = P.ex = 0;
      partU.uHide.value = 0;
      dressAs('final');
      sk.forEach((o) => (o.castShadow = !['눈', '불씨'].includes(o.userData.mat)));
    }
  }
  function dressAs(kind) {
    sk.forEach((o, i) => {
      o.material = kind === 'final' ? own.get(o) : lookMaterial(o, kind === 'bone' ? 'clay' : kind);
      wires[i].visible = kind === 'wire';
      if (kind === 'wire') wires[i].material = wireMaterial(o);
    });
    rigView.visible = kind === 'bone';
  }
  function paintModel() {
    document.querySelectorAll('[data-look]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.look === P.look));
    document.querySelectorAll('[data-part]').forEach((b) => {
      b.setAttribute('aria-pressed', +b.dataset.part === P.only);
      b.style.setProperty('--hue', P.look === 'part' ? '#' + hues[b.dataset.part].getHexString() : 'transparent');
    });
    $('all').hidden = P.only < 0;
    $('spin').setAttribute('aria-pressed', P.spin);
    partU.uHide.value = P.only < 0 ? 0 : ~(1 << P.only) & 0xffff;
    dressAs(P.look);
    focus();
  }
  const box = new THREE.Box3();
  /** 고른 부품이 화면에 차도록 카메라가 다가간다 */
  function focus() {
    if (P.only < 0) {
      P.at = null;
      cam.dd = 4.1 + P.exTo * 1.3;
      return;
    }
    box.makeEmpty();
    for (const o of sk) {
      const { aPart: a, position: p } = o.geometry.attributes,
        ix = o.geometry.index.array;
      for (let i = 0; i < ix.length; i += 7) if (a.array[ix[i]] === P.only) box.expandByPoint(A.fromBufferAttribute(p, ix[i]));
    }
    const size = box.getSize(B).length();
    P.at = box.getCenter(new THREE.Vector3());
    cam.dd = clamp(size * 1.35 + 0.35, 0.9, 5.2);
  }
  function modelTick(dt) {
    S.t += dt;
    P.t = (P.t ?? 0) + dt;
    P.ex = damp(P.ex, P.exTo, 6, dt);
    if (P.ex < 0.002) P.ex = 0;
    partU.uEx.value = P.ex;
    const flat = P.ex > 0 || P.only >= 0;
    sk.forEach((o) => (o.castShadow = !flat && !['눈', '불씨'].includes(o.userData.mat)));
    put(motion.step({ W: { 서있기: [1, P.t % dur('서있기'), 1] } }, 'model', dt, 0.5));
    hero.position.set(0, 0, 0);
    hero.rotation.set(0, 0, 0);
    hero.updateMatrixWorld(true);
    cape.step(dt);
    if (rigView.visible) poseRig();
    if (P.spin && !ptr.size && !cam.free) cam.dy += dt * 0.28;
    cam.free = Math.max(0, cam.free - dt);
    const k = 1 - Math.exp(-14 * dt);
    cam.yaw += Math.atan2(Math.sin(cam.dy - cam.yaw), Math.cos(cam.dy - cam.yaw)) * k;
    cam.pitch = damp(cam.pitch, cam.dp, 12, dt);
    cam.dist = damp(cam.dist, cam.dd, 5, dt);
    A.copy(P.at || A.set(0, 1.06 + 0.1 * P.ex, 0));
    cam.at.lerp(A, 1 - Math.exp(-7 * dt));
    const c = Math.cos(cam.pitch);
    camera.position.set(
      cam.at.x + Math.sin(cam.yaw) * c * cam.dist,
      Math.max(cam.at.y + Math.sin(cam.pitch) * cam.dist, 0.08),
      cam.at.z + Math.cos(cam.yaw) * c * cam.dist,
    );
    camera.lookAt(cam.at);
    rig.position.set(0, 0, 0);
    rig.rotation.y = cam.yaw + P.light;
    key.intensity = 2.7;
    moon.intensity = 5.2;
    moon.position.x = 3.4;
    fireRim.intensity = 2.2;
    low.intensity = 0.7;
    for (const l of DIM) l.intensity = 0;
  }
  document.querySelectorAll('[data-look]').forEach((b) =>
    b.addEventListener('click', () => {
      P.look = b.dataset.look;
      paintModel();
    }),
  );
  $('explode').addEventListener('input', (e) => {
    P.exTo = e.target.value / 100;
    if (P.only < 0) cam.dd = 4.1 + P.exTo * 1.3;
  });
  $('lamp').addEventListener('input', (e) => (P.light = (e.target.value / 180) * Math.PI));
  $('spin').addEventListener('click', () => {
    P.spin = !P.spin;
    paintModel();
  });
  $('all').addEventListener('click', () => {
    P.only = -1;
    paintModel();
  });
  return {
    P,
    open() {
      studio(true);
      view.tick = modelTick;
      view.key = () => {};
      view.near = 0.55;
      Object.assign(cam, { yaw: 0.45, dy: 0.45, pitch: 0.02, dp: 0.02, dist: 5, dd: 4.1, shake: 0, bob: 0 });
      cam.at.set(0, 1.06, 0);
      hero.position.set(0, 0, 0);
      P.only = -1;
      paintModel();
      history.replaceState(null, '', '#model');
    },
    close: () => studio(false),
  };
}
