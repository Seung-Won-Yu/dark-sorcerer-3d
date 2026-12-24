"""성 안에서 본 주변 풍경을 360도로 떠서 갑옷 반사에 쓴다. blender -b 걷기_뛰기.blend -P step2_env.py -- 출력.hdr 프레임"""
import bpy, sys, math
A = sys.argv[sys.argv.index("--")+1:]; sc = bpy.context.scene; sc.frame_set(int(A[1])); at = sc.camera.matrix_world.translation.copy(); print("INS 촬영 카메라", [round(x, 2) for x in at], sc.view_settings.view_transform, sc.view_settings.look, round(sc.view_settings.exposure, 2))
for n in ("캐릭터", "화면용"): bpy.data.collections[n].hide_render = True
for m in list(sc.timeline_markers): m.camera = None
cd = bpy.data.cameras.new("둘레"); cd.type = "PANO"; cd.panorama_type = "EQUIRECTANGULAR"; c = bpy.data.objects.new("둘레", cd); sc.collection.objects.link(c); c.location = (0, -.1, 1.35); c.rotation_euler = (math.pi/2, 0, -math.pi/2); sc.camera = c
sc.render.engine = "CYCLES"; pf = bpy.context.preferences.addons["cycles"].preferences; pf.compute_device_type = "METAL"; pf.get_devices(); [setattr(d, "use", True) for d in pf.devices]; sc.cycles.device = "GPU"; sc.cycles.samples = 256; sc.cycles.use_denoising = True; sc.render.use_motion_blur = False; sc.render.use_compositing = False; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1024, 512, 100; sc.render.image_settings.file_format = "HDR"; sc.render.filepath = A[0]; bpy.ops.render.render(write_still=True); print("INS 둘레 저장")
