"""전신 뼈대와 자세. 몸통·머리는 흉상과 같은 위치를 유지하고 팔다리만 움직인다"""
import sys; sys.dont_write_bytecode = True
from base import *
A_ = lambda *q: np.array(q, float)
J = dict(shoulder=A_(.168,.010,1.385), elbow=A_(.294,.004,1.0905), wrist=A_(.3758,-.0635,.8816), hip=A_(.092,-.002,.900), knee=A_(.1365,.012,.470), ankle=A_(.169,.052,.088), ball=A_(.2300,-.0500,.020))
FG = dict(index=[(.4104,-.1300,.8050),(.4194,-.1476,.7833),(.4200,-.1605,.7598),(.4250,-.1700,.7380)], middle=[(.4192,-.1106,.7956),(.4296,-.1235,.7688),(.4322,-.1362,.7394),(.4370,-.1490,.7160)], ring=[(.4188,-.0884,.7885),(.4302,-.0983,.7593),(.4279,-.1063,.7332),(.4320,-.1160,.7090)], pinky=[(.4107,-.0661,.7858),(.4213,-.0631,.7579),(.4236,-.0626,.7395),(.4310,-.0620,.7180)], thumb=[(.3699,-.1070,.8500),(.3673,-.1341,.8413),(.3697,-.1581,.8175),(.3689,-.1790,.8060)])
for k in FG:
    q = [np.array(p) for p in FG[k]]
    if k != "thumb": q[0] = q[0]+(J["wrist"]-q[0])/np.linalg.norm(J["wrist"]-q[0])*.013
    FG[k] = q
def un(v): return v/np.linalg.norm(v)
_n = np.cross(FG["index"][0]-J["wrist"], FG["pinky"][0]-J["wrist"]); PALM = -un(_n)                         # 왼손 손바닥 방향
HDIR = un((FG["index"][0]+FG["middle"][0]+FG["ring"][0]+FG["pinky"][0])/4-J["wrist"]); HUP = un(FG["index"][0]-FG["pinky"][0])
def frame(d, u): d = un(d); u = un(u-d*(u@d)); return np.stack([d, u, np.cross(d, u)], 1)
def rot(ax, a): return np.array(M.Rotation(a, 3, V(ax)))
class X4:
    def __init__(s, r=np.eye(3), t=np.zeros(3)): s.r, s.t = r, t
    def __call__(s, p): return s.r@p+s.t
    def __matmul__(s, o): return X4(s.r@o.r, s.r@o.t+s.t)
def around(p, r): return X4(r, p-r@p)
def ik(a, c, l1, l2, pole):
    d = c-a; L = min(np.linalg.norm(d), (l1+l2)*.9985); u = un(d); k = (l1*l1-l2*l2+L*L)/(2*L); h = math.sqrt(max(0, l1*l1-k*k)); q = un(pole-u*(pole@u)); return a+u*k+q*h, a+u*L
def limb(p0, p1, q0, q1, pole0, pole1): return X4(frame(q1-q0, pole1)@frame(p1-p0, pole0).T, q0-frame(q1-q0, pole1)@frame(p1-p0, pole0).T@p0)
MIR = np.diag([-1., 1, 1])
def mirror(x): return X4(MIR@x.r@MIR, MIR@x.t)
GRIP_R = .0135
# 손가락 굽힘(밑마디, 중간, 끝) / 엄지(모으기, 밑, 끝)
CURL = {"R": dict(index=(58,70,42), middle=(64,72,44), ring=(68,74,44), pinky=(70,72,42), thumb=(38,26,34)), "L": dict(index=(14,20,12), middle=(22,26,16), ring=(28,30,18), pinky=(32,30,18), thumb=(6,10,14))}
def hand_fk(cur):
    """쉬는 자세 왼손 좌표에서 손가락 변환"""
    out = {}
    for f, js in FG.items():
        T_ = X4()
        for i in range(3):
            d = un(js[i+1]-js[i])
            if f == "thumb":
                ax = un(np.cross(d, PALM)) if i else un(np.cross(d, un(PALM+.55*HDIR))); a = cur[f][i]
            else: ax = un(np.cross(d, PALM)); ax = un(ax*.88+un(np.cross(HDIR, PALM))*.6); a = cur[f][i]
            T_ = T_ @ around(js[i], rot(ax, rad(a))); out[f"{f}{i}"] = T_
    return out
