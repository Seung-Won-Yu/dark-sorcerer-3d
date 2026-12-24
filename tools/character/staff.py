"""지팡이와 쥐는 손. 가슴의 팔각별과 같은 여덟 갈래 발톱이 불씨를 움켜쥔 모양(고유 디자인). 손가락 뼈 없이 마디마다 돌린 손 모양을 만든다."""
import re; from parts import *
RS_, TOPS, BOT = .0155, .93, -1.16                       # 손잡이 반지름, 손 위 길이, 손 아래 길이
J = {n[4:]: WH(BZ[n]) for n in BZ.files if n.startswith("J_f_")}; FN = ("index", "middle", "ring", "pinky")
KN = np.mean([J[k][0] for k in FN], 0); U = un1(J["index"][0]-J["pinky"][0]); W_ = pw-KN; W_ = un1(W_-U*(W_@U)); N_ = np.cross(U, W_); N_ = un1(N_*np.sign(N_@(np.mean([J[k][2] for k in FN], 0)-KN))); C0 = KN+N_*.0300+W_*.0090      # U 지팡이 위쪽, W_ 손목 쪽, N_ 손바닥 쪽 (왼손 좌표)
E3 = np.stack([N_, W_, U], 1); loc = lambda p: (np.asarray(p, float)-C0)@E3; glo = lambda q: np.asarray(q, float)@E3.T+C0
def step2(a, l, rho, sgn):
    """점 a에서 거리 l, 원점에서 거리 rho인 점(도는 방향 sgn)"""
    d = np.linalg.norm(a); l = np.clip(l, abs(d-rho)+1e-5, d+rho-1e-5); x = (d*d+l*l-rho*rho)/(2*d); h = math.sqrt(max(l*l-x*x, 0)); e = -a/d; p = np.array([-e[1], e[0]]); c = [a+e*x+p*h*s for s in (1, -1)]; ang = [math.remainder(math.atan2(q[1], q[0])-math.atan2(a[1], a[0]), 2*math.pi)*sgn for q in c]; return c[int(np.argmax(ang))]
def grip_joints(r):
    out = {}
    for k in FN:
        q = loc(J[k]); L = np.linalg.norm(np.diff(J[k], axis=0), axis=1); P = [q[0]]; sg = np.sign(q[0][0]*(-1)-q[0][1]*0) or 1.
        a0 = math.atan2(q[0][1], q[0][0]); sg = 1. if math.remainder(math.atan2(-1., 0.)-a0, 2*math.pi) > 0 else -1.
        for m in range(3): b = step2(P[-1][:2], L[m], r+(.0125, .0112, .0100)[m], sg); P.append(np.r_[b, q[0][2]*(1-.03*(m+1))])
        out[k] = glo(np.array(P)); SG = sg
    q = loc(J["thumb"]); L = np.linalg.norm(np.diff(J["thumb"], axis=0), axis=1); ix = loc(J["index"])[0, 2]; P = [q[0]]
    for m in range(3): z = ix+(.0100, .0085, .0010)[m]; dz = z-P[-1][2]; b = step2(P[-1][:2], math.sqrt(max(L[m]**2-dz*dz, 1e-6)), r+(.0215, .0262, .0298)[m], -SG); P.append(np.r_[b, z])
    out["thumb"] = glo(np.array(P)); return out
def segs(G):
    T_ = {}
    for k in J:
        ref = U if k != "thumb" else np.cross(un1(J[k][3]-J[k][1]), U)
        for m in range(3): a, b, c, d = J[k][m], J[k][m+1], G[k][m], G[k][m+1]; r0 = ref; r1 = ref if k != "thumb" else np.cross(un1(G[k][3]-G[k][1]), U); r0 = r0 if np.linalg.norm(np.cross(b-a, r0)) > 1e-4 else W_; R = frame(d-c, r1)@frame(b-a, r0).T; T_[(k, m)] = (R, c-R@a)
    return T_
SEG = {"쥐기": segs(grip_joints(RS_)), "주먹": segs(grip_joints(.0065))}
def dseg(P, a, b): t = np.clip(((P-a)@(b-a))/((b-a)@(b-a)), 0, 1); return np.linalg.norm(P-a-(b-a)*t[:, None], axis=1)
def shift(name, P, kind):
    """손 부품(왼손 좌표 점 P)이 쥐는 모양에서 옮겨 갈 양"""
    T_ = SEG[kind]; m = re.match(r"손가락([a-z]+)(\d)", name)
    if m: R, t = T_[(m[1], int(m[2]))]; return P@R.T+t-P
    if not name.startswith("장갑"): return P*0
    D, Q = [], []
    for k in J:
        D.append(np.minimum(dseg(P, pw, J[k][0]+(pw-J[k][0])*.10), dseg(P, pw+(J[k][0]-pw)*.5, J[k][0]+(pw-J[k][0])*.10))); Q.append(P)
        for i in range(3): D.append(dseg(P, J[k][i], J[k][i+1])); R, t = T_[(k, i)]; Q.append(P@R.T+t)
    w = 1/(np.array(D)+.0012)**5; w /= w.sum(0); return (np.array(Q)*w[..., None]).sum(0)-P
