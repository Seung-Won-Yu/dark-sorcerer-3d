// 화면에 뜨는 효과를 하나씩 만들어 둔다. 어디서든 불러 쓰고, 매 프레임 움직이는 일은 finish.js가 한다
import { V3, lessMotion } from './base.js';
import { scene, camera, hero } from './screen.js';
import { rig, moon } from './light.js';
import { Sparks, Bolts, Breath, Dust, Mist, Trail } from './fx.js';
import { Circle, Shards } from './magic.js';
import { Storm } from './storm.js';
import { Statues } from './statue.js';
import { Ravens } from './life.js';

/** 번개는 화면에 보이는 창 너머에 치고, 창으로 드는 빛과 그림자는 달빛과 같은 쪽에서 온다 */
export const storm = new Storm({
    camera,
    hero,
    light: (v) =>
      v
        .set(moon.position.x, moon.position.y - 1, moon.position.z)
        .applyAxisAngle(rig.up, rig.rotation.y)
        .normalize(),
    soft: () => lessMotion.matches,
  }),
  statues = new Statues(scene);
export const sparks = new Sparks(scene),
  bolts = new Bolts(scene),
  coldBolts = new Bolts(scene, 7, 9),
  zaps = new Bolts(scene, 7, 9),
  zapAt = V3(),
  breath = new Breath(scene),
  dust = new Dust(scene),
  circle = new Circle(scene),
  shards = new Shards(scene),
  ravens = new Ravens(scene),
  trail = new Trail(scene);
/** 바닥에 깔린 안개. 무늬 그림이 있어야 해서 여는 중에 만든다 */
export let mist;
export const layMist = (tex, lamps) => (mist = new Mist(scene, tex, lamps));