GC = (FG["index"][0]+FG["middle"][0]+FG["ring"][0]+FG["pinky"][0])/4+PALM*.0275+HDIR*.016                    # 쥔 막대 중심(쉬는 좌표)
def solve(cfg):
    """부위별 변환. 모두 왼쪽 기준으로 풀고 오른쪽은 거울"""
    G = {"torso": X4()}
    for s in "LR":
        c = cfg[s]; mm = (lambda v: np.array(v, float)) if s == "L" else (lambda v: MIR@np.array(v, float)); Hr = frame(mm(c["hdir"]), mm(c["hup"]))@frame(HDIR, HUP).T
        if "grip" in c: w = mm(c["grip"])-Hr@(GC-J["wrist"])
        else: w = mm(c["wrist"])
        l1 = np.linalg.norm(J["elbow"]-J["shoulder"]); l2 = np.linalg.norm(J["wrist"]-J["elbow"]); e, w2 = ik(J["shoulder"], w, l1, l2, mm(c["epole"]))
        if np.linalg.norm(w-w2) > .003: print("팔 길이 부족", s, np.linalg.norm(w-w2).round(3))
        p0 = un(np.cross(J["elbow"]-J["shoulder"], J["wrist"]-J["elbow"])); p1 = un(np.cross(e-J["shoulder"], w2-e)); g = {"upperarm": limb(J["shoulder"], J["elbow"], J["shoulder"], e, p0, p1)}
        hand = X4(Hr, w2-Hr@J["wrist"]); fa = limb(J["elbow"], J["wrist"], e, w2, p0, p1); ax = un(w2-e); up0 = fa.r@HUP; up1 = Hr@HUP; up0 = un(up0-ax*(up0@ax)); up1 = un(up1-ax*(up1@ax)); tw = math.atan2(np.cross(up0, up1)@ax, up0@up1)
        g["forearm"] = around(e, rot(ax, tw*.25)) @ fa; g["forearm2"] = around(e, rot(ax, tw*.75)) @ fa; g["hand"] = hand; g.update({k: hand @ x for k, x in hand_fk(CURL[s]).items()}); print(s, "팔꿈치", (e if s == "L" else MIR@e).round(3), "손목", (w2 if s == "L" else MIR@w2).round(3), "비틀림", round(math.degrees(tw)))
        an = mm(c["ankle"]); l1 = np.linalg.norm(J["knee"]-J["hip"]); l2 = np.linalg.norm(J["ankle"]-J["knee"]); kp = mm(c["kpole"]); k, an2 = ik(J["hip"], an, l1, l2, kp)
        if np.linalg.norm(an-an2) > .004: print("다리 길이 부족", s, np.linalg.norm(an-an2).round(3))
        f0 = A_(.42,-.9,0); g["thigh"] = limb(J["hip"], J["knee"], J["hip"], k, f0, kp); g["shin"] = limb(J["knee"], J["ankle"], k, an2, f0, kp); g["foot"] = X4(rot((0,0,1), rad(c["fyaw"])), an2-rot((0,0,1), rad(c["fyaw"]))@J["ankle"])
        for kx, x in g.items(): G[kx+"."+s] = x if s == "L" else mirror(x)
    return G
POSE = dict(R=dict(grip=(-.392,-.262,1.110), hdir=(-.12,-1,.06), hup=(0,0,1), epole=(-.55,.75,-.45), ankle=(-.108,.040,.100), kpole=(-.30,-1,0), fyaw=8),
            L=dict(wrist=(.148,-.158,1.052), hdir=(-1,-.10,-.16), hup=(-.12,-.22,1), epole=(.85,.25,-.35), ankle=(.150,-.085,.100), kpole=(.28,-1,0), fyaw=-12))
def bones():
    B = {"torso": (A_(0,.01,.95), A_(0,.01,1.40)), "torso_low": (A_(0,.0,.95), A_(0,.0,.82)), "torso_head": (A_(0,0,1.42), A_(0,-.02,1.65))}
    for s in "LR":
        q = (lambda v: v) if s == "L" else (lambda v: MIR@v); mid = (J["elbow"]+J["wrist"])/2; B["torso_clav."+s] = (q(A_(.03,.0,1.40)), q(J["shoulder"]-A_(.02,0,0)))
        for n, a, b in (("upperarm", J["shoulder"], J["elbow"]), ("forearm", J["elbow"], mid), ("forearm2", mid, J["wrist"]), ("hand", J["wrist"], (FG["middle"][0]+FG["ring"][0])/2), ("thigh", J["hip"], J["knee"]), ("shin", J["knee"], J["ankle"]), ("foot", J["ankle"], J["ball"])): B[n+"."+s] = (q(a), q(b))
        for f, js in FG.items():
            for i in range(3): B[f"{f}{i}.{s}"] = (q(js[i]), q(js[i+1]))
        B["foot_toe."+s] = (q(J["ball"]), q(J["ball"]+A_(.03,-.055,-.008)))
    return B
def rig():
    """자동 가중치를 건 인체. 반환: (몸, 뼈대)"""
    with bpy.data.libraries.load(SRC) as (a, b): b.objects = ["GEO-body_male_realistic"]
    o = b.objects[0]; bpy.context.scene.collection.objects.link(o); o.location = (0,0,0); ar = bpy.data.armatures.new("뼈대"); r = bpy.data.objects.new("뼈대", ar); bpy.context.scene.collection.objects.link(r); vl = bpy.context.view_layer; vl.objects.active = r; r.select_set(True); bpy.ops.object.mode_set(mode="EDIT")
    for n, (h, t) in bones().items(): e = ar.edit_bones.new(n); e.head = h; e.tail = t
    bpy.ops.object.mode_set(mode="OBJECT"); m = next(m for m in o.modifiers if m.type == "MULTIRES"); m.levels = 0; o.select_set(True); vl.objects.active = r; bpy.ops.object.parent_set(type="ARMATURE_AUTO"); am = next(m for m in o.modifiers if m.type == "ARMATURE"); am.use_deform_preserve_volume = True; o.modifiers.move(o.modifiers.find(am.name), len(o.modifiers)-1); print("가중치 없는 점", sum(1 for v in o.data.vertices if not v.groups)); return o, r
def apply_pose(r, G, t=1.):
    for n, pb in r.pose.bones.items():
        k = n.split(".")[0]; s = n[len(k):]; k = "torso" if k.startswith("torso") else k.replace("foot_toe", "foot"); x = G[k+s if k != "torso" else "torso"]; m = np.eye(4); m[:3,:3] = x.r; m[:3,3] = x.t; pb.matrix = M(m.tolist()) @ pb.bone.matrix_local
    bpy.context.view_layer.update()
def evaluated(o, level, arm=True):
    m = next(m for m in o.modifiers if m.type == "MULTIRES"); m.levels = m.render_levels = level; a = next(m for m in o.modifiers if m.type == "ARMATURE"); a.show_viewport = arm; bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); a.show_viewport = True; return me
def sets(me): a = np.empty(len(me.polygons), int); me.attributes[".sculpt_face_set"].data.foreach_get("value", a); return a
