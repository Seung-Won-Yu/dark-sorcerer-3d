"""걷기·뛰기의 자세 계산(블렌더 뼈와 무관한 순수 계산). 제자리에서 걷고 바닥이 뒤로 흐른다.
한 주기 위상 p: 0 = 왼발 뒤꿈치가 닿는 순간, 0.5 = 오른발. 지팡이는 왼발과 함께 짚는다."""
import math, numpy as np
TAU = 2*math.pi; FPS = 30; MX = np.array([-1., 1, 1]); un = lambda v: v/np.linalg.norm(v, axis=-1, keepdims=True)
def rot(ax, d): a = math.radians(d); x, y, z = un(np.asarray(ax, float)); c, s = math.cos(a), math.sin(a); K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3)+s*K+(1-c)*K@K
X, Y, Z = np.eye(3); sm = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
def fr(d, p): d = un(np.asarray(d, float)); p = un(p-d*(p@d)); return np.stack([d, p, np.cross(d, p)], 1)
def hinge(d, s): d = un(np.asarray(d, float)); s = un(s-d*(s@d)); return np.stack([d, np.cross(s, d), s], 1)      # 굽는 축이 뒤집히지 않는 마디 방향
def spl(x, y, d0, d1):
    """양 끝 속도를 맞춘 3차 곡선"""
    x, y = np.array(x, float), np.array(y, float); n = len(x); h = np.diff(x); A = np.zeros((n, n)); r = np.zeros_like(y); A[0, 0] = A[-1, -1] = 1; r[0], r[-1] = d0, d1
    for i in range(1, n-1): A[i, i-1:i+2] = h[i], 2*(h[i-1]+h[i]), h[i-1]; r[i] = 3*(h[i]*(y[i]-y[i-1])/h[i-1]+h[i-1]*(y[i+1]-y[i])/h[i])
    m = np.linalg.solve(A, r)
    def f(t): i = int(np.clip(np.searchsorted(x, t)-1, 0, n-2)); s = (t-x[i])/h[i]; return (2*s**3-3*s**2+1)*y[i]+(s**3-2*s**2+s)*h[i]*m[i]+(-2*s**3+3*s**2)*y[i+1]+(s**3-s**2)*h[i]*m[i+1]
    return f
def slerp(A, B, w):
    R = A.T@B; a = math.acos(np.clip((np.trace(R)-1)/2, -1, 1)); ax = np.array([R[2, 1]-R[1, 2], R[0, 2]-R[2, 0], R[1, 0]-R[0, 1]]); return A if a < 1e-6 else A@rot(ax, math.degrees(a)*w)
BALL = .150                                              # 발목에서 앞볼까지: 여기서 발가락 쪽이 접힌다
class Body:
    """쉬는 자세의 관절과 밑창, 지팡이 정보. 모두 왼쪽 좌표"""
    def __init__(s, joint, sole, C0, U, W, L_bot):
        s.J = {k: (np.array(a, float), np.array(b, float)) for k, (a, b) in joint.items()}; s.HP, s.KN = s.J["Thigh"]; s.AN = s.J["Shin"][1]; s.SH, s.EL = s.J["UpperArm"]; s.WR = s.J["Forearm"][1]; s.C0, s.U, s.W, s.LB = C0, U, W, L_bot
        s.l1, s.l2 = np.linalg.norm(s.KN-s.HP), np.linalg.norm(s.AN-s.KN); s.a1, s.a2 = np.linalg.norm(s.EL-s.SH), np.linalg.norm(s.WR-s.EL); d = (s.J["Foot"][1]-s.AN)*[1, 1, 0]; s.fd = un(d); s.toe0 = math.degrees(math.atan2(s.fd[0], -s.fd[1])); s.lat = np.cross(s.fd, Z)*-1; s.sole = sole-s.AN; f = s.sole@s.fd; lo = s.sole[:, 2] < s.sole[:, 2].min()+.004; s.heel = f[lo].min(); s.toe = f[lo].max()
    def Rf(s, th, yaw): return rot(Z, yaw-s.toe0)@rot(np.cross(Z, s.fd), th)                # th>0: 뒤꿈치가 들린다
    def low(s, th, yaw, be=None):
        be = max(0., min(th, 55.)) if be is None else be; P = s.sole.copy(); k = P@s.fd-BALL; q = k > 0; a = math.radians(be); P[q] += (s.fd*(math.cos(a)-1)+Z*math.sin(a))*k[q, None]; ln = s.fd*BALL+Z*s.sole[:, 2].min(); return min((P@s.Rf(th, yaw).T)[:, 2].min(), (s.Rf(th, yaw)@ln)[2])
    def ankle(s, fx, yc, th, yaw):
        """발바닥을 평평히 놓았을 때 발목이 (fx, yc)인 발자국에서, 뒤꿈치나 앞코를 축으로 기운 발목 위치"""
        R0, R = s.Rf(0, yaw), s.Rf(th, yaw); pv = s.fd*(s.heel if th < 0 else BALL)+np.array([0, 0, s.sole[:, 2].min()]); A = np.array([fx, yc, 0.])+R0@pv-R@pv; A[2] = -s.low(th, yaw); return A
