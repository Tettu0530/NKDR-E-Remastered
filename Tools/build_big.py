"""Castle Bravo, Tsar Bomba and AIR-2 Genie effects -> out_big/*.mu (textures shared with b83).
Lengths and speeds are written for 1200 kt and multiplied by S = cube root of yield/1200 (Genie: plain metres)."""
import os, shutil, sys
import numpy as np
import build_b83 as b
from build_b83 import ALPHA, ADD, SHEET, sectors

OUT = os.path.join(b.HERE, "out_big")
SPEC = {"bravo": 15000., "tsar": 50000., "genie": 1.5, "w88": 12000., "scud": 50., "davy": .02}
PLAIN = ("genie", "davy")          # written in plain metres
W = (1, 1, 1)


class M(b.Model):
    def __init__(self, bomb, part):
        y = SPEC[bomb]
        self.S = 1. if bomb in PLAIN else (y / 1200) ** (1 / 3)
        power = (2400 * y) ** .5 / 219
        self.life = min(90., max(30., 30 * power)); self.mean = self.life * .83
        super().__init__(f"{bomb}-{part}", power * (b.AIR if part == "shock" else 1))
        self.smoke = self.material("nfx-smoke", ALPHA, "nfx-smoke.png") if part in ("blast", "ground") else 0

    def put(self, name, mat, pos=(0, 0, 0), size=(1, 1), box=None, **kw):
        m = lambda v: tuple(float(x) * self.S for x in v)
        for k in ("localVelocity", "rndVelocity", "force", "rndForce"):
            if k in kw: kw[k] = m(kw[k])
        self.add(name, mat, pos=m(pos), size=m(size), box=m(box) if box else None, **kw)

    def puff(self, name, mat=None, **kw):
        self.put(name, self.smoke if mat is None else mat, life=(self.life * .66, self.life), mean=self.mean, **SHEET, **kw)

    def write(self):
        b.OUT = OUT; super().write()


def ring(phase, big, small, lift, sweep, span, ease=1.6, squash=.8):
    """Least-squares parabola for smoke circulating round a growing, rising vortex ring."""
    t = np.linspace(0, span, 73); q = t / span
    ang = phase - np.radians(sweep) * (1.35 * q - .35 * q * q)
    grow = ease * q - (ease - 1) * q * q
    R, r = big[0] + (big[1] - big[0]) * grow, small[0] + (small[1] - small[0]) * grow
    z0, v, stop = lift
    x, z = R + r * np.cos(ang), z0 + v * t - .5 * v / stop * t * t + squash * r * np.sin(ang)
    w = np.interp(q, [0, .1, .7, 1], [3, 1.2, 1, .5]); A = np.c_[np.ones_like(t), t, .5 * t * t]
    f = [np.linalg.lstsq(A * w[:, None], y * w, rcond=None)[0] for y in (x, z)]
    return tuple(zip(*((float(a), float(c), float(d)) for a, c, d in f)))


def torus(m, name, phases, n, box, size, rate, grow, cols, shade=.38, jitter=2.5, **path):
    for k in range(phases):
        ph = 2 * np.pi * k / phases
        p, v, a = ring(ph, span=m.life * .8, **path)
        t = 1 - shade + shade * (.5 + .5 * np.sin(ph))
        c3 = [(r * t, g * t, bl * t, al) for r, g, bl, al in cols]
        for i, c, s in sectors(n, .5 * (k % 2)):
            m.puff(f"{name}{k}_{i}", pos=(c * p[0], s * p[0], p[1]), box=box, size=size, rate=rate, grow=grow, colors=c3,
                   localVelocity=(c * v[0], s * v[0], v[1]), rndVelocity=(jitter,) * 3,
                   force=(c * a[0], s * a[0], a[1]), rndForce=(jitter * .02,) * 3)


