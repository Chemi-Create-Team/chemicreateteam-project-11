"""Create tools/models/df4/df4_sides.bbmodel: the DF4B's side-wall parts as meshes with the body's tumblehome (df4_section.INSET).

The parts are still *designed* as the textured boxes of tools/generate_df4.py (louvre pilasters, window frames, door leaf ...).
Here every box face is cut at the profile's break heights and each vertex is moved inwards by inset(y), so the whole wall is one
bulged skin that keeps the box faces' UVs (louvres, windows, stripes, rails). Walls and door leaves keep their inner face where it
is (only the outer face follows the skin); the skirt family under the floor moves rigidly.
After the first run the .bbmodel is the source of truth (edit it in Blockbench, then tools/bbmodel_to_obj.py).
Usage: python tools/generate_df4_sides.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_df4 as d
from df4_section import INSET, inset
from generate_df4_bbmodel import Mesh, bbmodel, OUT, stretch

FACES = {   # outward direction and the vanilla cuboid UV convention: (u fraction, v fraction) from the unsheared point
    'north': (0, 0, -1), 'south': (0, 0, 1), 'west': (-1, 0, 0), 'east': (1, 0, 0), 'up': (0, 1, 0), 'down': (0, -1, 0)}


def skin(elements, ybase, rigid=False, zshift=0.0):
    m = Mesh()
    for e in elements:
        assert 'rotation' not in e
        (x0, y0, z0), (x1, y1, z1) = e['from'], e['to']
        dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
        cuts = sorted({y0, y1} | {b - ybase for b, _ in INSET if y0 < b - ybase < y1})

        def S(x, y, z):
            w = 1.0 if rigid else min(1.0, max(0.0, (1.0 - (z - zshift)) / 2.75))
            return (x, y, z + inset(y + ybase) * w)

        for name, spec in e['faces'].items():
            tex, (u0, v0, u1, v1) = spec['texture'][1:], spec['uv']
            def uv(x, y, z):
                a, b = {'north': ((x1 - x) / dx, (y1 - y) / dy), 'south': ((x - x0) / dx, (y1 - y) / dy),
                        'west': ((z - z0) / dz, (y1 - y) / dy), 'east': ((z1 - z) / dz, (y1 - y) / dy),
                        'up': ((x - x0) / dx, (z - z0) / dz), 'down': ((x - x0) / dx, (z1 - z) / dz)}[name]
                return (u0 + (u1 - u0) * a, v0 + (v1 - v0) * b)
            if name in ('up', 'down'):
                y = y1 if name == 'up' else y0
                quads = [[(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]]
            else:
                quads = []
                for ya, yb in zip(cuts, cuts[1:]):
                    if name in ('north', 'south'):
                        z = z0 if name == 'north' else z1
                        quads.append([(x0, ya, z), (x1, ya, z), (x1, yb, z), (x0, yb, z)])
                    else:
                        x = x0 if name == 'west' else x1
                        quads.append([(x, ya, z0), (x, ya, z1), (x, yb, z1), (x, yb, z0)])
            for q in quads:
                m.add([S(*p) for p in q], tex, uv=[uv(*p) for p in q], want=FACES[name], back=None)
    return m


WALLS = {'side': (d.sidewall, 0), 'side_number': (d.side_number, 0), 'side_depot': (d.side_depot, 0),
         'side_window': (d.side_window, 16), 'mesh_louvre': (d.mesh_louvre, 16),
         'small_window': (lambda: d.small_window(False), 16), 'small_window_l': (lambda: d.small_window(True), 16), 'cooling_intake': (d.cooling_intake, 0), 'hatch': (d.hatch, 0),
         'grille': (d.upper_louvre, 16), 'cab_window': (d.cab_window, 16), 'cab_wall': (d.plain_upper, 16)}
equipment = lambda: d.skirt(10)   # the equipment variants carry a shorter green side over the solebar; the tank etc. hang below
# 1.14 bogie_skirt: solebar 10..13px, just over the bogie frame (9.8px) and the wheel tops (10.6px), so a bogie turning on a
# curve passes under it.
SKIRTS = {'skirt': d.skirt, 'bogie_skirt': lambda: d.skirt(13), 'tank_side': equipment, 'battery_side': equipment, 'reservoir_side': equipment}


def groups():
    out = []
    for name, (make, ybase) in WALLS.items():
        out.append((f'df4_{name}', (0, 0, 0), stretch(skin(d.shifted(make()), ybase, zshift=16), ybase, 2, 40.0)))
    for name, make in SKIRTS.items():
        out.append((f'df4_{name}', (0, 0, 0), stretch(skin(make(), -16, rigid=True), -16, 2, 40.0)))
    for half, ybase in (('lower', 0), ('upper', 16)):
        for hinge in ('left', 'right'):
            out.append((f'df4_door_{half}_{hinge}', (0, 0, 0), stretch(skin(d.door_leaf(half, hinge), ybase), ybase, 2, 24.0)))
    return out


if __name__ == '__main__':
    g = groups()
    (OUT / 'df4_sides.bbmodel').write_text(json.dumps(bbmodel('df4_sides', g), separators=(',', ':')) + '\n')
    print({n: len(m.faces) for n, _, m in g})
