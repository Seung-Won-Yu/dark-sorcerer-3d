"""재질: 그을리고 긁힌 강철, 해진 모직 망토, 기름때 묻은 가죽. 세부는 질감 지도(texgen.py)에서 읽는다"""
import tk, kit; from tk import *; import ornament
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "질감"); M_ = {}
def im(n):
    if n not in M_: x = bpy.data.images.load(os.path.join(DIR, n+".png")); x.colorspace_settings.name = "Non-Color"; x.name = "질감_"+n; x.pack(); M_[n] = x
    return M_[n]
def quiet(): kit.engrave = lambda t: (0., 0., 0.); IMG["grain"] = ornament.image("문양_결", ornament.get("grain", ornament.grain))
class X:
    """식을 짧게 쓰기 위한 도우미"""
    def __init__(s, t): s.t = t
    def mul(s, *a): return a[0] if len(a) == 1 else s.t.math("MULTIPLY", a[0], s.mul(*a[1:]))
    def add(s, *a): return a[0] if len(a) == 1 else s.t.math("ADD", a[0], s.add(*a[1:]))
    def sub(s, a, b): return s.t.math("SUBTRACT", a, b)
    def inv(s, a): return s.t.math("SUBTRACT", 1., a)
    def mx(s, *a): return a[0] if len(a) == 1 else s.t.math("MAXIMUM", a[0], s.mx(*a[1:]))
    def mn(s, a, b): return s.t.math("MINIMUM", a, b)
    def cl(s, a): return s.t.math("ADD", a, 0., clamp=True)
    def abs(s, a): return s.t.math("ABSOLUTE", a)
    def tex(s, n, u, v): return kit.tex(s.t, im(n), u, v)
    def st(s, p, k, d=4, r=.6, loc=(0, 0, 0)): m = s.t.n("Mapping"); s.t.l(p, m.inputs["Vector"]); m.inputs["Scale"].default_value = k; m.inputs["Location"].default_value = loc; return s.t.noise(m.outputs[0], 1., d, r)
    def tri(s, n, k, off=0.):
        """원래 자세의 위치로 세 방향에서 입힌다. 동작 중에도 무늬가 미끄러지지 않는다"""
        x, y, z = s.t.xyz(s.t.attr("rest", "Vector")); w = s.t.xyz(s.t.attr("tri", "Vector")); f = lambda a, o=0.: s.add(s.mul(a, 1/k), off+o); A = s.tex(n, f(x), f(z)); B = s.tex(n, f(y, .37), f(z, .11)); C = s.tex(n, f(x, .21), f(y, .53)); return [s.add(s.mul(A[i], w[1]), s.mul(B[i], w[0]), s.mul(C[i], w[2])) for i in range(3)]
def uvw(t, x, k, rot=0.):
    """판의 펼친 좌표(미터). 펼친 좌표가 없는 작은 부품은 위치로 대신한다"""
    u = t.xyz(t.n("UVMap").outputs[0]); r = t.xyz(t.attr("rest", "Vector")); no = t.math("LESS_THAN", x.add(x.abs(u[0]), x.abs(u[1])), 1e-6); a = t.mixf(no, u[0], x.add(r[0], r[1])); b = t.mixf(no, u[1], r[2]); o = t.attr("rnd"); c, s = math.cos(rot)/k, math.sin(rot)/k
    return x.add(x.mul(a, c), x.mul(b, -s), x.mul(o, 5.3)), x.add(x.mul(a, s), x.mul(b, c), x.mul(o, 3.1))
