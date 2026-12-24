"""왕좌의 방: 묶음 기둥과 뾰족아치, 달빛 드는 창, 화로, 찢긴 깃발, 계단 위 왕좌. 10m마다 같은 모습이 되풀이되어 걸음에 맞춰 뒤로 흐른다"""
import mats; from mats import *
PER, NX, WX, SPR = 10., 4.5, 8.3, 6.8                                   # 되풀이 길이, 기둥 자리, 바깥벽, 아치가 시작하는 높이
FOG, FOGK = (.0125,.0185,.0235), .040; MOON, FIRE = (.60,.77,1.), (1.,.40,.11)
rng = np.random.default_rng(5)
# ---- 모양 ----
def tidy(me):
    """같은 점을 두 번 쓰는 네모(세모 대신 쓴 것)를 진짜 세모로 바꾼다"""
    F = [tuple(dict.fromkeys(p.vertices)) for p in me.polygons]
    if all(len(f) == 4 for f in F): return
    v = [tuple(x.co) for x in me.vertices]; F = [f for f in F if len(f) > 2]; me.clear_geometry(); me.from_pydata(v, [], F); me.polygons.foreach_set("use_smooth", [True]*len(F)); me.update()
class Mesh:
    def __init__(s): s.v, s.f, s.n = [], [], 0
    def add(s, v, f): v = np.asarray(v, float).reshape(-1, 3); f = np.asarray(f, int).reshape(-1, 4); s.v.append(v); s.f.append(f+s.n); s.n += len(v); return s
    def grid(s, P, wrap=False, rev=False):
        n, m = P.shape[:2]; j = np.arange(m if wrap else m-1); i = np.arange(n-1); a, b = np.meshgrid(i, j, indexing="ij"); b2 = (b+1) % m; f = np.stack([a*m+b, a*m+b2, (a+1)*m+b2, (a+1)*m+b], -1).reshape(-1, 4); return s.add(P, f[:, ::-1] if rev else f)
    def box(s, a, b, taper=(1, 1)):
        a, b = np.array(a, float), np.array(b, float); c = (a+b)/2; v = np.array([[(a if i else b)[0], (a if j else b)[1], (a if k else b)[2]] for k in (1, 0) for j, i in ((1, 1), (1, 0), (0, 0), (0, 1))]); v[4:, 0] = c[0]+(v[4:, 0]-c[0])*taper[0]; v[4:, 1] = c[1]+(v[4:, 1]-c[1])*taper[1]; return s.add(v, [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])
    def out(s, name, mat, col, bev=0., ang=32, loc=(0, 0, 0)):
        o = fast(name, np.vstack(s.v), np.vstack(s.f), mat); bpy.context.scene.collection.objects.unlink(o); col.objects.link(o); o.location = loc; tidy(o.data); o.data.set_sharp_from_angle(angle=rad(ang))
        if bev: m = o.modifiers.new("모서리", "BEVEL"); m.width = bev; m.segments = 2; m.limit_method = "ANGLE"; m.angle_limit = rad(40)
        return o
def rough(P, amp, k): q = P.reshape(-1, 3); return P+(vnz(q*k, 1., 3)-.5)[:, None].reshape(P.shape[:2]+(1,))*0+un1(P-P.mean(1, keepdims=True))*((vnz(q*k, 1., 3)-.5)*amp).reshape(P.shape[:2]+(1,))
def pier(M, x, y, top=SPR):
    th = np.arange(112)*2*math.pi/112; z = np.unique(np.r_[0, .30, .31, .42, .44, .50, .56, .60, .62, .70, .78, .80, np.arange(.9, top-.75, .16), np.arange(1.45, top-.75, .62)-.012, np.arange(1.45, top-.75, .62), np.arange(1.45, top-.75, .62)+.012, np.linspace(top-.72, top, 16)]); d = np.angle(np.exp(1j*(th*8)))/8; a, b = .40, .115; rr = np.maximum(.37, a*np.cos(d)+np.sqrt(np.clip(b*b-(a*np.sin(d))**2, 0, None))); oc = .70/np.cos(np.angle(np.exp(1j*(th*8)))/8)*.94
    R = np.zeros((len(z), 112))
    for i, h in enumerate(z):
        g = .0 if h > .8 else .17*max(0, 1-(h-.44)/.36) if h > .43 else .20; q = rr+g+.05*math.exp(-((h-.56)/.045)**2)+.035*math.exp(-((h-.74)/.03)**2); q = oc if h < .43 else q; j = min(abs(((h-1.45+.31) % .62)-.31), 1); q = q-.012*(j < .006)*(1.4 < h < top-.75); u = np.clip((h-(top-.70))/.62, 0, 1); q = q+.30*u**2.2+.035*math.exp(-((h-(top-.70))/.03)**2)+.03*math.exp(-((h-(top-.08))/.03)**2); R[i] = q
    P = np.stack([x+R*np.cos(th), y+R*np.sin(th), np.repeat(z[:, None], 112, 1)], -1); n = vnz(P.reshape(-1, 3)*[5, 5, 3], 1., 3).reshape(R.shape)-.5; n2 = vnz(P.reshape(-1, 3)*[19, 19, 19], 1., 4).reshape(R.shape)-.5; R = R+.026*n+.012*n2; P[..., 0], P[..., 1] = x+R*np.cos(th), y+R*np.sin(th); M.grid(P, True, False)
def arch(h, c=.6, n=40, k=1.):
    """뾰족아치 곡선: 반폭 h → (가로, 높이)"""
    R = h*(1+c); a1 = math.acos(c/(1+c)); a = np.linspace(0, a1, n); x = -c*h+R*np.cos(a); y = R*np.sin(a); return np.r_[x, -x[-2::-1]], np.r_[y, y[-2::-1]]*k
def rib(M, fn, h, w, d, z0, c=.6, n=34, prof=None, leg=0.):
    """아치 곡선을 따라 층진 몰딩을 두른다. fn(가로, 옆으로, 높이) → 위치"""
    x, y = arch(h, c, n); x, y = (np.r_[x[0], x[0], x, x[-1], x[-1]], np.r_[-leg, -leg*.5, y, -leg*.5, -leg]) if leg else (x, y); t = np.stack([np.gradient(x), np.gradient(y)], 1); t /= np.linalg.norm(t, axis=1)[:, None]; nn = np.stack([t[:, 1], -t[:, 0]], 1); pr = np.array(prof or [(-.5, 0), (-.5, .55), (-.40, .60), (-.36, .80), (-.22, .84), (-.17, 1.), (.17, 1.), (.22, .84), (.36, .80), (.40, .60), (.5, .55), (.5, 0)]); P = np.zeros((len(x), len(pr), 3))
    for j, (s, e) in enumerate(pr): P[:, j] = fn(x-nn[:, 0]*e*d, np.full(len(x), s*w), z0+y-nn[:, 1]*e*d)
    M.grid(P)
def inarch(u, z, h, z0, leg, c=.6): R = h*(1+c); return (np.abs(u) < h) & (z > z0-leg) & ((z < z0) | (np.hypot(np.abs(u)+c*h, z-z0) < R))
def holes(M, fn, u0, u1, z0, z1, st, ins, bump=.02, sd=1):
    """벽: 구멍 안쪽 면을 뺀 격자. 구멍 가장자리는 몰딩이 가린다"""
    u, z = np.linspace(u0, u1, int((u1-u0)/st)+1), np.linspace(z0, z1, int((z1-z0)/st)+1); U, Z = np.meshgrid(u, z, indexing="ij"); d = (vnz(np.stack([U*1.7, Z*1.7, U*0], -1).reshape(-1, 3), 1., sd)-.5).reshape(U.shape)*bump*2; P = fn(U, d, Z); n, m = U.shape; ix = np.arange(n*m).reshape(n, m); f = np.stack([ix[:-1, :-1], ix[1:, :-1], ix[1:, 1:], ix[:-1, 1:]], -1).reshape(-1, 4); c = lambda A: ((A[:-1, :-1]+A[1:, 1:])/2).ravel(); M.add(P, f[~ins(c(U), c(Z))])
