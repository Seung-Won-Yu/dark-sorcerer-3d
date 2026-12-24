"""문양 그림: 덩굴 띠, 팔각별 원형 문장, 세로 문장판, 망토 다마스크, 가면 각인, 금속 결. 모두 직접 그린 고유 문양이다.
채널: R 높이, G 금상감 자리, B 어두운 바탕(식각). 조립할 때마다 새로 그려 blend 안에 넣는다."""
import numpy as np, math, os
HERE = os.path.dirname(os.path.abspath(__file__)); TAU = 2*math.pi
class Canvas:
    def __init__(s, w, h, wx=False, wy=False): s.w, s.h, s.wx, s.wy = w, h, wx, wy; s.H = np.zeros((h, w), np.float32)
    def dome(s, x, y, r, k=1.):
        n = int(r+2); ix = np.arange(int(x)-n, int(x)+n+1); iy = np.arange(int(y)-n, int(y)+n+1); d = ((ix-x)**2)[None]+((iy-y)**2)[:, None]; z = k*np.sqrt(np.clip(1-d/(r*r), 0, 1)).astype(np.float32)
        kx = np.ones(len(ix), bool) if s.wx else (ix >= 0) & (ix < s.w); ky = np.ones(len(iy), bool) if s.wy else (iy >= 0) & (iy < s.h)
        if not kx.any() or not ky.any(): return
        g = np.ix_(iy[ky] % s.h, ix[kx] % s.w); s.H[g] = np.maximum(s.H[g], z[np.ix_(ky, kx)])
    def stroke(s, P, r, k=1.):
        """굵기가 변하는 둥근 줄기"""
        P = np.asarray(P, float); r = np.broadcast_to(np.asarray(r, float), (len(P),)); L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; q = [0.]
        while q[-1] < L[-1]: q.append(q[-1]+max(.8, .22*float(np.interp(q[-1], L, r))))
        q = np.minimum(q, L[-1])
        for x, y, w in zip(np.interp(q, L, P[:, 0]), np.interp(q, L, P[:, 1]), np.interp(q, L, r)):
            if w > .7: s.dome(x, y, w, k*(w/max(r.max(), 1e-6))**.5)
def spiral(c, r0, r1, a0, turns, n=90, sy=1.): t = np.linspace(0, 1, n); a = a0+TAU*turns*t; r = r1+(r0-r1)*(1-t)**1.15; return np.stack([c[0]+r*np.cos(a), c[1]+sy*r*np.sin(a)], 1)
def leaf(p, a, L, bend, n=26): t = np.linspace(0, 1, n); an = a+bend*t; d = np.stack([np.cos(an), np.sin(an)], 1)*L/n; return np.asarray(p, float)+np.vstack([[0, 0], np.cumsum(d, 0)[:-1]])
def lw(w, n=26): t = np.linspace(0, 1, n); return w*np.sin(math.pi*np.clip(t, 0, 1)**.62)**.8+.02*w
def gauss(a, s): fy = np.fft.fftfreq(a.shape[0])[:, None]; fx = np.fft.rfftfreq(a.shape[1])[None]; return np.fft.irfft2(np.fft.rfft2(a)*np.exp(-2*(math.pi*s)**2*(fx*fx+fy*fy)), a.shape).astype(np.float32)
def tapered(n, a, b, p=1.): return b+(a-b)*(1-np.linspace(0, 1, n))**p
def volute(c, put, ctr, r0, a0, turns, w, sg=1, leaves=(.10, .26, .42), k=1., berry=True, sy=1.):
    """소용돌이 줄기 + 바깥 잎 + 가운데 열매"""
    P = spiral((0, 0), r0, r0*.16, a0, sg*turns, sy=sy); Q = put(np.asarray(ctr)+P); c.stroke(Q, tapered(90, w, w*.45), k)
    for q in leaves:
        i = int(q*89); d = P[min(i+1, 89)]-P[i]; a = math.atan2(d[1], d[0]); L = r0*(.80-.62*q); c.stroke(put(leaf(np.asarray(ctr)+P[i], a-sg*1.05, L, sg*.95)), lw(w*1.15), k*.92); c.stroke(put(leaf(np.asarray(ctr)+P[i], a+sg*.75, L*.55, sg*1.1)), lw(w*.7), k*.8)
    if berry: b = put(np.asarray(ctr)[None])[0]; c.dome(*b, w*1.75, k)
