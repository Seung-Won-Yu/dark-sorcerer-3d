"""성 한 칸(10 m)을 불빛까지 구워 가벼운 배경으로 만든다. blender -b 걷기_뛰기.blend -P step2_hall.py -- 굽기폴더 assets폴더
결과: hall.glb(기둥·벽·깃발·화로), hall_lit(색+빛), win_L/R(창), floor_{color,rn,normal}, floor_light"""
import bpy, sys, os, re, time, math, numpy as np
t0 = time.time(); A = sys.argv[sys.argv.index("--")+1:]; out, assets = A[:2]; os.makedirs(out, exist_ok=True); sc = bpy.context.scene; vl = bpy.context.view_layer; r = bpy.data.objects["Armature"]; vl.objects.active = r; r.mode != "OBJECT" and bpy.ops.object.mode_set(mode="OBJECT")
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "step1_lite.py")).read(); exec(src[src.index("co = lambda"):src.index("col = bpy.data")]); exec(src[src.index("def charts("):src.index("def act(L)")])
hide = {o.name for n in ("캐릭터", "화면용", "효과") if n in bpy.data.collections for o in bpy.data.collections[n].objects} | {o.name for o in sc.objects if o.parent and o.parent.name == "왕좌흐름"} | {o.name for o in sc.objects if o.name.startswith(("홀_빛줄기", "불티", "불씨빛", "바닥빛", "화로불꽃", "왕좌", "석상", "촛불", "큰창"))}
for o in sc.objects:
    rl = o.type == "LIGHT" and o.light_linking.receiver_collection
    if o.name in hide or rl: o.hide_render = True
    if not o.hide_render: o.hide_viewport = False
sc.timeline_markers.clear(); sc.frame_set(1300); vl.update(); Y0 = -15.68; pick = {"기둥": "홀_기둥.003", "벽": "홀_벽.003", "깃발": "홀_깃발.003", "깃대": "홀_깃대.003", "부스러기": "홀_부스러기.003", "화로L": "화로.005", "화로R": "화로.006", "숯L": "화로숯.005", "숯R": "화로숯.006"}; goal = {"기둥": 15000, "벽": 11000, "깃발": 2400, "부스러기": 3600}
for m in bpy.data.materials:                                    # 카메라 거리 안개를 뺀다
    if not m.node_tree: continue
    for o in [n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL" and n.target != "EEVEE"]:
        if not o.inputs[0].links: continue
        s = o.inputs[0].links[0].from_node
        if s.type == "MIX_SHADER" and s.inputs[1].links and s.inputs[1].links[0].from_node.type in ("BSDF_PRINCIPLED", "EMISSION"): m.node_tree.links.new(s.inputs[1].links[0].from_socket, o.inputs[0])
        elif s.type == "MIX_SHADER": f = s.inputs[2].links[0].from_node; f.type == "MIX_SHADER" and m.node_tree.links.new(f.inputs[1].links[0].from_socket, s.inputs[2])
sc.render.engine = "CYCLES"; pf = bpy.context.preferences.addons["cycles"].preferences; pf.compute_device_type = "METAL"; pf.get_devices(); [setattr(d, "use", True) for d in pf.devices]; sc.cycles.device = "GPU"; sc.cycles.use_adaptive_sampling = False; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 5; sc.cycles.diffuse_bounces = 4; sc.cycles.sample_clamp_indirect = 3.
b = sc.render.bake; b.margin = 0; b.use_clear = False; b.target = "IMAGE_TEXTURES"; bm = bpy.data.materials.new("굽는자리"); bm.use_nodes = True; tn = bm.node_tree.nodes.new("ShaderNodeTexImage"); bm.node_tree.nodes.active = tn
def image(w, h): i = bpy.data.images.new("구움", w, h, alpha=True, float_buffer=True); i.colorspace_settings.name = "Non-Color"; i.generated_color = (0, 0, 0, 0); tn.image = i; return i
def save(i, n): w, h = i.size; a = np.empty(w*h*4, np.float32); i.pixels.foreach_get(a); a = a.reshape(h, w, 4); np.save(f"{out}/{n}.npy", a.astype(np.float16)); on = a[..., 3] > 0; print("INS", n, "채움", round(float(on.mean()), 3), "평균", a[on][:, :3].mean(0).round(4).tolist(), "최대", round(float(a[on][:, :3].max()), 2), round(time.time()-t0, 1), flush=True); bpy.data.images.remove(i)
def bake(lo, hi, kind, sp, ext, ray, **k):
    sc.cycles.samples = sp; lo.hide_render = False; bpy.ops.object.select_all(action="DESELECT"); hi and hi.select_set(True); lo.select_set(True); vl.objects.active = lo; b.use_selected_to_active = bool(hi); b.cage_extrusion = ext; b.max_ray_distance = ray; bpy.ops.object.bake(type=kind, **k); lo.hide_render = True
def plane(n, x0, x1, y0, y1, flip=False):
    me = bpy.data.meshes.new(n); me.from_pydata([(x0, y0, .002), (x1, y0, .002), (x1, y1, .002), (x0, y1, .002)], [], [(0, 1, 2, 3)]); u = me.uv_layers.new(name="web"); [setattr(u.data[i], "uv", c) for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; me.materials.append(bm); o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); o.hide_render = True; return o
def emit(mat, key):
    """재질의 값 하나를 그대로 빛나게 바꿔 끼운다. 되돌리는 함수를 준다"""
    nt = mat.node_tree; o = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.target != "EEVEE"); old = o.inputs[0].links[0].from_socket; s = old.node; e = nt.nodes.new("ShaderNodeEmission"); q = s.inputs[key]; (nt.links.new(q.links[0].from_socket, e.inputs[0]) if q.is_linked else e.inputs[0].__setattr__("default_value", (q.default_value,)*3+(1,) if key == "Roughness" else q.default_value)); nt.links.new(e.outputs[0], o.inputs[0]); return lambda: nt.links.new(old, o.inputs[0])
