"""부위별 갑옷과 옷: 가져온 모델의 자리·굵기를 따르고 표면만 새로 만든다"""
from tk import *
# ======== 몸통 ========
def ET(h, t): return np.minimum(ET0(np.clip(h, ET0.h[0], ET0.h[-1]), t), CAPE(h, t)-.016)
def SK(h, t): d = np.clip(hz(1.13)-h, 0, 1); return np.minimum(ES0(np.clip(h, ES0.h[0], hz(1.13)), t)+.006+.018*np.clip(hz(.80)-h, 0, 1), CAPE(h, t)-.050)
def SC(h, t): return SK(h, t)-.0145*ss(hz(1.105), hz(1.150), h)            # 천은 벨트 밑으로 눌려 들어간다
def surf(R, z, t): h = np.array([hz(z)]); t = np.array([t]); return LT.pt(h, t, R(h, t))[0]
def arc(R, z, a1=math.pi, n=700): t = np.linspace(0, a1, n); H = np.full(n, hz(z)); p = LT.pt(H, t, R(H, t)); return t, np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
TL = .0500; TH_ = .0590                                              # 타일 폭과 높이. 높이가 줄 간격보다 커서 윗줄이 아랫줄을 덮는다
def tiles():
    R0 = .16; L0 = Limb([(0,0,-.2), (0,0,.2)], sm=0); ha = math.degrees(TL/2/R0)
    def rel(k):
        def f(U, v, S_, T_, de):
            y = v-TL/2+.0010; a, b = np.abs(U), np.abs(y); Z = up(-(de-.0040), .0016, .0006)+.00025*(vnz(np.stack([U*220+k*9, y*220, U*0], -1), 1., 5)-.5); d = a+b
            if k == 0: Z += up(np.abs(d-.0185)-.0013, .0012, .0005)+up(np.abs(d-.0110)-.0008, .0009, .0004)+up(d-.0065, .0018, .0006)
            elif k == 1: Z += up(d-.0190, .0012, .0006)+up(np.abs(a-b)-.0008, .0010, .0004)*(d < .0190)-.0009*(d < .0055)
            elif k == 2: Z += up(np.abs(d-.0190)-.0012, .0013, .0005)+starz(U, y, .0150, .0100, .0036, .0031, .0026)
            else: Z += up(np.maximum(a, b)-.0150, .0010, .0006)-.0012*np.exp(-((np.maximum(a, b)-.0170)/.0009)**2)+up(np.hypot(U, y)-.0050, .0024, .0008)
            return Z+.0009*(1-(a/.020)**2)
        return f
    return [plate(f"조각원형{k}", L0, lambda h, t: np.full_like(h, R0), (-ha, ha), (.2-TL/2, .2-TL/2+TH_), res=.00125, rq=1, thick=.0040, rim=None, relief=rel(k), corner=.0022, mat="조각쇠", mir=False, proxy=False, hem=.004)["o"] for k in range(4)]
SLASH = (((-.150, 1.500), (.075, 1.290), .0030, .0040), ((.020, 1.560), (.120, 1.440), .0018, .0024), ((-.120, 1.010), (-.215, .870), .0024, .0030))      # 여러 타일을 한 번에 가른 칼자국: 시작, 끝, 폭, 깊이
def worn(o, rng):
    """타일 한 장마다 다르게: 휨, 움푹한 자국, 들린 모서리, 깨진 귀퉁이, 칼자국"""
    me = o.data = o.data.copy(); P = co(me).astype(float); x, z = P[:, 0], P[:, 2]-(TH_-TL)/2; h = np.zeros(len(P)); cv = np.empty(len(P), np.float32); me.attributes["cav"].data.foreach_get("value", cv); hw, hh = TL/2, TH_/2
    h += rng.uniform(-.0012, .0016)*(x/hw)**2+rng.uniform(-.0010, .0008)*(z/hh)*(x/hw)
    for _ in range(rng.choice((0, 0, 1, 1, 2))): r = rng.uniform(.005, .012); a, b = rng.uniform(-.8, .8)*hw, rng.uniform(-.9, .4)*hh; q = np.exp(-((x-a)**2+(z-b)**2)/r**2); h -= rng.uniform(.0010, .0032)*q; cv += .25*q
    sx, sz = rng.choice((-1, 1)), rng.choice((-1, -1, 1)); t = x*sx/hw+z*sz/hh
    if rng.random() < .28: h += rng.uniform(-.0022, .0050)*np.clip((t-1.05)/.9, 0, 1)**1.6
    elif rng.random() < .24: c = rng.uniform(1.45, 1.75); e = np.clip(t-c-.10*np.sin(x*900+z*700), 0, 1); P[:, 0] -= sx*hw*e*.52; P[:, 2] -= sz*hh*e*.52; cv -= .8*(e > 0)
    P[:, 1] -= h; W = P @ np.array(o.matrix_world)[:3, :3].T+np.array(o.matrix_world)[:3, 3]
    for (x0, z0), (x1, z1), w, d in SLASH:
        L = math.hypot(x1-x0, z1-z0); ux, uz = (x1-x0)/L, (z1-z0)/L; al = (W[:, 0]-x0)*ux+(W[:, 2]-z0)*uz; ac = (W[:, 0]-x0)*-uz+(W[:, 2]-z0)*ux+.0016*np.sin(al*140)+.0009*np.sin(al*410); e = np.clip(np.sin(math.pi*np.clip(al/L, 0, 1)), 0, 1)**.4; g = np.exp(-(ac/(w*.5))**2)*e; b = np.exp(-((np.abs(ac)-w)/(w*.42))**2)*e; P[:, 1] += d*.55*g-d*.22*b; cv += .55*g-1.1*b
    setco(me, P); me.attributes["cav"].data.foreach_set("value", np.clip(cv, -1, 1).astype(np.float32))
