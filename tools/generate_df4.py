"""Generate the DF4B body kit. All coordinates are model pixels; the local nose points north."""
from pathlib import Path
import json
import math
import random
import struct
import zlib
import sys

BASE = Path(__file__).resolve().parents[1] / 'src/main/resources/assets/platform_doors'
ART = BASE / 'textures/block/stock'
MODELS = BASE / 'models/block/stock'
ART.mkdir(parents=True, exist_ok=True)
MODELS.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(Path(__file__).resolve().parent))
from df4_section import SY
DIRECTIONS = ('north', 'south', 'east', 'west', 'up', 'down')
CAP = 15.2   # top line of the cab side windows (design y in the upper row): the body is light green above it (1.15.0)


def rgba(value):
    if len(value) == 6:
        value += 'ff'
    return tuple(bytes.fromhex(value))


def dot(canvas, x, y, value):
    canvas[y][x] = rgba(value)


def line(canvas, x1, y1, x2, y2, value):
    steps = max(abs(x2 - x1), abs(y2 - y1), 1)
    for i in range(steps + 1):
        dot(canvas, round(x1 + (x2 - x1) * i / steps), round(y1 + (y2 - y1) * i / steps), value)


def rect(canvas, x1, y1, x2, y2, value):
    for y in range(y1, y2 + 1):
        line(canvas, x1, y, x2, y, value)


def art(name, color, grain=0):
    rng = random.Random(name)
    base = rgba(color)
    pixels = []
    for y in range(16):
        row = []
        for x in range(16):
            d = rng.choice([-grain, 0, 0, 0, grain])
            row.append((*[min(255, max(0, n + d)) for n in base[:3]], base[3]))
        pixels.append(row)
    return pixels


def texture(name, canvas):
    def chunk(key, data):
        return struct.pack('>I', len(data)) + key + data + struct.pack('>I', zlib.crc32(key + data))
    data = b''.join(b'\0' + b''.join(bytes(pixel) for pixel in row) for row in canvas)
    (ART / f'df4_{name}.png').write_bytes(
        b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>2I5B', len(canvas[0]), len(canvas), 8, 6, 0, 0, 0))
        + chunk(b'IDAT', zlib.compress(data, 9)) + chunk(b'IEND', b''))


def front_tiles(emblem):
    """The curved cab front below the windscreen is a mesh; its paint is three tiles by world x (see generate_df4_bbmodel.TILES):
    the mint V swoosh (the side belt dipping to a point under the emblem), the lower mint band, and the rail emblem (the lamp boxes are meshes)."""
    tiles = {'front_w': (-2, 16, -1, 24, 64), 'front_c': (16, 32, -1, 24, 64), 'front_e': (32, 50, -1, 24, 64)}
    for name, (x0, x1, y0, y1, size) in tiles.items():
        rng = random.Random(name)
        canvas = []
        for j in range(size):
            y = y1 - (j + .5) * (y1 - y0) / size
            row = []
            for i in range(size):
                x = x0 + (i + .5) * (x1 - x0) / size
                u = abs(x - 24)
                c = '2b5c42'
                if abs(y - (9.5 + 8.2 * u / 26)) <= (1.7 + .4 * (1 - u / 26)):   # V swoosh: the side belt (16..19.4) dipping to a point under the emblem
                    c = 'a6e2c4'
                if 0 <= y <= 4.0:                             # lower mint band (carries the number plate)
                    c = 'a6e2c4'
                if 20.0 <= x <= 28.0 and 11.8 <= y <= 19.8:   # rail emblem above the V (only its cream strokes)
                    px = emblem[min(15, int((19.8 - y) / 8.0 * 16))][min(15, int((x - 20.0) / 8.0 * 16))]
                    if sum(px[:3]) > 450: c = '%02x%02x%02x' % px[:3]
                d = rng.choice([-3, 0, 0, 0, 3])
                row.append((*[min(255, max(0, n + d)) for n in rgba(c)[:3]], 255))
            canvas.append(row)
        texture(name, canvas)


