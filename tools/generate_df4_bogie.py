"""DF4B three-axle bogie: a static cast frame (OBJ) and a rotating wheelset (OBJ). Units: blocks, bogey origin as Create's.

Axle height 0.75, axle pitch 1.5, wheel radius 0.45, everything inside Create's small bogey envelope (|x|<=1.1875, y<=1.5).
"""
from pathlib import Path
import json, math
from PIL import Image

ASSETS = Path(__file__).resolve().parents[1] / "src/main/resources/assets/platform_doors"
MODELS, TEXTURES = ASSETS / "models/block", ASSETS / "textures/block/df4_bogie"
TEXTURES.mkdir(parents=True, exist_ok=True)
AX = (-1.5, 0.0, 1.5)
H = 0.75

COLORS = {"frame": (38, 40, 42), "box": (58, 56, 52), "spring": (150, 154, 156), "motor": (52, 62, 74),
          "tyre": (70, 72, 72), "web": (48, 50, 52), "rubber": (22, 22, 24), "shoe": (92, 56, 40),
          "pipe": (84, 86, 88), "red": (160, 52, 38)}
for name, c in COLORS.items():
    im = Image.new("RGB", (4, 4), c)
    for x in range(4):
        for y in range(4):
            d = ((x * 5 + y * 3) % 4 - 1) * 3
            im.putpixel((x, y), tuple(max(0, min(255, v + d)) for v in c))
    im.save(TEXTURES / (name + ".png"))

def sub(a, b): return [p - q for p, q in zip(a, b)]
def add(a, b): return [p + q for p, q in zip(a, b)]
def mul(a, k): return [p * k for p in a]
def cross(a, b): return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]
def dot(a, b): return sum(p * q for p, q in zip(a, b))
def norm(a):
    l = math.sqrt(dot(a, a)); return [p / l for p in a]

class Obj:
    def __init__(self): self.v, self.n, self.faces = [], [], []   # faces: (mat, [vertex], normal)
    def face(self, mat, pts, normal=None, inside=None):
        n = norm(cross(sub(pts[1], pts[0]), sub(pts[2], pts[0])))
        out = normal if normal is not None else (mul(n, 1 if dot(n, sub(pts[0], inside)) >= 0 else -1))
        if dot(n, out) < 0: pts = pts[::-1]
        self.faces.append((mat, pts, norm(out)))
    def solid(self, mat, rings, caps=True):
        """Convex prism / frustum: rings is a list of equal-size point loops."""
        c = [sum(p[i] for r in rings for p in r) / sum(len(r) for r in rings) for i in range(3)]
        for a, b in zip(rings, rings[1:]):
            for i in range(len(a)):
                j = (i + 1) % len(a)
                self.face(mat, [a[i], a[j], b[j], b[i]], inside=c)
        if caps:
            for r in (rings[0], rings[-1]): self.face(mat, list(r), inside=c)
    def box(self, mat, x0, x1, y0, y1, z0, z1):
        r = lambda x, y, z: [x, y, z]
        self.solid(mat, [[r(x0,y0,z0), r(x1,y0,z0), r(x1,y1,z0), r(x0,y1,z0)],
                         [r(x0,y0,z1), r(x1,y0,z1), r(x1,y1,z1), r(x0,y1,z1)]])
    def cyl(self, mat, p0, p1, r, n=12, r1=None):
        d = norm(sub(p1, p0)); t = [0, 1, 0] if abs(d[1]) < .9 else [1, 0, 0]
        u = norm(cross(d, t)); w = cross(d, u)
        loop = lambda p, rr: [add(p, add(mul(u, rr * math.cos(2*math.pi*(i+.5)/n)), mul(w, rr * math.sin(2*math.pi*(i+.5)/n)))) for i in range(n)]
        self.solid(mat, [loop(p0, r), loop(p1, r if r1 is None else r1)])
    def ring(self, mat, x0, x1, r0, r1, cy=H, cz=0.0, n=16):
        """Hollow ring around the x axis through (cy, cz); explicit outward normals."""
        pt = lambda x, r, i: [x, cy + r * math.cos(2*math.pi*(i+.5)/n), cz + r * math.sin(2*math.pi*(i+.5)/n)]
        for i in range(n):
            j = (i + 1) % n; m = 2*math.pi*(i+1)/n
            rad = [0, math.cos(m), math.sin(m)]
            self.face(mat, [pt(x0,r1,i), pt(x1,r1,i), pt(x1,r1,j), pt(x0,r1,j)], rad)
            self.face(mat, [pt(x0,r0,i), pt(x1,r0,i), pt(x1,r0,j), pt(x0,r0,j)], mul(rad, -1))
            self.face(mat, [pt(x0,r0,i), pt(x0,r1,i), pt(x0,r1,j), pt(x0,r0,j)], [-1, 0, 0])
            self.face(mat, [pt(x1,r0,i), pt(x1,r1,i), pt(x1,r1,j), pt(x1,r0,j)], [1, 0, 0])
    def write(self, name, mats):
        lines = [f"mtllib {name}.mtl"]
        vi = vn = 0; cur = None
        for mat, pts, nrm in self.faces:
            for p in pts: lines.append("v %.5f %.5f %.5f" % tuple(p))
            lines.append("vn %.5f %.5f %.5f" % tuple(nrm))
            for k, uv in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))[:min(4, len(pts))] + ((.5, .5),) * max(0, len(pts) - 4)):
                lines.append("vt %.2f %.2f" % uv)
            if mat != cur: lines.append(f"usemtl {mat}"); cur = mat
            vn += 1
            lines.append("f " + " ".join(f"{vi+k+1}/{vi+k+1}/{vn}" for k in range(len(pts))))
            vi += len(pts)
        (MODELS / (name + ".obj")).write_text("o " + name + "\n" + "\n".join(lines) + "\n")
        (MODELS / (name + ".mtl")).write_text("".join(f"newmtl {m}\nmap_Kd #{m}\n\n" for m in mats))
        (MODELS / (name + ".json")).write_text(json.dumps({
            "parent": "block/block", "loader": "neoforge:obj", "flip_v": True,
            "textures": {**{m: f"platform_doors:block/df4_bogie/{m}" for m in mats}, "particle": "platform_doors:block/df4_bogie/frame"},
            "model": f"platform_doors:models/block/{name}.obj"}, indent=2) + "\n")
        return sorted({m for m, _, _ in self.faces})