def rows(proto, nm, R, zs, x0, n, pitch, off, both=False, seed=3, gone=()):
    """아랫단이 들린 타일을 아래에서 위로 겹쳐 비늘처럼 덮는다. gone=(줄, 칸, 쪽)은 떨어져 나간 자리"""
    rng = random.Random(seed); R0 = .16
    for iz, z in enumerate(zs):
        t_, s_ = arc(R, z); xx = x0(z) if callable(x0) else x0
        for i in range(n):
            x = xx+i*pitch; t = math.copysign(float(np.interp(abs(x), s_, t_)), x); p = surf(R, z, t); e = .025; tu = un1(surf(R, z, t+e)-surf(R, z, t-e)); tv = un1(surf(R, z+.02, t)-surf(R, z-.02, t)); nn = un1(np.cross(tu, tv)); tv = np.cross(nn, tu)
            for m in ((1, -1) if both else (1,)):
                pr = proto[rng.choice((0, 1, 0, 2, 3, 1))]; k = np.array([m, 1, 1]); X, Y, Zz = tu*k*m, -nn*k, tv*k; j = Euler((rad(-5.2+rng.uniform(-1.6, 1.0)), rad(rng.uniform(-1.5, 1.5)), rad(rng.uniform(-1.4, 1.4)))).to_matrix().to_4x4(); of = off+.0026+rng.uniform(0, .0010)
                if (iz, i, m) in gone: continue
                q = M([[X[r], Y[r], Zz[r], 0] for r in range(3)]+[[0,0,0,1]]); o = bpy.data.objects.new(nm, pr.data); bpy.context.scene.collection.objects.link(o); o.matrix_world = M.Translation(V((p+nn*of)*k)) @ q @ j @ M.Translation(V((0, R0, 0))); worn(o, rng)
def hems(f, k=1., sl=1., one=False, tear=True):
    """자락 가장자리(허리 쪽은 빼고)를 따라 망토와 같은 청동 끈 단을 두른다"""
    def g(U, v, S_, T_, de): q = f(U, v, S_, T_, de); q, e = q if isinstance(q, tuple) else (q, {}); d = np.minimum(np.minimum(U-U[:, :1], U[:, -1:]-U), v*sl)*k; return q, {**e, "hemi": .06-np.clip(d, 0, .0222 if one else .06), "hemb": (.30-np.clip(v, 0, .30))*tear}
    return g
def torso():
    def folds(H, TH, r):
        w = vnz(np.stack([np.cos(TH)*7, np.sin(TH)*7, H*9+np.sin(TH*3)], -1), 1., 4)-.5; w2 = vnz(np.stack([np.cos(TH)*r*50, np.sin(TH)*r*50, H*22], -1), 1., 6)-.5; a = np.abs((TH+math.pi) % (2*math.pi)-math.pi); k = ss(rad(38), rad(50), a); return (.010*w+.0035*w2)*k-.004*(1-k), np.clip(-w2, -.6, .6)
    def TU(h, t): a = np.abs((np.asarray(t)+math.pi) % (2*math.pi)-math.pi); e = ET(h, t)-.003; return (e+np.maximum(RB(h, t)-.0075-e, 0)*ss(hz(1.345), hz(1.238), h)*ss(rad(60), rad(80), a))*(1-.55*ss(hz(1.585), hz(1.665), h))      # 옷이 벨트 위로 부풀어 덮인다
    tubeg("튜닉", LT, TU, hz(1.16), hz(1.665), .0026, "초록천", folds, mir=False)
    proto = tiles(); px = TL+.0022; ml = mail(int(2*math.pi*.16/.0100), .0072); back = lambda U, v, S_, T_, de: (lambda q: (q[0], dict()))(ml(v, U/.16, .16))      # 타일 뒤로 비치는 사슬
    plate("가슴판", LT, ET, (lambda t: -(46+1*t), lambda t: 46+1*t), (hz(1.225), hz(1.598)), off=.0030, res=.0014, rq=1, thick=.004, rim=None, relief=back, corner=.004, mat="사슬", mir=False)
    EP = lambda h, t: ET(h, t)+.0036; zs = [1.236+TL/2+px*i for i in range(7)]; rows(proto, "조각가슴", EP, zs, -px*2.5, 6, px, .0020, gone={(1, 4, 1), (4, 0, 1)})
    trimr = lambda U, v, S_, T_, de: groove(de-.0060, .0010, .0009)+.0010*(vnz(np.stack([U*60, v*14, U*0], -1), 1., 7)-.5)
    plate("앞깃L", LT, ET, (lambda t: 47.5+1.*t, lambda t: 60+2*t), (hz(1.215), hz(1.612)), off=.0078, res=.0018, thick=.004, rim=None, relief=trimr, corner=0, mat="초록천", hem=.006)      # 타일 가슴 양옆의 천 깃
    # 치마 안쪽부터: 타일 치마 → 옆자락 → 가운데 자락 → 늘어뜨린 띠
    plate("치마판L", LT, SK, (15, 116), (hz(.822), hz(1.138)), off=.0040, res=.0016, rq=1, thick=.004, rim=None, relief=back, corner=.003, mat="사슬"); EQ = lambda h, t: SK(h, t)+.0046; zq = [.822+TL/2+px*i for i in range(6)]
    rows(proto, "조각치마", EQ, zq, lambda z: arc(SK, z, rad(18.5), 60)[1][-1]+TL/2, 5, px, .0020, True, 8, {(1, 2, 1), (3, 3, -1), (0, 4, -1)})
    e0 = lambda t: 24+50*(1-np.asarray(t, float))**.85
    plate("옆자락L", LT, SC, (e0, 178), (lambda s: hz(.720-.030*np.exp(-np.asarray(s, float)*7)), hz(1.196)), off=.0215, prof=lambda s, t, th, h: .016*(1-t)**1.3+.0050*np.sin(10*th+1)*(1-t)**.8, res=.0026, thick=.004, rim=None, relief=hems(pleat(.0050, 26)), corner=0, mat="초록천")
    plate("가운데자락", LT, SC, (-19, 19), (lambda s: hz(.640+.075*np.abs(2*np.asarray(s, float)-1)), hz(1.196)), off=.0135, prof=lambda s, t, th, h: .006*(1-t), res=.0024, thick=.0035, rim=None, relief=hems(pleat(.0060, 26, 21), 1.5, .68), corner=0, mat="초록천", mir=False)
    plate("덧자락", LT, SC, (-15.5, 15.5), (lambda s: hz(1.012+.004*np.sin(math.pi*np.asarray(s, float))), hz(1.196)), off=.0195, res=.002, thick=.0035, rim=None, relief=hems(pleat(.0040, 24, 31), 1.6, tear=False), corner=0, mat="초록천", mir=False)
    plate("띠자락L", LT, SC, (lambda t: 14.5+1.5*(1-np.asarray(t, float)), lambda t: 25+1.5*(1-np.asarray(t, float))), (lambda s: hz(.655+.040*np.asarray(s, float)), hz(1.196)), off=.0240, prof=lambda s, t, th, h: .007*(1-t), res=.0019, thick=.0045, rim=None, relief=hems(pleat(.0036, 22, 41), 1.45, 1., True), corner=0, mat="초록천")
    for p in proto: bpy.data.objects.remove(p)
    belt()
