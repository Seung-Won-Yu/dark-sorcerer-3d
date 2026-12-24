"""왕좌 꾸밈: 등받이 조각과 달아오른 별 문양, 양옆 화로, 두건 쓴 석상 둘, 벽으로 뻗은 쇠사슬, 계단을 타고 오르는 융단, 바닥을 기는 안개"""
import bpy, math, os, numpy as np
from hall import *; import hall, power as PW
z0, Y = .64, 6.95
def chain(M_, a, b, sag, r=.011, L=.105, W=.034):
    """두 점 사이에 늘어진 쇠사슬. 고리를 번갈아 세운다"""
    a, b = np.array(a, float), np.array(b, float); u = np.linspace(0, 1, 400); C = a+(b-a)*u[:, None]-np.array([0, 0, 1.])*(sag*4*u*(1-u))[:, None]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; n = int(s[-1]/(L*.74)); th = np.arange(16)*2*math.pi/16; ph = np.arange(6)*2*math.pi/6
    for i in range(n):
        q = (i+.5)/n*s[-1]; c = np.array([np.interp(q, s, C[:, k]) for k in range(3)]); d = un1(np.array([np.interp(min(q+.02, s[-1]), s, C[:, k])-np.interp(max(q-.02, 0), s, C[:, k]) for k in range(3)])); e = un1(np.cross(d, [0, 0, 1.])); f = np.cross(e, d); a_ = rad(12+(90 if i % 2 else 0)+7*math.sin(i*1.7)); w = e*math.cos(a_)+f*math.sin(a_); nn = np.cross(d, w); x, y = np.cos(th), np.sin(th); P = c+d*((L/2-W/2)*np.sign(x)*(np.abs(x) > .05)+W/2*x)[:, None]+w*(W/2*y)[:, None]; o_ = d*x[:, None]+w*y[:, None]; M_.grid(np.concatenate([(P[:, None]+(o_[:, None]*np.cos(ph)[None, :, None]+nn[None, None]*np.sin(ph)[None, :, None])*r)]*1+[(P[:1, None]+(o_[:1, None]*np.cos(ph)[None, :, None]+nn[None, None]*np.sin(ph)[None, :, None])*r)]), True)
def back(col):
    """등받이: 겹테 아치, 별에서 뻗는 살, 아래쪽 반기둥, 좌판 앞 아치 돋을새김"""
    I, G_, S_ = Mesh(), Mesh(), Mesh(); y = Y+.335; fn = lambda a, b, z: np.stack([a, y+b, z], -1)
    rib(I, fn, .485, .040, .040, z0+1.95, .9, 18, leg=1.38); rib(I, fn, .405, .018, .022, z0+1.95, .9, 18, leg=1.30); rib(G_, fn, .447, .016, .010, z0+1.95, .9, 18, leg=1.34)
    c = np.array([0, z0+2.02]); v, f = hall.star2(.016, .375); G_.add(np.stack([v[:, 0], y-.006-v[:, 2], c[1]+v[:, 1]], 1), f); th = np.linspace(0, 2*math.pi, 61); ph = np.linspace(0, 2*math.pi, 9); A, B = np.meshgrid(th, ph, indexing="ij")
    for R, r, M_ in ((.250, .010, I), (.205, .006, G_)): M_.grid(np.stack([(R+r*np.cos(B))*np.cos(A), y-.010-r*np.sin(B), c[1]+(R+r*np.cos(B))*np.sin(A)], -1), False, True)
    for i in range(7): x = -.33+i*.11; t = np.linspace(-math.pi/2, math.pi/2, 9); zz = np.array([z0+.40, z0+.44, z0+.48, z0+1.36, z0+1.40, z0+1.50]); rr = np.array([.050, .050, .036, .036, .050, .012]); S_.grid(np.stack([x+rr[:, None]*np.sin(t), y+.004-rr[:, None]*np.cos(t), np.repeat(zz[:, None], 9, 1)], -1), False, True)
    for s in (-1, 1):
        for k in range(4): v, f = hall.star2(.030, .070); I.add(np.stack([s*.70+v[:, 0], Y+.295-v[:, 2]*.7, z0+1.02+k*.36+v[:, 1]], 1), f)
        for k in range(3): S_.box((s*.70-.145, Y+.285, z0+.86+k*.72), (s*.70+.145, Y+.60, z0+.90+k*.72))
        t = np.linspace(0, 1, 9)[:, None]; u = np.arange(10)*2*math.pi/10                                   # 팔걸이 끝의 갈고리 발톱
        for j in (-1, 0, 1): ce = np.stack([s*.62+j*.085+0*t[:, 0], Y-.66-.10*np.sin(t[:, 0]*2.2), z0+.76-.27*t[:, 0]**1.3], 1); r = .030*(1-t)**.7+.002; I.grid(np.stack([ce[:, :1]+r*np.cos(u), ce[:, 1:2]+r*np.sin(u), np.repeat(ce[:, 2:], 10, 1)], -1), True, True)
    for x in (-.31, 0., .31): rib(I, lambda a, b, z, x=x: np.stack([x+a, Y-.522+b, z], -1), .115, .030, .022, z0+.20, .7, 10, leg=.08); v, f = hall.star2(.016, .055); I.add(np.stack([x+v[:, 0], Y-.523-v[:, 2]*.7, z0+.205+v[:, 1]], 1), f)
    return [I.out("왕좌_조각", "홀_쇠", col, 0, 30), S_.out("왕좌_반기둥", "돌단", col, 0, 35), G_.out("왕좌_불문양", m_line().m.name, col, 0, 40)]