def flash(bomb, z, ball, time, tint, veil=42000):
    m = M(bomb, "flash")
    g = m.material("nfx-glow", ADD, "nfx-glow.png", (1.1, 1.06, 1.0, .5))
    p = m.material("nfx-plasma", ADD, "nfx-plasma.png", (1, 1, 1, .5))
    big = dict(useWorldSpace=False, maxParticleSize=3000.)
    up = 12 if bomb in PLAIN else 66 / time
    m.put("Veil", g, size=(veil, veil), life=(2.5 * time, 2.7 * time), rate=(50, 50), grow=1.1,
          colors=[W + (1,), (1, .98, .94, .55), (1, .95, .84, .45), (1, .8, .55, .1), (1, .6, .3, 0)], **big)
    m.put("Glow", g, pos=(0, 0, z), size=(ball * 5.1,) * 2, life=(5 * time, 5.5 * time), rate=(30, 30), grow=1.2,
          localVelocity=(0, 0, up), colors=[W + (1,), (1, .96, .86, .55), tint[0] + (.22,), tint[1] + (.07,), tint[1] + (0,)], **big)
    m.put("Plasma", p, pos=(0, 0, z), size=(ball, ball * 1.04), life=(8 * time, 9 * time), rate=(50, 50), grow=1.6,
          localVelocity=(0, 0, up), colors=[(.92, .96, 1, 1), (1, .95, .78, .8), tint[0] + (.4,), tint[1] + (.1,), tint[1] + (0,)], **big)
    m.write()


def shock(bomb, time, vapor, size=450., rings=()):
    """`time` must match Curves.FrontPace in NukeFx.cs."""
    m = M(bomb, "shock")
    s = m.material("nfx-shock", ALPHA, "nfx-shock.png"); v = m.material("nfx-vapor", ALPHA, "nfx-vapor.png")
    k = dict(useWorldSpace=False, maxParticleSize=3000.)
    m.put("Shock", s, size=(2 * size,) * 2, life=(13 * time,) * 2, rate=(4, 4), grow=10, rndRotation=False,
          colors=[W + (.55,), W + (.5,), W + (.32,), W + (.13,), W + (0,)], **k)
    for i, (d, life, al, grow) in enumerate(vapor):
        m.put(f"Vapor{i}", v, size=(d, d), life=(life, life * 1.1), rate=(4, 4), grow=grow,
              colors=[W + (0,), W + (al * .8,), W + (al,), W + (al * .35,), W + (0,)], **k)
    m.write()


