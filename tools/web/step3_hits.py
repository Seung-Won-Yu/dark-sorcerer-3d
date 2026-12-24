"""3단계 앞: 공격 맞기 네 가지(옆구리·머리·무릎·막기)를 새로 만든다. 자세와 천은 character의 계산을 그대로 쓰고, 원본 파일은 건드리지 않는다.
blender -b lite.blend -P step3_hits.py -- 동작이름 출력.npz        blender … -- 전부 그림폴더 pose   (pose: 천 계산 없이 자세만 그림으로)"""
import bpy, sys, os, math, time, numpy as np
t0 = time.time(); sys.dont_write_bytecode = True; H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H+"/../character", H+"/../shared"]
import anim as AN, gait as G, capesim as CS, skirt as SK, acts as K_; from kit import co, ss
from gait import sm
N, HIT = 120, 12; trk, ring, plant, step, add, idle = K_.trk, K_.ring, K_.plant, K_.step, K_.add, K_.idle; FL, FR = K_.FL, K_.FR_      # 네 동작 모두 12프레임(0.4초)에 맞는다
def base(b, t, T):
    o = idle(b, t/N); g = {k: f(t) for k, f in T.items()}; z = lambda k: g.get(k, 0.); add(o, "hip", (z("hx"), z("hy"), z("hz"))); add(o, "pel", (z("px"), z("py"), z("pz"))); add(o, "spine", (z("cx")*.2, z("cy")*.35, 0)); add(o, "chest", (z("cx"), z("cy"), z("cz"))); add(o, "head", (z("nx"), z("ny"), z("nz"))); add(o, "clav", (z("kL"), z("kR")))
    for k in ("sw", "ab", "fl"): o["armL"][k] += z(k)
    o["fist"] = min(1., max(0., o["fist"]+z("fi"))); _, P, W = o["staff"]; o["staff"] = ("tip", P, W+np.array([z("gx"), z("gy")])); return o, z
def move(b, o, i, a, c, t, x0, x1, h, pk=12.):
    if x0 < t < x1: o["feet"][i] = step(b, a, c, (t-x0)/(x1-x0), h, pk)
    elif t >= x1: o["feet"][i] = plant(b, c)
# ── 옆구리: 왼쪽 옆구리를 맞고 몸이 활처럼 꺾이며 오른발로 버틴다. 손으로 옆구리를 짚고 고개만 돌려 본다
FS = (.285, .020, 34.)
SIDE = dict(hx=trk((0, 0), (HIT, 0), (18, -.075), (32, -.088), (56, -.060), (94, 0)), hy=trk((0, 0), (HIT, 0), (18, .030), (36, .020), (90, 0)), hz=trk((0, 0), (HIT, 0), (20, -.055), (32, -.105), (50, -.095), (78, -.03), (100, 0)), px=trk((0, 0), (HIT, 0), (18, 5), (34, 8), (56, 6), (92, 0)), py=trk((0, 0), (HIT, 0), (18, -7), (34, -5), (90, 0)), pz=trk((0, 0), (HIT, 0), (18, -8), (40, -4), (92, 0)),
 cx=trk((0, 0), (HIT, 0), (18, 13), (32, 21), (54, 17), (78, 4), (104, 0)), cy=trk((0, 0), (HIT, -2), (17, 21), (24, 15), (40, 17), (60, 11), (96, 0)), cz=trk((0, 0), (HIT, 0), (18, -20), (32, -13), (56, 6), (92, 0)), nx=trk((0, 0), (HIT, 0), (17, 10), (30, 20), (52, 9), (70, 0), (110, 0)), ny=trk((0, 0), (HIT, 0), (17, 19), (30, 8), (56, -6), (100, 0)), nz=trk((0, 0), (HIT, 0), (18, -14), (34, -2), (62, 22), (80, 20), (108, 0)), kL=trk((0, 0), (HIT, 0), (17, -7), (34, 4), (92, 0)), kR=trk((0, 0), (HIT, 0), (17, 9), (40, 4), (92, 0)),
 sw=trk((HIT, 0), (18, 14), (40, 6), (90, 0)), ab=trk((HIT, 0), (18, 10), (40, 0), (90, 0)), fl=trk((HIT, 0), (18, 44), (60, 30), (92, 0)), fi=trk((HIT, 0), (17, -.5), (34, .05), (90, .25), (112, 0)), gx=trk((HIT, 0), (20, -.030), (44, -.018), (92, 0)), gy=trk((HIT, 0), (20, .020), (92, 0)))
