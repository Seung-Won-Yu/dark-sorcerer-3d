// 동작을 시작하고 잇는 일: 공격·맞기·떠오르기·왕좌. 무엇을 언제 할 수 있는지가 여기 있다.
// 맞는 순간의 불티와 빛은 strike.js, 자세를 섞고 걷는 일은 walk.js가 한다
import { rnd } from './base.js';
import { view, hero } from './screen.js';
import { nearSeat } from './ground.js';
import { sound } from './audio.js';
import { trail } from './effects.js';
import { S, bones, clips, dur } from './hero.js';
import { duel } from './duel.js';
import { lift } from './room.js';

/** 동작마다 맞는 순간(hit), 그 뒤 다른 동작으로 넘어갈 수 있을 때까지(free), 빠르기, 소리 */
export const RULE = {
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
export const AIR = new Set([
  '베기',
  '겨누기',
  '치켜들기',
  '손뻗기',
  '순간이동',
  '불끄기',
  '피격',
  '피격옆',
  '피격머리',
  '피격막기',
]);
/** 공격 맞기: 누를 때마다 다른 동작. dir [앞, 왼쪽] 날아오는 쪽, at 맞는 자리, again 다시 맞을 수 있는 때 */
export const HITS = {
  피격: { dir: [1, 0], p: 1, again: 0.95, tone: 1 },
  피격옆: { dir: [0.25, 1], p: 0.95, again: 1.0, tone: 0.94 },
  피격막기: { dir: [1, 0.12], p: 0.6, again: 1.0, tone: 1.24 },
  피격머리: { dir: [0.75, 0.7], p: 0.8, again: 1.0, tone: 1.12 },
  피격무릎: { dir: [1, 0], p: 1.5, again: 2.75, tone: 0.8 },
};
const bag = Object.keys(HITS);
export const KNEEL = 1.75; // 무릎을 다 꿇은 때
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
export const hitAt = (n, o) => {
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
/** 하던 동작 A에서 동작 n으로 넘어갈 수 있는 때(초). 맞는 중에 또 맞는 것은 조금 더 이르다 */
export const opens = (A, n) => (n === '피격' && HITS[A.n] ? HITS[A.n].again : A.free);
/** 동작을 시작한다. 아직 넘어갈 수 없으면 잠깐 기억해 둔다. as: 맞는 동작을 골라 정할 때, own: 싸움의 장면이 스스로 부른 것 */
export function attack(n, as, own) {
  if (!view.ready || (S.scene && !own && n !== '석상')) return; // 이기고 지는 장면 동안에는 제 할 일만 한다
  if (n === '왕좌') return throne();
  if (n === '부양') return float();
  if (n === '턱괴기') return chin();
  if (n === '석상') return duel.call();
  if (S.sit) {
    if (S.sit.m === 'go' || S.sit.m === 'turn') S.sit = null;
    else if (n !== '불끄기' || S.sit.m !== 'on') return; // 앉은 채로는 손짓 하나만 한다
  }
  if (S.att && !S.att.out && S.att.t < opens(S.att, n)) {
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
export function struck(n, { from, at, far, lead, last }) {
  if (!view.ready || view.name !== 'play' || S.gone > 0.25) return false;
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
export const silence = () => S.att?.voice.forEach((v) => v?.stop());
/** 동작 하나를 t초부터 시작할 때 필요한 값. loud면 소리도 맞춰 튼다 */
export function begin(n, t = RULE[n]?.from ?? clips[n].span?.[0] ?? 0, loud = true) {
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
  if (!view.ready || S.sit || (S.att && !S.att.out && S.att.t < S.att.free)) return;
  if (S.att) S.att.out = true;
  S.fl = !S.fl;
  if (S.fl) lift();
}
export function rise() {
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
export const seatClip = (m) => (m === 'down' ? '앉기' : m === 'up' ? '일어서기' : S.chin ? '턱괴기' : '앉아있기');
function throne() {
  if (!S.sit && duel?.target(99)) return; // 싸우는 동안에는 앉지 않는다
  if (S.sit) {
    if (S.sit.m === 'on') rise();
    else if (S.sit.m === 'go') S.sit = null;
    return;
  }
  if (!nearSeat(hero.position) || (S.att && S.att.t < S.att.free)) return;
  if (S.att) S.att.out = true;
  S.fl = false;
  S.sit = { m: 'go', t: 0 };
}

/** 손을 놓고 있으면 스스로 하는 몸짓: 앉아 있으면 턱을 괴고, 서 있으면 이따금 망토를 젖힌다 */
export function idle() {
  if (S.sit) {
    if (S.sit.m === 'on' && !S.chin && S.rest > 8) lean(true);
  } else if (!S.fl && S.rest > S.bored) {
    attack('망토젖히기');
    S.bored = rnd(14, 24);
  }
}
