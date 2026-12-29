// 네 화면(전시·조작·동작 보기·모델링 보기)을 바꾸는 일. 주소의 # 뒤와 머리줄의 단추가 여기로 온다
import { view, hero, resize } from './screen.js';
import { cam } from './follow.js';
import { S, motion, clips } from './hero.js';
import { silence } from './acts.js';
import { dispel, setStage } from './room.js';
import { input } from './keys.js';
import { setupShow } from './show.js';
import { setupMotionView } from './motionview.js';
import { setupModelView } from './modelview.js';

/** sk: 몸을 이루는 그물, parts: 부품마다 이름과 삼각형 수 */
export function setupViews(sk, parts) {
  const show = setupShow(),
    motions = setupMotionView(),
    model = setupModelView(sk, parts);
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
    motions.close();
    model.close();
    motion.cut();
    view.key = view.tick = null;
    view.near = name === 'play' ? 1.4 : 1.15;
    view.fov = name === 'play' ? 38 : 46;
    view.shift = name === 'play' || name === 'show' ? null : (w) => (w > 760 ? [-132, 40] : [0, name === 'model' ? 96 : 84]);
    cam.free = 0;
    if (name === 'motion') motions.open();
    else if (name === 'model') model.open();
    else if (name === 'show') show.open(withIntro);
    else {
      hero.position.set(0, 0, -11);
      S.head = 0;
      Object.assign(cam, { yaw: 0.42, dy: 0.42, pitch: -0.12, dp: -0.12, dist: 4.3, dd: 4.3, shake: 0, bob: 0 });
      cam.at.set(0, 1.12, -11);
    }
    resize();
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
    if (name === 'motion' && clip in clips) motions.M.n = clip;
    if (name === 'motion' && view.name === 'motion' && clip in clips) motions.pick(clip);
    else open(['play', 'motion', 'model'].includes(name) ? name : 'show', first === true && name !== 'show'); // 등장 장면은 처음 들어올 때만
  };
  addEventListener('popstate', route);
  route(true);
  return { open, show, motions, model };
}