def star2(h=.02, R=1., n=8):
    """여덟 갈래 별 돋을새김(가슴 문장과 같은 모양)"""
    v, f = [[0, 0, h]], []
    for i in range(2*n): a = i*math.pi/n; r = (R if i % 4 == 0 else R*.62) if i % 2 == 0 else R*.20; v.append([r*math.sin(a), r*math.cos(a), 0])
    for i in range(2*n): f.append([0, 1+(i+1) % (2*n), 1+i, 0])
    return np.array(v, float), f
# ---- 재질 ----
def fog(t, k=FOGK, near=3.2):
    """먼 곳이 차가운 안개에 잠긴다. 카메라 거리로 계산해 낱알이 끼지 않는다"""
    x = X(t); d = t.n("CameraData").outputs["View Distance"]; z = t.xyz(t.n("NewGeometry").outputs["Position"])[2]; de = x.add(x.mul(t.mr(z, 3.2, .0), .75), 1.); a = x.inv(t.math("EXPONENT", x.mul(x.mx(x.sub(d, near), 0.), de, -k))); a = x.mul(a, t.n("LightPath").outputs["Is Camera Ray"]); s = t.b.outputs[0]; e = t.n("Emission"); e.inputs[0].default_value = (*FOG, 1); up_ = t.mr(z, .0, 7.5, .75, 1.5); t.put(e.inputs[1], up_); m = t.n("MixShader"); t.put(m.inputs[0], a); t.l(s, m.inputs[1]); t.l(e.outputs[0], m.inputs[2]); t.l(m.outputs[0], t.out.inputs[0]); return a
def box_(t, n, k, p=None): i = t.n("TexImage"); i.image = im(n); i.projection = "BOX"; i.projection_blend = .25; m = t.n("Mapping"); t.l(p or t.n("TexCoord").outputs["Object"], m.inputs["Vector"]); m.inputs["Scale"].default_value = (1/k,)*3; t.l(m.outputs[0], i.inputs[0]); s = t.n("SeparateColor"); t.l(i.outputs[0], s.inputs[0]); return s.outputs
def lite(t, col, k, ro, tex="stone", metal=0., extra=None):
    """작업 창(EEVEE)용 가벼운 재질: 지도 한 장과 안개만. 렌더(Cycles)는 원래 재질을 쓴다"""
    with Screen(t):
        x = X(t); S = box_(t, tex, k); c = t.mix(x.mul(S[0], S[1]), tuple(q*.22 for q in col), tuple(q*1.7 for q in col)); r = ro
        if extra: c, r = extra(t, x, S, c)
        t.set(Base_Color=c, Roughness=r, Metallic=metal, Specular_IOR_Level=.4); fog(t)
def m_stone(name, col, brick=None, wet=.3):
    t = T(name); x = X(t); p = t.n("TexCoord").outputs["Object"]; X_, Y_, Z_ = t.xyz(p); S1 = box_(t, "stone", 2.3, p); S2 = box_(t, "stone", .55, p); G = box_(t, "grime", 3.1, p); big = t.noise(p, .55, 4, .6); c = t.mix(t.mr(S1[1], .2, .8), tuple(q*.48 for q in col), tuple(q*1.45 for q in col)); h = x.add(x.mul(S1[0], 1.), x.mul(S2[0], .35)); jo = 0.
    if brick:
        cb = t.n("CombineXYZ"); t.l(x.add(X_, Y_), cb.inputs[0]); t.l(Z_, cb.inputs[1]); ad = t.n("VectorMath", operation="ADD"); t.l(cb.outputs[0], ad.inputs[0]); wv = t.n("CombineXYZ"); w_ = x.mul(x.sub(S1[0], .5), .035); t.l(w_, wv.inputs[0]); t.l(w_, wv.inputs[1]); t.l(wv.outputs[0], ad.inputs[1]); br = t.n("TexBrick"); t.l(ad.outputs[0], br.inputs["Vector"]); [br.inputs[k].__setattr__("default_value", v) for k, v in (("Color1", (.55,.55,.55,1)), ("Color2", (1.25,1.25,1.25,1)), ("Mortar", (.25,.25,.25,1)), ("Scale", 1.), ("Mortar Size", .012), ("Mortar Smooth", .25), ("Brick Width", brick[0]), ("Row Height", brick[1]))]; br.squash = .72; br.squash_frequency = 3; c = t.mix(1., c, br.outputs[0], "MULTIPLY"); jo = br.outputs["Fac"]; h = x.sub(h, x.mul(jo, 1.6))
    c = t.mix(x.mul(G[0], .62), c, tuple(q*.20 for q in col)); c = t.mix(x.mul(G[1], .42), c, tuple(q*.30 for q in col)); c = t.mix(x.mul(t.mr(big, .45, .7), .5), c, tuple(q*.42 for q in col)); da = t.mr(x.add(Z_, x.mul(big, 1.2)), 1.7, .4); c = t.mix(x.mul(da, .55), c, (.0085,.0105,.0078)); t.set(Base_Color=c, Roughness=x.sub(t.mr(S1[1], .2, .8, .62, .88), x.mul(da, wet)), Specular_IOR_Level=.4, Normal=t.bump(h, .022, .8)); fog(t); lite(t, col, 2.3, .75); return t