# ── 바닥: 색·거칠기·굴곡은 판석 16줄(10.56 m), 빛은 화로 간격(10 m)으로 되풀이된다
fl = bpy.data.objects["바닥"]; mf = fl.data.materials[0]; L1, FD = 10.56, 1.6; p1 = plane("판1", -8.6, 8.6, -20., -20.+L1+FD); H = int(round(2048*(L1+FD)/L1/2)*2)
again = not os.path.exists(out+"/floor_light.npy")
for k, n, sp in (("Base Color", "floor_color", 8), ("Roughness", "floor_rough", 8)) if again else (): back = emit(mf, k); i = image(3440, H); bake(p1, fl, "EMIT", sp, .01, .1); save(i, n); back()
if again: i = image(3440, H); bake(p1, fl, "NORMAL", 12, .01, .1); save(i, "floor_normal")
wh = bpy.data.materials.new("흰바닥"); wh.use_nodes = True; w_ = next(n for n in wh.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); w_.inputs["Base Color"].default_value = (.5, .5, .5, 1); w_.inputs["Specular IOR Level"].default_value = 0; w_.inputs["Roughness"].default_value = 1; fl.data.materials[0] = wh; fl2 = mf
p2 = plane("판2", -8.6, 8.6, Y0, Y0+10)
if again: i = image(860, 500); bake(p2, fl, "DIFFUSE", 1024, .01, .1, pass_filter={"DIRECT", "INDIRECT"}); save(i, "floor_light")
fl.data.materials[0] = mf
# ── 창: 유리만 따로 굽는다
for s, x, n in (("달쪽", 8.8, "win_R"), ("그늘쪽", -8.8, "win_L")):
    g = bpy.data.objects[f"홀_창{s}.003"]; x = g.data.vertices[0].co.x; me = bpy.data.meshes.new(n); d = -.02 if x > 0 else .02; me.from_pydata([(x+d, Y0, 1.9), (x+d, Y0+10, 1.9), (x+d, Y0+10, 8.), (x+d, Y0, 8.)], [], [(0, 1, 2, 3)] if x < 0 else [(3, 2, 1, 0)]); u = me.uv_layers.new(name="web"); uv = ((0, 0), (1, 0), (1, 1), (0, 1)); [setattr(u.data[i], "uv", uv[l.vertex_index]) for i, l in enumerate(me.loops)]; me.materials.append(bm); o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); i = image(1600, 976); bake(o, g, "EMIT", 16, .01, .3); save(i, n)
