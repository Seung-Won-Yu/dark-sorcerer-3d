"""체형 변형: 몸·갑옷·천·관절에 똑같이 적용하는 매끈한 공간 변형. 맞물림은 그대로 두고 키·다리·허리·어깨·머리 비율만 바꾼다."""
import numpy as np
def ss(a, b, x): t = np.clip((np.asarray(x, float)-a)/(b-a), 0, 1); return t*t*(3-2*t)
Z = np.arange(-.2, 2.2, .001); HS = .925                                   # 머리 배율
def table(kn): z, s = np.array(kn, float).T; a = np.interp(Z, z, s); k = np.hanning(41); k /= k.sum(); a = np.convolve(np.r_[np.full(20, a[0]), a, np.full(20, a[-1])], k, "valid"); d = np.cumsum(a-1)*.001; return d-np.interp(-.031, Z, d)
UP = [(.90, 1.06), (1.08, 1.05), (1.30, 1.06), (1.35, 1.0), (1.405, 1.0), (1.415, 1.32), (1.452, 1.32), (1.462, HS), (2.2, HS)]
DL = table([(-.2, 1), (.07, 1), (.11, 1.13), (.86, 1.13)]+UP); DA = table([(-.2, 1.05), (.86, 1.05)]+UP); DA = DA+np.interp(1.10, Z, DL)-np.interp(1.10, Z, DA)
SX = np.array([(-.1,.94),(.08,.94),(.40,.92),(.60,.89),(.80,.875),(.95,.865),(1.06,.87),(1.16,.92),(1.27,1.01),(1.36,1.055),(1.6,1.055)]); SY = np.array([(-.1,.95),(.08,.95),(.40,.94),(.60,.90),(.80,.88),(.95,.87),(1.06,.88),(1.16,.93),(1.28,.99),(1.36,1.),(1.6,1.)])
AXZ = np.array([.60, .841, .921, 1.126, 1.385, 1.6]); AXX = np.array([.55, .493, .456, .366, .178, .178]); AXY = np.array([-.10, -.054, -.040, .028, .010, .010])
def W(P):
    P = np.asarray(P, float); x, y, z = P[..., 0], P[..., 1], P[..., 2]; ax = np.abs(x); sg = np.where(x < 0, -1., 1.)
    a = ss(.225, .305, ax)*ss(1.30, 1.18, z)*ss(.55, .68, z)                                 # 팔 영역
    sx = np.interp(z, *SX.T); sy = np.interp(z, *SY.T); hd = ss(1.395, 1.462, z)*ss(.150, .100, ax); sx = sx*(1-hd)+HS*hd; sy = sy*(1-hd)+HS*hd; y0 = .005*(1-hd)-.030*hd
    dx = (sx-1)*ax; dy = (sy-1)*(y-y0); cx, cy = np.interp(z, AXZ, AXX), np.interp(z, AXZ, AXY); th = -.07; dax = .0098+th*(ax-cx)*ss(.16, .08, np.abs(ax-cx)); day = th*(y-cy)*ss(.16, .08, np.abs(y-cy))
    dz = np.interp(z, Z, DL)*(1-a)+np.interp(z, Z, DA)*a+.014*ss(.095, .205, ax)*ss(1.20, 1.36, z)                    # 어깨를 들어 각을 세운다
    return np.stack([sg*(ax+dx*(1-a)+dax*a), y+dy*(1-a)+day*a, z+dz], -1)
def inv(Q, n=60):
    Q = np.asarray(Q, float); P = Q.copy()
    for _ in range(n): P = P+(Q-W(P))*.9
    return P
def rigid(P, Q):
    """변형된 자리로 모양을 유지한 채 옮긴다(원판·버클처럼 찌그러지면 안 되는 부품)"""
    a, b = P.mean(0), Q.mean(0); U, _, Vt = np.linalg.svd((P-a).T@(Q-b)); D = np.diag([1, 1, np.sign(np.linalg.det(U@Vt))]); return (P-a)@(U@D@Vt)+b
if __name__ == "__main__":
    for n, z in (("바닥", -.031), ("발목", .092), ("무릎", .471), ("고관절", .900), ("벨트", .983), ("어깨", 1.385), ("턱", 1.459), ("정수리", 1.684), ("후드 끝", 1.718)): print(n, round(float(W(np.array([0., 0, z]))[2]), 3))
    g = lambda z: float(W(np.array([0., 0, z]))[2])+.031; print("맨머리 등신", round(g(1.684)/(g(1.684)-g(1.459)), 2), "후드 포함 등신", round(g(1.718)/(g(1.718)-g(1.455)), 2), "고관절", round(g(.9)/g(1.684), 3)); q = np.random.rand(20000, 3)*[1.2, .8, 1.9]-[.6, .4, .1]; print("역변환 오차 mm", np.abs(W(inv(q))-q).max()*1000)