def side(b, t):
    o, z = base(b, t, SIDE); o["hip"][2] += .007*ring(t, 27, 6., 8.); o["rest"] = (.95*float(sm(17, 30, t)*(1-sm(66, 90, t))), (.330+z("hx")*.7, -.505, 1.150+z("hz")*.8), (.95, .45, -.10)); move(b, o, 1, FR, FS, t, 14., 23., .045); 
    if t > 80: move(b, o, 1, FS, FR, t, 80., 97., .030)
    return o
# ── 머리: 고개가 홱 돌아가고 어깨까지 딸려 간다. 한 박자 멈췄다가 목을 풀듯 천천히 되돌아와 내려다본다
HEAD = dict(hx=trk((0, 0), (HIT, 0), (18, -.028), (40, -.022), (90, 0)), hy=trk((0, 0), (HIT, 0), (17, .035), (36, .028), (90, 0)), hz=trk((0, 0), (HIT, 0), (20, -.018), (40, -.012), (90, 0)), px=trk((0, 0), (HIT, 0), (18, -3), (90, 0)), pz=trk((0, 0), (HIT, 0), (18, -6), (46, -5), (90, 0)),
 cx=trk((0, 0), (HIT, 0), (17, -13), (26, -5), (48, 6), (74, -4), (104, 0)), cy=trk((0, 0), (HIT, 0), (17, 9), (28, 7), (46, 6), (90, 0)), cz=trk((0, 0), (HIT, 1), (17, -26), (24, -21), (48, -19), (82, 3), (106, 0)), nx=trk((0, 0), (HIT, 0), (16, -13), (22, 2), (44, 7), (64, 0), (80, -5), (98, -4), (118, 0)), ny=trk((0, 0), (HIT, 0), (16, 17), (24, 9), (46, 10), (62, -9), (78, 0), (110, 0)), nz=trk((0, 0), (HIT, 2), (15.5, -52), (21, -43), (46, -44), (66, -16), (80, 3), (112, 0)), kL=trk((0, 0), (HIT, 0), (17, 6), (40, 1), (90, 0)), kR=trk((0, 0), (HIT, 0), (17, 4), (90, 0)),
 sw=trk((HIT, 0), (19, 11), (40, 3), (90, 0)), ab=trk((HIT, 0), (19, 9), (46, 2), (90, 0)), fl=trk((HIT, 0), (19, 12), (46, 5), (90, 0)), fi=trk((HIT, 0), (18, -.45), (50, -.2), (70, .30), (92, .30), (114, 0)), gx=trk((HIT, 0), (18, -.012), (90, 0)), gy=trk((HIT, 0), (18, .018), (90, 0)))
def head(b, t): return base(b, t, HEAD)[0]
# ── 무릎: 정면으로 크게 맞아 뒤로 밀리다 오른 무릎을 꿇고 지팡이에 매달려 버틴다. 고개부터 들고 일어선다
FK = (.175, .360, 14.); HEEL = trk((14, 0), (25, 34), (37, 58), (62, 56), (80, 24), (91, 0))
KNEE = dict(hx=trk((0, 0), (HIT, 0), (20, -.02), (36, -.035), (62, -.030), (98, 0)), hy=trk((0, 0), (HIT, -.010), (18, .110), (30, .135), (38, .110), (62, .085), (84, .030), (106, 0)), hz=trk((0, 0), (HIT, 0), (20, -.10), (34, -.480), (39, -.520), (60, -.512), (79, -.210), (93, -.045), (110, 0)), px=trk((0, 0), (HIT, 0), (18, -11), (34, 15), (60, 13), (78, 16), (100, 0)), pz=trk((0, 0), (HIT, 0), (18, 4), (36, 8), (62, 7), (100, 0)),
 cx=trk((0, 0), (HIT, 0), (17, -24), (24, -8), (36, 31), (48, 34), (64, 20), (80, 21), (96, 2), (112, 0)), cy=trk((0, 0), (36, -3), (62, -3), (96, 0)), cz=trk((0, 0), (HIT, 0), (18, 9), (36, 10), (62, 6), (100, 0)), nx=trk((0, 0), (HIT, 0), (16, -26), (22, -8), (36, 28), (48, 32), (62, -14), (80, -14), (98, 0)), nz=trk((0, 0), (HIT, 0), (36, 3), (62, -5), (100, 0)), kL=trk((0, 0), (HIT, 0), (17, 11), (40, 5), (96, 0)), kR=trk((0, 0), (HIT, 0), (18, 9), (36, 13), (62, 11), (98, 0)),
 sw=trk((HIT, 0), (18, -30), (34, 20), (62, 22), (84, 6), (104, 0)), ab=trk((HIT, 0), (18, 30), (36, 6), (100, 0)), fl=trk((HIT, 0), (18, 26), (38, 40), (62, 36), (100, 0)), fi=trk((HIT, 0), (18, -.6), (38, .1), (62, .30), (98, .1), (114, 0)), gx=trk((HIT, 0), (20, -.01), (36, .020), (62, .020), (100, 0)), gy=trk((HIT, 0), (20, .045), (36, .010), (62, .005), (100, 0)))
