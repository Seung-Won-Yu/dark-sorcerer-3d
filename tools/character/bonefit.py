"""뼈대 맞춤과 연결. 가져온 뼈 19개의 이름·부모·이어짐은 그대로 두고, 자리만 몸 안 관절로 옮긴 뒤 부품마다 따라갈 뼈를 정한다."""
import re, sys, types; from parts import *
TORSO = ("튜닉", "가슴판", "조각가슴", "앞깃", "벨트", "치마판", "조각치마", "옆자락", "가운데자락", "덧자락", "띠자락"); LOG = []
def waist(P):
    """허리를 잘록하게: 어깨는 그대로, 벨트에서 가장 가늘고 골반에서 조금 넓어진다"""
    z = P[:, 2]; x = bl_i(z, [.60, .78, .95, 1.08, 1.17, 1.25, 1.36, 1.46, 1.56, 1.62], [.930, .925, .905, .868, .835, .838, .895, .955, .992, 1.]); y = bl_i(z, [.60, .95, 1.17, 1.25, 1.40, 1.56], [.95, .92, .86, .865, .955, 1.]); Q = P.copy(); Q[:, 0] *= x; Q[:, 1] = -.195+(P[:, 1]+.195)*y; return Q
def bl_i(z, a, b): g = np.linspace(a[0], a[-1], 240); q = np.interp(g, a, b); k = np.exp(-.5*(np.arange(-24, 25)/8.)**2); k /= k.sum(); return np.interp(z, g, np.convolve(np.pad(q, 24, mode="edge"), k, "valid"))
def reshape_(P):
    """부품 이름별 체형 보정(합치기 단계에서 부른다)"""
    i = 0; Q = P.copy()
    for nm, k in LOG:
        q = P[i:i+k]
        if nm.startswith("버클"): c = q.mean(0, keepdims=True); Q[i:i+k] = q+waist(c)-c
        elif nm.startswith(TORSO): Q[i:i+k] = waist(q)
        i += k
    LOG.clear(); return Q
sys.modules["warp"] = types.SimpleNamespace(W=reshape_, rigid=lambda P, Q: Q)
import staff as SF
JS, JE, JW = np.array([.245,-.152,1.555]), np.array([.313,-.157,1.285]), np.array([.369,-.224,1.035]); JP, JK, JA = np.array([.100,-.187,1.030]), np.array([.158,-.140,.553]), np.array([.203,-.090,.110])
JOINT = {"Hips": ((0,-.190,1.060), (0,-.190,1.215)), "Spine": ((0,-.190,1.215), (0,-.185,1.385)), "Chest": ((0,-.185,1.385), (0,-.175,1.605)), "Neck": ((0,-.175,1.605), (0,-.190,1.745)), "Head": ((0,-.190,1.745), (0,-.205,1.960)),
 "Shoulder": ((.040,-.185,1.570), JS), "UpperArm": (JS, JE), "Forearm": (JE, JW), "Hand": (JW, JW+un1(np.array([.10,-.10,-1.]))*.165), "Thigh": (JP, JK), "Shin": (JK, JA), "Foot": (JA, (.268,-.310,.030))}
def bones(r):
    mw = r.matrix_world.copy(); im = mw.inverted(); bpy.context.view_layer.objects.active = r; before = {b.name: (b.parent.name if b.parent else None, b.use_connect) for b in r.data.bones}; bpy.ops.object.mode_set(mode="EDIT")
    for e in r.data.edit_bones:
        k, _, s = e.name.partition("."); m = np.array([-1. if s == "R" else 1., 1, 1]); h, t = JOINT[k]; z = e.z_axis.copy(); e.head = im @ V(np.array(h)*m); e.tail = im @ V(np.array(t)*m); e.align_roll(z)      # 회전축 방향은 원래 뼈를 따른다
    bpy.ops.object.mode_set(mode="OBJECT"); after = {b.name: (b.parent.name if b.parent else None, b.use_connect) for b in r.data.bones}; assert before == after, "뼈 구조가 바뀜"; r.show_in_front = True; r.data.display_type = "STICK"; print("INS 뼈대 맞춤", len(after)); return r
SPN = [("Hips", 0), ("Spine", 1.285), ("Chest", 1.425), ("Neck", 1.655), ("Head", 1.715)]
def spine(P, hi="Chest", w=(.045,.050,.035,.032)):
    z = P[:, 2]; i1 = [n for n, _ in SPN].index(hi); S_ = lambda i: ss(SPN[i][1]-w[i-1], SPN[i][1]+w[i-1], z); return {SPN[i][0]: (np.ones(len(z)) if i == 0 else S_(i))-(0. if i == i1 else S_(i+1)) for i in range(i1+1)}
