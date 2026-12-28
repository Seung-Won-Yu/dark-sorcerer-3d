// 캐릭터 파일의 숫자를 푸는 규칙. 적는 쪽(tools/web/split_hero.mjs)도 같은 어림을 쓴다.
// 여기서 쓰는 셈은 어느 브라우저에서나 끝자리까지 같아야 한다(더하기·곱하기·나누기·제곱근만 쓴다)

/** 바이트 자리끼리 모아 둔 정수들을 순서대로 읽는다. F는 받는 중인 파일(assets.js의 flow)이라 모자라면 올 때까지 기다린다 */
export class Reader {
  constructor(F) {
    this.F = F;
    this.at = 0;
  }
  async skip(n) {
    const from = this.at;
    this.at += n;
    await this.F.upTo(this.at);
    return from;
  }
  async head() {
    const o = await this.skip(4),
      n = new DataView(this.F.buf.buffer, this.F.buf.byteOffset + o).getUint32(0, true),
      from = await this.skip(n);
    return JSON.parse(new TextDecoder().decode(this.F.buf.subarray(from, from + n)));
  }
  async next([n, planes], signed = true) {
    const o = await this.skip(n * planes),
      b = this.F.buf,
      out = new Int32Array(n);
    if (planes === 1) for (let i = 0; i < n; i++) out[i] = b[o + i];
    else if (planes === 2) for (let i = 0; i < n; i++) out[i] = b[o + i] | (b[o + n + i] << 8);
    else for (let i = 0; i < n; i++) out[i] = b[o + i] | (b[o + n + i] << 8) | (b[o + 2 * n + i] << 16);
    if (signed) for (let i = 0; i < n; i++) out[i] = (out[i] >>> 1) ^ -(out[i] & 1);
    return out;
  }
}

// 면: 이미 나온 변 하나에서 옆 삼각형으로 건너가며 새로 나온 점을 적는다.
// 0 처음 나온 점, 1 변 뒤쪽 테두리의 다음 점, 2 앞쪽 테두리의 앞 점, 3 번호를 따로 적은 점, 4 옆이 비었다
/** pieces: 조각마다의 번호 개수, n: 점 개수 */
export function unwalk(sym, ref, pieces, n) {
  const all = pieces.reduce((a, b) => a + b, 0),
    out = new Uint32Array(all),
    next = new Int32Array(n).fill(-1),
    prev = new Int32Array(n).fill(-1),
    stack = new Int32Array(all * 2 + 6);
  // 조각 안에서 이미 쓴 변: 점마다 이어 둔 목록
  const head = new Int32Array(n),
    link = new Int32Array(all + 1),
    to = new Int32Array(all + 1);
  let o = 0,
    s = 0,
    r = 0,
    top = 0,
    edges = 0;
  const known = () => (ref[r] ? top - ref[r++] : (r++, top++));
  const put = (x, y, z) => {
    out[o++] = x;
    out[o++] = y;
    out[o++] = z;
    link[++edges] = head[x];
    head[x] = edges;
    to[edges] = y;
    link[++edges] = head[y];
    head[y] = edges;
    to[edges] = z;
    link[++edges] = head[z];
    head[z] = edges;
    to[edges] = x;
  };
  for (const count of pieces) {
    const end = o + count,
      from = o;
    while (o < end) {
      const a = known(),
        b = known(),
        c = known();
      put(a, b, c);
      next[a] = b;
      next[b] = c;
      next[c] = a;
      prev[b] = a;
      prev[c] = b;
      prev[a] = c;
      let h = 0;
      for (const v of [c, a, b, c, a, b]) stack[h++] = v; // 변 (c,a) (b,c) (a,b)
      while (h) {
        const q = stack[--h],
          p = stack[--h];
        let e = head[q];
        while (e && to[e] !== p) e = link[e];
        if (e) continue; // 건너편은 이미 놓았다
        const k = sym[s++];
        if (k === 4) continue;
        let v;
        if (k === 0) {
          v = top++;
          next[p] = v;
          prev[v] = p;
          next[v] = q;
          prev[q] = v;
        } else if (k === 1) {
          v = next[q];
          next[p] = v;
          prev[v] = p;
        } else if (k === 2) {
          v = prev[p];
          next[v] = q;
          prev[q] = v;
        } else {
          v = top - ref[r++];
          next[p] = v;
          prev[q] = v;
        }
        put(q, p, v);
        stack[h++] = p;
        stack[h++] = v;
        stack[h++] = v;
        stack[h++] = q;
      }
    }
    for (let i = from; i < o; i++) head[out[i]] = 0;
    edges = 0;
  }
  return out;
}

