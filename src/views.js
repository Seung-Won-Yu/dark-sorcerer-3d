// 화면을 바꾸는 일(주소의 # 포함)과 두 화면: 동작 하나하나를 돌려 보는 '동작 보기', 모델을 뜯어 보는 '모델링 보기'
import * as THREE from 'three';
import { $, WALK, RUN, BACK, FLY, clamp, damp, lessMotion } from './base.js';
import { view, scene, camera, renderer, hero, resize } from './screen.js';
import { rig, key, moon, fireRim, low, blast, ember, torch, throneLight, braziers } from './light.js';
import { slope, SEAT } from './ground.js';
import { cam, ptr } from './follow.js';
import { partU } from './skin.js';
import { sound } from './audio.js';
import { S, motion, clips, bones, cape, contact, dur, put, tipAt } from './hero.js';
import { RULE, begin, silence } from './acts.js';
import { setStage, dispel, fires } from './room.js';
import { thud } from './walk.js';
import { finish } from './finish.js';
import { input } from './keys.js';
import { setupShow } from './show.js';
import { t, seconds } from './lang.js';

const FPS = 30;
/** [동작, 화면에 보일 이름, 한 줄 설명] */
const GROUPS = [
  [
    '마법',
    [
      ['마법진', '마법진', '지팡이로 바닥을 찍고 왼손을 들어 올려 터뜨린다'],
      ['부양', '떠오르기', '발끝을 늘어뜨린 채 공중에 멈춰 있다'],
      ['활공', '날기', '몸을 눕혀 미끄러지듯 난다'],
      ['순간이동', '순간이동', '재처럼 흩어졌다가 다른 자리에서 모인다'],
      ['치켜들기', '번개 부르기', '지팡이를 하늘로 쳐든다'],
      ['손뻗기', '기운 모으기', '왼손에 불을 끌어모은다'],
      ['겨누기', '불꽃 쏘기', '지팡이 끝을 겨눠 쏜다'],
    ],
  ],
  [
    '몸짓',
    [
      ['망토젖히기', '망토 젖히기', '왼손으로 자락을 잡아 뒤로 떨친다'],
      ['불끄기', '불 끄기', '주먹을 쥐면 성의 불이 차례로 꺼진다'],
      ['턱괴기', '턱 괴기', '왕좌에 기대어 지루한 듯 내려다본다'],
    ],
  ],
  [
    '이동',
    [
      ['서있기', '서 있기', '숨 쉬고 고개를 돌린다'],
      ['걷기', '걷기', '한 걸음 0.69 m'],
      ['뛰기', '뛰기', '초속 3.5 m'],
      ['뒷걸음', '뒷걸음', '앞을 보며 물러난다'],
      ['돌아서기', '돌아서기', '지팡이를 짚고 뒤로 돈다'],
    ],
  ],
  [
    '공격',
    [
      ['베기', '베기', '지팡이를 두 번 휘두른다'],
      ['내려찍기', '내려찍기', '바닥이 갈라지도록 찍는다'],
    ],
  ],
  [
    '맞기',
    [
      ['피격', '가슴에 맞기', '상체가 뒤로 젖혀진다'],
      ['피격옆', '옆구리에 맞기', '한쪽으로 휘청인다'],
      ['피격머리', '머리에 맞기', '고개가 돌아간다'],
      ['피격무릎', '무릎 꿇기', '버티다 한쪽 무릎을 꿇는다'],
      ['피격막기', '막아 내기', '팔로 막고 털어 낸다'],
    ],
  ],
  [
    '왕좌',
    [
      ['앉기', '앉기', '망토를 걷고 앉는다'],
      ['앉아있기', '앉아 있기', '턱을 들고 내려다본다'],
      ['일어서기', '일어서기', '지팡이를 짚고 일어선다'],
    ],
  ],
];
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

