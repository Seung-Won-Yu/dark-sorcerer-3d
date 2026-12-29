// 여러 파일이 함께 쓰는 값과 짧은 함수
import * as THREE from 'three';

// 걸음은 Blender 동작에서 잰 값이라 바꾸면 발이 미끄러진다
export const WALK = { v: 1.035, L: 1.38 },
  RUN = { v: 3.49, L: 2.56 };
export const BACK = { v: 0.96 / 1.4, L: 0.96 }; // 뒷걸음: 한 주기(1.4초)에 0.96 m
export const TZ = -20; // 왕좌 칸이 시작하는 자리. 여기서 -z로 10 m가 마지막 칸
export const FLY = { v: 2.7, fast: 5.2 };
export const BAY = 10,
  HALF = 7.1; // 홀 안에서 설 수 있는 너비의 반
export const { clamp, lerp, smoothstep, damp } = THREE.MathUtils,
  wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
export const $ = (id) => document.getElementById(id),
  V3 = (x, y, z) => new THREE.Vector3(x, y, z),
  rnd = (a, b) => a + Math.random() * (b - a);
export const lessMotion = matchMedia('(prefers-reduced-motion: reduce)'); // 움직임 줄이기를 켠 사람에게는 화면을 흔들지 않는다
/**
 * 긴 일을 하는 사이에 한 차례 쉬어 화면과 진행 막대가 멈추지 않게 한다. 가려진 창이나 뒤쪽 탭에서는 브라우저가
 * setTimeout을 1초에 한 번으로 늦춰, 그대로 쓰면 여는 데 30초가 넘게 걸린다. 그때는 늦춰지지 않는 길로 쉰다
 */
export const breathe = () =>
  new Promise((ok) => {
    if (!globalThis.document?.hidden) return setTimeout(ok);
    const { port1, port2 } = new MessageChannel();
    port1.onmessage = () => {
      port1.close();
      ok();
    };
    port2.postMessage(0);
  });
