"""가면과 속두건: 실제 두상 표면에서 뽑은 얼굴 골격(이마·눈두덩·콧대·광대·턱) 위에 강철 면을 다듬는다. 입술은 다문 윤곽만 있다."""
from kit import *
ZH = 1.42; AX = Limb([(0, -.045, ZH), (0, -.045, ZH+.30)], sm=0)
NT = 1.5215                                                                 # 코끝 높이
EX, EZ, EL_, TILT = .0340, 1.5695, .0200, rad(13)                       # 눈 중심(좌우·높이), 반길이, 기울기
def head_tree(): v, f = BZ["v3"], BZ["f3"]; q = f[(v[:, 2] > 1.33)[f].all(1)]; q = q[(np.abs(v[:, 0]) < .125)[q].all(1)]; return BVHTree.FromPolygons(v.tolist(), q.tolist())
class Table(Env):
    def __init__(s, e, a): s.h, s.t, s.nt, s.a = e.h, e.t, e.nt, a
def face_table(tr):
    E = Env(AX, [tr], .005, .268, rmax=.2, nh=200, nt=480, gr=(0,0), sm=(1,1)); A = E.a.copy(); z = ZH+E.h[:, None]; an = np.angle(np.exp(1j*E.t)); zj = 1.469+.034*np.clip(np.abs(an)/rad(84), 0, 1)**2
    for j in range(E.nt): i = int(np.searchsorted(E.h+ZH, zj[j])); A[:i, j] = A[i, j]*(1-.55*np.clip((E.h[i]-E.h[:i])/.03, 0, 1)**2)      # 턱 밑은 안으로 말아 넣는다
    B = lambda n: bl(bl(A, 0, n), 1, n, True); A7, A13, A22, A70 = B(7), B(13), B(22), B(70); X = A22*np.sin(an)[None]; ax = np.abs(X); g = lambda x, y, sx, sy: np.exp(-(x/sx)**2-(y/sy)**2)
    wl = np.clip(1.5*g(X, z-1.500, .034, .018), 0, 1); wn = np.clip(1.4*g(X, z-1.553, .014, .025), 0, 1)*(1-wl); we = np.clip(1.6*g(ax-EX, z-EZ-.002, .024, .012), 0, 1); R = A22*(1-we)+A70*we; R = R*(1-wl)+(A70*.75+A22*.25-.0020)*wl; R = R*(1-wn)+(A70*.70+A22*.30)*wn
    R -= .0050*g(X, z-1.500, .040, .020)                                                                                            # 입 쪽이 튀어나오지 않게 누른다
    q = np.clip((1.592-z)/(1.592-NT), 0, 1); nh = (.0040+.0125*q**1.1-.0022*ss(.86, 1., q))*ss(1.604, 1.586, z)*ss(NT-.0045, NT+.0022, z); nw = .0062+.0070*q**1.4; R += nh*np.clip(1-(ax/nw)**1.15, 0, 1)**.95; R += .0022*g(ax-.0112, z-NT-.0050, .0034, .0046)      # 곧고 긴 콧대
    R += .0022*np.exp(-ax/.0032)*ss(1.590, 1.602, z)*ss(1.668, 1.640, z)                                                              # 이마 가운데 날
    zb = 1.5835+.34*np.clip(ax-.010, 0, .036)-.55*np.clip(ax-.046, 0, .03); R -= .0042*g(ax-.034, z-1.5695, .019, .0115); R += .0066*np.exp(-((z-zb)/np.where(z > zb, .0085, .0042))**2)*ss(.000, .012, ax)*ss(.074, .050, ax)   # 눈썹뼈
    k = np.array([.044, .030]); k /= np.linalg.norm(k); u = (ax-.022)*k[0]+(z-1.534)*k[1]; w = -(ax-.022)*k[1]+(z-1.534)*k[0]; R += .0036*np.exp(-(w/np.where(w > 0, .0070, .0052))**2)*ss(-.004, .012, u)*ss(.062, .044, u)           # 광대
    R -= .0036*g(ax-.044, z-1.513, .013, .022); R += .0030*g(X, z-1.478, .015, .010)+.0030*np.exp(-ax/.0050)*ss(NT-.004, NT-.012, z)*ss(1.466, 1.478, z); return Table(E, bl(bl(R, 0, 2), 1, 2, True))
def eye(X, z):
    a = np.abs(X); x = (a-EX)*math.cos(TILT)+(z-EZ)*math.sin(TILT); y = -(a-EX)*math.sin(TILT)+(z-EZ)*math.cos(TILT); q = np.clip(np.abs(x)/EL_, 0, 1); up_ = .0030*(1-q**4.0); lo = -.0066*(1-q**2.2); return np.where(np.abs(x) < EL_, np.maximum(y-up_, lo-y), np.hypot(np.abs(x)-EL_, y)), x, y
