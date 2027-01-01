"""Approximate preview of BDArmory's NukeFX playing a set of .mu effects (yield 1200 kt, ground burst).
usage: preview.py sheet|video out-file [distance-m]"""
import os, sys, subprocess
import numpy as np, cv2
from numba import njit, prange
import mu

HERE = os.path.dirname(os.path.abspath(__file__))
STOCK = r"C:\Program Files (x86)\Steam\steamapps\common\Kerbal Space Program\GameData\BDArmory\Models\explosion\nuke"
P = (400 * 6 * 1200) ** 0.5 / 219
# slot: (power, emit seconds, forced lifetime or None) from NukeFX.FixedUpdate
SLOTS = {"flash": (P, .3, None), "shock": (P * 1.225, .3, None), "blast": (P, 1.5, 90.), "plume": (3., 90., 90.),
         "debris": (P, 1.5, 90.)}
SETS = {
    "before": (STOCK, dict(flash="nukeFlash", shock="nukeShock", blast="nukeBlast", plume="nukePlume", debris="nukeScatter")),
    "after": (os.path.join(HERE, "out"), dict(flash="b83-flash", shock="b83-shock", blast="b83-blast", plume="b83-empty", debris="b83-ground")),
}
W, H, FOV = 640, 400, 50.0


def quat(q, v):
    u, w = np.array(q[:3]), q[3]
    v = np.atleast_2d(np.asarray(v, float))
    return v + 2 * np.cross(u, np.cross(u, v) + w * v)


def load(which, rng):
    folder, files = SETS[which]
    systems, tex = [], {}
    for slot, name in files.items():
        power, emit, forced = SLOTS[slot]
        m = mu.read(os.path.join(folder, name + ".mu"))

        def walk(n, pos, rots):
            p = pos + n_pos(n, rots, power)
            r = [n["rot"]] + rots
            if n["emitter"]:
                spawn(n["emitter"], p, r)
            for c in n["children"]:
                walk(c, p, r)

        def n_pos(n, rots, s):
            v = np.array(n["pos"], float) * s
            for q in rots:
                v = quat(q, v)[0]
            return v

        def turn(v, rots):
            for q in rots:
                v = quat(q, v)
            return v

        def spawn(e, origin, rots):
            rate = rng.uniform(e["minEmission"], max(e["maxEmission"], e["minEmission"] + 1e-6))
            n = int(rate * emit) or (1 if e["maxEmission"] else 0)
            n = min(n, 1000 if forced is None or emit < 2 else 2000)
            if not n:
                return
            lo, hi = (forced * .66, forced) if forced else (e["minEnergy"], e["maxEnergy"])
            shape = mu.SHAPES[e["shape"]]
            if shape in ("Ellipsoid", "Sphere"):
                d = rng.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]
                d *= rng.random((n, 1)) ** (1 / 3)
                loc = d * (e["shape3D"] if shape == "Ellipsoid" else e["shape1D"])
            elif shape == "Ring":
                a = rng.random(n) * 2 * np.pi
                loc = np.c_[np.sin(a) * e["shape2D"][0], 0 * a, np.cos(a) * e["shape2D"][1]]
            else:
                loc = np.zeros((n, 3))
            vel = np.array(e["localVelocity"]) + rng.uniform(-1, 1, (n, 3)) * e["rndVelocity"]
            frc = np.array(e["force"]) + rng.uniform(-.5, .5, (n, 3)) * e["rndForce"]
            mat = m["materials"][e["material"]]
            props = {k: v for k, _, v in mat["props"]}
            tname = m["textures"][props["_MainTex"][0]][0]
            key = os.path.join(folder, tname)
            if key not in tex:
                tex[key] = mips(key)
            systems.append(dict(
                born=np.sort(rng.random(n)) * emit, pos=origin + turn(loc * power, rots), vel=turn(vel, rots), frc=turn(frc, rots),
                size=rng.uniform(e["minSize"], e["maxSize"], n) * power, life=rng.uniform(lo, hi, n),
                grow=(1 + e["sizeGrow"]) ** ((lo + hi) / 2), rot=rng.random(n) * 2 * np.pi * e["rndRotation"],
                col=np.array(e["colorAnimation"]).reshape(5, 4), tint=np.array(props["_TintColor"]),
                add="Additive" in mat["shader"], soft="Soft" in mat["shader"], tex=key, uv=(e["uvX"], e["uvY"])))

        walk(m["root"], np.zeros(3), [])
    return systems, tex


