"""효과음을 직접 합성한다. -- 발디딤.json 출력.wav  (블렌더 파이썬으로 실행)"""
import sys, json, wave, math, numpy as np
A = sys.argv[sys.argv.index("--")+1:]; SR = 48000; FPS = 30.; J = json.load(open(A[0])); N = J["frames"]; L = int(N/FPS*SR); rng = np.random.default_rng(7); dry, wet = np.zeros((L+SR*5, 2)), np.zeros((L+SR*5, 2)); at = lambda f: (f-1)/FPS
def band(x, lo, hi):
    """주파수 대역만 남긴다(부드러운 가장자리)"""
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1/SR)+1e-9; return np.fft.irfft(X/(1+(lo/f)**4)**.5/(1+(f/hi)**4)**.5, len(x))
nz = lambda s: rng.normal(0, 1, int(s*SR)); T = lambda s: np.arange(int(s*SR))/SR
def norm(x): return x/max(np.abs(x).max(), 1e-9)
def add(x, t, g, pan=0., rv=.35):
    i = max(int(t*SR), 0); x = x[:len(dry)-i]; p = np.array([math.cos((pan+1)*math.pi/4), math.sin((pan+1)*math.pi/4)])*1.41; y = x[:, None]*p*g; dry[i:i+len(x)] += y*(1-rv*.5); wet[i:i+len(x)] += y*rv
def grains(s, n, lo, hi, dec, dens=None):
    """짧은 알갱이 소리 무리: 돌 부스러기, 불티, 장작"""
    y = np.zeros(int((s+.2)*SR))
    for _ in range(n): t = (rng.uniform(0, 1)**(dens or 1.))*s; d = dec*rng.uniform(.4, 1.6); g = nz(d*5)*np.exp(-T(d*5)/d); f = math.exp(rng.uniform(math.log(lo), math.log(hi))); g = band(g, f*.7, f*1.4) if len(g) > 32 else g; i = int(t*SR); g = norm(g)[:len(y)-i]*rng.uniform(.15, 1.)**2; y[i:i+len(g)] += g
    return y
