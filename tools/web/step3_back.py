"""3단계 앞: 뒷걸음 동작을 새로 만든다. 자세와 천은 character의 계산을 그대로 쓰고, 원본 파일은 건드리지 않는다.
blender -b lite.blend -P step3_back.py -- 출력.npz [pose]   (pose: 천 계산 없이 자세 숫자만 확인)"""
import bpy, sys, os, math, time, numpy as np
t0 = time.time(); sys.dont_write_bytecode = True; H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H+"/../character", H+"/../shared"]
import anim as AN, gait as G, capesim as CS, skirt as SK, acts as K_; from kit import co, ss
from gait import TAU, sm
BL, BN_, BS = .96, 42, .62; Y0 = .235                     # 한 주기에 물러나는 거리(m), 프레임 수, 발이 닿아 있는 비율, 발이 닿는 자리(몸 뒤)
def foot(b, p, c={}):
    """앞꿈치부터 닿아 뒤꿈치로 내려앉고, 몸이 물러나면 발끝을 살짝 들며 떨어진다"""
    fx, yaw = .118, 11.; p = p % 1
    def st(p): th = 26.*(1-float(sm(0, .17, p)))-8.*float(sm(.50, BS, p)); return b.ankle(fx, Y0-BL*p, th, yaw), th
    if p <= BS: A, th = st(p); return A, th, yaw, max(0., th)
    if "y" not in c:
        e = 1e-3; k = 1-BS; (A0, t0_), (A_, t_), (A1, t1), (A2, _) = st(BS), st(BS-e), st(0), st(e); v0, v1 = (A0-A_)/e*k, (A2-A1)/e*k
        c["y"] = G.spl([0, .50, .86, 1], [A0[1], (A0[1]+A1[1])/2-.015, A1[1]+.022, A1[1]], v0[1]*.7, v1[1]*.8); c["z"] = G.spl([0, .28, .60, .88, 1], [A0[2], A0[2]+.052, .176, A1[2]+.016, A1[2]], v0[2]*.5, -.09); c["t"] = G.spl([0, .30, .70, 1], [t0_, -3., 17., t1], (t0_-t_)/e*k*.5, 4.)
    s = (p-BS)/(1-BS); th = c["t"](s); be = max(0., th)*float(sm(.55, 1., s)); A = np.array([fx+.014*math.sin(math.pi*s), c["y"](s), c["z"](s)]); A[2] = max(A[2], -b.low(th, yaw, be)+.018*math.sin(math.pi*s)**.7); return A, th, yaw, be
def back(b, p):
    c = lambda k, d=0.: math.cos(TAU*k*(p-d)); s = lambda k, d=0.: math.sin(TAU*k*(p-d)); hit = lambda q: math.exp(-((((p-q+.5) % 1)-.5)/.07)**2); st = hit(.12)+hit(.62)
    o = dict(feet=[foot(b, p), foot(b, p+.5)], hip=np.array([.028*s(1, .08), .016+.008*c(2, .30), -.014+.011*c(2, .36)]), pel=(3.2+.5*c(2, .1), -2.4*s(1, .10), 5.0*c(1, .03)), spine=(1.4, 1.2*s(1, .12), 0.), chest=(1.6+1.0*st, 1.4*s(1, .14), -4.2*c(1, .08)), head=(1.8+.5*st, .3*s(1, .15), -.8*c(1, .10)), knee=.14, clav=(-.6+.8*st, -.6+.8*st))
    a = 7+8*c(1, .07); o["armL"] = dict(sw=a, ab=17., fl=27+5*sm(-2, 15, a)+2*c(1, .2), tw=12., hand=(-5*s(1, .14), 0.)); o["fist"] = .85
    q = (p+.02) % 1; T = .52; y0 = -.120; k = 1-T          # 지팡이: 왼발과 함께 짚고, 짚는 동안 끝은 바닥 한 점에 머문다
    if q <= T: tip = np.array([-.470, y0-BL*q, 0.])
    else: x = (q-T)/k; f = G.spl([0, .5, .88, 1], [y0-BL*T, y0-BL*T*.48, y0+.022, y0], -BL*k*.8, -BL*k*.7); tip = np.array([-.470-.026*math.sin(math.pi*x), f(x), .072*math.sin(math.pi*x)**1.2])
    o["staff"] = ("tip", tip, np.array([-.436-.008*math.cos(TAU*q), -.366+.040*math.cos(TAU*(q-.04))])); return o