def knee(b, t):
    o, z = base(b, t, KNEE); o["hip"][2] += .010*ring(t, 34, 5., 8.); o["knee"] = .16+.10*float(sm(22, 36, t)*(1-sm(76, 96, t))); w = .92*float(sm(28, 38, t)*(1-sm(66, 84, t))); o["rest"] = (w, (.235, -.545+z("hy")*.6, .845), (.80, .20, .25))      # 왼손은 세운 왼 무릎을 짚는다
    h = HEEL(t); K = (b.ankle(FK[0], FK[1], h, FK[2]), h, FK[2], h)      # 앞꿈치로 내려서서 뒤꿈치를 든 채 무릎을 꿇는다
    if 13 < t < 24: k = float(sm(15, 24, t)); q = step(b, FR, FK, (t-13.)/11., .050, 8.); th = q[1]*(1-k)+h*k; o["feet"][1] = (np.asarray(q[0])*(1-k)+K[0]*k, th, q[2], max(q[3]*(1-k)+h*k, 0.))
    elif 24 <= t <= 91: o["feet"][1] = K
    if t > 91: move(b, o, 1, FK, FR, t, 91., 107., .035)
    return o
# ── 막기: 왼팔을 들어 얼굴 앞에서 받아 내고, 뒤로 조금 밀렸다가 팔을 휘둘러 털어 낸다
BLK = dict(hy=trk((0, 0), (7, -.030), (HIT, -.034), (17, .052), (30, .050), (44, .010), (56, -.030), (92, 0)), hx=trk((0, 0), (HIT, .010), (56, .016), (92, 0)), hz=trk((0, 0), (8, -.045), (HIT, -.055), (18, -.095), (30, -.080), (52, -.030), (92, 0)), px=trk((0, 0), (8, 3), (HIT, 4), (17, -3), (34, 3), (92, 0)), pz=trk((0, 0), (8, -8), (HIT, -9), (18, -4), (36, -9), (54, 9), (94, 0)),
 cx=trk((0, 0), (8, 9), (HIT, 11), (17, 1), (30, 9), (46, 6), (58, -4), (96, 0)), cz=trk((0, 0), (8, -19), (HIT, -22), (17, -12), (34, -24), (50, 14), (62, 17), (98, 0)), cy=trk((0, 0), (HIT, 0), (34, 3), (54, -4), (92, 0)), nx=trk((0, 0), (9, 11), (HIT, 12), (17, 5), (34, 9), (54, -5), (84, -5), (110, 0)), nz=trk((0, 0), (9, 12), (HIT, 14), (34, 16), (54, -9), (84, -4), (110, 0)), kL=trk((0, 0), (9, 11), (18, 15), (34, 10), (54, 5), (94, 0)), kR=trk((0, 0), (HIT, 2), (18, 7), (92, 0)),
 sw=trk((44, 0), (56, 16), (96, 0)), ab=trk((44, 0), (55, 40), (70, 26), (100, 0)), fl=trk((44, 0), (56, 14), (98, 0)), fi=trk((0, 0), (8, .30), (36, .30), (47, -.60), (66, -.45), (104, 0)), gx=trk((0, 0), (18, -.010), (90, 0)), gy=trk((0, 0), (HIT, -.010), (18, .030), (90, 0)))