def m_floor():
    """닳은 판석과 고인 물기, 가운데 길게 깔린 낡은 융단"""
    t = T("돌바닥"); x = X(t); p = t.n("TexCoord").outputs["Object"]; X_, Y_, Z_ = t.xyz(p); S1 = box_(t, "stone", 2.6, p); S2 = box_(t, "stone", .62, p); G = box_(t, "grime", 2.2, p); big = t.noise(p, .8, 5, .62); ad = t.n("VectorMath", operation="ADD"); t.l(p, ad.inputs[0]); wv = t.n("CombineXYZ"); t.l(x.mul(x.sub(S1[0], .5), .05), wv.inputs[0]); t.l(x.mul(x.sub(S1[1], .5), .05), wv.inputs[1]); t.l(wv.outputs[0], ad.inputs[1])
    br = t.n("TexBrick"); t.l(ad.outputs[0], br.inputs["Vector"]); [br.inputs[k].__setattr__("default_value", v) for k, v in (("Color1", (.42,.42,.42,1)), ("Color2", (1.35,1.35,1.35,1)), ("Mortar", (.12,.12,.12,1)), ("Scale", 1.), ("Mortar Size", .010), ("Mortar Smooth", .35), ("Brick Width", .98), ("Row Height", .66))]; br.squash = .68; br.squash_frequency = 2; br.offset = .37; jo = br.outputs["Fac"]; tone = t.xyz(br.outputs[0])[0]
    c = t.mix(t.mr(S1[1], .2, .8), (.0125,.0128,.0130), (.0430,.0425,.0410)); c = t.mix(1., c, br.outputs[0], "MULTIPLY"); c = t.mix(x.mul(G[0], .55), c, (.0060,.0058,.0050)); wet = t.mr(x.add(x.mul(big, .75), x.mul(x.sub(S1[0], .5), -.55), x.mul(jo, .10)), .36, .50); c = t.mix(x.mul(wet, .45), c, (.0045,.0050,.0052)); ro = t.mixf(wet, t.mr(x.add(S2[1], x.mul(tone, .2)), .3, .9, .34, .62), .085); h = x.sub(x.add(x.mul(S1[0], .55), x.mul(S2[0], .22), x.mul(tone, .22)), x.mul(jo, 1.5)); h = t.mixf(x.mul(wet, .72), h, .28)
    ax = x.add(x.abs(X_), x.mul(x.sub(t.noise(p, 7, 4, .6), .5), .035)); on = t.mr(ax, 1.055, 1.045); hole = t.mr(x.add(t.noise(p, 1.9, 5, .62), x.mul(G[0], .10)), .665, .655); on = x.mul(on, hole); W = box_(t, "wool", .26, p); e1 = t.mr(x.abs(x.sub(ax, .93)), .030, .024); e2 = t.mr(x.abs(x.sub(ax, .84)), .010, .006); u = x.sub(t.math("PINGPONG", Y_, .42), .21); dia = t.mr(x.abs(x.sub(x.add(x.abs(X_), x.mul(x.abs(u), 1.6)), .40)), .016, .010); dia = x.mul(dia, t.math("LESS_THAN", x.abs(X_), .72)); gd = x.mul(x.mx(e1, e2, dia), t.mr(t.noise(p, 11, 5, .65), .36, .58))
    cc = t.mix(t.mr(W[1], .1, .9), (.0100,.0016,.0018), (.0340,.0060,.0058)); cc = t.mix(x.mul(gd, .75), cc, (.070,.047,.018)); cc = t.mix(x.mul(x.mx(G[0], t.mr(big, .45, .7)), .72), cc, (.0075,.0052,.0042)); c = t.mix(on, c, cc); ro = t.mixf(on, ro, .92); edge = x.mul(on, t.mr(ax, 1.045, 1.00, .0, 1.)); h = t.mixf(on, h, x.add(.55, x.mul(W[0], .10), x.mul(t.noise(p, 5, 4, .5), .30), x.mul(edge, .5)))
    t.set(Base_Color=c, Roughness=ro, Specular_IOR_Level=.5, Normal=t.bump(h, .016, .75)); fog(t)
    def rug(t, x, S, c): on = t.math("LESS_THAN", x.abs(t.xyz(t.n("TexCoord").outputs["Object"])[0]), 1.05); return t.mix(on, c, t.mix(S[1], (.008,.0018,.0018), (.030,.0055,.0052))), t.mixf(on, t.mr(S[1], .3, .8, .22, .6), .92)
    lite(t, (.026,.026,.025), 2.6, .4, extra=rug); return t
def m_iron(name="홀_쇠"):
    t = T(name); x = X(t); p = t.n("TexCoord").outputs["Object"]; S = box_(t, "steel", .5, p); G = box_(t, "grime", .9, p); c = t.mix(t.mr(S[1], .3, .8), (.012,.012,.0125), (.055,.053,.050)); c = t.mix(x.mul(S[0], .8), c, (.26,.25,.24)); ru = t.mr(x.add(G[0], S[2]), .5, 1.1); c = t.mix(x.mul(ru, .8), c, (.055,.021,.008)); t.set(Base_Color=c, Metallic=t.mixf(ru, .95, .2), Roughness=t.mixf(ru, t.mr(S[1], .2, .8, .28, .55), .85), Normal=t.bump(x.add(S[2], x.mul(G[0], .5)), .003, .5)); fog(t); lite(t, (.045,.040,.036), .5, .5, "steel", .85); return t
def m_glass(name, k, side=1.):
    """달빛이 비치는 납선 유리창"""
    t = T(name); x = X(t); p = t.n("TexCoord").outputs["Object"]; X_, Y_, Z_ = t.xyz(p); u = x.add(X_, Y_); a = t.math("PINGPONG", x.add(x.mul(u, 1.55), Z_), .13); b = t.math("PINGPONG", x.sub(x.mul(u, 1.55), Z_), .13); le = x.mx(t.mr(a, .012, .006), t.mr(b, .012, .006)); n = t.noise(p, .32, 3, .5); cx = t.math("FLOOR", t.math("DIVIDE", x.add(x.mul(u, 1.55), Z_), .26)); cy = t.math("FLOOR", t.math("DIVIDE", x.sub(x.mul(u, 1.55), Z_), .26)); cb = t.n("CombineXYZ"); t.l(cx, cb.inputs[0]); t.l(cy, cb.inputs[1]); wn = t.n("TexWhiteNoise"); t.l(cb.outputs[0], wn.inputs[0]); pane = wn.outputs[0]; c = t.mix(t.mr(pane, 0., 1.), (.17,.29,.45), (.28,.44,.64)); c = t.mix(t.math("GREATER_THAN", pane, .965), c, (.13,.27,.33)); c = t.mix(t.math("LESS_THAN", pane, .012), c, (.30,.16,.10)); dirt = box_(t, "grime", 1.7, p); st = x.mul(t.mr(n, .30, .70, .35, 1.1), x.inv(x.mul(le, .97)), t.mr(Z_, 1.5, 11., .28, 1.25), x.add(.82, x.mul(pane, .22)), x.inv(x.mul(dirt[0], .45)), k); t.t.nodes.remove(t.b); e = t.n("Emission"); t.put(e.inputs[0], c); t.put(e.inputs[1], st); t.b = e; fog(t, FOGK*.75); return t
def m_flame(a=.30, b=1.2):
    """화로 불꽃: 서로 가리지 않고 빛이 더해져 덩어리 경계가 없고, 세로로 찢어지며 위로 갈수록 끊어진다"""
    t = T("불꽃"); x = X(t); p = t.n("TexCoord").outputs["Object"]; X_, Y_, Z_ = t.xyz(p); tm = t.n("Value"); tm.name = "시간"; d = tm.outputs[0].driver_add("default_value").driver; d.expression = "frame/30"; lo = t.xyz(t.n("ObjectInfo").outputs["Location"])
    def co_n(f, g, v): cb = t.n("CombineXYZ"); t.l(x.mul(X_, f), cb.inputs[0]); t.l(x.mul(Y_, f), cb.inputs[1]); t.put(cb.inputs[2], x.add(x.mul(Z_, g), x.mul(tm.outputs[0], -v), x.mul(lo[1], 1.7))); return cb.outputs[0]
    n = t.noise(co_n(6.5, 2.4, 2.5), 1., 4, .6, .7); m = t.noise(co_n(17., 4.2, 5.2), 1., 3, .55, .9); lw = t.n("LayerWeight"); lw.inputs[0].default_value = .5; co_ = x.inv(lw.outputs[1]); st = t.math("ABSOLUTE", x.add(m, -.5)); st = t.mr(st, .0, .16, 1., 0.)      # 결: 잡음이 가운데 값을 지나는 가는 줄
    k = t.mr(x.add(x.mul(n, 1.35), x.mul(co_, .46), x.mul(Z_, -.86)), .56, 1.04); h = x.mul(k, co_, co_); w = x.mul(h, x.add(a, x.mul(st, b))); c = t.mix(t.mr(x.add(h, x.mul(st, .35), x.mul(Z_, -.55)), .15, 1.0), (1.,.045,.002), (1.,.30,.040)); em = t.n("Emission"); t.put(em.inputs[0], c); t.put(em.inputs[1], w); tr = t.n("BsdfTransparent"); t.put(tr.inputs[0], t.mix(t.mr(h, .02, .55), (1., 1., 1.), (.62, .34, .12))); ad = t.n("AddShader"); t.l(tr.outputs[0], ad.inputs[0]); t.l(em.outputs[0], ad.inputs[1]); t.t.nodes.remove(t.b); t.l(ad.outputs[0], t.out.inputs[0]); t.m.surface_render_method = "BLENDED"; return t
