"""Minimal reader/writer for KSP .mu files that only hold particle emitters."""
import struct

MAGIC, VERSION = 76543, 5
SHAPES = ["Ellipsoid", "Ellipse", "Sphere", "Ring", "Cuboid", "Plane", "Line", "Point"]

# (name, struct code) in the order KSP's PartReader.ReadParticles reads them
FIELDS = [
    ("emit", "?"), ("shape", "i"), ("shape3D", "3f"), ("shape2D", "2f"), ("shape1D", "f"),
    ("color", "4f"), ("useWorldSpace", "?"), ("minSize", "f"), ("maxSize", "f"),
    ("minEnergy", "f"), ("maxEnergy", "f"), ("minEmission", "i"), ("maxEmission", "i"),
    ("worldVelocity", "3f"), ("localVelocity", "3f"), ("rndVelocity", "3f"),
    ("emitterVelocityScale", "f"), ("angularVelocity", "f"), ("rndAngularVelocity", "f"),
    ("rndRotation", "?"), ("doesAnimateColor", "?"), ("colorAnimation", "20f"),
    ("worldRotationAxis", "3f"), ("localRotationAxis", "3f"), ("sizeGrow", "f"),
    ("rndForce", "3f"), ("force", "3f"), ("damping", "f"), ("castShadows", "?"),
    ("recieveShadows", "?"), ("lengthScale", "f"), ("velocityScale", "f"),
    ("maxParticleSize", "f"), ("renderMode", "i"), ("uvX", "i"), ("uvY", "i"),
    ("uvCycles", "i"), ("material", "i"),
]
DEFAULTS = dict(
    emit=False, shape=2, shape3D=(1, 1, 1), shape2D=(1, 1), shape1D=1.0, color=(1, 1, 1, 1),
    useWorldSpace=True, minSize=1.0, maxSize=1.0, minEnergy=1.0, maxEnergy=1.0, minEmission=0,
    maxEmission=0, worldVelocity=(0, 0, 0), localVelocity=(0, 0, 0), rndVelocity=(0, 0, 0),
    emitterVelocityScale=0.05, angularVelocity=0.0, rndAngularVelocity=0.0, rndRotation=True,
    doesAnimateColor=True, colorAnimation=(1,) * 20, worldRotationAxis=(0, 0, 0),
    localRotationAxis=(0, 0, 0), sizeGrow=0.0, rndForce=(0, 0, 0), force=(0, 0, 0), damping=1.0,
    castShadows=False, recieveShadows=False, lengthScale=1.0, velocityScale=0.0,
    maxParticleSize=100.0, renderMode=0, uvX=1, uvY=1, uvCycles=1, material=0)


class _Reader:
    def __init__(self, data):
        self.d, self.p = data, 0

    def get(self, code):
        v = struct.unpack_from("<" + code, self.d, self.p)
        self.p += struct.calcsize("<" + code)
        return v if len(v) > 1 else v[0]

    def string(self):
        n = shift = 0
        while True:
            b = self.get("B")
            n |= (b & 127) << shift
            shift += 7
            if b < 128:
                break
        s = self.d[self.p:self.p + n].decode("utf-8")
        self.p += n
        return s


def _string(s):
    b = s.encode("utf-8")
    n, out = len(b), b""
    while n >= 128:
        out += bytes([n & 127 | 128])
        n >>= 7
    return out + bytes([n]) + b


def read(path):
    r = _Reader(open(path, "rb").read())
    assert r.get("i") == MAGIC and r.get("i") == VERSION, "unsupported .mu"
    model = {"name": r.string(), "materials": [], "textures": []}

    def node():
        n = {"name": r.string(), "pos": r.get("3f"), "rot": r.get("4f"), "scale": r.get("3f"),
             "tag": None, "emitter": None, "children": []}
        while r.p < len(r.d):
            kind = r.get("i")
            if kind == 0:
                n["children"].append(node())
            elif kind == 1:
                return n
            elif kind == 24:
                n["tag"] = (r.string(), r.get("i"))
            elif kind == 31:
                n["emitter"] = {k: r.get(c) for k, c in FIELDS}
            elif kind == 10:
                for _ in range(r.get("i")):
                    m = {"name": r.string(), "shader": r.string(), "props": []}
                    for _ in range(r.get("i")):
                        name, t = r.string(), r.get("i")
                        if t == 4:
                            val = (r.get("i"), r.get("2f"), r.get("2f"))
                        else:
                            val = r.get("4f") if t in (0, 1) else r.get("f")
                        m["props"].append((name, t, val))
                    model["materials"].append(m)
            elif kind == 12:
                for _ in range(r.get("i")):
                    model["textures"].append((r.string(), r.get("i")))
            else:
                raise ValueError(f"unknown entry {kind} at {r.p}")
        return n

    model["root"] = node()
    return model


def write(model, path):
    out = bytearray(struct.pack("<ii", MAGIC, VERSION) + _string(model["name"]))

    def put(code, v):
        out.extend(struct.pack("<" + code, *(v if isinstance(v, (tuple, list)) else (v,))))

    def node(n):
        out.extend(_string(n["name"]))
        put("3f", n["pos"]); put("4f", n["rot"]); put("3f", n["scale"])
        tag = n.get("tag") or ("Untagged", 0)
        put("i", 24); out.extend(_string(tag[0])); put("i", tag[1])
        if n.get("emitter"):
            put("i", 31)
            for k, c in FIELDS:
                put(c, n["emitter"][k])
        for c in n["children"]:
            put("i", 0); node(c); put("i", 1)

    node(model["root"])
    put("i", 10); put("i", len(model["materials"]))
    for m in model["materials"]:
        out.extend(_string(m["name"]) + _string(m["shader"]))
        put("i", len(m["props"]))
        for name, t, val in m["props"]:
            out.extend(_string(name)); put("i", t)
            if t == 4:
                put("i", val[0]); put("2f", val[1]); put("2f", val[2])
            else:
                put("4f" if t in (0, 1) else "f", val)
    put("i", 12); put("i", len(model["textures"]))
    for name, t in model["textures"]:
        out.extend(_string(name)); put("i", t)
    with open(path, "wb") as f:
        f.write(out)


if __name__ == "__main__":
    import sys, os, tempfile
    for p in sys.argv[1:]:
        m = read(p)
        t = os.path.join(tempfile.gettempdir(), "mu-roundtrip.mu")
        write(m, t)
        same = open(t, "rb").read() == open(p, "rb").read()
        print(os.path.basename(p), "roundtrip identical:", same)

        def show(n):
            e = n["emitter"]
            if e:
                print("  ", n["name"], "rot", [round(x, 2) for x in n["rot"]], SHAPES[e["shape"]],
                      {k: (tuple(round(x, 3) for x in v) if isinstance(v, tuple) else v)
                       for k, v in e.items() if k != "colorAnimation" and v != DEFAULTS.get(k)})
            for c in n["children"]:
                show(c)
        show(m["root"])