def RB(h, t): return np.minimum(CAPE(h, t)-.012, np.maximum(ET(np.full_like(h, hz(1.20)), t), SK(np.full_like(h, hz(1.13)), t))+.0200)
def belt():
    zb, w = 1.196, .098
    def br(U, v, S_, T_, de):
        b = np.abs(v-v.max()/2); st = (np.abs(b-w/2+.0085) < .0009) & ((U/.0072) % 1 < .62); Z = groove(b-(w/2-.0125), .0012, .0010)+.0012*st+.0012*(vnz(np.stack([U*30, v*30, U*0], -1), 1., 5)-.5); x = np.abs((np.abs(U)-.125)); y = v-v.max()/2; px = ((U/.0360) % 1-.5)*.0360; q = (np.abs(px)/.0150+np.abs(y)/.0220-1)*.0125; on = ss(.150, .156, np.abs(U))      # 압인: 마름모와 작은 별
        Z += on*(groove(q, .0013, .0013)+groove(q+.0042, .0009, .0008)+up(np.maximum(np.hypot(px, y)-.0026, -1), .0012, .0007)-.0009*np.exp(-(np.hypot(np.abs(px)-.0180, y)/.0022)**2)); return Z+groove(x-.0135, .0012, .0011)*(np.abs(U) < .3)
    plate("벨트", LT, RB, (-180, 180), (hz(zb-w/2), hz(zb+w/2)), res=.0012, thick=.006, rim=(.0040,.0014), relief=br, corner=0, mat="벨트가죽", mir=False)
    def lr(U, v, S_, T_, de): y = v-v.max()/2; Z = groove(de-.0062, .0010, .0009); return Z+up(np.maximum(box(U, y, .0070, .020, .0022), (np.abs(U)/.0070+np.abs(y)/.020-1.35)*.006), .0016, .0006)
    for s in (-1, 1): plate(f"벨트고리{s}", LT, RB, (s*41-5.2, s*41+5.2), (hz(zb-.056), hz(zb+.056)), off=.0055, res=.0011, thick=.004, rim=(.0036,.0013), relief=lr, corner=.004, mir=False, riv=[("t0",.0070,.022,.0022),("t1",.0070,.022,.0022)])
    y = surf(RB, zb, 0.)[1]; medal("버클", np.array([0, y-.0065, zb]), (0, -1, 0), .054, False, 2)
    def bar(U, v, S_, T_, de): return groove(de-.0052, .0010, .0008)
    for s in (-1, 1): plate(f"버클날개{s}", LT, RB, tuple(sorted((s*13.5, s*27))), (hz(zb-.030), hz(zb+.030)), off=.0052, res=.0011, thick=.0045, rim=(.0036,.0013), relief=bar, corner=.007, mir=False, riv=[("s1" if s > 0 else "s0",.0075,.030,.0024)])
def medal(name, PD, nd, RD, mir=True, style=0):
    """팔각별 문장이 솟은 둥근 장식판(고유 디자인)"""
    n0 = 110; k = RD/.040; r_ = np.r_[np.linspace(.0002, .040, n0), [.0406]*4]; nt = 384; th = np.arange(nt)*2*math.pi/nt; R_, TH = np.meshgrid(r_, th, indexing="ij"); a4 = np.abs(np.angle(np.exp(1j*4*TH)))/4; a8 = np.abs(np.angle(np.exp(1j*4*(TH+math.pi/4))))/4
    def ray(a, tip, base): x, y = R_*np.cos(a), R_*np.sin(a); return np.where(x < tip, np.clip(base*(1-x/tip)-y, 0, None), 0)
    Z = .0016*(1-(R_/.040)**2)+.0030*ss(.0325, .0342, R_)*(1-.35*ss(.0375, .0400, R_))-.0005*(1-ss(.0004, .0010, np.abs(R_-.0362))); Z += np.maximum(ray(a4, .0290, .0062)*.80, ray(a8, .0205, .0050)*.66)
    if style == 2: Z += .0014*np.exp(-((R_-.0165)/.0010)**2)*(np.maximum(ray(a4, .0290, .0062), ray(a8, .0205, .0050)) <= 0)
    bd = np.hypot(R_*np.cos(np.angle(np.exp(1j*24*TH))/24)-.0362, R_*np.sin(np.angle(np.exp(1j*24*TH))/24)); Z += np.sqrt(np.clip(.0014**2-bd**2, 0, None))*.8; Z += np.sqrt(np.clip(.0060**2-R_**2, 0, None))*.55-.0008*(1-ss(.0004, .0010, np.abs(R_-.0070)))+.00022*(vnz(np.stack([R_*np.cos(TH)*170, R_*np.sin(TH)*170, R_*0], -1), 1., 8)-.5)
    cav = np.clip((bl(bl(Z, 0, 4), 1, 6, True)-Z)/.0004, -1, 1); sr = np.maximum(ray(a4, .0290, .0062), ray(a8, .0205, .0050)); cav = np.where(sr > 0, np.minimum(cav*.4-.62, -.25), np.where((R_ < .0322) & (R_ > .0075), np.maximum(cav, .30)+.14, cav)); cav = np.clip(cav, -1, 1); Z[n0:] = Z[n0-1:n0]-np.array([.0012, .004, .008, .012])[:, None]; f = np.array([(i*nt+j, i*nt+(j+1) % nt, (i+1)*nt+(j+1) % nt, (i+1)*nt+j) for i in range(n0+3) for j in range(nt)])[:, ::-1]
    nd = V(nd).normalized(); e1 = V((0, 0, 1)).cross(nd).normalized(); e2 = nd.cross(e1); v = np.stack([R_*np.cos(TH), R_*np.sin(TH), Z], -1).reshape(-1, 3)*k @ np.array([e1, e2, nd])+np.array(PD); o = fast(name+("L" if mir else ""), v, f, "판금", None, rest=v, cav=cav.ravel(), trim=np.zeros(len(v)), edge=np.zeros(len(v))); mir and flip(o); PROXY.append((v[::7], np.zeros((0, 4), int))); return e1, e2, nd
