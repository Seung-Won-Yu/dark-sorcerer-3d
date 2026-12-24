"""동작 파일 만들기. -- sim 입력 종류 출력.npy | -- shove 입력 종류번호 폴더 | -- final 입력 출력 폴더  (종류마다 sim → shove, 모두 끝나면 final)"""
import sys, os, time, math; t0 = time.time(); sys.dont_write_bytecode = True; A = sys.argv[sys.argv.index("--")+1:]; H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, H+"/../shared"]
import bpy, numpy as np; import anim as AN, gait as G, bonefit as BF, capesim as CS, acts as K_, skirt as SK; from kit import co, ss
KINDS = ("걷기", "뛰기", "출발", "서있기", "내려찍기", "손뻗기", "돌아서기", "치켜들기", "겨누기", "베기", "피격", "왕좌"); bpy.ops.wm.open_mainfile(filepath=A[1]); sc = bpy.context.scene; r = bpy.data.objects["Armature"]; b = AN.body(); lt = bpy.data.objects["화면용_후드와망토"]; P = co(lt.data).astype(float); cage = CS.Cage(P)
if A[0] == "sim":
    bc = CS.Bodyc(cage, [co(bpy.data.objects["화면용_"+n].data) for n in ("튜닉", "흉갑", "벨트", "타일치마", "자락", "어깨갑옷")]); c = G.clip(b, A[2]); X = CS.simulate(cage, bc, c, A[2] in ("걷기", "뛰기", "서있기")); np.save(A[3], X); print("INS 천", A[2], X.shape, "아랫단 y", X[:, -1, :, 1].min().round(2), X[:, -1, :, 1].max().round(2), "z", X[:, -1, :, 2].min().round(2), X[:, -1, :, 2].max().round(2), "초", round(time.time()-t0, 1)); sys.exit(0)
tube = SK.Tube(np.vstack([co(bpy.data.objects["화면용_"+n].data) for n in SK.PARTS]).astype(float))
if A[0] == "skirt": c = G.clip(b, A[2]); X = SK.simulate(tube, c, A[2] in ("걷기", "뛰기", "서있기")); np.save(A[3], X); print("INS 천 치마", A[2], X.shape, "유효", bool(np.isfinite(X).all()), "초", round(time.time()-t0, 1)); sys.exit(0)
def pack(pin, g, n):
    """프레임마다의 이동량을 모양 몇 개로 모은다(여러 프레임을 묶어 한 번에 곱한다)"""
    B = np.zeros((len(pin), n), np.float32); q = []; a = 0; pin = pin.astype(np.float32)
    for f, d in enumerate(g):
        q.append(d.ravel().astype(np.float32))
        if len(q) == 40: B += pin[:, a:f+1]@np.array(q); q = []; a = f+1
    return B+pin[:, a:]@np.array(q) if q else B
K = 84; C = {k: G.clip(b, k) for k in KINDS}; X = {k: CS.hang(np.load(f"{A[3]}/cape_{i}.npy"), C[k].get("vh", C[k]["v"])) if i > 1 else np.load(f"{A[3]}/cape_{i}.npy") for i, k in enumerate(KINDS)}
def join(X, cape=True):
    """앞뒤를 서 있는 천에 맞춰 어떤 순서로 이어도 튀지 않게 하고, 앉아 있는 구간은 되풀이되게 한다"""
    I_ = X["서있기"]
    for k in KINDS[4:-1] if cape else KINDS[4:]: n = len(X[k]); f = np.arange(n); s_ = (ss(0, 14 if k in ("내려찍기", "치켜들기", "겨누기", "베기", "왕좌") else 9, f)*(1-ss(n-26, n-1, f)))[:, None, None, None]; X[k] = I_[f % len(I_)]*(1-s_)+X[k]*s_
    a, b_ = K_.SIT, K_.RISE; x = X["왕좌"]; d = x[a]-x[b_]; g = np.arange(len(x)); x += d[None]*(ss(a+40, b_, g)*(1-ss(b_, b_+24, g)))[:, None, None, None]; m = min(len(X["출발"]), len(I_)); s_ = ss(0, 14, np.arange(m))[:, None, None, None]; X["출발"][:m] = I_[:m]*(1-s_)+X["출발"][:m]*s_
