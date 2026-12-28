// 조립하는 곳: 자료를 받아 성과 인물을 세우고, 누른 키와 단추를 동작·마법·소리로 잇는다
import * as THREE from 'three';
import { $, V3, WALK, RUN, BACK, TZ, BAY, HALF, clamp, lerp, smoothstep, damp, wrap, lessMotion } from './base.js';
import * as screen from './screen.js';
import { view, renderer, scene, camera, hero, composer, mirror, film, blends, draw, resize, lens, lensTo } from './screen.js';
import { rig, key, moon, fireRim, low, braziers, ember, blast, throneLight, torch, warm } from './light.js';
import { flash, flare, FIRE, COLD, WITCHFIRE } from './light.js';
import { zone, slope, solids, boxes, wallThrone, collide, around } from './ground.js';
import { cam, ptr, aimCamera } from './follow.js';
import { buildHall, placeBays, panes } from './hall.js';
import { wardrobe, bodyDoubles, buildBody } from './body.js';
import { clothDouble } from './cloth.js';
import { patchSkeleton } from './skeleton.js';
import { legs } from './legs.js';
import { floorU } from './floor.js';
import { flameU } from './flame.js';
import { Sparks, Bolts, Breath, Dust, Mist, Trail } from './fx.js';
import { detailTexture, skinU } from './skin.js';
import { Sound } from './sound.js';
import { TRACKS } from './music.js';
import { setupViews } from './views.js';
import { Circle, Shards, magicU, tint } from './magic.js';
import { Storm } from './storm.js';
import { Statues, AT } from './statue.js';
import { foeDoubles, Rubble } from './foe.js';
import { Duel } from './duel.js';
import { painted, rehearse, reflections, settled } from './warm.js';
import { Seams, setLeak } from './seam.js';
import { Ravens, gust, windU } from './life.js';
import { unpackHero, unpackMore, unpackRoom, unpackFoe } from './pack.js';
import { Motion } from './motion.js';
import { setupHud } from './hud.js';
import { setupPhoto } from './photo.js';
import { t, either } from './lang.js';
import { guard, lastPlace } from './revive.js';
import { bytes, unzip, flow, unpackEnv, texture, textured, sharpen, onProgress, isSmall } from './assets.js';

/** 번개는 화면에 보이는 창 너머에 치고, 창으로 드는 빛과 그림자는 달빛과 같은 쪽에서 온다 */
const storm = new Storm({
    camera,
    hero,
    light: (v) =>
      v
        .set(moon.position.x, moon.position.y - 1, moon.position.z)
        .applyAxisAngle(rig.up, rig.rotation.y)
        .normalize(),
    soft: () => lessMotion.matches,
  }),
  statues = new Statues(scene);
// ───────── 효과
const sparks = new Sparks(scene),
  bolts = new Bolts(scene),
  coldBolts = new Bolts(scene, 7, 9),
  zaps = new Bolts(scene, 7, 9),
  zapAt = V3(),
  breath = new Breath(scene),
  dust = new Dust(scene),
  circle = new Circle(scene),
  shards = new Shards(scene),
  ravens = new Ravens(scene),
  trail = new Trail(scene),
  rnd = (a, b) => a + Math.random() * (b - a);

// ───────── 조작
const input = { keys: new Set(), joy: null },
  MAP = {
    ArrowUp: 'u',
    KeyW: 'u',
    ArrowDown: 'd',
    KeyS: 'd',
    ArrowLeft: 'l',
    KeyA: 'l',
    ArrowRight: 'r',
    KeyD: 'r',
    ShiftLeft: 'run',
    ShiftRight: 'run',
    KeyX: 'back',
  },
  ACT = {
    KeyJ: '베기',
    KeyK: '내려찍기',
    KeyL: '겨누기',
    KeyU: '치켜들기',
    KeyI: '손뻗기',
    KeyO: '마법진',
    KeyE: '순간이동',
    Space: '부양',
    KeyH: '피격',
    KeyF: '왕좌',
    KeyT: '턱괴기',
    KeyV: '망토젖히기',
    KeyG: '불끄기',
    KeyR: '석상',
  };
const sound = new Sound(); // 자료를 받기 전에 눌러도 그때부터 소리를 낼 수 있게 먼저 만든다
const wake = () => sound.wake();
if (window.early) wake(); // 이 코드를 받기 전에 이미 들어가기를 눌렀다
for (const e of ['pointerdown', 'pointerup', 'touchend', 'click', 'keydown']) addEventListener(e, wake);
addEventListener('keydown', (e) => {
  if (e.metaKey || e.ctrlKey || e.altKey || e.target.matches?.('input')) return;
  if (e.target.matches?.('button') && (e.code === 'Space' || e.code === 'Enter')) return; // 고른 단추를 누르는 키
  if (e.code === 'Escape') unfold(false);
  if (e.code === 'KeyM' && !e.repeat) mute();
  if (e.code === 'KeyN' && !e.repeat) quiet();
  if (photo?.on) return photo.key(e, MAP[e.code]);
  if (e.code === 'KeyP' && !e.repeat) return photo?.open();
  if (view.key) return view.key(e);
  if (MAP[e.code]) {
    input.keys.add(MAP[e.code]);
    e.preventDefault();
  } else if (ACT[e.code]) {
    if (e.code === 'Space') e.preventDefault();
    if (!e.repeat) attack(ACT[e.code]);
  }
  mark();
});
addEventListener('keyup', (e) => {
  // Mac은 ⌘를 누르고 있는 동안 뗀 키를 알려 주지 않는다. ⌘를 뗄 때 모두 뗀 것으로 친다
  for (const k of e.key === 'Meta' ? Object.values(MAP) : [MAP[e.code]]) {
    photo?.up(k);
    input.keys.delete(k);
  }
  mark();
});
addEventListener('blur', () => {
  input.keys.clear();
  mark();
});
const mute = () => {
  if (!sound.ctx) return;
  const on = sound.toggle();
  $('snd').lastChild.textContent = t(on ? '켬' : '끔');
  $('snd').setAttribute('aria-pressed', on);
  $('mus').disabled = !on;
};
/** 음악만 켜고 끈다. 데이터 절약을 켠 기기에서는 처음 켤 때 받는다 */
const quiet = () => {
  if (!sound.on || !sound.music) return;
  const on = sound.music.toggle();
  if (on) loadMusic();
  $('mus').lastChild.textContent = t(on ? '켬' : '끔');
  $('mus').setAttribute('aria-pressed', on);
};
$('snd').addEventListener('click', mute);
$('mus').addEventListener('click', quiet);
document.addEventListener('visibilitychange', () => sound.sleep(document.hidden));
const { mark, unfold } = setupHud({ input, attack });
// ───────── 동작
const S = {
  fl: false, // 떠 있는가
  flW: 0,
  ft: 0,
  mg: 0, // 마법의 기운: 0이면 불빛이 주황, 1이면 온 방의 불이 녹색으로 바뀐다
  mgHold: 0,
  gone: 0, // 흩어진 정도(순간이동)
  id: 0,
  v: 0,
  head: 0,
  turn: 0,
  phase: 0,
  idle: 0,
  lean: 0,
  pitch: 0,
  acc: 0,
  att: null,
  attW: 0,
  look: 0,
  nod: 0,
  rest: 0,
  alive: 0,
  tn: null,
  tnW: 0,
  bv: 0,
  bp: 0,
  sit: null,
  sitW: 0,
  scene: null, // 싸움에서 이기거나 진 장면(win·lose)
  chin: false, // 왕좌에서 턱을 괴고 있는가
  chinW: 0,
  words: false, // 지난번에 외운 주문
  stop: 0, // 부딪히는 순간 멎어 있는 시간
  bored: 12, // 이만큼(초) 가만히 서 있으면 망토를 젖힌다
  step: 0,
  y: [0, 0],
  yv: [0, 0],
  t: 0,
};
let grip = null,
  cape = null,
  mist,
  motion,
  shapes = [],
  clips,
  bones,
  startPhase = 0,
  startBack = 0,
  seams,
  tipL,
  midL,
  glow = {},
  mouthAt,
  duel = null,
  ready = false;
const mouth = new THREE.Matrix4();
const q1 = new THREE.Quaternion(),
  v1 = V3(),
  v2 = V3(),
  v3 = V3(),
  tip = V3(),
  mid = V3(),
  oldTip = V3();
/** 정한 동작들을 섞어 뼈와 천에 바로 적는다(이음새 없이) */
function pose(W) {
  put(motion.eval(W, motion.out));
}
/** 자잘한 천 주름은 화면이 뜬 뒤에 받는다. on이 되면 k가 1까지 차오르며 스며든다 */
const folds = { on: false, k: 0 };
/** 계산한 자세를 뼈와 모양 세기에 옮긴다 */
function put(p) {
  motion.write(p);
  for (const [w, from, have] of shapes) for (let i = 0; i < w.length; i++) w[i] = p.w[from + i] * (i < have ? 1 : folds.k);
}
const RULE = {
  베기: { hit: [0.733, 1.6], free: 0.85, rate: 1.12 },
  내려찍기: { hit: [1.3], free: 1.0, rate: 1.12 },
  겨누기: { hit: [1.033], free: 0.75, rate: 1.05 },
  치켜들기: { hit: [1.533], free: 0.95, rate: 1.05 },
  손뻗기: { hit: [2.333], free: 0.6, rate: 1.12 },
  마법진: { hit: [1.2, 3.25], free: 0.5, rate: 1.08, voice: [['내려찍기'], ['치켜들기', { gain: 0.8, rate: 0.9 }]] },
  순간이동: { hit: [0.8], free: 0.42, rate: 1.1, from: 0, voice: [['겨누기', { gain: 0.75, rate: 0.72 }]] },
  망토젖히기: { hit: [1.167], free: 1.0, rate: 1.05, voice: [['천', { gain: 1.4, rate: 0.72 }]] },
  불끄기: { hit: [1.5], free: 0.7, rate: 1.05, voice: [['손뻗기', { gain: 0.5, rate: 0.75 }]] },
};
/** 떠 있을 때는 하체는 그대로 떠 있고 상체로만 주문을 쓴다. 여기 없는 동작은 땅에 내려와서 한다 */
const AIR = new Set(['베기', '겨누기', '치켜들기', '손뻗기', '순간이동', '불끄기', '피격', '피격옆', '피격머리', '피격막기']),
  FLY = { v: 2.7, fast: 5.2 };
/** 공격 맞기: 누를 때마다 다른 동작. dir [앞, 왼쪽] 날아오는 쪽, at 맞는 자리, again 다시 맞을 수 있는 때 */
const HITS = {
    피격: { dir: [1, 0], p: 1, again: 0.95, tone: 1 },
    피격옆: { dir: [0.25, 1], p: 0.95, again: 1.0, tone: 0.94 },
    피격막기: { dir: [1, 0.12], p: 0.6, again: 1.0, tone: 1.24 },
    피격머리: { dir: [0.75, 0.7], p: 0.8, again: 1.0, tone: 1.12 },
    피격무릎: { dir: [1, 0], p: 1.5, again: 2.75, tone: 0.8 },
  },
  bag = Object.keys(HITS);
