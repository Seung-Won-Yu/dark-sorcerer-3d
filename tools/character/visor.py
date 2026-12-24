"""가면: 무광 강철. 눌러 내린 눈썹판, 깊은 눈구멍 속 불빛, 입 없이 턱판 이음선만 있는 독자 디자인"""
from parts import *
import mask as K
from mask import ZH, AX, eye
K.TILT = rad(16); K.EL_ = .0205; SM = 1.05; EYE = np.array([0., 0., 1.838])
def pd(a, z, pts):
    """앞에서 본 다각형까지의 거리(안쪽이 -)"""
    P = np.array(pts, float); Q = np.roll(P, -1, 0); d = np.full(a.shape, 9.); ins = np.zeros(a.shape, bool)
    for (x0, y0), (x1, y1) in zip(P, Q):
        ex, ey = x1-x0, y1-y0; t = np.clip(((a-x0)*ex+(z-y0)*ey)/(ex*ex+ey*ey+1e-12), 0, 1); d = np.minimum(d, np.hypot(a-x0-ex*t, z-y0-ey*t)); c = (y0 > z) != (y1 > z); ins ^= c & (a < (x1-x0)*(z-y0)/np.where(y1 == y0, 1e-9, y1-y0)+x0)
    return np.where(ins, -d, d)
def rnd(P, n=3):
    """모서리를 둥글린 다각형"""
    P = np.array(P, float)
    for _ in range(n): Q = np.roll(P, -1, 0); P = np.stack([P*.93+Q*.07, P*.07+Q*.93], 1).reshape(-1, 2)
    return P
def lay(d, h, gap=.0016, line=.0036):
    """겹친 판 한 장: 깎인 모서리, 판 밑의 어두운 틈, 가장자리를 따라 새긴 줄"""
    return h*(1-ss(-.0004, .0004, d))-.0009*np.exp(np.minimum(d, 0)/.0009)*(d < 0)-gap*np.exp(-((d-.0009)/.0007)**2)+(groove(d+line, .0007, .0007) if line else 0)