join(X)
def settle(x, c=50, w=9.):
    """앉으며 깔린 망토가 한순간에 올라붙지 않게, 그 앞뒤에서만 시간을 두고 부드럽게 옮긴다"""
    n = len(x); f = np.arange(n); o = x.copy()
    for t in range(6, 84): s = 1.1+3.0*math.exp(-((t-c)/w)**2); g = np.exp(-.5*((f-t)/s)**2); g[g < 1e-4] = 0; k = np.where(g)[0]; m = float(ss(6, 14, t)*(1-ss(74, 83, t))); o[t] = x[t]*(1-m)+np.tensordot(g[k]/g.sum(), x[k], 1)*m
    return o
def press(X, c=48.5, w=5.5):
    """왕좌 겉면 밖으로 내보낸다. 앞면에서 좌판 위로 넘어가는 몇 프레임은 몸 뒤에 가려지므로 천천히 넘어가게 둔다"""
    for f, x in enumerate(X): q = x.reshape(-1, 3).copy(); CS.throne(q, np.ones(len(q), bool)); x += (q.reshape(x.shape)-x)*float(1-math.exp(-((f-c)/w)**4))
def tuck(X, D, r=.105):
    """앉기 전과 앉는 도중, 다리와 좌판 사이의 자락이 다리 앞으로 넘어오지 않게 종아리와 뒤꿈치 뒤에 둔다"""
    n = 58; E = np.zeros(X[:n].shape[:3])
    for f in range(n):
        x, y, z = X[f][..., 0], X[f][..., 1], X[f][..., 2]; low = ss(.62, .50, z); e = np.zeros_like(x)
        for sd, q in (("L", np.ones(3)), ("R", G.MX)):
            a, c = D[f]["Shin."+sd][0]@(b.KN*q)+D[f]["Shin."+sd][1], D[f]["Shin."+sd][0]@(b.AN*q)+D[f]["Shin."+sd][1]; t = np.clip((a[2]-z)/(a[2]-c[2]), 0, 1.); px, py = a[0]+(c[0]-a[0])*t, a[1]+(c[1]-a[1])*t; dx = np.abs(x-px); e = np.maximum(e, np.where(dx < r+.03, py+np.sqrt(np.maximum(r*r-np.maximum(dx-.03, 0)**2, 0))-y, 0)*low)
        g = .02-.40*ss(.24, .36, np.abs(x)); e = np.maximum(e, (g-y)*low); E[f] = np.maximum(e, 0)
    for ax, sg in ((2, .8), (1, .8), (0, 1.5)): E = np.maximum(E, CS.bl(E, ax, sg))
    X[:n, ..., 1] += E*(1-ss(46, 56, np.arange(n)))[:, None, None]; print("INS 자락 다리 뒤로 mm", int(E.max()*1000)); return X
X["왕좌"] = settle(np.ascontiguousarray(X["왕좌"]))
if A[0] in ("final", "err"): lg_ = CS.Legs(np.vstack([co(bpy.data.objects["화면용_"+n].data) for n in ("부츠", "정강이보호대")]).astype(float)); X = {k: CS.clear(cage, X[k], C[k]["D"], k in ("걷기", "뛰기", "서있기"), P, lg_) if k != "왕좌" else X[k] for k in KINDS}      # 왕좌에서는 천이 다리 밑에 깔린다
if A[0] in ("final", "err"): tuck(X["왕좌"], C["왕좌"]["D"]); press(X["왕좌"]); Y = {k: np.load(f"{A[3]}/skirt_{i}.npy").astype(float) for i, k in enumerate(KINDS)}; join(Y, False); lt_ = SK.Thighs(np.vstack([co(bpy.data.objects["화면용_"+n].data) for n in ("정강이보호대", "가죽바지")]).astype(float)); Ps = co(bpy.data.objects["화면용_자락"].data).astype(float); Y = {k: SK.clear(tube, Y[k], C[k]["D"], k in ("걷기", "뛰기", "서있기"), Ps, lt_, k == "왕좌") for k in KINDS}
LO, H0 = .009, .055
def lay(z):
    """바닥 가까이 내려온 천을 바닥 위에 부드럽게 눕힌다(격자는 바닥 위라도 입힌 천은 내려갈 수 있다)"""
    return np.where(z < H0, LO+(H0-LO)*np.exp(np.minimum(z-H0, 0)/(H0-LO)), z)