const KNEEL = 1.75; // 무릎을 다 꿇은 때
let lastHit;
for (const n in HITS) RULE[n] = { hit: [0.4], free: n === '피격무릎' ? 2.55 : 1.5, rate: 1, from: 0 };
function nextHit() {
  if (!bag.length) {
    bag.push(...Object.keys(HITS));
    for (let i = bag.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [bag[i], bag[j]] = [bag[j], bag[i]];
    }
    if (bag[0] === lastHit) bag.push(bag.shift());
  }
  return (lastHit = bag.shift());
}
const hitAt = (n, o) => {
    const B = (b, x, y, z) => o.set(x, y, z).applyMatrix4(bones[b].matrixWorld);
    return n === '피격막기'
      ? B('HandL', 0, -0.06, 0.05)
      : n === '피격머리'
        ? B('Head', 0.1, 0.1, 0.12)
        : n === '피격옆'
          ? B('Spine', 0.2, 0.08, 0.08)
          : B('Chest', 0, 0.12, 0.2);
  },
  hitDir = (n, o) => {
    if (S.att?.from) return o.subVectors(S.att.from, hero.position).setY(0).normalize(); // 석상에게 맞으면 그쪽에서 온다
    const [a, b] = HITS[n].dir,
      s = Math.sin(S.head),
      c = Math.cos(S.head);
    return o.set(s * a + c * b, 0, c * a - s * b).normalize();
  };
function attack(n, as, own) {
  if (!ready || (S.scene && !own && n !== '석상')) return; // 이기고 지는 장면 동안에는 제 할 일만 한다
  if (n === '왕좌') return throne();
  if (n === '부양') return float();
  if (n === '턱괴기') return chin();
  if (n === '석상') return duel.call();
  if (S.sit) {
    if (S.sit.m === 'go' || S.sit.m === 'turn') S.sit = null;
    else if (n !== '불끄기' || S.sit.m !== 'on') return; // 앉은 채로는 손짓 하나만 한다
  }
  if (S.att && !S.att.out && S.att.t < (n === '피격' && HITS[S.att.n] ? HITS[S.att.n].again : S.att.free)) {
    S.next = { n, as, t: S.t };
    return;
  }
  S.next = null;
  if (n === '피격') n = as || nextHit();
  if (S.fl && !AIR.has(n)) S.fl = false;
  silence();
  S.att = S.sit ? fromSeat(n) : begin(n);
  trail.cut();
}
/** 석상에게 맞는다. 맞을 수 없는 때면 false. lead는 닿기까지 남은 시간 */
function struck(n, { from, at, far, lead, last }) {
  if (!ready || view.name !== 'play' || S.gone > 0.25) return false;
  if (S.att && !S.att.out && HITS[S.att.n] && S.att.t < 0.9) return false; // 막 맞은 뒤에는 다시 맞지 않는다
  if (S.sit) {
    if (S.sit.m !== 'on' && S.sit.m !== 'go') return false;
    if (S.sit.m === 'on') return (rise(), false);
    S.sit = null;
  }
  if (last) S.fl = false; // 마지막 일격이면 떠 있다가도 떨어진다
  if (S.fl && !AIR.has(n)) n = '피격';
  S.next = null;
  silence();
  S.att = Object.assign(begin(n, 0.4 - lead), { from: far ? from.clone() : at.clone(), melee: !far });
  trail.cut();
  return true;
}
/** 지금 동작에 맞춰 틀어 둔 소리를 멈춘다. 아직 나지 않은 것까지 */
const silence = () => S.att?.voice.forEach((v) => v?.stop());
/** 동작 하나를 t초부터 시작할 때 필요한 값. loud면 소리도 맞춰 튼다 */
function begin(n, t = RULE[n]?.from ?? clips[n].span?.[0] ?? 0, loud = true) {
  const c = clips[n],
    R = RULE[n] || { hit: [], free: 0, rate: 1 },
    last = R.hit.at(-1) || 0,
    wait = (h) => (h - t) / R.rate,
    end = c.span?.[1] ?? dur(n),
    voice = [];
  const say = (name, o) => loud && voice.push(sound.play(name, o));
  R.hit.forEach((h, i) =>
    say(n === '베기' ? '베기' + (i + 1) : HITS[n] ? '피격' : R.voice ? R.voice[i][0] : n, {
      delay: wait(h),
      ...R.voice?.[i][1],
      ...(HITS[n] ? { rate: HITS[n].tone * rnd(0.97, 1.03), gain: Math.min(0.75 + 0.25 * HITS[n].p, 1.1) } : {}),
    }),
  );
  if (n === '마법진') {
    say('손뻗기', { delay: wait(3.13), gain: 0.9, rate: 0.85 });
    if (loud) say('주문' + (1 + (S.words = !S.words)), { delay: wait(3.2), gain: 0.85 }); // 마지막 외침이 터지는 순간에 맞는다
  }
  if (n === '순간이동') {
    say('천', { delay: 0.1, gain: 0.9 });
    say('천', { delay: 0.85, gain: 0.7, rate: 1.15 });
  }
  if (n === '피격막기') say('베기1', { delay: 1.62, gain: 0.55, rate: 1.1 });
  if (n === '피격무릎') {
    say('짚음', { delay: 1.12, gain: 1, rate: 0.8 });
    say('천', { delay: 0.8, gain: 0.7 });
  }
  return {
    n,
    id: ++S.id,
    t,
    end,
    hits: R.hit.map((h) => ({ h, done: h < t })),
    free: Math.min(last + R.free - (n === '베기' ? 0.25 : 0), end - 0.35),
    rate: R.rate,
    ease: n === '베기' || n === '내려찍기' || HITS[n] ? 0.17 : 0.28,
    blend: HITS[n] ? 0.36 : n === '베기' || n === '내려찍기' || n === '순간이동' ? 0.32 : 0.45,
    voice,
  };
}
/** 앉은 채로 하는 손짓: 팔걸이에서 바로 들어 올리고, 손을 내리기 전에 팔걸이로 돌아간다 */
function fromSeat(n) {
  S.chin = false;
  return Object.assign(begin(n, 0.55), { end: 2.45, blend: 0.8 });
}
/** 떠오르기와 내려서기 */
function float() {
  if (!ready || S.sit || (S.att && !S.att.out && S.att.t < S.att.free)) return;
  if (S.att) S.att.out = true;
  S.fl = !S.fl;
  if (S.fl) lift();
}
/** 왕좌로 걸어가 돌아서 앉는다. 앉아 있을 때 다시 누르면 일어선다 */
const SEAT = V3(0, 0, TZ - 6.25),
  nearSeat = () => hero.position.distanceTo(SEAT) < 24;
function rise() {
  // 일어서는 동작은 첫 0.2초에 편 왼팔을 팔걸이에서 급히 굽힌다. 턱을 괸 팔에는 그 꺾임이 드러나므로 지나친 데서 시작한다
  Object.assign(S.sit, { m: 'up', t: S.chin ? 0.27 : 0 });
  S.chin = false;
  if (S.att) S.att.out = true;
}
/** 턱을 괴거나 푼다. 서 있었으면 왕좌로 가서 앉은 다음에 괸다 */
function chin() {
  if (S.sit?.m === 'on') lean(!S.chin);
  else if (S.sit) S.sit.chin = !S.sit.chin;
  else {
    throne();
    if (S.sit) S.sit.chin = true;
  }
}
function lean(on) {
  if (S.att) S.att.out = true;
  S.chin = on;
  S.rest = 0;
  sound.play('천', { delay: 0.35, gain: 0.55, rate: 0.9 });
}
const seatClip = (m) => (m === 'down' ? '앉기' : m === 'up' ? '일어서기' : S.chin ? '턱괴기' : '앉아있기');
function throne() {
  if (!S.sit && duel?.target(99)) return; // 싸우는 동안에는 앉지 않는다
  if (S.sit) {
    if (S.sit.m === 'on') rise();
    else if (S.sit.m === 'go') S.sit = null;
    return;
  }
  if (!nearSeat() || (S.att && S.att.t < S.att.free)) return;
  if (S.att) S.att.out = true;
  S.fl = false;
  S.sit = { m: 'go', t: 0 };
}
/** 맞는 순간의 불티·빛·흔들림 */
function strike(A, i) {
  const y = hero.position.y,
    dirS = tip.clone().sub(mid).normalize();
  duel?.swing(A.n, i);
  if (A.n === '내려찍기') {
    const b = butt().setY(y);
    floorU.uHit.value.copy(b);
    floorU.uHitT.value = y > 0.02 ? 99 : 0;
    sparks.ring(b, 150, 4.6, 3.6);
    flare(b.clone().setY(y + 0.35), FIRE, 13, 4.2);
    cam.shake = 1;
    gust(b, 0.9);
    ravens.shock(b, 15);
  } else if (A.n === '베기') {
    cam.shake = Math.max(cam.shake, 0.3 - i * 0.08);
    sparks.burst(tip, 46, 1.5, 5, { life: 0.7 }, v2.copy(tip).sub(oldTip).normalize(), 0.5);
  } else if (A.n === '치켜들기') {
    sparks.burst(tip, 230, 1.2, 6.2, { g: 3.2, life: 1.1 });
    bolts.fire(2.3, 0.75, S.mg > 0.5 ? 2 : 0);
    flare(tip, FIRE, 20, 2.6);
    gust(hero.position, 0.7);
    ravens.shock(hero.position, 22);
    storm.flash(
      [
        [0.1, 1],
        [0.34, 0.6],
        [1.25, 0.7],
      ],
      { bolt: 1 },
    );
    storm.after(0.3, () => statues.flare(1));
    cam.shake = 0.7;
  } else if (A.n === '겨누기') {
    flare(tip, FIRE, 15, 2.2, dirS.clone().multiplyScalar(9));
    cam.shake = 0.45;
  } else if (A.n === '마법진') {
    if (i === 0) {
      const b = butt().setY(y);
      sparks.ring(b, 120, 3.4, 3.0, { hue: 2 });
      flare(b.clone().setY(y + 0.5), WITCHFIRE, 11, 1.6);
      dust.step1(b, y, 4);
      gust(b, 0.7);
      ravens.shock(b, 15);
      cam.shake = 0.8;
    } else {
      hand(v2);
      sparks.ring(hero.position, 260, 6.5, 6, { hue: 2, g: 5 });
      sparks.burst(v2, 160, 1.5, 7, { hue: 2, g: 3, life: 1.1 });
      bolts.fire(2.6, 0.7, 2);
      flare(v2, WITCHFIRE, 26, 2.4);
      storm.flash(
        [
          [0.05, 0.8],
          [0.3, 0.5],
        ],
        { bolt: 0.8 },
      );
      gust(hero.position, 1.5);
      ravens.shock(hero.position, 22);
      cam.shake = 1;
    }
  } else if (A.n === '순간이동') {
    blink();
  } else if (A.n === '망토젖히기') {
    gust(hero.position, 0.9);
    dust.step1(hero.position, y, 3);
    ravens.shock(hero.position, 7);
  } else if (A.n === '불끄기') {
    hand(v2);
    fires(hush.on);
    sparks.burst(v2, 70, 0.6, 3.4, { g: 3, life: 0.7 });
    flare(v2, FIRE, hush.on ? 7 : 16, 5);
    gust(hero.position, 0.8);
    ravens.shock(hero.position, 18);
  } else if (A.n === '손뻗기') {
    hand(v2);
    sparks.burst(v2, 90, 0.8, 4.2, { g: 4, life: 0.8 });
    flare(v2, FIRE, 9, 4.5);
    cam.shake = 0.3;
    duel?.heal();
  } else if (HITS[A.n]) {
    const p = HITS[A.n].p,
      d = hitDir(A.n, V3());
    hitAt(A.n, v2);
    if (A.melee) {
      duel.app.rubble.burst(v2, 9, 1.6, d, 0.045);
      sparks.burst(v2, 60, 1.4, 6, { g: 6, life: 0.5 }, d, 0.9);
      S.stop = 0.06;
    } else if (A.n === '피격막기') {
      sparks.burst(v2, 150, 2.6, 8.5, { hue: 1, g: 5, life: 0.55 }, d, 0.55);
    } else {
      sparks.burst(v2, 130 * p, 1.4, 6 * Math.sqrt(p), { hue: 1, g: 4, life: 0.75 }, d, 0.95);
      coldBolts.fire(0.95 * Math.sqrt(p), 0.65 * p, 1);
    }
    flare(v2.addScaledVector(d, 0.35), A.melee ? FIRE : COLD, (A.melee ? 7 : 16) * p, 3.4);
    cam.shake = Math.min(0.8 * p, 1.1);
  }
}
/** 몸이 다 흩어진 사이에 보는 쪽(또는 누르고 있는 쪽)으로 자리를 옮긴다 */
const BLINK = 5.4;
function free(x, z) {
  let ok = Math.abs(x) <= HALF && z > TZ - 5.9 && z < 398 && !duel?.blocked(x, z, 0.45);
  solids(z, (a, b, r) => (ok &&= Math.hypot(x - a, z - b) > r + 0.45));
  for (const [x0, x1, a, b] of boxes) ok &&= !(x > x0 - 0.45 && x < x1 + 0.45 && TZ - z > a - 0.45 && TZ - z < b + 0.45);
  return ok;
}
function blink() {
  if (S.aim !== null) S.head = S.aim;
  const from = hero.position.clone(),
    sx = Math.sin(S.head),
    cz = Math.cos(S.head);
  let d = BLINK;
  while (d > 0.4 && !free(from.x + sx * d, from.z + cz * d)) d -= 0.15;
  hero.position.x += sx * d;
  hero.position.z += cz * d;
  for (let i = 0; i < 170; i++) {
    const k = Math.random();
    sparks.add(
      from.x + sx * d * k + rnd(-0.2, 0.2),
      from.y + rnd(0.1, 1.9),
      from.z + cz * d * k + rnd(-0.2, 0.2),
      sx * rnd(3, 11),
      rnd(-0.3, 0.8),
      cz * rnd(3, 11),
      rnd(0.15, 0.5),
      { hue: 2, g: 0.6 },
    );
  }
  flare(hero.position.clone().setY(hero.position.y + 1.1), WITCHFIRE, 15, 4);
  gust(hero.position, 0.6);
}
/** 성의 불: on이면 꺼져 있다. z는 손을 쥔 자리, r은 거기서부터 불이 꺼진 거리, k는 어두워진 정도 */
const hush = { on: false, z: 0, r: -9, k: 0 },
  DUSK = { win: 1.2, body: 0.75, eye: 2.4, key: 0.5, moon: 1.35, fire: 0.08 },
  REACH = 52;