def steel(name, dark, bare, edge=(.60,.585,.56), r=(.17,.50), wear=1., scr=1., rust=.5, ham=1., tile=.25, slit=False, sut=1., gr=.62, vary=.0):
    """강철: 검게 그을린 막, 문질러 드러난 쇠, 닳은 모서리, 골의 때와 녹, 여러 굵기의 긁힘, 두드린 면의 잔물결"""
    t = T(name); x = X(t); p0 = t.attr("rest", "Vector"); ad = t.n("VectorMath", operation="ADD"); t.l(p0, ad.inputs[0]); cb = t.n("CombineXYZ"); t.l(x.mul(t.attr("rnd"), 7.), cb.inputs[0]); t.l(cb.outputs[0], ad.inputs[1]); p = ad.outputs[0]
    cav = t.attr("cav"); trim = t.attr("trim"); A = x.tex("steel", *uvw(t, x, tile)); B = x.tex("steel", *uvw(t, x, tile*.57, 1.1)); G = x.tex("grime", *uvw(t, x, .42, math.pi/2)); n1 = t.noise(p, 7, 5, .62); n2 = t.noise(p, 90, 5, .68); brk = x.sub(n2, .5)
    scrs = x.cl(x.mul(x.mx(A[0], x.mul(B[0], .75)), 1.9*scr)); bareM = x.cl(x.add(t.mr(x.add(x.mul(n1, .55), x.mul(A[1], .45), x.mul(trim, .10)), .44, .66), 0.)); ed = x.mul(t.mr(x.add(x.mul(cav, -1.), x.mul(brk, 1.3*gr), x.mul(x.sub(A[1], .5), .5*gr)), .22, .72), wear); ed = x.cl(ed)
    di = t.mr(x.add(cav, x.mul(brk, .9*gr), x.mul(x.sub(G[0], .35), .45*gr)), .12, .80); soot = x.mul(x.mx(G[0], x.mul(G[1], .8)), .62*sut); ru = x.mul(t.mr(x.add(x.mul(cav, .55), x.mul(A[2], .75), x.mul(x.sub(n1, .5), 1.5)), .52, .86), rust); pit = A[2]
    c = t.mix(bareM, dark, bare); c = t.mix(x.mul(soot, x.inv(ed)), c, tuple(q*.34 for q in dark)); c = t.mix(x.mx(ed, x.mul(scrs, .85)), c, edge); c = t.mix(x.mul(ru, .85), c, t.mix(t.mr(n2, .35, .65), (.050,.017,.006), (.150,.052,.016))); c = t.mix(x.mul(di, .93), c, (.0085,.0070,.0055))
    if vary: c = tone(t, x, c, vary)
    ro = t.mr(x.add(x.mul(A[1], .7), x.mul(n2, .3)), .22, .78, *r); ro = x.add(ro, x.mul(soot, .22), x.mul(bareM, -.04)); ro = t.mixf(x.mx(ed, scrs), ro, .20); ro = t.mixf(x.mx(ru, di), ro, .82); me = x.sub(1., x.mx(x.mul(ru, .85), x.mul(di, .8)))
    h = x.add(x.mul(scrs, -.55), x.mul(pit, -.35), x.mul(n2, .10)); no = t.bump(h, .00045, .8, t.bump(x.add(t.noise(p, 17, 2, .45), x.mul(t.noise(p, 46, 1, .4), .35)), .0030, .34*ham)); t.set(Base_Color=c, Metallic=me, Roughness=ro, Normal=no)
    if slit: s_ = t.attr("slit"); t.set(Base_Color=t.mix(s_, c, (.0008,.0008,.0008)), Metallic=x.mul(me, x.inv(s_)), Roughness=t.mixf(s_, ro, .95))
    with Screen(t):
        A = x.tex("steel", *uvw(t, x, tile)); G = x.tex("grime", *uvw(t, x, .42, math.pi/2)); ed = x.cl(x.mul(t.mr(x.add(x.mul(cav, -1.), x.mul(x.sub(A[1], .5), .9)), .22, .72), wear)); di = t.mr(x.add(cav, x.mul(x.sub(G[0], .35), .5*gr)), .12, .80); sc = x.cl(x.mul(A[0], 1.9*scr)); so = x.mul(x.mx(G[0], x.mul(G[1], .8)), .62*sut); ru = x.mul(t.mr(x.add(x.mul(cav, .55), x.mul(A[2], .9)), .55, .9), rust)
        c = t.mix(t.mr(x.add(A[1], x.mul(trim, .10)), .40, .72), dark, bare); c = t.mix(so, c, tuple(q*.34 for q in dark)); c = t.mix(x.mx(ed, x.mul(sc, .85)), c, edge); c = t.mix(x.mul(ru, .85), c, (.095,.033,.011)); c = t.mix(x.mul(di, .93), c, (.0085,.0070,.0055)); c = tone(t, x, c, vary) if vary else c; ro = x.add(t.mr(A[1], .2, .8, *r), x.mul(so, .22)); ro = t.mixf(ed, ro, .22); ro = t.mixf(di, ro, .82); t.set(Base_Color=c, Metallic=x.sub(1., x.mul(di, .8)), Roughness=ro, Normal=t.bump(sc, .0004, .5))
        if slit: s_ = t.attr("slit"); t.set(Base_Color=t.mix(s_, c, (.0008,.0008,.0008)), Metallic=x.mul(x.sub(1., x.mul(di, .8)), x.inv(s_)), Roughness=t.mixf(s_, ro, .95))
    return t
