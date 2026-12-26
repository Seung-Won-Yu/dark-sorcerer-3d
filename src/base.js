// 여러 파일이 함께 쓰는 값과 짧은 함수
import * as THREE from 'three';

// 걸음은 Blender 동작에서 잰 값이라 바꾸면 발이 미끄러진다
export const WALK = { v: 1.035, L: 1.38 },
  RUN = { v: 3.49, L: 2.56 };
export const BACK = { v: 0.96 / 1.4, L: 0.96 }; // 뒷걸음: 한 주기(1.4초)에 0.96 m
export const TZ = -20; // 왕좌 칸이 시작하는 자리. 여기서 -z로 10 m가 마지막 칸
export const BAY = 10,
  HALF = 7.1; // 홀 안에서 설 수 있는 너비의 반
export const { clamp, lerp, smoothstep, damp } = THREE.MathUtils,
  wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
export const $ = (id) => document.getElementById(id),
  V3 = (x, y, z) => new THREE.Vector3(x, y, z);
export const lessMotion = matchMedia('(prefers-reduced-motion: reduce)'); // 움직임 줄이기를 켠 사람에게는 화면을 흔들지 않는다
