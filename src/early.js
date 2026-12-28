// 큰 자료를 먼저 부르기. 코드가 모두 도착하고 돌기 시작할 때까지 기다리면 그동안 회선이 논다.
// 이 작은 파일만 먼저 돌면서, 가장 큰 코드(three.js)가 다 도착하는 대로 자료를 부른다. 그 전에 부르면 코드와 회선을 나눠 써서 오히려 늦다
import { files } from './manifest.js';
import { revived } from './revive.js';

/** 가벼운 판을 쓰는가: 휴대폰이거나, 그래픽 메모리가 모자라 화면이 한 번 멈췄던 기기(revive.js) */
export const isSmall =
  (matchMedia('(pointer: coarse)').matches && Math.min(screen.width, screen.height) < 900) || !!revived()?.light;
const url = (name) => `assets/${name}?v=${files[name][1]}`;
const asked = new Map();
/** 이미 불러 둔 것이면 그것을, 아니면 새로 부른다. 불러 둔 것은 한 번만 쓰고, 끊겨서 다시 받을 때는 새로 부른다 */
export function get(name) {
  const r = asked.get(name) ?? fetch(url(name));
  asked.delete(name);
  return r;
}
const wait = new Set(['three.core.js', 'three.module.js']);
new PerformanceObserver((list, me) => {
  for (const { name } of list.getEntries()) wait.delete(name.slice(name.lastIndexOf('/') + 1));
  if (wait.size) return;
  me.disconnect();
  for (const name of [isSmall ? 'hero_s.bin' : 'hero.bin', 'hall.bin', 'throne.bin', 'foe.bin', 'env.bin']) {
    const r = fetch(url(name));
    r.catch(() => {}); // 받는 쪽(assets.js)이 다시 시도하고, 끝내 안 되면 알린다
    asked.set(name, r);
  }
}).observe({ type: 'resource', buffered: true });