def bend(P, a, b, c, w):                                 # 관절 앞뒤를 나누는 부드러운 경계(두 마디의 이등분면)
    return ss(-w, w, (P-b)@un1(un1(b-a)+un1(c-b)))
def mixw(*L):
    o = {}
    for k, W in L:
        for n, v in W.items(): o[n] = o.get(n, 0)+k*v
    return o
def skirt(P, piece=None, g=1.):
    """허리에서 허벅지로 넘어간다. 앞은 허벅지를 많이, 뒤는 덜 따라간다"""
    fr = ss(.06, -.06, P[:, 1]); d = ss(1.125-.035*fr, .930-.080*fr, P[:, 2]); d = d*(.50+.50*fr)*g; L = ss(-.060, .060, P[:, 0]); L = L if piece is None else np.where(P[:, 1] < -.16, piece, L); return {"Hips": 1-d, "Thigh.L": d*L, "Thigh.R": d*(1-L)}
def cape(P):
    x, y, z = P.T; hd = ss(1.665, 1.735, z)*ss(.185, .135, np.abs(x)); nk = ss(1.600, 1.690, z)*ss(.20, .13, np.abs(x))*(1-hd)*.65; b = 1-hd-nk; sh = b*ss(.150, .270, np.abs(x))*ss(1.36, 1.52, z); W = {"Head": hd, "Neck": nk}; r = b-sh
    for n, v in spine(P).items(): W[n] = r*v
    for sd, m in (("L", x > 0), ("R", x <= 0)): W["Shoulder."+sd] = .55*sh*m; W["UpperArm."+sd] = .25*sh*m
    W["Chest"] = W["Chest"]+.20*sh; return W
def sway(o, r):
    """발이 몸 뒤로 가면 그쪽 망토 자락이 밀려난다. 뼈를 늘리지 않고 발 위치로 모양을 움직인다"""
    if "망토계산" not in r: r["망토계산"] = 0.
    P = co(o.data).astype(float); o.shape_key_add(name="기본", from_mix=False); x, y, z = P.T; t = np.clip((1.12-z)/1.02, 0, 1.08)
    def key(n, q, bone, off, gain, more=None):
        k = o.shape_key_add(name=n, from_mix=False); k.data.foreach_set("co", q.astype(np.float32).ravel()); k.slider_max = 2.; k.value = 0; d = k.driver_add("value").driver; d.type = "SCRIPTED"
        for v_, b_ in [("f", bone), ("h", "Hips")]+([("e", more[0])] if more else []): v = d.variables.new(); v.name = v_; v.type = "TRANSFORMS"; g = v.targets[0]; g.id = r; g.bone_target = b_; g.transform_type = "LOC_Y"; g.transform_space = "WORLD_SPACE"
        e_ = f", (e - h - {more[1]:.3f}) * {more[2]}" if more else ""; q_ = d.variables.new(); q_.name = "c"; q_.type = "SINGLE_PROP"; q_.targets[0].id = r; q_.targets[0].data_path = '["망토계산"]'; d.expression = f"min(max((f - h - {off:.3f}) * {gain}{e_}, 0), 2) * (1 - c)"
    for sd, s in (("L", 1), ("R", -1)):
        w = np.exp(-((x*s-.17)/.27)**2)*ss(-.10, .06, y); q = P.copy(); q[:, 1] += .50*w*t**.85; q[:, 2] += .075*w*t**2; key("뒷발."+sd, q, "Foot."+sd, JA[1]-JOINT["Hips"][0][1]+.03, 2.1)
        w = ss(.14, .27, x*s)*ss(1.50, 1.18, z)*(1-.35*ss(.80, .05, z)); q = P.copy(); q[:, 1] += .25*w; q[:, 0] += .03*w*s; key("뒷손."+sd, q, "Hand."+sd, JW[1]-JOINT["Hips"][0][1]+.045, 5.5, ("Forearm."+sd, JE[1]-JOINT["Hips"][0][1]+.006, 3.6))
def skin(name, P):
    LOG.append((name, len(P))); W = skin_(name, P); n = re.sub(r"\.\d{3}$", "", name)
    if n.startswith(("장갑", "손가락", "손등판")): R_ = P[:, 0].mean() < 0; m = np.array([-1. if R_ else 1., 1, 1]); q = SF.shift(n, P*m, "쥐기" if R_ else "주먹")*m; W.update({"@x": q[:, 0]+9, "@y": q[:, 1]+9, "@z": q[:, 2]+9})
    return W
