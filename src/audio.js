// 소리를 받아 두고, 켜고 끄는 일. 내는 방법은 sound.js가, 음악을 섞는 방법은 music.js가 안다
import { $ } from './base.js';
import { Sound } from './sound.js';
import { TRACKS } from './music.js';
import { bytes } from './assets.js';
import { t } from './lang.js';

export const sound = new Sound(); // 자료를 받기 전에 눌러도 그때부터 소리를 낼 수 있게 먼저 만든다
const wake = () => sound.wake();
if (window.early) wake(); // 이 코드를 받기 전에 이미 들어가기를 눌렀다
for (const e of ['pointerdown', 'pointerup', 'touchend', 'click', 'keydown']) addEventListener(e, wake);
export const mute = () => {
  if (!sound.ctx) return;
  const on = sound.toggle();
  $('snd').lastChild.textContent = t(on ? '켬' : '끔');
  $('snd').setAttribute('aria-pressed', on);
  $('mus').disabled = !on;
};
/** 음악만 켜고 끈다. 데이터 절약을 켠 기기에서는 처음 켤 때 받는다 */
export const quiet = () => {
  if (!sound.on || !sound.music) return;
  const on = sound.music.toggle();
  if (on) loadMusic();
  $('mus').lastChild.textContent = t(on ? '켬' : '끔');
  $('mus').setAttribute('aria-pressed', on);
};
$('snd').addEventListener('click', mute);
$('mus').addEventListener('click', quiet);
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
const thrifty = navigator.connection?.saveData; // 데이터 절약을 켠 기기에서는 음악을 켤 때 받는다
/** 등장 장면과 함께 시작해야 하는 것: 등장 곡과 대사 */
export const opening = () => !thrifty && Promise.all([track('entrance'), effect('등장말')]);
/** 화면이 뜬 뒤에 나머지를 모두 받는다 */
export function loadSounds() {
  if (thrifty) quiet();
  else loadMusic();
  loadEffects();
  addEventListener('online', () => {
    loadEffects();
    if (sound.music?.asked) loadMusic();
  });
}
