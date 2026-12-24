"""2단계: 정밀 모델의 재질을 가벼운 모델의 그림으로 굽는다.
blender -b lite.blend -P step2_bake.py -- 묶음(A|B|C) 크기 출력폴더 [부품,부품]   → 폴더/묶음_{color,rm,normal,ao}.npy"""
import bpy, sys, os, time, numpy as np
t0 = time.time(); A = sys.argv[sys.argv.index("--")+1:]; grp, size, out = A[0], int(A[1]), A[2]; only = A[3].split(",") if len(A) > 3 else None; sc = bpy.context.scene; vl = bpy.context.view_layer; os.makedirs(out, exist_ok=True)
r = bpy.data.objects["Armature"]; vl.objects.active = r; r.mode != "OBJECT" and bpy.ops.object.mode_set(mode="OBJECT"); low = {o.name[2:]: o for o in bpy.data.collections["웹"].objects}; hc = bpy.data.collections.new("굽기"); sc.collection.children.link(hc); high = {}
for n in low:
    h = bpy.data.objects[n].copy(); h.data = h.data.copy(); h.animation_data_clear(); hc.objects.link(h); h.parent = None; h.modifiers.clear(); h.data.shape_keys and h.shape_key_clear(); h.hide_viewport = h.hide_render = False; high[n] = h
keep = set(high.values()) | set(low.values())
for o in sc.objects:
    if o not in keep: o.hide_render = True
for o in low.values(): o.hide_render = True; o.data.shape_keys and o.shape_key_clear(); o.hide_viewport = False
k_ = [k for k in bpy.data.shape_keys if k.user is None]; k_ and bpy.data.batch_remove(k_)
sc.render.engine = "CYCLES"; pf = bpy.context.preferences.addons["cycles"].preferences; pf.compute_device_type = "METAL"; pf.get_devices(); [setattr(d, "use", True) for d in pf.devices]; sc.cycles.device = "GPU"; sc.cycles.use_denoising = False; sc.cycles.use_adaptive_sampling = False
if not sc.world: sc.world = bpy.data.worlds.new("w")
sc.world.light_settings.distance = .10; b = sc.render.bake; b.use_selected_to_active = True; b.use_cage = False; b.cage_extrusion = .004; b.max_ray_distance = .014; b.margin = 0; b.use_clear = False; b.normal_space = "TANGENT"; b.target = "IMAGE_TEXTURES"
# 재질마다 굽는 값이 바로 나오게 바꿔 끼운다
mats = {s.material for h in high.values() for s in h.material_slots if s.material}; info = {}
for m in mats:
    nt = m.node_tree; o = [n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.target in ("CYCLES", "ALL")]; o = next((x for x in o if x.target == "CYCLES"), o[0]); s = o.inputs[0].links[0].from_node; assert s.type == "BSDF_PRINCIPLED", (m.name, s.type); src = lambda k: (s.inputs[k].links[0].from_socket if s.inputs[k].is_linked else s.inputs[k].default_value); e = nt.nodes.new("ShaderNodeEmission"); cc = nt.nodes.new("ShaderNodeCombineColor"); info[m] = (nt, o, s, e, cc, src("Base Color"), src("Alpha"), src("Roughness"), src("Metallic"))
def put(nt, v, sock):
    [nt.links.remove(l) for l in list(sock.links)]
    if isinstance(v, bpy.types.NodeSocket): nt.links.new(v, sock)
    else: sock.default_value = v if not hasattr(v, "__len__") else tuple(v)
def mode(k):
    for nt, o, s, e, cc, c, a, ro, me in info.values():
        if k == "color": put(nt, c, e.inputs[0])
        if k == "rm": put(nt, a, cc.inputs[0]); put(nt, ro, cc.inputs[1]); put(nt, me, cc.inputs[2]); nt.links.new(cc.outputs[0], e.inputs[0])
        if k in ("normal", "ao"): put(nt, 1., s.inputs["Alpha"])
        nt.links.new((e if k in ("color", "rm") else s).outputs[0], o.inputs[0])
img = {}; bm = bpy.data.materials.new("굽는자리"); bm.use_nodes = True; tn = bm.node_tree.nodes.new("ShaderNodeTexImage"); bm.node_tree.nodes.active = tn; uv = bm.node_tree.nodes.new("ShaderNodeUVMap"); uv.uv_map = "web"; bm.node_tree.links.new(uv.outputs[0], tn.inputs[0])
P = [n for n in low if low[n]["묶음"] == grp and (not only or n in only)]
for n in P:
    o = low[n]; [setattr(s, "material", bm) for s in o.material_slots]; o.data.uv_layers.active = o.data.uv_layers["web"]
for k, sp in (("color", 8), ("rm", 8), ("normal", 12), ("ao", 48)):
    mode(k); i = bpy.data.images.new("구움_"+k, size, size, alpha=True, float_buffer=True); i.colorspace_settings.name = "Non-Color"; i.generated_color = (0, 0, 0, 0); tn.image = i; sc.cycles.samples = sp
    for n in P:
        for q, h in high.items(): h.hide_render = not (q == n or (k == "ao" and n != "후드와망토" and q != "후드와망토"))
        l = low[n]; l.hide_render = False; bpy.ops.object.select_all(action="DESELECT"); high[n].select_set(True); l.select_set(True); vl.objects.active = l; b.max_ray_distance = .03 if n in ("팔사슬", "가죽바지") else .014; b.cage_extrusion = .006 if n in ("팔사슬", "후드와망토", "자락") else .004
        bpy.ops.object.bake(type={"color": "EMIT", "rm": "EMIT", "normal": "NORMAL", "ao": "AO"}[k]); l.hide_render = True
    a = np.empty(size*size*4, np.float32); i.pixels.foreach_get(a); a = a.reshape(size, size, 4); np.save(f"{out}/{grp}_{k}.npy", a.astype(np.float16)); print("INS", grp, k, "채움", round(float((a[..., 3] > 0).mean()), 3), "평균", a[a[..., 3] > 0][:, :3].mean(0).round(3).tolist(), round(time.time()-t0, 1), flush=True); bpy.data.images.remove(i)
