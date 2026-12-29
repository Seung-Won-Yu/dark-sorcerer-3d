// 조작 화면의 한 장면: 누른 방향으로 걷고 돌고 앉으며, 때에 맞는 동작을 섞는다. 나머지는 finish.js로 넘긴다
import { V3, WALK, RUN, BACK, FLY, TZ, HALF, clamp, damp, lerp, smoothstep, wrap, rnd, lessMotion } from './base.js';
import { view, hero, lensTo } from './screen.js';
import { zone, slope, solids, wallThrone, SEAT } from './ground.js';
import { cam } from './follow.js';
import { sound } from './audio.js';
import { dust } from './effects.js';
import { S, motion, clips, bones, cape, contact, startPhase, startBack, dur, put } from './hero.js';
import { HITS, KNEEL, attack, opens, rise, idle, seatClip } from './acts.js';
import { duel } from './duel.js';
import { input } from './keys.js';
import { finish } from './finish.js';

const v1 = V3(),
  v2 = V3(),
  TURN = 1.6; // 돌아서기를 트는 빠르기
/** 발이 닿는 순간의 무게 */
export function thud(i, power) {
  const p = bones[i ? 'FootR' : 'FootL'].getWorldPosition(v2);
  dust.step1(p, Math.max(zone(p.x, p.z), 0), power);
  cam.bobV -= 0.055 * power;
  cape?.jolt(0.05 * power);
}

