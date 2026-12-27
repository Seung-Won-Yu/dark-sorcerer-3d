// 파일 받기: 받은 바이트만큼 진행 막대를 채우고, 압축을 풀고, 그림을 화면 밖에서 펼친다
import * as THREE from 'three';
import { files } from './manifest.js';
import { revived } from './revive.js';

const progress = { need: 0, got: 0, tell: null };
export const onProgress = (f) => (progress.tell = f);
/** 가벼운 판을 쓰는가: 휴대폰이거나, 그래픽 메모리가 모자라 화면이 한 번 멈췄던 기기(revive.js) */
export const isSmall =
  (matchMedia('(pointer: coarse)').matches && Math.min(screen.width, screen.height) < 900) || !!revived()?.light;

const url = (name) => `assets/${name}?v=${files[name][1]}`;
/** quiet이면 진행 막대에 넣지 않는다(화면이 뜬 뒤에 받는 것) */
async function open(name, quiet) {
  if (!quiet) progress.need += files[name][0];
  let r;
  for (let k = 0; ; k++) {
    r = await fetch(url(name)).catch((e) => ({ ok: false, status: e.message }));
    if (r.ok) break;
    if (k >= 3) throw new Error(`${name} (${r.status})`);
    await new Promise((f) => setTimeout(f, 300 * 2 ** k)); // 연결이 잠깐 끊긴 것이면 다시 받는다
  }
  if (quiet) return r.body;
  return r.body.pipeThrough(
    new TransformStream({
      transform(chunk, out) {
        progress.got += chunk.byteLength;
        progress.tell?.(Math.min(progress.got / progress.need, 1));
        out.enqueue(chunk);
      },
    }),
  );
}
export const bytes = async (name, quiet) => new Response(await open(name, quiet)).arrayBuffer();
export const unzip = async (name, quiet) =>
  new Response((await open(name, quiet)).pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();

/** 압축이 잘되게 바이트 자리끼리 모아 둔 glb를 원래 순서로 되돌린다. 모으는 쪽은 tools/web/pack_scene.py */
export function unplane(buf) {
  const n = new DataView(buf).getUint32(12, true),
    j = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 20, n))),
    U = new Uint8Array(buf, 28 + n),
    first = {},
    comp = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 },
    size = { 5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4 };
  for (const a of j.accessors) first[a.bufferView] ??= a;
  j.bufferViews.forEach((v, i) => {
    const a = first[i],
      s = v.byteStride || (a && comp[a.type] * size[a.componentType]) || 1,
      o = v.byteOffset || 0,
      m = Math.floor(v.byteLength / s),
      q = U.slice(o, o + m * s);
    if (s > 1) for (let k = 0; k < s; k++) for (let x = 0, p = o + k, r = k * m; x < m; x++, p += s, r++) U[p] = q[r];
  });
  return buf;
}

/** 반사용 배경: 로그로 눌러 적은 밝기를 되돌린다 */
export function unpackEnv(buf) {
  const D = new DataView(buf),
    w = D.getUint32(0, true),
    h = D.getUint32(4, true),
    top = D.getFloat32(8, true),
    n = w * h,
    b = new Uint8Array(buf, 12),
    k = Math.log2(1 + top * 256) / 1023,
    data = new Uint16Array(n * 4),
    half = THREE.DataUtils.toHalfFloat,
    table = Uint16Array.from({ length: 1024 }, (_, i) => half((2 ** (i * k) - 1) / 256));
  for (let c = 0; c < 3; c++)
    for (let y = 0, i = c * n; y < h; y++)
      for (let x = 0, v = 0; x < w; x++, i++) {
        const z = b[i] | (b[3 * n + i] << 8),
          d = (z >>> 1) ^ -(z & 1);
        v = x ? v + d : y ? data[((y - 1) * w + 0) * 4 + c] + d : d;
        data[(y * w + x) * 4 + c] = v;
      }
  for (let i = 0; i < n * 4; i += 4) {
    for (let c = 0; c < 3; c++) data[i + c] = table[data[i + c]];
    data[i + 3] = half(1);
  }
  const t = new THREE.DataTexture(data, w, h, THREE.RGBAFormat, THREE.HalfFloatType);
  t.mapping = THREE.EquirectangularReflectionMapping;
  t.minFilter = t.magFilter = THREE.LinearFilter;
  t.flipY = true;
  t.needsUpdate = true;
  return t;
}