function fires(lit) {
  hush.on = !lit;
  if (!lit && view.name === 'play') storm.next = Math.min(storm.next, storm.t + 3.4); // 다 꺼진 어둠 속에 번개가 한 번 친다
}
/** 번개와 천둥. 가까우면 줄기가 보이고 천둥이 바로 따라오고, 멀면 구름만 밝아지고 한참 뒤에 낮게 울린다 */
function thunder(near = Math.random() < (hush.on ? 0.65 : 0.45)) {
  const wait = hush.on ? rnd(8, 15) : rnd(14, 26),
    late = near ? rnd(0.35, 1.2) : rnd(1.8, 3.4);
  if (near)
    storm.flash(
      [
        [0, 1],
        [rnd(0.12, 0.2), 0.8],
      ],
      { bolt: 1, fade: 5, wait },
    );
  else
    storm.flash(
      [
        [0, 0.3],
        [rnd(0.3, 0.5), 0.22],
      ],
      { fade: 2.4, wait },
    );
  sound.play(near ? '천둥' : '먼천둥', { delay: late, gain: near ? 1.05 - 0.3 * late : 0.8, rate: rnd(0.92, 1.06) });
  storm.after(0.25, () => statues.flare(near ? 1 : 0.3));
  if (!near) return;
  ravens.shock(hero.position, 9);
  storm.after(late, () => {
    cam.shake = Math.max(cam.shake, 0.42 - 0.2 * late);
    gust(hero.position, 0.35);
  });
}
/** 폭풍은 조작 화면에서 저절로 이어진다. 전시 화면은 show.js가 때를 정하고, 동작·모델링 보기에서는 치지 않는다 */
function weather(dt) {
  const on = view.name === 'play' || (view.name === 'show' && !storm.hold);
  if (on && storm.t > storm.next && !S.att) thunder();
  storm.step(dt);
  statues.step(dt, S.t, (i) => {
    const d = Math.hypot(AT[i].x - hero.position.x, AT[i].z - hero.position.z),
      dark = hush.r > 0 && Math.abs(AT[i].z - hush.z) < hush.r ? 1 : 0,
      own = duel?.eyes(i) ?? null; // 싸우는 석상은 스스로 눈을 뜬다
    if (own !== null) return own;
    return stage.guard * Math.max(0.75 * (1 - smoothstep(d, 7, 12)), 0.8 * S.sitW, dark, S.mg);
  });
}
/** 불은 가까운 화로부터 하나씩 꺼지고, 다시 켤 때는 먼 데서부터 살아나 다가온다 */
function snuff(dt) {
  const was = hush.r;
  hush.r = hush.on ? Math.min(REACH, hush.r + 17 * dt) : Math.max(-9, hush.r - 30 * dt);
  hush.k = damp(hush.k, hush.on ? 1 : 0, 2.6, dt);
  if (hush.r === was) {
    if (hush.k < 0.002) hush.k = 0;
    hush.z = hero.position.z;
    return;
  }
  const a = Math.min(was, hush.r),
    b = Math.max(was, hush.r),
    k0 = Math.round(-hush.z / BAY);
  for (let k = k0 - 5; k <= k0 + 5; k++)
    for (const [x, o] of [
      [-3.35, 2.5],
      [3.35, 7.5],
    ]) {
      const z = -k * BAY - o,
        d = Math.abs(z - hush.z);
      if (d < a || d >= b || z < TZ) continue;
      sparks.burst(v3.set(x, 1.4, z), hush.on ? 14 : 26, 0.5, hush.on ? 1.6 : 3.2, { g: -0.6, life: 1.1 });
      if (d < 26) sound.play('천', { gain: 0.5 * (1 - d / 32), rate: hush.on ? 1.5 : 1.15 });
    }
}
/** 떠오르는 순간 */
function lift() {
  sparks.ring(hero.position, 90, 2.6, 2.2, { hue: 2, g: 1.5 });
  dust.step1(hero.position, hero.position.y, 3);
  flare(hero.position.clone().setY(hero.position.y + 0.4), WITCHFIRE, 8, 2);
  gust(hero.position, 0.5);
  ravens.shock(hero.position, 9);
  sound.play('천', { delay: 0.1, gain: 1, rate: 0.85 });
  sound.play('손뻗기', { delay: 0.7, gain: 0.55, rate: 1.25 });
}
/** 방에 깃든 마법: 불빛 색, 바닥 마법진, 떠오른 돌, 흩어지는 몸 */
const ring = { k: '', at: V3(), y: 0, r: 1.2 };
/** 남은 마법 기운을 한 번에 거둔다: 화면을 바꿀 때 */
function dispel() {
  Object.assign(S, { mg: 0, mgHold: 0, gone: 0, fl: false });
  circle.power = 0;
  Object.assign(hush, { on: false, r: -9, k: 0 });
  storm.clear();
  seams?.clear();
  duel?.reset();
  sorcery(0);
}
function sorcery(dt) {
  const A = S.att,
    cast = A && A.n === '마법진' && !A.out && A.t >= 1.2;
  if (cast) S.mgHold = 1.6;
  else S.mgHold = Math.max(0, S.mgHold - dt);
  const to = S.fl ? 0.9 : S.mgHold > 0 ? 1 : 0;
  S.mg = damp(S.mg, to, to > S.mg ? 3 : 1.7, dt);
  if (S.mg < 0.002) S.mg = 0;
  magicU.uMg.value = S.mg;
  for (const [c, base] of warm) tint(c, base);
  tint(glow.ember.emissive, [1, 0.26, 0.05]);
  tint(glow.eye.emissive, [1, 0.085, 0.004]);
  tint(skinU.uEyeC.value, [1, 0.1, 0.008]);
  const k = cast ? 'cast' : S.fl ? 'fly' : '',
    floor = Math.max(zone(ring.at.x, ring.at.z), 0);
  if (k && k !== ring.k) {
    if (circle.power < 0.05 || k === 'cast') {
      circle.grow = 0;
      ring.at.copy(hero.position);
      ring.r = k === 'cast' ? 2.35 : 1.0;
      ring.y = Math.max(zone(ring.at.x, ring.at.z), 0);
    }
  }
  ring.k = k;
  if (k === 'fly') ring.at.lerp(v1.copy(hero.position), 1 - Math.exp(-7 * dt));
  ring.y = damp(ring.y, floor, 12, dt);
  ring.r = damp(ring.r, k === 'cast' ? 2.6 : 1.25, 3, dt);
  circle.grow = k ? Math.min(1, circle.grow + dt / (k === 'cast' ? 1.25 : 0.9)) : circle.grow;
  circle.power = damp(circle.power, k === 'cast' ? 1.25 : k ? 0.62 : 0, k ? 6 : 2.4, dt);
  if (circle.power < 0.004) circle.power = 0;
  circle.set(ring.at, ring.r, ring.y);
  circle.step(dt, S.t);
  shards.step(
    dt,
    S.t,
    cast ? smoothstep(A.t, 1.35, 2.7) : S.fl ? 0.8 * S.flW : 0,
    k === 'cast' ? ring.at : hero.position,
    ring.y,
  );
  // 순간이동: 발끝부터 흩어졌다가 새 자리에서 다시 모인다
  const t = A && A.n === '순간이동' && !A.out ? A.t : -1;
  S.gone = t >= 0 ? smoothstep(t, 0.24, 0.72) * (1 - smoothstep(t, 0.9, 1.42)) : Math.max(0, S.gone - dt / 0.25);
  skinU.uGone.value = S.gone;
  const seen = S.gone < 0.55;
  if (seen !== S.seen) {
    S.seen = seen;
    for (const o of caster) o.castShadow = seen;
    if (glowMesh) glowMesh.visible = seen;
  }
  if (S.gone > 0.02 && S.gone < 0.98) {
    const back = t > 0.85,
      p = hero.position;
    for (let n = dt * 900 * Math.sin(S.gone * Math.PI) + Math.random(); n >= 1; n--) {
      const a = rnd(0, 6.283),
        y = clamp(S.gone * 2.05 + rnd(-0.25, 0.25), 0.03, 2.1),
        r = rnd(0.08, 0.36) * (y > 1.6 ? 0.6 : 1),
        c = Math.cos(a),
        s = Math.sin(a);
      if (back)
        sparks.add(
          p.x + c * (r + 0.55),
          p.y + y + 0.25,
          p.z + s * (r + 0.55),
          -c * 1.9 - s,
          -0.7,
          -s * 1.9 + c,
          rnd(0.18, 0.34),
          { hue: 2, g: 0 },
        );
      else
        sparks.add(
          p.x + c * r,
          p.y + y,
          p.z + s * r,
          c * rnd(0.2, 1.1) - s * 0.9,
          rnd(0.6, 2.4),
          s * rnd(0.2, 1.1) + c * 0.9,
          rnd(0.3, 0.8),
          { hue: 2, g: -0.8 },
        );
    }
  }
  if (S.fl && Math.random() < dt * 26) {
    const a = rnd(0, 6.283),
      r = rnd(0.3, 1.2);
    sparks.add(ring.at.x + Math.cos(a) * r, ring.y + 0.03, ring.at.z + Math.sin(a) * r, 0, rnd(0.5, 1.5), 0, rnd(0.5, 1.3), {
      hue: 2,
      g: -0.3,
    });
  }
  if (cast && A.t > 1.5 && A.t < 3.25) {
    hand(v2);
    const u = (A.t - 1.5) / 1.75;
    for (let n = dt * (40 + 200 * u) + Math.random(); n >= 1; n--) {
      const a = rnd(0, 6.283),
        r = ring.r * rnd(0.5, 1);
      sparks.add(ring.at.x + Math.cos(a) * r, ring.y + 0.05, ring.at.z + Math.sin(a) * r, 0, 2, 0, rnd(0.6, 1.1), {
        hue: 2,
        g: 0,
        pull: 1,
      });
    }
    flare(v3.copy(ring.at).setY(ring.y + 0.55), WITCHFIRE, 1.4 + 2.4 * u, 6);
  }
  if (S.mg > 0.5 !== S.witch) document.body.classList.toggle('witch', (S.witch = S.mg > 0.5));
  windU.uTime.value = S.t;
  windU.uGust.value.w += dt;
  ravens.step(dt, S.t, hero.position, S.head, S.v, (q) => q.z > TZ - 1.5 && free(q.x, q.z));
}
let glowMesh = null;
const caster = [];
const hand = (o) => o.set(0, 0.17, 0.03).applyMatrix4(bones['HandL'].matrixWorld);
/** 동작이 이어지는 동안 계속 나오는 것 */
function during(A, dt) {
  const t = A.t,
    f = v1.set(Math.sin(S.head), 0, Math.cos(S.head));
  if (A.out) return;
  if (A.n === '손뻗기' && t > 0.7 && t < 2.3) {
    hand(v2);
    const k = (t - 0.7) / 1.6;
    for (let n = dt * (60 + 170 * k) + Math.random(); n >= 1; n--) {
      const a = rnd(0, 6.28),
        b = rnd(-1, 1),
        c = Math.sqrt(1 - b * b),
        R = rnd(0.45, 1.1);
      sparks.add(v2.x + Math.cos(a) * c * R, v2.y + b * R, v2.z + Math.sin(a) * c * R, 0, 0, 0, rnd(0.5, 0.9), { pull: 1, g: 0 });
    }
    flare(v2, FIRE, 1 + 4.5 * k * k, 9);
  }
  if (A.n === '겨누기' && t > 1.02 && t < 1.42) {
    const d = V3().copy(tip).sub(mid).normalize();
    for (let n = dt * 620 + Math.random(); n >= 1; n--) {
      const q = 0.16;
      sparks.add(tip.x, tip.y, tip.z, 0, 0, 0, 0.01, { g: 2.4 });
      const o = sparks.next * 3,
        sp = rnd(6, 17);
      sparks.v[o] = (d.x + rnd(-q, q)) * sp;
      sparks.v[o + 1] = (d.y + rnd(-q, q)) * sp;
      sparks.v[o + 2] = (d.z + rnd(-q, q)) * sp;
      sparks.life[sparks.next] = sparks.max[sparks.next] = rnd(0.35, 1.0);
    }
  }
  if (HITS[A.n] && t < 0.4 && !A.melee) {
    hitAt(A.n, v2);
    const d = hitDir(A.n, V3()),
      p = HITS[A.n].p,
      k = 1 - t / 0.4,
      far = A.from ? Math.hypot(A.from.x - v2.x, A.from.z - v2.z) : 8,
      x = v2.x + d.x * far * k,
      z = v2.z + d.z * far * k,
      y = v2.y + (A.from ? A.from.y - v2.y : 0.5) * k,
      q = 0.07 * p;
    for (let i = 0; i < 5 + 3 * p; i++)
      sparks.add(
        x + rnd(-q, q),
        y + rnd(-q, q),
        z + rnd(-q, q),
        -d.x * rnd(5, 19),
        rnd(-0.8, 0.4),
        -d.z * rnd(5, 19),
        rnd(0.05, 0.22),
        { hue: 1, g: 1 },
      );
    flare(V3(x, y, z), COLD, 5 * p, 9);
  }
  if (A.n === '피격막기' && t > 1.45 && t < 1.85) {
    hand(v2);
    for (let n = dt * 420 + Math.random(); n >= 1; n--)
      sparks.add(
        v2.x + rnd(-0.05, 0.05),
        v2.y + rnd(-0.05, 0.05),
        v2.z + rnd(-0.05, 0.05),
        Math.cos(S.head) * rnd(1, 4) + f.x * rnd(0, 2),
        rnd(-0.5, 1.2),
        -Math.sin(S.head) * rnd(1, 4) + f.z * rnd(0, 2),
        rnd(0.2, 0.6),
        { hue: 1, g: 4 },
      );
  } // 막은 팔을 털며 남은 냉기를 뿌린다
  if (A.n === '피격무릎' && t >= 1.13 && t - dt < 1.13) {
    const q = bones['ShinR'].getWorldPosition(V3());
    q.y = hero.position.y;
    dust.step1(q, Math.max(zone(q.x, q.z), 0), 3);
    cam.bobV -= 0.16;
    cam.shake = Math.max(cam.shake, 0.45);
  }
}
/** 걷기와 뛰기에서 두 발이 땅에 닿는 때(0~1) */
const contact = {};

