"""Bogies drawn instead of Create's small bogey: a static frame (OBJ) and a rotating wheelset (OBJ) per style.
Units: blocks, bogey origin as Create's (rail head at y 0.354, tread on it).

DF4B three-axle (1.14): wheel radius 0.66 (1,050 mm), axle height 1.01, pitch 1.55.
YW22C two-axle (1.14): wheel radius 0.63 (915 mm), axle height 0.98, pitch 0.95 (wheelbase 1.9).
The wheel tops (1.67 / 1.61) reach 2-3px above the bogey cell's half height, behind the body hem.
Keep these numbers in step with Df4BogeyRenderer and check_train_geometry.py.
The DF4B bogie stays within 2.48 blocks of its centre along the car (pilot cell and equipment clear) and 1.33 across.
"""
from pathlib import Path
import json, math
from PIL import Image

ASSETS = Path(__file__).resolve().parents[1] / "src/main/resources/assets/platform_doors"
MODELS, TEXTURES = ASSETS / "models/block", ASSETS / "textures/block/df4_bogie"
TEXTURES.mkdir(parents=True, exist_ok=True)
H = 0.75   # default ring centre; the wheelsets are built around y=0

COLORS = {"frame": (38, 40, 42), "box": (58, 56, 52), "spring": (150, 154, 156), "motor": (52, 62, 74),
          "tyre": (70, 72, 72), "web": (48, 50, 52), "rubber": (22, 22, 24), "shoe": (92, 56, 40),
          "pipe": (84, 86, 88), "red": (178, 50, 36), "steel": (112, 114, 114), "sand": (66, 70, 64)}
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


def wheelset(name, r, web):
    """Wheelset centred on its axle (rotated about x by the renderer); tread at |x| .86..1.04 as Create's gauge."""
    w = Obj()
    w.cyl("steel", [-1.1, 0, 0], [1.1, 0, 0], .08, 8)
    for s in (-1, 1):
        X = lambda a, b: (min(s*a, s*b), max(s*a, s*b))
        w.ring("tyre", *X(.86, 1.04), r - .09, r, cy=0, n=20)              # tyre
        w.ring("tyre", *X(.84, .89), r - .02, r + .05, cy=0, n=20)         # flange on the inner face
        w.cyl(web, [s*.93, 0, 0], [s*.99, 0, 0], r - .07, 20)              # disc / spoked centre
        w.cyl(web, [s*.90, 0, 0], [s*1.05, 0, 0], .17, 12)                 # hub
        for k in range(10):                                                # spokes
            a = 2*math.pi*k/10 + math.pi/10
            w.cyl(web, [s*1.0, .14*math.cos(a), .14*math.sin(a)], [s*1.0, (r-.09)*math.cos(a), (r-.09)*math.sin(a)], .03, 4)
    w.write(name, COLORS)

def brake(f, s, X, a, r, h, top):
    for dz in (-1, 1):                                                     # tread brake shoes on hangers
        zs = a + dz*(r + .02)
        f.box("shoe", *X(.86, 1.04), h-.18, h+.18, *sorted((zs, zs + dz*.07)))
        f.cyl("frame", [s*.98, top, zs + dz*.04], [s*.98, h+.18, zs + dz*.04], .025, 4)

# ---- DF4B three-axle: outside cast frame over big red wheels, axle boxes in guards, coil springs, sandboxes ----
R, H4, P = .66, 1.01, 1.55
AX = (-P, 0.0, P)
wheelset("df4_bogie_wheelset", R, "red")
f = Obj()
for s in (-1, 1):
    X = lambda a, b: (min(s*a, s*b), max(s*a, s*b))
    f.box("frame", *X(1.08, 1.28), 1.34, 1.62, -2.25, 2.25)                 # deep outer side frame above the wheels (top 9.8px: under the skirt)
    f.box("frame", *X(1.08, 1.28), 1.10, 1.34, -.62, .62)                    # dropped centre (motor nose suspension)
    for z in (-1, 1):
        f.box("frame", *X(1.08, 1.28), 1.08, 1.62, *sorted((z*2.25, z*2.36)))  # drooping frame ends
        f.box("sand", *X(.9, 1.2), 1.12, 1.56, *sorted((z*2.36, z*2.48)))      # sandbox on each end
        f.cyl("pipe", [s*1.0, 1.12, z*2.42], [s*.95, .48, z*(P+R+.06)], .03, 6)  # sand pipe to the outer tread
    f.box("frame", *X(.62, .80), 1.18, 1.50, -2.2, 2.2)                       # inner longitudinal
    for a in AX:
        f.box("box", *X(1.06, 1.30), H4-.2, H4+.2, a-.2, a+.2)                # axle box
        f.box("steel", *X(1.26, 1.33), H4-.08, H4+.08, a-.08, a+.08)          # end cover
        for dz in (-.27, .27):                                                # axle guards (pedestal jaws)
            f.box("frame", *X(1.06, 1.30), H4-.34, 1.36, a+dz-.05, a+dz+.05)
        f.box("frame", *X(1.06, 1.30), H4-.40, H4-.32, a-.32, a+.32)           # guard tie bar
        f.cyl("spring", [s*1.17, H4+.2, a], [s*1.17, 1.34, a], .1, 10)        # axle-box coil spring
        for k in range(4):
            y = H4 + .22 + k*.045
            f.cyl("spring", [s*1.17, y, a], [s*1.17, y+.028, a], .125, 10)
        f.cyl("motor", [s*.12, H4, a], [s*.78, H4, a], .32, 12)                 # traction motor
        f.cyl("frame", [s*.60, H4, a], [s*.82, H4, a], .36, 12)                 # gear case
        brake(f, s, X, a, R, H4, 1.36)
    for z0 in (-P/2, P/2):                                                    # equalising beam + brake cylinder
        f.box("frame", *X(1.10, 1.24), H4+.24, H4+.34, z0-.62, z0+.62)
        f.cyl("frame", [s*1.0, 1.16, z0-.2], [s*1.0, 1.16, z0+.2], .09, 10)
        f.cyl("red", [s*1.0, 1.16, z0+.2], [s*1.0, 1.16, z0+.26], .095, 10)
        f.cyl("rubber", [s*.78, 1.50, z0], [s*.78, 1.62, z0], .13, 10)        # secondary rubber side bearers
