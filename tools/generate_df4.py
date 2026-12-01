"""Generate the DF4B body kit. All coordinates are model pixels; the local nose points north."""
from pathlib import Path
import json
import math
import random
import struct
import zlib

BASE = Path(__file__).resolve().parents[1] / 'src/main/resources/assets/platform_doors'
ART = BASE / 'textures/block/stock'
MODELS = BASE / 'models/block/stock'
ART.mkdir(parents=True, exist_ok=True)
MODELS.mkdir(parents=True, exist_ok=True)
DIRECTIONS = ('north', 'south', 'east', 'west', 'up', 'down')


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
        b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>2I5B', 16, 16, 8, 6, 0, 0, 0))
        + chunk(b'IDAT', zlib.compress(data, 9)) + chunk(b'IEND', b''))


def paint():
    colors = {'green': '468a58', 'light_green': '6cb083', 'belt': 'a6e2c4',
              'roof': '8d968a', 'roof_seam': '7a8176', 'seal': '222e30',
              'metal': '666d68', 'light_metal': 'b0b2a4', 'sill': '414941',
              'cab': '859186', 'cab_wall': 'a4ab97', 'red': 'a34639', 'plow': 'c8472a',
              'engine': '595950', 'cast': '3a3e39', 'pipe': '73776c', 'lens': 'f2e4a7'}
    for name, color in colors.items():
        texture(name, art(name, color, 4))
    body = art('panel', colors['green'], 3)
    line(body, 0, 0, 0, 15, '3b7a4c')
    line(body, 1, 1, 1, 14, '4f9a62')
    dot(body, 1, 1, '6fb283')
    dot(body, 1, 14, '2f6a40')
    texture('panel', body)
    # Square hood louvre: slats run across, each a light lip over a dark gap.
    grille = art('grille', '2f7444', 2)
    for y in range(0, 16, 4):
        line(grille, 0, y, 15, y, '63ad78')
        line(grille, 0, y + 3, 15, y + 3, '1f4a2d')
    texture('grille', grille)
    # Mid-grey riveted underframe plate hanging under the body down to the bogie top.
    under = art('underframe', 'bcc0b6', 3)
    line(under, 0, 0, 15, 0, 'd6d9ce')
    line(under, 0, 15, 15, 15, '8c9188')
    for x in (2, 6, 10, 14):
        dot(under, x, 7, 'd0d3c8'); dot(under, x, 8, '6d726a')
    texture('underframe', under)
    # Tall vertical louvre slats of the lower engine-room panels.
    louvre = art('louvre', '3a7f48', 2)
    for x in range(0, 16, 4):
        rect(louvre, x, 0, x, 15, '1f4a2d')
        rect(louvre, x + 1, 0, x + 1, 15, '5aae70')
    texture('louvre', louvre)
    # The pale waist stripe sweeps down towards the rail emblem at the centre of the nose.
    for name, mirrored in [('wing_port', True), ('wing_starboard', False)]:
        wing = art(name, colors['green'], 3)
        for i in range(16):
            row = round(i * .3)   # dips from the side band (top, outer corner) towards the emblem band
            x = 15 - i if mirrored else i
            line(wing, x, row, x, row + 3, colors['belt'])
        texture(name, wing)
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
    emblem = art('emblem', '386546', 3)
    # Cream rail profile in its horseshoe, as painted above the running number.
    for y, start, end in ((1, 5, 10), (2, 3, 12), (3, 2, 13), (4, 1, 14)):
        line(emblem, start, y, end, y, 'd2dec2')
    for x, y in ((2, 4), (1, 5), (0, 6), (0, 7), (0, 8), (1, 9), (2, 10)):
        rect(emblem, x, y, x + 1, y, 'd2dec2')
        rect(emblem, 14 - x, y, 15 - x, y, 'd2dec2')
    rect(emblem, 4, 5, 11, 6, 'd2dec2')
    rect(emblem, 7, 7, 8, 12, 'd2dec2')
    line(emblem, 5, 12, 10, 12, 'd2dec2')
    rect(emblem, 3, 13, 12, 14, 'd2dec2')
    texture('emblem', emblem)
    plate = art('number', '923d2e', 3)
    rect(plate, 0, 2, 15, 2, 'c4886c')
    rect(plate, 0, 12, 15, 12, '612c24')
    digits = {'1':['010','110','010','010','111'], '9':['111','101','111','001','111'],
              '5':['111','100','111','001','111'], '8':['111','101','111','101','111']}
    for i, c in enumerate('1958'):
        for y, row in enumerate(digits[c]):
            for x, bit in enumerate(row):
                if bit == '1':
                    dot(plate, i * 4 + x, y + 5, 'e5d5ad')
    texture('number', plate)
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
# Shape helpers. Every block model is drawn in model pixels; element rotation is limited to 22.5 / 45 degrees.
S22 = math.tan(math.radians(22.5))
CHAMFER = 6      # the lower cab corners are cut at 45 degrees over 6px of each face
UPPER = 8        # the windscreen row and roof corners are cut over 8px: the front narrows towards the top
SKIRT = 2.8      # green eave skirt above the ceiling line before the roof shoulder starts
HOOD_Y = SKIRT + 2.4 + 15.6 * S22   # hood crown (11.66): short 45 degree cant rail, then one long 22.5 degree slope
CAB_Y = 12.5