def deltas(o):
    """뼈가 움직이기 전 공간에서의 이동량을 프레임마다 내놓는다"""
    Q = co(o.data).astype(float); id_ = np.where(Q[:, 2] < 1.545)[0]; q = Q[id_]; W = {k: w[id_] for k, w in CS.weights(o).items()}; bd = cage.bind(q); bt = cage.thin(bd, q[:, 2]); om = ss(1.545, 1.485, q[:, 2])[:, None]
    def gen():
        for k in KINDS:
            for d, x in zip(C[k]["D"], X[k]): rq, t = CS.blend(d, W); T = cage.deform(x, bt if k == "왕좌" else bd); T[:, 2] = lay(T[:, 2]); yield (CS.qrot(rq*[1, -1, -1, -1], T-t)-q)*om
    return Q, id_, gen
def toefit():
    """땅을 박찰 때 발가락 끝이 바닥 밑으로 내려가지 않을 만큼만 접힘을 더한다 → {동작: [(왼, 오른) 도]}"""
    o = bpy.data.objects["화면용_부츠"]; kb = o.data.shape_keys.key_blocks; g = lambda n: np.array([v.co for v in kb[n].data], float); P_ = g("기본"); out = {}; big = 0.
    for i, sd in enumerate("LR"):
        a1, a2 = g("발끝접힘."+sd)-P_, g("발끝접힘2."+sd)-P_; m = (np.abs(a1).sum(1) > 1e-6) & (P_[:, 2] < .03); p, a1, a2 = P_[m], a1[m], a2[m]
        for k in KINDS:
            for f, (d, o_) in enumerate(zip(C[k]["D"], C[k]["O"])):
                R, t = d["Foot."+sd]; be = float(o_["feet"][i][3]); z = lambda v: ((p+a1*np.sin(np.radians(v))+a2*(1-np.cos(np.radians(v))))@R[2]+t[2]).min()
                if z(be) < -.0006:
                    c = be+np.arange(0, 12.1, .25); h = np.array([z(v) for v in c]); n_ = c[np.where(h >= min(-.0006, h.max()-.0001))[0][0]]; big = max(big, n_-be); be = n_
                out.setdefault(k, {}).setdefault(sd, []).append(be)
    print("INS 발끝 접힘 더한 각도 최대", round(float(big), 2), "| 프레임 사이 변화 최대(더하기 전→후)", {k: (round(max(float(np.abs(np.diff([o["feet"][i][3] for o in C[k]["O"]])).max()) for i in (0, 1)), 1), round(max(float(np.abs(np.diff(v)).max()) for v in w.values()), 1)) for k, w in out.items()}); return out
def lift(o, id_, Bs, coef, pin, n=8, mg=.004):
    """모양을 줄이며 다시 바닥 밑으로 내려간 점을 들어 올린다"""
    P_ = co(o.data).astype(float); lo = np.where(P_[id_, 2] < .60)[0]; q = P_[id_][lo]; W = {k: w[id_][lo] for k, w in CS.weights(o).items()}; ix = (lo[:, None]*3+np.arange(3)).ravel(); up_ = np.tile([0., 0., 1.], (len(q), 1)); z3 = []; base = []
    for k in KINDS:
        for d in C[k]["D"]: rq, t = CS.blend(d, W); z3.append(CS.qrot(rq*[1, -1, -1, -1], up_)); base.append(CS.qrot(rq, q)[:, 2]+t[:, 2])
    z3 = np.array(z3, np.float32); base = np.array(base, np.float32); cf, pn = coef.astype(np.float32), pin.astype(np.float32); B = Bs[:, ix].astype(np.float32); z0 = None
    for _ in range(n+1):
        z = base+((cf@B).reshape(len(cf), -1, 3)*z3).sum(2); z0 = z.min() if z0 is None else z0
        if _ < n: B += pn@((np.maximum(mg-z, 0)*1.6)[:, :, None]*z3).reshape(len(cf), -1)
    Bs[:, ix] = B; print("INS 바닥", o.name, "점", len(lo), "최저 mm 보정 전", round(float(z0*1000), 1), "후", round(float(z.min()*1000), 1))