AX, AY, AZ = trk((4, .10), (HIT, .055), (17, .075), (36, .010), (46, .33), (53, .60), (66, .62)), trk((4, -.62), (HIT, -.690), (17, -.590), (36, -.600), (46, -.80), (53, -.62), (66, -.46)), trk((4, 1.40), (HIT, 1.560), (17, 1.545), (36, 1.500), (46, 1.45), (53, 1.27), (66, 1.08))
def block(b, t): o, z = base(b, t, BLK); o["rest"] = (.98*float(sm(0, 9, t)*(1-sm(50, 72, t))), (AX(t), AY(t), AZ(t)), (.75, .05, -.66)); return o
ACT = {"피격옆": side, "피격머리": head, "피격무릎": knee, "피격막기": block}
def clip(b, n):
    t = np.arange(N, dtype=float); O = [ACT[n](b, x) for x in t]
    for o in O: o["st"] = G.staffpose(b, o["staff"])
    z = G.smoothmin(np.array([o["hip"][2] for o in O]), np.array([G.hipmax(b, o) for o in O]), True); D = [G.solve(b, o, h) for o, h in zip(O, z)]; e = np.exp(-np.maximum(t-HIT, 0)/7.)*(t >= HIT); k = {"피격옆": .8, "피격머리": .5, "피격무릎": 1.7, "피격막기": .9}[n]; v = np.full(N, .32)-1.4*k*e; w = .45*min(k, 1.2)*e
    if n == "피격막기": q = np.exp(-((t-50)/5.)**2); v = v+1.3*q; w = w+.30*q
    J = (("Hips", b.J["Hips"][0]), ("Head", b.J["Head"][0]), ("Foot.L", b.AN), ("Foot.R", b.AN*G.MX), ("Hand.L", b.WR), ("Hand.R", b.WR*G.MX), ("Shin.L", b.KN), ("Shin.R", b.KN*G.MX)); P = np.array([[d[n_][0]@q+d[n_][1] for n_, q in J] for d in D]); ac = np.linalg.norm(P[2:]-2*P[1:-1]+P[:-2], axis=2)
    print("INS", n, "골반 높이", z.min().round(3), z.max().round(3), "손 벌어짐 mm", round(max(d["_gap"] for d in D)*1000, 1), "팔꿈치", round(min(d["_ang"] for d in D)), round(max(d["_ang"] for d in D)), "최대 변화 cm(프레임)", [(q, round(float(ac[:, i].max())*100, 1), int(ac[:, i].argmax())+1) for i, (q, _) in enumerate(J)], "오른무릎 최저", P[:, 7, 2].min().round(3), flush=True)
    return dict(D=D, ph=t/N, w=w, z=z, dist=np.zeros(N), v=v, O=O)
