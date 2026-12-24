"""촬영: 동작마다 카메라가 천천히 움직인다. 시간표시에 카메라가 묶여 있어 재생하면 장면이 저절로 바뀐다. -- 렌더: blend 폴더 샘플 가로 세로 시작 끝 간격 (시작·끝은 영상에서의 차례)"""
import bpy, sys, os, math, time, json; from mathutils import Vector as V
# 이름, 동작, 첫 프레임, 끝 프레임(그 동작 안에서), 카메라 처음→끝, 보는 곳 처음→끝, 렌즈 처음→끝, 조리개. 어느 장면에도 없는 프레임은 영상에서 뺀다
SHOT = [("왕좌_앉기","왕좌",10,104,(-2.45,2.35,1.62),(-2.05,2.95,1.72),(0,6.5,1.62),(0,6.6,1.42),35,37,4.), ("왕좌_얼굴","왕좌",118,186,(-1.02,4.85,1.98),(-.72,5.02,2.02),(.02,6.50,1.93),(.02,6.50,1.95),62,66,2.8), ("왕좌_일어섬","왕좌",204,300,(1.30,3.05,1.02),(1.05,2.75,.98),(0,6.55,1.50),(0,6.25,1.92),30,29,4.),
 ("돌아서기","돌아서기",12,84,(-1.5,-4.5,.70),(-1.05,-3.55,.90),(0,.1,1.20),(0,0,1.36),33,34,2.8), ("얼굴","돌아서기",85,114,(-.42,-1.62,1.70),(-.30,-1.36,1.72),(.0,-.14,1.765),(.0,-.14,1.775),62,64,2.8), ("치켜들기","치켜들기",8,112,(1.15,-2.75,.42),(.75,-2.95,.38),(-.10,0,1.45),(-.18,0,1.74),28,24,4.),
 ("손뻗기","손뻗기",14,102,(-.75,-3.10,1.34),(-.45,-2.85,1.38),(.10,0,1.47),(.10,0,1.49),34,36,2.4), ("피격","피격",2,50,(1.55,-3.55,1.05),(1.30,-3.25,1.10),(0,-.05,1.20),(0,-.02,1.12),34,35,4.), ("피격_노려봄","피격",51,104,(-.62,-1.95,1.36),(-.42,-1.70,1.46),(.02,-.22,1.52),(0,-.18,1.70),50,54,2.8),
 ("베기","베기",6,84,(-1.75,-3.95,.92),(-1.25,-3.80,.98),(.05,-.35,1.18),(0,-.25,1.22),29,31,4.), ("겨누기","겨누기",10,94,(-2.5,-3.0,.95),(-2.1,-3.2,.85),(-.05,-.35,1.12),(-.05,-.22,1.27),35,34,4.),
 ("내려찍기","내려찍기",8,36,(2.35,-4.35,1.18),(2.15,-4.05,1.10),(-.12,-.1,1.20),(-.14,-.12,1.12),33,34,4.), ("충격","내려찍기",37,66,(.42,-2.30,.46),(.30,-2.10,.50),(-.40,-.36,.26),(-.40,-.34,.30),29,30,4.), ("내려찍기_뒤","내려찍기",67,106,(1.95,-3.95,1.62),(1.55,-3.60,1.42),(-.16,-.16,.98),(-.12,-.12,1.10),33,34,4.),
 ("첫걸음","출발",1,88,(.75,-4.3,.62),(.35,-3.7,.80),(0,0,1.08),(0,0,1.15),36,36,2.8), ("걷기_뒤","출발",101,170,(1.7,3.4,1.35),(1.1,3.7,1.15),(0,0,1.12),(0,0,1.08),34,34,2.8), ("빨라짐_앞","출발",196,272,(-2.3,-3.5,.60),(-1.7,-3.9,.62),(0,.1,1.05),(0,.1,1.05),32,32,4.), ("뛰기_옆뒤","출발",290,362,(2.4,2.6,1.05),(2.5,1.4,.85),(0,.1,1.05),(0,.15,1.0),28,28,4.)]
JOLT = (("내려찍기", 39, 1.), ("치켜들기", 47, .32), ("손뻗기", 71, .22), ("겨누기", 32, .28), ("피격", 13, .55), ("베기", 24, .20), ("베기", 40, .16), ("왕좌", 72, .10))      # 카메라가 흔들리는 순간과 세기
FAST = ("돌아서기", "피격", "베기", "겨누기", "내려찍기", "충격", "빨라짐_앞", "뛰기_옆뒤")      # 빠른 장면에만 움직임 흐림을 켠다
def frames(sc):
    """영상에 쓰는 프레임 차례 → [(프레임, 장면 이름)]"""
    return [(f, n) for n, a, b in json.loads(sc["촬영표"]) for f in range(a, b+1)]
