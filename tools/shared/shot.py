"""시험 촬영: -- 접두사 샘플 "이름,방향(도),높이,시야폭[,x중심]" ..."""
import bpy, sys, math
def studio(sc, ground):
    w = bpy.data.worlds.new("배경"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.55,.56,.58,1); w.node_tree.nodes["Background"].inputs[1].default_value = .10
    def area(n, loc, tgt, sz, e, col=(1,1,1), sy=None):
        l = bpy.data.lights.new(n, "AREA"); l.energy = e; l.color = col; l.shape = "RECTANGLE"; l.size = sz; l.size_y = sy or sz; o = bpy.data.objects.new(n, l); sc.collection.objects.link(o); from mathutils import Vector as V; o.location = loc; o.rotation_euler = (V(tgt)-V(loc)).to_track_quat("-Z", "Y").to_euler(); return o
    area("주광", (-2.2,-2.5,3.2), (0,0,1.15), 1.1, 235, (1,.965,.92), 1.8); area("보조광", (2.9,-2.3,1.5), (0,0,.9), 1.8, 44, (.80,.89,1), 2.8); area("윤곽광L", (2.3,2.3,2.5), (0,0,1.2), .6, 150, (.84,.92,1), 2.4); area("윤곽광R", (-2.5,2.1,2.1), (0,0,1.1), .6, 105, (.92,.96,1), 2.4); area("윗광", (0,.3,3.9), (0,0,1), 1.4, 40); area("배경광", (0,3.2,.25), (0,6.5,1.9), 2.2, 55, (.62,.76,1), .5)
def cam(sc, name, ang, z, width, x=0., px=(1000,1250), lens=85):
    a = math.radians(ang); c = bpy.data.cameras.new(name); c.lens = lens; c.sensor_width = 36; c.sensor_fit = "HORIZONTAL"; d = width*lens/36; o = bpy.data.objects.new(name, c); sc.collection.objects.link(o); cx = x*math.cos(a); o.location = (x*math.cos(a)+d*math.sin(a), x*math.sin(a)-d*math.cos(a), z); o.rotation_euler = (math.pi/2, 0, a); c.clip_end = 50; return o
def gpu(sc, n):
    p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices(); [setattr(d, "use", d.type == "METAL") for d in p.devices]; sc.render.engine = "CYCLES"; sc.cycles.device = "GPU"; sc.cycles.samples = n; sc.cycles.use_denoising = True; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
