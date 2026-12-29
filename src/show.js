// 전시 화면: 어두운 성에서 눈빛부터 켜지는 등장 장면과, 부위마다 다가가 보는 다섯 자리.
// 몸은 조작 화면과 같은 계산으로 움직이고, 여기서는 카메라와 불빛만 지휘한다
import * as THREE from 'three';
import { $, clamp, damp, lerp, smoothstep, wrap, lessMotion } from './base.js';
import { view, camera, hero, lens } from './screen.js';
import { SEAT } from './ground.js';
import { cam, ptr } from './follow.js';
import { sound } from './audio.js';
import { storm } from './effects.js';
import { S, motion, bones, seams, tipAt } from './hero.js';
import { attack, rise, silence } from './acts.js';
import { stage, dispel } from './room.js';
import { mouse } from './finish.js';
import { t as say } from './lang.js';

const { smootherstep } = THREE.MathUtils,
  FULL = { room: 1, win: 1, body: 1, eye: 1, turn: 0, key: 1, moon: 1, fire: 1, guard: 1 },
  DARK = { room: 0, win: 0, body: 0 },
  HALL = [0, 0, -11]; // 전시하는 자리: 화로 넷 가운데
/** 보는 자리. at: 몸에서 볼 곳(m), yaw: 앞에서 왼쪽으로 돈 각, box: 화면에 들어와야 할 가로/세로, light: 불빛 배율 */
const STOPS = [
  {
    name: '가면',
    line: '표정이 없다. 눈구멍 안쪽에서만 불이 탄다.',
    at: [0, 1.76, 0.05],
    yaw: -0.42,
    pitch: -0.13,
    dist: 1.5,
    fov: 24,
    box: 0.8,
    light: { room: 0.32, win: 0.5, body: 0.8, eye: 1.05, turn: -0.5, key: 0.75, moon: 1.1, fire: 1 },
  },
  {
    name: '가슴 갑옷',
    line: '두들겨 편 강철판을 겹쳤다. 긁힌 자국은 닦지 않는다.',
    at: [0, 1.4, 0.06],
    yaw: 0.5,
    pitch: -0.12,
    dist: 1.75,
    fov: 28,
    box: 0.85,
    light: { room: 0.6, win: 0.6, body: 1, eye: 0.9, turn: 0.35, key: 1.25, moon: 0.7, fire: 1.4 },
  },
  {
    name: '망토',
    line: '걸음보다 한 박자 늦게 따라온다.',
    at: [0, 1.02, -0.1],
    yaw: 2.55,
    pitch: -0.08,
    dist: 3.9,
    fov: 34,
    box: 0.62,
    light: { room: 1, win: 1.3, body: 1.35, eye: 1, turn: 0.2, key: 1.5, moon: 1.25, fire: 1.9 },
  },
  {
    name: '지팡이',
    line: '끝에 박힌 불씨는 꺼지지 않는다.',
    tip: true,
    yaw: 5.6,
    pitch: -0.12,
    dist: 1.5,
    fov: 28,
    box: 0.8,
    light: { room: 0.35, win: 0.6, body: 0.7, eye: 1, turn: 0.4, key: 0.6, moon: 1, fire: 1.2 },
  },
  {
    name: '마법진',
    line: '바닥을 한 번 찍으면 성 안의 불이 모두 초록으로 바뀐다.',
    at: [0, 1.12, 0],
    yaw: 6.6,
    pitch: -0.13,
    dist: 5,
    fov: 40,
    box: 0.72,
    light: FULL,
    cast: true,
  },
];
/** 조작 화면의 처음 카메라. 전시를 끝낼 때 여기까지 물러난 뒤 넘겨준다 */
const PLAY = { at: [0, 1.13, 0], yaw: 0.42, pitch: -0.12, dist: 4.3, fov: 38, box: 0.7, light: FULL };
/** 등장 장면의 때(초) */
const EYES = 0.5,
  CUT = 2.3, // 눈빛만 보이던 화면에서 홀 전체로
  FIRES = [
    [2.2, -9],
    [2.6, -14],
    [3.1, -19],
    [3.8, -24],
    [4.5, -31],
  ],
  WORDS = 4.75, // 어둠 속에서 먼저 목소리가 들리고, 말이 끝나기 전에 일어선다
  RISE = 6.9;