def mips(path):
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
    a = im[..., 3] if im.shape[2] == 4 else np.ones(im.shape[:2], np.float32)
    im = np.dstack([im[..., 2], im[..., 1], im[..., 0], a]).astype(np.float32)
    out = [im]
    while min(out[-1].shape[:2]) > 64:
        out.append(cv2.resize(out[-1], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
    return out


@njit(parallel=True, fastmath=True, cache=True)
def splat(img, horizon, sx, sy, sr, co, si, col, add, soft, mipi, ox, oy, tw, th, atlas, off, aw, ah):
    hgt, wid, _ = img.shape
    for y in prange(hgt):
        for i in range(len(sx)):
            if abs(y - sy[i]) > sr[i] * 1.415 or y > horizon[i]:
                continue
            x0, x1 = max(0, int(sx[i] - sr[i] * 1.415)), min(wid - 1, int(sx[i] + sr[i] * 1.415))
            m = mipi[i]
            dy = (y - sy[i]) / sr[i]
            fade = min(1.0, (horizon[i] - y) / (0.15 * sr[i] + 1.0))
            for x in range(x0, x1 + 1):
                dx = (x - sx[i]) / sr[i]
                u, v = co[i] * dx + si[i] * dy, -si[i] * dx + co[i] * dy
                if abs(u) >= 1 or abs(v) >= 1:
                    continue
                fu = ox[i] + (u * .5 + .5) * tw[i] - .5
                fv = oy[i] + (v * .5 + .5) * th[i] - .5
                iu, iv = int(np.floor(fu)), int(np.floor(fv))
                fu -= iu; fv -= iv
                iu0, iv0 = max(ox[i], iu), max(oy[i], iv)
                iu1, iv1 = min(ox[i] + tw[i] - 1, iu + 1), min(oy[i] + th[i] - 1, iv + 1)
                b, w = off[m], aw[m]
                w00, w10, w01, w11 = (1 - fu) * (1 - fv), fu * (1 - fv), (1 - fu) * fv, fu * fv
                p00, p10, p01, p11 = b + iv0 * w + iu0, b + iv0 * w + iu1, b + iv1 * w + iu0, b + iv1 * w + iu1
                ta = w00 * atlas[p00, 3] + w10 * atlas[p10, 3] + w01 * atlas[p01, 3] + w11 * atlas[p11, 3]
                a = min(1.0, 2 * col[i, 3] * ta) * fade
                if a <= 0.002:
                    continue
                for c in range(3):
                    t = w00 * atlas[p00, c] + w10 * atlas[p10, c] + w01 * atlas[p01, c] + w11 * atlas[p11, c]
                    s = 2 * col[i, c] * t
                    if soft[i]:
                        s *= a
                        img[y, x, c] += s * max(0.0, 1 - img[y, x, c])
                    elif add[i]:
                        img[y, x, c] += s * a
                    else:
                        img[y, x, c] += (s - img[y, x, c]) * a


class Scene:
    def __init__(self, which, dist=9000., seed=1):
        self.sys, tex = load(which, np.random.default_rng(seed))
        flat, self.off, self.aw, self.ah, self.mip = [], [], [], [], {}
        n = 0
        for k, ms in tex.items():
            self.mip[k] = (len(self.off), len(ms))
            for im in ms:
                self.off.append(n); self.aw.append(im.shape[1]); self.ah.append(im.shape[0])
                flat.append(im.reshape(-1, 4)); n += len(flat[-1])
        self.atlas = np.concatenate(flat)
        self.off, self.aw, self.ah = (np.array(a, np.int64) for a in (self.off, self.aw, self.ah))
        self.dist, self.cam = dist, np.array([0., -dist, 350.])
        t = np.array([0., 0., .215 * dist]) - self.cam
        self.f = t / np.linalg.norm(t)
        self.r = np.array([1., 0, 0]); self.u = np.cross(self.r, self.f)
        self.k = H / 2 / np.tan(np.radians(FOV / 2))

    def project(self, p):
        d = p - self.cam
        z = d @ self.f
        return W / 2 + self.k * (d @ self.r) / z, H / 2 - self.k * (d @ self.u) / z, z

    def background(self):
        y = np.arange(H)[:, None]
        dirs = self.f[2] + (H / 2 - y) / self.k * self.u[2]
        img = np.zeros((H, W, 3), np.float32)
        s = np.clip(dirs / .45, 0, 1) ** .6
        sky = np.array([.66, .78, .88]) * (1 - s[..., None]) + np.array([.20, .40, .70]) * s[..., None]
        g = np.clip(-dirs / .06, 0, 1) ** .5
        land = np.array([.56, .66, .70]) * (1 - g[..., None]) + np.array([.27, .37, .20]) * g[..., None]
        img[:] = np.where((dirs >= 0)[..., None], sky, land)
        return img

    def frame(self, t):
        keys = ("p", "size", "col", "rot", "mip", "nm", "fr", "ux", "uy", "add", "soft")
        acc = {k: [] for k in keys}
        for s in self.sys:
            age = t - s["born"]
            on = (age >= 0) & (age < s["life"])
            if not on.any():
                continue
            a = age[on]; q = a / s["life"][on]; n = len(a)
            x = q * 4; i = np.minimum(x.astype(int), 3); w = (x - i)[:, None]
            col = (s["col"][i] * (1 - w) + s["col"][i + 1] * w) * s["tint"]
            e = q * q * (3 - 2 * q)
            acc["p"].append(s["pos"][on] + s["vel"][on] * a[:, None] + .5 * s["frc"][on] * (a * a)[:, None])
            acc["size"].append(s["size"][on] * (1 + (s["grow"] - 1) * e)); acc["col"].append(col); acc["rot"].append(s["rot"][on])
            b, nm = self.mip[s["tex"]]
            tiles = s["uv"][0] * s["uv"][1]
            for k, v in (("mip", b), ("nm", nm), ("ux", s["uv"][0]), ("uy", s["uv"][1]), ("add", s["add"]), ("soft", s["soft"])):
                acc[k].append(np.full(n, v))
            acc["fr"].append(np.minimum((q * tiles).astype(int), tiles - 1))
        img = self.background()
        if acc["p"]:
            A = {k: np.concatenate(v) for k, v in acc.items()}
            sx, sy, z = self.project(A["p"])
            sr = self.k * A["size"] / 2 / z
            feet = A["p"].copy(); feet[:, 2] = 0
            hor = self.project(feet)[1] + 1.0                      # sprite is cut by the ground at its own depth
            texw = self.aw[A["mip"]] / A["ux"]
            lvl = np.clip(np.floor(np.log2(np.maximum(texw / (2 * sr + 1e-6), 1))), 0, A["nm"] - 1).astype(int)
            m = A["mip"] + lvl
            tw, th = self.aw[m] // A["ux"], self.ah[m] // A["uy"]
            o = np.argsort(-z - A["add"] * 1e-3)
            args = [sx, sy, sr, np.cos(A["rot"]), np.sin(A["rot"]), A["col"], A["add"].astype(bool), A["soft"].astype(bool), m,
                    (A["fr"] % A["ux"]) * tw, (A["fr"] // A["ux"]) * th, tw, th]
            args = [np.ascontiguousarray(v[o]) for v in args]
            splat(img, hor[o], *args, self.atlas, self.off, self.aw, self.ah)
        glow = cv2.GaussianBlur(np.clip(img - 1, 0, 6), (0, 0), 14)
        img = img + .6 * glow
        img = np.where(img > .8, .8 + .2 * (1 - np.exp(-(img - .8) / .2)), img)
        return (np.clip(img, 0, 1)[..., ::-1] * 255).astype(np.uint8)


def label(im, text):
    cv2.putText(im, text, (10, 24), cv2.FONT_HERSHEY_SIMPLEX, .62, (0, 0, 0), 3, cv2.LINE_AA)
    cv2.putText(im, text, (10, 24), cv2.FONT_HERSHEY_SIMPLEX, .62, (255, 255, 255), 1, cv2.LINE_AA)
    return im


if __name__ == "__main__":
    mode, out = sys.argv[1:3]
    dist = float(sys.argv[3]) if len(sys.argv) > 3 else 9000.
    sc = {k: Scene(k, dist) for k in SETS}
    both = lambda t: np.hstack([label(sc[k].frame(t).copy(), f"{k}  t={t:4.1f}s") for k in SETS])
    if mode == "sheet":
        ts = [.15, 1, 2.5, 6, 14, 28, 45, 65]
        rows = [both(t) for t in ts]
        half = len(rows) // 2
        cv2.imwrite(out, cv2.resize(np.hstack([np.vstack(rows[:half]), np.vstack(rows[half:])]), None, fx=.7, fy=.7, interpolation=cv2.INTER_AREA))
    else:
        ts = np.r_[np.arange(0, 6, 1 / 24), np.arange(6, 88, 8 / 24)]
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{2 * W}x{H}",
                               "-r", "24", "-i", "-", "-c:v", "libx264", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out],
                              stdin=subprocess.PIPE)
        for t in ts:
            ff.stdin.write(both(float(t)).tobytes())
        ff.stdin.close(); ff.wait()
        print("frames", len(ts), "exit", ff.returncode)