def tone(t, x, c, k):
    """같은 부품이라도 조각마다 밝기와 그을린 정도가 다르다"""
    o = t.math("FRACT", x.mul(t.attr("rnd"), 7.31)); o2 = t.math("FRACT", x.mul(t.attr("rnd"), 3.17)); m = t.n("Mix", data_type="RGBA", blend_type="MULTIPLY"); t.put(m.inputs[0], 1.); t.put(m.inputs[6], c); cb = t.n("CombineXYZ"); v = t.mixf(o, 1.-k, 1.+k*.45); [t.put(cb.inputs[i], x.mul(v, t.mixf(t.mr(o2, .55, 1.), 1., q))) for i, q in enumerate((1.04, .93, .82))]; t.put(m.inputs[7], cb.outputs[0]); return m.outputs[2]
def wool(name, col, fade, mud=(.0150,.0118,.0082)):
    """두꺼운 모직: 능직 실, 바랜 주름 등, 골의 그늘, 물때와 진흙, 해지고 찢긴 단"""
    t = T(name); x = X(t); p = t.attr("rest", "Vector"); X_, Y_, Z_ = t.xyz(p); cav = t.attr("cav"); hm = x.sub(.06, t.attr("hemi")); hb = x.sub(.30, t.attr("hemb")); n1 = t.noise(p, 3.6, 5, .6); n2 = t.noise(p, 22, 5, .65)
    # 찢긴 단: 세로로 길게 뜯기고 실오라기가 남는다
    rip = x.st(p, (30, 30, 3.2), 3, .55); th = x.st(p, (620, 620, 34), 2, .5); deep = x.add(x.mul(t.mr(rip, .50, .74), .105), x.mul(t.mr(x.st(p, (95, 95, 9), 3, .6, (4, 2, 1)), .42, .74), .026), x.mul(x.sub(th, .30), .020)); cutb = t.math("GREATER_THAN", hb, deep)
    sl = x.st(p, (46, 46, 4.2), 2, .5, (7, 3, 5)); slot = x.mul(t.mr(hb, .30, .10), t.math("GREATER_THAN", x.add(sl, x.mul(x.sub(th, .5), .05)), .735)); keep = x.mul(cutb, x.inv(slot)); near = t.mr(x.sub(hb, deep), .020, .0)
    # 끈 단과 등판 자수(바랜 청동 실)
    band = lambda c0, w: t.mr(x.abs(x.sub(hm, c0)), w, w*.55); cord = x.mx(band(.0115, .0022), band(.0330, .0020)); tape = t.mr(x.abs(x.sub(hm, .0222)), .0110, .0095); tw = t.noise(p, 620, 2, .5); worn = t.mr(x.add(x.mul(n2, .7), x.mul(n1, .3)), .40, .56)
    zc = x.sub(Z_, 1.130); rr = t.math("SQRT", x.add(x.mul(X_, X_), x.mul(zc, zc))); an = t.math("ARCTAN2", X_, zc); a4 = t.math("PINGPONG", an, math.pi/4); a8 = x.sub(math.pi/4, a4); ray = lambda a, R, b: x.sub(x.sub(b, x.mul(rr, t.math("COSINE", a), b/R)), x.mul(rr, t.math("SINE", a)))
    r4, r8 = ray(a4, .182, .034), ray(a8, .124, .027); sd = x.mx(r4, r8); on = t.math("GREATER_THAN", t.attr("emb"), .5); ringe = lambda R, w: t.mr(x.abs(x.sub(rr, R)), w, w*.6); star = t.mr(sd, .0, .0012); rim_ = x.mul(star, t.mr(sd, .0052, .0036)); rg = x.mx(ringe(.206, .0030), ringe(.222, .0016), x.mul(ringe(.074, .0024), x.inv(star))); em = x.mul(on, x.mx(star, rg))
    side = t.mr(x.mul(t.math("SINE", x.mul(an, 4.)), x.sub(x.mul(t.math("GREATER_THAN", r4, r8), 2.), 1.)), -.05, .05); thread = t.mix(rim_, t.mix(side, (.030,.023,.012), (.092,.070,.034)), (.130,.100,.052))
    def paint(W, G, lite):
        """실 → 바램 → 골 → 얼룩 → 진흙 순서로 쌓는다"""
        dk = tuple(q*.42 for q in col); c = t.mix(t.mr(W[1], .15, .85), dk, tuple(q*1.25 for q in col)); c = t.mix(x.mul(t.mr(n1, .36, .68), .50), c, dk); fd = x.cl(x.mul(t.mr(x.add(x.mul(cav, -1.), x.mul(x.sub(n2, .5), 1.1), x.mul(W[2], .35)), .16, .95), .72)); c = t.mix(fd, c, fade); c = t.mix(x.mul(t.mr(cav, .08, .85), .80), c, tuple(q*.16 for q in col))
        c = t.mix(x.mul(t.mr(W[0], .42, .12), .70), c, tuple(q*.12 for q in col)) if not lite else c; c = t.mix(x.mul(G[0], .46), c, tuple(q*.40+.0012 for q in col))
        c = t.mix(x.mul(tape, .5), c, dk); c = t.mix(x.mul(cord, t.math("ADD", .30, x.mul(worn, .62))), c, t.mix(tw, (.022,.017,.009), (.098,.074,.036))); c = t.mix(x.mul(em, x.add(.35, x.mul(worn, .60))), c, thread)
        mz = x.mul(t.mr(Z_, .62, .02), t.mr(x.add(x.mul(n1, .5), x.mul(n2, .3), x.mul(G[1], .30), x.mul(t.mr(Z_, .40, .0), .30)), .40, .78)); c = t.mix(x.mul(mz, .88), c, t.mix(n2, mud, tuple(q*2.4 for q in mud))); c = t.mix(x.mul(G[2], t.mr(Z_, .9, .1), .8), c, mud); return t.mix(x.mul(near, .62), c, tuple(q*.9+.004 for q in fade)), mz
    W, G = x.tri("wool", .19), x.tri("grime", .70); c, mz = paint(W, G, False); satin = x.mul(em, x.add(1.1, x.mul(t.mr(sd, .0, .020), 2.2), x.mul(t.math("SINE", x.mul(rr, 2600.)), .5)))
    # 큰 주름 위의 잔주름: 접혔던 자국이 날카롭게 남는다
    cr = x.abs(x.sub(x.st(p, (9, 9, 4.5), 2, .45, (1, 5, 2)), .5)); cr2 = x.abs(x.sub(x.st(p, (26, 26, 19), 2, .45, (3, 1, 7)), .5)); fold = x.add(x.mul(t.mr(cr, .0, .13), 1.), x.mul(t.mr(cr2, .0, .16), .16), x.mul(t.noise(p, 9, 3, .5), .9)); no = t.bump(x.add(W[0], x.mul(satin, .5), x.mul(cord, x.add(1.0, tw)), x.mul(near, W[1])), .0013, 1., t.bump(fold, .0050, .60, t.bump(t.mr(hm, .0275, .0240), .0030, .9)))
    t.set(Base_Color=c, Roughness=.93, Specular_IOR_Level=.14, Sheen_Weight=t.mixf(mz, .16, .03), Sheen_Roughness=.45, Sheen_Tint=(.70,.80,.70), Normal=no, Alpha=keep)
    with Screen(t): W, G = x.tri("wool", .19), x.tri("grime", .70); c, mz = paint(W, G, True); t.set(Base_Color=c, Roughness=.92, Specular_IOR_Level=.14, Sheen_Weight=.12, Sheen_Tint=(.70,.80,.70), Normal=t.bump(fold, .0050, .40), Alpha=keep)
    return t