def cams(sc, r, OF):
    """장면별 카메라를 만들고 위치·방향·초점을 프레임마다 적어 둔다"""
    old = bpy.data.collections.get("촬영")
    if old: [bpy.data.objects.remove(o) for o in list(old.objects)]; bpy.data.collections.remove(old); [bpy.data.cameras.remove(c) for c in list(bpy.data.cameras) if c.name.startswith("촬영_")]; [bpy.data.actions.remove(x) for x in list(bpy.data.actions) if x.name.startswith("촬영_")]
    C = bpy.data.collections.new("촬영"); sc.collection.children.link(C); mk = {m.frame: m for m in sc.timeline_markers}
    sc["촬영표"] = json.dumps([(n, OF[k]+a, OF[k]+b) for n, k, a, b, *_ in SHOT], ensure_ascii=False); JT = [(OF[k]+f, g) for k, f, g in JOLT]
    for nm, k_, f0, f1, p0, p1, t0, t1, l0, l1, st in SHOT:
        f0, f1 = OF[k_]+f0, OF[k_]+f1
        c = bpy.data.cameras.new("촬영_"+nm); o = bpy.data.objects.new("촬영_"+nm, c); C.objects.link(o); c.clip_end = 200; c.dof.aperture_fstop = st; c.dof.use_dof = False; o.rotation_mode = "QUATERNION"; K = {"location": [[], [], []], "rotation_quaternion": [[], [], [], []]}; L = []; F = []; q_ = None      # 초점 흐림은 렌더할 때만 켠다(작업 창 속도)
        for f in range(f0, f1+1):
            sc.frame_set(f); u = (f-f0)/(f1-f0); e = u*u*(3-2*u)*.6+u*.4; w = f/30.; q = V(p0).lerp(V(p1), e); g = V(t0).lerp(V(t1), e); q += V((.012*math.sin(w*1.3)+.006*math.sin(w*2.9+1), 0, .010*math.sin(w*1.7+2)+.005*math.sin(w*3.3))); q += sum((V((.016*math.sin((f-h_)*2.3+.6), 0, .032*math.sin((f-h_)*1.9)))*k_*math.exp(-(f-h_)/6.) for h_, k_ in JT if h_ <= f < h_+40), V((0, 0, 0))); R = (g-q).to_track_quat("-Z", "Y"); R = -R if q_ and R.dot(q_) < 0 else R; q_ = R; [K["location"][i].append(q[i]) for i in range(3)]; [K["rotation_quaternion"][i].append(R[i]) for i in range(4)]; L.append(l0+(l1-l0)*e); h = r.matrix_world@r.pose.bones["Head"].head; F.append(max(.5, (h-q).dot((g-q).normalized())-.10))
        def put(id_, path, i, y): id_.keyframe_insert(path, index=i, frame=f0); a = id_.animation_data.action; s = id_.animation_data.action_slot; k = next(k for k in a.layers[0].strips[0].channelbag(s).fcurves if k.data_path == path and k.array_index == max(i, 0)); k.keyframe_points.clear(); k.keyframe_points.add(len(y)); k.keyframe_points.foreach_set("co", [v for j, z in enumerate(y) for v in (f0+j, z)]); k.update()
        [put(o, p, i, y) for p, ys in K.items() for i, y in enumerate(ys)]; put(c, "lens", -1, L); put(c, "dof.focus_distance", -1, F); m = mk.get(f0) or sc.timeline_markers.new(nm, frame=f0); m.camera = o
    m = mk.get(1) or sc.timeline_markers.new(SHOT[0][0], frame=1); m.camera = bpy.data.objects["촬영_"+SHOT[0][0]]; sc.frame_set(1); sc.camera = m.camera
if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--")+1:]; sys.dont_write_bytecode = True; sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "shared")]; import shot; bpy.ops.wm.open_mainfile(filepath=a[0]); sc = bpy.context.scene; D = bpy.data; os.makedirs(a[1], exist_ok=True); shot.gpu(sc, int(a[2])); [setattr(o, "hide_viewport", False) for o in D.collections["캐릭터"].objects]
    sc.render.motion_blur_position = "START"; sc.render.motion_blur_shutter = .5; sc.cycles.adaptive_threshold = .05; sc.cycles.transparent_max_bounces = 24; sc.render.use_persistent_data = True; sc.render.resolution_x, sc.render.resolution_y = int(a[3]), int(a[4]); sc.render.resolution_percentage = 100; sc.render.image_settings.file_format = "PNG"; t0 = time.time(); n = 0
    for i, (f, nm) in list(enumerate(frames(sc), 1))[int(a[5])-1:int(a[6]):int(a[7])]:
        p = f"{a[1]}/{i:04d}.png"
        if os.path.exists(p) and os.path.getsize(p) > 1000: continue
        sc.frame_set(f); sc.camera = D.objects["촬영_"+nm]; sc.camera.data.dof.use_dof = True; sc.render.use_motion_blur = nm in FAST and len(a) < 9; h_ = D.objects["홀흐름"].animation_data.drivers[0].driver; h_.expression = f"v-{10*math.floor(D.objects['Armature']['바닥이동']/10)}" if sc.render.use_motion_blur else "v % 10"; sc.render.filepath = p; bpy.ops.render.render(write_still=True); n += 1
    print("INS 필름", n, "장, 장당 초", round((time.time()-t0)/max(n, 1), 2))