/** 누른 방향. want: 가려는가, aim: 몸이 향할 쪽(카메라가 보는 쪽이 앞), limit: 낼 수 있는 빠르기 */
function read() {
  const K = input.keys,
    J = input.joy,
    ix = J ? J.x : (K.has('r') ? 1 : 0) - (K.has('l') ? 1 : 0),
    iy = J ? J.y : (K.has('d') ? 1 : 0) - (K.has('u') ? 1 : 0),
    mag = Math.min(Math.hypot(ix, iy), 1),
    want = mag > 0.15,
    back = K.has('back'),
    cs = Math.cos(cam.yaw),
    sn = Math.sin(cam.yaw);
  return {
    ...{ ix, iy, want, back, limit: 9 },
    manual: want || back,
    run: K.has('run') || J?.run,
    soft: J ? clamp(mag * 1.15, 0.5, 1) : 1, // 조이스틱을 덜 밀면 천천히 걷는다
    aim: want ? Math.atan2(cs * ix + sn * iy, -sn * ix + cs * iy) : null,
  };
}
/** 왕좌로 걸어가 그 앞에서 돌아선다. 방향을 누르면 그만두거나 일어선다 */
function toThrone(go, dt) {
  let Q = S.sit;
  if (Q && go.manual) {
    if (Q.m === 'go' || Q.m === 'turn') Q = S.sit = null;
    else if (Q.m === 'on' && Q.t > 0.5) rise();
  }
  if (!Q) return;
  Q.t += dt;
  go.want = false;
  const p = hero.position;
  if (Q.m === 'go') {
    const y = TZ - p.z,
      off = Math.abs(p.x) > 0.25 && y > 2.6;
    if (y > 4 && Math.abs(p.x) > 1.2) v2.set(Math.sign(p.x) * (y > 5.8 ? 6.3 : 5.9), 0, TZ - 2.9);
    else v2.set(0, 0, off || y < 2.6 ? TZ - 3.2 : SEAT.z);
    const dx = v2.x - p.x,
      dz = v2.z - p.z,
      d = Math.hypot(dx, dz),
      last = v2.z === SEAT.z;
    go.aim = Math.atan2(dx, dz);
    go.want = true;
    go.run = !last && d > 3.2;
    go.limit = last ? Math.max(0.16, d * 1.7) : go.run ? 9 : WALK.v;
    if (last && d < 0.05) {
      Q.m = 'turn';
      Q.t = 0;
    }
    if (Q.t > 22) Q = S.sit = null;
  }
  if (Q?.m === 'turn') {
    Object.assign(go, { aim: 0, want: true, limit: 0 });
    p.x = damp(p.x, SEAT.x, 6, dt);
    p.z = damp(p.z, SEAT.z, 6, dt);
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
}
/** 멈춰 선 채 크게 돌아설 때는 돌아서기 동작을 쓴다. 지팡이 든 쪽이 정해져 있어 늘 오른쪽으로 돈다. 도는 중이면 true */
function turnRound(go, { busy, still, Q }, dt) {
  if (S.tn && !S.tn.out && (busy || still || S.fl)) {
    S.tn.out = true;
    S.turn = S.tn.w;
  }
  if (!S.tn && !S.fl && go.want && go.aim !== null && !busy && S.v < 0.35 && S.bv < 0.1 && Math.abs(S.turn) < 1.5) {
    const a = (S.head - go.aim + 4 * Math.PI) % (2 * Math.PI);
    if (a > 2.3 && a < 3.75) {
      S.tn = { t: 0.17, from: S.head, a, out: false, w: 0 };
      sound.play('천', { delay: 0.42, gain: 0.7 });
    }
  }
  const { tn } = S;
  if (!tn) return false;
  const turning = !tn.out;
  tn.t += dt * TURN;
  if (turning) {
    const Y = clips['돌아서기'].yaw,
      i = Math.min(tn.t * 30, Y.length - 1.01),
      k = Math.floor(i),
      h = wrap(tn.from - tn.a * (1 - lerp(Y[k], Y[k + 1], i - k) / 180));
    tn.w = wrap(h - S.head) / Math.max(dt, 1e-4);
    S.head = h;
    if ((go.want && tn.t > (Q ? 1.95 : 1.42)) || tn.t > 3.1) {
      tn.out = true;
      S.turn = tn.w;
    }
    go.want = false;
  }
  S.tnW = tn.out ? S.tnW - dt / 0.28 : Math.min(1, S.tnW + dt / 0.13);
  if (S.tnW <= 0) {
    S.tnW = 0;
    S.tn = null;
  }
  return turning;
}
/** 몸을 돌린다. 정해진 빠르기 안에서만 돌고, 싸우는 동안 공격을 시작하면 석상 쪽으로 돌아선다. 돌려준 값은 남은 각 */
function steer(go, { A, busy, bk, still }, dt) {
  const diff = go.want && go.aim !== null ? wrap(go.aim - S.head) : 0,
    max = busy ? (S.fl ? 1.8 : 0.8) : S.fl ? 2.7 : S.v > 2 ? 3.4 : 4.2,
    to = go.want ? clamp(diff * 7, -max, max) : bk ? -clamp(go.ix, -1, 1) * 1.1 : 0;
  S.turn = still || (S.tn && !S.tn.out) ? 0 : damp(S.turn, to, 14, dt);
  S.head = wrap(S.head + S.turn * dt);
  if (busy && !still && A.hits.length && A.t < A.hits[0].h && !HITS[A.n] && A.n !== '순간이동' && duel?.target(12))
    S.head = wrap(S.head + clamp(wrap(duel.bearing() - S.head) * 9, -5, 5) * dt);
  return diff;
}
/** 앞뒤로 나아가고 벽·기둥·석상에 막힌다. 막히면 빠르기도 줄어 제자리걸음을 하지 않는다 */
function move(go, { Q, busy, bk, still, turning, diff }, dt) {
  const air = S.fl,
    face = clamp(1.15 - Math.abs(diff) * 0.62, 0.12, 1),
    top = air ? (go.run ? FLY.fast : FLY.v) : go.run ? RUN.v : WALK.v * (Q ? 1 : go.soft),
    goal = go.want && (!busy || air) && S.bv < 0.1 ? Math.min(go.limit, top) * face * (busy ? 0.45 : 1) : 0,
    rate = air ? (goal > S.v ? 3.2 : 2.4) : goal > S.v ? (S.v < WALK.v ? 3.6 : 3.4) : busy ? 9 : S.v > WALK.v ? 6.5 : 3.4,
    v0 = S.v,
    b0 = S.bv,
    back = bk && S.v < 0.12 && !turning ? BACK.v : 0;
  S.bv = back > S.bv ? Math.min(back, S.bv + 2.2 * dt) : Math.max(back, S.bv - 3.2 * dt);
  S.v = goal > S.v ? Math.min(goal, S.v + rate * dt) : Math.max(goal, S.v - rate * dt);
  S.acc = damp(S.acc, (S.v - v0 - S.bv + b0) / dt, 9, dt);
  const mv = S.v - S.bv,
    p = hero.position;
  v1.set(Math.sin(S.head), 0, Math.cos(S.head));
  p.addScaledVector(v1, mv * dt);
  const px = p.x - v1.x * mv * dt,
    pz = p.z - v1.z * mv * dt;
  solids(p.z, (x, z, r) => {
    const dx = p.x - x,
      dz = p.z - z,
      d = Math.hypot(dx, dz),
      R = r + 0.42;
    if (d < R && d > 1e-4) {
      p.x = x + (dx / d) * R;
      p.z = z + (dz / d) * R;
    }
  });
  if (!Q || Q.m === 'go') wallThrone(p);
  if (!still) duel?.block(p, 0.4);
  p.x = clamp(p.x, -HALF, HALF);
  p.y = slope(p.z) * smoothstep(3.6 - Math.abs(p.x), 0, 0.4);
  const real = Math.hypot(p.x - px, p.z - pz) / Math.max(dt, 1e-4);
  if (real < S.v * 0.98) S.v = lerp(S.v, real, 0.12);
  if (real < S.bv * 0.98) S.bv = lerp(S.bv, real, 0.12);
  p.z = Math.min(p.z, 400);
  if (S.v > 0.02 && v0 <= 0.02) S.phase = startPhase;
  if (S.bv > 0 && b0 <= 0) S.bp = startBack;
}
/** 걸음의 때를 나아간 만큼 넘긴다. wm: 걷는 정도, us: 그 가운데 뛰는 정도, bw: 뒷걸음, beat: 1초에 넘어가는 주기 */
function stride({ busy, bk, turning }, dt) {
  S.flW = damp(S.flW, S.fl ? 1 : 0, S.fl ? 4 : 9, dt);
  S.ft += dt;
  // 제자리에서 돌 때도 발을 조금 옮긴다
  const shuffle = S.v < 0.5 && !busy && !bk && !turning && !S.fl && S.bv < 0.1 ? clamp(Math.abs(S.turn) / 3, 0, 1) * 0.5 : 0;
  S.step = damp(S.step, shuffle, 9, dt);
  const us = ease(clamp((S.v - WALK.v) / (RUN.v - WALK.v), 0, 1)),
    wm = Math.max(clamp(S.v / WALK.v, 0, 1), S.step),
    beat = Math.max(S.v, wm > 0 ? 0.55 * WALK.v : 0) / lerp(WALK.L, RUN.L, us),
    bw = ease(clamp(S.bv / BACK.v, 0, 1)),
    was = [S.phase, S.bp];
  S.phase = (S.phase + beat * dt) % 1;
  S.idle = (S.idle + dt) % dur('서있기');
  if (S.bv > 0) S.bp = (S.bp + backBeat() * dt) % 1;
  return { us, wm, bw, beat, was };
}
const ease = (k) => k * k * (3 - 2 * k),
  backBeat = () => Math.max(S.bv, 0.5 * BACK.v) / BACK.L;
/** 하던 동작을 넘기고, 끝날 무렵에 미리 눌러 둔 다음 동작을 잇는다. 돌려준 값은 동작이 몸을 차지한 정도 */
function act(A, dt) {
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
  const aw = ease(S.attW);
  if (S.next && S.t - S.next.t > 0.5) S.next = null;
  if (S.next && S.att && (S.att.out || S.att.t >= opens(S.att, S.next.n))) {
    const q = S.next;
    S.next = null;
    attack(q.n, q.as);
  }
  return aw;
}
/** 앉고 일어서는 동작을 넘긴다. 다 일어섰으면 null을 돌려준다 */
function settle(Q, still, dt) {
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
  return Q;
}
/**
 * 지금 섞을 동작. 걷기·뛰기·서기는 빠르기에 따라 섞고 나머지는 통째로 바꾼다. 바뀌는 순간의 차이는 motion이 blend초에 걸쳐 잇는다.
 * W: { 동작: [비중, 시각, 빠르기] }, over: 그 위에 몸의 일부만 덮는 동작, part: 이름이 바뀌면 새 동작으로 친다
 */
function mixture({ Q, still, air, us, wm, bw, beat }) {
  const A = S.att && !S.att.out ? S.att : null,
    own = A && { [A.n]: [1, A.t, A.rate] },
    mine = A && { part: A.n + A.id, blend: A.blend };
  if (still && Q) {
    const n = seatClip(Q.m),
      from = S.part,
      W = { [n]: [1, Q.m === 'on' ? Q.t % dur(n) : Q.t, 1] };
    // 앉은 채로는 왼팔만 움직인다
    if (A) return { spec: { W, over: own, bones: motion.left, shapes: motion.leftShapes, turn: motion.leftTurn }, ...mine };
    const blend = n === '턱괴기' || from === '턱괴기' ? (Q.m === 'up' ? 0.95 : 1.35) : from.startsWith('불끄기') ? 1.1 : 0.48;
    return { spec: { W }, part: n, blend };
  }
  if (A && !air) return { spec: { W: own }, ...mine };
  if (!A && S.tn && !S.tn.out) return { spec: { W: { 돌아서기: [1, S.tn.t, TURN] } }, part: '돌아서기', blend: 0.3 };
  if (air) {
    const gl = smoothstep(S.v, 0.25, FLY.v),
      W = { 부양: [1 - gl, S.ft, 1], 활공: [gl, S.ft, 1] };
    if (A) return { spec: { W, over: own, bones: motion.upper, shapes: motion.upperShapes }, ...mine };
    return { spec: { W }, part: 'air', blend: 0.95 };
  }
  const W = {
    뒷걸음: [bw, S.bp * dur('뒷걸음'), backBeat() * dur('뒷걸음')],
    서있기: [(1 - wm) * (1 - bw), S.idle, 1],
    걷기: [wm * (1 - us) * (1 - bw), S.phase * dur('걷기'), beat * dur('걷기')],
    뛰기: [wm * us * (1 - bw), S.phase * dur('뛰기'), beat * dur('뛰기')],
  };
  return { spec: { W }, part: 'ground', blend: S.part === 'air' ? 0.6 : 0.52 };
}
/** 발이 닿는 때마다 먼지와 발소리 */
function footfalls({ air, us, wm, bw, g, tw, sw_, was }, dt) {
  const passed = (c, from, to) => (from <= to ? c > from && c <= to : c > from || c <= to),
    either = (i) => '발' + (1 + i + 2 * (Math.random() < 0.5)); // 발마다 두 소리를 번갈아
  if (bw > 0.4 && g > 0.6 && !air)
    [0.05, 0.55].forEach((c, i) => {
      if (!passed(c, was[1], S.bp)) return;
      thud(i, 0.7);
      sound.play(either(i), { gain: 0.26 + 0.1 * Math.random(), rate: rnd(0.88, 0.98) });
    });
  if (S.tn && !S.tn.out)
    for (const [c, i] of [
      [1.05, 1],
      [1.62, 2],
    ])
      if (S.tn.t >= c && S.tn.t - dt * TURN < c) sound.play('발' + i, { gain: 0.34 });
  if (wm > 0.25 && bw < 0.3 && tw < 0.5 && g > 0.6 && sw_ < 0.3 && !air)
    contact[us > 0.5 ? '뛰기' : '걷기'].forEach((c, i) => {
      if (!passed(c, was[0], S.phase)) return;
      thud(i, 1 + 1.2 * us);
      sound.play(either(i), {
        gain: (0.38 + 0.55 * us) * (0.85 + 0.3 * Math.random()) * clamp(wm, 0.4, 1),
        rate: rnd(0.94, 1.06),
      });
    });
}

/** 한 장면 나아간다. 동작·모델링 화면은 제 tick이 대신 맡는다(view.tick) */
export function tick(dt) {
  if (view.tick) return view.tick(dt);
  view.pre?.(dt);
  if (view.name === 'play') lensTo(dt);
  S.t += dt;
  const go = read(),
    A = S.att;
  S.aim = go.aim;
  toThrone(go, dt);
  let Q = S.sit;
  const still = Q && (Q.m === 'down' || Q.m === 'on' || Q.m === 'up'); // 왕좌에 몸을 맡긴 동안
  if (still) Object.assign(go, { want: false, aim: null });
  if (A && go.manual && A.t > A.free) A.out = true;
  const busy = A && !A.out,
    bk = go.back && !Q && !busy && !S.fl && !S.scene,
    now = { A, Q, busy, bk, still };
  if (bk || S.scene) go.want = false;
  now.turning = turnRound(go, now, dt);
  now.diff = steer(go, now, dt);
  move(go, now, dt);
  Object.assign(now, stride(now, dt), { air: S.fl, tw: ease(S.tnW) });
  now.aw = act(A, dt);
  now.g = 1 - now.aw;
  now.Q = Q = settle(Q, still, dt);
  now.sw_ = ease(S.sitW);
  const { spec, part, blend } = mixture(now);
  S.part = part;
  put(motion.step(spec, part, dt, blend));
  footfalls(now, dt);
  finish(dt, { ...now, want: go.want, ix: go.ix, iy: go.iy });
  if (view.name === 'play' && !lessMotion.matches) idle();
}
