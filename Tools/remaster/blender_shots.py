"""Run inside Blender: shoot(name, original texture) renders old and new side by side into preview/."""
import bpy, numpy as np, os
from mathutils import Vector
B = os.path.expanduser("~/nuke-fx-dev/remaster/").replace("\\", "/")
G = "C:/Program Files (x86)/Steam/steamapps/common/Kerbal Space Program/GameData/NKDR/parts/"


def shoot(name, out, oldtex, views, gap=1.3, clear=.35):
    sc = bpy.data.scenes["nkdr-remaster"]
    bpy.context.window.scene = sc
    for o in [o for o in sc.objects if o.type == "MESH" and o.name != "nr-ground"]:
        bpy.data.objects.remove(o)
    with np.load(B + f"preview/{name}.npz") as z:
        d = {k: z[k] for k in z.files}
    sw = lambda a: np.c_[a[:, 0], a[:, 2], a[:, 1]]  # KSP is left-handed: swap y/z, flip winding
    R = float(np.hypot(d["ov"][:, 0], d["ov"][:, 1]).max())
    L = float(np.ptp(d["ov"][:, 2]))

    def image(path, data=False):
        im = bpy.data.images.load(path, check_existing=True)
        im.reload()
        im.alpha_mode = "CHANNEL_PACKED"
        if data:
            im.colorspace_settings.name = "Non-Color"
        return im

    def mk(nm, v, n, uv, f, x, tex, nrm):
        f = f[:, ::-1]
        me = bpy.data.meshes.new(nm)
        me.from_pydata(sw(v).tolist(), [], f.tolist())
        me.uv_layers.new().data.foreach_set("uv", uv[f.ravel()].ravel().astype("f4"))
        me.normals_split_custom_set(sw(n)[f.ravel()].tolist())
        ob = bpy.data.objects.new(nm, me)
        sc.collection.objects.link(ob)
        ob.location = (x, 0, R * (1 + clear))
        m = bpy.data.materials.new(nm)
        m.use_nodes = True
        nt = m.node_tree
        p = next(q for q in nt.nodes if q.type == "BSDF_PRINCIPLED")
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = image(tex)
        nt.links.new(t.outputs[0], p.inputs["Base Color"])
        if nrm:
            q = nt.nodes.new("ShaderNodeTexImage")
            q.image = image(nrm, True)
            k = nt.nodes.new("ShaderNodeNormalMap")
            nt.links.new(q.outputs[0], k.inputs["Color"])
            nt.links.new(k.outputs[0], p.inputs["Normal"])
            r = nt.nodes.new("ShaderNodeMath")
            r.operation = "SUBTRACT"
            r.inputs[0].default_value = .82
            nt.links.new(t.outputs["Alpha"], r.inputs[1])
            nt.links.new(r.outputs[0], p.inputs["Roughness"])
        else:
            p.inputs["Roughness"].default_value = .7
        me.materials.append(m)

    mk("nr-new", d["v"], d["n"], d["uv"], d["f"], 0, B + f"{out}/{name}.png", B + f"{out}/{name}-NRM.png")
    mk("nr-old", d["ov"], d["on"], d["ouv"], d["of"], -2 * R * gap, oldtex if ":" in oldtex else G + oldtex, None)
    c = bpy.data.objects["nr-cam"]
    c.data.lens = 40
    c.data.clip_start = .01
    r = sc.render
    r.resolution_x, r.resolution_y = 1400, 790
    for i, (p, t) in enumerate(views):  # in units of bomb length, height from the bomb's axis
        h = R * (1 + clear)
        p = Vector((p[0] * L, p[1] * L, p[2] * L + h))
        t = Vector((t[0] * L, t[1] * L, t[2] * L + h))
        c.location = p
        c.rotation_euler = (t - p).to_track_quat("-Z", "Y").to_euler()
        r.filepath = B + f"preview/{name}-{i}.png"
        bpy.ops.render.render(write_still=True)


VIEWS = [((1.0, 1.05, .28), (-.17, -.02, -.02)), ((.50, .22, .09), (0, .05, .0)), ((.55, -1.10, .22), (-.16, -.16, -.02))]