def shove(o, kinds, mg=.008, rad_=.034):
    """팔을 들 때 어깨갑옷이 망토를 뚫지 않게 천을 밀어낸 양 → (점 번호, 프레임×점×3: 뼈가 움직이기 전 공간)"""
    from mathutils.bvhtree import BVHTree; from mathutils.kdtree import KDTree
    a = bpy.data.objects["화면용_어깨갑옷"]; Ap = co(a.data).astype(float); Aw = CS.weights(a); a.data.calc_loop_triangles(); tr = np.empty(len(a.data.loop_triangles)*3, np.int32); a.data.loop_triangles.foreach_get("vertices", tr); tr = tr.reshape(-1, 3); c = Ap[tr].mean(1); n = np.cross(Ap[tr[:, 1]]-Ap[tr[:, 0]], Ap[tr[:, 2]]-Ap[tr[:, 0]]); ar = np.linalg.norm(n, axis=1); n = n/np.maximum(ar, 1e-12)[:, None]
    m = np.where(c[:, :1] > 0, 1., -1.)*np.array([1., 0, 0])+np.array([0., 1, 1]); q = c*m; ax = G.un(b.EL-b.SH); s0_ = b.SH-ax*.02; t = np.maximum((q-s0_)@ax, 0); rd = G.un(q-s0_-t[:, None]*ax); tr = tr[(ar > 1e-9) & (((n*m)*rd).sum(1) > .15)]      # 바깥을 보는 면만
    P_ = co(o.data).astype(float); t0 = BVHTree.FromPolygons(Ap.tolist(), tr.tolist()); cand = np.where((np.abs(P_[:, 0]) > .13) & (P_[:, 2] > 1.30) & (P_[:, 2] < 1.80))[0]; hr = [t0.find_nearest(p, .11) for p in P_[cand].tolist()]; ok = np.array([h[0] is not None for h in hr]); ix = cand[ok]; q = P_[ix]; s0 = np.array([(np.array(p)-np.array(h[0]))@np.array(h[1]) for p, h in zip(q, [h for h in hr if h[0] is not None])]); W = {k: w[ix] for k, w in CS.weights(o).items()}; bd = cage.bind(q); om = ss(1.545, 1.485, q[:, 2])[:, None]; sdn = q[:, 0] > 0
    k_ = KDTree(len(q)); [k_.insert(p, i) for i, p in enumerate(q.tolist())]; k_.balance(); nb = [[(j, d) for _, j, d in k_.find_range(p, rad_)] for p in q.tolist()]; I = np.repeat(np.arange(len(q)), [len(n) for n in nb]); J = np.array([j for n in nb for j, _ in n]); w_ = np.array([(1-(d/rad_)**2)**2 for n in nb for _, d in n]); wn = np.bincount(I, w_, len(q)); out = []; mx = 0.; cnt = 0; ang = lambda d, s: math.degrees(math.acos(np.clip((np.trace(d["Shoulder."+s][0].T@d["UpperArm."+s][0])-1)/2, -1, 1)))
    for k in kinds:
        for d, x in zip(C[k]["D"], X[k]):
            fc = np.where(sdn, ss(22, 38, ang(d, "L")), ss(22, 38, ang(d, "R"))); act_ = np.where(fc > .01)[0]; f_ = np.zeros_like(q); rq, t = CS.blend(d, W)
            if len(act_):
                T = CS.qrot(rq, q)+t; Y = cage.deform(x, bd); Y[:, 2] = lay(Y[:, 2]); T = T*(1-om)+Y*om; aq, at_ = CS.blend(d, Aw); tb = BVHTree.FromPolygons((CS.qrot(aq, Ap)+at_).tolist(), tr.tolist()); a_ = np.zeros(len(q)); N = np.zeros((len(q), 3))
                for i, p in zip(act_.tolist(), T[act_].tolist()):
                    h = tb.find_nearest(p, .06)
                    if h[0] is None: continue
                    n = h[1]; v = (p[0]-h[0][0], p[1]-h[0][1], p[2]-h[0][2]); sd = v[0]*n[0]+v[1]*n[1]+v[2]*n[2]; lim = min(mg, s0[i])
                    if -.055 < sd < lim and (sd > 0 or h[3]-abs(sd) < .004): a_[i] = (lim-sd)*fc[i]; N[i] = n
                if a_.max() > .001:
                    mx = max(mx, a_.max()); cnt += 1; m = np.zeros(len(q)); np.maximum.at(m, I, a_[J]*np.sqrt(w_)); v = np.stack([np.bincount(I, w_*a_[J]*N[J, c], len(q)) for c in range(3)], 1); v = v/np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9); f_ = v*m[:, None]
                    for _ in range(2): f_ = np.stack([np.bincount(I, w_*f_[J, c], len(q)) for c in range(3)], 1)/wn[:, None]
                    g = np.linalg.norm(f_, axis=1); f_ = f_*np.where(a_ > g, a_/np.maximum(g, 1e-9), 1.)[:, None]
            out.append(CS.qrot(rq*[1, -1, -1, -1], f_))
    print("INS 어깨 밀어내기 프레임", cnt, "최대 mm", round(mx*1000, 1), "점", len(q), "초", round(time.time()-t0_, 1)); return ix, np.array(out, np.float32)