def rbox(c, size, axis, angle, mat, faces=None):
    # Box of the given size centred on c, turned about its own centre.
    a = [c[i] - size[i] / 2 for i in range(3)]
    b = [c[i] + size[i] / 2 for i in range(3)]
    return box(a, b, mat, faces=faces, rotate=(axis, angle, list(c)))


def ramp(x0, x1, z0, y0, z1, y1, t, mat, faces=None):
    # Slab whose top surface climbs from (z0, y0) to (z1, y1), t thick underneath (eave blocks: z runs outside -> inside).
    th = math.atan2(y1 - y0, z1 - z0)
    deg = round(-math.degrees(th), 1)
    assert abs(deg) in (22.5, 45), deg
    c = ((x0 + x1) / 2, (y0 + y1) / 2 - math.cos(th) * t / 2, (z0 + z1) / 2 + math.sin(th) * t / 2)
    return rbox(c, (x1 - x0, t, math.hypot(z1 - z0, y1 - y0)), 'x', deg, mat, faces)


def raked(x0, x1, y0, y1, z0, z1, mat, faces=None, base=0):
    # A vertical box leaned back 22.5 degrees about the line (y = base, z = -2): the windscreen / forehead plane. y is measured
    # along the slope from the pivot line. Windscreen blocks pivot at their own floor (base 0), the roof blocks above at -16.
    return box((x0, base + y0, z0), (x1, base + y1, z1), mat, faces=faces, rotate=('x', 22.5, [8, base, -2]))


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


def transposed(elements):
    # Mirror a corner block across its diagonal (swap x and z). The starboard corner is the port corner turned 90 degrees.
    swap = {'north': 'west', 'west': 'north', 'south': 'east', 'east': 'south', 'up': 'up', 'down': 'down'}
    out = []
    for e in elements:
        n = json.loads(json.dumps(e))
        n['from'][0], n['from'][2] = e['from'][2], e['from'][0]
        n['to'][0], n['to'][2] = e['to'][2], e['to'][0]
        n['faces'] = {swap[f]: v for f, v in e['faces'].items()}
        if 'rotation' in n:
            r = n['rotation']
            r['axis'] = {'x': 'z', 'z': 'x', 'y': 'y'}[r['axis']]
            r['angle'] = -r['angle']
            r['origin'][0], r['origin'][2] = e['rotation']['origin'][2], e['rotation']['origin'][0]
        out.append(n)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Body sides. Drawn for the north-facing cell and moved 16px into the outer cell by save(shift=True). Floor top = 0 in the