# ======== 팔 ========
ZE, ZW = 1.285, 1.035                                                # 팔꿈치·손목 높이
HE, HW = hA(ZE), hA(ZW)
def EAR(h, t): return np.clip(EA(np.clip(h, EA.h[0], EA.h[-1]), t), .030, .088)
def slim(h): return np.interp(h, [hA(1.50), hA(1.40), HE-.05, HE, HE+.05, hA(1.12), HW, HW+.05], [-.004, -.006, -.005, -.006, -.010, -.010, -.004, -.004])
def EM(h, t): e = EAR(h, t); return e*.55+e.mean()*.45+slim(h) if np.ndim(e) else e                  # 사슬 소매: 요철을 고르게
def arms():
    def Em(h, t): m = np.interp(h, EA.h, EA.a.mean(1)); return np.clip(.5*EAR(h, t)+.5*m, .034, .080)+slim(h)
    tubeg("사슬소매L", LA, Em, hA(1.618), HW-.050, .00125, "사슬", mail(58, .0072), ends=.002)
    sh = PA[0]+[-.010, 0, .022]; D = un1(np.array([.30, .0, -.95])); LP = Limb([sh-D*.112, sh+D*.19], sm=0)
    def RP(h, t): x = np.clip(1-h/.108, 0, 1); q = 2.5; e = 1+.09*np.cos(t-math.pi/2)-.05*np.cos(2*t); return (.1050*(1-x**q)**(1/q))*e+.012*ss(.09, .17, h)+1e-4
    def pr(U, v, S_, T_, de):
        Z = groove(de-.0105, .0012, .0011); x = U+.030; Z += up(np.maximum(np.abs(x)-.0085, .040-v), .0016, .0007)                      # 세로 덧댐 띠
        for c in (.062, .084, .106): Z += up(box(x, v-c, .0185, .0042, .0015), .0017, .0006)+.0012*np.exp(-np.clip(np.hypot(np.abs(x)-.0145, v-c)/.0022, 0, 9)**4)
        vm = v.max(); e_ = ss(.013, .019, np.abs(x)); w_ = vm-.0275; k_ = np.abs(v-w_); rope = np.sqrt(np.clip(1-(k_/.0036)**2, 0, 1))*(.0013+.0006*np.cos(2*math.pi*(U+(v-w_)*.9)/.0070)); Z += rope*e_*ss(.004, .010, de-.0105)      # 꼬인 테두리
        a_ = (U/.0190) % 1.-.5; tri = (.0120-np.abs(a_)*.0225); y_ = (w_-.0062)-v; Z += (-.0011*(ss(-.0006, .0006, tri-y_)*ss(-.0004, .0006, y_))+up(np.abs(y_-tri)-.0006, .0007, .0005)*(y_ > -.0005))*e_*ss(0, .008, de-.0105)      # 햇살무늬 톱니
        fl_ = np.abs((U/.0230) % 1.-.5)*.0230; top = .052+.010*np.cos(np.clip(U/.16, -1, 1)*math.pi/2); Z += -.0013*np.exp(-(fl_/.0030)**2)*ss(top, top+.012, v)*ss(w_-.026, w_-.036, v)*e_*ss(0, .012, de-.0105)      # 세로 골
        return Z
    plate("견갑L", LP, RP, (-46, 214), (.004, lambda s: .134+.012*np.sin(math.pi*np.asarray(s, float))), res=.0013, rq=1, thick=.0040, rim=(.0070,.0024), relief=pr, corner=.014, riv=[("t1",.0150,.040,.0027)])
    plate("견갑테L", LP, RP, (-41, 209), (lambda s: .118+.012*np.sin(math.pi*np.asarray(s, float)), lambda s: .163+.013*np.sin(math.pi*np.asarray(s, float))), off=-.0055, prof=lambda s, t, th, h: .0070*t, res=.0012, rq=1, thick=.0036, rim=(.0062,.0020), relief=line, corner=.008, riv=[("s0",.010,.03,.0024),("s1",.010,.03,.0024)])
    for i, z in enumerate((1.480, 1.452, 1.424)): plate(f"상완판{i}L", LA, Em, (-52, 226), (lambda s, z=z: hA(z)-.010-.004*np.sin(math.pi*np.asarray(s, float)), lambda s, z=z: hA(z)+.026+.008*np.sin(math.pi*np.asarray(s, float))), off=.0070-.0008*i, prof=lambda s, t, th, h: .0042*t, res=.0012, rq=1, thick=.0030, rim=(.0046,.0015), relief=line, corner=.006, riv=[("s0",.0095,.03,.0022),("s1",.0095,.03,.0022)])
    # 팔꿈치: 감싸는 컵 + 바깥 둥근 원판
    cop = lambda s, t, th, h: .014*np.sin(math.pi*np.clip(t, 0, 1))**.75*(.3+.7*np.sin(math.pi*s)**.6)
    plate("팔꿈치L", LA, Em, (22, 240), (lambda s: HE-.046*np.sin(math.pi*(.08+.84*np.asarray(s, float)))**.5-.010, lambda s: HE+.046*np.sin(math.pi*(.08+.84*np.asarray(s, float)))**.5+.010), off=.0085, prof=cop, res=.0011, rq=1, rim=(.0054,.0018), relief=lambda U, v, S_, T_, de: line(U, v, S_, T_, de)+groove(np.abs(v-v.max()/2)-.0145, .0011, .0010)*ss(.012, .02, de), hem=.0028)
    t_ = np.radians(np.array([78.])); h_ = np.array([HE]); medal("팔꿈치원반", LA.pt(h_, t_, Em(h_, t_)+.0265)[0], LA.d(h_, t_)[0], .039, style=2)
    # 팔보호대: 안쪽 판 위로 바깥 판
    v0, v1 = HE+.050, HW-.004; fl = lambda s, t, th, h: .013*(1-t)**2.4+.0040*t**5; Ev = lambda h, t: np.clip(.6*EAR(h, t)+.4*np.interp(h, EA.h, EA.a.mean(1)), .034, .072)+np.interp(h, [HE, HE+.06, HW], [-.012, -.010, -.001])
    plate("완갑안L", LA, Ev, (206, 392), (v0+.006, v1-.004), off=.0045, prof=fl, res=.0014, rq=1, rim=(.0048,.0014), relief=line, riv=[("t0",.010,.045,.0022)])
    def vr(U, v, S_, T_, de):
        Hl = v.max(); q = np.abs(U)-(.0155-.004*v/Hl); Z = groove(de-.0105, .0012, .0011); return Z+up(np.maximum(q, np.maximum(.020-v, v-Hl+.024)), .0015, .0008)+groove(np.abs(v-Hl+.030), .0012, .0011)*ss(0, .004, de-.0105)
    plate("완갑L", LA, Ev, (14, 224), (lambda s: v0-.020*np.sin(math.pi*np.asarray(s, float))**2, v1), off=.0085, prof=lambda s, t, th, h: fl(s, t, th, h)+.0022*np.sin(math.pi*s), res=.0013, rq=1, thick=.0036, rim=(.0060,.0020), relief=vr, riv=[("t0",.0150,.034,.0024),("t1",.0150,.034,.0022),("s0",.0150,.042,.0022),("s1",.0150,.042,.0022)])
    for i, k_ in enumerate((.26, .66)):
        hc = v0+(v1-v0)*k_; Es = lambda h, t: Ev(h, t)+fl(None, np.clip((h-v0)/(v1-v0), 0, 1), None, None); plate(f"완갑끈{i}L", LA, Es, (-179.5, 179.5), (lambda s: hc-.0085+.0012*np.sin(np.asarray(s, float)*19+i*2), lambda s: hc+.0085+.0012*np.sin(np.asarray(s, float)*17+i)), off=.0150, res=.0012, rq=1, thick=.0040, rim=None, relief=lambda U, v, S_, T_, de: .0008*(vnz(np.stack([U*90, v*60, U*0], -1), 1., 17+i)-.5)+.0009*((np.abs(np.abs(v-.0085)-.0060) < .0007) & ((U/.0052) % 1 < .6)), corner=0, mat="벨트가죽", hem=.004)
        plate(f"완갑고리{i}L", LA, Es, (100, 118), (hc-.0125, hc+.0125), off=.0185, res=.0008, rq=1, thick=.0035, rim=(.0036,.0016), relief=lambda U, v, S_, T_, de: -.0022*ss(.0040, .0052, de)+.0036*(np.abs(v-.0125) < .0014)*ss(.004, .003, de*0), corner=.003, mat="리벳쇠")
    plate("손목판L", LA, Ev, (-30, 266), (v1-.016, v1+.016), off=.0070, prof=lambda s, t, th, h: .0060*t, res=.0012, rq=1, rim=(.0046,.0015), relief=line)
    move(hand, WH)