def bravo():
    """Surface burst on a reef: a very broad flat cap, a fat stem, white condensation skirts, a wall of spray."""
    warm = ((1, .70, .36), (1, .38, .14))
    flash("bravo", 300, 1350, 1.4, warm)
    shock("bravo", 1.4, [(1700, 7, .34, 3.2), (2600, 11, .22, 2.6)])
    m = M("bravo", "blast"); fire = m.material("nfx-fire", ADD, "nfx-fire.png", (2.6, 2.6, 2.6, .5))
    cap = [(1, .72, .42, 0), (.84, .52, .38, .55), (.90, .77, .68, .66), (.96, .93, .89, .46), (.97, .97, .97, 0)]
    lift = (420, 74, 88)
    torus(m, "Cap", 6, 16, (140, 140, 70), (430, 740), (9, 11), 2.5, cap, big=(430, 3250), small=(270, 430), lift=lift, sweep=185, squash=.60)
    torus(m, "Lid", 4, 10, (170, 170, 60), (460, 760), (8, 10), 2.6, cap, big=(170, 1750), small=(190, 400), lift=(470, 76, 88), sweep=150, squash=.55)
    m.puff("Core", pos=(0, 0, 450), box=(240, 240, 190), size=(440, 720), rate=(36, 42), grow=2.5, colors=cap,
           localVelocity=(0, 0, 74), rndVelocity=(9, 9, 4), force=(0, 0, -74 / 88), rndForce=(.06,) * 3)
    m.puff("Fire", fire, pos=(0, 0, 440), box=(600, 600, 430), size=(560, 1000), rate=(120, 130), grow=1.9,
           localVelocity=(0, 0, 74), rndVelocity=(17, 17, 5), force=(0, 0, -74 / 88),
           colors=[(1, .88, .62, .75), (1, .44, .14, .26), (.9, .2, .05, .05), (0, 0, 0, 0), (0, 0, 0, 0)])
    # condensation skirts: bright, thin rings that form round the rising column and fade again
    for j, (r0, r1, v, al) in enumerate(((900, 1500, 30, .46), (760, 1900, 50, .40))):
        skirt = [W + (0,), W + (al * .45,), W + (al,), W + (al * .22,), W + (0,)]
        for i, c, s in sectors(16, .5 * j):
            vr = (r1 - r0) / 50
            m.puff(f"Skirt{j}_{i}", pos=(c * r0, s * r0, 330), box=(190, 190, 34), size=(300, 460), rate=(6, 8), grow=1.9, colors=skirt,
                   localVelocity=(c * vr, s * vr, v), rndVelocity=(2, 2, 1.1), force=(0, 0, -v / 92), rndForce=(.03, .03, .01))
    m.write()
    m = M("bravo", "ground")
    stem = [(.96, .74, .52, 0), (.74, .60, .50, .58), (.84, .77, .70, .60), (.90, .87, .83, .42), (.93, .92, .91, 0)]
    for k in range(11):
        f = (k + .5) / 11; v = 74 * f; flare = 1 + .5 * (2 * f - 1) ** 2
        m.puff(f"Stem{k}", pos=(0, 0, 90 + 260 * f), box=(290 * flare, 290 * flare, 110), size=(440, 700), rate=(25, 29), grow=1.9,
               colors=stem, localVelocity=(0, 0, v), rndVelocity=(2.6, 2.6, 4), force=(0, 0, -v / 90), rndForce=(.03,) * 3)
    spray = [(.95, .88, .78, 0), (.90, .88, .84, .50), (.92, .92, .90, .38), (.95, .95, .94, .15), (.96, .96, .96, 0)]
    for i, c, s in sectors(22, .5):
        m.puff(f"Surge{i}", pos=(c * 520, s * 520, 60), box=(330, 330, 70), size=(300, 700), rate=(14, 18), grow=2.7, colors=spray,
               localVelocity=(c * 74, s * 74, 3.5), rndVelocity=(22, 22, 4), force=(c * -.85, s * -.85, 0), rndForce=(.1, .1, .02))
    m.write()


TSAR_UP = 4000 / (50000 / 1200) ** (1 / 3)          # burst height in 1200 kt units


def tsar():
    """High air burst: a huge clean fireball, two caps stacked on each other, a thin stem sucked up from far below."""
    flash("tsar", 0, 1500, 1.7, ((1, .76, .44), (1, .42, .20)), 46000)
    shock("tsar", 1.7, [(1500, 7, .22, 3.4)])
    m = M("tsar", "blast"); fire = m.material("nfx-fire", ADD, "nfx-fire.png", (2.6, 2.6, 2.6, .5))
    low = [(1, .76, .48, 0), (.80, .52, .42, .50), (.86, .72, .68, .64), (.92, .88, .87, .44), (.94, .94, .95, 0)]
    top = [(1, .80, .54, 0), (.88, .62, .50, .44), (.93, .82, .77, .62), (.97, .94, .93, .46), (.97, .97, .98, 0)]
    torus(m, "Low", 6, 13, (120, 120, 90), (430, 740), (8, 10), 2.3, low, big=(460, 1950), small=(300, 520), lift=(40, 62, 92), sweep=215)
    torus(m, "Top", 5, 9, (110, 110, 80), (400, 680), (8, 10), 2.2, top, big=(260, 880), small=(230, 470), lift=(220, 88, 94), sweep=215)
    m.puff("Core", pos=(0, 0, 60), box=(260, 260, 260), size=(430, 720), rate=(36, 42), grow=2.1, colors=low,
           localVelocity=(0, 0, 66), rndVelocity=(7, 7, 7), force=(0, 0, -66 / 92), rndForce=(.06,) * 3)
    m.puff("Fire", fire, box=(680, 680, 600), size=(600, 1080), rate=(125, 135), grow=1.6, localVelocity=(0, 0, 70), rndVelocity=(13, 13, 11),
           force=(0, 0, -70 / 92), colors=[(1, .92, .72, .8), (1, .52, .2, .30), (.95, .28, .08, .08), (.5, .1, .02, .01), (0, 0, 0, 0)])
    m.write()
    m = M("tsar", "ground")
    stem = [(.8, .66, .52, 0), (.68, .58, .50, .30), (.74, .68, .63, .54), (.80, .77, .74, .38), (.84, .83, .82, 0)]
    for k in range(15):                                # has to catch up with a cap that started 4 km higher
        f = (k + .5) / 15; v = (62 * 46 + TSAR_UP) / 46 * f
        wide = 70 + 210 * (1 - f) ** 3
        m.puff(f"Stem{k}", pos=(0, 0, 40 + 60 * f), box=(wide, wide, 50), size=(260, 440), rate=(17, 20), grow=1.9 - .3 * f, colors=stem,
               localVelocity=(0, 0, v), rndVelocity=(1.5, 1.5, 3), force=(0, 0, -v / 92), rndForce=(.02,) * 3)
    dust = [(.8, .72, .6, 0), (.74, .68, .60, .30), (.76, .71, .65, .26), (.8, .77, .72, .1), (.8, .78, .76, 0)]
    for i, c, s in sectors(20, .5):
        m.puff(f"Skirt{i}", pos=(c * 600, s * 600, 25), box=(360, 360, 30), size=(240, 480), rate=(10, 13), grow=2.4, colors=dust,
               localVelocity=(c * 50, s * 50, 1.2), rndVelocity=(18, 18, 1.5), force=(c * -.55, s * -.55, 0), rndForce=(.1, .1, .01))
    m.write()