def tri_(o):
    """천 부품마다 세 방향 섞는 비율을 원래 모양에서 미리 구해 둔다"""
    me = o.data; n = np.empty(len(me.vertices)*3, np.float32); me.update(); me.vertex_normals.foreach_get("vector", n); w = np.abs(n.reshape(-1, 3))**5; vattr(me, "tri", w/np.maximum(w.sum(1, keepdims=True), 1e-9))
def ready():
    for me in {o.data for o in bpy.data.objects if o.type == "MESH" and any(m and m.name == "초록천" for m in o.data.materials)}: tri_(next(o for o in bpy.data.objects if o.data is me))
def eyes():
    """눈: 어두운 구멍 속에서 타는 불씨. 흰자위와 살갗은 그을음에 묻힌다"""
    e = T("눈동자"); x = X(e); r_ = e.attr("iris"); sk = e.attr("skin"); p = e.attr("rest", "Vector"); an = e.attr("ang"); cb = e.n("CombineXYZ"); e.put(cb.inputs[0], x.mul(an, 9.)); e.put(cb.inputs[1], x.mul(r_, 1.3)); f = e.noise(cb.outputs[0], 1., 5, .65); g = x.mul(e.mr(r_, 2.2, .05), x.inv(sk)); g = x.mul(g, g); k = x.mul(g, e.mr(f, .22, .70, .45, 1.)); c = e.mix(e.mr(r_, .75, .10), (1.,.105,.004), (1.,.27,.020)); c = e.mix(e.mr(r_, .30, .15), c, (1.,.40,.06))
    e.set(Base_Color=(.006,.004,.003), Roughness=e.mixf(sk, .12, .8), Specular_IOR_Level=.5, Emission_Color=c, Emission_Strength=x.mul(k, 10.)); e.m.name = "눈동자"; return e
