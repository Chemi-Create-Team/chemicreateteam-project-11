"""Bogies drawn instead of Create's small bogey: a static frame (OBJ) and a rotating wheelset (OBJ) per style.
Units: blocks, bogey origin as Create's (rail head at y 0.354, tread on it).

DF4B Co-Co (1.15): wheel radius 0.625, axle height 0.979, pitch 1.7, frame z +-2.5, top 1.62.
Coach (1.15): wheel radius 0.55, axle height 0.904, pitch 1.3 (wheelbase 2.6), frame z +-1.8, top 1.30; yw22c_drive_* adds a generator belt drive.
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

COLORS = {"frame": (126, 190, 160), "box": (126, 190, 160), "cover": (126, 190, 160), "sand": (122, 184, 156),
          "dark": (46, 48, 52), "dbox": (56, 58, 62), "dspring": (70, 72, 78), "gear": (92, 96, 100),
          "spring": (88, 92, 96), "motor": (52, 62, 74),
          "tyre": (170, 174, 176), "web": (52, 54, 58), "rubber": (22, 22, 24), "shoe": (92, 56, 40),
          "pipe": (150, 154, 156), "red": (178, 40, 30), "steel": (170, 174, 176)}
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

def brake(f, s, X, a, r, h, top, mat):
    for dz in (-1, 1):                                                     # tread brake shoes on hangers
        zs = a + dz*(r + .02)
        f.box("shoe", *X(.91, 1.04), h-.18, h+.18, *sorted((zs, zs + dz*.07)))
        f.cyl(mat, [s*.98, top, zs + dz*.04], [s*.98, h+.18, zs + dz*.04], .025, 4)

# ---- DF4B Co-Co: light green cast side frames over red/silver wheels, boxes with coil springs on both sides ----
def bar(f, mat, p0, p1, w, x0, x1):
    """Flat strap (belt) from p0 to p1 (y, z), width w in the yz plane, x thickness x0..x1."""
    dy, dz = p1[0]-p0[0], p1[1]-p0[1]; l = math.hypot(dy, dz); ny, nz = -dz/l*w/2, dy/l*w/2
    ring = lambda x: [[x, p0[0]+ny, p0[1]+nz], [x, p0[0]-ny, p0[1]-nz], [x, p1[0]-ny, p1[1]-nz], [x, p1[0]+ny, p1[1]+nz]]
    f.solid(mat, [ring(x0), ring(x1)])

def coil(f, s, x, y0, y1, a, r, n=4):
    """Visible coil: n rings of a thicker cylinder."""
    h = (y1 - y0) / n
    for k in range(n): f.cyl("spring", [s*x, y0 + k*h, a], [s*x, y0 + k*h + h*.6, a], r, 10)

R, H4, P = .625, .979, 1.7
AX = (-P, 0.0, P)
wheelset("df4_bogie_wheelset", R, "red")
f = Obj()
for s in (-1, 1):
    X = lambda a, b: (min(s*a, s*b), max(s*a, s*b))
    f.box("frame", *X(1.08, 1.30), 1.36, 1.62, -2.4, 2.4)                    # thick side frame (top 1.62 < skirt 1.633)
    f.box("frame", *X(1.30, 1.34), .88, 1.08, -2.0, 2.0)                      # equalizer bar through the three boxes
    for z in (-1, 1):
        f.box("sand", *X(.90, 1.22), 1.10, 1.52, *sorted((z*2.15, z*2.50)))   # big sandbox at each end
        f.cyl("pipe", [s*1.0, 1.10, z*2.42], [s*.96, .50, z*2.42], .03, 6)    # sand pipe to the tread
    f.box("frame", *X(.62, .80), 1.18, 1.50, -2.1, 2.1)                       # inner longitudinal
    for a in AX:
        f.box("box", *X(1.06, 1.30), H4-.2, H4+.2, a-.2, a+.2)                # axle box
        f.box("steel", *X(1.34, 1.35), H4-.08, H4+.08, a-.08, a+.08)          # bolted cap
        for dz in (-1, 1):
            f.box("frame", *X(1.06, 1.28), .98, 1.08, *sorted((a+dz*.19, a+dz*.47)))    # spring seat
            f.cyl("cover", [s*1.17, 1.08, a+dz*.33], [s*1.17, 1.24, a+dz*.33], .13, 12)  # spring cover
            coil(f, s, 1.17, 1.24, 1.36, a+dz*.33, .11)                       # big coil spring, both sides of the box
        f.cyl("motor", [s*.12, H4, a], [s*.78, H4, a], .32, 12)                 # traction motor
        f.cyl("frame", [s*.60, H4, a], [s*.82, H4, a], .36, 12)                 # gear case
        brake(f, s, X, a, R, H4, 1.36, "frame")
    for z0 in (-P/2, P/2):
        f.cyl("pipe", [s*.80, 1.28, z0], [s*1.08, 1.28, z0], .05, 8)          # lateral damper
        f.cyl("rubber", [s*.80, 1.28, z0], [s*.90, 1.28, z0], .065, 8)
        f.cyl("rubber", [s*.78, 1.50, z0], [s*.78, 1.62, z0], .13, 10)        # side bearer
    f.cyl("pipe", [s*.5, 1.38, -2.2], [s*.5, 1.38, 2.2], .035, 6)             # air pipe
f.box("frame", -1.12, 1.12, 1.20, 1.46, -1.05, -.65)                            # transoms
f.box("frame", -1.12, 1.12, 1.20, 1.46, .65, 1.05)
f.box("frame", -.6, .6, 1.46, 1.56, -.22, .22)                                  # centre pivot saddle
f.cyl("rubber", [0, 1.46, 0], [0, 1.60, 0], .2, 12)
for z in (-1, 1):
    f.box("frame", -1.12, 1.12, 1.30, 1.52, *sorted((z*1.98, z*2.12)))        # end beams
f.write("df4_bogie_frame", COLORS)

# ---- Coach (202/206 type): H-shaped charcoal frame, nested bolster coils, axle-box springs, tread brakes ----
R, H2, P = .55, .904, 1.3
AX = (-P, P)
wheelset("yw22c_bogie_wheelset", R, "web")

def coach_frame(name, drive):
    f = Obj()
    for s in (-1, 1):
        X = lambda a, b: (min(s*a, s*b), max(s*a, s*b))
        f.box("dark", *X(1.08, 1.24), 1.18, 1.30, -1.8, 1.8)                    # H side beam (top 1.30 < hem 1.32)
        f.box("dark", *X(1.08, 1.24), .64, 1.18, -.12, .12)                      # hanger down to the spring plank
        for a in AX:
            f.box("dbox", *X(1.06, 1.28), H2-.17, H2+.17, a-.17, a+.17)         # axle box
            f.box("steel", *X(1.28, 1.31), H2-.07, H2+.07, a-.07, a+.07)
            f.cyl("dspring", [s*1.17, H2+.17, a], [s*1.17, 1.18, a], .09, 10)    # axle-box spring (rings)
            coil(f, s, 1.17, H2+.17, 1.18, a, .105, 3)
            brake(f, s, X, a, R, H2, 1.26, "dark")
        f.cyl("dspring", [s*.6, .74, 0], [s*.6, 1.0, 0], .17, 14)               # nested coils: outer
        coil(f, s, .6, .74, 1.0, 0, .2, 4)
        f.cyl("dspring", [s*.6, .74, 0], [s*.6, 1.18, 0], .1, 10)                # inner
        coil(f, s, .6, 1.0, 1.18, 0, .12, 3)
        f.cyl("rubber", [s*.9, .80, .25], [s*.9, 1.18, .25], .05, 8)             # hydraulic damper
        f.cyl("rubber", [s*.9, 1.18, -.25], [s*.9, 1.28, -.25], .08, 8)          # side bearer
    f.box("dark", -1.16, 1.16, .64, .74, -.25, .25)                              # spring plank (H cross beam)
    f.box("dark", -1.06, 1.06, 1.18, 1.30, -.3, .3)                              # bolster
    for z in (-1, 1):
        f.cyl("pipe", [-1.0, H2+.1, z*(P - R - .02)], [1.0, H2+.1, z*(P - R - .02)], .03, 6)   # brake beam
    if drive:                                                                    # generator belt drive on the +x side
        gz, gy, ax = .55, .80, P
        f.box("dark", 1.08, 1.24, .80, 1.18, gz-.1, gz+.1)                       # bracket
        f.cyl("gear", [1.04, gy, gz], [1.30, gy, gz], .13, 12)                    # generator
        f.cyl("gear", [1.315, gy, gz], [1.35, gy, gz], .14, 12)                   # generator pulley
        f.cyl("gear", [1.315, H2, ax], [1.35, H2, ax], .24, 16)                   # axle pulley
        for d in (-1, 1):                                                        # belt: two tangent runs
            bar(f, "rubber", (gy + d*.14, gz), (H2 + d*.24, ax), .04, 1.325, 1.345)
        f.box("gear", 1.10, 1.30, .64, .78, gz-.2, gz+.2)                        # gearbox / mounting plate
    f.write(name, COLORS)

coach_frame("yw22c_bogie_frame", False)
coach_frame("yw22c_drive_bogie_frame", True)
