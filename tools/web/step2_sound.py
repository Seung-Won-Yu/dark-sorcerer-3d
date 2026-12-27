"""영상의 소리 합성 코드를 그대로 써서 동작마다 따로 떨어진 소리를 만든다.
blender -b --python step2_sound.py -- 임시폴더   → 이름.wav, sound.json(미리 울리기 시작하는 초)
이어서 pack_scene.py 첫머리의 명령으로 m4a로 바꾼다."""
import os, sys, json, wave
W = os.path.dirname(os.path.abspath(__file__)); out = sys.argv[sys.argv.index("--")+1]; os.makedirs(out, exist_ok=True); src = open(os.path.join(W, "../character/sound.py")).read(); json.dump({"frames": 180, "ev": {}, "steps": [], "cloth": []}, open(out+"/_.json", "w")); sys.argv = ["x", "--", out+"/_.json", out+"/_.wav"]
exec(src[:src.index("# 바탕:")]); exec(src[src.index("def boom("):src.index("E = J[")]); ev = src[src.index("# 치켜들기: 힘이"):src.index("# 성당 울림")]; mix = src[src.index("n = int(3.0*SR)"):src.index("m = 1 <<")]; irs = None; blocks = {}
import re
for q in re.split(r"\n(?=# )", ev): blocks[q[2:].split(":")[0]] = q
def cut(name, block, pre, length, E_=None, gain=1., J_=None):
    """앞 pre초부터 시작해 length초짜리 조각으로 남긴다"""
    global dry, wet, E, J, rng
    dry[:] = 0; wet[:] = 0; f = (pre+.02)*FPS+1; E = {name.rstrip("0123456789"): f} if E_ is None else E_(f); J = J_(f) if J_ else {"steps": [], "cloth": []}; exec(blocks[block], globals())
    rng = np.random.default_rng(11); g = dict(np=np, SR=SR, rng=rng, band=band); exec(mix, g); ir = g["ir"]; n_ = int((length+pre)*SR); m = 1 << int(math.ceil(math.log2(len(wet)+len(ir)))); rv = np.stack([np.fft.irfft(np.fft.rfft(wet[:, c], m)*np.fft.rfft(ir[:, c], m), m)[:n_] for c in range(2)], 1); y = (dry[:n_]+.8*rv)*gain; y = np.tanh(y*1.25)/np.tanh(1.25); k = int(.35*SR); y[-k:] *= np.linspace(1, 0, k)[:, None]**1.5; put(name, y); INFO[name] = round(pre+.02, 3)
def put(name, y): w = wave.open(f"{out}/{name}.wav", "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(y, -1, 1)*32767).astype("<i2").tobytes()); w.close(); print("INS", name, round(len(y)/SR, 2), "초 최대", round(float(np.abs(y).max()), 2), flush=True)
INFO = {}; key = lambda k: next(q for q in blocks if q.startswith(k))
cut("치켜들기", key("치켜들기"), 1.25, 4.2); cut("내려찍기", key("내려찍기"), .42, 3.4); cut("손뻗기", key("손뻗기"), 1.75, 2.2); cut("겨누기", key("겨누기"), .4, 2.2); cut("베기1", key("베기"), .26, 1.7, lambda f: {"베기": [f]}); cut("피격", key("피격"), .34, 2.4)
b2 = blocks[key("베기")]; blocks["베기둘"] = b2.replace("for i, f in enumerate(E", "for i, f in ((1, q) for q in E").replace('["베기"]):', '["베기"]):'); blocks["베기둘"] = blocks["베기둘"].replace('E["베기"]):', 'E["베기"]):'); cut("베기2", "베기둘", .26, 1.5, lambda f: {"베기": [f]})
cut("앉음", key("왕좌"), .05, 1.2, lambda f: {"앉음": [(f, 1.)], "짚음": []}, 1.5); cut("짚음", key("왕좌"), .02, 1.1, lambda f: {"앉음": [], "짚음": [(f, 1.)]}, 1.6)
for i in range(4): rng = np.random.default_rng(20+i); cut(f"발{i+1}", key("발소리"), .01, .75, lambda f: {}, 1.5, lambda f: {"steps": [(f, 1., (-1, 1)[i % 2]*.4)], "cloth": []})
cut("천", key("발소리"), .3, .8, lambda f: {}, 1.6, lambda f: {"steps": [], "cloth": [(f, .6, .1)]})
# 바탕: 20초를 만들고 끝 4초를 앞과 겹쳐 이음새 없이 되풀이되게 한다
N = 24*FPS; L = int(N/FPS*SR); dry, wet = np.zeros((L+SR*5, 2)), np.zeros((L+SR*5, 2)); rng = np.random.default_rng(7); exec(src[src.index("t = T(N/FPS); dr"):src.index("def boom(")]); y = dry[:L]; fd = 4*SR; w_ = np.sqrt(np.linspace(0, 1, fd))[:, None]; z = y[:L-fd].copy(); z[:fd] = y[:fd]*w_+y[L-fd:]*np.sqrt(1-w_**2); put("바탕", z*1.6); json.dump(INFO, open(out+"/sound.json", "w"), ensure_ascii=False)