def m_line():
    """돌 틈에 스민 불빛: 숨 쉬듯 밝아졌다 어두워진다"""
    t = T("왕좌불빛"); x = X(t); p = t.n("TexCoord").outputs["Object"]; tm = t.n("Value"); d = tm.outputs[0].driver_add("default_value").driver; d.expression = "1+.30*sin(frame*.052)+.10*sin(frame*.31)"; n = t.noise(p, 6., 4, .65); k = x.mul(t.mr(n, .42, .64, .05, 1.), tm.outputs[0]); t.set(Base_Color=(.01,.008,.007), Roughness=.8, Emission_Color=t.mix(t.mr(k, .3, 1.), (1.,.05,.004), (1.,.24,.035)), Emission_Strength=x.mul(k, 2.3)); return t
def m_velvet(name, a, b, gold=None):
    t = T(name); x = X(t); p = t.n("TexCoord").outputs["Object"]; W = box_(t, "wool", .6, p); G = box_(t, "grime", 1.3, p); c = t.mix(t.mr(W[1], .1, .9), a, b); X_ = x.abs(t.xyz(p)[0])
    if gold: em = x.mx(t.mr(x.abs(x.sub(X_, gold)), .016, .010), t.mr(x.abs(x.sub(X_, gold-.055)), .008, .004)); c = t.mix(x.mul(em, .8), c, (.115,.075,.026))
    c = t.mix(x.mul(G[0], .55), c, tuple(q*.3 for q in a)); t.set(Base_Color=c, Roughness=.9, Specular_IOR_Level=.15, Sheen_Weight=.35, Sheen_Roughness=.5, Normal=t.bump(W[0], .003, .7)); fog(t); lite(t, tuple(q*.8 for q in b), .6, .9, "wool"); return t
def rug(col):
    """계단을 타고 오르는 융단과 좌판 방석"""
    P = [(4.10, .006), (4.385, .006)]
    for i in range(4): e = 4.4+i*.38; h = (i+1)*.16; P += [(e-.014, h-.150), (e-.014, h-.012), (e+.002, h+.008), (e+.05, h+.010)]+([(e+.355, h+.010)] if i < 3 else [(6.36, h+.010)])
    P = np.array(P); x = np.linspace(-.74, .74, 25); wv = lambda q: .004*np.sin(q*9+P[:, :1]*3)*(np.abs(q) > .5); M_ = Mesh(); M_.grid(np.stack([np.repeat(x[None], len(P), 0), np.repeat(P[:, :1], 25, 1), P[:, 1:]+np.abs(wv(x[None]))], -1), False, True); a = M_.out("왕좌_융단", m_velvet("융단", (.020,.0032,.0030), (.085,.0120,.0105), .69).m.name, col, 0, 60)
    u, v = np.meshgrid(np.linspace(-1, 1, 25), np.linspace(-1, 1, 25), indexing="ij"); h = (1-np.abs(u)**5)*(1-np.abs(v)**5); K = Mesh(); K.grid(np.stack([.47*u, Y-.10+.40*v, z0+.38+.085*np.clip(h, 0, 1)**.45-.014*np.exp(-(u**2+v**2)/.20)], -1)); b = K.out("왕좌_방석", "융단", col, 0, 80); return [a, b]
def statues(col, cv):
    """양옆에 선 거대한 석상. 자기 모습을 돌로 깎아 세웠다"""
    q = dict(np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "statue.npz"))); f_ = np.sort(q["f"], 1); a_ = np.linalg.norm(np.cross(q["v"][f_[:, 1]]-q["v"][f_[:, 0]], q["v"][f_[:, 2]]-q["v"][f_[:, 0]]), axis=1) > 1e-9; u_ = np.zeros(len(f_), bool); u_[np.unique(f_, axis=0, return_index=True)[1]] = True; q["f"] = q["f"][a_ & u_]; st = m_stone("석상돌", (.074,.072,.068)); me = bpy.data.meshes.new("석상"); me.from_pydata((q["v"]*1.92).tolist(), [], q["f"].tolist()); me.polygons.foreach_set("use_smooth", [True]*len(q["f"])); me.set_sharp_from_angle(angle=rad(42)); me.materials.append(st.m); out = []; B_ = Mesh()
    for a, b, w in ((0, .16, .95), (.16, .24, .88), (.24, .30, .82), (.30, 1.02, .74), (1.02, 1.08, .82), (1.08, 1.20, .90)): B_.box((-w, -w, a), (w, w, b))
    for k in range(4): a = k*math.pi/2; v, f = hall.star2(.05, .27); v = np.stack([v[:, 0], -.745-v[:, 2]*.6, .66+v[:, 1]], 1); v = np.stack([v[:, 0]*math.cos(a)-v[:, 1]*math.sin(a), v[:, 0]*math.sin(a)+v[:, 1]*math.cos(a), v[:, 2]], 1); B_.add(v, f)
    p0 = B_.out("석상받침", "돌단", col, .012)
    for s in (-1, 1):
        o = bpy.data.objects.new("석상", me); col.objects.link(o); o.location = (s*4.15, 7.75, 1.20); o.scale = (-s, 1, 1); o.rotation_euler = (0, 0, -s*rad(20)); out.append(o); p = p0 if s < 0 else dup(p0, col, None, (0, 0, 0)); p.location = (s*4.15, 7.75, 0); p.rotation_euler = (0, 0, -s*rad(20)); out.append(p)
    return out