def finish(H, stip=0, seed=1, ao=5., only=1.):
    R = np.clip(H, 0, 1); G = np.clip(H*3.2, 0, 1); B = np.clip(gauss(G, ao)*1.7-G*1.4, 0, 1)
    if stip:
        rg = np.random.default_rng(seed); c = Canvas(H.shape[1], H.shape[0], True, True); n = H.shape[0]//stip, H.shape[1]//stip
        for i in range(n[0]):
            for j in range(n[1]): c.dome((j+.5+rg.uniform(-.38, .38))*stip, (i+.5+rg.uniform(-.38, .38))*stip, stip*rg.uniform(.26, .42))
        B = np.maximum(B, (1-G)*(.52+.48*c.H)*only); R = R-(1-G)*c.H*.10*only
    return np.stack([R, G, np.clip(B, 0, 1)], -1).astype(np.float32)
def band():
    """가장자리 덩굴 띠: 가로로 이어진다(가로 = 높이의 2배)"""
    h = 384; c = Canvas(2*h, h, True, False); ys = lambda y: .125+.75*y
    for m in (0, 1):
        put = lambda P, m=m: np.stack([((P[:, 0] if not m else P[:, 0]+1))*h, ys(P[:, 1] if not m else 1-P[:, 1])*h], 1); x = np.linspace(0, 1, 90); c.stroke(put(np.stack([x, .5+.30*np.sin(math.pi*x)], 1)), h*(.021+.010*np.sin(math.pi*x)))
        volute(c, put, (.53, .40), .335, math.pi, 1.55, h*.026, 1, (.06, .20, .34, .50)); c.stroke(put(np.array([[.195, .40], [.185, .52], [.215, .66]])), h*.024)
        for p, a, L, b in (((.80, .66), .15, .26, 1.5), ((.88, .60), -.55, .20, 1.2), ((.12, .62), 2.6, .20, -1.5), ((.52, .80), .5, .18, -1.6), ((.50, .80), 2.6, .16, 1.6)): c.stroke(put(leaf(p, a, L, b)), lw(h*.026), .85)
    for y in (.030, .970): c.stroke(np.array([[0, y*h], [2*h, y*h]]), h*.026, .9)
    for i in range(48):
        for y in (.083, .917): c.dome((i+.5)*2*h/48, y*h, h*.013, .55)
    return finish(c.H, 9)
def star(c, cx, cy, R, r2, b1, b2, k=1.):
    """능선이 선 팔각별"""
    y, x = np.mgrid[0:c.h, 0:c.w].astype(np.float32); x = x-cx; y = y-cy; r = np.hypot(x, y); an = np.arctan2(y, x); f = lambda q, tip, b: np.where(r*np.cos(q) < tip, np.clip(b*(1-r*np.cos(q)/tip)-r*np.sin(q), 0, None), 0)
    a4 = np.abs(np.angle(np.exp(4j*an)))/4; a8 = np.abs(np.angle(np.exp(4j*(an+math.pi/4))))/4; z = np.maximum(f(a4, R, b1)/b1, f(a8, r2, b2)/b2*.85); c.H = np.maximum(c.H, k*np.clip(z*1.25, 0, 1)**.7); c.H = np.maximum(c.H, k*np.sqrt(np.clip(1-(r/(b1*.80))**2, 0, 1)))
def ring(c, cx, cy, R, w, k=1.): a = np.linspace(0, TAU, 400); c.stroke(np.stack([cx+R*np.cos(a), cy+R*np.sin(a)], 1), w, k)
def medal(n=1024):
    """팔각별 원형 문장: 별 → 구슬 고리 → 덩굴 고리 → 햇살"""
    c = Canvas(n, n); h = n/2; star(c, h, h, .44*h, .31*h, .098*h, .080*h)
    ring(c, h, h, .475*h, .011*h); ring(c, h, h, .565*h, .011*h)
    for i in range(48): a = i*TAU/48; c.dome(h+.52*h*math.cos(a), h+.52*h*math.sin(a), .021*h, .8)
    for i in range(8):
        for m in (1, -1):
            def put(P, i=i, m=m): a = i*TAU/8; x, y = P[:, 0], m*P[:, 1]; return np.stack([h+h*(x*math.cos(a)-y*math.sin(a)), h+h*(x*math.sin(a)+y*math.cos(a))], 1)
            volute(c, put, (.715, .158), .100, math.pi*1.05, 1.35, .0125*h, -1, (.05, .22, .40)); c.stroke(put(np.array([[.580, .045], [.600, .085], [.614, .145]])), .013*h); c.stroke(put(leaf((.80, .20), .35, .13, .9)), lw(.015*h), .85); c.stroke(put(leaf((.63, .035), .1, .20, .22)), lw(.013*h), .85)
        a = i*TAU/8; L = .985 if i % 2 == 0 else .90; t = np.linspace(.59, L, 40); c.stroke(np.stack([h+h*t*math.cos(a), h+h*t*math.sin(a)], 1), lw(.030*h, 40))
        a += TAU/16; t = np.linspace(.59, .86, 30); c.stroke(np.stack([h+h*t*math.cos(a), h+h*t*math.sin(a)], 1), lw(.017*h, 30), .9)
    return c.H