t0_ = t0
if A[0] == "shove":                                        # -- shove 입력 종류번호 폴더 : 어깨 밀어내기를 동작별로 따로 계산해 둔다
    ix, dp = shove(lt, (KINDS[int(A[2])],)); np.save(f"{A[3]}/shove_{A[2]}.npy", dp); A[2] == "0" and np.save(f"{A[3]}/shove_ix.npy", ix); sys.exit(0)
Q, id_, gen = deltas(lt); D = np.array([d.ravel() for d in gen()], np.float32); ixp = np.load(f"{A[3]}/shove_ix.npy"); Dp = np.vstack([np.load(f"{A[3]}/shove_{i}.npy") for i in range(len(KINDS))]); al = np.union1d(id_, ixp); Df = np.zeros((len(D), len(al), 3), np.float32); Df[:, np.searchsorted(al, id_)] = D.reshape(len(D), -1, 3); Df[:, np.searchsorted(al, ixp)] += Dp; id_ = al; D = Df.reshape(len(D), -1); del Df; GM = D@D.T; wt = np.ones(len(D)); a_ = sum(len(C[k]["D"]) for k in KINDS[:-1]); f_ = np.arange(len(C["왕좌"]["D"])); wt[a_:] = 1+1.1*np.maximum(1-ss(84, 104, f_), ss(200, 214, f_)); wt[a_:a_+16] = wt[-16:] = 1.6      # 왕좌에 닿는 모양은 드물어서 더 무겁게 친다
def table(GM, ev, U, npt, nm):
    """모양 수를 바꿔 가며 동작마다 프레임 평균 오차(mm)의 최댓값을 본다"""
    d = np.diag(GM).astype(float); E = U[:, ::-1]**2*np.maximum(ev[::-1], 0)
    for k_ in (20, 32, 48, 60, 72, 84, 96, 120): e = np.sqrt(np.maximum(d-E[:, :k_].sum(1), 0)/npt)*1000; i = 0; o = []; [o.append(f"{k} {e[sum(len(C[q]['D']) for q in KINDS[:KINDS.index(k)]):][:len(C[k]['D'])].max():.1f}") for k in KINDS]; print("INS 표", nm, k_, " ".join(o))