BROW = rnd([(-.0040,1.5640),(.0085,1.5655),(.0330,1.5745),(.0560,1.5835),(.0950,1.5960),(.0950,1.6330),(.0480,1.6190),(.0200,1.6030),(-.0040,1.6000)], 1)
NOSE_ = rnd([(-.0120,1.6700),(.0120,1.6700),(.0078,1.5950),(.0062,1.5760),(.0112,1.5230),(0,1.5090),(-.0112,1.5230),(-.0062,1.5760),(-.0078,1.5950),(-.0120,1.6700)], 1)
CHEEK = rnd([(.0135,1.5510),(.0320,1.5525),(.0560,1.5620),(.0950,1.5760),(.0950,1.4400),(.0230,1.4400)], 1)
CHIN = rnd([(-.0110,1.4400),(.0110,1.4400),(.0155,1.4830),(0,1.5010),(-.0155,1.4830)], 1)
def helm():
    tr = K.head_tree(); F0 = K.face_table(tr); F0 = K.Table(F0, bl(bl(F0.a, 0, 34), 1, 34, True)); OFF, T0 = .0058, rad(80); TW = lambda T: 80-13*np.clip((T-.62)/.38, 0, 1)**2-17*np.clip((.45-T)/.45, 0, 1)**1.7; zlo = lambda th: 1.4625+.036*np.clip(np.abs(th)/T0, 0, 1)**2.2; zhi = lambda th: 1.664-.010*np.clip(np.abs(th)/T0, 0, 1)**2
    def FT_(h, t): z = ZH+h; return F0(h, t)*(1-.20*ss(1.552, 1.468, z)*np.sin(t)**2)+.0060*ss(1.505, 1.470, z)*np.exp(-(t/.26)**2)      # 아래로 갈수록 좁아지는 턱, 앞으로 나온 턱끝
    def relief(U, v, S_, T_, de):
        TH = (2*S_-1)*np.radians(TW(T_)); q0 = (2*S_-1)*T0; z = zlo(q0)+(zhi(q0)-zlo(q0))*T_; X = (FT_(z-ZH, TH)+OFF)*np.sin(TH); a = np.abs(X); d, x, y = eye(X, z); far = ss(.0004, .0030, d); wob = .0004*(vnz(np.stack([X*150, z*150, X*0], -1), 1., 9)-.5)
        Z = -.0185*(1-ss(-.0012, .0002, d))-.0034*np.exp(-(np.maximum(d, 0)/.0065)**2)+.0010*np.exp(-((d-.0014)/.0008)**2)                 # 깊은 눈구멍
        Z += -.0034*ss(.0300, .0200, a)*ss(1.550, 1.540, z)                                                                       # 볼판 사이의 움푹한 골
        dc = pd(a, z, CHIN)+wob; Z += lay(dc, .0026, .0016, 0)+(.0034*np.clip(1-a/.0125, 0, 1))*(dc < 0)                                            # 가운데가 날 선 턱판
        dk = pd(a, z, CHEEK)+wob; Z += (lay(dk, .0036, .0016, 0)+.0024*np.exp(-(np.clip(a-.0165-.0856*np.clip(1.551-z, 0, .12), 0, 1)/.0060)**2)*(dk < 0))*far      # 볼판: 안쪽 모서리가 들린다
        k = np.array([.050, .021]); k /= np.linalg.norm(k); w = -(a-.022)*k[1]+(z-1.5375)*k[0]; Z += .0046*np.clip(1-np.abs(w)/np.where(w > 0, .0130, .0340), 0, 1)*(1-ss(-.0050, -.0002, dk))*ss(.012, .034, a)      # 꺾인 광대 능선
        vent = np.full(a.shape, 9.)
        for i in range(4): c, sn = math.cos(-.52), math.sin(-.52); px, pz = a-(.0570-.0022*i), z-(1.5265-.0088*i); vent = np.minimum(vent, box(px*c+pz*sn, -px*sn+pz*c, .0098-.0012*i, .0013, .0012))
        Z += -.0095*(1-ss(-.0007, .0003, vent))+.0008*np.exp(-((vent-.0013)/.0007)**2)                                                    # 볼의 숨구멍 넷
        db = pd(a, z, BROW)+wob; low = 1.5665+.405*np.clip(a-.0085, 0, .1); hb = .0030+.0062*np.exp(-np.clip(z-low, 0, 1)/.0105); Z = Z*(db > 0)+np.where(db > 0, 0, 0*Z)+lay(db, 0, 0.)+hb*(1-ss(-.0005, .0005, db))-.0016*np.exp(-((db-.0009)/.0007)**2)*(z > low+.012)      # 눈 위로 튀어나온 눈썹판
        dn = pd(a, z, NOSE_)+wob*.5; wn = np.interp(z, [1.509, 1.523, 1.576, 1.595, 1.67], [.001, .0112, .0062, .0078, .012]); q_ = np.clip((1.578-z)/.055, 0, 1); kl = np.clip(1-a/wn, 0, 1); r0 = FT_(z-ZH, np.zeros_like(z)); rb = float(FT_(np.array([1.578-ZH]), np.zeros(1))[0]); hn = np.where(z > 1.578, .0060+.0050*kl, np.maximum(.0022+(rb+.0110+.0040*q_-.0022-r0)*kl, .0022+.0040*kl))*ss(1.5085, 1.5235, z); Z = np.where(dn < .0004, np.maximum(Z*0, 0)+hn*(1-ss(-.0005, .0005, dn))-.0009*np.exp(np.minimum(dn, 0)/.0009), Z)-.0014*np.exp(-((dn-.0010)/.0007)**2)      # 이마에서 코끝까지 내려오는 날
        # 왼쪽 눈썹판과 볼판을 함께 가른 칼자국: 굵기와 깊이가 고르지 않다
        for (x0, z0), (x1, z1), w_, dp in (((.024, 1.640), (.058, 1.508), .0013, .0030), ((-.052, 1.556), (-.029, 1.500), .0007, .0011), ((-.062, 1.618), (-.036, 1.598), .0008, .0013), ((.010, 1.482), (.034, 1.494), .0006, .0009)):
            L_ = math.hypot(x1-x0, z1-z0); ux, uz = (x1-x0)/L_, (z1-z0)/L_; al = (X-x0)*ux+(z-z0)*uz; nz = vnz(np.stack([al*170, al*0+w_*9e3, al*0], -1), 1., 4); ac = (X-x0)*-uz+(z-z0)*ux+.0022*(vnz(np.stack([al*45, al*0+dp*4e3, al*0], -1), 1., 3)-.5); w2 = w_*(.45+1.1*nz); e_ = np.clip(np.sin(math.pi*np.clip(al/L_, 0, 1)), 0, 1)**.5*far; Z += -dp*(.4+.9*nz)*e_*np.exp(-(ac/w2)**2)+dp*.16*e_*np.exp(-((np.abs(ac)-w2*1.8)/(w2*.7))**2)
        for x0, z0, r_, dp in ((.030, 1.606, .0085, .0011), (-.047, 1.530, .0100, .0012), (-.020, 1.619, .0060, .0008), (.060, 1.548, .0070, .0009)): Z += -dp*np.exp(-(((X-x0)**2+(z-z0)**2)/r_**2))                 # 맞아서 찌그러진 자리
        Z += .0003*(vnz(np.stack([X*300, z*300, X*0], -1), 1., 6)-.5); return Z, dict(slit=np.maximum(1-ss(-.0018, -.0008, d), 1-ss(-.0011, -.0004, vent)))
    plate("마스크얼굴", AX, FT_, (lambda t: -TW(t), TW), (lambda s: zlo((2*s-1)*T0)-ZH, lambda s: zhi((2*s-1)*T0)-ZH), off=OFF, res=.00045, rq=1, thick=.0034, rim=None, relief=relief, corner=0, mat="가면쇠", mir=False, hem=.010)
    D_ = ITEMS["마스크얼굴"]; Px, Nx = D_["P"], D_["N"]
    for a_, z_, r_ in ((.0590, 1.6090, .0021), (.0400, 1.6035, .0019), (.0215, 1.5955, .0017), (.0205, 1.5410, .0016), (.0400, 1.5480, .0018), (.0630, 1.5585, .0021), (.0265, 1.4835, .0017), (.0450, 1.4900, .0019), (.0660, 1.5010, .0021)):
        for sg in (1, -1): i = np.unravel_index(np.argmin((Px[..., 0]-sg*a_)**2+(Px[..., 2]-z_)**2), Px.shape[:2]); RIV.append((Px[i], Nx[i], r_, False, "마스크얼굴"))
    # 눈: 안구·홍채·눈꺼풀. 위 눈꺼풀이 눈동자 윗부분을 덮어 내려다보는 시선
    P_ = ITEMS["마스크얼굴"]["P"].reshape(-1, 3); G_ = ITEMS["마스크얼굴"]["P"]
    for s in (1, -1):
        nx, nz = 190, 96; u, w = np.meshgrid(np.linspace(-.0225, .0225, nx), np.linspace(-.0105, .0085, nz)); ct, st_ = math.cos(K.TILT), math.sin(K.TILT); x = K.EX+u*ct-w*st_; z = K.EZ+u*st_+w*ct
        near = P_[np.hypot(np.abs(P_[:, 0])-K.EX, P_[:, 2]-(K.EZ-.0016)) < .0040]; yf = np.quantile(near[:, 1], .85)                     # 눈구멍 바닥의 깊이
        cx, cz, R0 = K.EX-.0008, K.EZ-.0016, .0116; yc = yf+R0-.0074; dx, dz = x-cx, z-cz; rr = np.hypot(dx, dz); ball = yc-np.sqrt(np.clip(R0**2-rr**2, 0, None)); ir = rr/.0060; ball -= .0007*np.exp(-(ir/1.05)**4)
        e = np.clip(np.abs(u+.0008)/.0128, 0, 1); hi = .0009*(1-e**2.4)-.0014*e-.0010*(u/.0128); lo = -.0056*(1-e**2.0)-.0014*e; d = np.maximum(w-hi, lo-w); R1 = R0+.0013; lid = yc-np.sqrt(np.clip(R1**2-np.minimum(rr, R1*.93)**2, 0, None))+np.clip(rr-R1*.93, 0, None)*.35; lid -= .0009*np.exp(-((d-.0010)/.0009)**2); lid -= .0004*np.exp(-((w-hi-.0040)/.0008)**2)*0; lid += .0007*np.exp(-((w-hi-.0036)/.0006)**2)      # 눈꺼풀 테와 주름
        y = np.where(d < 0, ball, lid); sk = np.clip(ss(-.00012, .00012, d), 0, 1); wet = np.exp(-(d/.0005)**2); idx = np.arange(nx*nz).reshape(nz, nx); f = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4); v = np.stack([s*x, y, z], -1).reshape(-1, 3); fast("눈"+"LR"[s < 0], v, f if s > 0 else f[:, ::-1], "눈동자", None, rest=v, cav=np.zeros(len(v)), iris=ir.ravel(), skin=sk.ravel(), wet=wet.ravel(), ang=(np.arctan2(dz, dx)/math.pi).ravel(), lidd=np.clip((hi-w)/.004, 0, 1).ravel())
    EH = Env(AX, [tr], -.075, .262, rmax=.2, nh=110, nt=160, gr=(1,1), sm=(2,3))
    def RC(h, t): an = np.abs(np.angle(np.exp(1j*t))); z = ZH+h; r = (EH(h, t)+.0040)*(1-.24*ss(rad(75), rad(120), an))*(1-.35*ss(.16, .25, h)); ins = ss(rad(84), rad(68), an)*ss(-.004, .004, z-zlo(np.minimum(an, T0))); return r*(1-ins)+np.minimum(r-.004, FT_(np.maximum(h, .005), t)-.0165)*ins
    tubeg("속두건", AX, RC, -.070, .235, .0020, "속쇠", lambda H, TH, r: mail(66, .0062, .0040, .0011)(H, TH, r), mir=False)
def make():
    import mats; mats.eyes(); K.face_table; tip = [0.]
    def W(p): p = np.asarray(p, float); return (p-[0, tip[0], K.EZ])*[SM*XS, SM, SM]+[0, NOSE, EYE[2]]
    def run(): helm(); tip[0] = float(ITEMS["마스크얼굴"]["P"][..., 1].min())
    move(run, W); print("INS 가면 턱", W([0, 0, 1.4625])[2].round(3), "위", W([0, 0, 1.664])[2].round(3), "볼 반폭", round(float(np.abs(ITEMS["마스크얼굴"]["P"][..., 0]).max()*SM), 3))
NOSE, XS = -.372, .87