# ── 기둥·벽·깃발·화로
low = {}
for n, on in pick.items():
    h = bpy.data.objects[on]; M = h.matrix_world.copy(); me = h.data.copy(); me.transform(M); c = bpy.data.objects.new("웹홀_"+n, me); sc.collection.objects.link(c); m = c.modifiers.new("d", "DECIMATE"); m.ratio = min(1., goal.get(n, 1e9)/len(tri(me))); m.use_collapse_triangulate = True; vl.update(); d = bpy.context.evaluated_depsgraph_get(); m2 = bpy.data.meshes.new_from_object(c.evaluated_get(d), preserve_all_data_layers=True, depsgraph=d); c.modifiers.clear(); c.data = m2; m2.shade_smooth(); [m2.uv_layers.remove(u) for u in list(m2.uv_layers)]; m2.uv_layers.new(name="web"); charts(m2, 60., 3, 6); m2.materials.clear(); m2.materials.append(bm); m2.polygons.foreach_set("material_index", np.zeros(len(m2.polygons), np.int32)); c.hide_render = True; low[n] = (c, h); print("INS 줄임", n, len(tri(h.data)), "→", len(tri(m2)), flush=True)
Lw = [c for c, _ in low.values()]; bpy.ops.object.select_all(action="DESELECT"); [c.select_set(True) for c in Lw]; vl.objects.active = Lw[0]; bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.unwrap(method="ANGLE_BASED", fill_holes=True, correct_aspect=False, margin=0.); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode="OBJECT"); SC = {"기둥": 1., "벽": .8, "깃발": .9, "부스러기": .7}
for n, (c, _) in low.items(): u = c.data.uv_layers["web"].data; a = np.empty(len(u)*2, np.float32); u.foreach_get("uv", a); u.foreach_set("uv", a*SC.get(n, 1.3))
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="ADD", margin=.0009, shape_method="CONVEX"); bpy.ops.object.mode_set(mode="OBJECT")
i = image(4096, 4096)
for n, (c, h) in low.items(): bake(c, h, "EMIT" if n[0] == "숯" else "DIFFUSE", 32 if n[0] == "숯" else 320, .03, .12, **({} if n[0] == "숯" else {"pass_filter": {"DIRECT", "INDIRECT", "COLOR"}})); print("INS 구움", n, round(time.time()-t0, 1), flush=True)
save(i, "hall_lit"); mb = bpy.data.materials["깃발천"]; nt = mb.node_tree; o = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.target != "EEVEE"); s = o.inputs[0].links[0].from_node; e = nt.nodes.new("ShaderNodeEmission"); nt.links.new(s.inputs[0].links[0].from_socket, e.inputs[0]); nt.links.new(e.outputs[0], o.inputs[0]); i = image(2048, 2048); bake(low["깃발"][0], low["깃발"][1], "EMIT", 16, .03, .12); save(i, "hall_alpha")
for c in Lw: c.data.transform(__import__("mathutils").Matrix.Translation((0, -Y0, 0)))
bpy.ops.object.select_all(action="DESELECT"); [c.select_set(True) for c in Lw]; vl.objects.active = Lw[0]; bpy.ops.object.join(); vl.objects.active.name = "hall"; bpy.ops.export_scene.gltf(filepath=assets+"/hall.glb", export_format="GLB", use_selection=True, export_normals=False, export_materials="NONE", export_animations=False, export_yup=True, export_skins=False, export_morph=False); print("INS hall.glb", os.path.getsize(assets+"/hall.glb"), round(time.time()-t0, 1))