# comments; the cell spans 16px, so the lower row is y=2 (Y 0..16) and the upper row y=3 (Y 16..32).
BAND = 3.4   # mint belt line: Y 16..19.4 at the window sill, as in the photo (30..37% below the roof edge)


def panel_frame(top):
    # Large equipment-room panel: a flat plate with raised pilasters either side; the area between is the panel.
    return [box((0, 0, -1.75), (16, top, 1), 'panel', faces={'south': 'cab_wall'}),
            box((0, 0, -1.95), (1.4, top, -1.75), 'panel'), box((14.6, 0, -1.95), (16, top, -1.75), 'panel')]


def sidewall():
    # Plain lower body panel (also the plain wall over a door).
    return panel_frame(16) + [box((1.4, 14.6, -1.9), (14.6, 16, -1.75), 'panel')]


def skirt():
    # Green lower body side with a thin mint stripe 8px above the bottom, hanging to a light-grey solebar at the bogie top.
    return [box((0,0,14.25),(16,16,16),'panel',faces={'south':'cab_wall'}),
            box((0,5.7,14.1),(16,7.3,14.25),'belt'),
            box((0,-4,14.1),(16,0,16),'underframe')]


def louvre_panel(top, bottom, tex):
    # Large louvred panel in a raised frame: pilasters at both cell edges, rails above and below, one coarse slat field.
    return [box((0, 0, -1.75), (16, 16, 1), 'panel', faces={'south': 'cab_wall'}),
            box((0, 0, -1.95), (1.4, 16, -1.75), 'panel'), box((14.6, 0, -1.95), (16, 16, -1.75), 'panel'),
            box((1.4, top, -1.95), (14.6, 16, -1.75), 'panel'), box((1.4, 0, -1.95), (14.6, bottom, -1.75), 'panel'),
            box((1.4, bottom, -1.95), (14.6, top, -1.75), tex, faces={'north': (tex, [0, 0, 16, 16])})]


def cooling_intake():
    # Lower equipment-room louvre door: one large panel per cell.
    return louvre_panel(13.6, 2.4, 'louvre')


def upper_louvre():
    # Upper equipment-room louvre panel above the mint belt.
    return [box((0, 0, -1.75), (16, 16, 1), 'panel', faces={'south': 'cab_wall'}),
            box((0, 0, -1.95), (16, BAND, -1.75), 'belt'),
            box((0, BAND, -1.95), (1.4, 16, -1.75), 'panel'), box((14.6, BAND, -1.95), (16, 16, -1.75), 'panel'),
            box((1.4, BAND, -1.95), (14.6, 6.2, -1.75), 'panel'), box((1.4, 15, -1.95), (14.6, 16, -1.75), 'panel'),
            box((1.4, 6.2, -1.95), (14.6, 15, -1.75), 'grille', faces={'north': ('grille', [0, 0, 16, 16])})]


def plain_upper():
    # Upper wall without louvres (cab side wall): mint belt, flat panel above.
    return [box((0, 0, -1.75), (16, 16, 1.35), 'panel', faces={'south': 'cab_wall'}),
            box((0, 0, -1.95), (16, BAND, -1.75), 'belt'),
            box((0, BAND, -1.95), (1.4, 16, -1.75), 'panel'), box((14.6, BAND, -1.95), (16, 16, -1.75), 'panel')]