# ---- 걷기: 느리고 무겁게 ----
WQ = dict(y0=-.330, hr=46., hs=.30, he=1.9, hz=0.)
WL, WN, WS = 1.38, 40, .62                               # 한 주기 이동 거리(m), 프레임 수, 발이 닿아 있는 비율
toe = lambda s, t0: max(0., min(t0, 55.))*(1-float(sm(0, .26, s)))-9*math.sin(math.pi*float(np.clip((s-.45)/.55, 0, 1)))*0+10*float(sm(.55, .85, s))*(1-float(sm(.92, 1., s)))      # 발끝: 밀고 나면 펴지고, 닿기 전에 살짝 들린다
def foot_walk(b, p, c={}):
    fx, yaw, y0 = .108, 8., WQ["y0"]
    def st(p):
        th = -17*(1-sm(0, .115, p)) if p < .115 else 0. if p < WQ["hs"] else WQ["hr"]*((p-WQ["hs"])/(WS-WQ["hs"]))**WQ["he"]
        return b.ankle(fx, y0-.190+.0+WL*p, th, yaw), th
    p = p % 1
    if p <= WS: q = st(p); return (*q, yaw, max(0., min(q[1], 55.)))
    if "t0" not in c or "y" not in c:
        e = 1e-3; k = 1-WS; (A0, t0), (A_, t_), (A1, t1), (A2, _) = st(WS), st(WS-e), st(0), st(e); v0, v1 = (A0-A_)/e*k, (A2-A1)/e*k
        c["y"] = spl([0, .45, .84, 1], [A0[1], (A0[1]+A1[1])/2+.02, A1[1]-.030, A1[1]], v0[1]*.7, v1[1]*.8); c["z"] = spl([0, .22, .55, .86, 1], [A0[2], A0[2]+.012, .168, .155, A1[2]], v0[2]*.5, -.10); c["t0"] = t0; c["t"] = spl([0, .16, .52, .86, 1], [t0, t0+6, 8., -17., t1], (t0-t_)/e*k*.6, 6.)
    s = (p-WS)/(1-WS); t0 = c["t0"]; th = c["t"](s); A = np.array([fx+.012*math.sin(math.pi*s), c["y"](s), c["z"](s)]); A[2] = max(A[2], -b.low(th, yaw, toe(s, t0))+.016*math.sin(math.pi*s)**.7); return A, th, yaw, toe(s, t0)