def genie():
    """1.5 kt high in the air: a sharp flash, then nothing but a smoke ring turning itself inside out."""
    flash("genie", 0, 125, .35, ((1, .78, .46), (1, .46, .20)), 4600)
    shock("genie", .15, [(150, 1.6, .30, 3.2)], 450 * (1.5 / 1200) ** (1 / 3))
    m = M("genie", "blast"); fire = m.material("nfx-fire", ADD, "nfx-fire.png", (2.6, 2.6, 2.6, .5))
    cols = [(1, .78, .50, 0), (.84, .62, .48, .50), (.93, .87, .82, .50), (.97, .96, .95, .20), (1, 1, 1, 0)]
    torus(m, "Ring", 6, 14, (9, 9, 7), (38, 58), (7, 9), 2.5, cols, shade=.30, jitter=.35, big=(50, 165), small=(24, 36),
          lift=(0, 7.5, 40), sweep=210, squash=.95)
    m.puff("Fire", fire, box=(70, 70, 50), size=(50, 84), rate=(50, 56), grow=1.7, localVelocity=(0, 0, 7), rndVelocity=(5, 5, 2),
           force=(0, 0, -.2), colors=[(1, .92, .72, .8), (1, .46, .16, .12), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0)])
    m.write()


def column(m, n, v, stop, width, size, rate, cols, grow=1.9, z=60, jitter=2.5):
    """Stem: layers that rise in proportion to their height, so the column stretches with the cap."""
    for k in range(n):
        f = (k + .5) / n; w = width * (1 + .9 * (1 - f) ** 3 + .25 * f ** 4)
        m.puff(f"Stem{k}", pos=(0, 0, z * (.3 + 2.4 * f)), box=(w, w, z * .7), size=size, rate=rate, grow=grow, colors=cols,
               localVelocity=(0, 0, v * f), rndVelocity=(jitter, jitter, jitter * 1.5), force=(0, 0, -v * f / stop), rndForce=(jitter * .012,) * 3)


def surge(m, n, r0, v, box, size, rate, cols, grow=2.5, up=3., drag=86., off=.5, name="Surge"):
    for i, c, s in sectors(n, off):
        m.puff(f"{name}{i}", pos=(c * r0, s * r0, box * .2), box=(box, box, box * .18), size=size, rate=rate, grow=grow, colors=cols,
               localVelocity=(c * v, s * v, up), rndVelocity=(v * .3, v * .3, up), force=(c * -v / drag, s * -v / drag, 0), rndForce=(v * .0014, v * .0014, .01))