# ---- rotating wheelset (centred on its axle; rotated about x by Create's wheel angle) ----
w = Obj()
w.cyl("web", [-1.1, 0, 0], [1.1, 0, 0], .07, 8)
for s in (-1, 1):
    X = lambda a, b: (min(s*a, s*b), max(s*a, s*b))
    w.ring("tyre", *X(.86, 1.04), .37, .45, cy=0)                    # tyre
    w.ring("tyre", *X(.84, .89), .44, .50, cy=0)                     # flange on the inner face
    w.cyl("web", [s*.93, 0, 0], [s*.99, 0, 0], .39, 16)        # disc web
    w.cyl("tyre", [s*.90, 0, 0], [s*1.04, 0, 0], .15, 12)      # hub
    for k in range(8):                                         # spoke ribs
        a = 2*math.pi*k/8 + math.pi/8
        w.cyl("tyre", [s*1.0, .12*math.cos(a), .12*math.sin(a)], [s*1.0, .37*math.cos(a), .37*math.sin(a)], .035, 4)
w.write("df4_bogie_wheelset", COLORS)

# ---- static frame ----
f = Obj()
for s in (-1, 1):
    X = lambda a, b: (min(s*a, s*b), max(s*a, s*b))
    f.box("frame", *X(.60, .80), 1.08, 1.46, -1.78, 1.78)                      # cast side beam, inside the wheels
    for z in (-1, 1):                                                           # drooping beam ends
        f.box("frame", *X(.60, .80), .90, 1.46, *sorted((z*1.78, z*1.96)))
    f.box("frame", *X(1.12, 1.19), 1.36, 1.50, -1.9, 1.9)                       # thin outer top rail
    for a in AX:
        f.box("box", *X(1.04, 1.19), H-.17, H+.17, a-.17, a+.17)                # axle box
        f.box("box", *X(1.15, 1.19), H-.06, H+.06, a-.06, a+.06)                 # grease cap (still < 1.1875+)
        for dz in (-.26, .26):                                                  # horn guides
            f.box("frame", *X(1.04, 1.19), .62, 1.30, a+dz-.03, a+dz+.03)
        f.cyl("spring", [s*1.06, .96, a], [s*1.06, 1.19, a], .095, 10)          # coil: core ...
        for k in range(5):                                                      # ... with winding rings
            y = .955 + k*.05
            f.cyl("spring", [s*1.06, y, a], [s*1.06, y+.032, a], .11, 10)
        f.cyl("motor", [s*.12, H, a], [s*.80, H, a], .28, 12)                   # traction motor
        f.cyl("frame", [s*.60, H, a], [s*.82, H, a], .31, 12)                   # gear case
        for dz in (-1, 1):                                                      # tread brake shoes + hangers
            zs = a + dz*.5
            f.box("shoe", *X(.86, 1.04), H-.14, H+.14, *sorted((zs, zs + dz*.05)))
            f.cyl("frame", [s*.98, 1.18, zs + dz*.03], [s*.98, H+.14, zs + dz*.03], .02, 4)
    for z0 in (-.75, .75):                                                      # brake cylinders + rigging between axles
        f.cyl("frame", [s*1.0, 1.02, z0-.2], [s*1.0, 1.02, z0+.2], .085, 10)
        f.cyl("red", [s*1.0, 1.02, z0+.2], [s*1.0, 1.02, z0+.26], .09, 10)
        f.cyl("pipe", [s*1.0, 1.02, z0-.2], [s*1.0, .78, z0-.45 if z0 < 0 else z0-.2], .02, 4)
    f.cyl("pipe", [s*1.0, H, -.5], [s*1.0, H, .5], .018, 4)                     # pull rods between shoes
    f.cyl("pipe", [s*1.0, H, 1.0], [s*1.0, H, 1.95], .018, 4)
    f.cyl("pipe", [s*1.0, H, -1.95], [s*1.0, H, -1.0], .018, 4)
    for z in (-1, 1):                                                           # sand pipes to the outer wheels
        f.cyl("pipe", [s*.97, 1.2, z*1.78], [s*.97, .36, z*1.86], .028, 6)
    for z0 in (-.75, .75):                                                      # secondary rubber side bearers
        f.cyl("rubber", [s*.78, 1.26, z0], [s*.78, 1.50, z0], .12, 10)
f.box("frame", -1.12, 1.12, 1.02, 1.28, -.9, -.6)                               # transoms
f.box("frame", -1.12, 1.12, 1.02, 1.28, .6, .9)
f.box("frame", -.6, .6, 1.28, 1.40, -.2, .2)                                    # centre pivot saddle
f.cyl("rubber", [0, 1.28, 0], [0, 1.50, 0], .2, 12)
f.write("df4_bogie_frame", COLORS)