def walk(b, p):
    c = lambda k, d=0.: math.cos(TAU*k*(p-d)); s = lambda k, d=0.: math.sin(TAU*k*(p-d)); hit = lambda q: math.exp(-((((p-q+.5) % 1)-.5)/.055)**2); st = hit(.075)+hit(.575)
    o = dict(feet=[foot_walk(b, p), foot_walk(b, p+.5)], hip=np.array([.024*s(1, .06), .010*c(2, .10), WQ["hz"]+.014*c(2, .32)]), pel=(2.6+.6*c(2, .1), -2.6*s(1, .09), -6.0*c(1, .015)), spine=(1.2, 1.4*s(1, .10), 0.), chest=(-1.2+1.1*st+.5*c(2, .2), 1.6*s(1, .12), 5.2*c(1, .055)), head=(-1.5+.4*st, .3*s(1, .15), .8*c(1, .10)), knee=.10, clav=(-1.0+1.6*st*.6, -1.0+1.6*st*.6))
    a = 3-14*c(1, .045); e = 15+9*sm(-12, 17, a)+3*c(1, .16); o["armL"] = dict(sw=a, ab=13.5, fl=e, tw=10., hand=(-6*s(1, .12), 0.))
    q = (p+.025) % 1; T = .50; y0 = -.640; k = 1-T                                     # 지팡이: 짚는 동안 끝이 바닥과 같이 뒤로 간다
    if q <= T: tip = np.array([-.452, y0+WL*q, 0.])
    else: x = (q-T)/k; f = spl([0, .5, .88, 1], [y0+WL*T, y0+WL*T*.46, y0-.030, y0], WL*k*.8, WL*k*.7); tip = np.array([-.452-.030*math.sin(math.pi*x), f(x), .085*math.sin(math.pi*x)**1.2])
    gy = -.400-.062*math.cos(TAU*(q-.02)); o["staff"] = ("tip", tip, np.array([-.425-.012*math.cos(TAU*q), gy])); return o
# ---- 뛰기: 낮고 긴 돌진 ----
RQ = dict(y0=-.280, hr=55., he=1.2, hz=-.015)
RL, RN_, RT = 2.56, 22, .31
def foot_run(b, p, c={}):
    fx, yaw, y0 = .078, 5., RQ["y0"]      # 앞코 모서리가 바닥에 닿지 않게 1.8mm 띄운다
    def st(p): th = -9*(1-sm(0, .05, p)) if p < .05 else 0. if p < .10 else RQ["hr"]*((p-.10)/(RT-.10))**RQ["he"]; return b.ankle(fx, y0-.13+RL*p, th, yaw), th
    p = p % 1
    if p <= RT: q = st(p); return (q[0]+np.array([0, 0, .0018]), q[1], yaw, max(0., min(q[1], 55.)))
    if "t0" not in c:
        e = 1e-3; k = 1-RT; (A0, t0), (A_, t_), (A1, t1), (A2, _) = st(RT), st(RT-e), st(0), st(e); v0, v1 = (A0-A_)/e*k, (A2-A1)/e*k; hy = -.187
        c["y"] = spl([0, .22, .46, .70, .90, 1], [A0[1], hy+.53, hy+.17, hy-.29, A1[1]-.055, A1[1]], v0[1]*.55, v1[1]*.55); c["z"] = spl([0, .22, .46, .70, .90, 1], [A0[2], .425, .500, .400, .205, A1[2]], v0[2]*.7, -.35); c["t"] = spl([0, .22, .46, .70, .90, 1], [t0, t0+26, 76., 24., -10., t1], (t0-t_)/e*k*.5, 0.); c["t0"] = t0
    s = (p-RT)/(1-RT); t0 = c["t0"]; th = c["t"](s); A = np.array([fx, c["y"](s), c["z"](s)]); A[2] = max(A[2], -b.low(th, yaw, toe(s, t0))+.014*math.sin(math.pi*s)); return A, th, yaw, toe(s, t0)