b = AN.body(); A = sys.argv[sys.argv.index("--")+1:]; ph = np.arange(BN_)/BN_; O = [back(b, p) for p in ph]
for o in O: o["st"] = G.staffpose(b, o["staff"])
z = G.smoothmin(np.array([o["hip"][2] for o in O]), np.array([G.hipmax(b, o) for o in O]), True); D = [G.solve(b, o, h) for o, h in zip(O, z)]; c = dict(D=D, ph=ph, w=np.zeros(BN_), z=z, dist=-ph*BL, v=np.full(BN_, -BL/BN_*G.FPS), O=O)
P_ = np.array([[d[n][0]@q+d[n][1] for n, q in (("Hips", b.J["Hips"][0]), ("Head", b.J["Head"][0]), ("Foot.L", b.AN), ("Foot.R", b.AN*G.MX), ("Hand.L", b.WR), ("Hand.R", b.WR*G.MX), ("Shin.L", b.KN), ("Shin.R", b.KN*G.MX))] for d in D]); acc_ = np.linalg.norm(np.roll(P_, -1, 0)-2*P_+np.roll(P_, 1, 0), axis=2).max(0)
print("INS 뒷걸음 빠르기", round(BL/BN_*G.FPS, 3), "골반 높이", z.round(3).min(), z.round(3).max(), "손 벌어짐 mm", round(max(d["_gap"] for d in D)*1000, 1), "팔꿈치 각", round(min(d["_ang"] for d in D)), round(max(d["_ang"] for d in D)), "이음새 포함 최대 변화 cm", (acc_*100).round(2).tolist())
r = bpy.data.objects["Armature"]; print("INS 뼈대 자리", np.array(r.matrix_world).round(4).tolist())
if len(A) > 1: sys.exit()
P = co(bpy.data.objects["화면용_후드와망토"].data).astype(float); g = lambda *n: np.vstack([co(bpy.data.objects["화면용_"+k].data) for k in n]).astype(float); cage = CS.Cage(P)
soft = lambda X, sg: CS.bl(np.concatenate([X[-9:], X, X[:9]]), 0, sg)[9:-9]      # 되풀이 이음매까지 시간 방향으로 다듬는다
bc = CS.Bodyc(cage, [co(bpy.data.objects["화면용_"+n].data) for n in ("튜닉", "흉갑", "벨트", "타일치마", "자락", "어깨갑옷")]); X = CS.simulate(cage, bc, c, True); X = CS.hang(soft(X, 2.), c["v"]); lg = CS.Legs(g("부츠", "정강이보호대")); X = soft(CS.clear(cage, X, D, True, P, lg), 1.6); X = CS.clear(cage, X, D, True, P, lg, .004); X = soft(X, .8); print("INS 망토", X.shape, "아랫단 y", X[:, -1, :, 1].min().round(2), X[:, -1, :, 1].max().round(2), round(time.time()-t0, 1), flush=True)
tube = SK.Tube(g(*SK.PARTS)); Y = soft(SK.simulate(tube, c, True), 1.4); Y = SK.clear(tube, Y, D, True, co(bpy.data.objects["화면용_자락"].data).astype(float), SK.Thighs(g("정강이보호대", "가죽바지"))); print("INS 치마", Y.shape, round(time.time()-t0, 1), flush=True)
lay = lambda z: np.where(z < .055, .009+.046*np.exp(np.minimum(z-.055, 0)/.046), z); out = {}
o = bpy.data.objects["웹_후드와망토"] if "웹_후드와망토" in bpy.data.objects else next(q for q in bpy.data.collections["웹"].objects if q.name[2:] == "후드와망토"); Q = co(o.data).astype(float); id_ = np.where(Q[:, 2] < 1.545)[0]; q = Q[id_]; W = {k: w[id_] for k, w in CS.weights(o).items()}; bd = cage.bind(q); om = ss(1.545, 1.485, q[:, 2])[:, None]; E = np.zeros((BN_, len(Q), 3), np.float32); lo = 9.
for f, (d, x) in enumerate(zip(D, X)): rq, t = CS.blend(d, W); T = cage.deform(x, bd); T[:, 2] = lay(T[:, 2]); lo = min(lo, T[:, 2].min()); E[f, id_] = (CS.qrot(rq*[1, -1, -1, -1], T-t)-q)*om
out["후드와망토"] = E; print("INS 망토 최저 높이 mm", round(lo*1000, 1))
for n in SK.PARTS:
    o = next(q for q in bpy.data.collections["웹"].objects if q.name[2:] == n); Q, id_, gen = SK.offsets(o, tube, {"뒷걸음": c}, {"뒷걸음": Y}, ("뒷걸음",)); E = np.zeros((BN_, len(Q), 3), np.float32)
    for f, d in enumerate(gen()): E[f, id_] = d
    out[n] = E
BNM = [q.name for q in r.data.bones]; np.savez(A[0], R=np.array([[d[n][0] for n in BNM] for d in D]), t=np.array([[d[n][1] for n in BNM] for d in D]), names=np.array(BNM), toe=np.radians([[o["feet"][i][3] for i in (0, 1)] for o in O]), fist=np.array([o["fist"] for o in O]), move=c["dist"], L=BL, **{"천_"+k: v for k, v in out.items()}); print("INS 저장", {k: round(float(np.abs(v).max()), 3) for k, v in out.items()}, round(time.time()-t0, 1))
