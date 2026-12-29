// 검사와 콘솔에서 쓰는 창구(window.demo). 화면을 멈추고 한 장면씩 넘기거나 속을 들여다볼 때 쓴다
import * as THREE from 'three';
import * as screen from './screen.js';
import { scene, camera, renderer, hero, mirror, draw } from './screen.js';
import { key, moon, fireRim, low, torch, warm } from './light.js';
import { zone } from './ground.js';
import { cam } from './follow.js';
import { sound } from './audio.js';
import { sparks, circle, ravens, shards, storm, statues } from './effects.js';
import { S, motion, clips, bones, cape, seams, contact, tip, put, pose } from './hero.js';
import { attack } from './acts.js';
import { duel } from './duel.js';
import { ring, hush, stage, thunder } from './room.js';
import { tick } from './walk.js';
import { input } from './keys.js';
import { photo } from './photo.js';

/** more: 조립하는 쪽(main.js)만 아는 것 */
export const expose = (more) => (window.demo = Object.assign(tools, more));
const tools = {
  THREE,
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
  scene,
  renderer,
  L: { key, moon, fireRim, low, bloom: screen.bloom, torch },
  storm,
  statues,
  duel: () => duel,
  mirror,
  seams: () => seams,
  thunder,
  hush,
  stage,
  get cape() {
    return cape;
  },
  ratio: screen.pixels,
  setRatio: screen.setPixels,
};