def run(b, p):
    c = lambda k, d=0.: math.cos(TAU*k*(p-d)); s = lambda k, d=0.: math.sin(TAU*k*(p-d)); hit = lambda q: math.exp(-((((p-q+.5) % 1)-.5)/.06)**2); st = hit(.10)+hit(.60)
    o = dict(feet=[foot_run(b, p), foot_run(b, p+.5)], hip=np.array([.012*s(1, .03), 0., RQ["hz"]-.034*c(2, .150)]), pel=(9.+1.5*c(2, .30), -3.4*s(1, .06), -9.5*c(1, .02)), spine=(6., 1.8*s(1, .08), 0.), chest=(16.5+2.2*st, 2.4*s(1, .10), 10.5*c(1, .045)), head=(6.+1.2*st, .6*s(1, .12), 1.8*c(1, .08)), knee=.06, clav=(2.+2*c(1, .5), 1.))
    a = -15-33*c(1, .035); e = 64+16*sm(-45, 18, a)+5*c(1, .2); o["armL"] = dict(sw=a, ab=13., fl=e, tw=22., hand=(-4*s(1, .1), 0.))
    w = c(1, .05); u = un(np.array([.170, -.955, .200+.055*c(2, .22)+.030*w])); o["staff"] = ("axis", u, np.array([-.400-.010*w, -.205-.085*w, 1.010+.018*c(2, .28)])); return o
# ---- 섞기와 관절 풀기 ----
def staffpose(b, S):
    """지팡이 (방향, 손 위치)"""
    if S[0] == "tip": t, g = S[1], S[2]; d = np.r_[g-t[:2], 0]; d[2] = math.sqrt(b.LB**2-d[0]**2-d[1]**2); return un(d), t+d
    return S[1], S[2]
def mix(b, A, B, w):
    if w <= 0: A["st"] = staffpose(b, A["staff"]); return A
    if w >= 1: B["st"] = staffpose(b, B["staff"]); return B
    L = lambda x, y: tuple(L(i, j) for i, j in zip(x, y)) if isinstance(x, tuple) else x*(1-w)+y*w; o = {k: L(A[k], B[k]) for k in ("hip", "pel", "spine", "chest", "head", "knee", "clav")}; o["armL"] = {k: L(A["armL"][k], B["armL"][k]) for k in A["armL"]}; o["feet"] = []
    for f, g in zip(A["feet"], B["feet"]): P, th, yw, be = (f[i]*(1-w)+g[i]*w for i in range(4)); P[2] = max(P[2], -b.low(th, yw, be)); o["feet"].append((P, th, yw, be))
    (u0, g0), (u1, g1) = staffpose(b, A["staff"]), staffpose(b, B["staff"]); a = math.acos(np.clip(u0@u1, -1, 1)); u = un(rot(np.cross(u0, u1), math.degrees(a)*w)@u0); g = g0*(1-w)+g1*w+np.array([-.05, 0, .03])*math.sin(math.pi*w); z = g[2]-b.LB*u[2]; g[2] += max(0, .02*math.sin(math.pi*w)-z); o["st"] = (u, g); return o
def ik(a, c, l1, l2, pole):
    d = c-a; L = np.linalg.norm(d); m = min(L, (l1+l2)*.9995); d = d/L; x = (l1*l1-l2*l2+m*m)/(2*m); h = math.sqrt(max(l1*l1-x*x, 0)); q = un(pole-d*(pole@d)); return a+d*x+q*h, a+d*m
def hipmax(b, o):
    """두 다리가 닿는 범위에서 골반이 올라갈 수 있는 높이"""
    Rp = rot(Z, o["pel"][2])@rot(Y, o["pel"][1])@rot(X, o["pel"][0]); c = b.J["Hips"][0]; r = 9
    for s, (A, th, yw, _) in zip((1, -1), o["feet"]): m = np.array([s, 1, 1]); H = c+Rp@(b.HP*m-c)+np.array([o["hip"][0], o["hip"][1], 0]); d = H-A*m; r = min(r, A[2]+math.sqrt(max(((b.l1+b.l2)*.9945)**2-d[0]**2-d[1]**2, .05))-H[2])
    return r