def decal(name, w, h, lines, plate=None):
    """Lettering tile: the panel's green with cream CJK / ASCII text from the bitmap face of WenQuanYi Zen Hei (Sharp: crisp at
    small sizes) and an optional red plate. lines = (text, size, x, y); plate = (x0, y0, x1, y1)."""
    from PIL import Image, ImageDraw, ImageFont
    font = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
    img = Image.new('RGBA', (w, h), rgba('2b5c42'))
    base = art('panel', '2b5c42', 3)
    for y in range(h):
        for x in range(w):
            img.putpixel((x, y), base[y % 16][x % 16])
    d = ImageDraw.Draw(img)
    d.fontmode = '1'
    for text, size, x, y in lines:
        d.text((x, y), text, font=ImageFont.truetype(font, size, index=2), fill=rgba('f1ead2'))
    if plate:
        d.rectangle(plate, fill=rgba('b3261e'), outline=rgba('d9d2b8'))
        x0, y0, x1, y1 = plate
        d.line((x0 + 2, (y0 + y1) // 2, x1 - 2, (y0 + y1) // 2), fill=rgba('e8dfc2'))
    texture(name, [[tuple(img.getpixel((x, y))) for x in range(w)] for y in range(h)])


def lettering():
    # Both tiles cover a whole lower side panel (16 x 16 design px, 20.8 px tall once stretched by SY): about 2 texels per px.
    decal('number_side', 32, 42, [('东风4', 11, 2, 13), ('2110', 12, 4, 25)], plate=(21, 5, 28, 9))
    decal('depot_side', 32, 42, [('上局', 12, 4, 11), ('沪段', 12, 4, 25)])


def paint():
    colors = {'green': '2b5c42', 'light_green': '7ebea0', 'belt': 'a6e2c4',
              'roof': '7ebea0', 'roof_seam': '5f9a7c', 'seal': '222e30',
              'metal': '666d68', 'light_metal': 'b0b2a4', 'sill': '414941',
              'cab': '859186', 'cab_wall': 'a4ab97', 'red': 'a34639', 'plow': 'c8472a',
              'engine': '595950', 'cast': '3a3e39', 'pipe': '73776c', 'lens': 'f2e4a7'}
    for name, color in colors.items():
        texture(name, art(name, color, 4))
    body = art('panel', colors['green'], 3)
    line(body, 0, 0, 0, 15, '244f38')
    line(body, 1, 1, 1, 14, '387554')
    dot(body, 1, 1, '55906c')
    dot(body, 1, 14, '1f4630')
    texture('panel', body)
    # Square hood louvre: slats run across, each a light lip over a dark gap.
    grille = art('grille', '25603c', 2)
    for y in range(0, 16, 4):
        line(grille, 0, y, 15, y, '4f9468')
        line(grille, 0, y + 3, 15, y + 3, '173a25')
    texture('grille', grille)
    # Mid-grey riveted underframe plate hanging under the body down to the bogie top.
    under = art('underframe', 'bcc0b6', 3)
    line(under, 0, 0, 15, 0, 'd6d9ce')
    line(under, 0, 15, 15, 15, '8c9188')
    for x in (2, 6, 10, 14):
        dot(under, x, 7, 'd0d3c8'); dot(under, x, 8, '6d726a')
    texture('underframe', under)
    # Tall vertical louvre slats of the lower engine-room panels.
    louvre = art('louvre', '2d6640', 2)
    for x in range(0, 16, 4):
        rect(louvre, x, 0, x, 15, '173a25')
        rect(louvre, x + 1, 0, x + 1, 15, '47875e')
    texture('louvre', louvre)
    # Mesh louvre: a dark lattice of light wire diagonals (1.15.0 hood side).
    mesh = art('mesh', '1c2923', 2)
    for i in range(0, 16, 4):
        for k in range(16):
            dot(mesh, (i + k) % 16, k, '9aa89c'); dot(mesh, (i - k) % 16, k, '6f7e72')
    texture('mesh', mesh)
    # Roof walkway: dark plate with a light grating of square holes.
    walk = art('walkway', '59615a', 2)
    for y in range(0, 16, 3):
        line(walk, 0, y, 15, y, 'a4aca2')
    for x in range(1, 16, 3):
        line(walk, x, 0, x, 15, '7f877e')
    texture('walkway', walk)
    lettering()
    glass = art('glass', '00000000')
    for x, y in ((0, 2), (1, 1), (2, 0), (11, 15), (12, 14), (13, 13), (15, 11)):
        dot(glass, x, y, 'b6d3cb')
    texture('glass', glass)
    windscreen = [row[:] for row in glass]
    line(windscreen, 5, 15, 11, 7, '353f39')
    line(windscreen, 7, 12, 13, 4, '445049')
    texture('wiper', windscreen)
    lens = art('lamp', 'e9dca3', 5)
    for x in (1, 5, 9, 13):
        line(lens, x, 0, x, 15, 'e4c98b')
    rect(lens, 3, 2, 7, 4, 'faf2ce')
    texture('lamp', lens)
    emblem = art('emblem', '234d37', 3)
    # China Railway emblem: a ring open at the bottom with a rail section (head, web, foot) standing in it.
    for y in range(16):
        for x in range(16):
            d = ((x - 7.5) ** 2 + (y - 7.2) ** 2) ** .5
            if 4.9 <= d <= 7.1 and y <= 10:
                rect(emblem, x, y, x, y, 'd2dec2')
    rect(emblem, 5, 4, 10, 6, 'd2dec2')     # rail head
    rect(emblem, 7, 7, 8, 12, 'd2dec2')     # web
    rect(emblem, 4, 13, 11, 14, 'd2dec2')   # foot
    texture('emblem', emblem)
    plate = art('number', '923d2e', 3)
    rect(plate, 0, 2, 15, 2, 'c4886c')
    rect(plate, 0, 12, 15, 12, '612c24')
    digits = {'1':['010','110','010','010','111'], '9':['111','101','111','001','111'],
              '5':['111','100','111','001','111'], '8':['111','101','111','101','111'],
              '2':['111','001','111','100','111'], '0':['111','101','101','101','111']}
    for i, c in enumerate('2110'):   # 1.15.0: loco 2110, as on the cab sides
        for y, row in enumerate(digits[c]):
            for x, bit in enumerate(row):
                if bit == '1':
                    dot(plate, i * 4 + x, y + 5, 'e5d5ad')
    texture('number', plate)
    front_tiles(emblem)
    stencil = art('cab_number', colors['green'], 2)
    letters = {'D':['110','101','101','101','110'], 'F':['111','100','110','100','100'],
               '4':['101','101','111','001','001'], 'B':['110','101','110','101','110'], **digits}
    for row,word in [(2,'DF4B'), (9,'1958')]:
        for i,c in enumerate(word):
            for y,bits in enumerate(letters[c]):
                for x,bit in enumerate(bits):
                    if bit == '1': dot(stencil, 4*i+x, row+y, 'd5d8bd')
    texture('cab_number', stencil)
    gauges = art('instruments', '5a6058', 2)
    for cx in (3, 8, 13):
        rect(gauges, cx - 2, 3, cx + 2, 9, '323c39')
        rect(gauges, cx - 1, 3, cx + 1, 9, '5c675c')
        rect(gauges, cx - 2, 4, cx + 2, 8, 'd5d1b2')
        line(gauges, cx, 7, cx - 1 if cx == 8 else cx + 1, 4, '374745')
        dot(gauges, cx, 8, '6c7870')
    for x in range(1, 15, 2):
        dot(gauges, x, 12, 'a2574b' if x < 7 else '81a083')
    texture('instruments', gauges)
    switches = art('switches', 'a8a99a', 4)
    for row in (4, 10):
        for x in (2, 5, 8, 11, 14):
            rect(switches, x - 1, row, x, row + 2, '404c49')
            dot(switches, x - 1, row, 'd4d5c4')
    texture('switches', switches)
    meters = art('meters', '454f49', 2)
    for x in (0, 4, 8, 12):
        rect(meters, x, 2, x + 2, 10, 'abb2a2')
        line(meters, x + 1, 4, x + 1, 8, '49574c')
        dot(meters, x + 1, 13, 'ba6c60' if x < 8 else '79a57c')
    texture('meters', meters)
    screen = art('recorder', '303a34')
    rect(screen, 2, 3, 13, 10, '414f48')
    rect(screen, 3, 3, 11, 3, '4b5c53')
    for x in range(2, 15, 2):
        dot(screen, x, 13, 'a95746' if x == 2 else '87998b')
    texture('recorder', screen)
    fan = art('roof_fan', '72776d', 2)
    for y in range(16):
        for x in range(16):
            dx, dy = x - 7.5, y - 7.5
            r = math.hypot(dx, dy)
            if r > 7.5: continue
            if r > 6.7: c = '91958a'
            elif r > 6.0 or r < 1.8: c = '566057'
            elif y % 3 == 0: c = '737a70'
            elif (math.atan2(dy, dx) + .11 * r) % (math.pi / 3) < .58: c = '545e55'
            else: c = '373f3a'
            dot(fan, x, y, c)
    texture('roof_fan', fan)


def planar(a, b, face):
    x, y, z = a
    X, Y, Z = b
    if face in ('up', 'down'): return [0, 0, min(16, X-x), min(16, Z-z)]
    if face in ('north', 'south'): return [0, 0, min(16, X-x), min(16, Y-y)]
    return [0, 0, min(16, Z-z), min(16, Y-y)]


def box(a, b, material, *, faces=None, rotate=None):
    skin = dict.fromkeys(DIRECTIONS, material)
    if faces: skin.update(faces)
    result = {'from': list(a), 'to': list(b), 'faces': {}}
    for face, spec in skin.items():
        if not spec: continue
        name, uv = spec if isinstance(spec, tuple) else (spec, planar(a, b, face))
        result['faces'][face] = {'texture': '#' + name, 'uv': [round(v, 3) for v in uv]}
    if rotate:
        axis, angle, origin = rotate
        result['rotation'] = {'axis': axis, 'angle': angle, 'origin': list(origin)}
    return result


def stamp(name):
    return (name, [0, 0, 16, 16])


def shifted(elements):
    # Side walls stand in the cell outside the floor; the same wall is drawn 16px further along local +z.
    for e in elements:
        e['from'][2] += 16; e['to'][2] += 16
        if 'rotation' in e: e['rotation']['origin'][2] += 16
    return elements


def save(name, elements, particle='green', shift=False):
    if shift: elements = shifted(elements)
    for e in elements:  # block models may span -16..32 px; Minecraft rejects anything outside
        assert all(-16 <= v <= 32 for v in e['from'] + e['to']), (name, e['from'], e['to'])
    used = {v['texture'][1:] for e in elements for v in e['faces'].values()} | {particle}
    textures = {key: 'platform_doors:block/stock/df4_' + key for key in sorted(used)}
    textures['particle'] = '#' + particle
    model = {'parent': 'minecraft:block/block', 'render_type': 'minecraft:cutout',
             'textures': textures, 'elements': elements}
    (MODELS / f'df4_{name}.json').write_text(json.dumps(model, separators=(',', ':')) + '\n')


# ---------------------------------------------------------------------------------------------------------------------
# Shape helpers. Block models are drawn in model pixels; element rotation is limited to 22.5 / 45 degrees. The curved body (cab
# front, roofs, pilot volumes) is NOT built here: it is mesh geometry in tools/models/df4/*.bbmodel (see bbmodel_to_obj.py);
# this file only keeps the flat boxy blocks and the hand-written JSON "detail" models that ride along with the meshes.
CAB_HC, HOOD_HC = 12.0, 12.6   # crown rise above the ceiling (roof meshes: tools/generate_df4_bbmodel.py)


def rbox(c, size, axis, angle, mat, faces=None):
    # Box of the given size centred on c, turned about its own centre.
    a = [c[i] - size[i] / 2 for i in range(3)]
    b = [c[i] + size[i] / 2 for i in range(3)]
    return box(a, b, mat, faces=faces, rotate=(axis, angle, list(c)))


def octagon(cx, cy, a, b, d, mat, axis='z', faces=None):
    # Eight-sided cylinder of flat-to-flat width d running from a to b along `axis` (x or z), centred on (cx, cy) in the
    # section (for axis x, cx is the z centre). Four bars through the centre: two square-on, two at +-45 degrees.
    k = d * (math.sqrt(2) - 1)
    ax = 'z' if axis == 'z' else 'x'
    out = []
    for w, h, turn in ((d, k, 0), (k, d, 0), (d, k, 45), (d, k, -45)):
        size = (w, h, b - a) if axis == 'z' else (b - a, h, w)
        c = (cx, cy, (a + b) / 2) if axis == 'z' else ((a + b) / 2, cy, cx)
        if turn:
            out.append(rbox(c, size, ax, turn, mat, faces))
        else:
            out.append(box([c[i] - size[i] / 2 for i in range(3)], [c[i] + size[i] / 2 for i in range(3)], mat, faces=faces))
    return out


BAND = 3.4   # mint belt line: Y 16..19.4 at the window sill, as in the photo (30..37% below the roof edge)


def panel_frame(top):
    # Large equipment-room panel: a flat plate with raised pilasters either side; the area between is the panel.
    return [box((0, 0, -1.75), (16, top, 1), 'panel', faces={'south': 'cab_wall'}),
            box((0, 0, -1.95), (1.4, top, -1.75), 'panel'), box((14.6, 0, -1.95), (16, top, -1.75), 'panel')]


def sidewall():
    # Plain lower body panel (also the plain wall over a door).
    return panel_frame(16) + [box((1.4, 14.6, -1.9), (14.6, 16, -1.75), 'panel')]


def skirt(top=3):
    # Green lower body side (model y 0..16 = the floor row, one block above the rail) with a thin mint stripe, hanging to a
    # light-grey solebar 3px tall at the bottom. The equipment variants raise the green part (top = height of the solebar)
    # and hang their tank / boxes below it.
    belt = [box((0,top+5.7,14.1),(16,top+7.3,14.25),'belt')] if top + 7.3 <= 16 else []
    return [box((0,top,14.25),(16,16,16),'panel',faces={'south':'cab_wall'}), *belt,
            box((0,top-3,14.1),(16,top,16),'underframe')]


def louvre_panel(top, bottom, tex):
    # Large louvred panel in a raised frame: pilasters at both cell edges, rails above and below, one coarse slat field.
    return [box((0, 0, -1.75), (16, 16, 1), 'panel', faces={'south': 'cab_wall'}),
            box((0, 0, -1.95), (1.4, 16, -1.75), 'panel'), box((14.6, 0, -1.95), (16, 16, -1.75), 'panel'),
            box((1.4, top, -1.95), (14.6, 16, -1.75), 'panel'), box((1.4, 0, -1.95), (14.6, bottom, -1.75), 'panel'),
            box((1.4, bottom, -1.95), (14.6, top, -1.75), tex, faces={'north': (tex, [0, 0, 16, 16])})]


def cooling_intake():
    # Lower equipment-room louvre door: one large panel per cell.
    return louvre_panel(13.6, 2.4, 'louvre')


def cap():
    # The light-green band above the top line of the cab windows (design y 15.2..16 of the upper row).
    return box((0, CAP, -1.95), (16, 16, -1.75), 'light_green')


def hood_wall(openings, glazing):
    # Upper hood wall with rectangular openings [(x0, y0, x1, y1)]: panel slabs around them, mint belt, light-green cap.
    xs = sorted({0, 16, *[o[0] for o in openings], *[o[2] for o in openings]})
    el = [box((0, 0, -1.75), (16, 16, 1), 'panel', faces={'south': 'cab_wall'}) if not openings else
          box((0, 0, -1.75), (16, min(o[1] for o in openings), 1), 'panel', faces={'south': 'cab_wall'}),
          box((0, 0, -1.95), (16, BAND, -1.75), 'belt'), cap()]
    if openings:
        y0, y1 = min(o[1] for o in openings), max(o[3] for o in openings)
        el.append(box((0, y1, -1.75), (16, 16, 1), 'panel', faces={'south': 'cab_wall'}))
        for a, b in zip(xs, xs[1:]):
            if not any(o[0] <= a and b <= o[2] for o in openings):
                el.append(box((a, y0, -1.75), (b, y1, 1), 'panel', faces={'south': 'cab_wall'}))
    return el + glazing


def sash(x0, y0, x1, y1, t=.9):
    # Silver window sash: four bars standing proud of the skin around the opening (x0..x1, y0..y1 = outer edge of the bars).
    return [box((x0, y0, -1.95), (x1, y0 + t, -1.6), 'light_metal'), box((x0, y1 - t, -1.95), (x1, y1, -1.6), 'light_metal'),
            box((x0, y0 + t, -1.95), (x0 + t, y1 - t, -1.6), 'light_metal'), box((x1 - t, y0 + t, -1.95), (x1, y1 - t, -1.6), 'light_metal')]


def side_window():
    # Square hood window (13.4 px wide, 13.6 px tall once stretched by SY) with a silver sash and a mullion.
    pane = (2.2, 5.4, 13.8, 14.1)
    return hood_wall([pane], sash(1.3, 4.5, 14.7, 15.0) + [box((7.6, 5.4, -1.95), (8.4, 14.1, -1.6), 'light_metal'),
            box((pane[0], pane[1], -.3), (pane[2], pane[3], 0), 'glass', faces={'north': stamp('glass'), 'south': stamp('glass')})])


def small_window(left=False):
    # Half of the small window in the middle of the hood: it straddles two cells; this half has its outer sash at the cell's
    # +x edge (left=False) or -x edge. The window is 10.4 px wide and square after the stretch.
    flip = (lambda x: 16 - x) if left else (lambda x: x)
    fix = lambda e: {**e, 'from': [min(flip(e['from'][0]), flip(e['to'][0])), *e['from'][1:]],
                     'to': [max(flip(e['from'][0]), flip(e['to'][0])), *e['to'][1:]]}
    pane = (11.6, 6.2, 16, 12.2)
    bars = sash(10.8, 5.4, 16, 13.0, .8)[:3]
    el = hood_wall([pane], bars + [box((pane[0], pane[1], -.3), (pane[2], pane[3], 0), 'glass',
                                       faces={'north': stamp('glass'), 'south': stamp('glass')})])
    # the slab to the left of the opening is the cell's plain wall; hood_wall adds it as the span 0..11.2
    return [fix(e) for e in el] if left else el


def mesh_louvre():
    # Upper hood wall with a stainless mesh screen in a silver frame.
    return hood_wall([], []) + [box((1.2, 4.6, -1.95), (14.8, 15.0, -1.75), 'light_metal'),
            box((2.0, 5.4, -2.0), (14.0, 14.2, -1.7), 'mesh', faces={'north': ('mesh', [0, 0, 16, 16])})]


def side_number():
    # Lower side panel with the cab number "东风4 2110" and the small red builder's plate (decal tile number_side).
    return [box((0, 0, -1.75), (16, 16, 1), 'panel', faces={'south': 'cab_wall'}),
            box((0, 0, -1.95), (16, 16, -1.75), None, faces={'north': ('number_side', [0, 0, 16, 16])})]


def side_depot():
    # Lower side panel with the depot lettering "上局沪段" (decal tile depot_side).
    return [box((0, 0, -1.75), (16, 16, 1), 'panel', faces={'south': 'cab_wall'}),
            box((0, 0, -1.95), (16, 16, -1.75), None, faces={'north': ('depot_side', [0, 0, 16, 16])})]


def upper_louvre():
    # Upper equipment-room louvre panel above the mint belt.
    return [box((0, 0, -1.75), (16, 16, 1), 'panel', faces={'south': 'cab_wall'}),
            box((0, 0, -1.95), (16, BAND, -1.75), 'belt'),
            box((0, BAND, -1.95), (1.4, CAP, -1.75), 'panel'), box((14.6, BAND, -1.95), (16, CAP, -1.75), 'panel'),
            box((1.4, BAND, -1.95), (14.6, 6.2, -1.75), 'panel'), box((1.4, 15, -1.95), (14.6, CAP, -1.75), 'panel'),
            box((1.4, 6.2, -1.95), (14.6, 15, -1.75), 'grille', faces={'north': ('grille', [0, 0, 16, 16])}), cap()]


def plain_upper():
    # Upper wall without louvres (cab side wall): mint belt, flat panel above.
    return [box((0, 0, -1.75), (16, 16, 1.35), 'panel', faces={'south': 'cab_wall'}),
            box((0, 0, -1.95), (16, BAND, -1.75), 'belt'),
            box((0, BAND, -1.95), (1.4, CAP, -1.75), 'panel'), box((14.6, BAND, -1.95), (16, CAP, -1.75), 'panel'), cap()]


def cab_window():
    # Big cab side window above the belt; silver sill and grab rails.
    panels = [box((0, 0, -1.75), (16, 4.4, 1.35), 'green', faces={'south': 'cab_wall'}),
              box((0, CAP, -1.75), (16, 16, 1.35), 'light_green', faces={'south': 'cab_wall'}),
              box((0, 0, -1.95), (16, BAND, -1.75), 'belt'),
              box((0, 4.4, -1.75), (1.2, 15.2, 1.35), 'seal'), box((14.8, 4.4, -1.75), (16, 15.2, 1.35), 'seal'),
              box((1.2, 4.4, -.3), (14.8, 15.2, 0), 'glass', faces={'north': stamp('glass'), 'south': stamp('glass')}),
              box((1.2, 4.4, -1.9), (14.8, 5, 1.2), 'light_metal')]
    for x in (.3, 14.9):  # grab rails flush with the 52px outline
        panels.append(box((x, 1.5, -2), (x + .8, 15.5, -1.3), 'light_metal'))
    return panels


def hatch():
    # Equipment hatch / inspection door: a framed leaf with hinges, a lever handle and a small louvre.
    el = panel_frame(16) + [box((1.4, 14.6, -1.9), (14.6, 16, -1.75), 'panel')]
    el += [box((2.4, 2, -1.95), (13.6, 13, -1.75), 'panel'),
           box((2.4, 2, -2), (13.6, 2.6, -1.95), 'seal'), box((2.4, 12.4, -2), (13.6, 13, -1.95), 'seal'),
           box((2.4, 2.6, -2), (3, 12.4, -1.95), 'seal'), box((13, 2.6, -2), (13.6, 12.4, -1.95), 'seal'),
           box((10.4, 6.5, -2), (11.2, 9.5, -1.95), 'light_metal'), box((9.4, 7.6, -2), (12.2, 8.4, -1.95), 'light_metal'),
           box((4, 9.2, -2), (9, 11.6, -1.95), 'grille', faces={'north': ('grille', [0, 0, 16, 16])})]
    return el


# Underframe equipment slung from the skirted side panels (the cell hangs below the floor: y < 0 is under the solebar).
def tank_side():
    # Fuel tank (light green like the roof and the bogie frames): eight-sided section, straps and an inspection lid with its level
    # gauge. Every cell is the same and symmetric about its centre (x 8), so the tank reads the same on both sides and
    # mirrored about its own centre, whatever the number of cells.
    tank = [box((0,-3,14.8),(16,6,32),'light_green'), box((0,-5,17.2),(16,-3,29.6),'light_green'),
            box((0,-4,15.4),(16,-3,17.2),'light_green')]
    for x in (0, 3, 12, 15):
        tank.append(box((x,-4.2,14.6),(x+1,6,32),'metal'))
    tank += [box((5.2,-2.4,14.2),(10.8,2.2,14.8),'metal'), box((5.8,-1.8,14.0),(10.2,1.6,14.2),'light_metal'),   # inspection lid
             box((7.2,-.2,13.8),(8.8,.8,14.0),'sill')]                                                       # its handle
    tank += [box((x,y,14.0),(x+.8,y+.8,14.2),'sill') for x in (5.6, 9.6) for y in (-2.2, 1.4)]              # lid bolts
    tank += [box((6.6,3.0,14.2),(9.4,5.8,14.8),'metal'),                                                      # level gauge: bezel,
             box((7.0,3.4,14.0),(9.0,5.4,14.2),'light_metal'), box((7.8,3.6,13.9),(8.2,5.0,14.0),'seal')]  # dial and needle
    return tank


def battery_side():
    # Two battery boxes per cell with lids and handles.
    boxes = []
    for x in (.8, 8.6):
        boxes += [box((x,-2.5,14.6),(x+6.6,6,25),'underframe'), box((x-.2,4.2,14.5),(x+6.8,5.4,25.2),'metal'),
                  box((x+2.2,1.4,14.3),(x+4.4,2.2,14.6),'sill')]
    return boxes


def reservoir_side():
    # Two air reservoirs lying along the car, with end bands.
    el = octagon(20.5, 1.8, 0.4, 7.6, 8, 'underframe', axis='x') + octagon(20.5, 1.8, 8.4, 15.6, 8, 'underframe', axis='x')
    for x in (0.2, 7.4, 8.6, 15.2):
        el += octagon(20.5, 1.8, x - .2 if x > 1 else x, x + .6, 8.6, 'metal', axis='x')
    return el + [box((7.1,3,16),(8.9,6,20),'metal')]


# ---------------------------------------------------------------------------------------------------------------------
# Details that ride along with the mesh shells (composite models: <name>.json = OBJ shell + <name>_detail.json). All stay flat
# boxes standing on the mesh's flat side planes (the curved front carries its decals as texture tiles).
def lower_corner(port):
    # Driver's worktop and instruments (port) and the cab number on the side. The mesh shell is the wall.
    el = []
    if port:
        el += [box((4.5, 0, 6.8), (14.5, 8.2, 9.8), 'cab'),   # the lower front recedes (elevation profile): the desk body stands behind it
               
               box((4.2, 8.2, 5.0), (15.3, 9.1, 12.4), 'light_metal', faces={'up': stamp('switches')}),
               box((4.8, 9.1, 5.05), (9.6, 13.3, 6.5), 'metal', faces={'south': stamp('instruments')}, rotate=('x', -22.5, [8, 9.1, 6.5])),
               box((9.6, 9.1, 5.05), (14.9, 13.3, 6.5), 'metal', faces={'south': stamp('meters')}, rotate=('x', -22.5, [8, 9.1, 6.5])),
               box((10.1, 11.2, 2.4), (10.9, 13.9, 3.5), 'seal'),
               box((8.3, 13.9, 3.0), (13.4, 17.7, 4.0), 'seal', faces={'south': stamp('recorder')}),
               box((2.4, 9.1, 7.2), (4.1, 9.65, 10.8), 'seal'),
               box((2.85, 9.65, 8.1), (3.6, 12.7, 8.9), 'metal', rotate=('x', 22.5, [3, 9.65, 8.5])),
               box((2.55, 12.5, 9.1), (3.9, 14.0, 10.5), 'light_metal')]
    return el


def pilot_details():
    # Number plate on the valance, coupler recess fittings. Pilot cell x: body spans -16..32.
    el = [box((2, 16.6, -.9), (14, 19.4, .9), 'metal', faces={'north': ('number', [0, 2, 16, 13])})]   # on the lower mint band
    el += [box((4.5, 4.4, -0.1), (11.5, 9.4, 4), 'cast'),
           box((3.5, 5.0, -1.5), (8, 10.4, 0.85), 'seal'), box((8, 5.0, -1.5), (12, 6.9, 0.85), 'seal'),
           # red brake-pipe hoses hanging either side of the coupler, with their dark cocks
           box((1.2, 1.6, -0.9), (2.2, 8.6, 0.1), 'red'), box((13.8, 1.6, -0.9), (14.8, 8.6, 0.1), 'red'),
           box((1.0, 8.6, -1.0), (2.4, 9.8, 0.6), 'seal'), box((13.6, 8.6, -1.0), (15.0, 9.8, 0.6), 'seal')]
    # 1.14 coupled-end fittings: a grab handrail across the pilot top on standoffs, two jumper receptacles and the looped
    # multiple-unit jumper cable hanging between them (all within 2.4px of the pilot face).
    el += [box((.6, 12.4, -2.4), (15.4, 13.1, -1.7), 'metal')]
    el += [box((x, 12.4, -1.7), (x + .7, 13.1, 0), 'metal') for x in (.9, 7.65, 14.4)]
    for x in (4.2, 10.4):
        el += [box((x, 10.4, -1.4), (x + 1.4, 11.9, 0), 'cast'), box((x + .35, 7.6, -1.9), (x + 1.05, 10.4, -1.2), 'seal')]
    el += [box((4.55, 7.0, -1.9), (11.45, 7.6, -1.2), 'seal')]
    return el


def crown(hc):
    # Local height of the roof crown in its cell: the mesh is the design (floor + 32 + hc) scaled by SY (roof cells start at 32).
    return (32 + hc) * SY - 32


def roof_details(kind):
    # Hand-written fittings on the roof crown (heights are the stretched ones): the two cab seams, the hood's long narrow
    # walkway (running board) and the cooling fan covers with their relief (rim, guard bars, hub, bridge over the walkway line).
    if kind == 'cab':
        c = crown(CAB_HC)
        return [box((5.5, c - .2, 0), (6.3, c + .5, 16), 'roof_seam'), box((9.7, c - .2, 0), (10.5, c + .5, 16), 'roof_seam')]
    c = crown(HOOD_HC)
    walk = [box((5.6, c - .2, 0), (10.4, c + .9, 16), 'walkway', faces={'up': stamp('walkway')}),
            box((5.4, c - .2, 0), (5.8, c + 1.5, 16), 'light_metal'), box((10.2, c - .2, 0), (10.6, c + 1.5, 16), 'light_metal')]
    if kind != 'fan':
        return walk
    top = c + 3.2
    fan = [box((.7, c - .6, .65), (15.3, c + 2.4, 15.35), 'roof_seam', faces={'up': stamp('roof_fan')}),            # cover
           box((.7, c + 2.4, .65), (15.3, top, 1.6), 'metal'), box((.7, c + 2.4, 14.4), (15.3, top, 15.35), 'metal'),   # rim
           box((.7, c + 2.4, 1.6), (1.6, top, 14.4), 'metal'), box((14.4, c + 2.4, 1.6), (15.3, top, 14.4), 'metal'),
           box((1.6, c + 2.4, 7.4), (14.4, c + 3.0, 8.6), 'light_metal'),                                         # guard bars
           box((7.4, c + 2.4, 1.6), (8.6, c + 3.0, 14.4), 'light_metal'),
           box((6.4, c + 2.4, 6.4), (9.6, c + 3.8, 9.6), 'cast')]                                                   # hub
    return fan + [box((5.6, c + 2.4, 0), (10.4, c + 2.9, .65), 'walkway'), box((5.6, c + 2.4, 15.35), (10.4, c + 2.9, 16), 'walkway')]


def door_leaf(half, hinge):
    # Green cab door matching the body: big window with a silver frame, silver grab rails on both edges.
    handle = 13.4 if hinge == 'right' else 1.7
    hinge_x = (0, 1.2) if hinge == 'right' else (14.8, 16)
    # upper: a window as big as the cab side window next to it (eave band to the mint belt), as in the side-view photo
    leaf = [box((0,0,-1.65),(16,16,1.5),'panel',faces={'south':'cab_wall'})] if half == 'lower' else [
        box((0,0,-1.65),(16,4.4,1.5),'panel',faces={'south':'cab_wall'}),
        box((0,15.2,-1.65),(16,16,1.5),'light_green',faces={'south':'cab_wall'}),
        box((0,4.4,-1.65),(2.0,15.2,1.5),'panel',faces={'south':'cab_wall'}),
        box((14.0,4.4,-1.65),(16,15.2,1.5),'panel',faces={'south':'cab_wall'}),
        box((2.0,4.4,-1.72),(14.0,5.0,1.52),'light_metal'), box((2.0,14.6,-1.72),(14.0,15.2,1.52),'light_metal'),
        box((2.0,5.0,-1.72),(2.6,14.6,1.52),'light_metal'), box((13.4,5.0,-1.72),(14.0,14.6,1.52),'light_metal'),
        box((2.6,5.0,-.68),(13.4,14.6,-.36),'glass')]
    if half == 'lower':
        leaf += [box((handle,5,-2.0),(handle+.9,11,-1.65),'light_metal'), box((handle-.5,10.4,-1.95),(handle+1.4,11.2,-1.65),'light_metal'),
                 box((handle-.5,4.8,-1.95),(handle+1.4,5.6,-1.65),'light_metal')]
    if half == 'upper':
        leaf.append(box((0,0,-1.95),(16,BAND,-1.65),'belt'))
    for x in (0, 15.1):
        leaf.append(box((x,0,-2.0),(x+.9,16,-1.5),'light_metal'))
    for y in (2.6, 11.2):
        leaf.append(box((hinge_x[0],y,-1.95),(hinge_x[1],y+2,-1.65),'metal'))
    return leaf


def diesel():
    group = [box((1.2,0,0),(14.8,2.1,16),'sill'), box((2.4,2.1,0),(13.6,6.5,16),'cast'),
             box((4,6.5,0),(12,9,16),'engine'),box((6.7,9,0),(9.3,11.4,16),'cast')]
    for z in [1.1,8.9]:
        for left in [True, False]:
            x = 4.25 if left else 11.75
            rot = ('z',22.5 if left else -22.5,[x,6.0,z])
            group.extend([box((x-2,6,z),(x+2,11.9,z+5.6),'engine',rotate=rot),
                          box((x-2.25,11.9,z-.2),(x+2.25,13.75,z+5.8),'cast',rotate=rot),
                          box((x-1.55,13.75,z+.6),(x+1.55,14.35,z+5.1),'sill',rotate=rot)])
    for x in (1.25,13.65):
        group.append(box((x,7.8,0),(x+1.1,9.0,16),'pipe'))
        for z in [3,11]:
            group.append(box((x-.2,6.3,z),(x+1.3,7.8,z+1.2),'metal'))
    return group


def generator():
    return [box((1,0,0),(15,2,16),'cast'), box((2.7,2,1.3),(13.3,4.8,14.7),'sill'),
            box((2.5,4.8,1),(13.5,12,15),'metal'), box((1.25,6.1,1),(14.75,10.7,15),'metal'),
            box((4,3.7,1),(12,13.1,15),'metal'), box((6.35,6,0),(9.65,10,16),'cast'),
            box((5.3,13.1,4.7),(10.7,15.0,10.5),'light_metal')]+[
               box((1.15,5.9,z),(14.85,10.9,z+.65),'pipe') for z in (3,5,7,9,11,13)]


def moved(elements, dz):
    for e in elements:
        e['from'][2] = min(32, e['from'][2] + dz)
        e['to'][2] = min(32, e['to'][2] + dz)
        if 'rotation' in e: e['rotation']['origin'][2] += dz
    return elements


def main():
    paint()
    # The side walls, skirts and door leaves are meshes (tools/generate_df4_sides.py -> df4_sides.bbmodel); only the underframe
    # equipment hung below them stays as flat boxes (details of the composite models, moved 1.6px in with the tucked solebar).
    models = {'diesel': diesel(), 'generator': generator(), 'nose_header': sidewall(),
              'tank_side_detail': moved(tank_side(), 0.5), 'battery_side_detail': moved(battery_side(), 0.5),
              'reservoir_side_detail': moved(reservoir_side(), 0.5),
              # details of the mesh blocks (the shells come from bbmodel_to_obj.py)
              'desk_detail': lower_corner(True), 'marker_panel_detail': lower_corner(False), 'pilot_detail': pilot_details(),
              'cab_roof_detail': roof_details('cab'), 'roof_detail': roof_details('hood'),
              'radiator_roof_detail': roof_details('fan')}
    base = {'south': 0, 'west': 90, 'north': 180, 'east': 270}
    variants = {}
    for facing, y in base.items():
        for half in ('lower', 'upper'):
            for hinge in ('left', 'right'):
                for opened in ('false', 'true'):
                    for visible in ('false', 'true'):
                        turn = 0 if opened == 'false' else (-90 if hinge == 'right' else 90)
                        variants[f'facing={facing},half={half},hinge={hinge},open={opened},visible={visible}'] = {
                            'model': f'platform_doors:block/stock/df4_door_{half}_{hinge}', 'y': (y + turn) % 360}
    (BASE / 'blockstates/df4_door.json').write_text(json.dumps({'variants': variants}, indent=2) + '\n')
    (BASE / 'models/item/df4_door.json').write_text(json.dumps(
        {'parent': 'platform_doors:block/stock/df4_door_lower_right'}, indent=2) + '\n')
    for name, elems in models.items():
        default = 'roof' if name.startswith(('roof', 'cab_roof', 'radiator_roof')) else (
            'cast' if name in ('diesel', 'generator') else 'green')
        save(name, elems, default)


if __name__ == '__main__':
    main()