f.box("frame", -1.12, 1.12, 1.20, 1.46, -1.0, -.6)                              # transoms
f.box("frame", -1.12, 1.12, 1.20, 1.46, .6, 1.0)
f.box("frame", -.6, .6, 1.46, 1.56, -.22, .22)                                  # centre pivot saddle
f.cyl("rubber", [0, 1.46, 0], [0, 1.62, 0], .2, 12)
for z in (-1, 1):                                                               # end beams
    f.box("frame", -1.12, 1.12, 1.30, 1.52, *sorted((z*2.16, z*2.32)))
f.write("df4_bogie_frame", COLORS)

# ---- YW22C two-axle (209-type): fish-belly cast side frame, axle-box springs, bolster coils, tread brakes ----
R, H2, P = .63, .98, .95
AX = (-P, P)
wheelset("yw22c_bogie_wheelset", R, "web")
f = Obj()
for s in (-1, 1):
    X = lambda a, b: (min(s*a, s*b), max(s*a, s*b))
    f.box("frame", *X(1.08, 1.24), 1.30, 1.56, -1.38, 1.38)                 # side frame top chord
    f.box("frame", *X(1.08, 1.24), 1.00, 1.30, -.42, .42)                    # fish belly between the axles
    for z in (-1, 1):
        f.box("frame", *X(1.08, 1.24), 1.12, 1.30, *sorted((z*.42, z*.62)))
        f.box("frame", *X(1.08, 1.24), 1.22, 1.56, *sorted((z*1.38, z*1.5)))  # frame end
    for a in AX:
        f.box("box", *X(1.06, 1.28), H2-.17, H2+.17, a-.17, a+.17)            # axle box
        f.box("steel", *X(1.24, 1.31), H2-.07, H2+.07, a-.07, a+.07)
        for dz in (-.23, .23):                                                # guide posts
            f.box("frame", *X(1.08, 1.24), H2-.24, 1.30, a+dz-.04, a+dz+.04)
        f.cyl("spring", [s*1.16, H2+.17, a], [s*1.16, 1.30, a], .09, 10)
        for k in range(3):
            f.cyl("spring", [s*1.16, H2+.19+k*.045, a], [s*1.16, H2+.217+k*.045, a], .11, 10)
        brake(f, s, X, a, R, H2, 1.32)
    for dz in (-.2, .2):                                                       # bolster (secondary) coil springs
        f.cyl("spring", [s*1.16, 1.0, dz], [s*1.16, 1.34, dz], .1, 10)
        for k in range(5):
            f.cyl("spring", [s*1.16, 1.02+k*.06, dz], [s*1.16, 1.05+k*.06, dz], .12, 10)
    f.cyl("rubber", [s*1.16, 1.34, 0], [s*1.16, 1.5, 0], .09, 8)               # hydraulic damper
    f.cyl("rubber", [s*.82, 1.44, 0], [s*.82, 1.56, 0], .12, 10)               # side bearer
f.box("frame", -1.12, 1.12, 1.12, 1.36, -.3, .3)                                # transom / bolster
f.box("frame", -.5, .5, 1.36, 1.48, -.2, .2)
f.cyl("rubber", [0, 1.40, 0], [0, 1.56, 0], .18, 12)
for z in (-1, 1):                                                               # brake beams
    f.cyl("pipe", [-1.0, H2+.1, z*(P - R - .02)], [1.0, H2+.1, z*(P - R - .02)], .03, 6)
f.write("yw22c_bogie_frame", COLORS)