def solve(b, o, dz):
    """뼈마다 (회전, 이동): 쉬는 자세의 점 x가 R x + t 로 간다"""
    D = {}; m = {"L": np.array([1., 1, 1]), "R": MX}; E = lambda a: rot(Z, a[2])@rot(Y, a[1])@rot(X, a[0])
    def put(n, R, piv0, piv1): D[n] = (R, piv1-R@piv0)
    at = lambda n, x: D[n][0]@x+D[n][1]; h0 = b.J["Hips"][0]; put("Hips", E(o["pel"]), h0, h0+np.array([o["hip"][0], o["hip"][1], dz])); Rc = E(o["chest"]); Rs = slerp(D["Hips"][0], Rc, .5)@rot(X, o["spine"][0]*.3)
    p = b.J["Spine"][0]; put("Spine", Rs, p, at("Hips", p)); p = b.J["Chest"][0]; put("Chest", Rc, p, at("Spine", p)); Rh = E(o["head"]); p = b.J["Neck"][0]; put("Neck", slerp(Rc, Rh, .5), p, at("Chest", p)); p = b.J["Head"][0]; put("Head", Rh, p, at("Neck", p))
    for sd, k in (("L", 0), ("R", 1)): p = b.J["Shoulder"][0]*m[sd]; put("Shoulder."+sd, Rc@rot(Y, (-1 if sd == "L" else 1)*o["clav"][k]), p, at("Chest", p))
    # 다리
    for sd, (A, th, yw, _) in zip("LR", o["feet"]):
        q = m[sd]; F = np.diag(q); H = at("Hips", b.HP*q); A = A*q; Rf = F@b.Rf(th, yw)@F; pole = np.array([(math.sin(math.radians(yw))+o["knee"])*q[0], -1., .15]); K, A2 = ik(H, A, b.l1, b.l2, pole); p0 = b.fd*q
        sx = un(np.cross(K-H, pole)); s0 = un(np.cross((b.KN-b.HP)*q, p0)); put("Thigh."+sd, hinge(K-H, sx)@hinge((b.KN-b.HP)*q, s0).T, b.HP*q, H); put("Shin."+sd, hinge(A2-K, sx)@hinge((b.AN-b.KN)*q, s0).T, b.KN*q, K); put("Foot."+sd, Rf, b.AN*q, A2)
    # 왼팔: 어깨에서 흔들리고 팔꿈치가 조금 늦게 따라온다
    a = o["armL"]; Cz = rot(Z, o["chest"][2]*.75); S = at("Shoulder.L", b.SH); sw, ab = math.radians(a["sw"]), math.radians(a["ab"]); d = Cz@np.array([math.sin(ab), -math.sin(sw)*math.cos(ab), -math.cos(sw)*math.cos(ab)]); side = un(np.cross(d, Cz@np.array([.12, -1., 0.]))); side = side*np.sign(side[0]); free = "el" in a
    if free: side = rot(d, a["el"])@Cz@rot(X, -a["sw"])@rot(Y, -a["ab"])@un(np.array([1., .12, 0.]))      # 팔을 높이 들어도 굽는 축이 어긋나지 않는다
    f = rot(side, -a["fl"])@d; f = f if free or (f-d)@(Cz@np.array([0, -1., .2])) > 0 else rot(side, a["fl"])@d
    if o.get("rest", (0,))[0] > 0: w_, tg, pq = o["rest"]; e_, h_ = ik(S, np.asarray(tg, float), b.a1, b.a2, np.asarray(pq, float)); d = un(d*(1-w_)+un(e_-S)*w_); f = un(f*(1-w_)+un(h_-e_)*w_); side = un(-np.cross(d, f))      # 왼손을 정한 자리에 얹는다
    El = S+d*b.a1; bk = un(np.cross(side, d)); bk = bk if free else bk*np.sign(bk[1]); p0 = np.array([.05, 1., 0])
    Ru = fr(d, bk)@fr(b.EL-b.SH, p0).T; b2 = un(np.cross(side, f)); b2 = b2 if free else b2*np.sign(b2@(bk+np.array([0, .4, -.6]))); Rl = fr(f, b2)@fr(b.WR-b.EL, p0).T; Rl = rot(f, a["tw"]*.5)@Rl; put("UpperArm.L", Ru, b.SH, S); put("Forearm.L", Rl, b.EL, El); Wl = El+f*b.a2; put("Hand.L", rot(side, a["hand"][1])@rot(f, a["tw"]*.5)@rot(side, a["hand"][0])@Rl, b.WR, Wl)
    # 오른팔: 손은 지팡이에 붙고, 팔은 손을 따라간다
    u, g = o["st"]; S = at("Shoulder.R", b.SH*MX); C0, U0, W0 = b.C0*MX, b.U*MX, b.W*MX; El = S+np.array([-.05, .10, -.26]); pl = np.array(o.get("pole", (-.42, 1., -.25)))
    for _ in range(12): w = El-g; Rh_ = fr(u, w)@fr(U0, W0).T; W = g+Rh_@(b.WR*MX-C0); El, W2 = ik(S, W, b.a1, b.a2, pl)
    q0 = np.array([-.05, 1., 0]); sx = un(np.cross(El-S, W2-El)); s0 = np.array([1., .05, 0.]); D["_sx"] = float(sx[0]); sx = -sx; D["_ang"] = math.degrees(math.acos(np.clip(abs(un(W2-El)@u), 0, 1))); Ru = hinge(El-S, sx)@hinge((b.EL-b.SH)*MX, s0).T; Rl = hinge(W2-El, sx)@hinge((b.WR-b.EL)*MX, s0).T; ax = un(W2-El); Q = Rh_@Rl.T; tw = 2*math.degrees(math.atan2(np.array([Q[2, 1]-Q[1, 2], Q[0, 2]-Q[2, 0], Q[1, 0]-Q[0, 1]])@ax, 1+np.trace(Q))); Rl = rot(ax, np.clip(tw, -110, 110)*.55)@Rl
    put("UpperArm.R", Ru, b.SH*MX, S); put("Forearm.R", Rl, b.EL*MX, El); put("Hand.R", Rh_, b.WR*MX, W2); D["_gap"] = float(np.linalg.norm(W-W2)); return D
