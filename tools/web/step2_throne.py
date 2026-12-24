"""왕좌가 있는 복도 끝을 불빛까지 굽는다. blender -b 걷기_뛰기.blend -P step2_throne.py -- 굽기폴더 assets폴더
결과: throne.glb(왕좌·단·석상·끝벽·촛불), throne_lit, end_lit(마지막 칸, hall.glb와 같은 펼침), end_floor(바닥 빛), win_big(큰 창)"""
import os
src0 = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "step2_hall.py")).read(); head = src0[:src0.index("# ── 바닥: 색")]
def r_(a, b):
    global head; assert head.count(a) == 1, a[:60]; head = head.replace(a, b)
r_(' | {o.name for o in sc.objects if o.parent and o.parent.name == "왕좌흐름"}', ""); r_('"불씨빛", "바닥빛", "화로불꽃", "왕좌", "석상", "촛불", "큰창"', '"불씨빛", "바닥빛", "화로불꽃", "바닥안개"'); r_('if o.name in hide or rl:', 'if o.name in hide or (rl and not o.name.startswith(("왕좌", "석상", "촛불", "큰창"))):'); r_("sc.frame_set(1300)", "sc.frame_set(150)")
exec(head); from mathutils import Matrix, Vector
print("INS 켜진 빛", [o.name for o in sc.objects if o.type == "LIGHT" and not o.hide_render]); at = lambda o: o.matrix_world@(sum((Vector(c) for c in o.bound_box), Vector())/8)
z = sorted({(round((bpy.data.objects["왕좌_단"].matrix_world@v.co).y, 2), round((bpy.data.objects["왕좌_단"].matrix_world@v.co).z, 2)) for v in bpy.data.objects["왕좌_단"].data.vertices}); print("INS 단 옆모습", z)
print("INS 뒤쪽 칸", [o.name for o in sc.objects if o.type == "MESH" and o.name.startswith("홀_") and not o.hide_render and at(o).y > 10])
from mathutils import Vector as V_; cam = bpy.data.objects.new("보는자리", bpy.data.cameras.new("보는자리")); sc.collection.objects.link(cam); cam.location = (0, -3., 1.7); cam.rotation_euler = (math.pi/2, 0, 0); sc.camera = cam
fl = bpy.data.objects["바닥"]; mf = fl.data.materials[0]; wh = bpy.data.materials.new("흰바닥"); wh.use_nodes = True; w_ = next(n for n in wh.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); w_.inputs["Base Color"].default_value = (.5, .5, .5, 1); w_.inputs["Specular IOR Level"].default_value = 0; w_.inputs["Roughness"].default_value = 1; fl.data.materials[0] = wh
if len(A) < 3: p2 = plane("판2", -8.6, 8.6, -10., 12.); i = image(860, 1100); bake(p2, fl, "DIFFUSE", 768, .01, .1, pass_filter={"DIRECT", "INDIRECT"}); save(i, "end_floor"); fl.data.materials[0] = mf
if len(A) < 3: g = bpy.data.objects["끝벽_창"]; Y = at(g).y; me = bpy.data.meshes.new("win_big"); me.from_pydata([(-3.45, Y-.02, 1.95), (3.45, Y-.02, 1.95), (3.45, Y-.02, 12.45), (-3.45, Y-.02, 12.45)], [], [(0, 1, 2, 3)]); u = me.uv_layers.new(name="web"); [setattr(u.data[k], "uv", c) for k, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; me.materials.append(bm); o = bpy.data.objects.new("win_big", me); sc.collection.objects.link(o); i = image(1004, 1528); bake(o, g, "EMIT", 16, .01, .3); save(i, "win_big"); print("INS 큰 창 자리", round(Y, 2))
# ── 왕좌 쪽 물건
pick = {k: k for k in ("끝벽", "왕좌", "왕좌_단", "왕좌_반기둥", "왕좌_방석", "왕좌_불문양", "왕좌_사슬", "왕좌_쇠", "왕좌_융단", "왕좌_조각", "촛대", "촛불", "석상", "석상.001", "석상받침", "석상받침.001", "화로.017", "화로.018", "화로숯.017", "화로숯.018")}; goal = {"끝벽": 9000, "왕좌_사슬": 5000, "석상": 9000, "석상.001": 9000, "촛불": 3000, "촛대": 3000, "왕좌_조각": 2600}
def mod(a, b): global body; assert body.count(a) == 1, a[:60]; body = body.replace(a, b)
body = src0[src0.index("low = {}\nfor n, on"):src0.index("i = image(4096, 4096)\n")]; mod('SC = {"기둥": 1., "벽": .8, "깃발": .9, "부스러기": .7}', 'SC = {"끝벽": .55, "왕좌": 2.4, "왕좌_단": 1.5, "왕좌_조각": 2., "왕좌_융단": 1.6, "왕좌_쇠": 1.6, "왕좌_반기둥": 2., "왕좌_불문양": 1.5, "촛대": 1., "촛불": .8, "왕좌_사슬": .8, "석상": 1.5, "석상.001": 1.5}'); exec(body)
# 얇은 천은 뒷면이 보이는 자리가 있어, 보는 쪽을 향하게 면을 돌려놓고 굽는다
import bmesh; FLIP = ("석상", "석상.001", "왕좌_융단", "왕좌_방석"); ONLY = A[2].split(",") if len(A) > 2 else None
for n in FLIP:
    me = low[n][0].data; q = bmesh.new(); q.from_mesh(me); q.normal_update(); f = [f for f in q.faces if f.normal.dot(cam.location-f.calc_center_median()) < 0]; bmesh.ops.reverse_faces(q, faces=f); q.to_mesh(me); q.free(); print("INS 돌림", n, len(f), len(me.polygons))
# 융단과 방석은 원본 면도 아래를 보고 있어 빛을 못 받는다. 굽는 동안만 위로 돌린다(파일은 저장하지 않는다)
for n in ("왕좌_융단", "왕좌_방석"):
    me = low[n][1].data; q = bmesh.new(); q.from_mesh(me); q.normal_update(); up = sum(f.normal.z*f.calc_area() for f in q.faces); print("INS 원본 면", n, round(up, 2), [m.type for m in low[n][1].modifiers])
    if up < 0: bmesh.ops.reverse_faces(q, faces=q.faces[:]); q.to_mesh(me)
    q.free()
vl.update()
b.view_from = "ACTIVE_CAMERA"; i = image(4096, 4096)
for n, (c, h) in low.items():
    if ONLY and n not in ONLY: continue
    bake(c, h, "COMBINED", 48 if n.startswith(("촛불", "화로숯", "왕좌_불")) else 384, .03, .10); print("INS 구움", n, round(time.time()-t0, 1), flush=True)
save(i, "throne_part" if ONLY else "throne_lit"); b.view_from = "ABOVE_SURFACE"
bpy.ops.object.select_all(action="DESELECT"); [c.select_set(True) for c in Lw]; vl.objects.active = Lw[0]; bpy.ops.object.join(); vl.objects.active.name = "throne"; bpy.ops.export_scene.gltf(filepath=assets+"/throne.glb", export_format="GLB", use_selection=True, export_normals=False, export_materials="NONE", export_animations=False, export_yup=True, export_skins=False, export_morph=False); print("INS throne.glb", os.path.getsize(assets+"/throne.glb"), round(time.time()-t0, 1), flush=True); vl.objects.active.hide_render = True
if ONLY: sys.exit()
# ── 마지막 칸: 큰 창 달빛과 촛불을 받은 벽·기둥
bpy.ops.import_scene.gltf(filepath=assets+"/hall.glb"); c = next(o for o in bpy.context.selected_objects if o.type == "MESH"); c.data.materials.clear(); c.data.materials.append(bm); vl.update(); hs = [o for o in sc.objects if o.type == "MESH" and not o.hide_render and o.parent and o.parent.name == "홀흐름" and o.name.startswith(("홀_기둥", "홀_벽", "홀_깃", "홀_부", "화로")) and -.3 < at(o).y < 9.9]; print("INS 마지막 칸", [(o.name, round(at(o).y, 1)) for o in hs], [round(q, 1) for q in c.bound_box[0]], [round(q, 1) for q in at(c)])
i = image(4096, 4096); sc.cycles.samples = 320; c.hide_render = False; bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in hs+[c]]; vl.objects.active = c; b.use_selected_to_active = True; b.cage_extrusion = .03; b.max_ray_distance = .12; bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT", "COLOR"}); save(i, "end_lit"); print("INS 끝", round(time.time()-t0, 1))
