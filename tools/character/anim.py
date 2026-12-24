"""계산한 걸음을 뼈대 동작으로 옮긴다."""
import bpy, math, numpy as np; from mathutils import Matrix as M, Vector as V
import gait as G, bonefit as BF, staff as SF
def body(): return G.Body(BF.JOINT, np.asarray(BF.SOLE, float), SF.C0, SF.U, SF.W_, -SF.BOT)
def mats(r, D):
    """뼈 변환(월드) → 각 뼈의 matrix_basis"""
    mw = r.matrix_world; im = mw.inverted(); P = {}; out = {}
    for b in r.data.bones:
        R, t = D[b.name]; X = M(np.vstack([np.c_[R, t], [0, 0, 0, 1]]).tolist()); P[b.name] = im@X@mw@b.matrix_local
    for b in r.data.bones: out[b.name] = ((P[b.parent.name]@b.parent.matrix_local.inverted()@b.matrix_local) if b.parent else b.matrix_local).inverted()@P[b.name]
    return out
def channel(a, idb): sl = a.slots[0] if a.slots else a.slots.new("OBJECT", idb.name); ly = a.layers[0] if a.layers else a.layers.new("동작"); st = ly.strips[0] if ly.strips else ly.strips.new(type="KEYFRAME"); return st.channelbag(sl, ensure=True), sl
def curve(cb, path, i, y, loop, group=""):
    fc = cb.fcurves.new(path, index=i, group_name=group); n = len(y); c = np.ptp(y) < 1e-6; m = 1 if c else n; fc.keyframe_points.add(m); fc.keyframe_points.foreach_set("co", np.stack([np.arange(1, m+1), y[:m]], 1).ravel().astype(np.float32)); fc.keyframe_points.foreach_set("interpolation", np.full(m, 1, np.int32)); fc.update()
    if loop and not c: fc.modifiers.new("CYCLES")
def write(r, name, D, loop, props={}, move=None):
    """프레임마다의 뼈 변환을 동작 하나로. 반복 동작은 첫 프레임을 끝에 한 번 더 둔다"""
    a = bpy.data.actions.new(name); a.use_fake_user = True; cb, sl = channel(a, r); B = [mats(r, d) for d in D]; B = B+B[:1] if loop else B
    for b in r.pose.bones:
        b.rotation_mode = "QUATERNION"; q = np.array([m[b.name].to_quaternion() for m in B]); l = np.array([m[b.name].translation for m in B])
        for i in range(1, len(q)): q[i] *= 1 if q[i]@q[i-1] >= 0 else -1
        for i in range(4): curve(cb, f'pose.bones["{b.name}"].rotation_quaternion', i, q[:, i], loop, b.name)
        if b.name == "Hips":
            for i in range(3): curve(cb, f'pose.bones["{b.name}"].location', i, l[:, i], loop, b.name)
    for k, y in props.items(): y = np.asarray(y, float); curve(cb, f'["{k}"]', 0, np.r_[y, y[:1]] if loop else y, loop, "망토")
    if move is not None:
        curve(cb, '["바닥이동"]', 0, np.r_[move[0], move[1]] if loop else move[0], loop, "바닥"); [setattr(m, "mode_after", "REPEAT_OFFSET") or setattr(m, "mode_before", "REPEAT_OFFSET") for m in cb.fcurves[-1].modifiers]
    a.use_frame_range = True; a.frame_start, a.frame_end = 1, len(D); a.use_cyclic = loop; return a, sl
def use(r, a, sl): d = r.animation_data or r.animation_data_create(); d.action = a; d.action_slot = sl