if A[0] == "err":
    GM = GM.astype(float); ev, U = np.linalg.eigh(GM); table(GM, ev, U, D.shape[1]//3, "망토"); SP = [SK.offsets(bpy.data.objects["화면용_"+n], tube, C, Y, KINDS) for n in SK.PARTS]; SD = [np.array([d.ravel() for d in g()], np.float32) for _, _, g in SP]; GM = sum((d@d.T).astype(float) for d in SD); ev, U = np.linalg.eigh(GM); table(GM, ev, U, sum(d.shape[1] for d in SD)//3, "치마"); print("INS 초", round(time.time()-t0, 1)); sys.exit(0)
GM = GM.astype(float); ev, U = np.linalg.eigh(GM*wt[:, None]*wt[None]); U = U[:, ::-1][:, :K]; sv = np.sqrt(np.maximum(ev[::-1][:K], 1e-12)); pin = (U*wt[:, None]).T/sv[:, None]; coef = GM@(U*wt[:, None])/sv; sc_ = np.abs(coef).max(0); coef = coef/sc_; pin = (pin*sc_[:, None]).astype(np.float32); Bs = pin@D; er = np.linalg.norm((coef@Bs-D).reshape(len(D), -1, 3), axis=2); print("INS 모양 줄이기 오차 mm 평균", round(float(er.mean()*1000), 2), "99.9%", round(float(np.percentile(er, 99.9)*1000), 1), "최대", round(float(er.max()*1000), 1))
if "망토계산" not in r: r["망토계산"] = 0.
r["바닥이동"] = 0.; r["왼손쥐기"] = 1.; r["불씨"] = 1.; import power as PW; [r.__setitem__(k, PW.OFF if k in PW.SEC else 0.) for k in PW.KEYS]
KS = 40
for i in range(K): r[f"망토{i:02d}"] = 0.
for i in range(KS): r[f"치마{i:02d}"] = 0.
def keys(o, Q, id_, Bs, nm="망토"):
    if not o.data.shape_keys: o.shape_key_add(name="기본", from_mix=False)
    for i in range(len(Bs)):
        q = Q.copy(); q[id_] += Bs[i].reshape(-1, 3); k = o.shape_key_add(name=f"흔들림{i:02d}", from_mix=False); k.data.foreach_set("co", q.astype(np.float32).ravel()); k.slider_min, k.slider_max = -2., 2.; k.value = 0; d = k.driver_add("value").driver; d.type = "AVERAGE"; v = d.variables.new(); v.type = "SINGLE_PROP"; v.targets[0].id = r; v.targets[0].data_path = f'["{nm}{i:02d}"]'
lift(lt, id_, Bs, coef, pin); keys(lt, Q, id_, Bs); TF = toefit(); fu = bpy.data.objects["후드와망토"]; Q2, id2, gen2 = deltas(fu); B2 = pack(pin, gen2(), len(id2)*3)
# 어깨 밀어내기는 가벼운 모델에서 구한 것을 가까운 세 점으로 옮겨 온다
from mathutils.kdtree import KDTree
Bp = (pin.astype(np.float32)@Dp.reshape(len(Dp), -1)).reshape(K, -1, 3); lp = Q[ixp]; kd = KDTree(len(lp)); [kd.insert(p, i) for i, p in enumerate(lp.tolist())]; kd.balance(); ix2 = np.where((np.abs(Q2[:, 0]) > .10) & (Q2[:, 2] > 1.26) & (Q2[:, 2] < 1.84))[0]; h_ = [kd.find_n(p, 3) for p in Q2[ix2].tolist()]; jn = np.array([[j for _, j, _ in h] for h in h_]); dn = np.array([[d for _, _, d in h] for h in h_]); wn_ = 1/(dn+1e-5); wn_ = wn_/wn_.sum(1, keepdims=True)*(1-ss(.012, .035, dn[:, :1])); al2 = np.union1d(id2, ix2); Bf = np.zeros((K, len(al2), 3), np.float32); Bf[:, np.searchsorted(al2, id2)] = B2.reshape(K, -1, 3); Bf[:, np.searchsorted(al2, ix2)] += np.einsum("kpnc,pn->kpc", Bp[:, jn], wn_.astype(np.float32)); id2 = al2; B2 = Bf.reshape(K, -1)
lift(fu, id2, B2, coef, pin); keys(fu, Q2, id2, B2)
# 치마: 같은 방법으로 옷자락과 타일 치마의 흔들림을 모양 몇 개로 줄인다
SP = [SK.offsets(bpy.data.objects["화면용_"+n], tube, C, Y, KINDS) for n in SK.PARTS]; SD = [np.array([d.ravel() for d in g()], np.float32) for _, _, g in SP]; GM = sum((d@d.T).astype(float) for d in SD); ev, U = np.linalg.eigh(GM); U = U[:, ::-1][:, :KS]; cS = U*np.sqrt(np.maximum(ev[::-1][:KS], 0)); cS = cS/np.abs(cS).max(0); pS = np.linalg.pinv(cS); er = np.concatenate([np.linalg.norm((cS@(pS@d)-d).reshape(len(d), -1, 3), axis=2).ravel() for d in SD]); print("INS 모양 치마 오차 mm 평균", round(float(er.mean()*1000), 2), "99.9%", round(float(np.percentile(er, 99.9)*1000), 1), "최대", round(float(er.max()*1000), 1)); del er
for n, (q_, i_, _), d in zip(SK.PARTS, SP, SD):
    keys(bpy.data.objects["화면용_"+n], q_, i_, pS@d, "치마"); o = bpy.data.objects[n]; q_, i_, g = SK.offsets(o, tube, C, Y, KINDS); B_ = pack(pS, g(), len(i_)*3)
    keys(o, q_, i_, B_, "치마")
r.animation_data_clear(); [bpy.data.actions.remove(a) for a in list(bpy.data.actions)]; [sc.timeline_markers.remove(m) for m in list(sc.timeline_markers)]; f0 = 0; act = {}; PR = {}
for k in KINDS: n = len(C[k]["D"]); pr = {f"망토{i:02d}": coef[f0:f0+n, i] for i in range(K)}; pr.update({f"치마{i:02d}": cS[f0:f0+n, i] for i in range(KS)}); pr["망토계산"] = np.ones(n); [pr.__setitem__("발끝."+s, np.radians(TF[k][s])) for s in "LR"]; pr["왼손쥐기"] = np.array([o.get("fist", 1.) for o in C[k]["O"]]); pr["불씨"] = K_.ember(k, n); pr.update(PW.track(k, n)); PR[k] = pr; f0 += n
def spin(D, y):
    """몸 좌표에서 푼 자세를 무대 방향으로 돌린다"""
    if y == 0: return D
    Z = np.array([[math.cos(y), -math.sin(y), 0], [math.sin(y), math.cos(y), 0], [0, 0, 1]]); return {k: (Z@v[0], Z@v[1]) if isinstance(v, tuple) else v for k, v in D.items()}
def put(nm, ks, loop, a=0, z=None):
    """동작 하나를 쓴다. ks: 이어 붙일 조각들, a: 첫 조각에서 건너뛸 프레임, z: 끝 프레임"""
    sh = lambda d, k: d if k != "왕좌" else {q: (v[0], v[1]+K_.SEATAT) if isinstance(v, tuple) else v for q, v in d.items()}      # 왕좌 앞으로 옮긴다
    D_ = [sh(spin(d, y), k) for k in ks for d, y in zip(C[k]["D"], C[k].get("yaw", np.zeros(len(C[k]["D"]))))][a:z]; p_ = {q: np.concatenate([np.asarray(PR[k][q], float) for k in ks])[a:z] for q in PR[ks[0]]}; ds = []; e = 0.
    for k in ks: x = np.asarray(C[k]["dist"], float); ds.append(x+e); e += x[-1]
    ds = np.concatenate(ds)[a:z]; act[nm] = AN.write(r, nm, D_, loop, p_, (ds-ds[0], {"걷기": G.WL, "뛰기": G.RL}.get(nm, 0.)))
for nm in ("걷기", "뛰기", "서있기"): put(nm, (nm,), True)
for nm in KINDS[4:-1]: put(nm, (nm,), False)
put("앉기", ("왕좌",), False, 0, K_.SIT+1); put("앉아있기", ("왕좌",), True, K_.SIT, K_.RISE); put("일어서기", ("왕좌",), False, K_.RISE)
put("걷기에서_뛰기", ("출발",), False, K_.NS); SHOW = ("왕좌", "돌아서기", "치켜들기", "손뻗기", "피격", "베기", "겨누기", "내려찍기", "출발"); LN = [len(C[k]["D"]) for k in SHOW]; OF = dict(zip(SHOW, np.cumsum([0]+LN[:-1]).tolist())); put("전체보기", SHOW, False)
def prop(d, q, e=None):
    d.type = "SCRIPTED" if e else "AVERAGE"; v = d.variables.new(); v.name = "v"; v.type = "SINGLE_PROP"; v.targets[0].id = r; v.targets[0].data_path = f'["{q}"]'
    if e: d.expression = e
# 불씨: 동작에 맞춰 밝아지고, 실제로 둘레를 비춘다
for m in [m for m in bpy.data.materials if m.name.startswith("불씨")]:
    nt = m.node_tree; b_ = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); i_ = b_.inputs["Emission Strength"]; mu = nt.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.name = "세기"; nt.links.new(i_.links[0].from_socket, mu.inputs[0]); nt.links.new(mu.outputs[0], i_); prop(mu.inputs[1].driver_add("default_value").driver, "불씨")
