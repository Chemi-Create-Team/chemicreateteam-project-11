"""Export the DF4B's Blockbench sources (tools/models/df4/*.bbmodel) to the game's OBJ block models.

Every top-level group of a .bbmodel is one block cell: its pivot is the cell's corner, its mesh elements are the cell's
geometry. The group becomes assets/platform_doors/models/block/stock/<group>.obj/.mtl (units: blocks, cell corner = 0,0,0,
the block's local frame, v flipped like the bogie OBJs), and the model JSON that blockstates use:
  <group>.json  - the OBJ model, or a neoforge:composite of it and <group>_detail.json (hand-written JSON details from
                  tools/generate_df4.py) when that file exists; ALIAS groups share another group's mesh.
Groups that a blockstate places with a rotation (the east-side corner blocks, the west roof shoulders) are drawn in the
world position in Blockbench and turned back here (ROT = the blockstate y of the authored cell).
Usage: python tools/bbmodel_to_obj.py [file.bbmodel ...]   (default: every file in tools/models/df4)
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / 'src/main/resources/assets/platform_doors/models/block/stock'
SOURCES = ROOT / 'tools/models/df4'
NS = 'platform_doors'
ROT = {'df4_windscreen_s': 90, 'df4_visor_s': 90, 'df4_cab_roof_edge': 270, 'df4_roof_edge': 270}
ALIAS = {'df4_radiator_roof': 'df4_roof'}   # group that provides the mesh of a block that only adds details


def turn(p, y):
    """Minecraft blockstate y rotation (clockwise from above) about the cell's vertical centre line."""
    x, z = p[0] - .5, p[2] - .5
    for _ in range(round(y / 90) % 4):
        x, z = -z, x
    return (x + .5, p[1], z + .5)


def normal(pts):
    n = [0, 0, 0]
    for i, a in enumerate(pts):
        b = pts[(i + 1) % len(pts)]
        n = [n[0] + a[1]*b[2] - a[2]*b[1], n[1] + a[2]*b[0] - a[0]*b[2], n[2] + a[0]*b[1] - a[1]*b[0]]
    k = math.sqrt(sum(c * c for c in n)) or 1
    return [c / k for c in n]


def export(group, textures, resolution):
    """OBJ text and the set of texture keys of one outliner group."""
    ox, oy, oz = group['origin']
    back = (360 - ROT.get(group['name'], 0)) % 360
    lines, used, count = [], [], [0, 0, 0]
    verts, uvs, norms = {}, {}, {}
    def idx(table, key):
        return table.setdefault(key, len(table) + 1)
    body = []
    for element in group['elements']:
        for face in element['faces'].values():
            keys = face['vertices']
            if len(keys) < 3:
                continue
            pts = [turn(((element['vertices'][k][0] - ox) / 16, (element['vertices'][k][1] - oy) / 16,
                         (element['vertices'][k][2] - oz) / 16), back) for k in keys]
            n = normal(pts)
            name = textures[face['texture']]
            if name not in used:
                used.append(name)
            refs = []
            for k, p in zip(keys, pts):
                # keep UVs a hair inside the sprite: exactly on its edge the atlas neighbour bleeds in
                u, v = (min(max(c, .03), r - .03) for c, r in zip(face['uv'][k], resolution))
                refs.append('/'.join(str(i) for i in (idx(verts, tuple(round(c, 5) for c in p)),
                                                      idx(uvs, (round(u / resolution[0], 5), round(1 - v / resolution[1], 5))),
                                                      idx(norms, tuple(round(c, 5) for c in n)))))
            body.append((name, 'f ' + ' '.join(refs)))
    out = [f'o {group["name"]}', f'mtllib {group["name"]}.mtl']
    out += ['v %.5f %.5f %.5f' % p for p in verts] + ['vt %.5f %.5f' % t for t in uvs] + ['vn %.5f %.5f %.5f' % n for n in norms]
    for name in used:
        out.append(f'usemtl {name}')
        out += [f for m, f in body if m == name]
    return '\n'.join(out) + '\n', used


def write_models(name, mesh, used):
    detail = MODELS / f'{name}_detail.json'
    textures = {k: f'{NS}:block/stock/df4_{k}' for k in used}
    textures['particle'] = f'{NS}:block/stock/df4_' + ('roof' if 'roof' in name or 'visor' in name or 'headlamp' in name else 'green')
    obj = {'parent': 'minecraft:block/block', 'loader': 'neoforge:obj', 'flip_v': True, 'render_type': 'minecraft:cutout',
           'textures': textures, 'model': f'{NS}:models/block/stock/{mesh}.obj'}
    if not detail.exists():
        (MODELS / f'{name}.json').write_text(json.dumps(obj, indent=2) + '\n')
        return
    (MODELS / f'{mesh}_mesh.json').write_text(json.dumps(obj, indent=2) + '\n')
    composite = {'parent': 'minecraft:block/block', 'loader': 'neoforge:composite', 'render_type': 'minecraft:cutout',
                 'textures': {'particle': textures['particle']},
                 'children': {'mesh': {'parent': f'{NS}:block/stock/{mesh}_mesh'}, 'detail': {'parent': f'{NS}:block/stock/{name}_detail'}}}
    (MODELS / f'{name}.json').write_text(json.dumps(composite, indent=2) + '\n')


def convert(path):
    data = json.loads(path.read_text())
    textures = [t['name'].removeprefix('df4_').removesuffix('.png') for t in data['textures']]
    elements = {e['uuid']: e for e in data['elements']}
    resolution = (data['resolution']['width'], data['resolution']['height'])
    for e in data['elements']:   # structural check against Blockbench's mesh schema
        assert e['type'] == 'mesh' and all(len(v) == 3 for v in e['vertices'].values()), e['name']
        for f in e['faces'].values():
            assert 3 <= len(f['vertices']) <= 4 and set(f['uv']) == set(f['vertices']) <= set(e['vertices']), e['name']
            assert 0 <= f['texture'] < len(textures), e['name']
    for g in data['outliner']:
        group = {'name': g['name'], 'origin': g['origin'], 'elements': [elements[c] for c in g['children'] if c in elements]}
        text, used = export(group, textures, resolution)
        (MODELS / f'{g["name"]}.obj').write_text(text)
        (MODELS / f'{g["name"]}.mtl').write_text(''.join(f'newmtl {k}\nmap_Kd #{k}\n\n' for k in used))
        # the mesh file is `<name>.obj`; a block with details gets `<name>_mesh.json` for it
        write_models(g['name'], g['name'], used)
        for alias, source in ALIAS.items():
            if source == g['name']:
                write_models(alias, source, used)
        print(f'{g["name"]}: {sum(1 for l in text.splitlines() if l.startswith("f "))} faces, textures {used}')


if __name__ == '__main__':
    for source in [Path(a) for a in sys.argv[1:]] or sorted(SOURCES.glob("*.bbmodel")):
        convert(source)