def m_coal(): t = T("숯불"); x = X(t); p = t.n("TexCoord").outputs["Object"]; n = t.noise(p, 9, 5, .7); k = t.mr(n, .42, .66); t.set(Base_Color=(.006,.005,.005), Roughness=.9, Emission_Color=t.mix(k, (1.,.05,.004), (1.,.30,.05)), Emission_Strength=x.mul(k, k, 16.)); return t
def m_shaft(k=.05):
    """창에서 떨어지는 빛줄기: 가장자리로 갈수록 사라지는 더하기 빛"""
    t = T("빛줄기"); x = X(t); u = t.xyz(t.n("UVMap").outputs[0]); ed = x.mul(t.mr(u[1], .0, .32), t.mr(u[1], 1., .68), t.mr(u[0], 1.02, .35), t.mr(u[0], -.02, .06)); n = t.noise(t.n("TexCoord").outputs["Object"], 1.1, 4, .6); st = x.mul(ed, t.mr(n, .25, .75, .45, 1.2), k); t.t.nodes.remove(t.b); t.out.target = "CYCLES"; ow = t.n("OutputMaterial"); ow.target = "EEVEE"; ew = t.n("Emission"); ew.inputs[0].default_value = (*MOON, 1); t.put(ew.inputs[1], x.mul(ed, k*.8)); tw = t.n("BsdfTransparent"); aw = t.n("AddShader"); t.l(tw.outputs[0], aw.inputs[0]); t.l(ew.outputs[0], aw.inputs[1]); t.l(aw.outputs[0], ow.inputs[0]); e = t.n("Emission"); e.inputs[0].default_value = (*MOON, 1); t.put(e.inputs[1], x.mul(st, t.n("LightPath").outputs["Is Camera Ray"])); tr = t.n("BsdfTransparent"); a = t.n("AddShader"); t.l(tr.outputs[0], a.inputs[0]); t.l(e.outputs[0], a.inputs[1]); t.l(a.outputs[0], t.out.inputs[0]); t.m.surface_render_method = "BLENDED"; return t
def m_banner():
    t = T("깃발천"); x = X(t); p = t.attr("rest", "Vector"); X_, Y_, Z_ = t.xyz(p); W = box_(t, "wool", .5, p); G = box_(t, "grime", 1.4, p); c = t.mix(t.mr(W[1], .1, .9), (.0045,.0100,.0058), (.0170,.0340,.0200)); zc = x.sub(Z_, 4.55); rr = t.math("SQRT", x.add(x.mul(X_, X_), x.mul(zc, zc))); an = t.math("ARCTAN2", X_, zc); a4 = t.math("PINGPONG", an, math.pi/4); a8 = x.sub(math.pi/4, a4); ray = lambda a, R, b: x.sub(x.sub(b, x.mul(rr, t.math("COSINE", a), b/R)), x.mul(rr, t.math("SINE", a)))
    em = x.mx(t.mr(x.mx(ray(a4, .43, .080), ray(a8, .29, .064)), .0, .004), t.mr(x.abs(x.sub(rr, .49)), .012, .008), t.mr(x.abs(x.sub(x.abs(X_), .52)), .011, .007)); c = t.mix(x.mul(em, t.mr(t.noise(p, 9, 5, .6), .32, .60), .85), c, (.085,.062,.027)); c = t.mix(x.mul(G[0], .6), c, (.004,.0045,.0035)); n = x.st(p, (7, 7, .8), 5, .6); tear = x.add(2.05, x.mul(t.mr(n, .42, .74), 1.25), x.mul(t.noise(p, 40, 2, .5), .10)); al = x.mul(t.math("GREATER_THAN", Z_, tear), t.math("LESS_THAN", x.st(p, (9, 9, 1.6), 4, .6, (3, 1, 2)), .70)); t.set(Base_Color=c, Roughness=.92, Specular_IOR_Level=.15, Alpha=al, Normal=t.bump(W[0], .002, .6)); fog(t)
    m = t.out.inputs[0].links[0].from_node; tr = t.n("BsdfTransparent"); m2 = t.n("MixShader"); t.put(m2.inputs[0], al); t.l(tr.outputs[0], m2.inputs[1]); t.l(m.outputs[0], m2.inputs[2]); t.l(m2.outputs[0], t.out.inputs[0])
    with Screen(t): W = box_(t, "wool", .5, p); al = t.math("GREATER_THAN", Z_, x.add(1.95, x.mul(t.noise(p, 3.2, 3, .6), 1.4))); t.set(Base_Color=t.mix(W[1], (.004,.009,.005), (.015,.030,.018)), Roughness=.92, Specular_IOR_Level=.15, Alpha=al); t.m.surface_render_method = "DITHERED"
    return t
def m_glow(name, c, k): t = T(name); t.t.nodes.remove(t.b); e = t.n("Emission"); e.inputs[0].default_value = (*c, 1); e.inputs[1].default_value = k; t.l(e.outputs[0], t.out.inputs[0]); return t
# ---- 한 칸(10m) ----
def bay(col):
    """되풀이되는 한 칸의 원본 모양들"""
    M = Mesh(); W = Mesh(); L = []
    for y in (0., 5.):
        for s in (-1, 1):
            pier(M, s*NX, y); rib(M, lambda a, b, z, s=s, y=y: np.stack([s*NX+b, y+2.5+a, z], -1), 2.14, .86, .30, SPR, n=22, prof=[(-.5, -.2), (-.5, .45), (-.36, .52), (-.32, .78), (-.16, .84), (-.10, 1.), (.10, 1.), (.16, .84), (.32, .78), (.36, .52), (.5, .45), (.5, -.2)])
            for q in (0., 2.5): pass
        rib(M, lambda a, b, z, y=y: np.stack([a, y+b, z], -1), 4.16, .80, .36, SPR, n=30)
        for s in (-1, 1): rib(M, lambda a, b, z, s=s, y=y: np.stack([s*(NX+WX)/2+a, y+b, z], -1), 1.55, .60, .28, SPR, .9, 18)
    for s in (-1, 1):
        holes(W, lambda u, d, z, s=s: np.stack([s*NX+d-s*.30*0, u, z], -1)[:, ::s], 0., PER, SPR, 13.6, .16, lambda u, z: inarch((u % 5.)-2.5, z, 2.20, SPR, 1., .6), .015, 7) ; win = lambda u, z: inarch((u % 5.)-2.5, z, .78, 6.0, 3.6, .9)
        holes(W, lambda u, d, z, s=s: np.stack([s*WX+d, u, z], -1)[:, ::s], 0., PER, 0., 9.4, .10, win, .03, 8)
        for y in (2.5, 7.5):
            for off, hh, ww, dd in ((-.10, .86, .34, .16), (.12, .78, .16, .10)): rib(M, lambda a, b, z, s=s, y=y, off=off: np.stack([s*(WX+off)+b, y+a, z], -1), hh, ww, dd, 6.0, .9, 16, leg=3.6)
            M.box((s*WX-.24, y-1.06, 2.16), (s*WX+.20, y+1.06, 2.40)); M.box((s*WX-.05, y-.045, 2.4), (s*WX+.07, y+.045, 6.55)); [M.box((s*WX-.04, y-.78, z-.028), (s*WX+.05, y+.78, z+.028)) for z in (3.3, 4.2, 5.1, 6.0)]
            th = np.linspace(0, 2*math.pi, 29); ph = np.linspace(0, 2*math.pi, 9); a, b = np.meshgrid(th, ph, indexing="ij"); M.grid(np.stack([s*WX+.045*np.sin(b), y+(.27+.045*np.cos(b))*np.cos(a), 6.62+(.27+.045*np.cos(b))*np.sin(a)], -1)); L.append((s, y))
        u = np.linspace(0, PER, 21); a, b = np.meshgrid([0., 1.], u, indexing="ij"); W.grid(np.stack([s*(NX+(WX-NX)*a), b, 9.35+0*a], -1), rev=s > 0)
    x, z = arch(4.62, .6, 24); a, b = np.meshgrid(np.arange(len(x)), np.linspace(0, PER, 31), indexing="ij"); W.grid(np.stack([x[a], b, SPR+.05+z[a]], -1)); return M, W, L