// ───────── 한 장면씩 나아가기
function tick(dt) {
  if (view.tick) return view.tick(dt);
  view.pre?.(dt);
  if (view.name === 'play') lensTo(dt);
  S.t += dt;
  const K = input.keys,
    J = input.joy;
  let ix = (K.has('r') ? 1 : 0) - (K.has('l') ? 1 : 0),
    iy = (K.has('d') ? 1 : 0) - (K.has('u') ? 1 : 0);
  if (J) {
    ix = J.x;
    iy = J.y;
  }
  const mag = Math.min(Math.hypot(ix, iy), 1),
    manual = mag > 0.15 || K.has('back');
  let want = mag > 0.15,
    run = K.has('run') || J?.run,
    aim = null,
    limit = 9,
    Q = S.sit,
    A = S.att;
  if (Q && manual) {
    if (Q.m === 'go' || Q.m === 'turn') Q = S.sit = null;
    else if (Q.m === 'on' && Q.t > 0.5) rise();
  }
  if (want) {
    const cs = Math.cos(cam.yaw),
      sn = Math.sin(cam.yaw);
    aim = Math.atan2(cs * ix + sn * iy, -sn * ix + cs * iy);
  }
  S.aim = aim;
  if (Q) {
    Q.t += dt;
    want = false;
  }
  if (Q?.m === 'go') {
    const y = TZ - hero.position.z,
      off = Math.abs(hero.position.x) > 0.25 && y > 2.6;
    if (y > 4 && Math.abs(hero.position.x) > 1.2) v2.set(Math.sign(hero.position.x) * (y > 5.8 ? 6.3 : 5.9), 0, TZ - 2.9);
    else v2.set(0, 0, off || y < 2.6 ? TZ - 3.2 : SEAT.z);
    const dx = v2.x - hero.position.x,
      dz = v2.z - hero.position.z,
      d = Math.hypot(dx, dz),
      last = v2.z === SEAT.z;
    aim = Math.atan2(dx, dz);
    want = true;
    run = !last && d > 3.2;
    limit = last ? Math.max(0.16, d * 1.7) : run ? 9 : WALK.v;
    if (last && d < 0.05) {
      Q.m = 'turn';
      Q.t = 0;
    }
    if (Q.t > 22) Q = S.sit = null;
  }
  if (Q?.m === 'turn') {
    aim = 0;
    want = true;
    limit = 0;
    hero.position.x = damp(hero.position.x, SEAT.x, 6, dt);
    hero.position.z = damp(hero.position.z, SEAT.z, 6, dt);
    if (Math.abs(wrap(S.head)) < 0.03 && Math.abs(S.turn) < 0.3 && !(S.tn && !S.tn.out)) {
      Q.m = 'down';
      Q.t = 0;
      S.head = 0;
      S.turn = 0;
      if (!cam.free) {
        cam.dy = cam.yaw - wrap(cam.yaw - 0.42);
        cam.dp = -0.09;
        cam.dd = 4.5;
      }
      sound.play('앉음', { delay: 1.75 });
      sound.play('천', { delay: 0.5, gain: 0.8 });
    }
  }
  const still = Q && (Q.m === 'down' || Q.m === 'on' || Q.m === 'up');
  if (still) {
    want = false;
    aim = null;
  }
  if (A && manual && A.t > A.free) A.out = true;
  const busy = A && !A.out,
    bk = K.has('back') && !Q && !busy && !S.fl && !S.scene;
  if (bk || S.scene) want = false;
  // 멈춰 선 채 크게 돌아설 때는 돌아서기 동작을 쓴다. 지팡이 든 쪽이 정해져 있어 늘 오른쪽으로 돈다
  if (S.tn && !S.tn.out && (busy || still || S.fl)) {
    S.tn.out = true;
    S.turn = S.tn.w;
  }
  if (!S.tn && !S.fl && want && aim !== null && !busy && S.v < 0.35 && S.bv < 0.1 && Math.abs(S.turn) < 1.5) {
    const a = (S.head - aim + 4 * Math.PI) % (2 * Math.PI);
    if (a > 2.3 && a < 3.75) {
      S.tn = { t: 0.17, from: S.head, a, out: false, w: 0 };
      sound.play('천', { delay: 0.42, gain: 0.7 });
    }
  }
  const tn = S.tn,
    turning = tn && !tn.out,
    going = want;
  if (tn) tn.t += dt * 1.6;
  if (turning) {
    const Y = clips['돌아서기'].yaw,
      i = Math.min(tn.t * 30, Y.length - 1.01),
      k = Math.floor(i),
      h = wrap(tn.from - tn.a * (1 - lerp(Y[k], Y[k + 1], i - k) / 180));
    tn.w = wrap(h - S.head) / Math.max(dt, 1e-4);
    S.head = h;
    if ((going && tn.t > (Q ? 1.95 : 1.42)) || tn.t > 3.1) {
      tn.out = true;
      S.turn = tn.w;
    }
    want = false;
  }
  if (tn) {
    S.tnW = tn.out ? S.tnW - dt / 0.28 : Math.min(1, S.tnW + dt / 0.13);
    if (S.tnW <= 0) {
      S.tnW = 0;
      S.tn = null;
    }
  }
  // 방향: 카메라가 보는 쪽이 앞. 몸은 정해진 빠르기 안에서만 돈다
  const diff = want && aim !== null ? wrap(aim - S.head) : 0,
    air = S.fl,
    maxT = busy ? (air ? 1.8 : 0.8) : air ? 2.7 : S.v > 2 ? 3.4 : 4.2,
    wt = want ? clamp(diff * 7, -maxT, maxT) : bk ? -clamp(ix, -1, 1) * 1.1 : 0;
  S.turn = still || (turning && !tn.out) ? 0 : damp(S.turn, wt, 14, dt);
  S.head = wrap(S.head + S.turn * dt);
  {
    // 싸우는 동안에는 공격을 시작하면 석상 쪽으로 돌아선다
    const foe = busy && !still && A.hits.length && A.t < A.hits[0].h && !HITS[A.n] && A.n !== '순간이동' && duel?.target(12);
    if (foe) S.head = wrap(S.head + clamp(wrap(duel.bearing() - S.head) * 9, -5, 5) * dt);
  }
  const face = clamp(1.15 - Math.abs(diff) * 0.62, 0.12, 1),
    goal =
      want && (!busy || air) && S.bv < 0.1
        ? Math.min(limit, air ? (run ? FLY.fast : FLY.v) : run ? RUN.v : WALK.v * (J && !Q ? clamp(mag * 1.15, 0.5, 1) : 1)) *
          face *
          (busy ? 0.45 : 1)
        : 0,
    rate = air ? (goal > S.v ? 3.2 : 2.4) : goal > S.v ? (S.v < WALK.v ? 3.6 : 3.4) : busy ? 9 : S.v > WALK.v ? 6.5 : 3.4,
    v0 = S.v,
    b0 = S.bv,
    bg = bk && S.v < 0.12 && !turning ? BACK.v : 0;
  S.bv = bg > S.bv ? Math.min(bg, S.bv + 2.2 * dt) : Math.max(bg, S.bv - 3.2 * dt);
  S.v = goal > S.v ? Math.min(goal, S.v + rate * dt) : Math.max(goal, S.v - rate * dt);
  S.acc = damp(S.acc, (S.v - v0 - S.bv + b0) / dt, 9, dt);
  const mv = S.v - S.bv;
  v1.set(Math.sin(S.head), 0, Math.cos(S.head));
  hero.position.addScaledVector(v1, mv * dt);
  const px = hero.position.x - v1.x * mv * dt,
    pz = hero.position.z - v1.z * mv * dt;
  solids(hero.position.z, (x, z, r) => {
    const dx = hero.position.x - x,
      dz = hero.position.z - z,
      d = Math.hypot(dx, dz),
      R = r + 0.42;
    if (d < R && d > 1e-4) {
      hero.position.x = x + (dx / d) * R;
      hero.position.z = z + (dz / d) * R;
    }
  });
  if (!Q || Q.m === 'go') wallThrone(hero.position);
  if (!still) duel?.block(hero.position, 0.4);
  hero.position.x = clamp(hero.position.x, -HALF, HALF);
  hero.position.y = slope(hero.position.z) * smoothstep(3.6 - Math.abs(hero.position.x), 0, 0.4);
  {
    const real = Math.hypot(hero.position.x - px, hero.position.z - pz) / Math.max(dt, 1e-4);
    if (real < S.v * 0.98) S.v = lerp(S.v, real, 0.12);
    if (real < S.bv * 0.98) S.bv = lerp(S.bv, real, 0.12);
  }
  hero.position.z = Math.min(hero.position.z, 400);
  // 걷기와 뛰기: 같은 발이 닿는 때를 맞춰 섞는다
  S.flW = damp(S.flW, S.fl ? 1 : 0, S.fl ? 4 : 9, dt);
  S.ft += dt;
  if (S.v > 0.02 && v0 <= 0.02) S.phase = startPhase;
  const u = clamp((S.v - WALK.v) / (RUN.v - WALK.v), 0, 1),
    us = u * u * (3 - 2 * u),
    wm = Math.max(
      clamp(S.v / WALK.v, 0, 1),
      (S.step = damp(
        S.step,
        S.v < 0.5 && !busy && !bk && !turning && !air && S.bv < 0.1 ? clamp(Math.abs(S.turn) / 3, 0, 1) * 0.5 : 0,
        9,
        dt,
      )),
    ),
    L = lerp(WALK.L, RUN.L, us);
  const ph0 = S.phase;
  S.phase = (S.phase + (Math.max(S.v, wm > 0 ? 0.55 * WALK.v : 0) / L) * dt) % 1;
  S.idle = (S.idle + dt) % dur('서있기');
  if (S.bv > 0 && b0 <= 0) S.bp = startBack;
  const bq = clamp(S.bv / BACK.v, 0, 1),
    bw = bq * bq * (3 - 2 * bq),
    bp0 = S.bp;
  if (S.bv > 0) S.bp = (S.bp + (Math.max(S.bv, 0.5 * BACK.v) / BACK.L) * dt) % 1;
  if (A) {
    A.t += dt * A.rate;
    if (S.scene === 'lose' && A.n === '피격무릎') A.t = Math.min(A.t, KNEEL); // 진 동안에는 일어서지 못한다
    if (A.t >= A.end) A.out = true;
    S.attW = A.out ? S.attW - dt / 0.34 : Math.min(1, S.attW + dt / A.ease);
    if (S.attW <= 0) {
      S.attW = 0;
      S.att = null;
    }
  }
  const aw = S.attW * S.attW * (3 - 2 * S.attW),
    g = 1 - aw,
    tw = S.tnW * S.tnW * (3 - 2 * S.tnW),
    gl = smoothstep(S.v, 0.25, FLY.v),
    beat = Math.max(S.v, wm > 0 ? 0.55 * WALK.v : 0) / L;
  if (S.next && S.t - S.next.t > 0.5) S.next = null;
  if (S.next && S.att && (S.att.out || S.att.t >= (S.next.n === '피격' && HITS[S.att.n] ? HITS[S.att.n].again : S.att.free))) {
    const q = S.next;
    S.next = null;
    attack(q.n, q.as);
  }
  if (Q?.m === 'down' && Q.t >= dur('앉기')) {
    Q.m = 'on';
    Q.t = 0;
    S.chin = !!Q.chin;
  }
  if (Q?.m === 'up' && Q.t >= dur('일어서기') - 0.25) S.sit = Q = null;
  if (still && Q) {
    S.sitW = Math.min(1, S.sitW + dt / 0.28);
    S.last = Q.m;
    S.lastT = Q.t;
  } else {
    S.sitW = Math.max(0, S.sitW - dt / 0.3);
    S.lastT += dt;
  }
  const sw_ = S.sitW * S.sitW * (3 - 2 * S.sitW);
  // 걷기·뛰기·서기는 빠르기에 따라 섞는다. 나머지 동작은 통째로 바꾸고, 바뀌는 순간의 차이는 motion이 이어 붙인다. [비중, 시각, 빠르기]
  let spec = {
      W: air
        ? { 부양: [1 - gl, S.ft, 1], 활공: [gl, S.ft, 1] }
        : {
            뒷걸음: [bw, S.bp * dur('뒷걸음'), (Math.max(S.bv, 0.5 * BACK.v) / BACK.L) * dur('뒷걸음')],
            서있기: [(1 - wm) * (1 - bw), S.idle, 1],
            걷기: [wm * (1 - us) * (1 - bw), S.phase * dur('걷기'), beat * dur('걷기')],
            뛰기: [wm * us * (1 - bw), S.phase * dur('뛰기'), beat * dur('뛰기')],
          },
    },
    part = air ? 'air' : 'ground',
    blend = air ? 0.95 : S.part === 'air' ? 0.6 : 0.52;
  if (still && Q) {
    const n = seatClip(Q.m),
      from = S.part;
    spec = { W: { [n]: [1, Q.m === 'on' ? Q.t % dur(n) : Q.t, 1] } };
    part = n;
    blend = n === '턱괴기' || from === '턱괴기' ? (Q.m === 'up' ? 0.95 : 1.35) : from.startsWith('불끄기') ? 1.1 : 0.48;
    if (S.att && !S.att.out) {
      spec = {
        ...spec,
        over: { [S.att.n]: [1, S.att.t, S.att.rate] },
        bones: motion.left,
        shapes: motion.leftShapes,
        turn: motion.leftTurn,
      };
      part = S.att.n + S.att.id;
      blend = S.att.blend;
    }
  } else if (S.att && !S.att.out) {
    const w = { [S.att.n]: [1, S.att.t, S.att.rate] };
    spec = air ? { ...spec, over: w, bones: motion.upper, shapes: motion.upperShapes } : { W: w };
    part = S.att.n + S.att.id;
    blend = S.att.blend;
  } else if (S.tn && !S.tn.out) {
    spec = { W: { 돌아서기: [1, S.tn.t, 1.6] } };
    part = '돌아서기';
    blend = 0.3;
  }
  S.part = part;
  put(motion.step(spec, part, dt, blend));
  if (bw > 0.4 && g > 0.6 && !air) {
    const over = (c) => (bp0 <= S.bp ? c > bp0 && c <= S.bp : c > bp0 || c <= S.bp);
    [0.05, 0.55].forEach((c, i) => {
      if (over(c)) thud(i, 0.7);
      if (over(c))
        sound.play('발' + (1 + i + 2 * (Math.random() < 0.5)), { gain: 0.26 + 0.1 * Math.random(), rate: rnd(0.88, 0.98) });
    });
  }
  if (tn && !tn.out)
    for (const [c, i] of [
      [1.05, 1],
      [1.62, 2],
    ])
      if (tn.t >= c && tn.t - dt * 1.6 < c) sound.play('발' + i, { gain: 0.34 });
  if (wm > 0.25 && bw < 0.3 && tw < 0.5 && g > 0.6 && sw_ < 0.3 && !air) {
    const C_ = contact[us > 0.5 ? '뛰기' : '걷기'],
      hit = (c) => (ph0 <= S.phase ? c > ph0 && c <= S.phase : c > ph0 || c <= S.phase);
    C_.forEach((c, i) => {
      if (hit(c)) thud(i, 1 + 1.2 * us);
      if (hit(c))
        sound.play('발' + (1 + i + 2 * (Math.random() < 0.5)), {
          gain: (0.38 + 0.55 * us) * (0.85 + 0.3 * Math.random()) * clamp(wm, 0.4, 1),
          rate: rnd(0.94, 1.06),
        });
    });
  }
  finish(dt, { want, busy, bk, still, Q, diff, wm, bw, us, g, aw, tw, sw_, air, ix, iy });
  if (view.name === 'play' && !lessMotion.matches) idle();
}
/** 손을 놓고 있으면 스스로 하는 몸짓: 앉아 있으면 턱을 괴고, 서 있으면 이따금 망토를 젖힌다 */
function idle() {
  if (S.sit) {
    if (S.sit.m === 'on' && !S.chin && S.rest > 8) lean(true);
  } else if (!S.fl && S.rest > S.bored) {
    attack('망토젖히기');
    S.bored = rnd(14, 24);
  }
}
/** 마우스가 가리키는 곳. 가만히 서 있으면 고개가 한 박자 늦게 그쪽을 내려다본다 */
const mouse = { x: 0, y: 0, at: -1e9 },
  eyeTo = V3();
