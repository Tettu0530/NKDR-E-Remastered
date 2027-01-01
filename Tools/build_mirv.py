"""Scaled, lighter version of the B-83 effect for one 150 kt MIRV warhead. Output: out_mirv/*.mu
Shares the b83 textures, so the models must be installed in the same folder."""
import os, shutil
import build_b83 as b

YIELD = 150.0
S = (YIELD / 1200) ** (1 / 3)            # lengths and speeds; same cube-root rule as the plugin
RATE = .72                               # six of these run at once
b.POWER = (400 * 6 * YIELD) ** .5 / 219
b.LIFE = min(90., max(30., 30 * b.POWER)); b.MEAN = b.LIFE * .83
b.OUT = os.path.join(b.HERE, "out_mirv")

_init, _add, _sectors = b.Model.__init__, b.Model.add, b.sectors
mul = lambda v, k=S: tuple(x * k for x in v)


def init(self, name, power):
    _init(self, name.replace("b83", "mirv"), power)


def add(self, name, mat, pos=(0, 0, 0), size=(1, 1), rate=(1, 1), box=None, **kw):
    for k in ("localVelocity", "rndVelocity", "force", "rndForce"):
        if k in kw:
            kw[k] = mul(kw[k])
    if name == "Veil":                   # six overlap, and the plugin whites out the screen anyway
        rate = (14, 14)
    many = kw.get("uvX") == 4            # only thin out the smoke, not the single sprites
    _add(self, name, mat, pos=mul(pos), size=mul(size, S * (1.12 if many else 1)), box=mul(box) if box else None,
         rate=tuple(max(1, round(r * RATE)) for r in rate) if many else rate, **kw)


b.Model.__init__, b.Model.add = init, add
b.sectors = lambda n, phase=0.: _sectors(round(n * 2 / 3), phase)

if __name__ == "__main__":
    os.makedirs(b.OUT, exist_ok=True)
    b.flash(); b.shock(); b.blast(); b.ground()
    for f in os.listdir(os.path.join(b.HERE, "out")):
        if f.endswith(".png"):
            shutil.copy(os.path.join(b.HERE, "out", f), b.OUT)
    print("power %.3f life %.1f S %.3f" % (b.POWER, b.LIFE, S))