def brazier(col, irn, coal, fl):
    """세 발 쇠화로"""
    M = Mesh(); th = np.arange(40)*2*math.pi/40; pr = np.array([(.02, .80), (.12, .80), (.24, .86), (.33, .97), (.36, 1.08), (.385, 1.09), (.385, 1.12), (.345, 1.12), (.31, 1.02), (.02, .98)]); M.grid(np.stack([pr[:, :1]*np.cos(th), pr[:, :1]*np.sin(th), np.repeat(pr[:, 1:], 40, 1)], -1), True)
    for i in range(3):
        a = i*2*math.pi/3+.4; s = np.linspace(0, 1, 14); r = .10+.30*(s-.45)**2*4*.42+.02; z = .93*(1-s)+.0; ph = np.arange(8)*2*math.pi/8; c = np.stack([r*math.cos(a), r*math.sin(a), z], 1); P = c[:, None]+np.stack([np.outer(np.full(14, 1), np.cos(ph))*.022*math.cos(a), np.outer(np.full(14, 1), np.cos(ph))*.022*math.sin(a), 0*np.outer(s, ph)], -1)+np.stack([-np.outer(np.full(14, 1), np.sin(ph))*.022*math.sin(a), np.outer(np.full(14, 1), np.sin(ph))*.022*math.cos(a), 0*np.outer(s, ph)], -1); M.grid(P, True)
    for i in range(8): a = i*math.pi/4; c, s_ = math.cos(a), math.sin(a); v = np.array([[.36, -.022, 1.08], [.36, .022, 1.08], [.385, .022, 1.10], [.385, -.022, 1.10], [.43, -.004, 1.30], [.43, .004, 1.30], [.435, .004, 1.30], [.435, -.004, 1.30]]); v = np.stack([v[:, 0]*c-v[:, 1]*s_, v[:, 0]*s_+v[:, 1]*c, v[:, 2]], 1); M.add(v, [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])
    a = M.out("화로", irn, col, 0, 35); C = Mesh(); r = np.linspace(.01, .32, 9); R_, TH = np.meshgrid(r, th, indexing="ij"); z = 1.10+.07*(1-(R_/.32)**2)+.05*(vnz(np.stack([R_*np.cos(TH)*16, R_*np.sin(TH)*16, R_*0], -1).reshape(-1, 3), 1., 9).reshape(R_.shape)-.5); C.grid(np.stack([R_*np.cos(TH), R_*np.sin(TH), z], -1), True); b = C.out("화로숯", coal, col); F = Mesh()
    for q, (dx, dy, k, hh) in enumerate(((0, 0, 1., .74), (.12, .06, .62, .46), (-.11, .07, .58, .54), (.02, -.13, .55, .40))): s = np.linspace(0, 1, 16)[:, None]; rr = .165*k*np.sin(math.pi*np.clip(s*.86+.10, 0, 1))**1.1*(1-s**3)+.001; F.grid(np.stack([dx+rr*np.cos(th[::2])+.03*np.sin(s*5+q), dy+rr*np.sin(th[::2])+.03*np.cos(s*4+q), np.repeat(hh*s, 20, 1)], -1), True)
    f = F.out("화로불꽃", fl, col, loc=(0, 0, 1.10)); f.visible_shadow = False; return a, b, f
def throne(col, st, irn, gl):
    """계단 단과 왕좌. 등받이 뒤로 쇠창살이 부챗살처럼 뻗는다"""
    M = Mesh(); y0 = 4.4
    for i in range(4): e = i*.38; M.box((-3.1+e*.9, y0+e, i*.16-(.02 if i else 0)), (3.1-e*.9, 11.2, (i+1)*.16))
    D = M.out("왕좌_단", st, col, .018); z0 = .64; Y = 6.95; T1 = Mesh(); T1.box((-.62, Y-.62, z0), (.62, Y+.50, z0+.12)); T1.box((-.50, Y-.52, z0+.12), (.50, Y+.36, z0+.38), (.98, .98))
    for s in (-1, 1): T1.box((s*.62-.12, Y-.60, z0+.12), (s*.62+.12, Y+.36, z0+.66)); T1.box((s*.62-.15, Y-.68, z0+.66), (s*.62+.15, Y+.38, z0+.76)); T1.box((s*.62-.10, Y-.74, z0), (s*.62+.10, Y-.60, z0+.62), (.8, .8)); T1.box((s*.70-.13, Y+.30, z0), (s*.70+.13, Y+.58, z0+2.35)); T1.box((s*.70-.17, Y+.26, z0+2.35), (s*.70+.17, Y+.62, z0+2.45)); T1.box((s*.70-.11, Y+.32, z0+2.45), (s*.70+.11, Y+.56, z0+3.25), (.05, .05))
    n = 26; x, z = arch(.60, .9, n); u = np.r_[-.60, x[::-1], .60]; w = np.r_[z0+.34, z0+1.95+z[::-1], z0+.34]; q = np.stack([u, w], 1); m = len(q); f0 = np.stack([q[:, 0], np.full(m, Y+.34), q[:, 1]], 1); f1 = f0+[0, .18, 0]; c0 = np.array([[0, Y+.34, z0+1.4]]); c1 = c0+[0, .18, 0]; V_ = np.vstack([f0, f1, c0, c1]); F_ = [[i, 2*m, 2*m, (i+1) % m][:2]+[(i+1) % m, i] for i in range(m)]; T1.add(V_, [[2*m, i, (i+1) % m, 2*m] for i in range(m)]+[[2*m+1, m+(i+1) % m, m+i, 2*m+1] for i in range(m)]+[[i, m+i, m+(i+1) % m, (i+1) % m] for i in range(m)]); A = T1.out("왕좌", st, col, .014)
    I = Mesh(); rib(I, lambda a, b, z_: np.stack([a, Y+.33+b, z_], -1), .60, .16, .07, z0+1.95, .9, 18, leg=1.45); v, f = star2(.05, .34); v = np.stack([v[:, 0], Y+.335-v[:, 2], z0+2.02+v[:, 1]], 1); I.add(v, f)
    for i in range(11):                                              # 부챗살 창날
        a = rad(-66+i*13.2); L_ = 1.55+.55*math.cos(a*1.15)-(.22 if i % 2 else 0); d = np.array([math.sin(a), 0, math.cos(a)]); e = np.array([math.cos(a), 0, -math.sin(a)]); c = np.array([0, Y+.60, z0+1.75]); s = np.array([0., .42, .80, .88, 1.]); w_ = np.array([.030, .030, .034, .075, .001]); dp = np.array([.020, .018, .016, .020, .001]); P = np.stack([c+d*L_*q+e*wi*x1+np.array([0, 1, 0])*di*y1 for q, wi, di in zip(s, w_, dp) for x1, y1 in ((1, 0), (0, -1), (-1, 0), (0, 1))]).reshape(5, 4, 3); I.grid(P, True)
    for s in (-1, 1): v, f = star2(.03, .085); I.add(np.stack([s*.62+v[:, 0], Y-.685-v[:, 2]*.6, z0+.56+v[:, 1]], 1), f)
    B_ = I.out("왕좌_쇠", irn, col, 0, 25)
    # 끝벽과 큰 창
    E = Mesh(); G = Mesh(); yw = 11.6; big = lambda u, z: inarch(np.abs(u)-1.42, z, 1.16, 7.6, 5.4, .8) | (np.hypot(u, z-10.55) < 1.30); holes(E, lambda u, d, z: np.stack([u, yw+d, z], -1), -WX, WX, 0, 14.2, .12, big, .04, 12)
    for s in (-1, 1):
        rib(E, lambda a, b, z, s=s: np.stack([s*1.42+a, yw-.05+b, z], -1), 1.22, .40, .16, 7.6, .8, 20, leg=5.4); E.box((s*1.42-.05, yw-.1, 2.2), (s*1.42+.05, yw+.06, 9.0)); [E.box((s*1.42-1.16, yw-.08, z-.03), (s*1.42+1.16, yw+.05, z+.03)) for z in (3.4, 4.6, 5.8, 7.0)]
    th = np.linspace(0, 2*math.pi, 61); ph = np.linspace(0, 2*math.pi, 11); a, b = np.meshgrid(th, ph, indexing="ij"); E.grid(np.stack([(1.34+.13*np.cos(b))*np.cos(a), yw-.05+.16*np.sin(b), 10.55+(1.34+.13*np.cos(b))*np.sin(a)], -1)); E.grid(np.stack([(.42+.06*np.cos(b))*np.cos(a), yw+.08*np.sin(b), 10.55+(.42+.06*np.cos(b))*np.sin(a)], -1))
    for i in range(8): a = i*math.pi/4; d = np.array([math.cos(a), 0, math.sin(a)]); e = np.array([-math.sin(a), 0, math.cos(a)]); c = np.array([0, yw, 10.55]); E.grid(np.stack([c+d*r+e*.035*x1+np.array([0, .06, 0])*y1 for r in (.42, 1.34) for x1, y1 in ((1, 0), (0, -1), (-1, 0), (0, 1))]).reshape(2, 4, 3), True)
    E.box((-3.0, yw-.30, 1.95), (3.0, yw+.1, 2.20)); Ew = E.out("끝벽", st, col, 0, 32); G.add([[-3.4, yw+.5, 2.], [3.4, yw+.5, 2.], [3.4, yw+.5, 12.4], [-3.4, yw+.5, 12.4]], [[0, 1, 2, 3]]); g = G.out("끝벽_창", gl, col); g.visible_shadow = False; return [D, A, B_, Ew, g]
