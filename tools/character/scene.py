"""가져온 뼈대. 무대는 hall.py"""
from parts import *
def bones(col):
    """가져온 뼈대: 이름·부모·연결은 그대로 두고 몸과 같은 비율 변형만 적용한다"""
    with bpy.data.libraries.load(os.path.join(T_DIR, "원본", "character_rigged.blend")) as (a, b): b.objects = [n for n in a.objects if n in ("Armature", "Rig", "rig", "armature") or "rmature" in n or "Rig" in n]
    r = next(o for o in b.objects if o and o.type == "ARMATURE"); [bpy.data.objects.remove(o) for o in b.objects if o and o is not r]; col.objects.link(r); mw = r.matrix_world.copy(); im = mw.inverted(); nm, h, t = fit.bones(); bpy.context.view_layer.objects.active = r; bpy.ops.object.mode_set(mode="EDIT")
    for n, a, c in zip(nm, h, t): e = r.data.edit_bones[n]; ro = e.roll; e.head = im @ V(a); e.tail = im @ V(c); e.roll = ro
    bpy.ops.object.mode_set(mode="OBJECT"); print("INS 뼈대", r.name, len(r.data.bones)); return r
