"""Create the Blockbench sources tools/models/df4/df4_cab_end.bbmodel and df4_roof.bbmodel (the DF4B's curved body parts).

One-off / reproducible: the meshes are parametric (plan radius, windscreen lean, roof cross-section ...). After the first run
the .bbmodel files are the source of truth: edit them in Blockbench and run tools/bbmodel_to_obj.py.
Plan view: the whole front is one superellipse arc (centre furthest forward, tangent to the side walls), the roof a faceted
cant-rail section; both share the vertex list U so nothing steps. Frame: model pixels, the north cab end. x 0..48 across the three floor columns (body -2..50), y 0 = floor top,
z 0 = front edge of the first cell (the body front is z = -2, the cab runs towards +z). Meshes are drawn in the cells where they
stand; every group's pivot is its block cell's corner.  Face winding is counter-clockwise seen from outside.
Usage: python tools/generate_df4_bbmodel.py [preview.obj]
"""
import base64
import json
import math
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from df4_section import inset, lean_at, SX, SY

ROOT = Path(__file__).resolve().parents[1]
TEXTURES = ROOT / 'src/main/resources/assets/platform_doors/textures/block/stock'
OUT = ROOT / 'tools/models/df4'


X0, X1 = -2.0, 50.0  # body width 52
FRONT = -2.0
SIDE_K = 4.0 / 5.5   # side-edge rake per px of centre lean: the windscreen corner reaches z 16 (the next cell) at the eave
A, ZD, EXP = 26.0, 14.0, 3.5   # plan arc: half width, depth of its tangent point with the side wall, superellipse exponent
U = (26.0, 25.2, 24.3, 20.4, 15.0, 1.8)   # arc vertices (distance from the centre line, side wall first); windscreen/forehead/roof share them
ROOF = {26.0: 0.0, 25.2: 1.9, 24.3: 3.0, 20.4: 4.9, 15.0: 5.7, 1.8: 6.0}   # roof section: height above the eave band at each U
RAISE = 3.0         # 1.13.0: the body is 3 px taller (75 px above the rail, 4.75 m x 3.3 m): the windscreen and eave go up by this
EAVE = 32 + RAISE   # top of the windscreen / bottom of the forehead
SKIRT = 3.0 + RAISE  # green eave band above the ceiling (y 32): the side wall's top up to the roof
CAB_HC, HOOD_HC = 9.0 + RAISE, 9.6 + RAISE
BL = 3.0   # how far the brow's front edge lies behind the furthest point: it overhangs the windscreen top (lean 4.5) by 1.5 px
BROW = tuple((d, r + RAISE) for d, r in ((0, 6.6), (1.5, 7.6), (4.5, 8.5), (9, 8.9), (18, 9.0)))   # centre-line roof rise d px behind the front edge
TILES = {'front_w': (-2, 16, -1, 24, 64), 'front_c': (16, 32, -1, 24, 64), 'front_e': (32, 50, -1, 24, 64)}   # x0, x1, y0, y1, texels