def w88():
    """12 Mt on dry land: a towering, dirty cloud whose top punches through a thin white pileus."""
    flash("w88", 300, 1300, 1.35, ((1, .72, .38), (1, .38, .15)))
    shock("w88", (SPEC["w88"] / 1200) ** .14, [(1700, 6, .24, 3.2)])
    m = M("w88", "blast"); fire = m.material("nfx-fire", ADD, "nfx-fire.png", (2.6, 2.6, 2.6, .5))
    cap = [(1, .66, .36, 0), (.74, .48, .34, .58), (.72, .60, .50, .68), (.82, .76, .69, .48), (.88, .85, .81, 0)]
    torus(m, "Cap", 6, 14, (130, 130, 90), (430, 740), (9, 11), 2.4, cap, shade=.5, big=(430, 2050), small=(280, 560), lift=(420, 88, 90), sweep=225, squash=.8)
    torus(m, "Crown", 4, 8, (150, 150, 90), (420, 700), (8, 10), 2.4, cap, shade=.42, big=(170, 950), small=(200, 430), lift=(560, 98, 90), sweep=190, squash=.8)
    m.puff("Core", pos=(0, 0, 450), box=(240, 240, 220), size=(440, 720), rate=(36, 42), grow=2.4, colors=cap,
           localVelocity=(0, 0, 88), rndVelocity=(9, 9, 5), force=(0, 0, -88 / 90), rndForce=(.06,) * 3)
    m.puff("Fire", fire, pos=(0, 0, 440), box=(580, 580, 480), size=(540, 960), rate=(115, 125), grow=1.8, localVelocity=(0, 0, 88), rndVelocity=(15, 15, 7),
           force=(0, 0, -88 / 90), colors=[(1, .88, .62, .75), (1, .42, .13, .28), (.9, .2, .05, .06), (0, 0, 0, 0), (0, 0, 0, 0)])
    for j, (r0, al) in enumerate(((420, .24), (1150, .22), (1900, .14))):      # pileus: moist air lifted over the rising top
        veil = [W + (0,), W + (al * .15,), W + (al,), W + (al * .5,), W + (0,)]
        for i, c, s in sectors(9 + 7 * j, .5 * j):
            m.puff(f"Pileus{j}_{i}", pos=(c * r0, s * r0, 1720 - 130 * j - 90 * j * j), box=(300, 300, 20), size=(430, 640), rate=(6, 8), grow=1.9, colors=veil,
                   localVelocity=(c * 9, s * 9, 100 - 4 * j), rndVelocity=(2, 2, .8), force=(0, 0, -(100 - 4 * j) / 90), rndForce=(.02, .02, .01))
    m.write()
    m = M("w88", "ground")
    stem = [(.92, .66, .42, 0), (.56, .45, .35, .60), (.64, .55, .46, .62), (.72, .66, .59, .44), (.78, .74, .70, 0)]
    column(m, 12, 88, 90, 230, (400, 660), (24, 28), stem, z=110)
    dirt = [(.70, .58, .44, 0), (.56, .47, .37, .52), (.62, .54, .45, .42), (.70, .64, .57, .17), (.74, .70, .65, 0)]
    surge(m, 22, 480, 70, 330, (320, 700), (14, 18), dirt, 2.7)
    m.write()