def m_mask():
    t = T("가면강철"); p = t.attr("rest", "Vector"); cv0 = t.attr("cav"); sl = t.attr("slit"); u = t.xyz(t.n("UVMap").outputs[0]); e = tex(t, None, t.math("ADD", t.math("DIVIDE", u[0], .22), .5), t.math("DIVIDE", u[1], .22), "EXTEND", "Cubic"); cav = t.math("ADD", cv0, e[2]); tr = t.math("MAXIMUM", t.attr("trim"), e[1]); n1 = t.noise(p, 26, 4, .55); n2 = t.noise(p, 160, 4, .6)
    bn = t.n("TexNoise"); bn.inputs["Scale"].default_value = 1.; bn.inputs["Detail"].default_value = 4; mp = t.n("Mapping"); t.l(p, mp.inputs["Vector"]); mp.inputs["Scale"].default_value = (30, 30, 1700); t.l(mp.outputs[0], bn.inputs["Vector"]); br = t.math("SUBTRACT", bn.outputs[0], .5)
    c = t.mix(t.mr(n1, .35, .70), (.46,.465,.475), (.415,.42,.43)); c = t.mix(tr, c, (.52,.41,.225)); ed = t.mr(t.math("MULTIPLY", cav, -1.), .15, .9); c = t.mix(t.math("MULTIPLY", ed, .6), c, (.72,.72,.72)); di = t.mr(cav, .10, .85); c = t.mix(t.math("MULTIPLY", di, .82), c, (.022,.022,.024)); c = t.mix(sl, c, (.0012,.0012,.0012))
    ro = t.math("ADD", t.mr(n2, .3, .7, .43, .475), t.math("MULTIPLY", br, .14)); ro = t.mixf(sl, t.mixf(ed, ro, .26), .95); t.set(Base_Color=c, Metallic=t.mixf(sl, 1., 0.), Roughness=ro, Normal=t.bump(t.math("ADD", t.math("MULTIPLY", br, .35), t.math("MULTIPLY", n2, .10)), .0006, .6, t.bump(e[0], .0014, .9)))
    with Screen(t):
        engrave(t) if not IMG else None; g = grain(t, 5.); c = t.mix(g[0], (.47,.475,.485), (.36,.365,.375)); c = t.mix(tr, c, (.52,.41,.225)); c = t.mix(t.mr(cv0, -.15, -.9), c, (.74,.74,.74)); c = t.mix(t.math("MULTIPLY", t.mr(cav, .10, .85), .84), c, (.022,.022,.024)); c = t.mix(sl, c, (.0012,.0012,.0012)); t.set(Base_Color=c, Metallic=t.mixf(sl, 1., 0.), Roughness=t.mixf(sl, t.math("ADD", t.mr(g[1], .2, .8, .37, .45), t.math("MULTIPLY", t.math("SUBTRACT", g[2], .5), .18)), .95), Normal=t.bump(e[0], .0014, .9))
    return t