la = bpy.data.lights.new("불씨빛", "POINT"); la.color = (1., .30, .07); la.shadow_soft_size = .045; la.energy = 5.; prop(la.driver_add("energy").driver, "불씨", "8*v*v"); lo = bpy.data.objects.new("불씨빛", la); bpy.data.collections["무대"].objects.link(lo); em_ = np.vstack([co(o.data)[np.unique([v for p in o.data.polygons if o.data.materials[p.material_index].name.startswith("불씨") for v in p.vertices])] for o in bpy.data.collections["화면용"].objects if any(m and m.name.startswith("불씨") for m in o.data.materials)]).mean(0)
from mathutils import Matrix as M_
hb = r.data.bones["Hand.R"]; lo.parent = r; lo.parent_type = "BONE"; lo.parent_bone = "Hand.R"; lo.matrix_parent_inverse = (r.matrix_world@hb.matrix_local@M_.Translation((0, hb.length, 0))).inverted(); lo.location = em_.tolist(); la.use_shadow = True; lw = lo.copy(); lw.data = la.copy(); lw.name = lw.data.name = "창_불씨빛"; lw.data.use_shadow = False; [setattr(d.driver, "expression", "3.5*v*v") for d in lw.data.animation_data.drivers]; lw.hide_render = True; bpy.data.collections["화면용조명"].objects.link(lw); lo.hide_viewport = True; print("INS 불씨빛 위치", em_.round(3))
for o in bpy.data.objects:
    if o.type == "MESH" and o.data.shape_keys and "쥐기.R" in o.data.shape_keys.key_blocks: o.data.shape_keys.key_blocks["쥐기.R"].value = 1; prop(o.data.shape_keys.key_blocks["주먹.L"].driver_add("value").driver, "왼손쥐기")