addEventListener('pointermove', (e) => {
  if (e.pointerType !== 'mouse' || ptr.size) return;
  mouse.x = (e.clientX / innerWidth) * 2 - 1;
  mouse.y = 1 - (e.clientY / innerHeight) * 2;
  mouse.at = performance.now();
});
/** 머리에서 마우스 쪽 방향을 eyeTo에 적는다. 앞에서 볼 때는 카메라 언저리를, 뒤에서 볼 때는 그 너머를 본다 */
function watching() {
  if (view.name === 'motion' || performance.now() - mouse.at > 6000) return false;
  const e = camera.matrixWorld.elements,
    front = Math.cos(Math.atan2(camera.position.x - hero.position.x, camera.position.z - hero.position.z) - S.head) > -0.17;
  eyeTo.copy(camera.position).sub(hero.position);
  if (!front) eyeTo.set(-e[8], 0, -e[10]).multiplyScalar(3).setY(1.6);
  const r = 0.42 * Math.hypot(eyeTo.x, eyeTo.z);
  eyeTo.x += e[0] * mouse.x * r * 1.5;
  eyeTo.z += e[2] * mouse.x * r * 1.5;
  eyeTo.y += mouse.y * r * 0.7 - 1.7;
  return true;
}
/** 자세가 정해진 뒤의 일: 고개·망토·발·불빛·효과·카메라. 세 화면(조작·동작·모델링)이 함께 쓴다. cdt는 카메라에만 쓰는 실제 시간 */
function finish(dt, { want, busy, bk, still, Q, diff, wm, bw, us, g, aw, tw, sw_, air, ix, iy }, cdt = dt) {
  // 도는 쪽으로 기울고, 고개가 먼저 간다
  S.lean = damp(S.lean, clamp(-S.turn * S.v * (air ? 0.026 : 0.017), -0.2, 0.2), air ? 3.5 : 6, dt);
  S.pitch = damp(S.pitch, clamp(S.acc * (air ? 0.03 : 0.011), -0.09, 0.09), air ? 4 : 7, dt);
  S.rest = want || busy || bk || tw > 0 || S.v > 0.05 || (still && Q?.m !== 'on') ? 0 : S.rest + dt;
  {
    const g_ = wrap(Math.atan2(camera.position.x - hero.position.x, camera.position.z - hero.position.z) - S.head),
      lim = Q ? 0.42 : 0.58,
      c = S.rest % 10,
      gaze =
        S.rest < 0.8
          ? 0
          : Math.abs(g_) < 1.75
            ? clamp(g_, -lim, lim)
            : Math.sign(g_) * lim * smoothstep(c, 3.5, 4.5) * (1 - smoothstep(c, 6.6, 7.6));
    const watch = !busy && S.rest > 0.8 && watching();
    S.look = damp(
      S.look,
      busy
        ? 0
        : watch
          ? clamp(wrap(Math.atan2(eyeTo.x, eyeTo.z) - S.head), -lim, lim)
          : S.rest
            ? gaze
            : clamp(diff * 0.55, -0.42, 0.42),
      S.rest ? 2.1 : 6,
      dt,
    );
    S.nod = damp(S.nod, watch ? clamp(-eyeTo.y / Math.hypot(eyeTo.x, eyeTo.z), -0.1, 0.24) : 0, 1.8, dt);
  }
  S.chinW = damp(S.chinW, sw_ > 0.5 && S.chin ? 1 : 0, 3.2, dt);
  hero.rotation.set(0, S.head, 0);
  hero.rotateX(S.pitch);
  hero.rotateZ(S.lean);
  const loose = 1 - 0.92 * S.chinW; // 턱을 괸 동안에는 고개가 주먹에서 떨어지지 않게
  alive(dt, (1 - wm) * (1 - bw) * g * (1 - tw) * (1 - S.flW) * (1 - S.chinW));
  for (const [b, k] of [
    ['Neck', 0.4],
    ['Head', 0.6],
  ])
    bones[b].quaternion
      .multiply(q1.setFromAxisAngle(v2.set(0, 1, 0), S.look * k * loose))
      .multiply(q1.setFromAxisAngle(AX.x, S.nod * k * loose));
  const wide = (1 - wm) * (1 - bw) * (1 - tw) * (1 - sw_) * (1 - S.flW);
  hero.position.y -= 0.013 * wide;
  hero.updateMatrixWorld(true);
  legs(S, hero, bones, dt, (1 - sw_) * (1 - S.flW), 0.055 * wide);
  cape.step(dt, { calm: lessMotion.matches ? 0 : 1, magic: S.mg, fade: 1 - sw_ });
  oldTip.copy(tip);
  tip.copy(tipL).applyMatrix4(bones['HandR'].matrixWorld);
  mid.copy(midL).applyMatrix4(bones['HandR'].matrixWorld);
  const sp = tip.distanceTo(oldTip) / Math.max(dt, 1e-4);
  // 효과
  const src = S.att
      ? [S.att.n, S.att.t, aw]
      : S.tn && tw > 0
        ? ['돌아서기', S.tn.t, tw * 0.6]
        : sw_ > 0 && S.last
          ? [seatClip(S.last), S.lastT, sw_]
          : null,
    E = src && clips[src[0]]['불씨'],
    eb = E ? lerp(1.05, E[Math.min(Math.round(src[1] * 30), E.length - 1)] || 1, src[2]) : 1.05 + 0.07 * Math.sin(S.t * 3.1);
  glow.ember.emissiveIntensity = 7 * eb;
  ember.position.copy(tip);
  ember.intensity = 0.17 * eb * eb * (1 - S.gone);
  torch.position.copy(tip);
  torch.target.position.copy(hero.position);
  torch.target.position.y += 1.15 - 0.35 * sw_;
  torch.intensity = 1.05 * eb * eb * (1 - S.gone) * (1 + 0.5 * S.mg) * (0.94 + 0.06 * Math.sin(S.t * 13) * Math.sin(S.t * 7.3));
  {
    const k = 1 + 0.1 * Math.sin(S.t * 5.1) * Math.sin(S.t * 3.3) + 0.7 * aw;
    glow.eye.emissiveIntensity = lerp(1.5, 2.6, smoothstep(cam.dist0, 1.6, 3.6)) * k * stage.eye;
    skinU.uEye.value = k * stage.eye;
    mouthAt();
    v1.set(0, 1.752, 0.325).applyMatrix4(mouth);
    v2.set(0, 1.6, 0.62).applyMatrix4(mouth).sub(v1).normalize();
    breath.mesh.visible = stage.body > 0.15; // 어둠 속에서 입김만 뜨지 않게
    breath.step(dt, v1, v2, S.v > 2 ? 1.5 : aw > 0.3 ? 2 : 3.9, S.v < 2.2);
  }
  if (S.att) {
    during(S.att, dt);
    for (const [i, h] of S.att.hits.entries())
      if (!h.done && S.att.t >= h.h && !S.att.out) {
        h.done = true;
        strike(S.att, i);
      }
  }
  floorU.uHitT.value += dt;
  floorU.uHero.value.copy(hero.position);
  duel?.foes.forEach((f, i) => {
    const o = floorU.uFoe.value[i],
      { x, y, z } = f.root.position,
      on = f.mode !== 'sleep' && f.mode !== 'mend' && f.mode !== 'wake';
    if (on) o.set(x, o.y, z);
    o.y = damp(o.y, !on ? 0 : f.up ? 1 - 0.7 * Math.min(y, 1) : 0.45, on ? 5 : 4, dt);
  });
  if (S.gone > 0.5) floorU.uHero.value.set(0, -9, 1e3);
  sorcery(dt);
  seams.step(dt, S, { dark: hush.k, still: view.still });
  flash.p *= Math.exp(-flash.d * dt);
  blast.intensity = flash.p < 0.02 ? 0 : flash.p;
  blast.position.addScaledVector(flash.v, dt);
  flash.v.multiplyScalar(Math.exp(-2 * dt));
  duel?.step(dt);
  if (S.sit?.m === 'on' && duel?.target(9)) rise(); // 석상이 다가오면 왕좌에서 일어선다
  weather(dt);
  panes.forEach(([m, k]) => m.color.setScalar(k * stage.win));
  moon.intensity = 6.4;
  dust.step(dt);
  mist.step(dt, S.t, hero.position);
  bolts.step(dt, tip, camera.position);
  zaps.step(dt, zapAt, camera.position);
  coldBolts.step(dt, coldBolts.t > 0 ? hitAt(S.att && HITS[S.att.n] ? S.att.n : '피격', V3()) : null, camera.position);
  hand(v2);
  sparks.step(dt, S.t, hero.position, v2, (2 * Math.tan((camera.fov * Math.PI) / 360)) / innerHeight);
  trail.step(mid, tip, S.att?.n === '베기' ? smoothstep(sp, 3, 8) : 0, S.t);
  (view.aim || aimCamera)(cdt, { want, busy, bk, Q, us, sw_, ix, iy }, S, duel);
  lights(cdt);
}
/** 무대 불: 방(front까지 켜짐), 창밖 달빛, 인물, 눈빛, 석상 눈(guard)의 밝기. 전시 화면만 바꾸고, 나가면 천천히 1로 돌아온다 */
const stage = { front: -1e3, room: 1, win: 1, body: 1, eye: 1, turn: 0, key: 1, moon: 1, fire: 1, guard: 1 };
function setStage() {
  magicU.uDawn.value.set(stage.front, stage.room, hush.z, hush.r);
  scene.environmentIntensity = 1.3 * stage.body + 0.3 * storm.p;
  scene.fog.color.setRGB(...screen.FOG).multiplyScalar(stage.win + 0.55 * storm.p);
  if (view.name !== 'model') scene.background.copy(scene.fog.color);
}
function lights(dt) {
  snuff(dt);
  if (view.name !== 'show')
    for (const k of ['room', 'win', 'body', 'eye', 'key', 'moon', 'fire', 'turn', 'guard']) {
      const to = k === 'turn' ? 0 : hush.on ? (DUSK[k] ?? 1) : 1;
      stage[k] = Math.abs(stage[k] - to) < 0.004 ? to : damp(stage[k], to, 3.2, dt);
    }
  setStage();
  const lit = (z) =>
    stage.room * smoothstep(z, stage.front - 3, stage.front + 3) * smoothstep(Math.abs(z - hush.z), hush.r - 3, hush.r + 3);
  rig.position.copy(hero.position);
  rig.rotation.y = cam.yaw + stage.turn;
  {
    const f = smoothstep(Math.cos(cam.yaw - S.head), -0.55, 0.55);
    key.intensity = lerp(1.7, 1.9, f);
    low.intensity = lerp(0.6, 0.34, f);
    fireRim.intensity = lerp(3.4, 2.4, f);
    moon.position.x = lerp(3.9, 3.0, f);
    moon.intensity *= lerp(1.45, 1, f);
    key.intensity *= stage.key;
    moon.intensity *= stage.moon;
    fireRim.intensity *= stage.fire;
    for (const l of [key, low, fireRim, moon, ember, torch]) l.intensity *= stage.body;
    glow.ember.emissiveIntensity *= stage.body * (1 + 0.6 * hush.k);
    for (const l of [ember, torch]) l.intensity *= 1 + 1.6 * hush.k; // 어두울수록 지팡이 불씨가 둘레를 밝힌다
    moon.intensity += 11 * storm.p; // 번개는 무대 불빛이 꺼져 있어도 인물의 윤곽을 드러낸다
  }
  const z0 = hero.position.z,
    near = (x, off) => {
      const k = Math.round((off - z0) / BAY);
      return [
        [x, off - k * BAY],
        [x, off - (k + (off - k * BAY > z0 ? 1 : -1)) * BAY],
      ];
    };
  [...near(-3.35, -2.5), ...near(3.35, -7.5)].forEach(([x, z], i) => {
    braziers[i].position.set(x, 1.62, z);
    braziers[i].intensity =
      (z < TZ - 10 ? 0 : 10.5 * lit(z)) * (0.92 + 0.08 * Math.sin(S.t * 9 + z) + 0.06 * Math.sin(S.t * 23 + z * 2));
  });
  flameU.uT.value = S.t;
  film.uniforms.uT.value = S.t;
  throneLight.intensity = 9 * lit(TZ - 5.3) * (0.92 + 0.08 * Math.sin(S.t * 8.3) + 0.06 * Math.sin(S.t * 21));
  placeBays(z0);
  for (const n of ['seat', 'chin']) $(n).classList.toggle('off', !nearSeat());
  $('seat').firstChild.data = S.sit && S.sit.m === 'on' ? t('일어서기') + ' ' : t('왕좌 앉기') + ' ';
  $('fire').firstChild.data = t(hush.on ? '불 켜기' : '불 끄기') + ' ';
}
/** 서 있는 몸: 숨에 따라 가슴과 어깨가 오르고, 고개와 빈손이 조금씩 움직이며 가끔 주먹을 쥔다 */
const nod = (t, a) => Math.sin(t * 0.71 + a) * 0.5 + Math.sin(t * 1.27 + a * 2.3) * 0.3 + Math.sin(t * 2.13 + a * 4.1) * 0.2,
  AX = { x: V3(1, 0, 0), y: V3(0, 1, 0), z: V3(0, 0, 1) };
