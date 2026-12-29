// 사진 찍기: 시간을 멈춘 채 카메라만 움직여 고르고, 화면보다 크게 다시 그려 저장한다
import * as THREE from 'three';
import { $, TZ, clamp } from './base.js';
import { view, camera, hero, renderer, resize, sizeTo, draw } from './screen.js';
import { rig } from './light.js';
import { t } from './lang.js';

const SHAPE = { full: 0, square: 1, tall: 9 / 16 }, // 가로÷세로. 0이면 화면 그대로
  UP = new THREE.Vector3(0, 1, 0),
  v = new THREE.Vector3();

/** 사진 화면. 준비가 끝난 뒤에 생긴다 */
export let photo;
/** busy: 지금 사진을 찍을 수 없는가 */
export function setupPhoto(busy) {
  const box = $('photo'),
    pad = $('lens'),
    said = $('shotsaid'),
    fine = matchMedia('(hover: hover) and (pointer: fine)'),
    keys = new Set(),
    ptr = new Map(),
    P = { on: false, yaw: 0, pitch: 0, dist: 3, fov: 38, at: new THREE.Vector3(), shape: 'full', turn: 0, busy: false };
  let pinch = null,
    back = null;

  /** 사진에 담기는 네모. 화면 가운데에 두고 아래 단추를 피한다 */
  function frame() {
    const w = innerWidth,
      h = innerHeight,
      k = SHAPE[P.shape];
    if (!k) return [w, h];
    const H = Math.min(h - 2 * (h < 500 ? 64 : 84), (w - 24) / k);
    return [H * k, H];
  }
  function layout() {
    const [w, h] = frame();
    box.style.setProperty('--w', w + 'px');
    box.style.setProperty('--h', h + 'px');
    box.dataset.shape = P.shape;
    box.querySelectorAll('[data-shape]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.shape === P.shape));
  }

  function open(e) {
    if (P.on || (view.name === 'show' && busy())) return;
    P.on = true;
    back = e?.detail > 0 ? null : document.activeElement; // 마우스로 열었으면 초점을 돌려주지 않는다. Space가 이 단추를 다시 누르게 된다
    camera.getWorldDirection(v);
    // 보던 곳에서 그대로 시작한다. 도는 중심은 시선 위에서 인물과 가장 가까운 점
    P.dist = clamp(
      P.at
        .copy(hero.position)
        .setY(hero.position.y + 1.15)
        .sub(camera.position)
        .dot(v),
      0.5,
      8,
    );
    P.at.copy(camera.position).addScaledVector(v, P.dist);
    P.yaw = Math.atan2(-v.x, -v.z);
    P.pitch = Math.asin(clamp(-v.y, -1, 1));
    P.fov = camera.fov;
    P.turn = rig.rotation.y - P.yaw;
    document.body.dataset.photo = '';
    box.hidden = false;
    said.textContent = '';
    $('phototip').textContent = t(
      fine.matches
        ? '시간이 멈췄습니다. 끌어서 돌리고, 휠로 다가가고, 방향키로 옮깁니다'
        : '시간이 멈췄습니다. 끌어서 돌리고, 두 손가락으로 다가가거나 옮깁니다',
    );
    layout();
    $('shoot').focus({ preventScroll: true });
  }
  function close() {
    P.on = false;
    ptr.clear();
    keys.clear();
    box.hidden = true;
    delete document.body.dataset.photo;
    resize();
    if (back?.matches?.('#shot')) back.focus({ preventScroll: true });
  }

  /** 화면 위의 움직임(px)만큼 옆과 위아래로 옮긴다 */
  function shift(x, y) {
    const k = (2 * P.dist * Math.tan((P.fov * Math.PI) / 360)) / innerHeight;
    v.set(1, 0, 0).applyQuaternion(camera.quaternion);
    P.at.addScaledVector(v, -x * k);
    v.set(0, 1, 0).applyQuaternion(camera.quaternion);
    P.at.addScaledVector(v, y * k);
    v.copy(P.at).sub(hero.position);
    P.at.set(clamp(v.x, -2.5, 2.5), clamp(v.y, 0.1, 3.2), clamp(v.z, -2.5, 2.5)).add(hero.position); // 인물을 잃어버리지 않게
  }
  const zoom = (k) => (P.dist = clamp(P.dist * k, 0.5, 8));

  /** 멈춘 동안 매 프레임. 카메라만 다시 놓는다 */
  function step(dt) {
    const [x, y] = [keys.has('r') - keys.has('l'), keys.has('u') - keys.has('d')];
    if (x || y) shift(-x * 260 * dt, y * 260 * dt);
    const c = Math.cos(P.pitch);
    v.set(Math.sin(P.yaw) * c, Math.sin(P.pitch), Math.cos(P.yaw) * c);
    let d = P.dist;
    if (v.y < 0) d = Math.min(d, Math.max(P.at.y - 0.1, 0.05) / -v.y); // 바닥 아래로 내려가지 않는다
    if (view.name !== 'model') {
      if (v.x) d = Math.min(d, (8.2 - Math.sign(v.x) * P.at.x) / Math.abs(v.x));
      if (v.z < 0) d = Math.min(d, Math.max((TZ - 11.1 - P.at.z) / v.z, 0.3));
    }
    camera.position.copy(P.at).addScaledVector(v, d);
    camera.up.copy(UP);
    camera.lookAt(P.at);
    rig.rotation.y = P.yaw + P.turn; // 인물을 비추는 빛은 평소처럼 카메라를 따라 돈다
    lens(P.fov, innerWidth / innerHeight);
  }
  function lens(fov, aspect) {
    camera.clearViewOffset();
    camera.fov = fov;
    camera.aspect = aspect;
    camera.updateProjectionMatrix();
  }

  async function shoot() {
    if (P.busy) return;
    P.busy = true;
    const [w, h] = frame(),
      long = fine.matches ? 2880 : 2160,
      k = long / Math.max(w, h),
      W = Math.round(w * k),
      H = Math.round(h * k);
    let blob = null;
    try {
      lens((Math.atan(Math.tan((P.fov * Math.PI) / 360) * (h / innerHeight)) * 360) / Math.PI, w / h);
      sizeTo(W, H);
      draw();
      const done = new Promise((ok) => renderer.domElement.toBlob(ok, 'image/png')); // 그린 바로 그 순간에 부탁해야 그림이 남아 있다
      resize();
      step(0);
      draw();
      box.classList.remove('snap');
      void box.offsetWidth;
      box.classList.add('snap');
      blob = await done;
      if (blob && (await save(blob))) said.textContent = t('사진을 저장했습니다');
      else if (!blob) said.textContent = t('사진을 저장하지 못했습니다');
    } catch (e) {
      console.error(e);
      said.textContent = t('사진을 저장하지 못했습니다');
    }
    P.busy = false;
  }
  /** 휴대폰에서는 공유 창을 열어 사진첩에 넣을 수 있게 하고, 아니면 파일로 받는다. 공유를 그만두면 거짓 */
  async function save(blob) {
    const s = new Date(Date.now() - new Date().getTimezoneOffset() * 6e4)
        .toISOString()
        .slice(0, 19)
        .replace(/[-:]/g, '')
        .replace('T', '-'),
      name = `dark-sorcerer-${s}.png`,
      file = new File([blob], name, { type: 'image/png' });
    if (!fine.matches && navigator.canShare?.({ files: [file] }))
      try {
        await navigator.share({ files: [file] });
        return true;
      } catch (e) {
        if (e.name === 'AbortError') return false;
      }
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 3e4);
    return true;
  }

  // ───────── 손과 자판
  pad.addEventListener('pointerdown', (e) => {
    ptr.set(e.pointerId, [e.clientX, e.clientY]);
    pad.setPointerCapture(e.pointerId);
    pinch = null;
  });
  pad.addEventListener('pointermove', (e) => {
    const q = ptr.get(e.pointerId);
    if (!q) return;
    const x = e.clientX - q[0],
      y = e.clientY - q[1];
    ptr.set(e.pointerId, [e.clientX, e.clientY]);
    if (ptr.size === 2) {
      const [a, b] = [...ptr.values()],
        now = [Math.hypot(a[0] - b[0], a[1] - b[1]), (a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
      if (pinch) {
        zoom(pinch[0] / Math.max(now[0], 1));
        shift(now[1] - pinch[1], now[2] - pinch[2]);
      }
      pinch = now;
    } else if (e.buttons === 2 || e.shiftKey) shift(x, y);
    else {
      P.yaw -= x * 0.0055;
      P.pitch = clamp(P.pitch + y * 0.004, -0.5, 1.3);
    }
  });
  for (const n of ['pointerup', 'pointercancel'])
    pad.addEventListener(n, (e) => {
      ptr.delete(e.pointerId);
      pinch = null;
    });
  pad.addEventListener('contextmenu', (e) => e.preventDefault());
  pad.addEventListener(
    'wheel',
    (e) => {
      e.preventDefault();
      zoom(Math.exp(e.deltaY * 0.0012));
    },
    { passive: false },
  );
  addEventListener('resize', () => P.on && layout());
  addEventListener('blur', () => keys.clear());
  addEventListener('popstate', () => P.on && close()); // 뒤로 가기로 화면이 바뀔 때
  $('shot').addEventListener('click', open);
  $('shoot').addEventListener('click', shoot);
  $('unshot').addEventListener('click', close);
  box.querySelectorAll('button[data-shape]').forEach((b) =>
    b.addEventListener('click', () => {
      P.shape = b.dataset.shape;
      layout();
    }),
  );
  photo = {
    get on() {
      return P.on;
    },
    P,
    open,
    close,
    step,
    shoot,
    /** 사진 화면에서 누른 키. way: 방향키면 u·d·l·r */
    key(e, way) {
      if (e.code === 'Escape' || e.code === 'KeyP') close();
      else if ('udlr'.includes(way ?? '-')) keys.add(way);
      else if (e.code === 'Enter' || e.code === 'Space') !e.repeat && shoot();
      else return;
      e.preventDefault();
    },
    up: (way) => keys.delete(way),
  };
}
