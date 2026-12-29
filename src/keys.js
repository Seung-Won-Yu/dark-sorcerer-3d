// 조작: 자판에서 누른 것을 이동과 동작으로 바꾼다. 화면의 단추와 조이스틱은 hud.js가 같은 input에 적는다
import { view } from './screen.js';
import { mute, quiet } from './audio.js';
import { attack } from './acts.js';
import { photo } from './photo.js';
import { setupHud } from './hud.js';

/** 지금 누르고 있는 방향과 조이스틱 */
export const input = { keys: new Set(), joy: null },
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
const { mark, unfold } = setupHud({ input, attack });