function alive(dt, w) {
  S.alive = damp(S.alive, w, 3, dt);
  const k = S.alive;
  if (k < 0.01) return;
  const b = 0.5 - 0.5 * Math.cos((1 - breath.wait / 3.9) * 6.283),
    t = S.t,
    r = (n, a, v) => bones[n].quaternion.multiply(q1.setFromAxisAngle(AX[a], v * k));
  r('Chest', 'x', -0.011 * b);
  r('ShoulderL', 'x', 0.022 * b);
  r('UpperArmL', 'x', 0.02 * nod(t, 1) - 0.012 * b);
  r('UpperArmL', 'z', 0.016 * nod(t, 5));
  r('ForearmL', 'x', 0.035 * nod(t * 0.8, 3));
  r('Neck', 'x', 0.01 * b + 0.01 * nod(t, 2));
  r('Head', 'z', 0.014 * nod(t * 0.7, 7));
  r('Head', 'x', 0.012 * nod(t * 0.9, 9));
  const c = (t + 3) % 8.5,
    f = smoothstep(c, 5.2, 6.0) * (1 - smoothstep(c, 6.8, 7.8));
  if (grip) grip.w[1] = clamp(grip.w[1] + (1.05 * f + (0.22 * nod(t, 4) - 0.55) * (1 - f)) * k, 0, 3.1); // [0]은 지팡이를 쥔 손이라 두고, 빈손만
}
/** 발이 닿는 순간의 무게 */
function thud(i, power) {
  const p = bones[i ? 'FootR' : 'FootL'].getWorldPosition(v2);
  dust.step1(p, Math.max(zone(p.x, p.z), 0), power);
  cam.bobV -= 0.055 * power;
  cape?.jolt(0.05 * power);
}
const dur = (n) => motion.dur(n);
let butt = () => tip;