def deepen(n, k, lo):
    """갑옷 전체에 걸친 큰 얼룩: 고르게 밝은 은빛을 없애고, 그을린 곳은 어둡고 거칠게, 아래로 갈수록 가라앉게 한다"""
    m = bpy.data.materials[n]; N = m.node_tree.nodes; l = m.node_tree.links.new; q = lambda i, **a: (lambda x: ([setattr(x, k_, v) for k_, v in a.items()], x)[1])(N.new("ShaderNode"+i)); p = q("Attribute", attribute_name="rest").outputs["Vector"]
    def ns(sc, d, o): a = q("Mapping"); a.inputs["Location"].default_value = (o,)*3; l(p, a.inputs[0]); t = q("TexNoise"); t.inputs["Scale"].default_value, t.inputs["Detail"].default_value, t.inputs["Roughness"].default_value = sc, d, .62; l(a.outputs[0], t.inputs["Vector"]); return t.outputs[0]
    def ma(op, a, b): x = q("Math", operation=op); l(a, x.inputs[0]); (l(b, x.inputs[1]) if hasattr(b, "links") else setattr(x.inputs[1], "default_value", b)); return x.outputs[0]
    def mr(v, *k_): x = q("MapRange"); l(v, x.inputs[0]); [setattr(x.inputs[i+1], "default_value", z) for i, z in enumerate(k_)]; return x.outputs[0]
    r = mr(ma("ADD", ns(1.9, 4, 0.), ns(5.5, 5, 3.)), .82, 1.20, lo, 1.); s_ = q("SeparateXYZ"); l(p, s_.inputs[0]); g = ma("MULTIPLY", ma("MULTIPLY", r, mr(s_.outputs[2], .05, 1.25, .74, 1.)), k); ru = mr(r, lo, 1., .16, -.02)
    for b in [x for x in N if x.type == "BSDF_PRINCIPLED" and x.inputs["Base Color"].links]:
        c, ro = b.inputs["Base Color"], b.inputs["Roughness"]; v = q("VectorMath", operation="SCALE"); l(c.links[0].from_socket, v.inputs[0]); l(g, v.inputs["Scale"]); l(v.outputs[0], c)
        if ro.links: l(ma("ADD", ro.links[0].from_socket, ru), ro)
def all_():
    quiet(); steel("판금", (.082,.084,.088), (.235,.232,.225), r=(.16,.46), rust=.42); steel("조각쇠", (.034,.035,.036), (.105,.104,.098), (.42,.41,.39), r=(.24,.55), wear=.68, rust=.46, tile=.16, vary=.60, gr=.55); m_plate("속쇠", (.018,.018,.018), (.07,.07,.066), (.004,.004,.004), r=(.5,.7), brush=.4)
    steel("리벳쇠", (.120,.118,.112), (.300,.292,.275), (.62,.60,.57), r=(.18,.40), rust=.35, ham=.2); m_plate("사슬", (.090,.089,.086), (.44,.43,.41), (.003,.003,.003), r=(.28,.46), brush=.2, scr=0.); steel("가면쇠", (.070,.072,.076), (.200,.198,.194), (.56,.55,.53), r=(.15,.42), rust=.16, ham=.35, tile=.16, wear=.95, slit=True, sut=.26, gr=.35)
    m_tool("벨트가죽", (.0078,.0056,.0043), (.050,.035,.024), (.36,.62), 420, .16, .42); m_leather("가죽_장갑", (.0085,.0074,.0066), (.50,.76), 520, 2.8); m_tool("낡은가죽", (.0068,.0058,.0050), (.040,.031,.025), (.50,.74), 460, .24); m_tool("밑창가죽", (.012,.011,.010), (.05,.045,.04), (.6,.8))
    wool("초록천", (.0098,.0210,.0094), (.0375,.0485,.0280)); [deepen(*a) for a in (("판금", .62, .42), ("조각쇠", .72, .46), ("리벳쇠", .62, .50), ("사슬", .44, .42), ("가면쇠", .88, .78))]