def skin_(name, P):
    n = re.sub(r"\.\d{3}$", "", name); one = np.ones(len(P)); c = P.mean(0); sd = "L" if c[0] > 0 else "R"; Q = P*[1. if sd == "L" else -1., 1, 1]; st = n.startswith; fix = lambda **k: {a+("" if a in ("Hips","Spine","Chest","Neck","Head") else "."+sd): v*one for a, v in k.items()}; con = lambda f, *a: {k: float(np.asarray(v).ravel()[0])*one for k, v in f(c[None], *a).items()}; pc = float(sd == "L")
    if st(("마스크", "눈")): return fix(Head=1.)
    if st("속두건"): return spine(P, "Head")
    if st("지팡이"): return {"Hand.R": one}
    if st("견갑"): return fix(Shoulder=.52, UpperArm=.48)
    if st("상완판"): return fix(UpperArm=1.)
    if st("사슬소매"): u = ss(-.030, .075, (Q-JS)@un1(JE-JS)); f = bend(Q, JS, JE, JW, .050); return {"Shoulder."+sd: (1-u)*.5, "UpperArm."+sd: (1-(1-u)*.5)*(1-f), "Forearm."+sd: (1-(1-u)*.5)*f}
    if st("팔꿈치"): return fix(UpperArm=.5, Forearm=.5)
    if st(("완갑", "손목판")): return fix(Forearm=1.)
    if st("장갑"): f = ss(-.030, .012, (Q-JW)@un1(JOINT["Hand"][1]-JW)); return {"Forearm."+sd: 1-f, "Hand."+sd: f}
    if st(("손가락", "손등판")): return fix(Hand=1.)
    if st("조각가슴"): return con(spine)
    if st("튜닉"): h = .45*ss(.12, .21, np.abs(P[:, 0]))*ss(1.42, 1.56, P[:, 2]); W = {k: v*(1-h) for k, v in spine(P).items()}; W["Shoulder.L"] = h*(P[:, 0] > 0); W["Shoulder.R"] = h*(P[:, 0] <= 0); return W
    if st(("가슴판", "앞깃")): return spine(P)
    if st("조각치마"): return con(skirt, pc, .84)                                 # 겉자락보다 덜 따라가야 다리를 들 때 자락을 뚫지 않는다
    if st("치마판"): return skirt(P, pc, .84)
    if st(("옆자락", "띠자락")): return skirt(P, pc)
    if st(("가운데자락", "덧자락")): return skirt(P)
    if st("벨트사슬"): return skirt(P, pc)
    if st(("벨트", "버클")): return fix(Hips=1.)
    if st("다리바지"): f = bend(Q, JP, JK, JA, .055); return {"Thigh."+sd: 1-f, "Shin."+sd: f}
    if st("허벅지"): return fix(Thigh=1.)
    if st("무릎아래"): return fix(Thigh=.22, Shin=.78)
    if st("무릎"): return fix(Thigh=.55, Shin=.45)
    if st("정강이"): return fix(Shin=1.)
    if st("발목판"): return fix(Shin=.80, Foot=.20)
    if st(("발", "뒤꿈치", "밑창")): return fix(Foot=1.)
    if st(("장식판", "체인")): return fix(Chest=1.)
    if st("후드망토"): return cape(P)
    raise KeyError(name)
def fist(o):
    """쥔 손 모양: 오른손은 지팡이, 왼손은 주먹. 값 0이면 편 손"""
    P = co(o.data).astype(float); q = np.empty(len(P)*3, np.float32); o.data.attributes["grip"].data.foreach_get("vector", q); q = q.reshape(-1, 3); o.shape_key_add(name="기본", from_mix=False)
    for n, m in (("쥐기.R", P[:, 0] < 0), ("주먹.L", P[:, 0] > 0)): k = o.shape_key_add(name=n, from_mix=False); k.data.foreach_set("co", (P+q*m[:, None]).astype(np.float32).ravel()); k.value = 0