let made = 0; // 받는 동안 미리 만들어 둔 재질 프로그램의 마지막 번호
// ───────── 준비
async function load() {
  const T = texture,
    R = { flip: true, repeat: true };
  // 진행 막대: 받은 만큼과 그래픽 준비가 끝난 만큼 가운데 더딘 쪽
  let got = 0,
    prep = 0;
  const tell = () => {
      const k = Math.min(got, 0.3 + 0.7 * prep);
      $('bar').style.transform = `scaleX(${k * 0.92})`;
      $('open').textContent = Math.round(k * 95);
    },
    warming = (k) => {
      prep = k;
      tell();
    };
  onProgress((k) => {
    got = k;
    tell();
  });
  const tx = [
    ...['A', 'B', 'C'].flatMap((k) => [T(k + '_color', { srgb: true }), T(k + '_orm'), T(k + '_normal')]),
    T('hall_lit'),
    T('win_L', { srgb: true, flip: true }),
    T('win_R', { srgb: true, flip: true }),
    T('floor_color', { srgb: true, ...R }),
    T('floor_rough', R),
    T('floor_normal', R),
    T('floor_light', { srgb: true, ...R }),
    T('throne_lit'),
    T('end_lit'),
    T('end_floor', { srgb: true, flip: true }),
    T('win_big', { srgb: true, flip: true }),
  ];
  const heroFile = flow(isSmall ? 'hero_s.bin' : 'hero.bin'),
    envFile = unzip('env.bin').then(unpackEnv),
    rest = Promise.all([unpackRoom(flow('hall.bin')), unpackRoom(flow('throne.bin')), unpackFoe(flow('foe.bin')), textured()]);
  rest.catch(() => {}); // 아래에서 기다릴 때 알린다
  await painted();
  // 받는 동안: 형태가 없어도 되는 것을 모두 세우고, 그래픽카드가 할 준비를 끝내 둔다
  const sky = reflections(renderer, 512, 256),
    clothes = wardrobe(tx),
    hall = buildHall(tx.slice(9)),
    rubble = new Rubble(scene),
    doubles = new THREE.Group().add(bodyDoubles(clothes), foeDoubles()),
    cloth = clothDouble(renderer);
  blends.push(cloth);
  scene.environment = sky.texture;
  scene.environmentIntensity = 1.3;
  skinU.uTx.value = detailTexture();
  mist = new Mist(
    scene,
    skinU.uTx.value,
    braziers.map((b) => b.position),
  );
  scene.add(doubles);
  mirror.add(doubles, hall.flames, rubble.mesh, trail.mesh, circle.mesh, shards.mesh, sparks.mesh, statues.mesh);
  mirror.add(bolts.mesh, coldBolts.mesh, zaps.mesh);
  const warmed = rehearse(renderer, scene, camera, draw, sky, warming);
  warmed.catch(() => {});
  const H = await unpackHero(heroFile);
  clips = H.clips;
  motion = new Motion(H);
  {
    const lower = new Set(['Hips', 'ThighL', 'ShinL', 'FootL', 'ThighR', 'ShinR', 'FootR']),
      size = (n) => H.meshes.find((m) => m.name === n).targets;
    motion.upper = H.bones.map((b, i) => (lower.has(b.name) ? -1 : i)).filter((i) => i >= 0);
    motion.upperShapes = [];
    motion.left = ['ShoulderL', 'UpperArmL', 'ForearmL', 'HandL'].map((n) => H.bones.findIndex((b) => b.name === n));
    motion.leftShapes = [];
    let at = 0;
    for (const n of H.order) {
      if (n === '망토' || n === '장갑') for (let i = 0; i < size(n); i++) motion.upperShapes.push(at + i);
      if (n === '장갑') motion.leftShapes.push(at + 1); // [0]은 지팡이를 쥔 손
      at += size(n);
    }
  }
  const body = buildBody(H, clothes),
    { skeleton, sk } = body;
  ({ bones, shapes, grip, cape, tipL, midL } = body);
  glow.eye = body.eye;
  glow.ember = body.ember;
  glowMesh = body.emberMesh;
  caster.push(...body.caster);
  seams = new Seams(sparks, bones);
  setLeak(H.parts);
  {
    // 앉으면 가슴이 기울어 같은 팔 동작도 아래로 처진다. 주먹을 쥐는 순간의 팔이 서 있을 때와 같은 쪽을 보게 할 회전
    const chest = (n, t) => {
      motion.write(motion.eval({ [n]: [1, t] }, motion.out));
      hero.updateMatrixWorld(true);
      return new THREE.Quaternion().setFromRotationMatrix(bones.Chest.matrixWorld);
    };
    const sit = chest('앉아있기', 0),
      stand = chest('불끄기', 1.5),
      c = bones.ShoulderL.quaternion.clone();
    motion.leftTurn = [motion.left[1], c.clone().invert().multiply(sit.invert()).multiply(stand).multiply(c)];
  }
  hero.updateMatrixWorld(true);
  const end = V3();
  butt = () => end.copy(body.endL).applyMatrix4(bones['HandR'].matrixWorld).setY(0);
  mouthAt = () => mouth.multiplyMatrices(bones['Head'].matrixWorld, body.headInv);
  for (const n in clips) if (!clips[n].loop) clips[n].span = motion.span(n);
  const feet = () => {
    hero.updateMatrixWorld(true);
    return ['FootL', 'FootR'].map((b) => bones[b].getWorldPosition(V3()));
  };
  pose({ 서있기: [1, 0] });
  const f0 = feet();
  let best = 1e9;
  for (let i = 0; i < 40; i++) {
    pose({ 걷기: [1, i / 30] });
    const f = feet(),
      d = f[0].distanceTo(f0[0]) + f[1].distanceTo(f0[1]);
    if (d < best) {
      best = d;
      startPhase = i / 40;
    }
  }
  best = 1e9;
  for (let i = 0; i < 42; i++) {
    pose({ 뒷걸음: [1, i / 30] });
    const f = feet(),
      d = f[0].distanceTo(f0[0]) + f[1].distanceTo(f0[1]);
    if (d < best) {
      best = d;
      startBack = i / 42;
    }
  }
  for (const [n, N] of [
    ['걷기', 40],
    ['뛰기', 22],
  ]) {
    const h = [[], []];
    for (let i = 0; i < N; i++) {
      pose({ [n]: [1, i / 30] });
      feet().forEach((f, k) => h[k].push(f.y));
    }
    contact[n] = h.map((a) => {
      const lo = Math.min(...a) + 0.02;
      for (let i = 0; i < N; i++) if (a[i] <= lo && a[(i + N - 1) % N] > lo && a[(i + 2) % N] <= lo + 0.01) return i / N;
      return a.indexOf(Math.min(...a)) / N;
    });
  }
  hero.position.set(0, 0, -11);
  const [walls, throne, stone] = await rest;
  hall.fill(walls, throne);
  const say = (n, o) => sound.play(n, o);
  duel = new Duel(
    {
      ...{ S, hero, scene, rubble, statues, storm, dust, sparks, ravens, tip, tipL, clips, dur, gust, patchSkeleton, struck },
      bones: H.bones,
      nw: H.nw,
      inverses: skeleton.boneInverses,
      butt: body.endL.clone(),
      sound: say,
      contact: () => contact['걷기'],
      witch: () => S.mg > 0.5,
      open: () => ready && view.name === 'play',
      stop: (t) => (S.stop = Math.max(S.stop, t)),
      shake: (k, at) => (cam.shake = Math.max(cam.shake, k * clamp(1.25 - at.distanceTo(hero.position) / 14, 0, 1))),
      collide,
      around,
      floorHit(at) {
        floorU.uHit.value.copy(at);
        floorU.uHitT.value = 0;
      },
      cold(at) {
        flare(at, COLD, 14, 3);
        sparks.burst(at, 60, 1, 5, { hue: 1, g: 2, life: 0.6 });
      },
      zap(at) {
        zapAt.copy(at);
        zaps.fire(1.9, 0.6, S.mg > 0.5 ? 2 : 0, true);
      },
      fires,
      /** 이긴 순간: 성의 불이 초록으로 바뀌고 번개를 부른다 */
      triumph() {
        S.fl = false;
        if (S.att) S.att.out = true; // 하던 동작이 있으면 거두고
        attack('치켜들기', null, true);
        S.mgHold = 4.5;
      },
      framed() {
        cam.dd = Math.max(cam.dd, 5.2);
        cam.free = 0;
      },
    },
    stone,
  );
  for (const f of duel.foes) f.root.visible = false;
  const env = await envFile;
  if (gate && !thrifty && sound.music) opening(); // 화면을 여는 자료가 다 온 뒤에. 남은 준비를 하는 동안 도착한다
  await warmed;
  made = Math.max(...renderer.info.programs.map((p) => p.id));
  // 준비가 끝났으니 대역을 치우고 진짜를 보인다
  scene.remove(doubles);
  blends.splice(blends.indexOf(cloth), 1);
  body.body.visible = true;
  for (const f of duel.foes) f.root.visible = true;
  mirror.add(hero, ...duel.foes.map((f) => f.mesh));
  sky.fill(env);
  resize();
  cam.at.set(0, 1.12, -11);
  tick(1 / 60);
  draw();
  await settled(renderer);
  photo = setupPhoto({
    ...{ camera, hero, rig, renderer, view, resize, draw, sizeTo: screen.sizeTo },
    back: TZ - 11.1,
    busy: () => views.show.G.phase !== 'stop',
  });
  views = setupViews({
    ...{ S, cam, view, ptr, input, hero, bones, motion, clips, scene, camera, renderer, rig, sk, cape, lessMotion },
    ...{
      begin,
      dur,
      finish,
      put,
      thud,
      slope,
      resize,
      dispel,
      attack,
      rise,
      fires,
      silence,
      lens,
      mouse,
      storm,
      swell: () => seams.swell(),
    },
    ...{
      stage,
      setStage,
      contact,
      parts: H.parts,
      rule: RULE,
      SEAT,
      SPEED: { 걷기: WALK.v, 뛰기: RUN.v, 뒷걸음: -BACK.v, 활공: FLY.v },
    },
    sound: () => sound,
    tipAt: () => tip.copy(tipL).applyMatrix4(bones['HandR'].matrixWorld),
    keep: [hero, rig, blast, ember, torch, torch.target, throneLight, ...braziers],
    lamps: { key, moon, fireRim, low, dim: [blast, ember, torch, throneLight, ...braziers] },
  });
  ready = true;
  document.body.classList.add('ready');
  /** 자잘한 천 주름을 채운다 */
  return () =>
    unpackMore(H, flow(isSmall ? 'hero_s_more.bin' : 'hero_more.bin', true), body.fill).then(() => {
      folds.on = true;
      for (const { cloth } of H.meshes) if (cloth) cloth.m = cloth.parents = null; // 그래픽카드에 다 올렸다
    });
}