// 사파리 17 아래는 createImageBitmap의 옵션을 제대로 지키지 않는다
const safari =
    /^((?!chrome|android).)*safari/i.test(navigator.userAgent) && Number(navigator.userAgent.match(/Version\/(\d+)/)?.[1] || 99),
  bitmap = typeof createImageBitmap === 'function' && !(safari && safari < 17);
async function image(name, flip, quiet) {
  const blob = new Blob([await bytes(name, quiet)], { type: 'image/avif' });
  if (bitmap)
    return createImageBitmap(blob, {
      ...(flip ? { imageOrientation: 'flipY' } : {}),
      premultiplyAlpha: 'none',
      colorSpaceConversion: 'none',
    });
  const u = URL.createObjectURL(blob),
    img = await new THREE.ImageLoader().loadAsync(u);
  URL.revokeObjectURL(u);
  return img;
}
const loaded = [];
export async function texture(name, { srgb = false, flip = false, repeat = false } = {}) {
  const small = isSmall && files[`tex/s/${name}.avif`] ? 's/' : '',
    t = new THREE.Texture(await image(`tex/${small}${name}.avif`, flip));
  t.flipY = bitmap ? false : flip;
  t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  t.anisotropy = isSmall ? 4 : 8;
  if (repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.needsUpdate = true;
  if (files[`tex/hi/${name}.avif`]) loaded.push({ name, t, flip });
  return t;
}
/** 화면이 뜬 뒤 원래 크기 그림을 하나씩 받아 갈아 끼운다. calm()이 참이면 빨리, 아니면 드문드문 */
export async function sharpen(renderer, calm, first = []) {
  const rank = (n) => (first.includes(n) ? first.indexOf(n) : 99);
  loaded.sort((a, b) => rank(a.name) - rank(b.name));
  if (!bitmap) return; // 조각으로 나눌 수 없는 브라우저는 처음 그림을 그대로 쓴다
  for (const { name, t, flip } of loaded) {
    const img = await image(`tex/hi/${name}.avif`, flip, true).catch(() => null);
    if (!img) return;
    await swap(renderer, t, img, calm);
    img.close();
  }
}
const frame = () => new Promise((r) => requestAnimationFrame(r)),
  TILE = 512;
/**
 * 4096 그림을 한 번에 넘기면 화면이 0.1~0.2초 멈춘다. 빈 자리를 먼저 잡고 한 장에 한 조각씩 채운 뒤,
 * 다 차면 그래픽카드 쪽 그림만 바꿔 끼운다. 재질은 같은 Texture를 계속 가리킨다. (lib/의 three.js r188 내부 값을 쓴다)
 */
async function swap(renderer, t, img, calm) {
  const { width: w, height: h } = img,
    n = new THREE.Texture({ width: w, height: h }),
    tile = new THREE.Texture(),
    at = new THREE.Vector2();
  for (const k of ['colorSpace', 'anisotropy', 'wrapS', 'wrapT', 'flipY']) n[k] = t[k];
  n.source.dataReady = false; // 자리만 잡고 넘기지는 않는다
  n.needsUpdate = true;
  renderer.initTexture(n);
  n.generateMipmaps = false;
  for (let y = 0; y < h; y += TILE)
    for (let x = 0; x < w; x += TILE) {
      const last = y + TILE >= h && x + TILE >= w;
      tile.image = await createImageBitmap(img, x, y, Math.min(TILE, w - x), Math.min(TILE, h - y), {
        premultiplyAlpha: 'none',
        colorSpaceConversion: 'none',
      });
      await frame();
      if (!calm()) for (let k = 0; k < 3; k++) await frame();
      n.generateMipmaps = last; // 작은 크기들은 마지막 조각 뒤에 한 번만 만든다
      renderer.copyTextureToTexture(tile, n, null, at.set(x, y));
      tile.image.close();
    }
  const now = renderer.properties.get(t),
    old = now.__webglTexture;
  now.__webglTexture = renderer.properties.get(n).__webglTexture;
  renderer.getContext().deleteTexture(old);
  t.image.close?.();
}