def sub(a, b): return tuple(p - q for p, q in zip(a, b))
def add(a, b): return tuple(p + q for p, q in zip(a, b))
def mul(a, k): return tuple(p * k for p in a)
def dot(a, b): return sum(p * q for p, q in zip(a, b))
def cross(a, b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def length(a): return math.sqrt(dot(a, a))
def unit(a): return mul(a, 1 / length(a))


def normal(pts):
    n = (0, 0, 0)
    for i in range(len(pts)):
        n = add(n, cross(pts[i], pts[(i + 1) % len(pts)]))
    return n   # Newell: length = 2 * area


def auto_uv(pts, fit=False):
    # 1 px = 1 texel on the face's own plane (u to the viewer's right, v down); big faces are squeezed into 16.
    n = unit(normal(pts))
    if abs(n[1]) > .85:
        r, t = (1, 0, 0), (0, 0, 1)
    else:
        r = unit(cross((0, 1, 0), n))
        t = mul(cross(n, r), -1)
    uv = [(dot(p, r), dot(p, t)) for p in pts]
    for axis in (0, 1):
        lo, hi = min(q[axis] for q in uv), max(q[axis] for q in uv)
        k = 16 / (hi - lo) if fit or hi - lo > 16 else 1
        uv = [tuple((q[a] - lo) * k if a == axis else q[a] for a in (0, 1)) for q in uv]
    return uv


class Mesh:
    def __init__(self):
        self.faces = []   # {'v': [xyz...], 'uv': [(u, v)...], 'tex': name}

    def add(self, pts, tex, uv=None, want=None, back='cab_wall', fit=False):
        """One face (3-4 points, ccw from outside; `want` flips it to face that direction). back: texture of the reverse side."""
        pts = [tuple(p) for p in pts]
        keep = [i for i, p in enumerate(pts) if length(sub(p, pts[i - 1])) > 1e-6]
        pts = [pts[i] for i in keep]
        uv = [uv[i] for i in keep] if uv else None
        if len(pts) < 3 or length(normal(pts)) < 1e-6:
            return
        if want is not None and dot(normal(pts), want) < 0:
            pts, uv = pts[::-1], uv[::-1] if uv else None
        if len(pts) == 4:
            n = unit(normal(pts))
            if abs(dot(n, sub(pts[2], pts[0]))) > 1e-3 or abs(dot(n, sub(pts[3], pts[0]))) > 1e-3:   # warped: two triangles
                for tri in ((0, 1, 2), (0, 2, 3)):
                    self.add([pts[i] for i in tri], tex, [uv[i] for i in tri] if uv else None, back=back, fit=fit)
                return
        uv = uv or auto_uv(pts, fit)
        self.faces.append({'v': pts, 'uv': uv, 'tex': tex})
        if back:
            # the inside skin sits 0.05 px behind the outer face: coplanar duplicates z-fight (cutout layers draw both sides)
            inner = [sub(p, mul(unit(normal(pts)), 0.05)) for p in pts]
            self.faces.append({'v': inner[::-1], 'uv': uv[::-1], 'tex': back})

    def poly(self, pts, tex, want=None, back=None):
        """Convex polygon as a triangle fan."""
        for i in range(1, len(pts) - 1):
            self.add([pts[0], pts[i], pts[i + 1]], tex, want=want, back=back)


# --- a quad patch with bilinear (s, t) parameters: windows are cut out of it ------------------------------------------
class Patch:
    def __init__(self, bl, tl, tr, br):   # same order as Mesh.add: ccw seen from outside
        self.bl, self.tl, self.tr, self.br = bl, tl, tr, br
        self.w, self.h = length(sub(br, bl)), length(sub(tl, bl))
        self.n = unit(normal([bl, tl, tr, br]))

    def at(self, s, t):
        # true bilinear patch: the top edge need not be parallel to the bottom edge (the elevation rings lean by different amounts)
        return tuple(self.bl[i] * (1 - s) * (1 - t) + self.br[i] * s * (1 - t) + self.tl[i] * (1 - s) * t + self.tr[i] * s * t
                     for i in range(3))

    def piece(self, mesh, s0, s1, t0, t1, tex, **kw):
        if s1 - s0 > 1e-6 and t1 - t0 > 1e-6:
            mesh.add([self.at(s0, t0), self.at(s0, t1), self.at(s1, t1), self.at(s1, t0)], tex, **kw)

    def window(self, mesh, body, g, frame=1.3, depth=.9, glass='glass', open0=False, open1=False):
        """g = (s0, s1, t0, t1) glass rectangle in parameters. A dark frame ring, then the glass set back by `depth`.
        open0/open1: the glass runs on over the s=0 / s=1 edge into the next facet (one pane wrapping round several facets)."""
        s0, s1, t0, t1 = g
        s0, s1 = (0.0 if open0 else s0), (1.0 if open1 else s1)
        fs, ft = frame / self.w, frame / self.h
        f = (0.0 if open0 else max(0, s0 - fs), 1.0 if open1 else min(1, s1 + fs), max(0, t0 - ft), min(1, t1 + ft))
        self.piece(mesh, 0, 1, 0, f[2], body)
        self.piece(mesh, 0, 1, f[3], 1, body)
        self.piece(mesh, 0, f[0], f[2], f[3], body)
        self.piece(mesh, f[1], 1, f[2], f[3], body)
        self.piece(mesh, f[0], f[1], f[2], t0, 'seal')
        self.piece(mesh, f[0], f[1], t1, f[3], 'seal')
        self.piece(mesh, f[0], s0, t0, t1, 'seal')
        self.piece(mesh, s1, f[1], t0, t1, 'seal')
        inset = lambda p: sub(p, mul(self.n, depth))
        c = [self.at(s0, t0), self.at(s0, t1), self.at(s1, t1), self.at(s1, t0)]
        mid = self.at((s0 + s1) / 2, (t0 + t1) / 2)
        for i in range(4):
            if (i == 0 and open0) or (i == 2 and open1):
                continue
            a, b = c[i], c[(i + 1) % 4]
            toward = sub(mid, mul(add(a, b), .5))
            mesh.add([a, inset(a), inset(b), b], 'seal', want=toward, back=None)
        mesh.add([inset(p) for p in c], glass, want=self.n, back=glass, fit=True)


    def window_q(self, mesh, body, G, frame=1.4, depth=.9, glass='glass', open0=False, open1=False):
        """Like window(), but the glass is any quad G = [bl, tl, tr, br] of (s, t) (slanted side, sloping top). open0/open1:
        the glass runs over the s=0 / s=1 edge into the next facet (its side there must sit on that edge)."""
        q = lambda st: self.at(*st)
        fs, ft = frame / self.w, frame / self.h
        (s0b, t0), (s0t, tL), (s1t, tR), (s1b, _) = G
        F0b, F0t = (s0b, s0t) if open0 else (max(0, s0b - fs), max(0, s0t - fs))
        F1b, F1t = (s1b, s1t) if open1 else (min(1, s1b + fs), min(1, s1t + fs))
        fb = max(0, t0 - ft)
        top = lambda s_: min(1, tL + (tR - tL) * (s_ - s0t) / (s1t - s0t) + ft)   # frame top line, extended across the facet
        def quad(pts, tex, **kw):
            mesh.add([q(p) for p in pts], tex, **kw)
        quad([(0, 0), (0, fb), (1, fb), (1, 0)], body)
        quad([(0, top(0)), (0, 1), (1, 1), (1, top(1))], body)
        if not open0:
            quad([(0, fb), (0, top(0)), (F0t, top(F0t)), (F0b, fb)], body)
            quad([(F0b, fb), (F0t, top(F0t)), (s0t, tL), (s0b, t0)], 'seal')
        if not open1:
            quad([(F1b, fb), (F1t, top(F1t)), (1, top(1)), (1, fb)], body)
            quad([(s1b, t0), (s1t, tR), (F1t, top(F1t)), (F1b, fb)], 'seal')
        quad([(F0b, fb), (s0b, t0), (s1b, t0), (F1b, fb)], 'seal')
        quad([(s0t, tL), (F0t, top(F0t)), (F1t, top(F1t)), (s1t, tR)], 'seal')
        inset = lambda p: sub(p, mul(self.n, depth))
        c = [q(p) for p in G]
        mid = self.at(sum(p[0] for p in G) / 4, sum(p[1] for p in G) / 4)
        for i in range(4):
            if (i == 0 and open0) or (i == 2 and open1):
                continue
            a, b = c[i], c[(i + 1) % 4]
            mesh.add([a, inset(a), inset(b), b], 'seal', want=sub(mid, mul(add(a, b), .5)), back=None)
        mesh.add([inset(p) for p in c], glass, want=self.n, back=glass, fit=True)


# --- plan geometry --------------------------------------------------------------------------------------------------------
def h(u, exp=EXP):
    """0 at the centre line .. 1 at the side wall: how far back the arc lies, as a fraction of its depth."""
    return 1 - (1 - (min(abs(u), A) / A) ** exp) ** (1 / exp)


def plan(y, us=U, back=24.0, lean=None, extra=None, exp=EXP):
    """Plan (x, z) at height y, side wall back point first. The centre leans back by lean_at(y) (the elevation profile) but the
    tangent point with the side wall rakes back by SIDE_K of it (the cab corner leans in the side view), so the front curvature fades into the sides. The half width follows the side
    tumblehome inset(y), so the arc meets the bulged side skin at every height. extra: (u, z) notch point appended to each half."""
    L = lean_at(y) if lean is None else lean
    k = (26.0 - inset(y)) / 26.0
    S = SIDE_K * lean_at(y)   # the side tangent point rakes back too (side-view photo), capped so it stays in the end cell
    half = [(24 - u * k, FRONT + L + (ZD + S - L) * h(u, exp)) for u in us] + ([(24 - extra[0] * k, extra[1])] if extra else [])
    return [(24 - 26 * k, back)] + half + [(48 - x, z) for x, z in reversed(half)] + [(24 + 26 * k, back)]


def ring(pts, y, lean=0.0):
    return [(x, y, z + lean) for x, z in pts]


def strip(mesh, lo, hi, tex, **kw):
    for j in range(len(lo) - 1):
        mesh.add([lo[j], hi[j], hi[j + 1], lo[j + 1]], tex, **kw)


def patches(lo, hi):
    return [Patch(lo[j], hi[j], hi[j + 1], lo[j + 1]) for j in range(len(lo) - 1)]


def triangulate(pts):
    """Ear clipping of a simple polygon given as (x, z) points; index triples."""
    idx = list(range(len(pts)))
    cr = lambda a, b, c: (pts[b][0]-pts[a][0])*(pts[c][1]-pts[a][1]) - (pts[b][1]-pts[a][1])*(pts[c][0]-pts[a][0])
    if sum(cr(0, i, i + 1) for i in range(1, len(pts) - 1)) < 0:
        idx.reverse()
    tris = []
    while len(idx) > 3:
        for i in range(len(idx)):
            a, b, c = idx[i - 1], idx[i], idx[(i + 1) % len(idx)]
            if cr(a, b, c) <= 1e-9 or any(o not in (a, b, c) and cr(a, b, o) > 1e-9 and cr(b, c, o) > 1e-9 and cr(c, a, o) > 1e-9
                                         for o in idx):
                continue
            tris.append((a, b, c))
            idx.remove(b)
            break
        else:
            raise ValueError('cannot triangulate')
    return tris + [tuple(idx)]


def cap(mesh, pts, y, tex, up, lean=0.0):
    for tri in triangulate(pts):
        mesh.add([(pts[i][0], y, pts[i][1] + lean) for i in tri], tex, want=(0, 1 if up else -1, 0), back=None)


def volume(mesh, plan, levels, tex, top=None, bottom=None):
    """A closed block: the plan polygon (open at the back, which is hidden) swept through levels [(y, lean)]."""
    P = plan if callable(plan) else (lambda y: plan)
    for (y0, l0), (y1, l1) in zip(levels, levels[1:]):
        lo, hi = ring(P(y0), y0, l0), ring(P(y1), y1, l1)
        for j in range(len(lo) - 1):
            t = tex(j) if callable(tex) else tex
            mesh.add([lo[j], hi[j], hi[j + 1], lo[j + 1]], t, back=None)
    if top:
        cap(mesh, P(levels[-1][0]), levels[-1][0], top, True, levels[-1][1])
    if bottom:
        cap(mesh, P(levels[0][0]), levels[0][0], bottom, False, levels[0][1])




BACK = 24


def tile_uv(tile, p):
    x0, x1, y0, y1, _ = TILES[tile]
    return ((p[0] - x0) / (x1 - x0) * 16, (y1 - p[1]) / (y1 - y0) * 16)


LOWER_RINGS = (0, 4.5, 9, 16)   # elevation rings of the lower cab: recede to the lower band, furthest forward at y 9, lean back


def lower_cab(m):
    """y 0..16: the arc as 7 facets per half, swept through the elevation rings. The mint swoosh, emblem and lamp panels are
    painted on three tiles by world x and y (the elevation only moves z), so they follow the curved skin."""
    us = U[:5] + (8.0,) + U[5:]
    for y0, y1 in zip(LOWER_RINGS, LOWER_RINGS[1:]):
        pts = plan(y0, us=us, back=16.0)
        lo, hi = ring(pts, y0), ring(plan(y1, us=us, back=16.0), y1)
        for j in range(len(pts) - 1):
            quad = [lo[j], hi[j], hi[j + 1], lo[j + 1]]
            xm = (pts[j][0] + pts[j + 1][0]) / 2
            if j in (0, len(pts) - 2):
                m.add(quad, 'green')
            else:
                tile = 'front_w' if xm < 16 else 'front_c' if xm < 32 else 'front_e'
                m.add(quad, tile, uv=[tile_uv(tile, p) for p in quad])


def windscreen(m):
    """y 16..32: the plan shifts back with the lean. Side pane, corner pane, two big panes (one facet each), a 3.6 px centre pillar."""
    r16, r20, r32 = (ring(plan(y), y) for y in (16, 22.5, EAVE))   # r20: the glass sill (22.5); r32: the windscreen top
    sill = patches(r16, r20)                 # sill strip under the panes: painted with the front tiles (the swoosh's ends)
    for j, p in enumerate(sill):
        quad = [p.bl, p.tl, p.tr, p.br]
        if j in (0, len(sill) - 1):
            m.add(quad, 'green')
        else:                                # split at the tile seams x = 16 / 32 (the rings here have no vertex there)
            xa, xb = p.bl[0], p.br[0]
            cuts = [0.0] + sorted((c - xa) / (xb - xa) for c in (16.0, 32.0) if min(xa, xb) < c < max(xa, xb)) + [1.0]
            for s0, s1 in zip(cuts, cuts[1:]):
                q = [p.at(s0, 0), p.at(s0, 1), p.at(s1, 1), p.at(s1, 0)]
                xm = (q[0][0] + q[3][0]) / 2
                tile = 'front_w' if xm < 16 else 'front_c' if xm < 32 else 'front_e'
                m.add(q, tile, uv=[tile_uv(tile, v) for v in q])
    ext = plan(16, us=U[:5] + (8.0,) + U[5:])    # the lower cab's top edge has the extra vertex at u = 8: close the sliver to the chord
    for tri in ((5, 6, 7), (8, 9, 10)):
        m.add([(ext[i][0], 16, ext[i][1]) for i in tri], 'green', want=(0, 1, 0), back=None)
    lo, hi = r20, r32                        # the panes lean with the upper part of the elevation profile
    n = len(lo) - 1
    # One pane per side on the flat of the front (photo): framed at the 9 px centre pillar (u 4.5) and before the corner, its
    # outer side leaning in (u 21.4 at the sill, 19.8 at the top) and its top dipping towards the corner. Corner facets stay green.
    UI, UOB, UOT, TB, TTI, TTO = 4.5, 21.4, 19.8, .07, .93, .87
    tt = lambda u: TTI + (TTO - TTI) * (u - UI) / (UOB - UI)
    for j, p in enumerate(patches(lo, hi)):
        k = min(j, n - 1 - j)             # mirror-symmetric role: 0 side, 1..2 narrow, 3..5 the pane, 6 pillar
        right = j > n - 1 - j             # s runs outward on the right half, inward on the left
        if 3 <= k <= 5:
            ua, ub = U[k - 1], U[k]                                    # u at the facet's outer / inner end
            su = (lambda u: (ua - u) / (ua - ub)) if not right else (lambda u: 1 - (ua - u) / (ua - ub))
            uo_b, uo_t = min(UOB, ua), min(UOT, ua)                    # outer side of the glass on this facet
            ui = max(UI, ub)                                           # inner side
            ends = [(su(uo_b), su(uo_t), uo_t), (su(ui), su(ui), ui)]  # (s at sill, s at top, u at top) for outer, inner
            if right:
                ends.reverse()
            (sa_b, sa_t, ua_), (sb_b, sb_t, ub_) = ends
            G = [(sa_b, TB), (sa_t, tt(ua_)), (sb_t, tt(ub_)), (sb_b, TB)]
            outer_open, inner_open = k != 3, k != 5
            o0, o1 = (outer_open, inner_open) if not right else (inner_open, outer_open)
            p.window_q(m, 'green', G, glass='wiper' if k == 5 else 'glass', open0=o0, open1=o1)
        else:
            p.piece(m, 0, 1, 0, 1, 'green')


def roof_rise(x, hc):
    """Roof height above the ceiling at x: the eave band, then the faceted cant rail, then the crown."""
    u = min(abs(x - 24) * 26.0 / 24.0, A)
    ks = sorted(ROOF)[::-1]    # side first
    for a, b in zip(ks, ks[1:]):
        if u >= b:
            y = ROOF[a] + (ROOF[b] - ROOF[a]) * (a - u) / (a - b)
            break
    else:
        y = ROOF[ks[-1]]
    return SKIRT + y * (hc - SKIRT) / 6.0


def brow(d):
    for (d0, h0), (d1, h1) in zip(BROW, BROW[1:]):
        if d <= d1:
            return h0 + (h1 - h0) * max(0, d - d0) / (d1 - d0)
    return BROW[-1][1]


def roof_front(m, headlamp=False):
    """y 32..: green forehead leaning back, the brow overhanging it (the overhang fades out at the sides), then the roof sinking
    to the front. The roof rings run from the arc to the straight line z = 16 where the next roof block starts."""
    f0, f1 = plan(EAVE), plan(EAVE + 3)
    eave = ring(plan(EAVE + 3, lean=BL), 32 + SKIRT)
    strip(m, ring(f0, EAVE), ring(f1, EAVE + 3), 'light_green')
    cap(m, plan(32), 32, 'cab_wall', False)            # the cab ceiling (the windscreen's top runs on above it outside)
    strip(m, ring(f1, EAVE + 3)[::-1], eave[::-1], 'roof', want=(0, -1, 0), back=None)   # brow underside
    pts = plan(EAVE + 3, lean=BL)
    rings = (0, .083, .25, .5, 1.0)
    def top(j, f):
        x, z = pts[j]
        w = 1 - h(x - 24)
        sink = (brow(f * 18) - SKIRT) / (CAB_HC - SKIRT)
        return (x, 32 + SKIRT + (roof_rise(x, CAB_HC) - SKIRT) * (w * sink + 1 - w), z + f * (16 - z))
    for j in range(1, len(pts) - 2):
        m.add([eave[j], top(j, 0), top(j + 1, 0), eave[j + 1]], 'roof', back=None)
        for f0_, f1_ in zip(rings, rings[1:]):
            m.add([top(j, f0_), top(j, f1_), top(j + 1, f1_), top(j + 1, f0_)], 'roof', want=(0, 1, 0), back=None)
    if headlamp:
        lamp(m)


def prism(m, section, z0, z1, tex, caps=True):
    """Extrusion of a convex (x, y) section along z (a cylinder or bar); ccw section seen from +z."""
    n = len(section)
    for j in range(n):
        (xa, ya), (xb, yb) = section[j], section[(j + 1) % n]
        m.add([(xa, ya, z0), (xa, ya, z1), (xb, yb, z1), (xb, yb, z0)], tex, want=(ya - yb, xb - xa, 0) if False else None, back=None)


def lamp(m):
    """Cylindrical (12-gon) headlamp housing on its base, its lens flush with the brow."""
    cx, cy = 24.0, 32 + 9.4 + RAISE
    ring12 = lambda ap, z: [(cx + ap / math.cos(math.radians(15)) * math.cos(math.radians(15 + 30 * k)),
                             cy + ap / math.cos(math.radians(15)) * math.sin(math.radians(15 + 30 * k)), z) for k in range(12)]
    def tube(ap, z0, z1, tex):
        a, b = ring12(ap, z0), ring12(ap, z1)
        for k in range(12):
            m.add([a[k], b[k], b[(k + 1) % 12], a[(k + 1) % 12]], tex, want=sub(mul(add(a[k], a[(k + 1) % 12]), .5), (cx, cy, z0)), back=None)
    def disc(ap, z, tex, face, uv=False):
        c = ring12(ap, z)
        for k in range(12):
            tri = [(cx, cy, z), c[k], c[(k + 1) % 12]]
            m.add(tri, tex, want=(0, 0, face), back=None,
                  uv=[(8 + (p[0] - cx) * 8 / ap * (1 if face < 0 else -1) / 1.04, 8 - (p[1] - cy) * 8 / ap / 1.04) for p in tri] if uv else None)
    tube(4.2, BL-2.4, 9.5, 'metal')
    disc(4.2, 9.5, 'metal', 1)
    tube(3.4, BL-2.8, BL-2.4, 'seal')
    disc(3.4, BL-2.8, 'lamp', -1, uv=True)
    ring_out, ring_in = ring12(4.2, BL-2.4), ring12(3.4, BL-2.4)
    for k in range(12):
        m.add([ring_out[k], ring_out[(k + 1) % 12], ring_in[(k + 1) % 12], ring_in[k]], 'metal', want=(0, 0, -1), back=None)
    # pedestal: a tapered bar down into the roof
    bx = [(19.8, 36.0 + RAISE), (28.2, 36.0 + RAISE), (28.2, cy), (19.8, cy)]
    for (xa, ya), (xb, yb), want in zip(bx, bx[1:] + bx[:1], ((0, -1, 0), (1, 0, 0), (0, 1, 0), (-1, 0, 0))):
        m.add([(xa, ya, BL-2.3), (xa, ya, 9.3), (xb, yb, 9.3), (xb, yb, BL-2.3)], 'metal', want=want, back=None)
    m.add([(19.8, 36.0 + RAISE, BL-2.3), (28.2, 36.0 + RAISE, BL-2.3), (28.2, cy, BL-2.3), (19.8, cy, BL-2.3)], 'metal', want=(0, 0, -1), back=None)


PILOT_EXP = 5.0
PU = (26.0, 25.2, 24.3, 20.4, 14.0, 5.5, 1.8)   # pilot arc vertices (the skirt's slots sit on the 14..5.5 facets)


def pilot(m):
    """Row 0 (y -16..0, the floor row): the green valance with the number plate, the grey apron and the red skirt - three volumes
    that together are only 12 px (the apron and pilot are ~20% of the front height in the photos), all 52 wide."""
    val = lambda y: plan(y, us=PU, back=16.0)          # the valance continues the elevation profile below the lower band
    flat = lambda y: plan(y, us=PU, back=16.0, lean=0, exp=PILOT_EXP)   # apron and skirt: flatter front, squarer corners (photo)
    volume(m, val, [(-3.6, 0), (0, 0)], 'green', top='cast')   # the top closes the cab floor where the outer floor cubes were left out
    volume(m, flat, [(-9.8, 3.0), (-3.6, 3.0)], 'underframe', top='metal', bottom='underframe')
    # red skirt: as tall as the apron, vertical and 1 px proud of it, a continuous plate behind the coupler (photo)
    plan_ = flat
    n = len(plan_(-16)) - 1
    levels = [(-16, 2.0), (-10.4, 2.0), (-9.8, 2.6)]
    slots = [(-14.9, -14.1), (-13.5, -12.7), (-12.1, -11.3)]
    for i, ((y0, l0), (y1, l1)) in enumerate(zip(levels, levels[1:])):
        lo, hi = ring(plan_(y0), y0, l0), ring(plan_(y1), y1, l1)
        for j, p in enumerate(patches(lo, hi)):
            if i == 0 and j in (4, 5, n - 1 - 4, n - 1 - 5):   # three long slots each side, from the corner to the coupler
                t, prev = [], 0.0
                for a, b in slots:
                    t += [(prev, (a - y0) / (y1 - y0), 'plow'), ((a - y0) / (y1 - y0), (b - y0) / (y1 - y0), 'seal')]
                    prev = (b - y0) / (y1 - y0)
                for t0, t1, tex in t + [(prev, 1, 'plow')]:
                    p.piece(m, 0, 1, t0, t1, tex, back=None)
            else:
                p.piece(m, 0, 1, 0, 1, 'plow', back=None)
    for (y, l), tex, up in ((levels[0], 'plow', False), (levels[-1], 'plow', True)):
        cap(m, plan_(y), y, tex, up, l)


LAMP_U, LAMP_Y = (16.8, 23.8), (8.8, 12.6)   # marker lamp boxes at the outer ends of the front, under the V's arms (photo)


def lamp_boxes(m):
    """Raised light-metal lamp boxes facing straight ahead: a box square to the track whose face stands ~1.5 px proud of the
    curved skin and whose back is buried in it, with a dark seal panel, a round red lamp inside and a white
    lens outside on its face."""
    yc = sum(LAMP_Y) / 2
    pts = plan(yc, us=LAMP_U)
    for (pa, pb) in ((pts[1], pts[2]), (pts[-2], pts[-3])):   # (outer, inner) on the west and on the east half
        ax = (1.0 if pb[0] > pa[0] else -1.0, 0.0, 0.0)         # square to the track: the lamp faces straight ahead (photo)
        n = (0.0, 0.0, -1.0)
        L = abs(pb[0] - pa[0])
        o = (pa[0], 0.0, 0.0)
        # the skin's depth range inside the box's footprint: the face stands 1.5 px proud of its most forward point, the
        # back is buried 0.5 px behind its rearmost point
        cs_ = []
        for i in range(9):
            u = LAMP_U[1] + (LAMP_U[0] - LAMP_U[1]) * i / 8
            for y in (LAMP_Y[0], 9.0, yc, LAMP_Y[1]):
                q = plan(y, us=(u,))[1]
                cs_.append(-q[1])
        bulge, deep = max(cs_), min(cs_)
        P = lambda a, b, c: add(add(add(o, mul(ax, a)), (0.0, b, 0.0)), mul(n, c))
        front, back = bulge + 1.5, deep - 0.5
        y0, y1 = LAMP_Y
        def box(a0, a1, b0, b1, c0, c1, tex, face_tex=None):
            cs = [P(a, b, c) for a in (a0, a1) for b in (b0, b1) for c in (c0, c1)]
            idx = lambda a, b, c: cs[a * 4 + b * 2 + c]
            faces = [((0, 0, 1), (0, 1, 1), (1, 1, 1), (1, 0, 1), n, face_tex or tex),          # front
                     ((0, 0, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1), mul(ax, -1), tex),            # outer end
                     ((1, 0, 0), (1, 0, 1), (1, 1, 1), (1, 1, 0), ax, tex),                     # inner end
                     ((0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1), (0, 1, 0), tex),              # top
                     ((0, 0, 0), (0, 0, 1), (1, 0, 1), (1, 0, 0), (0, -1, 0), tex)]             # bottom
            for *corner, want, t in faces:
                m.add([idx(*c) for c in corner], t, want=want, back=None)
        box(0, L, y0, y1, back, front, 'light_metal')
        box(.5, L - .5, y0 + .5, y1 - .5, front, front + .15, 'seal')
        cx, cb, r = L * .30, yc, 1.25                           # red round lamp towards the centre line (a runs inner -> outer here: the cells mirror x)
        ring_ = [(cx + r * math.cos(math.radians(22.5 + 45 * k)), cb + r * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]
        for k in range(8):
            (a0, b0), (a1, b1) = ring_[k], ring_[(k + 1) % 8]
            m.add([P(a0, b0, front + .15), P(a0, b0, front + .55), P(a1, b1, front + .55), P(a1, b1, front + .15)], 'seal',
                  want=sub(P((a0 + a1) / 2, (b0 + b1) / 2, 0), P(cx, cb, 0)), back=None)
            m.add([P(cx, cb, front + .55), P(a0, b0, front + .55), P(a1, b1, front + .55)], 'red', want=n, back=None)
        box(L * .48, L - .9, y0 + 1.0, y1 - 1.0, front + .15, front + .4, 'lens')   # white lens towards the corner


def cuboid(m, a, b, tex, faces=None):
    """Axis-aligned box from corner a to corner b; faces: {'north': tex, ...} overrides (north = -z, the front)."""
    (x0, y0, z0), (x1, y1, z1) = a, b
    f = faces or {}
    m.add([(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)], f.get('north', tex), want=(0, 0, -1), back=None)
    m.add([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], f.get('south', tex), want=(0, 0, 1), back=None)
    m.add([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], f.get('west', tex), want=(-1, 0, 0), back=None)
    m.add([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], f.get('east', tex), want=(1, 0, 0), back=None)
    m.add([(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)], f.get('up', tex), want=(0, 1, 0), back=None)
    m.add([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], f.get('down', tex), want=(0, -1, 0), back=None)


def skin_z(x, y):
    """z of the cab front's skin at (x, y)."""
    u = abs(x - 24) * 26.0 / (26.0 - inset(y))
    return plan(y, us=(min(u, 26.0),))[1][1]


def front_details(m):
    """Small fittings on the cab front and roof, from the photos: the intake grille under the swoosh's point, a grab rail under
    each windscreen pane on two stand-offs, and a pair of air horns on the roof beside the headlamp."""
    # intake grille: a light-metal frame with three dark slats, 1 px proud of the skin
    zf = min(skin_z(x, y) for x in (19.5, 24, 28.5) for y in (4.8, 6, 7.2)) - 1.0
    cuboid(m, (19.5, 4.8, zf), (28.5, 7.2, zf + 2.5), 'light_metal')
    for y0 in (5.25, 5.85, 6.45):
        cuboid(m, (20.1, y0, zf - .12), (27.9, y0 + .35, zf + .5), 'seal')
    # grab rails under the panes (u 6..18 each side), on stand-offs back into the skin
    y0, y1 = 21.3, 21.8
    for sign in (-1, 1):
        xa, xb = sorted((24 + sign * 6.0, 24 + sign * 18.0))
        zr = min(skin_z(x, y) for x in (xa, xb, (xa + xb) / 2) for y in (y0, y1)) - 1.2
        cuboid(m, (xa, y0, zr), (xb, y1, zr + .5), 'light_metal')
        for x in (xa + .3, xb - .8):
            cuboid(m, (x, y0, zr + .5), (x + .5, y1, skin_z(x + .25, (y0 + y1) / 2) + .4), 'light_metal')
    # air horns: a short barrel with a wider bell facing forward, on a block, each side of the headlamp pedestal
    base = 32 + SKIRT + (CAB_HC - SKIRT) * .92 + 1.0         # just under the roof skin there (the brow has nearly risen to the crown)
    for cx in (15.0, 33.0):
        cuboid(m, (cx - 1.0, base - 2.5, 9.0), (cx + 1.0, base + .8, 13.0), 'metal')
        cy = base + 1.6
        oct_ = lambda r: [(cx + r * math.cos(math.radians(22.5 + 45 * k)), cy + r * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]
        prism(m, oct_(.65), 8.0, 13.5, 'metal')
        prism(m, oct_(1.1), 7.0, 8.0, 'metal')
        for k in range(8):
            (a0, b0), (a1, b1) = oct_(.8)[k], oct_(.8)[(k + 1) % 8]
            m.add([(cx, cy, 7.0), (a0, b0, 7.0), (a1, b1, 7.0)], 'seal', want=(0, 0, -1), back=None)


def cab_end():
    m = Mesh()
    lower_cab(m)
    lamp_boxes(m)
    front_details(m)
    windscreen(m)
    roof_front(m, headlamp=True)
    return m



# --- roof sections: cross-section extruded along z ---------------------------------------------------------------------------
def roof_piece(hc, x0, x1, z0, z1):
    """Cant-rail section from the side skin: the eave band continues the side tumblehome (inset(32) -> inset(EAVE) -> inset(32 + SKIRT)), so the
    shoulder meets the wall top and the front arc without a step."""
    m = Mesh()
    k = 24.0 / 26.0                     # half width at the eave top over the full 26: the arc vertices U scale with it
    e32, e35, e38 = X0 + inset(32), X0 + inset(EAVE), X0 + inset(32 + SKIRT)
    edge = x0 == X0
    xs = sorted({e38 if edge else x0, x1} | {round(x, 6) for u in U for x in (24 - u * k, 24 + u * k) if x0 < x < x1 and x > e38 - 1e-9})
    top = [(x, 32 + roof_rise(x, hc)) for x in xs]
    xa = e32 if edge else x0
    if edge:
        m.add([(e32, 32, z0), (e32, 32, z1), (e35, EAVE, z1), (e35, EAVE, z0)], 'light_green', want=(-1, 0, 0))
        m.add([(e35, EAVE, z0), (e35, EAVE, z1), (e38, 32 + SKIRT, z1), (e38, 32 + SKIRT, z0)], 'light_green', want=(-1, 0, 0))
    for (xa_, ya), (xb, yb) in zip(top, top[1:]):
        m.add([(xa_, ya, z0), (xa_, ya, z1), (xb, yb, z1), (xb, yb, z0)], 'roof', want=(0, 1, 0), back=None)
    m.add([(xa, 32, z0), (x1, 32, z0), (x1, 32, z1), (xa, 32, z1)], 'cab_wall', want=(0, -1, 0), back=None)
    section = [(xa, 32)] + top + [(x1, 32)]
    for z, want in ((z0, -1), (z1, 1)):
        for i in range(1, len(section) - 1):
            m.add([(p[0], p[1], z) for p in (section[0], section[i], section[i + 1])], 'roof', want=(0, 0, want), back=None)
    return m

def cab_roof():
    return [('df4_cab_roof_edge', (0, 32, 16), roof_piece(CAB_HC, X0, 16, 16, 32)),
            ('df4_cab_roof', (16, 32, 16), roof_piece(CAB_HC, 16, 32, 16, 32)),
            ('df4_roof_edge', (0, 32, 64), roof_piece(HOOD_HC, X0, 16, 64, 80)),
            ('df4_roof', (16, 32, 64), roof_piece(HOOD_HC, 16, 32, 64, 80))]


# --- cells ------------------------------------------------------------------------------------------------------------
def clip(face, axis, value, keep_low):
    pts, uv, out = face['v'], face['uv'], ([], [])
    inside = lambda p: p[axis] <= value + 1e-9 if keep_low else p[axis] >= value - 1e-9
    for i, (p, q) in enumerate(zip(pts, uv)):
        p2, q2 = pts[(i + 1) % len(pts)], uv[(i + 1) % len(pts)]
        if inside(p):
            out[0].append(p); out[1].append(q)
        if inside(p) != inside(p2):
            k = (value - p[axis]) / (p2[axis] - p[axis])
            out[0].append(tuple(a + (b - a) * k for a, b in zip(p, p2)))
            out[1].append(tuple(a + (b - a) * k for a, b in zip(q, q2)))
    return {'v': out[0], 'uv': out[1], 'tex': face['tex']} if len(out[0]) >= 3 else None


def to_cell(mesh, col, row):
    """The part of the mesh that belongs to the block cell (col 0..2, row 2..4 above the floor row); the edge cells run on outwards."""
    box = [(None if col == 0 else 16 * col, None if col == 2 else 16 * col + 16),
           (16 * (row - 2), None if row == 4 else 16 * (row - 1)), (None, 16)]
    out = Mesh()
    for face in mesh.faces:
        for axis, (lo, hi) in enumerate(box):
            for value, keep_low in ((lo, False), (hi, True)):
                if face and value is not None:
                    face = clip(face, axis, value, keep_low)
        if face and length(normal(face['v'])) > 1e-4:
            v, uv = face['v'], face['uv']
            if len(v) > 4:      # fan: Blockbench faces stay triangles and quads
                for i in range(1, len(v) - 1):
                    out.faces.append({'v': [v[0], v[i], v[i + 1]], 'uv': [uv[0], uv[i], uv[i + 1]], 'tex': face['tex']})
            else:
                out.faces.append(face)
    return out


CELLS = {(0, 2): 'df4_desk', (1, 2): 'df4_nose', (2, 2): 'df4_marker_panel', (0, 3): 'df4_windscreen', (1, 3): 'df4_windscreen_center',
         (2, 3): 'df4_windscreen_s', (0, 4): 'df4_visor', (1, 4): 'df4_headlamp', (2, 4): 'df4_visor_s'}


def cab_groups():
    whole = cab_end()
    groups = [(name, (16 * c, 16 * (r - 2), 0), to_cell(whole, c, r)) for (c, r), name in CELLS.items()]
    pil = Mesh()
    pilot(pil)
    return groups + [('df4_pilot', (16, -16, 0), pil)]


# 1.13.5: the body above the floor is stretched upwards so the DF4B stands as tall as the YW22C (about 84px above the rail
# instead of 75px); 1.13.6: it is widened by the same ratio (52px -> 61.5px), so the loco is the photo-matched design scaled by SY
# in height and width. The design above is kept as it is and only the finished meshes are scaled: heights above the floor
# (the floor row, y < 0, keeps its height) and every across-the-train coordinate about the centre line. The length and the
# block cells do not change, so a cell's model reaches further up and out.


def stretch(mesh, ybase=0.0, axis=0, centre=24.0):
    """Mesh scaled by SY: heights (local y, ybase above the floor top) above the floor, and coordinate `axis` about `centre`
    (the train's centre line in this mesh's frame: x 24 for the cab and roof meshes, z 40 for the side walls and skirts in
    their wall cell, z 24 for the door leaves in their floor cell)."""
    out = Mesh()
    f = lambda y: (max(y + ybase, 0.0) * SY + min(y + ybase, 0.0)) - ybase
    def g(p):
        q = [p[0], f(p[1]), p[2]]
        q[axis] = centre + (p[axis] - centre) * SX
        return tuple(q)
    out.faces = [{**face, 'v': [g(p) for p in face['v']]} for face in mesh.faces]
    return out


# --- Blockbench file --------------------------------------------------------------------------------------------------
def bbmodel(name, groups):
    textures, tex_id, elements, outliner, uid = [], {}, [], [], lambda: str(uuid.uuid4())
    for gname, origin, mesh in groups:
        verts, vkey, faces = {}, {}, {}
        for i, f in enumerate(mesh.faces):
            keys = []
            for p in f['v']:
                c = tuple(round(a, 4) for a in p)
                if c not in vkey:
                    vkey[c] = f'{len(vkey):04x}'
                    verts[vkey[c]] = list(c)
                keys.append(vkey[c])
            if f['tex'] not in tex_id:
                tex_id[f['tex']] = len(textures)
                png = (TEXTURES / f"df4_{f['tex']}.png").read_bytes()
                textures.append({'path': '', 'name': f"df4_{f['tex']}.png", 'folder': '', 'namespace': '', 'id': str(len(textures)),
                                 'particle': False, 'render_mode': 'default', 'render_sides': 'auto', 'frame_time': 1,
                                 'frame_order_type': 'loop', 'frame_order': '', 'frame_interpolate': False, 'visible': True,
                                 'internal': True, 'saved': True, 'uuid': uid(),
                                 'relative_path': '../../../src/main/resources/assets/platform_doors/textures/block/stock/'
                                                  + f"df4_{f['tex']}.png",
                                 'source': 'data:image/png;base64,' + base64.b64encode(png).decode()})
            faces[f'f{i:04x}'] = {'uv': {k: [round(q[0], 3), round(q[1], 3)] for k, q in zip(keys, f['uv'])},
                                  'vertices': keys, 'texture': tex_id[f['tex']]}
        eid = uid()
        elements.append({'name': gname + '_mesh', 'color': 0, 'origin': [0, 0, 0], 'rotation': [0, 0, 0], 'export': True,
                         'visibility': True, 'locked': False, 'render_order': 'default', 'allow_mirror_modeling': True,
                         'vertices': verts, 'faces': faces, 'type': 'mesh', 'uuid': eid})
        outliner.append({'name': gname, 'origin': list(origin), 'color': 0, 'uuid': uid(), 'export': True, 'mirror_uv': False,
                         'isOpen': False, 'locked': False, 'visibility': True, 'autouv': 0, 'children': [eid]})
    return {'meta': {'format_version': '4.10', 'model_format': 'free', 'box_uv': False}, 'name': name, 'model_identifier': '',
            'visible_box': [1, 1, 0], 'variable_placeholders': '', 'variable_placeholder_buttons': [], 'timeline_setups': [],
            'unhandled_marker_colors': [], 'resolution': {'width': 16, 'height': 16}, 'elements': elements,
            'outliner': outliner, 'textures': textures}


def preview(path, groups):
    """Global-frame OBJ with one flat colour per texture (for a quick Blender look); not used by the game."""
    from PIL import Image
    lines, mats, n = [], {}, 0
    for _, _, mesh in groups:
        for f in mesh.faces:
            if f['tex'] not in mats:
                px = list(Image.open(TEXTURES / f"df4_{f['tex']}.png").convert('RGB').getdata())
                mats[f['tex']] = [sum(c[i] for c in px) / len(px) / 255 for i in range(3)]
            lines.append(f"usemtl {f['tex']}")
            lines += [f'v {p[0]/16:.5f} {p[1]/16:.5f} {p[2]/16:.5f}' for p in f['v']]
            lines.append('f ' + ' '.join(str(n + i + 1) for i in range(len(f['v']))))
            n += len(f['v'])
    mtl = ''.join(f'newmtl {k}\nKd {c[0]:.3f} {c[1]:.3f} {c[2]:.3f}\n' for k, c in mats.items())
    Path(path).write_text('mtllib preview.mtl\n' + '\n'.join(lines) + '\n')
    Path(path).with_name('preview.mtl').write_text(mtl)


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    cab, roof = [[(n, o, stretch(m)) for n, o, m in g] for g in (cab_groups(), cab_roof())]
    for name, groups in (('df4_cab_end', cab), ('df4_roof', roof)):
        (OUT / f'{name}.bbmodel').write_text(json.dumps(bbmodel(name, groups), separators=(',', ':')) + '\n')
        print(name, {g: len(m.faces) for g, _, m in groups})
    if len(sys.argv) > 1:
        preview(sys.argv[1], cab + roof)

