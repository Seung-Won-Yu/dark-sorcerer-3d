"""체형 보정: 가져온 모델 전체에 똑같이 적용하는 매끈한 변형. 머리를 줄이고 다리를 늘리고 몸통 두께를 조인다."""
import numpy as np
GND, X0, Y0 = .045, .022, -.195                     # 발을 폈을 때의 바닥, 몸 중심
Z = np.arange(-.2, 2.3, .001)
def ss(a, b, x): t = np.clip((np.asarray(x, float)-a)/(b-a), 0, 1); return t*t*(3-2*t)
def table(kn, z0=GND):
    z, s = np.array(kn, float).T; a = np.interp(Z, z, s); k = np.hanning(61); k /= k.sum(); a = np.convolve(np.r_[np.full(30, a[0]), a, np.full(30, a[-1])], k, "valid"); d = np.cumsum(a-1)*.001; return d-np.interp(z0, Z, d)
HS = .80                                              # 머리 배율
UP = [(.97, 1.05), (1.10, 1.05), (1.12, 1.03), (1.52, 1.03), (1.58, .96), (1.64, HS), (2.4, HS)]
DB = table([(-.2, 1), (.17, 1), (.21, 1.17), (.93, 1.17)]+UP)
DA = table([(-.2, 1.05), (1.40, 1.05), (1.44, 1.03), (1.52, 1.03), (1.58, .96), (1.64, HS), (2.4, HS)]); DA = DA+np.interp(1.42, Z, DB)-np.interp(1.42, Z, DA)
SX = np.array([(0,1.),(.20,1.),(.45,.95),(.70,.90),(.95,.875),(1.15,.86),(1.27,.90),(1.40,.97),(1.50,1.02),(1.58,1.02),(1.70,1.)])
SY = np.array([(0,1.),(.20,1.),(.45,.94),(.70,.87),(.95,.83),(1.15,.81),(1.27,.84),(1.40,.89),(1.50,.93),(1.58,.97),(1.70,1.)])
HW = np.array([(0,.33),(.45,.29),(.70,.255),(1.09,.215),(1.15,.205),(1.25,.215),(1.40,.225),(1.50,.36),(1.60,.38)])          # 몸 반폭: 이보다 바깥(팔·망토)은 같은 거리만큼만 따라 움직인다
def W(P):
    P = np.asarray(P, float); x, y, z = P[..., 0], P[..., 1], P[..., 2]
    a = ss(.255, .300, np.abs(x-X0))*ss(-.030, -.060, y)*ss(1.42, 1.32, z)*ss(.60, .70, z)                                   # 팔
    h = ss(1.575, 1.675, z); sx, sy, hw = (np.interp(z, *q.T) for q in (SX, SY, HW)); u = np.clip(x-X0, -hw, hw); w = np.clip(y-Y0, -.21, .18)
    dx, dy = (sx-1)*u, (sy-1)*w; hx, hy = (HS-1)*(x-.030), (HS-1)*(y+.215); dy_h = np.interp(1.52, *SY.T)*0
    dz = np.interp(z, Z, DB)*(1-a)+np.interp(z, Z, DA)*a
    return np.stack([x+dx*(1-h)+hx*h, y+dy*(1-h)+hy*h, z+dz], -1)
def spread_shoulders(P):
    """어깨를 조금 넓히고 들어 각을 세운다(체형 보정 뒤 좌표)"""
    P = np.asarray(P, float).copy(); x, y, z = P[..., 0]-X0, P[..., 1], P[..., 2]; k = ss(.12, .26, np.abs(x))*ss(1.36, 1.52, z)*ss(1.86, 1.72, z); P[..., 0] += np.sign(x)*.016*k; P[..., 2] += .012*k; return P
def F(P): return spread_shoulders(W(P))
def foot(P, s):
    """앞으로 기울어 있던 발을 발목에서 펴서 바닥에 붙인다(보정 전 좌표). s=+1 왼발, -1 오른발"""
    P = np.asarray(P, float); c = np.array([0, -.085, .165]); an = np.radians(-14.5)*ss(.235, .150, P[..., 2]); q = P-c; co, si = np.cos(an), np.sin(an); return np.stack([P[..., 0], c[1]+q[..., 1]*co-q[..., 2]*si, c[2]+q[..., 1]*si+q[..., 2]*co], -1)
if __name__ == "__main__":
    g = lambda z: float(F(np.array([.03, -.3, z]))[2]); H = g(1.95)-GND; hd = (.31)*HS; print("키", round(H, 3), "머리", round(hd, 3), "등신", round(H/hd, 2), "보정 전", round((1.95-GND)/.31, 2))
    for n, z in (("무릎", .55), ("고관절", .97), ("벨트", 1.147), ("어깨", 1.50), ("턱", 1.63), ("눈", 1.785)): print(n, round(g(z)-GND, 3), "키의", round((g(z)-GND)/H, 3))