# ---- 손: 가죽 장갑 위에 마디마다 쇠판 ----
JW_, JE_, PM = JJ["wrist"], JJ["elbow"], JJ["palm"]; Q0 = frame(JW_-JE_, PM); pw = LA.g(LA.C, np.array([HW]))[0]; dw = un1(np.array([.10, -.10, -1.])); Q1 = frame(dw, (-.93, .22, 0)); SH = 1.10; RH = Q1 @ Q0.T
WH = lambda p: (np.asarray(p, float)-JW_) @ RH.T*SH+pw+dw*.006
def palm(p, n):
    """손바닥: 덧댄 가죽 세 조각과 박음선, 손금, 마디마다 접힌 주름"""
    J = {k[4:]: BZ[k] for k in BZ.files if k.startswith("J_f_")}; kn = np.mean([J[k][0] for k in J if k != "thumb"], 0); Lk = np.linalg.norm(kn-JW_); ua = (kn-JW_)/Lk; ub = un1(np.cross(ua, PM)); ub = ub*np.sign((J["thumb"][1]-JW_)@ub); a, b = (p-JW_)@ua, (p-JW_)@ub; side = n@PM; Z = np.zeros(len(p)); in_ = ss(.10, .45, side)*ss(.004, .014, a)*ss(Lk*1.10, Lk*1.0, a)
    far = np.full(len(p), 9.)
    for ca, cb, ra, rb, t in ((.40*Lk, .024, .034, .0165, .45), (.42*Lk, -.022, .036, .0150, -.10), (.87*Lk, -.004, .0105, .036, 0.)): x, y = a-ca, b-cb; u_, v_ = x*math.cos(t)-y*math.sin(t), x*math.sin(t)+y*math.cos(t); q = ((np.abs(u_/ra)**3+np.abs(v_/rb)**3)**(1/3)-1)*min(ra, rb); far = np.minimum(far, q)
    st = (np.sin((a+b*.6)*2*math.pi/.0034) > -.2); Z += in_*(.0019*(1-ss(-.0007, .0007, far))-.0008*np.exp(-((far+.0028)/.0006)**2)*st-.0009*np.exp(-((far-.0010)/.0009)**2))
    for c0, c1, c2 in ((.70, .30, -5.), (.55, -.45, 4.)): Z -= in_*.0010*np.exp(-((a-(c0*Lk+c1*b+c2*b*b))/.0011)**2)*(far > -.0005)
    w = vnz(np.stack([a*420+b*150, b*160, a*0], -1), 1., 5)-.5; Z += .0009*w*in_*(far > 0)
    for k, j in J.items():
        for m in range(4 if k != "thumb" else 3):
            if m >= len(j)-1: continue
            d = un1(j[m+1]-j[max(m-1, 0)]) if m else un1(j[1]-j[0]); s_ = (p-j[m])@d; r_ = np.linalg.norm(p-j[m]-s_[:, None]*d, axis=1); on = ss(.0155, .0115, r_)*ss(-.35, .25, side)
            Z -= on*(.0015*np.exp(-(s_/.0013)**2)+.0010*np.exp(-((np.abs(s_)-.0036)/.0011)**2)) if m else on*.0012*np.exp(-(s_/.0013)**2); md = (j[m+1]+j[m])/2; Z += ss(.0155, .0115, r_)*ss(0, .5, side)*.0012*np.exp(-(((p-md)@d)/(np.linalg.norm(j[m+1]-j[m])*.28))**2)
            Z += ss(.0155, .0115, r_)*(1-ss(-.35, .25, side))*0
    return Z