/** 초마다 나아가는 거리(m) */
const SPEED = { 걷기: WALK.v, 뛰기: RUN.v, 뒷걸음: -BACK.v, 활공: FLY.v },
  LAMPS = { key, moon, fireRim, low, dim: [blast, ember, torch, throneLight, ...braziers] },
  /** 모델링 화면에서 성을 치워도 남는 것 */
  ROOM = [hero, rig, torch.target, ...LAMPS.dim];

/** sk: 몸을 이루는 그물, parts: 부품마다 이름과 범위 */
export function setupViews(sk, parts) {
  const names = {};
  // ───────── 동작 보기
  const M = { n: '마법진', t: 0, speed: 1, play: true, loop: true, seq: 0, rest: 0, z: -8, yaw: 0, path: false };
  const list = $('clips');
  for (const [title, items] of GROUPS) {
    const g = document.createElement('div');
    g.className = 'group';
    const h = document.createElement('h2');
    h.textContent = t(title);
    g.append(h);
    for (const [n, label, note] of items) {
      names[n] = [label, note];
      const b = document.createElement('button');
      b.className = 'row';
      b.dataset.clip = n;
      b.innerHTML = `<span>${t(label)}</span><i>${seconds(dur(n))}</i>`;
      b.addEventListener('click', () => pick(n));
      g.append(b);
    }
    list.append(g);
  }
  const order = GROUPS.flatMap(([, i]) => i.map(([n]) => n)),
    moving = new Set(['걷기', '뛰기', '뒷걸음', '활공']),
    seated = new Set(['앉기', '앉아있기', '턱괴기', '일어서기']),
    flying = new Set(['부양', '활공']);
  function pick(n, t = 0) {
    if (n !== '불끄기') fires(true);
    M.n = n;
    M.t = t;
    M.play = true;
    M.seq++;
    place();
    start();
    paintMotion();
    list.querySelector(`[data-clip="${n}"]`)?.scrollIntoView({ block: 'nearest', inline: 'nearest' });
    history.replaceState(null, '', '#motion=' + encodeURIComponent(n));
  }
  /** 동작마다 서는 자리. 앉는 동작은 왕좌에서 한다 */
  function place() {
    const sit = seated.has(M.n);
    if (sit) hero.position.copy(SEAT);
    else if (M.sat || M.first || !moving.has(M.n) || Math.abs(hero.position.x) > 1) hero.position.set(0, 0, -8);
    hero.position.y = slope(hero.position.z);
    if (sit !== !!M.sat || M.first) {
      cam.at.copy(hero.position).y += 1.1;
      cam.dy = cam.yaw = sit ? 0.42 : 0.5;
      cam.dp = cam.pitch = sit ? -0.02 : 0.02;
      cam.dd = cam.dist = sit ? 3.9 : 4.3;
    }
    M.sat = sit;
    M.first = false;
    S.head = 0;
  }
  /** 처음부터 다시: 소리와 효과가 나올 준비를 한다 */
  function start() {
    silence();
    S.att = begin(M.n, M.t, M.speed === 1 && M.play);
    S.head = 0;
    M.base = hero.position.clone();
  }
  const path = new THREE.Group();
  hero.add(path);
  const pathMat = [0xff9a4c, 0x59f08a, 0xb9c4d0, 0xb9c4d0].map(
    (c) => new THREE.LineBasicMaterial({ color: c, transparent: true, opacity: 0.85, depthTest: false, toneMapped: false }),
  );
  /** 지팡이 끝·왼손·두 발이 지나는 길 */
  function drawPath() {
    path.children.forEach((l) => l.geometry.dispose());
    path.clear();
    path.visible = M.path;
    if (!M.path || M.pathOf === undefined) return;
    const c = clips[M.n],
      P = [[], [], [], []],
      inv = new THREE.Matrix4(),
      v = new THREE.Vector3();
    for (let f = 0; f < c.frames; f++) {
      motion.write(motion.eval({ [M.n]: [1, f / FPS] }, motion.out));
      hero.updateMatrixWorld(true);
      inv.copy(hero.matrixWorld).invert();
      P[0].push(v.copy(tipAt()).applyMatrix4(inv).clone());
      ['HandL', 'FootL', 'FootR'].forEach((b, i) => P[i + 1].push(bones[b].getWorldPosition(v).applyMatrix4(inv).clone()));
    }
    P.forEach((p, i) => {
      const l = new (c.loop ? THREE.LineLoop : THREE.Line)(new THREE.BufferGeometry().setFromPoints(p), pathMat[i]);
      l.renderOrder = 20;
      l.frustumCulled = false;
      path.add(l);
    });
  }
  const still = {
    want: false,
    busy: true,
    bk: false,
    still: false,
    Q: null,
    diff: 0,
    wm: 1,
    bw: 0,
    us: 0,
    g: 1,
    aw: 0,
    tw: 0,
    sw_: 0,
    air: false,
    ix: 0,
    iy: 0,
  };
  function motionTick(real) {
    const c = clips[M.n],
      D = dur(M.n),
      hold = M.scrub || !M.play,
      dt = hold ? 0 : real * M.speed,
      was = M.t;
    view.still = hold; // 한 장씩 볼 때 갑옷 틈의 빛도 그 장에 맞춘다
    S.t += dt;
    M.t += dt;
    if (c.loop) {
      if (M.t >= D) M.t %= D;
    } else if (M.t >= D) {
      M.t = D;
      M.rest += real;
      if (M.rest > 0.45) {
        M.rest = 0;
        if (M.loop) {
          M.t = 0;
          M.seq++;
          if (M.n === '순간이동' && Math.abs(hero.position.z + 8) > 40) place();
          start();
        } else {
          M.play = false;
          paintMotion();
        }
      }
    }
    S.att.t = M.t;
    S.att.out = false;
    S.attW = 1;
    S.fl = flying.has(M.n);
    S.flW = S.fl ? 1 : damp(S.flW, 0, 6, real);
    S.v = M.n in SPEED && !hold ? Math.max(SPEED[M.n], 0) : 0;
    S.turn = S.bv = S.look = 0;
    if (M.n in SPEED) {
      hero.position.z += SPEED[M.n] * (hold ? M.t - was : dt);
      if (hero.position.z > 380 || hero.position.z < -17) hero.position.z = -8;
      hero.position.y = 0;
      const C = contact[M.n];
      if (C && !hold)
        C.forEach((x, i) => (was / D <= M.t / D ? x > was / D && x <= M.t / D : x > was / D || x <= M.t / D) && step(i));
    }
    if (c.yaw) {
      const Y = c.yaw,
        i = Math.min(M.t * FPS, Y.length - 1.01),
        k = Math.floor(i);
      S.head = -Math.PI * (1 - (Y[k] + (Y[k + 1] - Y[k]) * (i - k)) / 180);
    } else if (M.n !== '순간이동') S.head = 0;
    if (hold) motion.cut();
    motion.key ??= 'view';
    put(motion.step({ W: { [M.n]: [1, M.t, M.speed] } }, 'v' + M.seq, dt || 1e-4, 0.5));
    const act = !c.loop;
    finish(
      dt,
      {
        ...still,
        wm: M.n === '서있기' ? 0 : 1,
        busy: M.n !== '서있기',
        aw: act || M.sat ? 1 : 0,
        us: M.n === '뛰기' ? 1 : 0,
        sw_: M.sat ? 1 : 0,
        air: S.fl,
      },
      real,
    );
    if (!M.scrub) $('seek').value = (M.t / D) * 1000;
    const say = seconds(M.t);
    if (say !== M.say) $('seek').setAttribute('aria-valuetext', (M.say = say));
    $('frame').textContent = `${String(Math.min(Math.round(M.t * FPS), c.frames)).padStart(3, '0')} / ${c.frames}`;
  }
  const step = (i) => {
    const run = M.n === '뛰기';
    thud(i, run ? 2.2 : 1);
    if (M.speed === 1) sound.play('발' + (1 + i + 2 * (Math.random() < 0.5)), { gain: run ? 0.85 : 0.4 });
  };
  function paintMotion() {
    list.querySelectorAll('[data-clip]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.clip === M.n));
    $('clipname').textContent = t(names[M.n][0]);
    $('clipnote').textContent = t(names[M.n][1]);
    $('playpause').textContent = t(M.play ? '멈춤' : '재생');
    document.querySelectorAll('[data-speed]').forEach((b) => b.setAttribute('aria-pressed', +b.dataset.speed === M.speed));
    $('loop').setAttribute('aria-pressed', M.loop);
    $('path').setAttribute('aria-pressed', M.path);
    $('legend').hidden = !M.path;
    const D = dur(M.n);
    $('marks').replaceChildren(
      ...(RULE[M.n]?.hit || []).map((h) => {
        const i = document.createElement('i');
        i.style.left = (h / D) * 100 + '%';
        return i;
      }),
    );
    if (M.pathOf !== M.n + M.path) {
      M.pathOf = M.n + M.path;
      drawPath();
    }
  }
  const toggle = () => {
    M.play = !M.play;
    if (!M.play) silence();
    if (M.play && !clips[M.n].loop && M.t >= dur(M.n) - 0.02) {
      M.t = 0;
      start();
    }
    paintMotion();
  };
  const seek = (t) => {
    const D = dur(M.n);
    if (M.n in SPEED) hero.position.z += SPEED[M.n] * (t - M.t);
    M.t = clamp(t, 0, D);
    M.rest = 0;
    silence();
    S.att = begin(M.n, M.t, false);
    motion.cut();
  };
  $('playpause').addEventListener('click', toggle);
  $('loop').addEventListener('click', () => {
    M.loop = !M.loop;
    paintMotion();
  });
  $('path').addEventListener('click', () => {
    M.path = !M.path;
    paintMotion();
  });
  document.querySelectorAll('[data-speed]').forEach((b) =>
    b.addEventListener('click', () => {
      M.speed = +b.dataset.speed;
      silence(); // 이미 튼 소리는 바뀐 빠르기와 맞지 않는다
      paintMotion();
    }),
  );
  document.querySelectorAll('[data-angle]').forEach((b) =>
    b.addEventListener('click', () => {
      cam.dy = cam.yaw + Math.atan2(Math.sin(+b.dataset.angle - cam.yaw), Math.cos(+b.dataset.angle - cam.yaw));
      cam.dp = 0;
      cam.free = 9;
    }),
  );
  $('seek').addEventListener('input', () => {
    M.scrub = true;
    seek(($('seek').value / 1000) * dur(M.n));
  });
  for (const e of ['change', 'pointerup']) $('seek').addEventListener(e, () => (M.scrub = false));

  // ───────── 모델링 보기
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
    const L = LAMPS;
    L.key.intensity = 2.7;
    L.moon.intensity = 5.2;
    L.moon.position.x = 3.4;
    L.fireRim.intensity = 2.2;
    L.low.intensity = 0.7;
    L.dim.forEach((l) => (l.intensity = 0));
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

  // ───────── 화면 바꾸기
  const show = setupShow();
  function open(name, withIntro = false) {
    if (name === view.name && view.started) return;
    view.started = true;
    const from = view.name;
    view.pre = view.aim = null;
    const smooth = from === 'show' && name === 'play' && show.leave();
    if (from === 'show' && !smooth) show.close();
    view.name = name;
    view.still = false;
    document.body.dataset.view = name;
    if (name !== 'show') delete document.body.dataset.show; // 처음부터 다른 화면으로 들어온 때에도 머리줄이 보이게
    document
      .querySelectorAll('[data-view-to]')
      .forEach((b) => b.setAttribute('aria-current', b.dataset.viewTo === name ? 'page' : 'false'));
    input.keys.clear();
    if (smooth) {
      view.key = view.shift = null;
      view.fov = 38;
      view.near = 1.4;
      return;
    }
    silence();
    Object.assign(S, {
      att: null,
      attW: 0,
      next: null,
      sit: null,
      sitW: 0,
      chin: false,
      chinW: 0,
      tn: null,
      tnW: 0,
      fl: false,
      flW: 0,
      v: 0,
      bv: 0,
      turn: 0,
      gone: 0,
      mgHold: 0,
      look: 0,
      nod: 0,
      rest: 0,
    });
    dispel();
    show.reset();
    setStage();
    path.visible = false;
    studio(name === 'model');
    motion.cut();
    motion.key = null;
    view.key = view.tick = null;
    view.near = name === 'play' ? 1.4 : 1.15;
    view.fov = name === 'play' ? 38 : 46;
    view.shift = name === 'play' || name === 'show' ? null : (w) => (w > 760 ? [-132, 40] : [0, name === 'model' ? 96 : 84]);
    cam.free = 0;
    if (name === 'motion') {
      view.tick = motionTick;
      view.key = motionKey;
      M.first = true;
      M.pathOf = undefined;
      pick(M.n);
    } else if (name === 'model') {
      view.tick = modelTick;
      view.key = () => {};
      view.near = 0.55;
      Object.assign(cam, { yaw: 0.45, dy: 0.45, pitch: 0.02, dp: 0.02, dist: 5, dd: 4.1, shake: 0, bob: 0 });
      cam.at.set(0, 1.06, 0);
      hero.position.set(0, 0, 0);
      P.only = -1;
      paintModel();
      history.replaceState(null, '', '#model');
    } else if (name === 'show') show.open(withIntro);
    else {
      hero.position.set(0, 0, -11);
      S.head = 0;
      Object.assign(cam, { yaw: 0.42, dy: 0.42, pitch: -0.12, dp: -0.12, dist: 4.3, dd: 4.3, shake: 0, bob: 0 });
      cam.at.set(0, 1.12, -11);
    }
    resize();
  }
  function motionKey(e) {
    const i = order.indexOf(M.n);
    if (e.code === 'Space') toggle();
    else if (e.code === 'ArrowRight' || e.code === 'ArrowLeft') {
      M.play = false;
      seek(M.t + (e.code === 'ArrowRight' ? 1 : -1) / FPS);
      paintMotion();
    } else if ((e.code === 'ArrowDown' || e.code === 'ArrowUp') && !e.repeat)
      pick(order[(i + (e.code === 'ArrowDown' ? 1 : order.length - 1)) % order.length]);
    else return;
    e.preventDefault();
  }
  // 마우스로 누른 단추에 초점이 남으면 Space가 그 단추를 다시 누르게 된다
  for (const p of document.querySelectorAll('.panel, .deck, .bar, .show, #duel'))
    p.addEventListener('click', (e) => e.detail > 0 && document.activeElement?.blur());
  document.querySelectorAll('[data-view-to]').forEach((b) =>
    b.addEventListener('click', (e) => {
      if (e.metaKey || e.ctrlKey || e.shiftKey) return; // 새 창으로 열기는 브라우저에 맡긴다
      e.preventDefault();
      if (b.dataset.viewTo !== view.name) history.pushState(null, '', b.hash);
      open(b.dataset.viewTo);
    }),
  );
  /** 주소의 # 뒤를 보고 화면을 연다. 뒤로 가기와 공유한 주소가 여기로 온다 */
  const route = (first) => {
    let h = '';
    try {
      h = decodeURIComponent(location.hash.slice(1));
    } catch {
      // 잘못 옮겨 적은 주소면 첫 화면을 연다
    }
    const [name, clip] = h.split('=');
    if (name === 'motion' && clip in clips) M.n = clip;
    if (name === 'motion' && view.name === 'motion' && clip in clips) pick(clip);
    else open(['play', 'motion', 'model'].includes(name) ? name : 'show', first === true && name !== 'show'); // 등장 장면은 처음 들어올 때만
  };
  addEventListener('popstate', route);
  route(true);
  return { open, pick, M, P, show };
}
