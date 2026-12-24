"""작업 창용 가벼운 모델. -- part 입력 k n 출력 | -- merge 입력 출력 조각…  (렌더에는 원본, 작업 창에는 가벼운 모델)"""
import bpy, sys, re, os, time; t0 = time.time(); sys.dont_write_bytecode = True; A = sys.argv[sys.argv.index("--")+1:]; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
RAT = {"가면": .24, "팔사슬": .24, "후드와망토": .30, "흉갑": .30, "타일치마": .12, "튜닉": .12, "가죽바지": .10, "자락": .30}; DEF = .14
bpy.ops.wm.open_mainfile(filepath=A[1]); sc = bpy.context.scene; P = sorted([o for o in bpy.data.collections["캐릭터"].objects if o.type == "MESH"], key=lambda o: -len(o.data.vertices))
def iron(me):
    """줄이면서 접힌 바늘 모양 삼각형을 편다(작업 창에서 하얀 점으로 보인다)"""
    import numpy as np
    n = len(me.vertices); P = np.empty(n*3, np.float32); me.vertices.foreach_get("co", P); P = P.reshape(-1, 3).astype(float); me.calc_loop_triangles(); T = np.empty(len(me.loop_triangles)*3, np.int32); me.loop_triangles.foreach_get("vertices", T); T = T.reshape(-1, 3); E = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); E = np.vstack([E, E[:, ::-1]]); c_ = np.maximum(np.bincount(E[:, 0], minlength=n), 1)
    for _ in range(12):
        N = np.cross(P[T[:, 1]]-P[T[:, 0]], P[T[:, 2]]-P[T[:, 0]]); a = np.linalg.norm(N, axis=1); V_ = np.stack([sum(np.bincount(T[:, i], N[:, c], n) for i in range(3)) for c in range(3)], 1); V_ /= np.maximum(np.linalg.norm(V_, axis=1, keepdims=True), 1e-12); M_ = np.stack([np.bincount(E[:, 0], V_[E[:, 1], c], n) for c in range(3)], 1); M_ /= np.maximum(np.linalg.norm(M_, axis=1, keepdims=True), 1e-12); l = max_ = np.max([np.linalg.norm(P[T[:, i]]-P[T[:, i-1]], axis=1) for i in range(3)], 0)
        bad = ((N/np.maximum(a, 1e-12)[:, None]*M_[T].mean(1)).sum(1) < .55) | (a < .06*l*l); w = np.zeros(n); w[np.unique(T[bad])] = .6; w[P[:, 2] < 1.60] = 0; Q = np.stack([np.bincount(E[:, 0], P[E[:, 1], c], n) for c in range(3)], 1)/c_[:, None]; P = P+(Q-P)*w[:, None]
    li = ((V_*(P-np.array([0, -.15, 1.80]))).sum(1) < 0) & (P[:, 2] > 1.68) & (np.abs(P[:, 0]) < .21); P[li] += V_[li]*.003      # 안감이 겉감 밖으로 비치지 않게
    print("INS 편 삼각형", int(bad.sum()), "점", int((w > 0).sum())); me.vertices.foreach_set("co", P.astype(np.float32).ravel()); me.update()
if A[0] == "part":
    k, n = int(A[2]), int(A[3]); load = [0]*n; out = set()
    for o in P:
        i = load.index(min(load)); load[i] += len(o.data.vertices)
        if i != k: continue
        c = bpy.data.objects.new("t", o.data); sc.collection.objects.link(c); m = c.modifiers.new("d", "DECIMATE"); m.ratio = RAT.get(o.name, DEF); m.use_collapse_triangulate = True; bpy.context.view_layer.update(); d = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(c.evaluated_get(d), preserve_all_data_layers=True, depsgraph=d); me.name = "화면용_"+o.name; o.name == "후드와망토" and iron(me); out.add(me)
    bpy.data.libraries.write(A[4], out, compress=False); print("INS 조각", k, len(out), round(time.time()-t0, 1))
else:
    import bonefit as BF; r = bpy.data.objects["Armature"]; cl = bpy.data.collections.new("화면용"); sc.collection.children.link(cl); bpy.data.collections["인물빛"].children.link(cl); base = set(bpy.data.materials); tot = [0, 0]
    for f in A[3:]:
        with bpy.data.libraries.load(f) as (a, b): b.meshes = [m for m in a.meshes if m.startswith("화면용_")]
        for me in b.meshes:
            o = bpy.data.objects[me.name[4:]]; c = bpy.data.objects.new(me.name, me); cl.objects.link(c); tot[0] += len(o.data.vertices); tot[1] += len(me.vertices)
            if [g.name for g in c.vertex_groups] != [g.name for g in o.vertex_groups]: c.vertex_groups.clear(); [c.vertex_groups.new(name=g.name) for g in o.vertex_groups]
            for i, m in enumerate(me.materials): me.materials[i] = bpy.data.materials[re.sub(r"\.\d{3}$", "", m.name)]
            c.parent = r; c.matrix_parent_inverse = r.matrix_world.inverted(); m = c.modifiers.new("뼈대", "ARMATURE"); m.object = r; m.use_deform_preserve_volume = True; c.hide_render = True; c.hide_select = True; o.hide_viewport = True
            if me.name.endswith("후드와망토"): BF.sway(c, r)
            if me.name.endswith("장갑"): BF.grip_from(c, o); BF.fist(c)
            if me.name.endswith(("부츠", "정강이보호대")): BF.toebend(c, r)
    [bpy.data.materials.remove(m) for m in list(bpy.data.materials) if m not in base]; BF.action(r)
    for o in bpy.context.selected_objects: o.select_set(False)
    r.hide_render = True; bpy.context.view_layer.objects.active = r; r.select_set(True); bpy.ops.object.mode_set(mode="POSE"); bpy.ops.wm.save_as_mainfile(filepath=A[2], compress=True); print("INS 점", *tot, round(time.time()-t0, 1), "MB", round(os.path.getsize(A[2])/1e6, 1))