def hand():
    v, f, r = BZ["v2"], BZ["f2"], BZ["r2"]; d = JW_-JE_; Ln = np.linalg.norm(d); t = (r-JE_)@(d/Ln); kp = (r[:, 0] > .25) & (t > .90*Ln) & (r[:, 2] < 1.02) & (r[:, 2] > .55); q = f[kp[f].all(1)]; q = q[(v[q].mean(1)[:, 0] > .30)]; ids, inv = np.unique(q, return_inverse=True); q = inv.reshape(-1, 4); p = lap(v[ids], q, 2); n = nrm(p, q); rr = r[ids]; p = p+n*(.0012+.0006*(vnz(rr*[260,260,700], 1., 2)-.5)+palm(p, n))[:, None]; flip(leather_obj("장갑L", p, q, rr, "가죽_장갑"))
    J = {n[4:]: BZ[n] for n in BZ.files if n.startswith("J_f_")}; bk = -PM; nm = list(J); D = np.stack([np.min([np.linalg.norm(p-(a+(b-a)*np.clip(((p-a)@(b-a))/((b-a)@(b-a)), 0, 1)[:, None]), axis=1) for a, b in zip(J[k][:-1], J[k][1:])], 0) for k in nm], 1); own = D.argmin(1)
    for i, k in enumerate(nm):
        j = J[k]; keep = (own[q] == i).all(1); tr = BVHTree.FromPolygons(p.tolist(), q[keep].tolist()); up_ = bk if k != "thumb" else np.cross(un1(j[3]-j[1]), np.cross(bk, un1(j[3]-j[1])))
        lim = Limb(j, A=up_, B=np.cross(un1(j[-1]-j[0]), up_), sm=.004, ext=.02); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(j, axis=0), axis=1))]; E = Env(lim, [tr], .004, L[-1]+.004, rmax=.022, nh=36, nt=40, gr=(0,0), sm=(2,2)); R_ = lambda h, t, E=E: np.clip(E(np.clip(h, E.h[0], E.h[-1]), t), .0055, .0145)
        ridge = lambda U, v, S_, T_, de: .0011*np.exp(-np.abs(U)/.0022)*ss(0, .004, de)
        for m in range(3):
            a, b = L[m], L[m+1]
            if m == 2: plate(f"손가락{k}{m}L", lim, lambda h, t, R_=R_, b=b: R_(np.minimum(h, b-.004), t)*(1-np.clip((h-(b-.008))/.0202, 0, 1)**1.35)**.80, (-90, 90), (a+.003, b+.0120), off=.0016, res=.00075, rq=1, thick=.0014, rim=None, corner=0, relief=ridge, hem=.002, tip=True)
            else: plate(f"손가락{k}{m}L", lim, R_, (-88, 88), (lambda s, a=a: a+.004-.004*np.sin(math.pi*np.asarray(s, float)), lambda s, b=b: b+.002+.003*np.sin(math.pi*np.asarray(s, float))), off=.0018, prof=lambda s, t, th, h: .0012*(1-t)+.0008*np.exp(-((t-.06)/.07)**2), res=.00075, rq=1, thick=.0015, rim=(.0020,.0006), relief=ridge, corner=.0015, hem=.002)
    # 손등: 겹치는 판 세 장 + 손가락 뿌리 돌기
    kn = np.mean([J[k][0] for k in nm if k != "thumb"], 0); LH = Limb([JW_, kn, kn+un1(kn-JW_)*.02], A=bk, B=np.cross(un1(kn-JW_), bk), sm=.004, ext=.02); tr = BVHTree.FromPolygons(p.tolist(), q.tolist()); Lk = np.linalg.norm(kn-JW_); EH = Env(LH, [tr], .004, Lk+.006, rmax=.06, nh=40, nt=80, gr=(0,0), sm=(3,3)); RH_ = lambda h, t: np.minimum(EH(np.clip(h, .004, Lk+.006), t), .050)
    for i, (a, b) in enumerate(((.006, .36), (.30, .66), (.60, 1.02))): plate(f"손등판{i}L", LH, RH_, (lambda t: -62+4*t, lambda t: 62-4*t), (Lk*a, lambda s, b=b: Lk*b+.005*np.sin(math.pi*np.asarray(s, float))), off=.0024+.0006*(2-i), prof=lambda s, t, th, h: .0016*t, res=.0009, rq=1, thick=.0020, rim=(.0032,.0010), relief=lambda U, v, S_, T_, de: groove(np.abs(U)-.011, .0009, .0008)*ss(.003, .006, de), corner=.004, hem=.003, riv=[("s0",.0065,.03,.0013),("s1",.0065,.03,.0013)])