def mist(col, E1):
    """바닥을 기는 안개. 렌더에만 나온다"""
    n = 40; r = np.random.default_rng(17); sx = r.choice((-1, 1), n); P = np.stack([sx*r.uniform(1.9, 7.6, n), r.uniform(0, PER, n), r.uniform(.10, .30, n)], 1); w = r.uniform(1.7, 3.4, n); m = PW.m_puff("안개", (.55, .60, .66), None, 1.); me = bpy.data.meshes.new("안개판"); me.from_pydata([(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)], [], [(0, 1, 2, 3)]); me.uv_layers.new(name="UVMap").data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1]); me.materials.append(m); cd = bpy.data.objects.new("안개판", me)
    with PW.GN("바닥안개", P, col, sz=w, fs=r.uniform(0, 9, n), de=r.uniform(.10, .24, n)) as g: t = PW.secs(); p = PW.E(PW.nd("GeometryNodeInputPosition").outputs[0]); p = p+PW.xyz(PW.sn(t*.21+PW.at("fs"))*.35, PW.sn(t*.17+PW.at("fs")*2.)*.35, 0.); s = PW.at("sz"); g.go(p, cd, PW.xyz(s, s*.36, 1.), PW.tocam(p, 0.), None, True, (("fa", PW.at("de")), ("ft", t*.5)))
    o = PW.only_cam(g.o); q = o.copy(); col.objects.link(q)
    for a, k in ((o, 0), (q, -1)): a.parent = E1; a.location = (0, k*PER, 0); a.hide_viewport = True
def make(sc):
    col = bpy.data.collections["무대"]; cv = bpy.data.collections["화면용조명"]; E1, E2 = bpy.data.objects["홀흐름"], bpy.data.objects["왕좌흐름"]; O = back(col)+rug(col); C_ = Mesh()
    for s in (-1, 1): chain(C_, (s*.72, Y+.50, z0+2.9), (s*4.0, 9.6, 6.7), .9); chain(C_, (s*.72, Y+.50, z0+2.2), (s*3.9, 9.4, 4.2), .7)
    O.append(C_.out("왕좌_사슬", "홀_쇠", col, 0, 60)); S_ = statues(col, cv); O += S_; bz = brazier(col, "홀_쇠", "숯불", "불꽃")
    for s in (-1, 1):
        for o in bz: O.append(dup(o, col, None, (s*1.66, 6.35, z0)))
        l = hall.light(col, "왕좌화로빛"+"LR"[s > 0], "POINT", 105, FIRE, (s*1.66, 6.30, z0+1.62), shadow_soft_size=.16); d = l.data.driver_add("energy").driver; d.expression = f"100+13*sin(frame*.77+{s*2.1})+9*sin(frame*1.83+{s})"; O.append(l); q = scr_light(l, cv); O.append(q); l.hide_viewport = True
        l = hall.light(col, "석상빛"+"LR"[s > 0], "SPOT", 430, FIRE, (s*2.9, 4.9, .35), (s*4.15, 7.75, 3.7), spot_size=rad(60), spot_blend=.9, shadow_soft_size=.12); O.append(l); l.hide_viewport = True
    [bpy.data.objects.remove(o) for o in bz]
    for o in O: o.parent = E2
    LT = {}
    for o in [o for o in O if o.type == "MESH"]:                              # 작업 창에는 줄인 모형
        o.visible_shadow = o.visible_shadow and "불꽃" not in o.name
        if len(o.data.polygons) < 1500: continue
        if o.data.name not in LT: LT[o.data.name] = hall.thin(o, .12 if "석상" in o.name else .35, cv)
        q = o.copy(); q.data = LT[o.data.name]; q.name = "창_"+o.name; cv.objects.link(q); q.hide_render = True; q.visible_shadow = False; o.hide_viewport = True
    b = bpy.data.lights["왕좌빛"]; b.energy = 170; mist(col, E1); print("INS 왕좌 꾸밈 면", sum(len(o.data.polygons) for o in O if o.type == "MESH"))