def candles(col, wax, fl, pts):
    M, F = Mesh(), Mesh(); th = np.arange(14)*2*math.pi/14
    for x, y, z in pts:
        r, h = rng.uniform(.020, .034), rng.uniform(.06, .26); s = np.array([0, .02, .6, 1., 1.02, .98]); q = np.array([1.35, 1.1, 1., 1.02, .8, .1]); M.grid(np.stack([x+r*q[:, None]*np.cos(th)*(1+.06*np.sin(th*3+x*9)), y+r*q[:, None]*np.sin(th), z+h*np.repeat(s[:, None], 14, 1)], -1), True); s = np.linspace(0, 1, 8); q = .011*np.sin(math.pi*np.clip(s*.9+.08, 0, 1))*(1-s**2)+.0004; F.grid(np.stack([x+q[:, None]*np.cos(th), y+q[:, None]*np.sin(th), z+h+.008+.055*np.repeat(s[:, None], 14, 1)], -1), True)
    a = M.out("촛대", wax, col); b = F.out("촛불", fl, col); b.visible_shadow = False; return [a, b]
def rubble(col, st, n, xr, yr, nm):
    M = Mesh(); u, v = np.meshgrid(np.linspace(.02, math.pi-.02, 8), np.arange(12)*2*math.pi/12, indexing="ij")
    for i in range(n):
        r = float(np.clip(rng.lognormal(-3.05, .62), .015, .24)); x = rng.uniform(*xr)*rng.choice([-1, 1]); y = rng.uniform(*yr); d = np.stack([np.sin(u)*np.cos(v), np.sin(u)*np.sin(v), np.cos(u)], -1); k = np.abs(d)**5; bx = (k.sum(-1, keepdims=True))**(-1/5); q = d*bx*(1+.35*(vnz(d.reshape(-1, 3)*2.1+i*3.7, 1., 5).reshape(u.shape)-.5)[..., None])*r*rng.uniform(.6, 1.2, 3); a, b, c = rng.uniform(0, 6.3, 3)*[1, .25, .25]; R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])@np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]]); q = q@R.T; q[..., 2] -= q[..., 2].min()+r*.12; M.grid(q+[x, y, 0], True, True)
    return M.out(nm, st, col, 0, 38)
def embers(col, mat):
    """떠다니는 불티: 시간에 따라 떠오르고 10m 상자 안에서 되풀이된다"""
    n = 120; p = rng.uniform([-3.6, 0, 0], [3.6, PER, 4.4], (n, 3)); me = bpy.data.meshes.new("불티"); me.from_pydata(p.tolist(), [], []); vattr(me, "vel", np.stack([rng.normal(0, .10, n), rng.normal(.0, .10, n), rng.uniform(.10, .42, n)], 1)); fattr(me, "sz", np.clip(rng.lognormal(-6.15, .42, n), .0010, .0048)); fattr(me, "ph", rng.uniform(0, 6.28, n)); o = bpy.data.objects.new("불티", me); col.objects.link(o); g = bpy.data.node_groups.new("불티_흐름", "GeometryNodeTree"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); N = lambda k, **a: (lambda q: ([setattr(q, i, j) for i, j in a.items()], q)[1])(g.nodes.new(k)); L = g.links.new; gi, go = N("NodeGroupInput"), N("NodeGroupOutput"); tm = N("GeometryNodeInputSceneTime"); ps = N("GeometryNodeInputPosition")
    def at(nm, ty): a = N("GeometryNodeInputNamedAttribute", data_type=ty); a.inputs[0].default_value = nm; return a.outputs[0]
    sc_ = N("ShaderNodeVectorMath", operation="SCALE"); L(at("vel", "FLOAT_VECTOR"), sc_.inputs[0]); L(tm.outputs["Seconds"], sc_.inputs["Scale"]); a1 = N("ShaderNodeVectorMath", operation="ADD"); L(ps.outputs[0], a1.inputs[0]); L(sc_.outputs[0], a1.inputs[1]); ph = N("ShaderNodeMath", operation="ADD"); L(tm.outputs["Seconds"], ph.inputs[0]); L(at("ph", "FLOAT"), ph.inputs[1]); sn = N("ShaderNodeMath", operation="SINE"); L(ph.outputs[0], sn.inputs[0]); cb = N("ShaderNodeCombineXYZ"); m_ = N("ShaderNodeMath", operation="MULTIPLY"); L(sn.outputs[0], m_.inputs[0]); m_.inputs[1].default_value = .12; L(m_.outputs[0], cb.inputs[0]); L(m_.outputs[0], cb.inputs[1]); a2 = N("ShaderNodeVectorMath", operation="ADD"); L(a1.outputs[0], a2.inputs[0]); L(cb.outputs[0], a2.inputs[1]); wr = N("ShaderNodeVectorMath", operation="WRAP"); L(a2.outputs[0], wr.inputs[0]); wr.inputs[1].default_value = (3.6, PER, 4.4); wr.inputs[2].default_value = (-3.6, 0, 0)
    sp = N("GeometryNodeSetPosition"); L(gi.outputs[0], sp.inputs[0]); L(wr.outputs[0], sp.inputs["Position"]); ic = N("GeometryNodeMeshIcoSphere"); ic.inputs["Radius"].default_value = 1.; ic.inputs["Subdivisions"].default_value = 1; mt = N("GeometryNodeSetMaterial"); mt.inputs["Material"].default_value = mat.m; L(ic.outputs[0], mt.inputs[0]); ip = N("GeometryNodeInstanceOnPoints"); L(sp.outputs[0], ip.inputs["Points"]); L(mt.outputs[0], ip.inputs["Instance"]); L(at("sz", "FLOAT"), ip.inputs["Scale"]); rz = N("GeometryNodeRealizeInstances"); L(ip.outputs[0], rz.inputs[0]); L(rz.outputs[0], go.inputs[0]); m = o.modifiers.new("흐름", "NODES"); m.node_group = g; me.materials.append(mat.m); o.visible_shadow = False; return o