# ======== 다리 ========
ZK, ZA = .553, .135; HK, HAK = hL(ZK), hL(ZA)
def legs():
    El0 = lambda h, t: np.clip(EL(np.clip(h, EL.h[0], EL.h[-1]), t), .040, .100); me_ = EL.a.mean(1); El = lambda h, t: .6*El0(h, t)+.4*np.interp(h, EL.h, me_)
    ins = lambda h: np.interp(h, [hL(.72), hL(.64), HK, hL(.45), hL(.30), hL(.18), HAK], [0, -.004, -.014, -.012, -.012, -.008, -.006])
    def wr(H, TH, r):
        kn = np.exp(-((H-HK)/.10)**2)+.6*np.exp(-((H-hL(.76))/.07)**2); q = np.stack([np.cos(TH)*r*24+H*5, np.sin(TH)*r*24, H*70+1.7*np.sin(TH*2+H*20)], -1); w = vnz(q, 1., 11)-.5; w2 = vnz(q*2.1, 1., 12)-.5; w3 = vnz(np.stack([np.cos(TH)*r*30, np.sin(TH)*r*30, H*16], -1), 1., 13)-.5; se = np.angle(np.exp(1j*(TH-math.pi/2)))*r
        return .010*w*np.clip(kn, 0, 1)+.0030*w2*np.clip(kn+.2, 0, 1)+.0060*w3+.0014*np.exp(-(np.abs(se)/.0035)**4)-.0012*np.exp(-(se/.0008)**2), np.clip(-(w*np.clip(kn, 0, 1)*1.6+w2*.8), -1, 1)
    tubeg("다리바지L", LL, lambda h, t: El(h, t)+ins(h), hL(.93), hL(.20), .0020, "낡은가죽", wr); Eb = lambda h, t: El(h, t)+ins(h)
    # 무릎: 큰 판 + 겹친 네모 덧판 + 옆 원판
    kp = lambda s, t, th, h: .016*np.sin(math.pi*np.clip(t, 0, 1))**.8*(.3+.7*np.sin(math.pi*s)**.7)
    def krel(U, v, S_, T_, de):
        Hl = v.max(); Z = groove(de-.0095, .0012, .0011); Z += up(np.maximum(np.abs(U)-.0245, np.abs(v-Hl*.50)-.052), .0014, .0007)
        for i, c in enumerate((-.034, 0., .034)): Z += up(box(U, v-Hl*.50-c, .0185-.0015*abs(i-1), .0125, .0022), .0024, .0007)
        return Z
    plate("무릎L", LL, Eb, (-90, 90), (lambda s: HK-.078-.012*np.sin(math.pi*np.asarray(s, float)), lambda s: HK+.050+.012*np.sin(math.pi*np.asarray(s, float))), off=.0165, prof=kp, res=.0013, rq=1, thick=.0040, rim=(.0066,.0022), relief=krel, corner=.022, riv=[("s0",.0145,.040,.0026),("s1",.0145,.040,.0026)])
    plate("무릎아래L", LL, Eb, (-84, 84), (HK+.034, lambda s: HK+.082+.010*np.sin(math.pi*np.asarray(s, float))), off=.0120, prof=lambda s, t, th, h: .007*(1-t), res=.0013, rq=1, rim=(.0052,.0017), relief=line)
    t_ = np.radians(np.array([92.])); h_ = np.array([HK-.010]); medal("무릎원반", LL.pt(h_, t_, Eb(h_, t_)+.0268)[0], LL.d(h_, t_)[0], .040)
    # 허벅지: 위 판이 아래 판을 덮는 겹판 셋과 뒤로 둘러 맨 가죽끈
    for i, (z0, z1, o_) in enumerate(((.720, .686, .0076), (.699, .660, .0062), (.673, .631, .0050))): plate(f"허벅지{i}L", LL, Eb, (-66+2*i, 112-3*i), (lambda s, z0=z0: hL(z0)-.006*np.sin(math.pi*np.asarray(s, float)), lambda s, z1=z1: hL(z1)+.007*np.sin(math.pi*np.asarray(s, float))), off=o_, prof=lambda s, t, th, h: .0036*t**2, res=.0013, rq=1, thick=.0032, rim=(.0052,.0018), relief=lambda U, v, S_, T_, de: line(U, v, S_, T_, de)+.0016*np.exp(-np.abs(U-.012)/.0040)*ss(.004, .012, de), corner=.008, riv=[("s0",.0110,.026,.0023),("s1",.0110,.026,.0023)])
    for i, z in enumerate((.703, .652)): plate(f"허벅지끈{i}L", LL, Eb, (96, 300), (lambda s, z=z: hL(z)-.0085+.0014*np.sin(np.asarray(s, float)*17+i), lambda s, z=z: hL(z)+.0085+.0014*np.sin(np.asarray(s, float)*15+i)), off=.0074-.0018*i, res=.0013, rq=1, thick=.0036, rim=None, relief=lambda U, v, S_, T_, de: .0008*(vnz(np.stack([U*90, v*60, U*0], -1), 1., 27)-.5)+.0009*((np.abs(np.abs(v-.0085)-.0060) < .0007) & ((U/.0052) % 1 < .6)), corner=0, mat="벨트가죽", hem=.004)
    # 정강이: 뒤판, 앞판(세로 골조 + 가로 띠)
    g0, g1 = HK+.074, hL(.175); keel = lambda s, t, th, h: .0060*np.exp(-np.abs(th)/.10)*ss(0, .1, t)+.007*(1-t)**3+.006*t**4
    def grel(U, v, S_, T_, de):
        Hl = v.max(); a = np.abs(U); w = np.interp(v, [0, Hl], [1., .72]); Z = groove(de-.0100, .0012, .0011); on = ss(.018, .022, v)*ss(.018, .022, Hl-v)
        Z += up(a-.0105*w, .0026, .0007)*on; Z += up(np.abs(a-.0370*w)-.0062*w, .0022, .0007)*on; Z -= .0018*(1-ss(-.0005, .0005, np.abs(a-.0205*w)-.0058*w))*on; Z += groove(a-.0560*w, .0013, .0013)*on
        for c in (.14, .44, .74): Z = np.maximum(Z, up(np.maximum(np.abs(v-Hl*c)-.0062, a-.0470*w), .0036, .0007)+.0013*np.exp(-np.clip(np.hypot(a-.0400*w, v-Hl*c)/.0026, 0, 9)**4))
        return Z
    plate("정강이뒤L", LL, Eb, (82, 278), (g0+.010, g1), off=.0100, prof=lambda s, t, th, h: .007*(1-t)**3+.005*t**4, res=.0016, rq=1, rim=(.0050,.0016), relief=line, riv=[("t0",.011,.05,.0022)])
    plate("정강이L", LL, Eb, (-97, 97), (lambda s: g0+.006-.012*np.exp(-((np.asarray(s, float)-.5)/.16)**2), g1+.010), off=.0140, prof=keel, res=.0012, rq=1, thick=.0038, rim=(.0062,.0021), relief=grel, riv=[("s0",.0150,.052,.0024),("s1",.0150,.052,.0024)])
    plate("발목판L", LL, Eb, (-112, 112), (hL(.200), lambda s: hL(.118)+.014*np.sin(math.pi*np.asarray(s, float))), off=.0150, prof=lambda s, t, th, h: .016*t**2, res=.0013, rq=1, rim=(.0056,.0018), relief=line, riv=[("t0",.0120,.05,.0022)])
    move(foot, WF)