def cab_window():
    # Big cab side window above the belt; silver sill and grab rails.
    panels = [box((0, 0, -1.75), (16, 4.4, 1.35), 'green', faces={'south': 'cab_wall'}),
              box((0, 15.2, -1.75), (16, 16, 1.35), 'green', faces={'south': 'cab_wall'}),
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
    # Fuel tank: eight-sided section, light grey, three straps per cell.
    tank = [box((0,-13,14.8),(16,-4,32),'underframe'), box((0,-15,17.2),(16,-13,29.6),'underframe'),
            box((0,-14,15.4),(16,-13,17.2),'underframe')]
    for x in (0, 7.4, 15):
        tank.append(box((x,-14.2,14.6),(x+1,-4,32),'metal'))
    return skirt() + tank


def battery_side():
    # Two battery boxes per cell with lids and handles.
    boxes = []
    for x in (.8, 8.6):
        boxes += [box((x,-12.5,14.6),(x+6.6,-4,25),'underframe'), box((x-.2,-5.8,14.5),(x+6.8,-4.6,25.2),'metal'),
                  box((x+2.2,-8.6,14.3),(x+4.4,-7.8,14.6),'sill')]
    return skirt() + boxes


def reservoir_side():
    # Two air reservoirs lying along the car, with end bands.
    el = octagon(20.5, -8.2, 0.4, 7.6, 10, 'underframe', axis='x') + octagon(20.5, -8.2, 8.4, 15.6, 10, 'underframe', axis='x')
    for x in (0.2, 7.4, 8.6, 15.2):
        el += octagon(20.5, -8.2, x - .2 if x > 1 else x, x + .6, 10.6, 'metal', axis='x')
    return skirt() + el + [box((7.1,-7,16),(8.9,-4,20),'metal')]


# ---------------------------------------------------------------------------------------------------------------------
# Cab front. The windscreen blocks (upper row y=3, 16px above the floor) and the forehead in the roof blocks lean back 22.5
# degrees as one plane; the lower nose below is vertical; the plan corners are cut at 45 degrees.
def cab_nose():
    return [box((0, 0, -1.75), (16, 16, 1.25), 'green', faces={'south':'cab_wall'}),
            box((0, 8.6, -1.95), (16, 12, -1.75), 'belt'),
            box((4.75, 6.4, -2.1), (11.25, 13, -1.95), 'green', faces={'north':stamp('emblem')})]


def corner_skin(port):
    # Lower cab corner. Port carries the driver's worktop; both cheeks are cut by a 45 degree chamfer.
    def xspan(lo, hi):
        return (lo, hi) if port else (16-hi, 16-lo)
    def wrapped(lo, hi, y1, y2, z1, z2, mat, **kw):
        x1, x2 = xspan(lo, hi)
        return box((x1, y1, z1), (x2, y2, z2), mat, **kw)
    c = CHAMFER
    sections = [wrapped(c-2.8, 16, 0, 16, -2, .4, 'green',
                        faces={'north':stamp('wing_port' if port else 'wing_starboard'), 'south':'cab_wall'}),
                wrapped(-1.85, .55, 0, 16, c-2.8, 16, 'green', faces={'east' if port else 'west':'cab_wall'})]
    # 45 degree chamfer slab between the front plate and the side wall; the outer face runs (-2, c-2) .. (c-2, -2).
    t = 2.4
    mx, mz = (c-4)/2 + t*.7071/2 - .1, (c-4)/2 + t*.7071/2 - .1
    length = (c-2.8+1.2) * 1.4142 + 1
    cx = mx if port else 16-mx
    sections.append(rbox((cx, 8, mz), (length, 16, t), 'y', 45 if port else -45, 'green',
                         faces={'south':'cab_wall', 'north':'green'}))
    sections.append(wrapped(-1.9, -1.8, 4.2, 10.6, 5.5, 15, 'green', faces={'west' if port else 'east':stamp('cab_number')}))
    sections.extend([wrapped(4, 12.4, 6, 10.5, -2.3, -1.6, 'light_metal'),
                     wrapped(4.8, 11.6, 6.6, 10, -2.5, -2.3, 'seal'),
                     wrapped(5.1, 8.25, 7.0, 9.65, -2.7, -2.5, 'lens', faces={'north':stamp('lamp')}),
                     wrapped(8.55, 11.25, 7.0, 9.65, -2.7, -2.5, 'red')])
    if port:
        sections.extend([box((4.5, 0, 2.4), (14.5, 8.2, 9.8), 'cab'),
                         box((4.2, 8.2, 2.2), (15.3, 9.1, 12.4), 'light_metal',
                             faces={'up':stamp('switches')}),
                         box((4.8, 9.1, 3.05), (9.6, 13.3, 4.5), 'metal',
                             faces={'south':stamp('instruments')}, rotate=('x',-22.5,[8,9.1,4.5])),
                         box((9.6, 9.1, 3.05), (14.9, 13.3, 4.5), 'metal',
                             faces={'south':stamp('meters')}, rotate=('x',-22.5,[8,9.1,4.5])),
                         box((10.1, 11.2, 2.4), (10.9, 13.9, 3.5), 'seal'),
                         box((8.3, 13.9, 3.0), (13.4, 17.7, 4.0), 'seal', faces={'south':stamp('recorder')}),
                         box((2.4, 9.1, 7.2), (4.1, 9.65, 10.8), 'seal'),
                         box((2.85, 9.65, 8.1), (3.6, 12.7, 8.9), 'metal', rotate=('x',22.5,[3,9.65,8.5])),
                         box((2.55, 12.5, 9.1), (3.9, 14.0, 10.5), 'light_metal')])
    return sections


def screen_corner():
    # Port upper corner: leaned-back chamfered pillar, front pane, vertical cab side pane. Drawn in the windscreen block's
    # own frame; the starboard block is this model turned across its diagonal.
    e = []
    top = 17.4                     # slope length that reaches the top of the 16px block (16 / cos 22.5)
    for xa, xb, zf in ((-2, 0, 5), (0, 2, 3), (2, 4, 1), (4, 6, -1)):   # stepped chamfer, rake applied to the whole group
        e.append(raked(xa, xb, 0, BAND / .924, zf, zf + 2.6, 'belt', faces={'south': 'cab_wall', 'up': 'green'}))
        e.append(raked(xa, xb, BAND / .924, top, zf, zf + 2.6, 'green', faces={'south': 'cab_wall'}))
    e.append(raked(6, 16, 0, 3.7, -2, .6, 'green', faces={'south': 'cab_wall'}))
    e.append(raked(6, 7.2, 3.7, top, -2, .6, 'green', faces={'south': 'cab_wall'}))
    e.append(raked(7.2, 7.9, 3.7, top, -2, .6, 'seal', faces={'south': 'cab_wall'}))
    e.append(raked(7.9, 16, 3.7, top, -1.35, -.95, 'glass', faces={'north': stamp('wiper'), 'south': stamp('wiper')}))
    e.append(raked(7.9, 16, 3.7, 4.4, -2, .6, 'seal', faces={'south': 'cab_wall'}))
    # vertical cab side wall beside the chamfer with a window
    e += [box((-1.85, 0, 7), (.55, BAND, 16), 'belt', faces={'east': 'cab_wall', 'south': 'cab_wall'}),
          box((-1.85, BAND, 7), (.55, 4.6, 16), 'green', faces={'east': 'cab_wall', 'south': 'cab_wall'}),
          box((-1.85, 4.6, 7), (.55, 15.4, 8), 'seal', faces={'east': 'cab_wall'}),
          box((-1.2, 4.6, 8), (-.8, 15.4, 16), 'glass', faces={'west': stamp('glass'), 'east': stamp('glass')}),
          box((-1.85, 15.4, 7), (.55, 16, 16), 'green', faces={'east': 'cab_wall', 'south': 'cab_wall'}),
          box((-1.9, 4.2, 7.5), (.4, 4.8, 16), 'light_metal')]
    return e


def screen_center():
    e = [raked(0, 16, 0, 3.7, -2, .6, 'green', faces={'south': 'cab_wall'}),
         raked(0, 16, 3.7, 4.4, -2, .6, 'seal', faces={'south': 'cab_wall'}),
         raked(7.1, 8.9, 4.4, 17.4, -2, .6, 'green', faces={'south': 'cab_wall'})]
    for lo, hi in ((0, 7.1), (8.9, 16)):
        e.append(raked(lo, hi, 4.4, 17.4, -1.35, -.95, 'glass', faces={'north': stamp('wiper'), 'south': stamp('wiper')}))
    return e


def voxels(columns, z_cells, solid):
    # Column grid -> merged boxes. columns: [(x0, x1, ctx)], solid(ctx, z0, z1) -> [(y0, y1, material)].
    def merge(items, key_of, span_of):
        groups = {}
        for it in items:
            groups.setdefault(key_of(it), []).append(span_of(it))
        out = []
        for key, spans in groups.items():
            spans.sort()
            run = list(spans[0])
            for a, b in spans[1:]:
                if abs(a - run[1]) < 1e-6:
                    run[1] = b
                else:
                    out.append((key, tuple(run)))
                    run = [a, b]
            out.append((key, tuple(run)))
        return out
    cells = [(x0, x1, z0, z1, y0, y1, mat) for x0, x1, ctx in columns for z0, z1 in z_cells for y0, y1, mat in solid(ctx, z0, z1)]
    along_x = [(x0, x1, z0, z1, y0, y1, mat) for (z0, z1, y0, y1, mat), (x0, x1) in
               merge(cells, lambda c: (c[2], c[3], c[4], c[5], c[6]), lambda c: (c[0], c[1]))]
    out = []
    for (x0, x1, y0, y1, mat), (z0, z1) in merge(along_x, lambda c: (c[0], c[1], c[4], c[5], c[6]), lambda c: (c[2], c[3])):
        out.append(box((x0, y0, z0), (x1, y1, z1), mat, faces={'down': 'cab_wall' if mat == 'green' else 'roof'}))
    return out


def roof_front(kind):
    # Roof over the front cell: green forehead continuing the windscreen rake, then a grey brow that overhangs it and a
    # roof that climbs 45 then 22.5 degrees to the crown. The corner follows the chamfer and the cab shoulder curve.
    # y = 0 is the cab ceiling (32px above the floor).
    e = []
    corner = kind != 'centre'
    def zero(d): return max(0, UPPER - d) if corner else 0
    def shoulder(d):      # roof height at distance d from the outer side
        if not corner: return CAB_Y
        return min(CAB_Y, SKIRT + d if d < 4.5 else 7.3 + (d - 4.5) * S22)
    def dome(zp):         # roof top at distance zp behind the brow edge (zp measured from the chamfer-adjusted front)
        if zp < 2: return 0
        return 5.5 + (zp - 2) if zp < 5.5 else 9 + (zp - 5.5) * S22
    def solid(d, z0, z1):
        zp = (z0 + z1) / 2 - zero(d + .5)
        out = []
        if zp >= 7: out.append((0, SKIRT, 'green'))
        top = min(shoulder(d + .5), dome(zp))
        if top > 3.6: out.append((3.5 if zp < 7 else SKIRT, round(top, 2), 'roof'))
        return out
    xs = range(-2, 16) if corner else range(0, 16, 2)
    e += voxels([(x, x + (1 if corner else 2), x + 2) for x in xs], [(z, z + 1) for z in range(0, 16)], solid)
    # smooth forehead slab, same pivot as the windscreen below
    if corner:
        for xa, xb, zf in ((-2, 0, 5), (0, 2, 3), (2, 4, 1), (4, 6, -1), (6, 16, -2)):
            e.append(raked(xa, xb, 17.0, 22.0, zf, zf + 2.6, 'green', faces={'south': 'cab_wall'}, base=-16))
    else:
        e.append(raked(0, 16, 17.0, 22.0, -2, .6, 'green', faces={'south': 'cab_wall'}, base=-16))
    for x0, x1 in ((7.9, 16),) if corner else ((0, 7.1), (8.9, 16)):
        e.append(raked(x0, x1, 17.0, 20.5, -1.35, -.95, 'glass', faces={'north': stamp('wiper'), 'south': stamp('wiper')}, base=-16))
    return e


def headlamp():
    # Centre of the front roof: the same front plus a round lamp housing sitting on the sloping roof.
    e = roof_front('centre')
    e += octagon(8, 8.2, -1.2, 9, 8.8, 'metal')
    e += octagon(8, 8.2, -1.5, -1.2, 7.2, 'seal')
    e.append(box((6.1, 6.3, -1.75), (9.9, 10.1, -1.5), 'lamp'))
    return e


# ---------------------------------------------------------------------------------------------------------------------
# Roofs. Shoulder blocks run along local x with z -2 (outside) .. 16 (inside); crown blocks run along z.
def hood_eave():
    # Hood roof: a short 45 degree cant rail, then one long straight 22.5 degree slope up to a flatter, lower crown.
    y1 = SKIRT + 2.4
    e = [box((0,0,-1.98),(16,SKIRT,16),'green',faces={'down':'cab_wall','up':'green'}),
         box((0,SKIRT - .5,-2),(16,SKIRT + .3,-1.7),'roof_seam'),
         ramp(0, 16, -2, SKIRT, .4, y1, 2, 'roof', faces={'down':'roof'}),
         ramp(0, 16, .4, y1, 16, HOOD_Y, 2.2, 'roof', faces={'down':'roof'})]
    for z in (2, 6, 10, 14):
        e.append(box((0,SKIRT,z),(16,y1 + (z - .4) * S22 - 2.0,16),'roof',faces={'down':'cab_wall'}))
    return e


def cab_eave():
    # Cab roof: green eave, then a rounded shoulder (45 degrees, then 22.5) rising to a crown a pixel higher than the hood's.
    z2 = 2.5 + (CAB_Y - 7.3) / S22
    e = [box((0,0,-1.98),(16,SKIRT,16),'green',faces={'down':'cab_wall','up':'green'}),
         box((0,SKIRT - .5,-2),(16,SKIRT + .3,-1.7),'roof_seam'),
         ramp(0, 16, -2, SKIRT, 2.5, 7.3, 2, 'roof', faces={'down':'roof'}),
         ramp(0, 16, 2.5, 7.3, z2, CAB_Y, 2, 'roof', faces={'down':'roof'}),
         box((0,CAB_Y-2.2,z2 - 1),(16,CAB_Y,16),'roof',faces={'down':'cab_wall'})]
    for z, top in ((0, 3.2), (2.5, 5.3), (5, 6.3), (9, 8), (12.5, 9.6)):
        e.append(box((0,SKIRT,z),(16,max(top, SKIRT + .1),16),'roof',faces={'down':'cab_wall'}))
    return e


def cab_roof():
    return [box((0,0,0),(16,CAB_Y,16),'roof',faces={'down':'cab_wall'}),
            box((5.5,CAB_Y,0),(6.3,CAB_Y + .3,16),'roof_seam'), box((9.7,CAB_Y,0),(10.5,CAB_Y + .3,16),'roof_seam')]


def hood_roof(center='plain'):
    group = [box((0,0,0),(16,HOOD_Y,16),'roof',faces={'down':'cab_wall'})]
    if center == 'fan':
        group.append(box((.7,HOOD_Y,.65),(15.3,13.5,15.35),'roof_seam',faces={'up':stamp('roof_fan')}))
    else:
        group.append(box((4,HOOD_Y,0),(12,12.5,16),'roof_seam'))
        group.append(box((5.5,12.5,2),(10.5,13.2,14),'roof'))
    return group


def pilot():
    # Green valance (lower stripe, number plate) over a light-grey apron, then a red plough: a raked centre plate with
    # slatted bars and two wings angled back at 22.5 degrees, plus the coupler.
    el = [box((-16,20,-2),(32,32,.5),'green',faces={'south':'cab_wall'}),
          box((-16,23.4,-2.3),(32,27,-2),'belt'),
          box((2,24,-2.7),(14,26.8,-2.3),'metal',faces={'north':('number',[0,2,16,13])}),
          box((-15,10,.5),(31,20,4),'underframe'), box((-15,10,.2),(31,11,4),'metal'),
          box((-6,1,-4.5),(22,11,-3),'seal', rotate=('x',22.5,[8,1,-7]))]
    for y in (1, 4.2, 7.4):
        el.append(box((-6,y,-7),(22,y+2.4,-5),'plow', rotate=('x',22.5,[8,1,-7])))
    for x in (-6, 7.2, 20.2):
        el.append(box((x,1,-7),(x+1.8,11,-5),'plow', rotate=('x',22.5,[8,1,-7])))
    # wings: from the end of the centre plate (x -6 / 22, z about -4) back to the body width at z about 0.5
    for sign, x0, ang in ((1, 22, -22.5), (-1, -6, 22.5)):
        mid = x0 + sign * 4.5
        el.append(rbox((mid, 6, -1.9), (9.6, 10, 1.8), 'y', ang, 'plow'))
        for y in (2.2, 5.8, 9.4):
            el.append(rbox((mid, y, -2.7), (9.6, 1.8, .9), 'y', ang, 'plow'))
    el += [box((4.5,8.9,-4.6),(11.5,13.9,4),'cast'),
           box((3.5,9.5,-6),(8,15,-3.65),'seal'),box((8,9.5,-6),(12,11.4,-3.65),'seal'),
           box((-12,3,.5),(-10.6,11,3),'cast'), box((26.6,3,.5),(28,11,3),'cast')]
    return el


def door_leaf(half, hinge):
    # Green cab door matching the body: small window with a silver frame, silver grab rails on both edges.
    handle = 13.4 if hinge == 'right' else 1.7
    hinge_x = (0, 1.2) if hinge == 'right' else (14.8, 16)
    leaf = [box((0,0,-1.65),(16,16,1.5),'panel',faces={'south':'cab_wall'})] if half == 'lower' else [
        box((0,0,-1.65),(16,5,1.5),'panel',faces={'south':'cab_wall'}),
        box((0,13.2,-1.65),(16,16,1.5),'panel',faces={'south':'cab_wall'}),
        box((0,5,-1.65),(3.2,13.2,1.5),'panel',faces={'south':'cab_wall'}),
        box((12.8,5,-1.65),(16,13.2,1.5),'panel',faces={'south':'cab_wall'}),
        box((3.2,5,-1.72),(12.8,5.7,1.52),'light_metal'), box((3.2,12.5,-1.72),(12.8,13.2,1.52),'light_metal'),
        box((3.2,5.7,-1.72),(3.9,12.5,1.52),'light_metal'), box((12.1,5.7,-1.72),(12.8,12.5,1.52),'light_metal'),
        box((3.9,5.7,-.68),(12.1,12.5,-.36),'glass')]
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


def main():
    paint()
    models = {'side': sidewall(), 'cooling_intake': cooling_intake(), 'grille': upper_louvre(), 'cab_window': cab_window(),
              'hatch': hatch(), 'cab_wall': plain_upper(),
              'nose': cab_nose(), 'skirt': skirt(), 'tank_side': tank_side(), 'battery_side': battery_side(),
              'reservoir_side': reservoir_side(), 'marker_panel': corner_skin(False), 'desk': corner_skin(True),
              'windscreen': screen_corner(), 'windscreen_s': transposed(screen_corner()), 'windscreen_center': screen_center(),
              'visor': roof_front('corner'), 'visor_s': transposed(roof_front('corner')), 'headlamp': headlamp(),
              'roof_edge': hood_eave(), 'roof': hood_roof(), 'radiator_roof': hood_roof('fan'),
              'cab_roof_edge': cab_eave(), 'cab_roof': cab_roof(),
              'pilot': pilot(), 'diesel': diesel(), 'generator': generator(), 'nose_header': sidewall()}
    for half in ('lower', 'upper'):
        for hinge in ('left', 'right'):
            models[f'door_{half}_{hinge}'] = door_leaf(half, hinge)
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
    for stale in MODELS.glob('df4_*cap_*.json'):
        stale.unlink()
    for name, elems in models.items():
        default = 'roof' if name.startswith(('roof','cab_roof','visor','headlamp','radiator_roof')) else (
            'cast' if name in ('diesel','generator','pilot') else 'green')
        save(name, elems, default, shift=name in ('side','cooling_intake','grille','cab_window','cab_wall','hatch'))


if __name__ == '__main__':
    main()