def comp(sc):
    """렌더 마무리: 불꽃과 눈빛이 번지고, 가장자리가 살짝 어두워진다"""
    g = bpy.data.node_groups.new("합성", "CompositorNodeTree"); g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); n = g.nodes.new; L = g.links.new; rl = n("CompositorNodeRLayers"); gl = n("CompositorNodeGlare"); o = n("NodeGroupOutput")
    for k, v in (("Type", "Bloom"), ("Quality", "Medium"), ("Threshold", 1.1), ("Smoothness", .5), ("Strength", .55), ("Saturation", 1.), ("Size", .62)):
        if k in gl.inputs: gl.inputs[k].default_value = v
    L(rl.outputs["Image"], gl.inputs["Image"]); el = n("CompositorNodeEllipseMask"); bl_ = n("CompositorNodeBlur"); mx = n("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"
    for k, v in (("Size", (1.02, .98)),):
        if k in el.inputs: el.inputs[k].default_value = v
    if "Size" in bl_.inputs: bl_.inputs["Size"].default_value = (260, 260)
    L(el.outputs[0], bl_.inputs[0]); mx.inputs[0].default_value = .42; L(gl.outputs[0], mx.inputs[6]); L(bl_.outputs[0], mx.inputs[7]); L(mx.outputs[2], o.inputs[0]); sc.compositing_node_group = g; sc.render.use_compositing = True
# ---- 조립 ----
def dup(o, col, par, loc): q = bpy.data.objects.new(o.name, o.data); col.objects.link(q); q.location = np.array(o.location)+loc; q.visible_shadow = o.visible_shadow; q.parent = par; [(lambda m: ([setattr(m, k, getattr(s, k)) for k in ("width", "segments", "limit_method", "angle_limit")]))(q.modifiers.new(s.name, "BEVEL")) for s in o.modifiers if s.type == "BEVEL"]; return q
def light(col, n, ty, e, c, loc, tgt=None, par=None, link=None, **k):
    l = bpy.data.lights.new(n, ty); l.energy = e; l.color = c; [setattr(l, a, v) for a, v in k.items()]; o = bpy.data.objects.new(n, l); col.objects.link(o); o.location = loc; o.parent = par
    if tgt is not None: o.rotation_euler = (V(tgt)-V(loc)).to_track_quat("-Z", "Y").to_euler()
    if link: o.light_linking.receiver_collection = link
    return o
def thin(o, ratio, cv):
    """작업 창용 가벼운 모형: 면을 줄이고 그림자 계산에서 뺀다. 렌더에는 원래 모형이 나온다"""
    q = o.copy(); bpy.context.scene.collection.objects.link(q); [q.modifiers.remove(m) for m in list(q.modifiers)]; m = q.modifiers.new("줄이기", "DECIMATE"); m.ratio = ratio
    bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(q.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(q); me.name = "창_"+o.data.name; return me
def scr_light(o, cv):
    q = o.copy(); q.data = o.data.copy(); q.name = "창_"+o.name; q.data.name = q.name; q.data.use_shadow = False; k = .30 if "불윤곽" in o.name else .45 if "화로빛" in o.name else 1.; q.data.energy *= k; [setattr(d.driver, "expression", f"{k}*({d.driver.expression})") for d in (q.data.animation_data.drivers if q.data.animation_data else [])]; cv.objects.link(q); q.hide_render = True; q.hide_viewport = False; return q
def stage(sc, col, who=()):
    """무대를 col에 담는다. who: 인물 전용 조명을 받을 묶음들"""
    w = bpy.data.worlds.new("어둠"); sc.world = w; w.use_nodes = True; b = w.node_tree.nodes["Background"]; b.inputs[0].default_value = (.20,.30,.42,1); b.inputs[1].default_value = .022
    for n in ("stone", "steel", "grime", "wool"): im(n)
    wall = m_stone("돌벽", (.060,.060,.060), (1.05, .46)); pil = m_stone("돌기둥", (.066,.065,.063)); step = m_stone("돌단", (.050,.050,.050), None, .4); irn = m_iron(); gm = m_glass("유리_달쪽", 2.4); gd = m_glass("유리_그늘쪽", .5); gb = m_glass("유리_큰창", 2.1); fl = m_flame(); coal = m_coal(); sh = m_shaft(); ban = m_banner(); m_floor(); emb = m_glow("불티빛", (1.,.20,.022), 9.); wax = T("밀랍"); wax.set(Base_Color=(.20,.15,.09), Roughness=.6, Emission_Color=(1.,.35,.08), Emission_Strength=.10); cf = m_glow("촛불빛", (1.,.44,.12), 14.)
    comp(sc); E1 = bpy.data.objects.new("홀흐름", None); E2 = bpy.data.objects.new("왕좌흐름", None); [col.objects.link(e) or setattr(e, "empty_display_size", .1) for e in (E1, E2)]
    f = Mesh().add([[-WX-.3, -46, 0], [WX+.3, -46, 0], [WX+.3, 34, 0], [-WX-.3, 34, 0]], [[0, 1, 2, 3]]).out("바닥", "돌바닥", col); M, W, L = bay(col); P = [M.out("홀_기둥", "돌기둥", col, 0, 35), W.out("홀_벽", "돌벽", col, 0, 50)]
    for s, g, nm in ((1, gm, "달쪽"), (-1, gd, "그늘쪽")): q = Mesh(); q.add([[s*(WX+.45), 0, 1.9], [s*(WX+.45), PER, 1.9], [s*(WX+.45), PER, 8.], [s*(WX+.45), 0, 8.]], [[0, 1, 2, 3]]); o = q.out("홀_창"+nm, g.m.name, col); o.visible_shadow = False; P.append(o)
    # 빛줄기: 창 높이만 한 넓은 띠가 비스듬히 바닥까지
    vb, fb, uv = [], [], []; dv = np.array([-1.06, 0, -1.]); 
    for y in (2.5, 7.5):
        for dy, k in ((-.52, 1), (-.18, 1), (.18, 1), (.52, 1)): a = np.array([WX, y+dy, 2.4]); c = np.array([WX, y+dy, 7.0]); i = len(vb); vb += [a, a+dv*2.4, c+dv*7.0, c]; uv += [(0, 0), (1, 0), (1, 1), (0, 1)]; fb.append([i, i+1, i+2, i+3])
    me = fast("홀_빛줄기", np.array(vb), np.array(fb), sh.m.name, np.array(uv, float)); sc.collection.objects.unlink(me); col.objects.link(me); me.visible_shadow = False; P.append(me)
    # 깃발: 기둥 안쪽에 드리운다
    vb = []; B_ = Mesh(); rs = []
    for y, s in ((0., 1), (0., -1), (5., 1), (5., -1)):
        u, z = np.meshgrid(np.linspace(-.60, .60, 26), np.linspace(1.9, 6.0, 60), indexing="ij"); wv = .045*np.sin(u*9+y+s)*(1-(z-1.9)/4.6)+.05*(vnz(np.stack([u*2.2, z*.9, u*0+y+s*3], -1).reshape(-1, 3), 1., 6).reshape(u.shape)-.5)*2; B_.grid(np.stack([s*(NX-.62)+wv*1.0, y+u*s, z], -1)); rs.append(np.stack([u, u*0+(y+s)*3.1, z], -1).reshape(-1, 3))
    bo = B_.out("홀_깃발", "깃발천", col, 0, 80); vattr(bo.data, "rest", np.vstack(rs)); P.append(bo); R = Mesh()
    for y, s in ((0., 1), (0., -1), (5., 1), (5., -1)): R.box((s*(NX-.62)-.018, y-.72, 5.98), (s*(NX-.62)+.018, y+.72, 6.02)); [R.box((min(s*(NX-.62), s*(NX-.3)), y+q-.012, 5.99), (max(s*(NX-.62), s*(NX-.3)), y+q+.012, 6.01)) for q in (-.4, .4)]
    P.append(R.out("홀_깃대", "홀_쇠", col)); P.append(rubble(col, "돌단", 90, (3.2, 7.9), (0, PER), "홀_부스러기")); em = embers(col, emb); bz = brazier(col, "홀_쇠", "숯불", "불꽃"); KS = range(-4, 4)
    for k in KS:
        for o in P: q = dup(o, col, E1, (0, k*PER, 0)); q.hide_viewport = k < -2
        for j, (x, y) in enumerate(((-3.35, 2.5), (3.35, 7.5))):
            for o in bz: dup(o, col, E1, (x, y+k*PER, 0)).hide_viewport = k < -2
            if -3 <= k <= 2: q = light(col, f"화로빛{k}{j}", "POINT", 190, FIRE, (x, y+k*PER, 1.62), par=E1, shadow_soft_size=.16); d = q.data.driver_add("energy").driver; d.expression = f"185+24*sin(frame*.83+{k*2.1+j:.1f})+16*sin(frame*1.9+{j*1.7+k:.1f})"; q.data.shadow_maximum_resolution = .06; q.hide_viewport = k not in (-1, 0)
    for k in (-1, 0): q = bpy.data.objects.new("불티", em.data); col.objects.link(q); q.location = (0, k*PER, 0); q.parent = E1; q.visible_shadow = False; m = q.modifiers.new("흐름", "NODES"); m.node_group = em.modifiers[0].node_group
    [bpy.data.objects.remove(o) for o in P+list(bz)+[em]]
    T_ = throne(col, "돌단", "홀_쇠", gb.m.name); c = []
    for s in (-1, 1):
        for i in range(4): c += [(s*rng.uniform(1.5, 2.75-i*.34), 4.4+i*.38+rng.uniform(.06, .30), (i+1)*.16) for _ in range(5)]
        c += [(s*rng.uniform(1.0, 2.0), rng.uniform(6.2, 7.6), .64) for _ in range(9)]
    T_ += candles(col, wax.m.name, cf.m.name, c)
    for o in T_: o.parent = E2
    light(col, "촛불무리L", "POINT", 22, FIRE, (-2.0, 5.3, 1.1), par=E2, shadow_soft_size=.35); light(col, "촛불무리R", "POINT", 22, FIRE, (2.0, 5.3, 1.1), par=E2, shadow_soft_size=.35); light(col, "큰창빛", "AREA", 260, MOON, (0, 11.2, 7.2), (0, 3.0, 0), par=E2, shape="RECTANGLE", size=4.6, size_y=6.5)
    for o in T_[3:5]: q = bpy.data.objects.new("먼끝", o.data); col.objects.link(q); q.rotation_euler = (0, 0, math.pi); q.location = (0, -30, 0); q.visible_shadow = o.visible_shadow      # 반대쪽 끝도 같은 벽으로 닫는다
    light(col, "왕좌빛", "SPOT", 260, FIRE, (0, 4.9, .8), (0, 7.2, 2.6), par=E2, spot_size=rad(70), spot_blend=1., shadow_soft_size=.3); light(col, "달빛", "SUN", 1.5, MOON, (6, 3, 9), (6-1.06, 3, 8), angle=.012)
    ln = bpy.data.collections.new("인물빛"); [ln.children.link(c) for c in who]; K = dict(link=ln, shape="RECTANGLE")
    for a in (light(col, "주광", "AREA", 160, (1.,.82,.64), (-3.1,-1.55,2.55), (0,-.15,1.30), size=.45, size_y=1.2, **K), light(col, "얼굴빛", "AREA", 21, (1.,.74,.54), (.55,-2.3,1.10), (0,-.3,1.80), size=.9, size_y=.9, **K), light(col, "달윤곽R", "AREA", 250, (.74,.85,1.), (3.0,.75,2.8), (0,-.1,1.35), size=.45, size_y=1.9, **K), light(col, "불윤곽L", "AREA", 150, (1.,.47,.17), (-2.8,1.2,1.2), (0,-.1,1.05), size=.45, size_y=1.6, **K), light(col, "윗빛", "AREA", 22, (.74,.85,1.), (.3,.9,4.2), (0,-.1,1.4), size=1.1, size_y=1.1, **K), light(col, "아래채움", "AREA", 3.5, (.55,.70,.95), (1.6,-3.,.5), (0,-.15,.9), size=2., size_y=1., **K)): a.visible_camera = False
    for o in col.objects:
        if o.type == "LIGHT" and not o.name.startswith("화로"): o.data.shadow_maximum_resolution = .008 if o.name in ("주광", "달윤곽R") else .03      # 작업 창의 그림자 부담을 줄인다(렌더에는 영향 없음)
    sc.eevee.shadow_pool_size = "1024"; light(col, "바닥빛", "SPOT", 95, MOON, (1.6, 2.4, 6.2), (0, -.2, 0), spot_size=rad(38), spot_blend=.9, shadow_soft_size=.35)
    # 작업 창용 조명: 그림자는 주조명 하나만. 나머지는 그림자 없는 사본을 쓰고 렌더에는 나오지 않는다
    cv = bpy.data.collections.new("화면용조명"); col.children.link(cv); keep = ("달윤곽R", "불윤곽L", "얼굴빛", "바닥빛", "큰창빛", "촛불무리L", "화로빛-10", "화로빛-11", "화로빛00", "화로빛01")
    for o in [o for o in col.objects if o.type == "LIGHT" and o.name != "주광"]: o.name in keep and scr_light(o, cv); o.hide_viewport = True
    LT = {}
    for o in [o for o in col.objects if o.type == "MESH"]:
        ra = next((v for k, v in (("홀_기둥", .09), ("홀_벽", .10), ("홀_깃발", .10), ("홀_부스러기", .20), ("끝벽_창", 0), ("끝벽", .22), ("먼끝", .22), ("화로불꽃", .35), ("화로숯", .3), ("화로", .5), ("촛대", .35), ("촛불", .35)) if o.name.startswith(k)), 0)
        if not ra or len(o.data.polygons) < 100: continue
        if o.data.name not in LT: LT[o.data.name] = thin(o, ra, cv)
        if not o.hide_viewport: q = o.copy(); q.data = LT[o.data.name]; q.name = "창_"+o.name; cv.objects.link(q); q.hide_render = True; q.visible_shadow = False; o.hide_viewport = True
    print("INS 작업 창용 성 면", sum(len(o.data.polygons) for o in cv.objects if o.type == "MESH"), "렌더용", sum(len(o.data.polygons) for o in col.objects if o.type == "MESH"))
    return f