# ---- 발: 리벳 박힌 겹판 부츠 ----
a_, b_ = JJ["ankle"], JJ["ball"]; dr = un1((b_-a_)*[1, 1, 0]); hl = np.array([a_[0], a_[1], FLOOR+.006])-dr*.062; FT = .292; GR0 = FLOOR-.026
SF = 1.12; H1 = np.array([.176, -.012, 0.]); D1 = un1(np.array([.095, -.32, 0.])); A0 = math.atan2(D1[1], D1[0])-math.atan2(dr[1], dr[0]); RF = np.array([[math.cos(A0), -math.sin(A0), 0], [math.sin(A0), math.cos(A0), 0], [0, 0, 1]]); WF = lambda p: (np.asarray(p, float)-[hl[0], hl[1], GR0]) @ RF.T*SF+H1
def foot():
    toe = hl+dr*FT; LF = Limb([hl, toe], A=(0,0,1), B=(1,0,0), sm=0); ft = part(lambda v, r: (v[:, 0] > .02) & (v[:, 2] < FLOOR+.135), 2); EF0 = Env(LF, [ft], .012, .272, rmax=.13, sm=(5,5))
    def EF(h, t): x = np.clip(h, 0, FT); q = np.minimum(EF0(np.clip(x, .02, .262), t), .098)+.0095; e = np.clip((x-(FT-.085))/.085, 0, 1); b = np.clip((.045-x)/.045, 0, 1); b2 = np.clip((.026-x)/.026, 0, 1); q = np.maximum(q, .034); return q*np.sqrt(np.maximum(1-e**2.3, 1e-5))*(1-.14*b**2)*np.sqrt(np.maximum(1-b2**2.6, 1e-3))
    bead = lambda d, w=.0044, h=.0014: h*np.clip(1-np.abs(2*d/w-1)**3.2, 0, 1)*(d < w)-.0005*np.exp(-((d-w-.0009)/.0006)**2)
    def toecap(U, v, S_, T_, de):                        # 앞코: 가운데 능선과 겹쳐 내려가는 마디판
        q = v-.012+5.*np.minimum(np.abs(U), .05)**2; k = np.floor(q/.0185); f = q/.0185-k; on = (q > 0)*(k < 3); return bead(v)+on*(.0019*(1-f)**1.3-.0007*np.exp(-((1-f)*.0185/.0008)**2))+.0030*np.exp(-(np.abs(U)/.0034)**1.3)*ss(.004, .014, v)
    plate("발등천L", LF, EF, (-94, 94), (.002, .20), off=-.001, res=.002, rim=None, corner=0, mat="낡은가죽", thick=.002)
    plate("발끝L", LF, lambda h, t: (EF(np.minimum(h, FT-.012), t)*(1-.24*ss(.200, .288, h)*np.clip(np.cos(t), 0, 1)**2)+.0045)*np.sqrt(np.clip(1-np.clip((h-(FT-.022))/.02201, 0, 1)**2, 0, 1)), (-96, 96), (.196, FT-.00001), off=0., res=.0010, rq=1, tip=True, rim=None, corner=0, relief=toecap, thick=.003, riv=[("t0",.0095,.017,.0021)])
    cap = lambda h, t: np.minimum(EF(h, t), np.interp(h, [.085, .110, .140, .175, .20], [.062, .064, .064, .070, .10]))
    for i, h in enumerate((.178, .160, .142, .124, .106)): plate(f"발겹판{i}L", LF, cap, (-90, 90), (h-.004, lambda s, h=h: h+.022+.006*np.sin(math.pi*np.asarray(s, float))), off=.0035+.0011*i, prof=lambda s, t, th, h: .0050*t, res=.0012, rq=1, thick=.0026, rim=None, corner=.004, relief=lambda U, v, S_, T_, de: bead(v[-1:]-v), riv=[("t1",.0085,.017,.0019)])
    plate("뒤꿈치L", LF, EF, (-100, 100), (.0006, lambda s: .092+.010*np.sin(math.pi*np.asarray(s, float))), off=.0062, res=.0014, rq=1, rim=None, corner=0, relief=lambda U, v, S_, T_, de: bead(v[-1:]-v), riv=[("t1",.0100,.022,.0020)])
    n = 96; hh = FT*(.5-.5*np.cos(np.linspace(0, math.pi, n+2)))[1:-1]; lat = np.cross(dr, [0, 0, 1]); mid_ = np.clip(hh, .030, FT-.060); L_, R_ = [np.abs((LF.pt(mid_, np.full(n, rad(s_*86)), EF(mid_, np.full(n, rad(s_*86)))+.0065)-hl)@lat) for s_ in (1, -1)]; sg = [np.sign((LF.pt(mid_[40:41], np.array([rad(s_*88)]), np.array([.05]))-hl)[0]@lat) for s_ in (1, -1)]
    end = np.sqrt(np.clip(1-np.clip((.034-hh)/.034, 0, 1)**2.5, 0, 1))*np.sqrt(np.clip(1-np.clip((hh-(FT-.074))/.074, 0, 1)**2.4, 0, 1)); L_, R_ = [bl(w_[:, None], 0, 12)[:, 0]*end for w_ in (L_, R_)]; arch = ss(.080, .100, hh)*ss(.150, .122, hh)
    zt, zb = FLOOR+.0085, FLOOR-.026+.0100*arch; rw = [(-.0030, zt), (-.0006, zt-.0004), (.0012, zt-.0022), (.0014, zt-.0052), (.0004, zt-.0070), (-.0016, zt-.0084), (-.0018, zt-.0110), (-.0016, None), (-.0030, None), (-.0056, None)]; dz = {7: .0050, 8: .0012, 9: 0.}; V2, N_ = [], 2*n
    for k_, (o_, z_) in enumerate(rw):
        x_ = hl+dr*(hh+o_*np.sign(hh-FT/2)*(1-end)**.5)[:, None]; zz = np.full(n, z_) if z_ is not None else np.minimum(zb+dz[k_], zt-.0115); a1, b1 = [x_+lat*(np.maximum(w_+o_*np.minimum(end*3, 1), .0002)*q_)[:, None] for w_, q_ in ((L_, sg[0]), (R_, sg[1]))]; a1[:, 2] = zz; b1[:, 2] = zz; V2.append(np.vstack([a1, b1[::-1]]))
    m_ = len(rw); idx = np.arange(m_*N_).reshape(m_, N_); F2 = [np.stack([idx[k_], np.roll(idx[k_], -1), np.roll(idx[k_+1], -1), idx[k_+1]], -1) for k_ in range(m_-1)]; F2 += [np.stack([idx[k_, :n-1], idx[k_, 1:n], idx[k_, ::-1][1:n], idx[k_, ::-1][:n-1]], -1) for k_ in (0, m_-1)]; F2[-2] = F2[-2][:, ::-1]; F2 = np.vstack(F2); V2 = np.vstack(V2); bm = bmesh.new(); vs = [bm.verts.new(p) for p in V2]; [bm.faces.new([vs[i_] for i_ in f_]) for f_ in F2]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new("t"); bm.to_mesh(me); bm.free(); f_ = np.empty(len(me.polygons)*4, np.int32); me.polygons.foreach_get("vertices", f_); cv = np.zeros(len(V2)); cv[5*N_:7*N_] = .8; cv[1*N_:3*N_] = -.5; flip(fast("밑창L", co(me), f_.reshape(-1, 4), "밑창가죽", rest=co(me), cav=cv))
    V3 = []                                              # 밑창 윗단을 감싸는 쇠테
    for o_, z_ in ((-.0030, .0042), (.0016, .0044), (.0040, .0032), (.0050, .0006), (.0050, -.0040), (.0044, -.0052), (.0044, -.0110), (.0050, -.0122), (.0048, -.0158), (.0030, -.0172), (-.0040, -.0172)):
        x_ = hl+dr*(hh+o_*np.sign(hh-FT/2)*(1-end)**.5)[:, None]; a1, b1 = [x_+lat*(np.maximum(w_+o_*np.minimum(end*3, 1), .0002)*q_)[:, None] for w_, q_ in ((L_, sg[0]), (R_, sg[1]))]; a1[:, 2] = b1[:, 2] = zt+z_; V3.append(np.vstack([a1, b1[::-1]]))
    V3 = np.vstack(V3); idx = np.arange(11*N_).reshape(11, N_); F3 = np.vstack([np.stack([idx[k_], np.roll(idx[k_], -1), np.roll(idx[k_+1], -1), idx[k_+1]], -1) for k_ in range(10)]); g_ = np.cross(V3[F3[:, 1]]-V3[F3[:, 0]], V3[F3[:, 3]]-V3[F3[:, 0]]); F3 = F3 if (g_*(V3[F3].mean(1)-V3.mean(0))).sum() > 0 else F3[:, ::-1]; c3 = np.zeros((11, N_)); c3[5:7] = .7; c3[2:5] = c3[7:9] = -.4; flip(fast("밑창테L", V3, F3, "판금", rest=V3, cav=c3.ravel(), trim=np.zeros(len(V3)), edge=np.zeros(len(V3))))
