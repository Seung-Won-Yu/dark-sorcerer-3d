"""이어 붙는 질감 지도 네 장을 계산한다(긁힌 강철·거친 모직·때·돌). blender -b -P texgen.py -- 폴더 [이름…]"""
import numpy as np, sys, os, time
N = 2048
def fft(seed, beta, lo=1., hi=1e9, ax=1., ay=1.):
    """주파수로 만든 이어지는 잡음. beta 클수록 부드럽다. ax·ay는 늘임"""
    r = np.random.default_rng(seed); f = np.fft.fftfreq(N)*N; k = np.hypot(f[None]*ax, f[:, None]*ay); a = np.where((k >= lo) & (k <= hi), 1/np.maximum(k, 1.)**beta, 0); x = np.fft.ifft2(np.fft.fft2(r.standard_normal((N, N)))*a).real; return ((x-x.mean())/x.std()).astype(np.float32)
def un(x, a=-2.2, b=2.2): return np.clip((x-a)/(b-a), 0, 1)
def ss(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def blur(x, s): f = np.fft.fftfreq(N); g = np.exp(-2*(np.pi*s)**2*(f[None]**2+f[:, None]**2)); return np.fft.ifft2(np.fft.fft2(x)*g).real.astype(np.float32)
def lines(seed, n, L, w, ang=None, bend=.0, jit=.4):
    """긁힌 자국: 시작점·방향·길이가 제각각인 가는 선. 끝으로 갈수록 옅다"""
    r = np.random.default_rng(seed); I = np.zeros(N*N, np.float32); ln = L*np.exp(r.normal(0, .6, n)); a = r.uniform(0, np.pi, n) if ang is None else ang+r.normal(0, jit, n); x0, y0 = r.uniform(0, N, (2, n)); am = r.uniform(.15, 1., n)**1.6; cu = r.normal(0, bend, n)
    m = np.maximum((ln*1.6).astype(int), 4); id_ = np.repeat(np.arange(n), m); t = np.concatenate([np.linspace(0, 1, k) for k in m]); A = a[id_]+cu[id_]*(t-.5); x = x0[id_]+np.cos(A)*ln[id_]*(t-.5); y = y0[id_]+np.sin(A)*ln[id_]*(t-.5); v = am[id_]*np.sin(np.pi*t)**.5*.62*w
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = x-xi, y-yi
    for dx, dy, q in ((0, 0, (1-fx)*(1-fy)), (1, 0, fx*(1-fy)), (0, 1, (1-fx)*fy), (1, 1, fx*fy)): I += np.bincount(((yi+dy) % N)*N+(xi+dx) % N, v*q, N*N).astype(np.float32)
    return np.clip(I.reshape(N, N), 0, 1)
def steel():
    """R 긁힘, G 얼룩진 광택, B 패임과 녹점. 한 장이 25cm"""
    big = fft(1, 1.4, 2, 40); zone = ss(-.6, 1.1, big); fine = np.maximum(lines(2, 5200, 130, .55), .75*lines(3, 4200, 90, .5, .35, .3, .16)); mid = lines(4, 420, 260, 1., None, .5); mid = np.maximum(mid, .8*blur(mid, 1.)*2); deep = np.clip(blur(lines(5, 46, 330, 1., None, .3), 1.5)*4.2, 0, 1)
    R = np.clip(fine*(.25+.75*zone)*.62+mid*.60*(.3+.7*zone)+deep, 0, 1); sm = fft(6, 1.15, 3, 700); wipe = fft(7, 1.3, 4, 500, 1., .16); G = un(.62*sm+.55*wipe+.35*big, -2., 2.)
    p = fft(8, .55, 60, 700); cl = fft(9, 1.2, 3, 60); B = ss(1.15, 2.1, p+.95*cl)*ss(.0, 1.2, cl)+.55*ss(2.35, 3.0, p); return R, G, np.clip(B, 0, 1)
def wool():
    """R 능직 짜임의 높이, G 실마다 다른 톤, B 닳아 뭉친 자리. 한 장이 14cm, 실 간격 약 1.1mm"""
    k = 128; y, x = np.mgrid[0:N, 0:N].astype(np.float32); wx, wy = fft(11, 1.5, 3, 90)*2.6, fft(12, 1.5, 3, 90)*2.6; u, v = (x+wx)/N*k, (y+wy)/N*k; iu, iv = np.floor(u).astype(int) % k, np.floor(v).astype(int) % k; fu, fv = u-np.floor(u), v-np.floor(v)
    r = np.random.default_rng(13); wU, wV = r.normal(0, 1, k), r.normal(0, 1, k); up = ((iu+iv) % 4) < 2; wu = .5+.07*wU[iu]; wv = .5+.07*wV[iv]; pu = np.sqrt(np.clip(1-((fu-.5)/wu)**2, 0, 1)); pv = np.sqrt(np.clip(1-((fv-.5)/wv)**2, 0, 1))
    s = ((u-v)/4*np.pi); hu = pu*(.62+.38*np.cos(((v+iu) % 4-1.)*np.pi/2)); hv = pv*(.62+.38*np.cos(((u+iv) % 4+1.)*np.pi/2)); H = np.where(up, np.maximum(hu, .75*hv), np.maximum(hv, .75*hu)); tw = .10*np.sin((np.where(up, fv+.5*fu, fu+.5*fv))*2*np.pi*3.)
    fz = np.maximum(lines(14, 15000, 36, .7, None, 1.6), .8*lines(15, 9000, 60, .5, None, 2.2)); felt = ss(-.1, 1.5, fft(16, 1.2, 3, 120)); nz = fft(17, .5, 80, 900); R = np.clip((H+tw)*(1-.55*felt)*.80+.28*fz+.05*nz+.16*felt, 0, 1); tone = np.where(up, wU[iu], wV[iv]); G = un(.75*tone+.55*nz+.55*fft(18, 1.2, 4, 200)-.5*(H < .35)); return R, G, felt*.8+.2*un(fz, 0, .8)
def grime():
    """R 구름 같은 때, G 흘러내린 자국, B 튄 점. 한 장이 60cm"""
    a = fft(21, 1.25, 2, 900); b = fft(22, .9, 20, 900); R = ss(.05, 1.25, a+.28*b); st = fft(23, 1.05, 6, 900, 1., .055); g = fft(24, 1.3, 2, 40); G = ss(.35, 2.0, st+.7*g); r = np.random.default_rng(25); n = 2600; I = np.zeros((N, N), np.float32); y, x = np.mgrid[-22:23, -22:23]
    for cx, cy, s, q in zip(r.integers(0, N, n), r.integers(0, N, n), np.minimum(r.exponential(2.4, n)+1., 13), r.uniform(.4, 1, n)): d = np.hypot(x*(1+.3*r.normal()), y)-s; I[np.ix_((cy+y[:, 0]) % N, (cx+x[0]) % N)] = np.maximum(I[np.ix_((cy+y[:, 0]) % N, (cx+x[0]) % N)], q*(1-ss(-1.4, 1.4, d)))
    return R, G, np.clip(I*(.55+.45*un(b)), 0, 1)
def stone():
    """R 돌 표면 높이, G 톤, B 금 간 자리. 한 장이 2m"""
    a = fft(31, 1.15, 3, 1000); b = fft(32, .75, 60, 1000); rid = 1-np.abs(fft(33, 1.35, 3, 300)); cr = ss(.965, .995, 1-np.abs(fft(34, 1.75, 2, 260))*1.) * ss(.2, 1.2, fft(35, 1.4, 2, 30)); pit = ss(1.6, 2.6, fft(36, .7, 40, 500)); R = un(.8*a+.35*b+.35*rid-1.5*pit-1.2*cr, -3., 3.); G = un(fft(37, 1.3, 2, 800)*.8+.35*b); return R, G, cr
def save(d, n, ch):
    import bpy; im = bpy.data.images.new(n, N, N, alpha=False); a = np.ones((N, N, 4), np.float32); a[..., :3] = np.stack(ch, -1); im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(a.ravel()); im.filepath_raw = os.path.join(d, n+".png"); im.file_format = "PNG"; im.save(); print("INS", n, [round(float(c.mean()), 3) for c in ch], round(os.path.getsize(im.filepath_raw)/1e6, 1), "MB")
if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--")+1:]; t = time.time()
    for n in a[1:] or ("steel", "wool", "grime", "stone"): save(a[0], n, globals()[n]()); print("INS 초", round(time.time()-t, 1))