# ---- 지팡이 ----
OR, UR, NR, WR_ = C0*MX, U*MX, N_*MX, W_*MX; pt = lambda s, r, th: OR+UR*np.asarray(s)[..., None]+(NR*np.cos(th)[..., None]+WR_*np.sin(th)[..., None])*np.asarray(r)[..., None]
def grid(name, P, mat, cav, closed=True):
    n, m = P.shape[:2]; j = np.arange(m if closed else m-1); f = np.array([(i*m+a, i*m+(a+1) % m, (i+1)*m+(a+1) % m, (i+1)*m+a) for i in range(n-1) for a in j]); c = P.mean(1, keepdims=True); Nn = np.cross(P[1:, :-1]-P[:-1, :-1], P[:-1, 1:]-P[:-1, :-1]); f = f if (Nn*(P-c)[:-1, :-1]).sum() < 0 else f[:, ::-1]
    a, b = np.meshgrid(np.arange(m)*.0016, np.arange(n)*.0025); v = P.reshape(-1, 3); fast(name, v, f, mat, np.stack([a, b], -1).reshape(-1, 2), rest=v, cav=np.broadcast_to(cav, (n, m)).ravel().copy(), trim=np.zeros(len(v)), edge=np.zeros(len(v)))
def rev(name, s, r, mat, m=48, rel=None):
    s = np.asarray(s, float); th = np.arange(m)*2*math.pi/m; S_, T_ = np.meshgrid(s, th, indexing="ij"); R_ = np.repeat(np.asarray(r, float)[:, None], m, 1); Z = rel(S_, T_) if rel else 0*S_; g = np.abs(bl(R_+Z, 0, 3)-(R_+Z)); cav = np.clip((bl(bl(R_+Z, 0, 3), 1, 3, True)-R_-Z)/.0006, -1, 1); grid(name, pt(S_, R_+Z, T_), mat, cav)
def prof(P, n=4):                                        # 꺾은선 윤곽을 촘촘하게
    P = np.array(P, float); return np.vstack([P[i]+(P[i+1]-P[i])*np.linspace(0, 1, n, endpoint=False)[:, None] for i in range(len(P)-1)]+[P[-1:]])
def ember():
    t = T("불씨"); p = t.attr("rest", "Vector"); n = t.noise(p, 55, 5, .7); v = t.mr(n, .42, .62); lw = t.n("LayerWeight"); lw.inputs[0].default_value = .4; c = t.mix(v, (.30,.012,.001), (1.,.22,.018)); t.set(Base_Color=(.02,.004,.002), Roughness=.16, Specular_IOR_Level=.6, Emission_Color=c, Emission_Strength=t.math("ADD", t.math("MULTIPLY", v, 7.), .5))