/** 점마다 자기보다 먼저 나온 이웃 가운데 번호가 큰 것 넷 */
export function parents(index, n) {
  const P = new Int32Array(n * 4).fill(-1),
    put = (v, p) => {
      if (p >= v) return;
      const o = v * 4;
      for (let k = 0; k < 4; k++) {
        const q = P[o + k];
        if (q === p) return;
        if (q < p) {
          for (let j = 3; j > k; j--) P[o + j] = P[o + j - 1];
          P[o + k] = p;
          return;
        }
      }
    };
  for (let i = 0; i < index.length; i += 3) {
    const a = index[i],
      b = index[i + 1],
      c = index[i + 2];
    put(a, b);
    put(a, c);
    put(b, a);
    put(b, c);
    put(c, a);
    put(c, b);
  }
  for (let v = 1; v < n; v++) if (P[v * 4] < 0) P[v * 4] = v - 1; // 이웃이 없으면 바로 앞 점
  return P;
}
/** 먼저 나온 이웃들의 평균 */
export function mean(a, from, v, P) {
  const o = v * 4,
    p = P[o];
  if (p < 0) return 0;
  let s = a[from + p],
    c = 1;
  for (let k = 1; k < 4 && P[o + k] >= 0; k++, c++) s += a[from + P[o + k]];
  return Math.floor((s + (c >> 1)) / c);
}
/** 이웃 평균과의 차이로 적힌 값 n개를 제자리에서 되돌린다 */
export function restore(a, from, n, P) {
  for (let v = 1; v < n; v++) a[from + v] += mean(a, from, v, P);
}

const fold = (x, y, z, m, out, i, n) => {
  const s = Math.abs(x) + Math.abs(y) + Math.abs(z) || 1;
  x /= s;
  y /= s;
  if (z < 0) {
    const t = (1 - Math.abs(y)) * (x < 0 ? -1 : 1);
    y = (1 - Math.abs(x)) * (y < 0 ? -1 : 1);
    x = t;
  }
  out[i] = Math.round(x * m);
  out[n + i] = Math.round(y * m);
};
/** 빛 방향 어림: 둘레 면들이 보는 쪽 */
export function guessNormals(p, index, n) {
  const s = new Float64Array(n * 3),
    out = new Int32Array(n * 2);
  for (let i = 0; i < index.length; i += 3) {
    const a = index[i],
      b = index[i + 1],
      c = index[i + 2],
      ux = p[b] - p[a],
      uy = p[n + b] - p[n + a],
      uz = p[2 * n + b] - p[2 * n + a],
      vx = p[c] - p[a],
      vy = p[n + c] - p[n + a],
      vz = p[2 * n + c] - p[2 * n + a],
      x = uy * vz - uz * vy,
      y = uz * vx - ux * vz,
      z = ux * vy - uy * vx;
    for (let k = 0; k < 3; k++) {
      const o = index[i + k] * 3;
      s[o] += x;
      s[o + 1] += y;
      s[o + 2] += z;
    }
  }
  for (let i = 0; i < n; i++) fold(s[i * 3], s[i * 3 + 1], s[i * 3 + 2], 127, out, i, n);
  return out;
}
/** 결 방향 어림: 그림의 가로가 뻗는 쪽. nn은 빛 방향(접은 값) */
export function guessTangents(p, uv, nn, index, n) {
  const s = new Float64Array(n * 3),
    out = new Int32Array(n * 2);
  for (let i = 0; i < index.length; i += 3) {
    const a = index[i],
      b = index[i + 1],
      c = index[i + 2],
      u1 = uv[b] - uv[a],
      v1 = uv[n + b] - uv[n + a],
      u2 = uv[c] - uv[a],
      v2 = uv[n + c] - uv[n + a],
      d = u1 * v2 - u2 * v1;
    if (!d) continue;
    const f = d < 0 ? -1 : 1,
      x = f * ((p[b] - p[a]) * v2 - (p[c] - p[a]) * v1),
      y = f * ((p[n + b] - p[n + a]) * v2 - (p[n + c] - p[n + a]) * v1),
      z = f * ((p[2 * n + b] - p[2 * n + a]) * v2 - (p[2 * n + c] - p[2 * n + a]) * v1),
      l = Math.sqrt(x * x + y * y + z * z) || 1;
    for (let k = 0; k < 3; k++) {
      const o = index[i + k] * 3;
      s[o] += x / l;
      s[o + 1] += y / l;
      s[o + 2] += z / l;
    }
  }
  for (let i = 0; i < n; i++) {
    let x = nn[i] / 127,
      y = nn[n + i] / 127;
    const z = 1 - Math.abs(x) - Math.abs(y);
    if (z < 0) {
      const t = (1 - Math.abs(y)) * (x < 0 ? -1 : 1);
      y = (1 - Math.abs(x)) * (y < 0 ? -1 : 1);
      x = t;
    }
    const o = i * 3,
      d = (s[o] * x + s[o + 1] * y + s[o + 2] * z) / (x * x + y * y + z * z);
    fold(s[o] - d * x, s[o + 1] - d * y, s[o + 2] - d * z, 63, out, i, n);
  }
  return out;
}