b = AN.body(); A = sys.argv[sys.argv.index("--")+1:]; r = bpy.data.objects["Armature"]
if len(A) > 2:                                                  # 자세만: 여러 순간을 나란히 그린다
    names = list(ACT) if A[0] == "전부" else A[0].split(","); sc = bpy.context.scene; sc.timeline_markers.clear(); web = {o for o in bpy.data.objects if o.name.startswith("화면용_")}
    for o in bpy.data.objects:
        if o.type in ("MESH", "CURVE", "LIGHT") and o not in web: o.hide_render = True
    for o in web: o.hide_render = False
    cam = bpy.data.objects.new("미리", bpy.data.cameras.new("미리")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"; cam.data.ortho_scale = 2.5; sc.render.engine = "BLENDER_WORKBENCH"; sc.display.shading.light = "STUDIO"; sc.display.shading.color_type = "OBJECT"; sc.display.shading.show_cavity = True; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 300, 400, 100; sc.render.image_settings.file_format = "PNG"; sc.render.film_transparent = False; from mathutils import Vector
    for o in web: o.hide_viewport = False; o.hide_set(False); o.color = (.10, .30, .12, 1) if any(k in o.name for k in ("망토", "치마", "자락", "튜닉")) else (.62, .62, .64, 1)
    for n in names:
        c = clip(b, n); AN.write(r, n, c["D"], False, {"발끝.L": np.radians([o["feet"][0][3] for o in c["O"]]), "발끝.R": np.radians([o["feet"][1][3] for o in c["O"]]), "왼손쥐기": np.array([o["fist"] for o in c["O"]])}, None); a = bpy.data.actions[n]; r.animation_data.action = a; r.animation_data.action_slot = a.slots[0]
        for i, f in enumerate((10, 14, 18, 26, 36, 50, 64, 80, 100)):
            sc.frame_set(f+1)
            for k, (px, py) in enumerate(((0., -8.), (6.4, -4.8))): cam.location = (px, py-.2, 1.02); cam.rotation_euler = (Vector((0, -.2, 1.02))-cam.location).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = f"{A[1]}/{n}_{k}_{i}.png"; bpy.ops.render.render(write_still=True)
    sys.exit()
# ── 천
n = A[0]; c = clip(b, n); D = c["D"]; P = co(bpy.data.objects["화면용_후드와망토"].data).astype(float); g = lambda *n: np.vstack([co(bpy.data.objects["화면용_"+k].data) for k in n]).astype(float); cage = CS.Cage(P)
soft = lambda X, sg: CS.bl(np.concatenate([np.repeat(X[:1], 9, 0), X, np.repeat(X[-1:], 9, 0)]), 0, sg)[9:-9]
bc = CS.Bodyc(cage, [co(bpy.data.objects["화면용_"+k].data) for k in ("튜닉", "흉갑", "벨트", "타일치마", "자락", "어깨갑옷")]); X = soft(CS.simulate(cage, bc, c, False), 1.1); k = ss(.10, .30, -c["z"])[:, None, None, None]; X = CS.hang(X, c["v"])*(1-k)+X*k; lg = CS.Legs(g("부츠", "정강이보호대"))
X = soft(CS.clear(cage, X, D, False, P, lg), 1.0); X = CS.clear(cage, X, D, False, P, lg, .004); X = soft(X, .7); print("INS 망토", X.shape, "아랫단 y", X[:, -1, :, 1].min().round(2), X[:, -1, :, 1].max().round(2), round(time.time()-t0, 1), flush=True)
tube = SK.Tube(g(*SK.PARTS)); Y = soft(SK.simulate(tube, c, False), .9); Y = SK.clear(tube, Y, D, False, co(bpy.data.objects["화면용_자락"].data).astype(float), SK.Thighs(g("정강이보호대", "가죽바지"))); print("INS 치마", Y.shape, round(time.time()-t0, 1), flush=True)
lay = lambda z: np.where(z < .055, .009+.046*np.exp(np.minimum(z-.055, 0)/.046), z); out = {}
o = next(q for q in bpy.data.collections["웹"].objects if q.name[2:] == "후드와망토"); Q = co(o.data).astype(float); id_ = np.where(Q[:, 2] < 1.545)[0]; q = Q[id_]; W = {k: w[id_] for k, w in CS.weights(o).items()}; bd = cage.bind(q); om = ss(1.545, 1.485, q[:, 2])[:, None]; E = np.zeros((N, len(Q), 3), np.float32); lo = 9.
for f, (d, x) in enumerate(zip(D, X)): rq, t = CS.blend(d, W); T = cage.deform(x, bd); T[:, 2] = lay(T[:, 2]); lo = min(lo, T[:, 2].min()); E[f, id_] = (CS.qrot(rq*[1, -1, -1, -1], T-t)-q)*om
out["후드와망토"] = E; print("INS 망토 최저 높이 mm", round(lo*1000, 1))
for m in SK.PARTS:
    o = next(q for q in bpy.data.collections["웹"].objects if q.name[2:] == m); Q, id_, gen = SK.offsets(o, tube, {n: c}, {n: Y}, (n,)); E = np.zeros((N, len(Q), 3), np.float32)
    for f, d in enumerate(gen()): E[f, id_] = d
    out[m] = E
BNM = [q.name for q in r.data.bones]; t = np.arange(N); e = 1+.10*np.sin(t/N*6*np.pi)-.55*np.exp(-np.maximum(t-HIT, 0)/14.)*(t >= HIT); GL = {"피격옆": 70, "피격머리": 80, "피격무릎": 64, "피격막기": 49}[n]; e = e+1.8*np.exp(-np.maximum(t-GL, 0)/16.)*sm(GL-14, GL, t.astype(float))      # 정신을 차리고 노려볼 때 불씨가 달아오른다
np.savez(A[1], R=np.array([[d[k][0] for k in BNM] for d in D]), t=np.array([[d[k][1] for k in BNM] for d in D]), names=np.array(BNM), toe=np.radians([[o["feet"][i][3] for i in (0, 1)] for o in c["O"]]), fist=np.array([o["fist"] for o in c["O"]]), ember=e, move=c["dist"], L=0., **{"천_"+k: v for k, v in out.items()}); print("INS 저장", n, {k: round(float(np.abs(v).max()), 3) for k, v in out.items()}, round(time.time()-t0, 1))