def toebend(o, r):
    """발가락 쪽 접힘: 앞볼을 축으로 도는 회전을 두 모양(사인, 1-코사인)으로 정확히 만든다"""
    import gait as G
    P = co(o.data).astype(float)
    if not ((P[:, 2] < .17) & (P[:, 1] < -.24)).any(): return False
    if not o.data.shape_keys: o.shape_key_add(name="기본", from_mix=False)
    A = np.array(JA); fd = np.array(JOINT["Foot"][1])-A; fd[2] = 0; fd = un1(fd); zs = .016
    for sd, s in (("L", 1.), ("R", -1.)):
        q = "발끝."+sd
        if q not in r: r[q] = 0.
        m = np.array([s, 1, 1]); L = (P*m-A*[1, 1, 0]); k = L@fd-G.BALL; w = ss(-.014, .014, k)*ss(.20, .15, P[:, 2])*(P[:, 0]*s > 0); h = P[:, 2]-zs; up_ = np.array([0, 0, 1.]); a = (up_[None]*k[:, None]-(fd*m)[None]*h[:, None])*w[:, None]; b_ = -((fd*m)[None]*k[:, None]+up_[None]*h[:, None])*w[:, None]
        for n, d_, e in ((f"발끝접힘.{sd}", a, "sin(v)"), (f"발끝접힘2.{sd}", b_, "1-cos(v)")): kb = o.shape_key_add(name=n, from_mix=False); kb.data.foreach_set("co", (P+d_).astype(np.float32).ravel()); kb.value = 0; d = kb.driver_add("value").driver; d.type = "SCRIPTED"; v = d.variables.new(); v.name = "v"; v.type = "SINGLE_PROP"; v.targets[0].id = r; v.targets[0].data_path = f'["{q}"]'; d.expression = e
    return True
