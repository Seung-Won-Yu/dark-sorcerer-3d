"""조립. -- 저장경로 [부위,부위…]"""
import sys, os, time; t0 = time.time(); sys.dont_write_bytecode = True; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
A_ = sys.argv[sys.argv.index("--")+1:]; OUTB = A_[0]; ON = set(A_[1].split(",")) if len(A_) > 1 else None
import parts as G, mats, shot; from parts import *; import cloak
empty(); sc = bpy.context.scene; mats.all_(); on = lambda n: ON is None or n in ON; lap_ = lambda n: print("INS", n, round(time.time()-t0, 1))
on("몸통") and (torso(), lap_("몸통")); on("팔") and (arms(), lap_("팔")); on("다리") and (legs(), lap_("다리"))
if on("가면"): import visor; visor.make(); lap_("가면")
on("천") and (cloak.make(), lap_("천")); on("천") and on("몸통") and (cloak.discs(), lap_("장식판"))
kit.GROUP[:] = [("가면", ("마스크", "눈", "속두건")), ("어깨갑옷", ("견갑", "상완판")), ("팔사슬", ("사슬소매",)), ("팔보호대", ("팔꿈치", "완갑", "손목판")), ("장갑", ("장갑", "손가락", "손등판")), ("흉갑", ("가슴판", "조각가슴")), ("튜닉", ("튜닉", "앞깃")), ("타일치마", ("치마판", "조각치마")), ("자락", ("옆자락", "가운데자락", "덧자락", "띠자락")), ("벨트", ("벨트", "버클")), ("가죽바지", ("다리바지",)), ("정강이보호대", ("허벅지", "무릎", "정강이", "발목판")), ("부츠", ("발등", "발끝", "발겹", "뒤꿈치", "밑창")), ("장식판과체인", ("장식판", "체인")), ("후드와망토", ("후드망토",)), ("지팡이", ("지팡이",))]
import scene, bonefit as BF; R_ = BF.bones(scene.bones(sc.collection)); BF.SF.make(); mats.ready(); rivets(); lap_("리벳"); assemble(BF.skin, R_, BF.bind); lap_("합침과 연결"); ob = [o for o in bpy.data.objects if o.type == "MESH"]; print("INS 점", sum(len(o.data.vertices) for o in ob), {o.name: len(o.data.vertices)//1000 for o in ob})
C1 = bpy.data.collections.new("캐릭터"); sc.collection.children.link(C1); [(sc.collection.objects.unlink(o), C1.objects.link(o)) for o in ob]; sc.collection.objects.unlink(R_); C1.objects.link(R_); shot.gpu(sc, 64); C2 = bpy.data.collections.new("무대"); sc.collection.children.link(C2); import hall; hall.stage(sc, C2, [C1]); lap_("무대")
for n, a, z, w, x in (("앞", 0, .97, 1.60, 0), ("비스듬히", -30, .97, 1.60, 0), ("옆", 90, .97, 1.60, 0), ("뒤", 180, .97, 1.60, 0), ("상체", -14, 1.56, .82, 0), ("얼굴", -8, 1.80, .40, 0), ("부츠", 24, .30, .80, 0)): c = shot.cam(sc, "카메라_"+n, a, z, w, x, lens=62); sc.collection.objects.unlink(c); C2.objects.link(c)
sc.camera = bpy.data.objects["카메라_앞"]; sc.render.resolution_x, sc.render.resolution_y = 1600, 2400; R_.hide_render = True
for s_ in bpy.data.screens:
    for a in s_.areas:
        if a.type == "VIEW_3D": sp = a.spaces[0]; sp.shading.type = "MATERIAL"; sp.shading.use_scene_lights = True; sp.shading.use_scene_world = True; sp.region_3d.view_perspective = "CAMERA"; sp.clip_end = 100; ov = sp.overlay; [setattr(ov, k, False) for k in ("show_floor", "show_axis_x", "show_axis_y", "show_cursor", "show_extras", "show_relationship_lines")]
bpy.ops.object.select_all(action="DESELECT"); [bpy.data.collections.remove(c) for c in list(bpy.data.collections) if c.name == "Collection" and not c.objects]; bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=OUTB, compress=True); lap_("저장"); print("INS MB", round(os.path.getsize(OUTB)/1e6, 1))
