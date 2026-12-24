"""공통: 인체 모델 불러오기, 자세 변형, 노드 도우미"""
import bpy, bmesh, math, os, sys, random
import numpy as np
from mathutils import Vector as V, Matrix as M, Euler
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); rad = math.radians
SRC = os.path.join(HERE, "../assets/human-base-meshes/x/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend")
EYE = {"L": V((.0333, -.1221, 1.5741)), "R": V((-.0333, -.1221, 1.5741))}; ER = .0120
HEAD_ROT = Euler((rad(5), rad(-3), rad(-13))).to_matrix(); PIV = V((0, .012, 1.470))       # 고개: 살짝 숙이고 돌림
def ss(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def head_w(p): return ss(1.375, 1.512, p[:, 2]-.55*p[:, 1])
def deform(p, arms=True):
    p = np.asarray(p, float).copy()
    if arms:                                                                              # A자 팔을 내린다
        for s in (1, -1):
            c = np.array([s*.165, .010, 1.385]); w = ss(.120, .215, s*p[:, 0])*ss(1.50, 1.42, p[:, 2]); a = s*rad(24)*w; q = p-c
            x = q[:, 0]*np.cos(a)+q[:, 2]*np.sin(a); z = -q[:, 0]*np.sin(a)+q[:, 2]*np.cos(a); p[:, 0] = c[0]+x; p[:, 2] = c[2]+z
    w = head_w(np.asarray(p))[:, None]; r = np.array(HEAD_ROT); c = np.array(PIV); return p*(1-w)+((p-c) @ r.T+c)*w
def head_mat(): return M.Translation(PIV) @ HEAD_ROT.to_4x4() @ M.Translation(-PIV)
def co(me): a = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get("co", a); return a.reshape(-1, 3)
def setco(me, a): me.vertices.foreach_set("co", np.asarray(a, np.float32).ravel()); me.update()
def body(level):
    with bpy.data.libraries.load(SRC) as (a, b): b.objects = ["GEO-body_male_realistic"]
    o = b.objects[0]; bpy.context.scene.collection.objects.link(o); m = next(m for m in o.modifiers if m.type == "MULTIRES"); m.levels = m.render_levels = level
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o)
    me.materials.clear(); return me
def link(name, me, mat=None):
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if mat: me.materials.clear(); me.materials.append(bpy.data.materials[mat])
    return o
def fattr(me, name, a): x = me.attributes.new(name, "FLOAT", "POINT"); x.data.foreach_set("value", np.asarray(a, np.float32).ravel())
def vattr(me, name, a): x = me.attributes.new(name, "FLOAT_VECTOR", "POINT"); x.data.foreach_set("vector", np.asarray(a, np.float32).ravel())
def bvh(me): return BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices for p in me.polygons])
def empty():
    for d in (bpy.data.objects, bpy.data.meshes, bpy.data.lights, bpy.data.cameras):
        for x in list(d): d.remove(x)
# ---- 노드 ----
TT_ = {}
class T:
    def __init__(s, name):
        TT_[name] = s; s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.n("OutputMaterial"); s.b = s.n("BsdfPrincipled"); s.l(s.b.outputs[0], s.out.inputs[0])
    def n(s, k, **kw):
        x = s.t.nodes.new("ShaderNode"+k)
        for a, v in kw.items(): setattr(x, a, v)
        return x
    def l(s, a, b): s.t.links.new(a, b)
    def put(s, i, v):
        if hasattr(v, "links"): s.l(v, i)
        elif isinstance(v, tuple) and len(v) == 3 and len(getattr(i, "default_value", ())) == 4: i.default_value = (*v, 1)
        else: i.default_value = v
    def set(s, **kw):
        for k, v in kw.items(): s.put(s.b.inputs[k.replace("_", " ")], v)
    def math(s, op, a, b=0., c=None, clamp=False):
        x = s.n("Math", operation=op, use_clamp=clamp); s.put(x.inputs[0], a); s.put(x.inputs[1], b)
        if c is not None: s.put(x.inputs[2], c)
        return x.outputs[0]
    def mr(s, v, a, b, c=0., d=1.):
        x = s.n("MapRange", interpolation_type="SMOOTHSTEP"); s.put(x.inputs[0], v)
        for i, q in enumerate((a, b, c, d)): s.put(x.inputs[i+1], q)
        return x.outputs[0]
    def mix(s, f, a, b, mode="MIX"): x = s.n("Mix", data_type="RGBA", blend_type=mode); s.put(x.inputs[0], f); s.put(x.inputs[6], a); s.put(x.inputs[7], b); return x.outputs[2]
    def mixf(s, f, a, b): x = s.n("Mix", data_type="FLOAT"); s.put(x.inputs[0], f); s.put(x.inputs[2], a); s.put(x.inputs[3], b); return x.outputs[0]
    def noise(s, co, sc, d=5., r=.55, dist=0.): x = s.n("TexNoise"); s.l(co, x.inputs["Vector"]); x.inputs["Scale"].default_value = sc; x.inputs["Detail"].default_value = d; x.inputs["Roughness"].default_value = r; x.inputs["Distortion"].default_value = dist; return x.outputs[0]
    def voro(s, co, sc, feature="F1", out="Distance"): x = s.n("TexVoronoi", feature=feature); s.l(co, x.inputs["Vector"]); x.inputs["Scale"].default_value = sc; return x.outputs[out]
    def attr(s, name, out="Fac"): return s.n("Attribute", attribute_name=name).outputs[out]
    def xyz(s, v): x = s.n("SeparateXYZ"); s.l(v, x.inputs[0]); return x.outputs
    def bump(s, h, dist, strength=1., normal=None):
        x = s.n("Bump"); s.put(x.inputs["Height"], h); x.inputs["Distance"].default_value = dist; x.inputs["Strength"].default_value = strength
        if normal: s.l(normal, x.inputs["Normal"])
        return x.outputs[0]
