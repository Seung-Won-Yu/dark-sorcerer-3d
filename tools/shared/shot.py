"""시험 촬영: -- 접두사 샘플 "이름,방향(도),높이,시야폭[,x중심]" ..."""
import bpy, sys, math
def cam(sc, name, ang, z, width, x=0., px=(1000,1250), lens=85):
    a = math.radians(ang); c = bpy.data.cameras.new(name); c.lens = lens; c.sensor_width = 36; c.sensor_fit = "HORIZONTAL"; d = width*lens/36; o = bpy.data.objects.new(name, c); sc.collection.objects.link(o); cx = x*math.cos(a); o.location = (x*math.cos(a)+d*math.sin(a), x*math.sin(a)-d*math.cos(a), z); o.rotation_euler = (math.pi/2, 0, a); c.clip_end = 50; return o
def gpu(sc, n):
    p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices(); [setattr(d, "use", d.type == "METAL") for d in p.devices]; sc.render.engine = "CYCLES"; sc.cycles.device = "GPU"; sc.cycles.samples = n; sc.cycles.use_denoising = True; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
