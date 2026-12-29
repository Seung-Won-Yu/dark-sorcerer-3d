// 조립하는 곳: 자료를 받아 성과 인물을 세우고, 화면을 돌리기 시작한다
import * as THREE from 'three';
import { $, TZ } from './base.js';
import * as screen from './screen.js';
import { view, renderer, scene, camera, hero, mirror, blends, draw, resize } from './screen.js';
import { braziers } from './light.js';
import { free } from './ground.js';
import { cam, ptr } from './follow.js';
import { buildHall } from './hall.js';
import { wardrobe, bodyDoubles, buildBody } from './body.js';
import { clothDouble } from './cloth.js';
import { detailTexture, skinU } from './skin.js';
import { foeDoubles, Rubble } from './foe.js';
import { trail, circle, shards, sparks, statues, bolts, coldBolts, zaps, layMist } from './effects.js';
import { painted, rehearse, reflections, settled } from './warm.js';
import { unpackHero, unpackMore, unpackRoom, unpackFoe } from './pack.js';
import { sound, opening, loadSounds } from './audio.js';
import { S, folds, embody } from './hero.js';
import { duel } from './duel.js';
import { setupDuel } from './arena.js';
import { hush } from './room.js';
import { tick } from './walk.js';
import { setupPhoto, photo } from './photo.js';
import { setupViews } from './views.js';
import { expose } from './demo.js';
import { t, either } from './lang.js';
import { guard, lastPlace } from './revive.js';
import { unzip, flow, unpackEnv, texture, textured, sharpen, onProgress, isSmall } from './assets.js';

let views;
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
  layMist(
    skinU.uTx.value,
    braziers.map((b) => b.position),
  );
  scene.add(doubles);
  mirror.add(doubles, hall.flames, rubble.mesh, trail.mesh, circle.mesh, shards.mesh, sparks.mesh, statues.mesh);
  mirror.add(bolts.mesh, coldBolts.mesh, zaps.mesh);
  const warmed = rehearse(renderer, scene, camera, draw, sky, warming);
  warmed.catch(() => {});
  const H = await unpackHero(heroFile);
  const body = buildBody(H, clothes);
  embody(H, body);
  hero.position.set(0, 0, -11);
  const [walls, throne, stone] = await rest;
  hall.fill(walls, throne);
  setupDuel(H, body, stone, rubble);
  for (const f of duel.foes) f.root.visible = false;
  const env = await envFile;
  if (gate && sound.music) opening(); // 화면을 여는 자료가 다 온 뒤에. 남은 준비를 하는 동안 도착한다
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
  setupPhoto(() => views.show.G.phase !== 'stop');
  views = setupViews(body.sk, H.parts);
  view.ready = true;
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
  if (!view.ready || manual) return;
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
const gate = 'gate' in document.body.dataset; // 3D보다 먼저 뜬 첫 화면. index.html이 켠다
/** 첫 화면에서 미리 누르고 기다린 사람은 바로 들여보낸다. 장면과 함께 시작하는 등장 곡과 대사는 조금만 더 기다린다 */
async function letIn() {
  if (!window.early) return;
  if (sound.on) await Promise.race([opening(), new Promise((r) => setTimeout(r, 2500))]);
  views.show.enter();
}
const calm = () => !document.hidden && S.v < 0.05 && !S.att && !ptr.size;
expose({
  /** 준비를 마친 뒤에 새로 만들어진 재질 프로그램의 수. 0이 아니면 그것을 처음 그릴 때 화면이 멈칫한다 */
  unready: () => renderer.info.programs.filter((p) => p.id > made).length,
  /** 저절로 돌아가는 것을 멈춘다. 그 뒤에는 tick과 render를 불러 한 장면씩 넘긴다 */
  manual: (v) => {
    manual = v;
  },
  views: () => views,
  score,
});
load()
  .then((more) => {
    comeBack();
    renderer.setAnimationLoop(frame);
    letIn();
    let folding;
    const fold = () => (folding ??= more().catch(() => (folding = null)));
    fold();
    addEventListener('online', fold);
    loadSounds();
    sharpen(renderer, calm, ['A_color', 'A_normal', 'B_color', 'B_normal', 'C_color', 'C_normal', 'floor_color', 'floor_normal']);
  })
  .catch((e) => {
    for (const k of ['gate', 'hold']) delete document.body.dataset[k]; // 이유를 적은 화면이 보이게
    $('msg').textContent = either('불러오지 못했습니다: ', 'Could not load: ') + e.message;
    $('again').hidden = false;
    console.error(e);
  });
