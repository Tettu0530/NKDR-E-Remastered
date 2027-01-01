"""Builds textures and particle models for the B-83 effect into ./out (or argv[1])."""
import os, sys
import numpy as np, cv2
import mu

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")
POWER = (400 * 6 * 1200) ** 0.5 / 219      # NukeFX.scale for 1200 kt
AIR = 1.225                                # sea-level density, multiplies the shock model
LIFE = 90.0                                # lifetime BDArmory forces on blast/debris
MEAN = LIFE * 0.83                         # energy KSP uses for the growth curve


# ---------- textures ----------
def textures():
    tiles = []
    for i in range(1, 17):
        im = cv2.imread(os.path.join(HERE, "puff", f"puff_{i:02d}.png"), cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
        rgb, a = im[..., :3].mean(2), im[..., 3]
        a = cv2.GaussianBlur(a, (0, 0), 1.6)
        solid = (im[..., 3] > 0.3).astype(np.float32)          # bleed colour into the edges
        w = cv2.GaussianBlur(solid, (0, 0), 6) + 1e-4
        lum = np.where(solid > 0, rgb, cv2.GaussianBlur(rgb * solid, (0, 0), 6) / w)
        lum = np.clip(0.34 + 0.72 * (cv2.GaussianBlur(lum.astype(np.float32), (0, 0), 1.2) - 0.30) / 0.60, 0.2, 1)
        tiles.append((lum, np.clip(a * 1.05 - 0.02, 0, 1)))
    grid = lambda k: np.vstack([np.hstack([tiles[r * 4 + c][k] for c in range(4)]) for r in range(4)])
    L, A = grid(0), grid(1)
    save("nfx-smoke.png", np.dstack([L, L, L, A]))
    # fire: hot creases, cooler crust; black background for additive blending
    h = np.clip(1.35 - L, 0, 1) ** 1.1 * A
    save("nfx-fire.png", np.dstack([h * 0.28, h * 0.62, h]))    # BGR
    y, x = np.mgrid[-1:1:512j, -1:1:512j]
    r = np.hypot(x, y)
    glow = np.clip(np.exp(-(r / 0.16) ** 2) + 0.35 * np.exp(-(r / 0.42) ** 2), 0, 1) * np.clip((1 - r) * 4, 0, 1)
    save("nfx-glow.png", np.dstack([glow * 0.93, glow * 0.98, glow]))
    # plasma ball: a hard-edged, almost featureless disc with faint mottling and a slightly cooler limb
    rng = np.random.default_rng(8)
    m = sum(cv2.resize(rng.random((k, k)).astype(np.float32), (512, 512), interpolation=cv2.INTER_CUBIC) * w
            for k, w in ((7, .5), (17, .3), (41, .2)))
    rr = r + .035 * (m - .5)
    ball = np.clip((.90 - rr) / .035, 0, 1) * (.80 + .20 * np.sqrt(np.clip(1 - (rr / .92) ** 2, 0, 1))) * (.86 + .28 * (m - .5))
    halo = .30 * np.exp(-np.clip(rr - .88, 0, 1) / .03) * (rr > .88) * (r < .99)
    b = np.clip(ball + halo, 0, 1)
    save("nfx-plasma.png", np.dstack([b * .95, b * .98, b]))
    # clear shock front: nothing but a thin bright line with a dark one behind it, as refraction looks from afar
    line = lambda c, w: np.exp(-((r - c) / w) ** 2)
    bright, dark = line(.955, .007), .8 * line(.932, .010) + .16 * line(.895, .03)
    al = np.clip(bright + dark + .035 * (r < .95) * (r / .95) ** 4, 0, 1) * (r < .99)
    tone = np.clip(.10 + bright / (bright + dark + 1e-3), 0, 1)
    save("nfx-shock.png", np.dstack([tone, tone, tone, al]))
    # condensation dome: thin in the middle, thicker towards the limb, ragged
    rng = np.random.default_rng(3)
    n = sum(cv2.resize(rng.random((s, s)).astype(np.float32), (512, 512), interpolation=cv2.INTER_CUBIC) / k
            for k, s in ((1, 6), (2, 14), (4, 34)))
    n = (n - n.min()) / (n.max() - n.min())
    dome = (0.18 + 0.82 * np.clip(r / 0.9, 0, 1) ** 3) * np.clip((0.97 - r) / 0.10, 0, 1) * (0.45 + 0.75 * n)
    save("nfx-vapor.png", np.dstack([np.ones_like(dome)] * 3 + [np.clip(dome, 0, 1)]))


def save(name, img):
    os.makedirs(OUT, exist_ok=True)
    cv2.imwrite(os.path.join(OUT, name), (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8))


# ---------- models ----------
ALPHA, ADD = "KSP/Particles/Alpha Blended", "KSP/Particles/Additive"


class Model:
    """Positions and sizes are given in metres; `power` is what BDArmory multiplies them by."""

    def __init__(self, name, power):
        self.power, self.mats, self.tex = power, [], []
        self.m = {"name": name, "root": self._node(name), "materials": self.mats, "textures": self.tex}

    @staticmethod
    def _node(name, pos=(0, 0, 0)):
        return {"name": name, "pos": pos, "rot": (0, 0, 0, 1), "scale": (1, 1, 1), "tag": ("Untagged", 0),
                "emitter": None, "children": []}

    def material(self, name, shader, texture, tint=(.5, .5, .5, .5), soft=0.01):
        if (texture, 0) not in self.tex:
            self.tex.append((texture, 0))
        self.mats.append({"name": name, "shader": shader, "props": [
            ("_TintColor", 0, tint), ("_MainTex", 4, (self.tex.index((texture, 0)), (1, 1), (0, 0))),
            ("_InvFade", 3, soft)]})
        return len(self.mats) - 1

    def add(self, name, mat, pos=(0, 0, 0), size=(1, 1), life=(1, 1), rate=(1, 1), colors=None, grow=1.0,
            box=None, mean=None, **kw):
        p = self.power
        e = dict(mu.DEFAULTS, material=mat, minSize=size[0] / p, maxSize=size[1] / p, minEnergy=life[0],
                 maxEnergy=life[1], minEmission=rate[0], maxEmission=rate[1])
        e["sizeGrow"] = grow ** (1 / (mean or sum(life) / 2)) - 1
        if box:
            e.update(shape=0, shape3D=tuple(b / p for b in box))
        else:
            e["shape"] = 7
        e["colorAnimation"] = tuple(float(x) for c in colors for x in c)
        e.update(kw)
        n = self._node(name, tuple(x / p for x in pos))
        n["emitter"] = e
        self.m["root"]["children"].append(n)

    def write(self):
        mu.write(self.m, os.path.join(OUT, self.m["name"] + ".mu"))


SHEET = dict(uvX=4, uvY=4, uvCycles=1, maxParticleSize=100.0, rndAngularVelocity=0.0)


def sectors(n, phase=0.0):
    for i in range(n):
        a = 2 * np.pi * (i + phase) / n
        yield i, float(np.cos(a)), float(np.sin(a))


def flash():
    m = Model("b83-flash", POWER)
    g = m.material("nfx-glow", ADD, "nfx-glow.png", (1.1, 1.06, 1.0, .5))
    p = m.material("nfx-plasma", ADD, "nfx-plasma.png", (1.0, 1.0, 1.0, .5))
    # blinding veil over the whole view: bright, short dip, bright again, then it lifts
    m.add("Veil", g, size=(42000, 42000), life=(2.5, 2.7), rate=(50, 50), grow=1.1, useWorldSpace=False,
          colors=[(1, 1, 1, 1), (1, .98, .94, .55), (1, .95, .84, .45), (1, .80, .55, .10), (1, .6, .3, 0)],
          maxParticleSize=1000.0)
    m.add("Glow", g, pos=(0, 0, 350), size=(6500, 6500), life=(5.0, 5.5), rate=(30, 30), grow=1.2, useWorldSpace=False,
          localVelocity=(0, 0, 60), colors=[(1, 1, 1, 1), (1, .96, .86, .55), (1, .80, .50, .22), (1, .55, .22, .07), (1, .4, .1, 0)],
          maxParticleSize=1000.0)
    m.add("Plasma", p, pos=(0, 0, 330), size=(1250, 1300), life=(8.0, 9.0), rate=(50, 50), grow=1.6, useWorldSpace=False,
          localVelocity=(0, 0, 66), colors=[(.92, .96, 1, 1), (1, .95, .78, .80), (1, .70, .32, .40), (1, .40, .11, .10), (.9, .2, .04, 0)],
          maxParticleSize=1000.0)
    m.write()


def shock():
    m = Model("b83-shock", POWER * AIR)
    s = m.material("nfx-shock", ALPHA, "nfx-shock.png")
    v = m.material("nfx-vapor", ALPHA, "nfx-vapor.png")
    white = (1, 1, 1)
    m.add("Shock", s, size=(900, 900), life=(13, 13), rate=(4, 4), grow=10, useWorldSpace=False, rndRotation=False,
          colors=[white + (.55,), white + (.50,), white + (.32,), white + (.13,), white + (0,)], maxParticleSize=1000.0)
    m.add("Vapor", v, size=(1500, 1500), life=(5, 5.5), rate=(4, 4), grow=3.0, useWorldSpace=False,
          colors=[white + (0,), white + (.20,), white + (.24,), white + (.08,), white + (0,)], maxParticleSize=1000.0)
    m.write()


def roll(phase, sweep=np.radians(215), span=72.0):
    """(radius, height) start, velocity and acceleration of smoke carried round the rising vortex ring."""
    t = np.linspace(0, span, 73)
    q = t / span
    ang = phase - sweep * (1.35 * q - .35 * q * q)               # spins down a little as it cools
    big, small = 430 + 1230 * (1.6 * q - .6 * q * q), 270 + 520 * (1.5 * q - .5 * q * q)
    r = big + small * np.cos(ang)
    z = 400 + 78 * t - .5 * 78 / 92 * t * t + .80 * small * np.sin(ang)
    w = np.interp(q, [0, .1, .7, 1], [3, 1.2, 1, .5])
    M = np.c_[np.ones_like(t), t, .5 * t * t]
    fit = [np.linalg.lstsq(M * w[:, None], y * w, rcond=None)[0] for y in (r, z)]
    return tuple(zip(*((float(a), float(b), float(c)) for a, b, c in fit)))


def blast():
    """Fireball and mushroom cap. BDArmory emits for 1.5 s and forces 59-90 s lifetimes."""
    m = Model("b83-blast", POWER)
    smoke = m.material("nfx-smoke", ALPHA, "nfx-smoke.png")
    fire = m.material("nfx-fire", ADD, "nfx-fire.png", (2.6, 2.6, 2.6, .5))
    up, fall = 78.0, -78.0 / 92
    hot = [(1, .80, .50, 0), (.66, .47, .36, .50), (.76, .69, .64, .60), (.86, .83, .81, .36), (.9, .9, .9, 0)]
    # Rolling torus: up through the middle, over the top, down the outside, tucked in underneath.
    # A particle only has a start velocity and a constant force, so each arc is a least-squares parabola.
    phases = 6
    for k in range(phases):
        pos, vel, acc = roll(2 * np.pi * k / phases)
        top = .5 + .5 * np.sin(2 * np.pi * k / phases)           # upper parts start paler, lower ones dirtier
        tone = .62 + .38 * top
        cols = [(1, .80 * tone, .50 * tone, 0)] + [(r * tone, g * tone, b * tone, al) for r, g, b, al in
                [(.70, .49, .37, .52), (.80, .72, .66, .66), (.90, .87, .84, .42), (.92, .92, .92, 0)]]
        for i, c, s in sectors(12, .5 * (k % 2)):
            m.add(f"Roll{k}_{i}", smoke, pos=(c * pos[0], s * pos[0], pos[1]), box=(100, 100, 80), size=(400, 700),
                  life=(60, 90), mean=MEAN, rate=(8, 10), grow=2.2, colors=cols,
                  localVelocity=(c * vel[0], s * vel[0], vel[1]), rndVelocity=(2.5, 2.5, 2.5),
                  force=(c * acc[0], s * acc[0], acc[1]), rndForce=(.05, .05, .05), **SHEET)
    m.add("Core", smoke, pos=(0, 0, 430), box=(230, 230, 200), size=(420, 700), life=(60, 90), mean=MEAN,
          rate=(38, 44), grow=2.0, colors=hot, localVelocity=(0, 0, up), rndVelocity=(6, 6, 5),
          force=(0, 0, fall), rndForce=(.06, .06, .06), **SHEET)
    m.add("Fire", fire, pos=(0, 0, 430), box=(560, 560, 430), size=(560, 980), life=(60, 90), mean=MEAN,
          rate=(120, 130), grow=1.6, localVelocity=(0, 0, up), rndVelocity=(11, 11, 6), force=(0, 0, fall),
          colors=[(1, .90, .66, .75), (1, .46, .15, .22), (.9, .22, .05, .04), (0, 0, 0, 0), (0, 0, 0, 0)], **SHEET)
    m.write()


def ground():
    """Stem and base surge, placed on the terrain (BDArmory's debris slot, also 1.5 s / 59-90 s)."""
    m = Model("b83-ground", POWER)
    smoke = m.material("nfx-smoke", ALPHA, "nfx-smoke.png")
    stem = [(.95, .70, .46, 0), (.62, .52, .44, .55), (.71, .65, .60, .55), (.72, .69, .66, .36), (.76, .75, .74, 0)]
    steps = 11                                                   # a velocity ladder stretches into a column
    for k in range(steps):
        f = (k + .5) / steps
        v = 78 * f
        m.add(f"Stem{k}", smoke, pos=(0, 0, 90 + 260 * f), box=(150, 150, 110), size=(400, 640), life=(60, 90),
              mean=MEAN, rate=(20, 24), grow=1.75 - .25 * f, colors=stem, localVelocity=(0, 0, v),
              rndVelocity=(1.8, 1.8, 4), force=(0, 0, -v / 92), rndForce=(.03, .03, .03), **SHEET)
    dust = [(.85, .72, .56, 0), (.75, .67, .57, .44), (.73, .67, .59, .32), (.77, .73, .67, .12), (.8, .78, .75, 0)]
    for i, c, s in sectors(18, .5):
        m.add(f"Surge{i}", smoke, pos=(c * 420, s * 420, 40), box=(300, 300, 50), size=(260, 620), life=(60, 90),
              mean=MEAN, rate=(13, 17), grow=2.6, colors=dust, localVelocity=(c * 62, s * 62, 2.5),
              rndVelocity=(20, 20, 3), force=(c * -.72, s * -.72, 0), rndForce=(.1, .1, .02), **SHEET)
    m.write()


def nothing():
    """Fills the plume slot: its 90 s emission is cut off abruptly by BDArmory, so it is left empty."""
    m = Model("b83-empty", 1.0)
    g = m.material("nfx-glow", ADD, "nfx-glow.png")
    m.add("Empty", g, size=(.01, .01), rate=(0, 0), colors=[(0, 0, 0, 0)] * 5)
    m.write()


if __name__ == "__main__":
    textures(); flash(); shock(); blast(); ground(); nothing()
    for f in sorted(os.listdir(OUT)):
        print(f"{os.path.getsize(os.path.join(OUT, f)) / 1024:9.1f} KB  {f}")