def panel(w=512, h=1024):
    """세로 문장판: 가운데 별에서 위아래로 뻗는 촛대형 덩굴"""
    c = Canvas(w, h); u = w/2; cx, cy = w/2, h/2; star(c, cx, cy, .56*u, .36*u, .105*u, .085*u)
    for mx in (1, -1):
        for my in (1, -1):
            put = lambda P: np.stack([cx+mx*P[:, 0]*u, cy+my*P[:, 1]*u], 1)
            volute(c, put, (.52, .78), .30, math.pi*1.02, 1.5, .036*u, -1, (.05, .20, .36, .52)); c.stroke(put(np.array([[.0, .62], [.10, .66], [.19, .72], [.22, .80]])), .034*u)
            volute(c, put, (.36, 1.30), .22, math.pi*1.02, 1.4, .030*u, -1, (.05, .22, .42)); c.stroke(put(np.array([[.0, 1.12], [.07, 1.17], [.13, 1.23], [.14, 1.31]])), .029*u); c.stroke(put(leaf((.70, 1.02), 1.0, .42, .7)), lw(.036*u), .85); c.stroke(put(leaf((.60, .40), -.4, .36, 1.3)), lw(.036*u), .85); c.stroke(put(leaf((.04, 1.52), .9, .30, .9)), lw(.040*u), .9)
    for my in (1, -1):
        t = np.linspace(0, 1, 60); c.stroke(np.stack([np.full(60, cx), cy+my*u*(.55+1.05*t)], 1), .024*u*(1.1-.4*t)); t = np.linspace(1.50, 1.93, 40); c.stroke(np.stack([np.full(40, cx), cy+my*u*t], 1), lw(.062*u, 40))
        for y in (.62, 1.10): c.dome(cx, cy+my*y*u, .062*u)
    return c.H
def atlas():
    a = np.zeros((1024, 1536), np.float32); m = medal(1024); p = panel(); a[:, :1024] = m; a[:, 1024:] = p; a[:4] = a[-4:] = 0; a[:, :4] = a[:, 1020:1028] = a[:, -4:] = 0; y, x = np.mgrid[0:1024, 0:1536]; return finish(a, 11, 2, only=(np.hypot(x-512, y-512) < 243).astype(np.float32))      # 점각 바탕은 별 둘레 원 안에만