// ───────── 돌리기
let last = 0,
  manual = false;
/** 지금 장면을 음악에 알린다 */
function score(dt) {
  const G = view.name === 'show' && views?.show.G;
  if (G && G.hold) return; // 들어오기 전에는 조용히 기다린다
  sound.music?.step(dt, {
    at: G && G.phase === 'intro' ? G.t : null,
    power: Math.max(S.mg, S.fl ? 0.75 : 0, 0.32 * S.sitW, duel.foe && !S.scene ? 0.55 : 0),
    dark: hush.k,
    soft: view.name === 'model',
  });
}
function frame(now) {
  const dt = Math.min((now - last) / 1000 || 0.016, 0.05),
    raw = now - last;
  last = now;
  if (folds.on) folds.k = Math.min(1, folds.k + dt / 0.6);
  if (!ready || manual) return;
  if (photo.on) {
    photo.step(dt);
    score(dt);
    draw(0);
    return;
  }
  S.stop = Math.max(0, S.stop - dt);
  tick(S.stop ? dt * 0.1 : dt * duel.pace); // 세게 부딪히는 순간 잠깐 멎는다
  score(dt);
  draw(dt);
  screen.quality(raw);
}
let views, photo;
// 그래픽카드가 화면을 거두어 가면 있던 자리에서 다시 연다
guard(
  renderer.domElement,
  () => (view.name !== 'play' ? null : S.sit ? [0, TZ - 2.4, 0, 0.42] : [hero.position.x, hero.position.z, S.head, cam.yaw]),
  (soon) => {
    $('msg').textContent = soon
      ? t('화면이 멈춰 다시 여는 중입니다')
      : t('화면이 또 멈췄습니다. 다른 앱을 닫고 다시 열어 주세요');
    $('again').hidden = soon;
    document.body.dataset.lost = '';
    sound.sleep(true);
  },
);
/** 되살린 화면이면 서 있던 자리로 옮긴다 */
function comeBack() {
  const [x, z, head, yaw] = lastPlace() ?? [];
  if (view.name !== 'play' || !free(x, z)) return;
  hero.position.set(x, 0, z);
  S.head = head;
  cam.yaw = cam.dy = yaw;
  cam.at.set(x, 1.12, z);
}
window.demo = {
  /** 준비를 마친 뒤에 새로 만들어진 재질 프로그램의 수. 0이 아니면 그것을 처음 그릴 때 화면이 멈칫한다 */
  unready: () => renderer.info.programs.filter((p) => p.id > made).length,
  THREE,
  views: () => views,
  photo: () => photo,
  contact,
  sound: () => sound,
  zone,
  sparks,
  ring,
  circle,
  ravens,
  shards,
  warm,
  put,
  pose,
  S,
  cam,
  input,
  hero,
  tick,
  attack,
  perf: screen.perf,
  camera,
  clips: () => clips,
  motion: () => motion,
  bones: () => bones,
  tip,
  render: () => draw(0.016),
  manual: (v) => {
    manual = v;
  },
  scene,
  renderer,
  L: { key, moon, fireRim, low, bloom: screen.bloom, torch },
  storm,
  statues,
  duel: () => duel,
  mirror,
  seams: () => seams,
  score,
  thunder,
  hush,
  stage,
  get cape() {
    return cape;
  },
  ratio: screen.pixels,
  setRatio: screen.setPixels,
};
// 소리는 화면이 뜬 뒤에 받는다. 못 받은 것은 비워 두었다가 연결이 돌아오면 다시 받는다
const loadEffects = () =>
  soundList().then(
    (list) => Object.keys(list).forEach(effect),
    () => {},
  );
let listed;
const effects = {},
  soundList = () =>
    (listed ??= bytes('sound/index.json', true)
      .then((b) => JSON.parse(new TextDecoder().decode(b)))
      .catch((e) => {
        listed = undefined;
        throw e;
      })),
  effect = (n) =>
    (effects[n] ??= soundList()
      .then((list) => {
        const [file, pre] = list[n];
        sound.pre[n] = pre;
        return bytes(`sound/${file}.m4a`, true);
      })
      .then((b) => sound.add(n, b))
      .catch(() => delete effects[n])); // 하나를 못 받아도 나머지는 받는다
/** 등장 곡부터 차례로 받는다 */
async function loadMusic() {
  if (!sound.music) return;
  sound.music.asked = true;
  for (const n of TRACKS) await track(n);
}
const track = (n) =>
  (tracks[n] ??= bytes(`sound/music/${n}.m4a`, true)
    .then((b) => sound.add(n, b, sound.music.buf))
    .catch(() => delete tracks[n])); // 한 곡을 못 받아도 나머지는 받는다
const tracks = {};
const gate = 'gate' in document.body.dataset; // 3D보다 먼저 뜬 첫 화면. index.html이 켠다
const thrifty = navigator.connection?.saveData;
/** 첫 화면에서 미리 누르고 기다린 사람은 바로 들여보낸다. 장면과 함께 시작하는 등장 곡과 대사는 조금만 더 기다린다 */
async function letIn() {
  if (!window.early) return;
  if (sound.on && !thrifty) await Promise.race([opening(), new Promise((r) => setTimeout(r, 2500))]);
  views.show.enter();
}
const calm = () => !document.hidden && S.v < 0.05 && !S.att && !ptr.size;
const opening = () => Promise.all([track('entrance'), effect('등장말')]);
load()
  .then((more) => {
    comeBack();
    renderer.setAnimationLoop(frame);
    letIn();
    let folding;
    const fold = () => (folding ??= more().catch(() => (folding = null)));
    fold();
    if (thrifty) quiet();
    else loadMusic();
    loadEffects();
    addEventListener('online', () => {
      fold();
      loadEffects();
      if (sound.music?.asked) loadMusic();
    });
    sharpen(renderer, calm, ['A_color', 'A_normal', 'B_color', 'B_normal', 'C_color', 'C_normal', 'floor_color', 'floor_normal']);
  })
  .catch((e) => {
    for (const k of ['gate', 'hold']) delete document.body.dataset[k]; // 이유를 적은 화면이 보이게
    $('msg').textContent = either('불러오지 못했습니다: ', 'Could not load: ') + e.message;
    $('again').hidden = false;
    console.error(e);
  });