# 바닥이 걸음에 맞춰 뒤로 흐르게(제자리 동작을 따라가는 카메라처럼 보인다)
fl = bpy.data.objects["바닥"]; e = bpy.data.objects.new("바닥흐름", None); e.empty_display_size = .15; bpy.data.collections["무대"].objects.link(e); e.hide_render = True
for n in [n for m in fl.data.materials for n in m.node_tree.nodes if n.type == "TEX_COORD"]: n.object = e
e.matrix_world = fl.matrix_world.copy(); y0 = e.location.y; d = e.driver_add("location", 1).driver; d.type = "SCRIPTED"; v = d.variables.new(); v.name = "v"; v.type = "SINGLE_PROP"; v.targets[0].id = r; v.targets[0].data_path = '["바닥이동"]'; d.expression = f"v + {y0:.4f}"
for n_, ex in (("홀흐름", "v % 10"), ("왕좌흐름", "v")):                 # 기둥·창·화로는 10m마다 되풀이되고, 왕좌는 그대로 멀어진다
    d = bpy.data.objects[n_].driver_add("location", 1).driver; d.type = "SCRIPTED"; v = d.variables.new(); v.name = "v"; v.type = "SINGLE_PROP"; v.targets[0].id = r; v.targets[0].data_path = '["바닥이동"]'; d.expression = ex
AN.use(r, *act["전체보기"]); N = sum(LN); sc.frame_start, sc.frame_end = 1, N; sc.render.fps = G.FPS; sc.sync_mode = "FRAME_DROP"; w = C["출발"]["w"]; f1 = OF["출발"]
for nm, f in (*((k, OF[k]+1) for k in SHOW[:-1]), ("첫걸음", f1+1), ("걷기", f1+K_.NS+1), ("빨라짐", f1+int(np.argmax(w > .02))+1), ("뛰기", f1+int(np.argmax(w >= .999))+1)): sc.timeline_markers.new(nm, frame=f)
def only_him():
    """왕좌 앞 조명이 융단과 단까지 밝혀 분홍빛으로 뜨지 않게, 그 둘은 비추지 않는다"""
    lx = bpy.data.collections.new("왕좌빛_제외"); [lx.objects.link(bpy.data.objects[n]) for n in ("왕좌_융단", "왕좌_단")]
    for q in lx.collection_objects: q.light_linking.link_state = "EXCLUDE"
    for n in ("옥좌빛", "옥좌윤곽", "창_옥좌빛", "창_옥좌윤곽"): bpy.data.objects[n].light_linking.receiver_collection = lx
import regal, film, fuzz; regal.make(sc); PW.make(sc, r, lambda k, t: sc.frame_set(OF[k]+t+1)); fuzz.wear(fu, (.030, .040, .022)); film.cams(sc, r, OF); only_him(); sc.frame_set(1); sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, 100; sc.cycles.samples = 64; sc.cycles.use_denoising = True; [setattr(sp.region_3d, "view_perspective", "CAMERA") for w_ in bpy.data.screens for ar in w_.areas for sp in ar.spaces if sp.type == "VIEW_3D"]; bpy.ops.wm.save_as_mainfile(filepath=A[2], compress=True); print("INS 저장 MB", round(os.path.getsize(A[2])/1e6, 1), "초", round(time.time()-t0, 1))