def damask(n=768):
    """망토 바탕의 은은한 다마스크: 엇갈려 놓은 종려 잎 문장과 작은 별"""
    c = Canvas(n, n, True, True); t = np.linspace(0, 1, 200)
    for sx, sy in ((0, .5), (.5, 0)):                                     # 잎 문장 사이마다 작은 팔각별
        q = Canvas(n//4, n//4); star(q, n/8, n/8, .080*n, .052*n, .0185*n, .0155*n); x0, y0 = int(sx*n-n/8), int(sy*n-n/8); g = np.ix_(np.arange(y0, y0+n//4) % n, np.arange(x0, x0+n//4) % n); c.H[g] = np.maximum(c.H[g], q.H)
    for ox, oy in ((.5, .5), (0, 0)):
        for m in (1, -1):
            put = lambda P: np.stack([(ox+m*P[:, 0])*n, (oy+P[:, 1])*n], 1); volute(c, put, (.082, .005), .062, math.pi*1.0, 1.35, 0.0150*n, -1, (.05, .22, .40)); volute(c, put, (.055, .125), .042, math.pi*1.0, 1.3, .0120*n, -1, (.05, .30)); c.stroke(put(np.array([[0, -.10], [.012, -.05], [.020, .0]])), .0135*n); c.stroke(put(np.array([[0, .05], [.008, .09], [.013, .125]])), .0115*n)
            for a, L, y in ((-.9, .12, -.08), (-.35, .10, -.05), (.5, .10, .16), (1.05, .09, .17)): c.stroke(put(leaf((.004, y), a, L, .5)), lw(.021*n), .9)
        c.stroke(np.array([[ox*n, (oy-.17)*n], [ox*n, (oy+.17)*n]]), .0130*n); c.stroke(np.array([[ox*n, (oy+.16+.10*q)*n] for q in np.linspace(0, 1, 26)]), lw(.027*n)); c.stroke(np.array([[ox*n, (oy-.14-.10*q)*n] for q in np.linspace(0, 1, 26)]), lw(.027*n))
    g = np.clip(c.H*3., 0, 1); return np.stack([c.H, g, g], -1).astype(np.float32)
def grain(n=1024):
    """이어지는 금속 결: R 큰 얼룩, G 잔 얼룩, B 솔질 줄"""
    rg = np.random.default_rng(5); fy = np.fft.fftfreq(n)[:, None]*n; fx = np.fft.rfftfreq(n)[None]*n
    def f(p, lo, hi, ax=1., ay=1.): r = np.hypot(fx*ax, fy*ay); k = np.where((r > lo) & (r < hi), np.maximum(r, 1)**-p, 0); a = np.fft.irfft2(np.fft.rfft2(rg.standard_normal((n, n)))*k, (n, n)); return np.clip(.5+a/a.std()*.17, 0, 1)
    return np.stack([f(1.5, 1, 60), f(1.1, 10, 300), f(.35, 20, 2000, 26., 1.)], -1).astype(np.float32)
SZ = .22                                                                     # 가면 각인 그림이 덮는 폭·높이(m)
def face(n, uv):
    """가면 각인. uv(부호 있는 각도 좌우 X, 높이 z) → 판 위 좌표(m)"""
    c = Canvas(n, n); k = n/SZ; g = Canvas(n, n)
    def put(P, m): P = np.asarray(P, float); q = uv(m*P[:, 0], P[:, 1]); return np.stack([(q[:, 0]/SZ+.5)*n, q[:, 1]/SZ*n], 1)
    mm = .001*k
    for m in (1, -1):
        p_ = lambda P: put(P, m)
        t = np.linspace(0, 1, 60); xa = .0065+.0505*t; za = 1.6245-.0165*t**1.5; g.stroke(p_(np.stack([xa, za], 1)), mm*(.62-.30*t))                    # 이마: 가운데에서 관자놀이로 뻗는 월계수 가지
        for i, q in enumerate(np.linspace(.06, .90, 8)):
            x0, z0 = .0065+.0505*q, 1.6245-.0165*q**1.5; an = math.atan2(-.0165*1.5*q**.5, .0505); L = .0092-.0030*q
            for up_ in (1, -1): b = (x0+.0016*up_*.6, z0); g.stroke(p_(leaf(b, an+up_*.80, L, -up_*.55)), lw(1.28*mm*(1-.32*q)))
            if i % 2: d = p_(np.array([[x0+.0030, z0+.0001]]))[0]; g.dome(*d, .75*mm)
        g.stroke(p_(leaf((.057, 1.608), -.42, .0065, .0)), lw(1.05*mm))
        z = np.linspace(1.482, 1.546, 80); xl = lambda z: .0560-.40*np.clip(1.552-z, 0, .09)+2.1*np.clip(1.552-z, 0, .09)**2; mid = xl(z)+.0085                             # 볼 바깥 세로 덩굴
        g.stroke(p_(np.stack([mid+.0022*np.sin((z-1.482)/.016*math.pi), z], 1)), .52*mm)
        for i in range(4): zc = 1.490+.016*i; s_ = 1 if i % 2 else -1; volute(g, p_, (float(xl(zc))+.0085-s_*.0008, zc), .0043, math.pi*(1.5 if s_ > 0 else 1.5), 1.35, .50*mm, s_, (.08, .3), berry=True)
        for q in (.0036, .0136): c.stroke(p_(np.stack([xl(z)+q, z], 1)), .34*mm)
    s = Canvas(n, n); q = uv(np.array([0.]), np.array([1.4845]))[0]; star(s, (q[0]/SZ+.5)*n, q[1]/SZ*n, 6.8*mm, 4.4*mm, 1.55*mm, 1.25*mm); g.H = np.maximum(g.H, s.H)
    H = np.maximum(c.H, g.H); G = np.clip(g.H*3, 0, 1); K = np.clip(H*3, 0, 1); B = np.clip(gauss(K, 4.5)*1.8-K*1.3, 0, 1); return np.stack([.5+.5*g.H-.5*c.H*(1-G), G, np.maximum(B, np.clip(c.H*3, 0, 1)*.9)*(1-.6*G)], -1).astype(np.float32)      # 높이 .5가 원래 면, 파인 선은 그 아래
def get(name, fn, *a): return np.round(np.clip(fn(*a), 0, 1)*4095).astype(np.float32)/4095      # 12비트면 충분하고 파일이 작아진다
def image(name, arr):
    """blend 안에 함께 저장되는 그림으로 만든다"""
    import bpy
    if name in bpy.data.images: return bpy.data.images[name]
    h, w = arr.shape[:2]; im = bpy.data.images.new(name, w, h, float_buffer=True, alpha=False); im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(np.concatenate([arr, np.ones((h, w, 1), np.float32)], -1).ravel()); im.update(); im.pack(); return im
def images(): return dict(band=image("문양_띠", get("band", band)), atlas=image("문양_문장", get("atlas", atlas)), damask=image("문양_다마스크", get("damask", damask)), grain=image("결_금속", get("grain", grain)))