def helm():
    m_mask(); tr = head_tree(); FT_ = face_table(tr); OFF, T0 = .0058, rad(80); TW = lambda T: 80-13*np.clip((T-.62)/.38, 0, 1)**2-17*np.clip((.45-T)/.45, 0, 1)**1.7; zlo = lambda th: 1.4625+.036*np.clip(np.abs(th)/T0, 0, 1)**2.2; zhi = lambda th: 1.664-.010*np.clip(np.abs(th)/T0, 0, 1)**2
    def relief(U, v, S_, T_, de):
        TH = (2*S_-1)*np.radians(TW(T_)); q0 = (2*S_-1)*T0; z = zlo(q0)+(zhi(q0)-zlo(q0))*T_; X = (FT_(z-ZH, TH)+OFF)*np.sin(TH); a = np.abs(X); d, x, y = eye(X, z); sl = 1-ss(-.0016, -.0006, d); Z = -.0150*(1-ss(-.0012, .0003, d))-.0024*np.exp(-(np.maximum(d, 0)/.0050)**2)*ss(.0055, .0025, y)+.0010*np.exp(-((d-.0016)/.0009)**2)
        Z += groove(de-.0088, .0010, .0009); xl = .0560-.40*np.clip(1.552-z, 0, .09)+2.1*np.clip(1.552-z, 0, .09)**2; on = ss(1.5555, 1.552, z)*ss(1.4715, 1.477, z); Z += (groove(a-xl, .0010, .0010)+.0005*np.exp(-((a-xl-.0024)/.0012)**2))*on
        zb_ = 1.643+.10*np.clip(a, 0, .07)**1.2*0; bd_ = np.abs(z-zb_)-.0062; tr_ = 1-ss(-.0004, .0004, bd_); Z += up(bd_, .0013, .0006)-.0006*(1-ss(.0003, .0009, np.abs(np.abs(z-zb_)-.0043))); un = np.abs(((U/.0056)+.5) % 1-.5)*.0056; bead = np.hypot(un, z-zb_); Z += np.sqrt(np.clip(.0019**2-bead**2, 0, None))*.8*(a > .013)                                            # 이마 띠와 구슬
        ph = np.arctan2(z-zb_, X); r = np.hypot(X, z-zb_); a4 = np.abs(np.angle(np.exp(1j*4*ph)))/4; a8 = np.abs(np.angle(np.exp(1j*4*(ph+math.pi/4))))/4; ray = lambda q, tip, base: np.where(r*np.cos(q) < tip, np.clip(base*(1-r*np.cos(q)/tip)-r*np.sin(q), 0, None), 0); disc_ = 1-ss(-.0004, .0004, r-.0118); Z = Z*(1-disc_)+disc_*(.0016+np.maximum(ray(a4, .0108, .0026), ray(a8, .0075, .0021))*.9)+.0007*np.exp(-((r-.0118)/.0006)**2); return Z, dict(slit=sl, trim=np.maximum(np.maximum(tr_, disc_), 1-ss(.0030, .0040, de)))
    plate("마스크얼굴", AX, FT_, (lambda t: -TW(t), TW), (lambda s: zlo((2*s-1)*T0)-ZH, lambda s: zhi((2*s-1)*T0)-ZH), off=OFF, res=.00050, thick=.0032, rim=(.0040,.0014), relief=relief, corner=0, mat="가면강철", mir=False, hem=.010)
    import ornament; D = ITEMS["마스크얼굴"]; q = 3; X_, Z_, U_, V_ = [a[::q, ::q] for a in (D["P"][..., 0], D["P"][..., 2], D["U"], D["V"])]; G_ = lambda a: (np.gradient(a, axis=0), np.gradient(a, axis=1)); (xi, xj), (zi, zj), (ui, uj), (vi, vj) = map(G_, (X_, Z_, U_, V_)); dt = xi*zj-xj*zi; dt = np.where(np.abs(dt) < 1e-12, 1e-12, dt)
    def uv(x, z):                                                    # 얼굴 앞에서 본 좌표(좌우, 높이) → 판 위 좌표
        out = np.empty((len(x), 2))
        for a in range(0, len(x), 400): k = ((X_.ravel()[None]-x[a:a+400, None])**2+(Z_.ravel()[None]-z[a:a+400, None])**2).argmin(1); g = lambda A: A.ravel()[k]; dx, dz = x[a:a+400]-g(X_), z[a:a+400]-g(Z_); di = np.clip((dx*g(zj)-dz*g(xj))/g(dt), -1, 1); dj = np.clip((g(xi)*dz-g(zi)*dx)/g(dt), -1, 1); out[a:a+400] = np.stack([g(U_)+g(ui)*di+g(uj)*dj, g(V_)+g(vi)*di+g(vj)*dj], 1)
        return out
    im = ornament.image("각인_가면", ornament.get("face", ornament.face, 2048, uv)); [setattr(n_, "image", im) for n_ in bpy.data.materials["가면강철"].node_tree.nodes if n_.type == "TEX_IMAGE" and n_.image is None]
    # 속두건: 머리와 목을 감싸는 검은 천(가면과 후드 사이를 채운다)
    EH = Env(AX, [tr], -.075, .262, rmax=.2, nh=110, nt=160, gr=(1,1), sm=(2,3))
    def RC(h, t): an = np.abs(np.angle(np.exp(1j*t))); z = ZH+h; r = EH(h, t)+.0050; ins = ss(rad(84), rad(68), an)*ss(-.004, .004, z-zlo(np.minimum(an, T0))); return r*(1-ins)+np.minimum(r-.004, FT_(np.maximum(h, .005), t)-.001)*ins
    q_ = lambda H, TH, r: (.0011*np.abs(np.sin(TH*17+.5*np.sin(H*30)))**.6+.0014*(vnz(np.stack([np.cos(TH)*4, np.sin(TH)*4, H*40], -1), 1., 5)-.5), -.8*(np.abs(np.sin(TH*17+.5*np.sin(H*30))) < .22)+.2)
    tubeg("속두건", AX, RC, -.070, .2605, .0016, "감은천", lambda H, TH, r: (q_(H, TH, r)[0], -q_(H, TH, r)[1]), mir=False)
