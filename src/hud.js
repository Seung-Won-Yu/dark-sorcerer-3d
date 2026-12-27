// 조작 화면의 단추와 조이스틱. 넓은 화면에서는 이동·공격·마법·몸짓으로 나눠 늘어놓고,
// 좁은 화면과 휴대폰에서는 자주 쓰는 다섯 개만 두고 나머지는 '더 보기'에서 펼친다
import { t } from './lang.js';

const $ = (id) => document.getElementById(id);

/** input: 지금 누르고 있는 방향, attack: 동작 하나를 시작하는 함수 */
export function setupHud({ input, attack }) {
  const mark = () => document.querySelectorAll('[data-k]').forEach((b) => b.classList.toggle('on', input.keys.has(b.dataset.k)));

  // ───────── 펼침 목록. 하나를 고르거나 다른 곳을 누르면 닫혀 인물이 가려지지 않는다
  const list = $('acts'),
    more = $('more');
  const unfold = (on) => {
    const at = document.activeElement;
    list.classList.toggle('open', on);
    more.setAttribute('aria-expanded', on);
    more.textContent = t(on ? '닫기' : '더 보기');
    if (list.contains(at) && !at.getClientRects().length) more.focus(); // 키보드로 고른 단추가 목록과 함께 사라졌을 때
  };
  more.addEventListener('click', () => unfold(!list.classList.contains('open')));
  $('c').addEventListener('pointerdown', () => unfold(false));

  document.querySelectorAll('[data-act]').forEach((b) => {
    const act = () => {
      attack(b.dataset.act);
      unfold(false);
    };
    b.addEventListener('pointerdown', (e) => {
      e.preventDefault();
      act();
    });
    b.addEventListener('click', (e) => e.detail === 0 && act()); // 키보드로 고른 단추
  });
  document.querySelectorAll('[data-k]').forEach((b) => {
    b.addEventListener('pointerdown', (e) => {
      e.preventDefault();
      b.setPointerCapture(e.pointerId);
      input.keys.add(b.dataset.k);
      mark();
    });
    // 키보드로 고른 단추도 누르고 있는 동안 움직인다
    b.addEventListener('keydown', (e) => {
      if (e.code !== 'Space' && e.code !== 'Enter') return;
      e.preventDefault();
      byKey = true;
      input.keys.add(b.dataset.k);
      mark();
    });
    let byKey = false;
    const off = () => {
      byKey = false;
      input.keys.delete(b.dataset.k);
      mark();
    };
    for (const n of ['pointerup', 'pointercancel']) b.addEventListener(n, off);
    b.addEventListener('keyup', (e) => (e.code === 'Space' || e.code === 'Enter') && off());
    b.addEventListener('blur', () => byKey && off());
  });

  // ───────── 조이스틱: 테두리 밖까지 밀면 뛴다
  const s = $('stick'),
    k = $('knob');
  let id = null;
  const move = (e) => {
    const r = s.getBoundingClientRect(),
      R = r.width / 2;
    let x = (e.clientX - r.left - R) / R,
      y = (e.clientY - r.top - R) / R;
    const l = Math.hypot(x, y),
      run = l > (input.joy?.run ? 1 : 1.2); // 경계에서 걷기와 뛰기가 번갈아 바뀌지 않게
    if (l > 1) {
      x /= l;
      y /= l;
    }
    input.joy = l > 0.18 ? { x, y, run } : null;
    s.classList.toggle('run', run);
    k.style.transform = `translate(${x * R * 0.6}px, ${y * R * 0.6}px)`;
  };
  const drop = () => {
    id = null;
    input.joy = null;
    s.classList.remove('run');
    k.style.transform = '';
  };
  s.addEventListener('pointerdown', (e) => {
    e.preventDefault();
    id = e.pointerId;
    s.setPointerCapture(id);
    move(e);
  });
  s.addEventListener('pointermove', (e) => {
    if (e.pointerId === id) move(e);
  });
  s.addEventListener('pointerup', drop);
  s.addEventListener('pointercancel', drop);
  return { mark, unfold };
}