/** 화면과 단추를 잇고, 화면을 바꾸는 쪽(views.js)이 부를 함수를 돌려준다 */
export function setupShow() {
  const body = document.body,
    A = new THREE.Vector3(),
    T = new THREE.Vector3();
  const G = {
    phase: '', // 'intro': 등장, 'stop': 전시, 'leave': 조작 화면으로 물러나는 중
    t: 0,
    i: 0,
    k: 1, // 자리를 옮긴 정도
    long: 2, // 옮기는 데 걸리는 시간
    out: 0, // 등장 장면을 끝내며 어두워지기 시작한 뒤의 시간
    rose: false,
    rest: 0, // 다 일어선 뒤 머문 시간
    hold: false, // 첫 화면: 어둠 속에 눈빛만 켜 두고 들어오기를 기다린다
    glow: 0,
    words: null, // 울리고 있는 말
    wait: 0,
    px: 0,
    py: 0,
  };
  const now = { at: new THREE.Vector3(), yaw: 0, pitch: 0, dist: 4, fov: 30, box: 0.7 },
    from = { at: new THREE.Vector3() },
    MOVE = ['yaw', 'pitch', 'dist', 'fov', 'box'],
    speed = { at: new THREE.Vector3(), yaw: 0, pitch: 0, dist: 0, fov: 0, box: 0 }, // 지금 옮겨 가는 빠르기
    was = { at: new THREE.Vector3() };
  let to = STOPS[0],
    yawTo = 0;

  const names = $('stops');
  STOPS.forEach((p, i) => {
    const b = document.createElement('button');
    b.textContent = say(p.name);
    b.addEventListener('click', () => go(i));
    names.append(b);
  });
  const buttons = [...names.children];
  function label() {
    const p = STOPS[G.i];
    $('partname').textContent = say(p.name);
    $('partline').textContent = say(p.line);
  }
  /** 이름표는 카메라가 자리를 잡을 무렵에 바뀐다 */
  let later = 0;
  function paint() {
    body.dataset.show = G.phase;
    buttons.forEach((b, i) => {
      b.setAttribute('aria-current', i === G.i ? 'step' : 'false');
      b.classList.toggle('past', i < G.i);
    });
    const end = G.i === STOPS.length - 1;
    if (end && document.activeElement === $('next')) buttons[G.i].focus(); // 단추가 사라져도 키보드로 있던 자리를 잃지 않게
    $('next').hidden = end;
    const tag = $('tag');
    clearTimeout(later);
    tag.classList.add('away');
    if (G.phase !== 'stop') return;
    later = setTimeout(
      () => {
        label();
        tag.classList.remove('away');
      },
      lessMotion.matches ? 80 : G.long * 480,
    );
  }

  // ───────── 자리 옮기기
  function aimOf(p, out) {
    if (p.tip)
      out
        .copy(tipAt())
        .sub(hero.position)
        .setY(out.y - 0.04);
    else out.set(...p.at);
    return out;
  }
  /** 지금 자리와 빠르기에서 새 자리로 떠난다. 많이 돌수록 오래 걸린다 */
  function head(p, yaw) {
    to = p;
    yawTo = yaw;
    Object.assign(from, now, { at: from.at.copy(now.at) });
    if (G.k >= 1) Object.assign(speed, { at: speed.at.set(0, 0, 0), yaw: 0, pitch: 0, dist: 0, fov: 0, box: 0 });
    Object.assign(was, speed, { at: was.at.copy(speed.at) });
    G.k = 0;
    G.long = 1.8 + 0.6 * Math.abs(yaw - now.yaw);
  }
  function go(i, cut = false) {
    i = clamp(i, 0, STOPS.length - 1);
    if (G.phase !== 'stop' || (i === G.i && !cut)) return;
    const near = Math.abs(i - G.i) === 1;
    // 바로 옆 자리로 갈 때는 늘 같은 쪽으로 돌아, 다섯 자리를 거치면 인물을 한 바퀴 돌게 된다
    const { yaw } = STOPS[i],
      { yaw: last } = STOPS[G.i];
    head(STOPS[i], now.yaw + (near ? yaw - last + wrap(last - now.yaw) : wrap(yaw - now.yaw)));
    G.i = i;
    G.wait = 0.9;
    if (cut || lessMotion.matches) {
      G.k = 1;
      Object.assign(now, { yaw: to.yaw, pitch: to.pitch, dist: to.dist, fov: to.fov, box: to.box });
      aimOf(to, now.at);
      Object.assign(stage, DARK);
    }
    paint();
  }
  const step = (d) => go(G.i + d);

  // ───────── 등장
  function intro(hold = false) {
    G.phase = 'intro';
    G.t = G.out = G.i = G.glow = 0;
    G.hold = hold;
    body.toggleAttribute('data-hold', hold);
    if (!hold) sound.music?.open();
    G.rose = false;
    Object.assign(S, { sit: { m: 'on', t: 0 }, sitW: 1, last: 'on', lastT: 0, head: 0, chin: true, chinW: 1 });
    hero.position.copy(SEAT);
    motion.cut();
    Object.assign(stage, FULL, DARK, { front: 6, room: 1, eye: 0 });
    paint();
  }
  /** 불이 모두 꺼진 사이에 홀 가운데로 옮기고 첫 자리를 비춘다 */
  function hall() {
    G.words?.stop();
    Object.assign(S, { sit: null, sitW: 0, chin: false, chinW: 0, att: null, attW: 0, head: 0, look: 0, nod: 0, rest: 1 });
    hero.position.set(...HALL);
    motion.cut();
    dispel();
    Object.assign(stage, FULL, DARK, { front: -1e3 });
    G.phase = 'stop';
    G.hold = false;
    body.removeAttribute('data-hold');
    sound.music?.close();
    G.i = 0;
    now.yaw = STOPS[0].yaw;
    go(0, true);
  }
  /** 누르고 들어온다. 이때부터 소리를 낼 수 있어 등장 곡과 장면이 함께 시작된다 */
  function enter() {
    if (!G.hold) return;
    G.hold = false;
    G.t = 0;
    body.removeAttribute('data-hold');
    sound.music?.open();
  }
  function skip() {
    if (G.phase !== 'intro') return;
    if (G.hold) enter();
    else {
      G.out ||= 1e-3;
      G.words?.stop();
    }
  }
  function introStep(dt) {
    // 느린 기기에서는 장면이 밀리므로 등장 곡의 시각을 따라잡는다. 박자와 타격이 어긋나지 않는다
    const late = (sound.music?.clock ?? 0) - G.t - dt;
    if (late > 0.03) dt += late;
    G.t += dt;
    const t = G.t;
    if (G.hold) {
      stage.front = 6;
      stage.win = stage.guard = stage.body = 0;
      stage.eye = G.glow = 0.8 * smoothstep(t, 0.4, 2) * (0.88 + 0.12 * Math.sin(t * 1.6)); // 숨 쉬듯 밝아졌다 어두워진다
      return;
    }
    G.glow *= Math.exp(-9 * dt);
    // 눈빛이 켜졌다가 한 번 감기고, 홀이 보일 때 다시 뜬다
    stage.eye =
      t < CUT
        ? (1.5 * smoothstep(t, EYES, EYES + 0.35) - 0.5 * smoothstep(t, EYES + 0.4, EYES + 1.1)) *
          (1 - smoothstep(t, CUT - 0.35, CUT - 0.1))
        : 1.4 * smoothstep(t, CUT, CUT + 0.5) - 0.4 * smoothstep(t, 5, 7);
    stage.eye = Math.max(stage.eye, G.glow);
    let z = 0;
    for (const [at, front] of FIRES) {
      if (t >= at && t - dt < at) sound.play('손뻗기', { gain: 0.35, rate: 1.3 });
      z = lerp(z, front, smoothstep(t, at, at + 0.6));
    }
    stage.front = t < CUT ? 6 : z;
    stage.win = smoothstep(t, 4.4, 7.4);
    stage.guard = smoothstep(t, RISE - 1.1, RISE - 0.1); // 주인이 일어서기 직전에 석상들이 먼저 눈을 뜬다
    const at = (s) => t >= s && t - dt < s;
    if (at(1.5)) storm.flash([[0, 0.8]], { fade: 6 }); // 눈빛만 떠 있던 어둠에서 가면의 윤곽이 드러난다
    if (at(CUT + 0.12)) {
      storm.flash(
        [
          [0, 1],
          [0.17, 0.7],
        ],
        { bolt: 1, fade: 3.6 },
      ); // 홀이 처음 보이는 순간
      sound.play('천둥', { delay: 0.7, gain: 0.9 });
    }
    stage.body = 0.1 * smoothstep(t, 3, 4.4) + 0.45 * smoothstep(t, 4.5, 5.8) + 0.45 * smoothstep(t, 6, 8.2);
    if (at(WORDS) && !G.out) G.words = sound.play('등장말', { gain: 0.9 });
    if (t >= RISE && !G.rose) {
      G.rose = true;
      rise();
      sound.play('천', { delay: 0.6, gain: 0.9, rate: 0.9 });
    }
    if (G.rose && !S.sit && !G.out) {
      G.rest += dt;
      if (G.rest > 0.8) skip();
    } else G.rest = 0;
    if (G.out) {
      G.out += dt;
      const k = smoothstep(G.out, 0, 0.7);
      stage.room = 1 - k;
      stage.win *= 1 - k;
      stage.body *= 1 - k;
      if (G.out > 0.85) hall();
    }
  }
  function introCamera() {
    const t = G.t;
    if (t < CUT || G.hold) {
      bones.Head.getWorldPosition(now.at).y += 0.07;
      camera.position.set(0.16, now.at.y - 0.16, now.at.z + 2.15 - (G.hold ? 0 : 0.13 * t));
      now.fov = 21;
      now.box = 0.6;
      return;
    }
    // 불이 켜지는 쪽으로 낮게 미끄러져 들어가 계단 앞에서 올려다본다
    const k = smoothstep(t, CUT - 0.9, 9.9),
      up = smoothstep(t, RISE + 0.4, RISE + 3);
    now.fov = lerp(33, 32, k);
    now.box = lerp(1.3, 0.62, k);
    camera.position.set(lerp(-0.5, 0.42, k), lerp(0.85, 0.46, k), lerp(-2.5, SEAT.z + 4.5, k));
    now.at.set(0, lerp(1.95, 1.8, k) + 0.12 * up, SEAT.z + lerp(0.2, 0.05, up));
  }

  // ───────── 매 프레임
  function pre(dt) {
    storm.hold = G.phase !== 'stop'; // 등장 장면의 번개는 위에서 때를 정해 친다
    if (G.phase === 'intro') return introStep(dt);
    const L = to.light,
      moving = G.k < 1,
      dip = moving ? 1 - 0.6 * Math.sin(Math.PI * G.k) : 1;
    for (const n in FULL) {
      const dim = n in DARK ? dip : 1;
      stage[n] = damp(stage[n], (L[n] ?? 1) * dim, 3.2, dt);
    }
    if (moving) return;
    G.wait -= dt;
    if (to.cast && !S.att && !S.mg && G.wait <= 0) {
      attack('마법진');
      G.wait = 2.6;
    }
    if (to.name === '가슴 갑옷' && !S.att && G.wait <= 0) {
      seams.swell();
      G.wait = 9;
    }
    if (to.name === '망토' && !S.att && G.wait <= 0) {
      attack('망토젖히기');
      G.wait = 5;
    }
  }
  function aim(dt) {
    if (G.phase === 'intro') introCamera();
    else {
      if (G.k < 1) {
        const k0 = G.k;
        G.k = Math.min(1, G.k + dt / G.long);
        const k = smootherstep(G.k, 0, 1),
          coast = G.long * G.k * (1 - G.k) ** 3, // 옮겨 가던 중이었으면 그 빠르기를 이어받는다
          s = (G.k - k0) * G.long || 1;
        aimOf(to, T);
        A.copy(now.at);
        now.at.lerpVectors(from.at, T, k).addScaledVector(was.at, coast);
        speed.at.copy(now.at).sub(A).divideScalar(s);
        for (const n of MOVE) {
          let v = lerp(from[n], n === 'yaw' ? yawTo : to[n], k) + was[n] * coast;
          // 옆으로 도는 동안 몸에 닿지 않게 살짝 물러난다
          if (n === 'dist') v += 0.7 * Math.sin(Math.PI * k) ** 2 * clamp(Math.abs(yawTo - from.yaw) / 2, 0, 1);
          speed[n] = (v - now[n]) / s;
          now[n] = v;
        }
      } else if (to.tip) now.at.lerp(aimOf(to, T), 1 - Math.exp(-3 * dt));
      // 마우스를 따라 시점이 조금 기운다
      const live = G.phase === 'stop' && !lessMotion.matches && performance.now() - mouse.at < 6000;
      G.px = damp(G.px, live ? mouse.x : 0, 2.5, dt);
      G.py = damp(G.py, live ? mouse.y : 0, 2.5, dt);
      const y = now.yaw + 0.07 * G.px,
        p = now.pitch - 0.045 * G.py,
        c = Math.cos(p) * now.dist;
      A.copy(hero.position).add(now.at);
      camera.position.set(A.x + Math.sin(y) * c, Math.max(A.y + Math.sin(p) * now.dist, 0.16), A.z + Math.cos(y) * c);
    }
    cam.at.copy(now.at);
    if (G.phase !== 'intro') cam.at.add(hero.position);
    camera.lookAt(cam.at);
    A.copy(camera.position).sub(cam.at);
    cam.dist = cam.dist0 = cam.dd = A.length();
    cam.yaw = cam.dy = Math.atan2(A.x, A.z);
    cam.pitch = cam.dp = Math.asin(A.y / cam.dist);
    cam.occ = 1;
    cam.shake = cam.bob = cam.bobV = 0;
    if (G.phase === 'leave') {
      if (G.k >= 1 || ptr.size) close();
      return;
    }
    // 글이 왼쪽 아래에 있으니 넓은 화면에서는 인물을 오른쪽으로, 좁은 화면에서는 위로 민다
    const w = innerWidth,
      h = innerHeight,
      wide = w > h * 1.1,
      talk = G.phase === 'stop' ? 1 : 0,
      f = 2 * Math.atan(Math.tan((now.fov * Math.PI) / 360) * Math.max(1, (now.box * h) / w));
    lens((f * 180) / Math.PI, wide ? -0.13 * w * talk : 0, wide ? 0 : 0.1 * h * talk);
  }

  // ───────── 조작: 화살표·Space, 휠, 밀기
  function key(e) {
    if (e.repeat) return;
    if (G.phase === 'intro') {
      if (!['Escape', 'Space', 'Enter', 'ArrowRight', 'ArrowDown'].includes(e.code)) return;
      skip();
    } else if (['ArrowRight', 'ArrowDown', 'PageDown', 'Space'].includes(e.code)) step(1);
    else if (['ArrowLeft', 'ArrowUp', 'PageUp'].includes(e.code)) step(-1);
    else return;
    e.preventDefault();
  }
  let start = null,
    roll = 0,
    rolled = 0,
    held = false;
  const c = $('c');
  c.addEventListener('pointerdown', (e) => {
    if (view.name === 'show') start = ptr.size === 1 ? [e.clientX, e.clientY] : null;
  });
  c.addEventListener('pointerup', (e) => {
    if (view.name !== 'show' || !start) return;
    const x = e.clientX - start[0],
      y = e.clientY - start[1];
    start = null;
    if (G.phase === 'intro') skip();
    else if (Math.abs(x) > 44 && Math.abs(x) > Math.abs(y) * 1.3) step(x < 0 ? 1 : -1);
  });
  // 휠은 한 번 굴릴 때 한 자리만 간다. 손을 뗀 뒤 흘러오는 값은 버린다
  c.addEventListener(
    'wheel',
    (e) => {
      if (view.name !== 'show' || G.hold) return; // 휠로 들어오면 브라우저가 소리를 막는다
      const t = performance.now(),
        d = Math.abs(e.deltaY) > Math.abs(e.deltaX) ? e.deltaY : e.deltaX;
      if (t - rolled > 180) {
        roll = 0;
        held = false;
      }
      rolled = t;
      roll += d;
      if (held || Math.abs(roll) < 40) return;
      held = true;
      if (G.phase === 'intro') skip();
      else step(Math.sign(roll));
    },
    { passive: true },
  );
  $('skip').addEventListener('click', skip);
  $('enter').addEventListener('click', enter);
  $('next').addEventListener('click', () => step(1));
  $('replay').addEventListener('click', () => {
    dispel();
    silence();
    Object.assign(S, { att: null, attW: 0 });
    intro();
  });

  function close() {
    clearTimeout(later);
    if (G.phase === 'intro') sound.music?.close();
    G.words?.stop();
    body.removeAttribute('data-hold');
    G.hold = false;
    Object.assign(view, { pre: null, aim: null });
  }
  return {
    G,
    /** withIntro면 왕좌에서 시작한다. 움직임 줄이기를 켠 사람에게는 바로 첫 자리를 보인다 */
    open(withIntro) {
      Object.assign(view, { tick: null, key, pre, aim });
      if (withIntro && !lessMotion.matches) {
        intro(true);
        if ('gate' in body.dataset) G.t = 2; // 그림으로 먼저 뜬 눈빛을 이어받는다
      } else hall();
    },
    enter,
    close,
    /** 홀에 서 있었으면 자세도 불빛도 끊지 않고 카메라만 물러나며 조작으로 넘긴다 */
    leave() {
      close();
      if (G.phase !== 'stop' || lessMotion.matches) return false;
      G.phase = 'leave';
      head(PLAY, now.yaw + wrap(PLAY.yaw - now.yaw));
      view.aim = aim;
      return true;
    },
    reset: () => Object.assign(stage, FULL, { front: -1e3 }),
    go,
  };
}