# 바탕: 낮은 울림, 바람, 불
t = T(N/FPS); dr = sum(a*np.sin(2*math.pi*f*t+p+.6*np.sin(2*math.pi*r*t+p)) for f, a, r, p in ((36.7, 1., .07, 0), (55., .75, .05, 1), (55.6, .55, .11, 2), (73.4, .32, .09, 3), (110.3, .10, .13, 4))); add(norm(dr)*(.8+.2*np.sin(2*math.pi*.045*t)), 0, .085, 0, .3)
for p in (-.7, .7): w = norm(band(nz(N/FPS), 140, 520)); lf = np.interp(t, np.arange(0, N/FPS+2, 2), rng.uniform(.25, 1., int(N/FPS/2)+2)[:len(np.arange(0, N/FPS+2, 2))]); add(w*lf, 0, .030, p, .5); add(norm(grains(N/FPS, 340, 900, 5200, .004)), 0, .055, p*.8, .25); add(norm(band(nz(N/FPS), 60, 260))*lf[::-1], 0, .022, p, .1)
def boom(t0, g, f0=95, f1=30, d=.55): t = T(2.2); ph = 2*math.pi*np.cumsum(f1+(f0-f1)*np.exp(-t/.07))/SR; add(np.tanh(1.8*np.sin(ph)*np.exp(-t/d)), t0, g, 0, .45); add(norm(band(nz(.5), 60, 900)*np.exp(-T(.5)/.055)), t0, g*.7, 0, .5)
def ring(t0, g, fs, d, pan=0.): t = T(d*4); add(norm(sum(a*np.sin(2*math.pi*f*t+i)*np.exp(-t/(d/(1+i*.35))) for i, (f, a) in enumerate(fs))), t0, g, pan, .6)
def whoosh(t0, s, g, lo, hi, pan=0., pk=.5): x = nz(s); u = np.linspace(0, 1, len(x)); e = np.where(u < pk, (u/pk)**2, ((1-u)/(1-pk))**1.5); a, b = band(x, lo, lo*2.2), band(x, hi*.5, hi); add(norm((a*(1-e)+b*e)*e), t0, g, pan, .45)
def zap(t0, s, g, pan=0.): x = band(nz(s), 900, 9000); n = len(x); gate = np.repeat(rng.uniform(0, 1, n//400+1) > .62, 400)[:n]*np.repeat(rng.uniform(.3, 1., n//400+1), 400)[:n]; add(norm(x*gate*np.exp(-T(s)[:n]/(s*.35))+.4*np.sign(np.sin(2*math.pi*118*T(s)[:n]))*gate*np.exp(-T(s)[:n]/(s*.25))), t0, g, pan, .4)
def thunder(t0, g, s=4.2):
    t = T(s); e = np.zeros(len(t))
    for q, a, d in ((0, 1., .22), (.28, .7, .35), (.75, .85, .5), (1.4, .5, .9)): e += a*np.exp(-np.maximum(t-q, 0)/d)*(t >= q)*np.minimum((t-q)/.02, 1).clip(0)
    add(norm(band(nz(s), 24, 150)*e), t0, g, .1, .6); add(norm(band(nz(s), 200, 1400)*e**2), t0, g*.22, -.2, .7)
E = J["ev"]
# 치켜들기: 힘이 차오르다 터지고 번개와 천둥
t0 = at(E["치켜들기"]); u = T(1.25); add(norm(np.sin(2*math.pi*np.cumsum(55+190*(u/1.25)**2.5)/SR)*(u/1.25)**2+.5*norm(band(nz(1.25), 400, 3000))*(u/1.25)**3), t0-1.25, .16, -.1, .5); boom(t0, .42, 120, 38, .4); zap(t0, 1.5, .30, -.2); add(norm(grains(1.6, 150, 1800, 8000, .003, 1.8)), t0+.03, .16, -.2, .4); [thunder(t0+q, g) for q, g in ((.10, .50), (1.25, .28))]
# 내려찍기: 휘두름 → 타격 → 갈라지는 돌 → 떨어지는 파편
t0 = at(E["내려찍기"]); whoosh(t0-.42, .50, .20, 180, 1500, -.2, .85); boom(t0, .95); boom(t0+.03, .40, 55, 24, .9); ring(t0, .16, ((412, 1), (1130, .7), (1874, .5), (2960, .35), (4210, .2)), .55, -.2)
for q, g in ((0, .55), (.06, .42), (.13, .32), (.22, .20)): add(norm(band(nz(.22), 500, 5200)*np.exp(-T(.22)/.022)), t0+q, g, rng.uniform(-.4, .4), .5)
add(norm(grains(1.5, 170, 500, 4200, .007, 1.7)), t0+.10, .34, -.15, .45); add(norm(band(nz(2.6), 90, 700)*np.exp(-T(2.6)/.8)*np.minimum(T(2.6)/.12, 1)), t0+.05, .20, 0, .5); add(norm(grains(1.4, 120, 2500, 9000, .003, 1.6)), t0+.05, .10, 0, .4)
# 손뻗기: 불티가 빨려들며 높아지다가 움켜쥐는 순간 끊기고 터진다
t0 = at(E["손뻗기"]); d = 1.75; u = T(d); add(norm(np.sin(2*math.pi*np.cumsum(70+240*(u/d)**2)/SR+2*np.sin(2*math.pi*7*u))*(u/d)**1.6), t0-d, .13, .4, .5); add(norm(band(nz(d), 700, 5200)*(u/d)**2.2), t0-d, .13, .4, .5); add(norm(grains(d, 170, 2200, 8000, .003, .6)), t0-d, .12, .4, .4); boom(t0, .46, 130, 45, .22); add(norm(grains(1.1, 120, 2000, 8000, .003, 1.8)), t0+.02, .16, .4, .4); ring(t0, .05, ((890, 1), (2140, .6), (3370, .4)), .16, .4)
# 겨누기: 바람을 가르고 불길이 뿜는다
t0 = at(E["겨누기"]); whoosh(t0-.40, .55, .26, 200, 2200, -.1, .78); boom(t0, .36, 110, 42, .25); add(norm(band(nz(1.3), 250, 2600)*np.exp(-T(1.3)/.33)*np.minimum(T(1.3)/.03, 1)), t0, .26, .2, .5); add(norm(grains(1.2, 130, 1800, 8000, .003, 1.7)), t0, .15, .3, .4)
# 베기: 묵직하게 가르는 바람과 따라붙는 불길, 되받아 올릴 때는 더 높고 짧게
for i, f in enumerate(E["베기"]):
    t0 = at(f); g = (1., .72)[i]; whoosh(t0-.24, .42, .34*g, 170, (1900, 2600)[i], (.25, -.25)[i], .62); boom(t0+.02, .30*g, 105, 40, .22); add(norm(band(nz(.9), 260, 2400)*np.exp(-T(.9)/.24)*np.minimum(T(.9)/.03, 1)), t0-.02, .26*g, (.3, -.2)[i], .45); add(norm(grains(.9, 90, 1800, 7800, .003, 1.7)), t0+.03, .13*g, (.3, -.2)[i], .4)
# 피격: 날아오는 소리가 높아지다 갑옷에 부딪혀 쇳소리와 함께 부서진다
t0 = at(E["피격"]); u = T(.34); add(norm(np.sin(2*math.pi*np.cumsum(380+1500*(u/.34)**2)/SR)*(u/.34)**3+.6*norm(band(nz(.34), 1200, 7000))*(u/.34)**2.5), t0-.34, .20, .35, .45); boom(t0, .72, 125, 40, .34); ring(t0, .24, ((523, 1), (1247, .8), (2093, .6), (3310, .45), (4870, .3)), .42, .1); add(norm(band(nz(.20), 700, 7000)*np.exp(-T(.20)/.018)), t0, .50, .1, .5); zap(t0+.01, .8, .24, .15); add(norm(grains(1.0, 130, 2600, 9500, .003, 1.9)), t0+.02, .15, .1, .45)
# 왕좌: 갑옷 무게가 실리는 소리와 지팡이가 돌을 짚는 소리
for f, g in E["앉음"]: q = at(f); boom(q, .34*g, 82, 34, .20); add(norm(band(nz(.5), 120, 900)*np.exp(-T(.5)/.10)), q, .16*g, 0, .5); add(norm(grains(.45, 26, 1500, 6200, .009, 1.5)), q-.05, .10*g, 0, .45); ring(q+.02, .035*g, ((1480, 1), (2510, .7), (3920, .5)), .07)
for f, g in E["짚음"]: q = at(f); add(norm(band(nz(.12), 350, 3400)*np.exp(-T(.12)/.010)), q, .22*g, -.2, .55); boom(q, .20*g, 96, 48, .09); ring(q, .05*g, ((742, 1), (1985, .7), (3420, .4)), .16, -.2)
# 발소리: 쇠부츠가 돌을 딛는 묵직함 + 갑옷 부딪는 소리. 빠를수록 크다
for f, g, s in J["steps"]:
    q = at(f); t = T(.30); add(np.sin(2*math.pi*np.cumsum(46+70*np.exp(-t/.018))/SR)*np.exp(-t/.060), q, .34*g, s*.12, .4); add(norm(band(nz(.12), 250, 2600)*np.exp(-T(.12)/.014)), q, .15*g, s*.15, .45); add(norm(grains(.12, 7, 1900, 6500, .008)), q+.012, .055*g, s*.2, .4)
    k = rng.uniform(.94, 1.06); ring(q+.015, .020*g, ((1720*k, 1), (2890*k, .7), (4470*k, .5)), .05, s*.25)
for f, s, g in J["cloth"]: whoosh(at(f)-s/2, s, g, 160, 900, 0, .5)
# 성당 울림: 부드럽게 사라지는 잡음과 합성
n = int(3.0*SR); ir = np.stack([band(rng.normal(0, 1, n), 90, 4200)*np.exp(-np.arange(n)/SR/.62)*np.minimum(np.arange(n)/SR/.018, 1) for _ in range(2)], 1); ir /= np.sqrt((ir**2).sum(0)); m = 1 << int(math.ceil(math.log2(len(wet)+n))); rv = np.stack([np.fft.irfft(np.fft.rfft(wet[:, c], m)*np.fft.rfft(ir[:, c], m), m)[:len(wet)] for c in range(2)], 1)
y = (dry+.80*rv)[:L]; y = np.tanh(y*1.25)/np.tanh(1.25); f = np.ones(L); k = int(.5*SR); f[:k] = np.linspace(0, 1, k); k = int(1.2*SR); f[-k:] = np.linspace(1, 0, k)**1.5; y = y*f[:, None]; pk = np.abs(y).max(); y *= min(1., .89/pk) if pk > .89 else 1.
w = wave.open(A[1], "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y*32767).astype("<i2").tobytes()); w.close(); r_ = lambda a, b: round(20*math.log10(np.sqrt((y[int(a*SR):int(b*SR)]**2).mean())+1e-9), 1); print("INS 소리 초", round(L/SR, 2), "최대", round(float(np.abs(y).max()), 2), "크기dB 잔잔할 때", r_(1, 3), "타격", r_(at(E["내려찍기"]), at(E["내려찍기"])+.5), "달리기", r_(N/FPS-2.6, N/FPS-1.3), "베기", r_(at(E["베기"][0]), at(E["베기"][0])+.4), "피격", r_(at(E["피격"]), at(E["피격"])+.4))