def make():
    DK = (.006,.006,.006); kit.m_plate("검은쇠", (.040,.041,.044), (.42,.42,.42), DK, r=(.26,.44), base2=(.060,.060,.062), worn2=(.60,.59,.57), brush=.6); ember(); tw = lambda s, a, b: ss(a, a+.02, s)*ss(b, b-.02, s)
    def fl(S_, T_): q = np.cos(6*(T_+S_*7.)); return -.0016*np.clip(.35-q, 0, 1.2)/1.35*(tw(S_, .175, .355)+tw(S_, -.60, -.175))
    rev("지팡이봉", np.arange(-1.08, .60, .0025), np.interp(np.arange(-1.08, .60, .0025), [-1.08, -.6, .6], [.0112, .0126, .0128]), "검은쇠", 54, fl)
    def wrap(S_, T_): x = np.mod(S_/.0165+T_/(2*math.pi), 1.); return .0011*np.clip(1-np.abs(2*x-1)**5, 0, 1)-.0005*(x < .06)+.00025*np.cos(2*math.pi*x*3)
    rev("지팡이손잡이", np.linspace(-.150, .150, 273), np.full(273, RS_-.0012), "벨트가죽", 72, wrap)
    bead = [(-.011, .0120), (-.010, .0160), (-.0065, .0172), (-.006, .0195), (-.003, .0212), (0, .0217), (.003, .0212), (.006, .0195), (.0065, .0172), (.010, .0160), (.011, .0120)]
    for i, (c, k) in enumerate(((-.158, 1.), (.158, 1.), (-.612, .92), (.368, .95), (.575, 1.05))): q = prof(bead, 3); rev(f"지팡이마디{i}", c+q[:, 0]*k, q[:, 1]*k, "검은쇠", 64, lambda S_, T_: .0007*np.cos(16*T_)*np.exp(-((S_-S_.mean())/.0028)**2))
    q = prof([(-1.160, .0008), (-1.150, .0045), (-1.120, .0088), (-1.118, .0112), (-1.112, .0128), (-1.106, .0112), (-1.104, .0126), (-1.060, .0146), (-1.056, .0172), (-1.050, .0182), (-1.044, .0172), (-1.040, .0118)], 5); rev("지팡이촉", q[:, 0], q[:, 1], "검은쇠", 56)
    q = prof([(.584, .0125), (.590, .0165), (.600, .0170), (.606, .0148), (.622, .0160), (.640, .0215), (.652, .0290), (.656, .0318), (.662, .0326), (.668, .0312), (.669, .0255), (.664, .0060)], 6); rev("지팡이받침", q[:, 0], q[:, 1], "검은쇠", 96, lambda S_, T_: .0016*np.cos(8*T_)*ss(.618, .650, S_)*ss(.664, .656, S_))
    # 여덟 갈래 발톱: 긴 넷은 모여 창끝이 되고, 짧은 넷은 밖으로 벌어진다
    for i in range(8):
        a = i*math.pi/4; K_ = [(.652, .0270), (.680, .0400), (.715, .0492), (.755, .0505), (.800, .0440), (.850, .0310), (.895, .0170), (TOPS, .0060)] if i % 2 == 0 else [(.652, .0270), (.676, .0410), (.705, .0520), (.738, .0580), (.765, .0640), (.790, .0760), (.808, .0930)]
        K_ = np.array(K_); x = np.linspace(0, 1, 60); xs = np.linspace(0, 1, len(K_)); c = np.stack([np.interp(x, xs, K_[:, 0]), np.interp(x, xs, K_[:, 1])], 1); c = np.stack([bl(np.r_[np.full(9, c[0, d])+np.arange(-9, 0)*(c[1, d]-c[0, d]), c[:, d], np.full(9, c[-1, d])+np.arange(1, 10)*(c[-1, d]-c[-2, d])][:, None], 0, 4)[9:-9, 0] for d in (0, 1)], 1); tg = un1(np.gradient(c, axis=0)); nr = np.stack([-tg[:, 1], tg[:, 0]], 1)
        wd = (.0108 if i % 2 == 0 else .0092)*(.72+.28*np.sin(math.pi*np.clip(x*1.25, 0, 1)))*(1-x**3.4)+.0004; dp = (.0074 if i % 2 == 0 else .0066)*(1-x**2.8)+.0004; ph = np.arange(20)*2*math.pi/20; sq = lambda v: np.sign(v)*np.abs(v)**1.35; o1 = sq(np.cos(ph))[None]*dp[:, None]; o2 = sq(np.sin(ph))[None]*wd[:, None]; s_, r_ = c[:, :1]+nr[:, :1]*o1, c[:, 1:]+nr[:, 1:]*o1; er, et = NR*math.cos(a)+WR_*math.sin(a), -NR*math.sin(a)+WR_*math.cos(a); P = OR+UR*s_[..., None]+er*r_[..., None]+et*o2[..., None]; grid(f"지팡이발톱{i}", P, "검은쇠", np.repeat((.35-1.1*np.abs(np.cos(ph))**4)[None], 60, 0))
    n, m = 96, 14; a, b = np.meshgrid(np.arange(n+1)*2*math.pi/n, np.arange(m)*2*math.pi/m, indexing="ij"); grid("지팡이고리", pt(.742+.0036*np.sin(b)*1.5, .0545+.0036*np.cos(b), a), "검은쇠", -.2)
    rng = np.random.default_rng(3); k = 9; s_ = np.array([.664, .690, .730, .772, .812, .846]); r_ = np.array([.010, .0235, .0285, .0250, .0150, .0006]); V_, F_ = [], []
    for i in range(6): th = np.arange(k)*2*math.pi/k+i*.35; V_.append(pt(np.full(k, s_[i])+rng.normal(0, .003, k)*(0 < i < 5), r_[i]*(1+rng.normal(0, .07, k)), th))
    V_ = np.vstack(V_); F_ = np.array([t for i in range(5) for j in range(k) for t in ((i*k+j, i*k+(j+1) % k, (i+1)*k+j), (i*k+(j+1) % k, (i+1)*k+(j+1) % k, (i+1)*k+j))]); c = V_.mean(0); g = np.cross(V_[F_[:, 1]]-V_[F_[:, 0]], V_[F_[:, 2]]-V_[F_[:, 0]]); F_ = F_ if (g*(V_[F_].mean(1)-c)).sum() > 0 else F_[:, ::-1]; V2 = V_[F_].reshape(-1, 3); fast("지팡이불씨", V2, np.arange(len(V2)).reshape(-1, 3), "불씨", None, rest=V2, cav=np.zeros(len(V2)))