def grip_from(c, o):
    """가벼운 장갑의 쥐는 양을 원본의 가장 가까운 점에서 가져온다"""
    from mathutils.kdtree import KDTree
    P = co(o.data).astype(float); g = np.empty(len(P)*3, np.float32); o.data.attributes["grip"].data.foreach_get("vector", g); g = g.reshape(-1, 3); k = KDTree(len(P)); [k.insert(p, i) for i, p in enumerate(P.tolist())]; k.balance(); q = np.empty((len(c.data.vertices), 3), np.float32)
    for i, p in enumerate(co(c.data).tolist()): L = k.find_n(p, 3); w = np.array([1/(d+1e-6) for _, _, d in L]); q[i] = (g[[j for _, j, _ in L]]*w[:, None]).sum(0)/w.sum()
    a = c.data.attributes.get("grip") or c.data.attributes.new("grip", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", q.ravel())
LV = 500
def bind(o, r):
    me = o.data; N = len(me.vertices); g3 = [me.attributes.get("w:@"+c) for c in "xyz"]
    if g3[0]:
        q = np.zeros((N, 3), np.float32)
        for i in range(3): a = np.empty(N, np.float32); me.attributes["w:@"+"xyz"[i]].data.foreach_get("value", a); q[:, i] = a-9
        for c in "xyz": me.attributes.remove(me.attributes["w:@"+c])
        me.attributes.new("grip", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", q.ravel())
    ns = [a.name for a in me.attributes if a.name.startswith("w:")]; W = np.zeros((len(ns), N), np.float32)
    for i, n in enumerate(ns): me.attributes[n].data.foreach_get("value", W[i])
    W = np.where(W < .002, 0, W); t = W.sum(0); assert t.min() > .95, (o.name, "가중치 없는 점", int((t <= .95).sum())); W /= t
    for i, n in enumerate(ns):
        q = np.round(W[i]*LV).astype(int)
        if not q.any(): continue
        g = o.vertex_groups.new(name=n[2:]); od = np.argsort(q, kind="stable"); ed = np.searchsorted(q[od], np.arange(1, LV+2))
        for k in range(LV):
            if ed[k+1] > ed[k]: g.add(od[ed[k]:ed[k+1]].tolist(), (k+1)/LV, "REPLACE")
    for n in ns: me.attributes.remove(me.attributes[n])
    o.parent = r; o.matrix_parent_inverse = r.matrix_world.inverted(); m = o.modifiers.new("뼈대", "ARMATURE"); m.object = r; m.use_deform_preserve_volume = True
    if o.name.startswith("후드"): sway(o, r)
    if o.name.startswith("장갑"): fist(o)
    if o.name.startswith(("부츠", "정강이")): print("INS 발끝", o.name, toebend(o, r))
# ---- 자세 시험 ----
def turn(r, n, *rot):
    """부모를 따라간 상태에서 몸 기준 축(X 옆, Y 앞뒤, Z 위)으로 더 돌린다"""
    pb = r.pose.bones[n]; bpy.context.view_layer.update(); m = pb.matrix.copy(); q = M.Identity(4)
    for a, d in rot: q = M.Rotation(rad(d), 4, a) @ q
    t = M.Translation(m.translation); pb.matrix = t @ q @ t.inverted() @ m; bpy.context.view_layer.update()
POSE = {
 "기본": [],
 "걷기": [("Hips", ("Z", -5)), ("Spine", ("Z", 6)), ("Chest", ("Z", 6), ("X", 2)), ("Thigh.L", ("X", -24)), ("Shin.L", ("X", 10)), ("Foot.L", ("X", 2)), ("Thigh.R", ("X", 13)), ("Shin.R", ("X", 14)), ("Foot.R", ("X", 10)), ("UpperArm.L", ("X", 14)), ("Forearm.L", ("X", -8)), ("UpperArm.R", ("X", -18)), ("Forearm.R", ("X", -20))],
 "명령": [("Chest", ("Z", 10)), ("Neck", ("Z", -4)), ("Head", ("Z", -8), ("X", 4)), ("Shoulder.R", ("Y", 6)), ("UpperArm.R", ("X", -62), ("Z", -14)), ("Forearm.R", ("X", -16)), ("Hand.R", ("X", -18)), ("UpperArm.L", ("Y", -8), ("X", 6)), ("Forearm.L", ("X", -22)), ("Thigh.L", ("Y", -3)), ("Thigh.R", ("Y", 3))],
 "팔벌림": [("Head", ("X", -6)), ("Shoulder.L", ("Y", -8)), ("Shoulder.R", ("Y", 8)), ("UpperArm.L", ("Y", -48)), ("UpperArm.R", ("Y", 48)), ("Forearm.L", ("X", -40)), ("Forearm.R", ("X", -40))],
 "숙임": [("Spine", ("X", 14)), ("Chest", ("X", 14), ("Z", 14)), ("Neck", ("X", -6)), ("Head", ("X", -8), ("Z", 24)), ("UpperArm.L", ("X", -16)), ("UpperArm.R", ("X", -16)), ("Forearm.L", ("X", -30)), ("Forearm.R", ("X", -30))],
 "앉기": [("Thigh.L", ("X", -74), ("Y", -5)), ("Thigh.R", ("X", -74), ("Y", 5)), ("Shin.L", ("X", 72)), ("Shin.R", ("X", 72)), ("UpperArm.L", ("X", -14)), ("UpperArm.R", ("X", -14)), ("Forearm.L", ("X", -44)), ("Forearm.R", ("X", -44))]}
SOLE = np.array([(.210,-.008,0), (.290,-.320,0), (.235,-.325,0), (.170,-.050,0)])
def low(r): return min((r.pose.bones["Foot."+sd].matrix @ r.data.bones["Foot."+sd].matrix_local.inverted() @ V(p*[s, 1, 1])).z for sd, s in (("L", 1), ("R", -1)) for p in SOLE)
def ground(r): b = r.pose.bones["Hips"]; m = b.matrix.copy(); m.translation.z -= low(r); b.matrix = m; bpy.context.view_layer.update()
def pose(r, k):
    """자세를 잡고 더 낮은 발이 바닥에 닿게 골반 높이를 맞춘다"""
    for b in r.pose.bones: b.matrix_basis = M.Identity(4)
    for n, *rot in POSE[k]: turn(r, n, *rot)
    ground(r)
def action(r, L=(("기본", 1), ("걷기", 40), ("명령", 80), ("팔벌림", 120), ("숙임", 160), ("앉기", 200), ("기본", 240))):
    """자세를 차례로 보여 주는 확인용 동작. 1번 프레임은 기본 자세"""
    sc = bpy.context.scene; r.animation_data_create(); r.animation_data.action = bpy.data.actions.new("자세_확인"); r.animation_data.action.use_fake_user = True
    for k, f in L:
        pose(r, k)
        for h in ((f,) if f in (1, 240) else (f-6, f+6)):
            for b in r.pose.bones: b.rotation_mode = "QUATERNION"; b.keyframe_insert("rotation_quaternion", frame=h); b.name == "Hips" and b.keyframe_insert("location", frame=h)
        if f != 240: sc.timeline_markers.new(k, frame=f)
    b = r.pose.bones["Hips"]; K = []
    for f in range(1, 241): sc.frame_set(f); ground(r); K.append(b.location.copy())      # 자세가 바뀌는 동안에도 발이 바닥에 붙게
    for f, l in enumerate(K, 1): b.location = l; b.keyframe_insert("location", frame=f)
    sc.frame_start, sc.frame_end = 1, 240; sc.render.fps = 24; sc.frame_set(1)
