// 동작 보기: 동작 하나하나를 골라 되풀이하고, 한 장씩 넘기고, 지나는 길을 그려 본다
import * as THREE from 'three';
import { $, WALK, RUN, BACK, FLY, clamp, damp } from './base.js';
import { view, hero } from './screen.js';
import { slope, SEAT } from './ground.js';
import { cam } from './follow.js';
import { sound } from './audio.js';
import { S, motion, clips, bones, contact, dur, put, tipAt } from './hero.js';
import { RULE, begin, silence } from './acts.js';
import { fires } from './room.js';
import { thud } from './walk.js';
import { finish } from './finish.js';
import { t, seconds } from './lang.js';

const FPS = 30;
/** 초마다 나아가는 거리(m) */
const SPEED = { 걷기: WALK.v, 뛰기: RUN.v, 뒷걸음: -BACK.v, 활공: FLY.v };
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

export function setupMotionView() {
  const names = {};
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
  return {
    M,
    pick,
    open() {
      view.tick = motionTick;
      view.key = motionKey;
      M.first = true;
      M.pathOf = undefined;
      pick(M.n);
    },
    close() {
      path.visible = false;
      motion.key = null;
    },
  };
}