def smoothmin(z, lim, loop):
    z = np.minimum(z, lim)
    for _ in range(4): a, c = (np.roll(z, 1), np.roll(z, -1)) if loop else (np.r_[z[0], z[:-1]], np.r_[z[1:], z[-1]]); z = np.minimum(z, (a+c+2*z)/4)
    return z
def clip(b, kind):
    """프레임마다의 뼈 변환과 이동 거리. kind: 걷기 | 뛰기 | 이어서"""
    import acts
    if kind in acts.KN: return acts.clip(b, kind)
    if kind == "걷기": ph = np.arange(WN)/WN; w = np.zeros(WN)
    elif kind == "뛰기": ph = np.arange(RN_)/RN_; w = np.ones(RN_)
    else:
        n = 4*WN+34+6*RN_; w = sm(4*WN-6, 4*WN+30, np.arange(n)); r = (1-w)/WN+w/RN_; ph = np.r_[0, np.cumsum(r)[:-1]]
    O = [mix(b, walk(b, p), run(b, p), q) for p, q in zip(ph, w)]; z = smoothmin(np.array([o["hip"][2] for o in O]), np.array([hipmax(b, o) for o in O]), kind != "이어서"); F = [solve(b, o, h) for o, h in zip(O, z)]
    st = np.gradient(ph) if kind == "이어서" else np.full(len(ph), 1/len(ph)); v = st*((1-w)*WL+w*RL); return dict(D=F, ph=ph, w=w, z=z, dist=np.r_[0, np.cumsum(v)[:-1]], v=v*FPS, O=O)