def scud():
    """50 kt: the textbook shape - a tight round cap on a slender stem over a low dust skirt."""
    flash("scud", 230, 820, .8, ((1, .74, .40), (1, .40, .16)))
    shock("scud", 1., [(900, 3.5, .26, 3.0)])
    m = M("scud", "blast"); fire = m.material("nfx-fire", ADD, "nfx-fire.png", (2.6, 2.6, 2.6, .5))
    cap = [(1, .68, .38, 0), (.80, .56, .42, .56), (.84, .75, .67, .66), (.92, .89, .85, .44), (.95, .94, .93, 0)]
    torus(m, "Cap", 6, 12, (70, 70, 55), (290, 480), (8, 10), 2.0, cap, shade=.46, big=(250, 800), small=(190, 380), lift=(300, 92, 46), sweep=300, squash=.9)
    m.puff("Core", pos=(0, 0, 320), box=(170, 170, 170), size=(300, 500), rate=(40, 46), grow=2.0, colors=cap,
           localVelocity=(0, 0, 94), rndVelocity=(8, 8, 6), force=(0, 0, -94 / 46), rndForce=(.1,) * 3)
    m.puff("Fire", fire, pos=(0, 0, 310), box=(300, 300, 270), size=(330, 560), rate=(85, 95), grow=1.7, localVelocity=(0, 0, 92), rndVelocity=(12, 12, 8),
           force=(0, 0, -92 / 46), colors=[(1, .88, .62, .75), (1, .44, .14, .22), (.9, .2, .05, .03), (0, 0, 0, 0), (0, 0, 0, 0)])
    m.write()
    m = M("scud", "ground")
    stem = [(.90, .68, .46, 0), (.62, .52, .42, .52), (.70, .62, .54, .58), (.79, .74, .68, .38), (.84, .81, .78, 0)]
    column(m, 12, 94, 46, 78, (170, 290), (20, 24), stem, 1.7, 90)
    dust = [(.78, .68, .55, 0), (.68, .60, .50, .40), (.73, .66, .58, .30), (.78, .74, .68, .11), (.8, .78, .74, 0)]
    surge(m, 18, 260, 46, 190, (190, 390), (11, 14), dust, 2.2, 2., 46.)
    m.write()


def davy():
    """20 tons, contact burst: a hard white pop, then a small dirty column that leans on its own dust (plain metres)."""
    flash("davy", 4, 26, .22, ((1, .76, .44), (1, .44, .18)), 900)
    shock("davy", .15, [(30, .7, .30, 3.0)], 450 * (.02 / 1200) ** (1 / 3))
    m = M("davy", "blast"); fire = m.material("nfx-fire", ADD, "nfx-fire.png", (2.6, 2.6, 2.6, .5))
    cap = [(.80, .58, .38, 0), (.48, .40, .32, .66), (.55, .48, .40, .62), (.66, .61, .54, .30), (.72, .69, .64, 0)]
    torus(m, "Cap", 5, 8, (2.4, 2.4, 2), (9, 16), (8, 10), 2.1, cap, shade=.5, jitter=.35, big=(6, 21), small=(5, 10), lift=(7, 7.6, 27), sweep=230, squash=.95)
    m.puff("Core", pos=(0, 0, 8), box=(5, 5, 6), size=(10, 18), rate=(34, 40), grow=2.0, colors=cap, localVelocity=(0, 0, 7.8), rndVelocity=(.7, .7, .8),
           force=(0, 0, -7.8 / 27), rndForce=(.01,) * 3)
    m.puff("Fire", fire, pos=(0, 0, 6), box=(11, 11, 8), size=(8, 15), rate=(36, 42), grow=1.5, localVelocity=(0, 0, 7), rndVelocity=(1.2, 1.2, 1),
           force=(0, 0, -.25), colors=[(1, .86, .58, .8), (1, .40, .12, .07), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0)])
    m.write()
    m = M("davy", "ground")
    stem = [(.62, .50, .38, 0), (.44, .37, .30, .60), (.52, .46, .39, .52), (.63, .58, .52, .25), (.70, .67, .62, 0)]
    column(m, 8, 7.4, 27, 4.5, (7, 12), (17, 21), stem, 2.1, 3., .3)
    surge(m, 14, 9, 3.2, 7, (7, 14), (12, 15), stem, 2.4, .25, 27.)
    for i, c, s in sectors(9, .3):                       # clods thrown out on short arcs
        m.put(f"Jet{i}", m.smoke, pos=(c * 3, s * 3, 1), box=(1.5, 1.5, 1), size=(2.5, 5), life=(2.2, 3.4), rate=(22, 26), grow=1.1, **SHEET, colors=[c_[:3] + (a,) for c_, a in zip(stem, (.8, .7, .5, .25, 0))],
              localVelocity=(c * 11, s * 11, 17), rndVelocity=(5, 5, 8), force=(0, 0, -9.8))
    m.write()


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for n in sys.argv[1:] or list(SPEC): globals()[n]()
    for f in os.listdir(os.path.join(b.HERE, "out")):
        if f.endswith(".png") or f == "b83-empty.mu":
            shutil.copy(os.path.join(b.HERE, "out", f), OUT)
