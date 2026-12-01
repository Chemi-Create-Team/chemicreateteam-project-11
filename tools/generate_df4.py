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
    colors = {'green': '386546', 'light_green': '6d9476', 'belt': 'b2cbb1',
              'roof': '898a7d', 'roof_seam': '777b72', 'seal': '222e30',
              'metal': '666d68', 'light_metal': 'b0b2a4', 'sill': '414941',
              'cab': '859186', 'cab_wall': 'a4ab97', 'red': 'a34639', 'plow': 'c8472a',
              'engine': '595950', 'cast': '3a3e39', 'pipe': '73776c', 'lens': 'f2e4a7'}
    for name, color in colors.items():
        texture(name, art(name, color, 4))
    body = art('panel', colors['green'], 3)
    line(body, 0, 0, 0, 15, '365e42')
    line(body, 1, 1, 1, 14, '406f4e')
    dot(body, 1, 1, '608265')
    dot(body, 1, 14, '304c38')
    texture('panel', body)
    # Square hood louvre: slats run across, each a light lip over a dark gap.
    grille = art('grille', '2f5039', 3)
    for y in range(0, 16, 2):
        line(grille, 0, y, 15, y, '5f8a6a')
        line(grille, 0, y + 1, 15, y + 1, '1c3025')
    texture('grille', grille)
    # Mid-grey riveted underframe plate hanging under the body down to the bogie top.
    under = art('underframe', 'a3a79e', 3)
    line(under, 0, 0, 15, 0, 'c0c3b8')
    line(under, 0, 15, 15, 15, '757a72')
    for x in (2, 6, 10, 14):
        dot(under, x, 7, 'd0d3c8'); dot(under, x, 8, '6d726a')
    texture('underframe', under)
    # Tall vertical louvre slats of the lower engine-room panels.
    louvre = art('louvre', '3a5a44', 3)
    for x in range(0, 16, 2):
        rect(louvre, x, 0, x, 15, '1d3527')
        rect(louvre, x + 1, 0, x + 1, 15, '4c7a59')
    texture('louvre', louvre)
    # The pale waist stripe sweeps down towards the rail emblem at the centre of the nose.
    for name, mirrored in [('wing_port', True), ('wing_starboard', False)]:
        wing = art(name, colors['green'], 3)
        for i in range(16):
            row = 1 + (i // 6) + max(0, i - 10) // 3
            x = 15 - i if mirrored else i
            line(wing, x, row, x, row + 2, colors['belt'])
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
    used = {v['texture'][1:] for e in elements for v in e['faces'].values()} | {particle}
    textures = {key: 'platform_doors:block/stock/df4_' + key for key in sorted(used)}
    textures['particle'] = '#' + particle
    model = {'parent': 'minecraft:block/block', 'render_type': 'minecraft:cutout',
             'textures': textures, 'elements': elements}
    (MODELS / f'df4_{name}.json').write_text(json.dumps(model, separators=(',', ':')) + '\n')


def sidewall():
    return [
        box((0, 0, -1.75), (16, 16, 1), 'panel', faces={'south': 'cab_wall'}),
        box((0, 12.3, -1.95), (16, 14.75, -1.75), 'belt'),
    ]


def skirt():
    # Green lower body side with a thin mint stripe, hanging to a 5px light-grey solebar at the bogey top.
    return [box((0,0,14.25),(16,16,16),'panel',faces={'south':'cab_wall'}),
            box((0,1.4,14.1),(16,2.3,14.25),'belt'),
            box((0,-4,14.1),(16,0,16),'underframe')]


def tank_side():
    # Skirted side panel plus the light-grey fuel tank slung under the floor (an octagonal section, three straps per block).
    tank = [box((0,-12,14.8),(16,-3.5,32),'underframe'), box((0,-13,16.8),(16,-12,30),'underframe'),
            box((0,-12.8,14.8),(16,-12,16.8),'underframe')]
    for x in (0, 7.4, 15):
        tank.append(box((x,-12,14.6),(x+1,-3.5,32),'metal'))
    return skirt() + tank


def cooling_intake():
    # Two tall louvre panels per block between green posts.
    elements = [box((0,0,-1.75),(16,2.25,1),'green'),
                box((0,2.25,-1.75),(1,11.8,1),'panel'), box((15,2.25,-1.75),(16,11.8,1),'panel'),
                box((7.4,2.25,-1.75),(8.6,11.8,1),'panel'),
                box((0,11.8,-1.75),(16,12.3,1),'green'), box((0,12.3,-1.95),(16,14.75,1),'belt'),
                box((0,14.75,-1.75),(16,16,1),'green')]
    for lo, hi in ((1, 7.4), (8.6, 15)):
        elements.append(box((lo,2.25,-.55),(hi,11.8,1),'louvre',
                            faces={'north':('louvre',[0,0,hi-lo,16]), 'south':('louvre',[0,0,hi-lo,16])}))
    return elements


def upper_side(glazed):
    panels = [box((0, 0, -1.75), (16, 2.25, 1.35), 'green', faces={'south': 'cab_wall'}),
              box((0, 13.4, -1.75), (16, 16, 1.35), 'green', faces={'south': 'cab_wall'})]
    if glazed is None:
        return [box((0, 0, -1.75), (16, 16, 1.35), 'panel', faces={'south': 'cab_wall'})]
    if glazed:
        panels.extend([box((0, 2.25, -1.45), (1.4, 13.4, 1.35), 'seal'),
                       box((14.6, 2.25, -1.45), (16, 13.4, 1.35), 'seal'),
                       box((1.4, 2.25, -.3), (14.6, 13.4, 0), 'glass',
                           faces={'north': stamp('glass'), 'south': stamp('glass')}),
                       box((1.4, 2.25, -1.5), (14.6, 2.85, 1.2), 'light_metal')])
        for x in (.3, 14.9):  # grab rails flush with the 52px outline
            panels.append(box((x, 1.5, -2), (x + .8, 15.5, -1.3), 'light_metal'))
    else:
        # Two square louvre panels per block, 6.5px wide and 9px tall, between posts.
        panels.extend([box((0, 2.25, -1.65), (1, 13.4, 1.35), 'panel'),
                       box((15, 2.25, -1.65), (16, 13.4, 1.35), 'panel'),
                       box((7.5, 2.25, -1.65), (8.5, 13.4, 1.35), 'panel'),
                       box((1, 2.25, -1.45), (15, 3.5, 1.35), 'green'),
                       box((1, 12.5, -1.45), (15, 13.4, 1.35), 'green')])
        for lo, hi in ((1, 7.5), (8.5, 15)):
            panels.append(box((lo, 3.5, -.55), (hi, 12.5, 1), 'grille',
                              faces={'north': ('grille',[0,0,16,16]), 'south': ('grille',[0,0,16,16])}))
    return panels


def cab_nose():
    nose = [box((0, 0, -1.75), (16, 16, 1.25), 'green', faces={'south':'cab_wall'}),
            box((0, 0, -2), (16, 3, -1.75), 'underframe'),
            box((0, 8.95, -1.95), (16, 11.15, -1.75), 'belt'),
            box((0, 1.5, -1.9), (16, 2.25, -1.75), 'light_green'),
            box((4.75, 6.4, -2.1), (11.25, 13, -1.95), 'green', faces={'north':stamp('emblem')}),
            box((2.6, 1.6, -2.2), (13.4, 5, -1.75), 'metal',
                faces={'north':('number', [0, 2, 16, 13])})]
    return nose


def corner_skin(port):
    # The port cheek carries the driver's worktop. The other cheek closes the right side of the nose.
    def xspan(lo, hi):
        return (lo, hi) if port else (16-hi, 16-lo)
    def wrapped(lo, hi, y1, y2, z1, z2, mat, **kw):
        x1, x2 = xspan(lo, hi)
        return box((x1, y1, z1), (x2, y2, z2), mat, **kw)
    sections = [wrapped(2,16,0,16,-1.75,1.25,'green',
                        faces={'north':stamp('wing_port' if port else 'wing_starboard'), 'south':'cab_wall'}),
                wrapped(2,16,0,3,-2,-1.75,'underframe'),
                wrapped(2,16,1.5,2.25,-1.9,-1.75,'light_green')]
    for y1, y2, skin, edge in ((0, 3, 'underframe', -2), (3, 12.3, 'green', -1.75),
                               (12.3, 14.75, 'belt', -1.95), (14.75, 16, 'green', -1.75)):
        sections.extend([wrapped(edge, 1.25, y1, y2, 2, 16, skin, faces={'east' if port else 'west':'cab_wall'}),
                         wrapped(1, 3, y1, y2, -.8, 2.5, skin), wrapped(-.8, 1.35, y1, y2, 1, 3, skin)])
    sections.append(wrapped(-1.9,-1.75,4.2,10.6,4,15,'green',
                            faces={'west' if port else 'east':stamp('cab_number')}))
    sections.extend([wrapped(4, 12.4, 6, 10.5, -2.3, -1.6, 'light_metal'),
                     wrapped(4.8, 11.6, 6.6, 10, -2.5, -2.3, 'seal'),
                     wrapped(5.1, 8.25, 7.0, 9.65, -2.7, -2.5, 'lens', faces={'north':stamp('lamp')}),
                     wrapped(8.55, 11.25, 7.0, 9.65, -2.7, -2.5, 'red')])
    if port:
        sections.extend([box((1.5, 0, 2), (14.5, 8.2, 9.8), 'cab'),
                         box((1.2, 8.2, 1.4), (15.3, 9.1, 12.4), 'light_metal',
                             faces={'up':stamp('switches')}),
                         box((1.65, 9.1, 2.25), (8.1, 13.3, 3.7), 'metal',
                             faces={'south':stamp('instruments')}, rotate=('x',-22.5,[8,9.1,3.7])),
                         box((8.1, 9.1, 2.25), (14.9, 13.3, 3.7), 'metal',
                             faces={'south':stamp('meters')}, rotate=('x',-22.5,[8,9.1,3.7])),
                         box((10.1, 11.2, 1.0), (10.9, 13.9, 2.1), 'seal'),
                         box((8.3, 13.9, 1.6), (13.4, 17.7, 2.6), 'seal', faces={'south':stamp('recorder')}),
                         box((2.4, 9.1, 7.2), (4.1, 9.65, 10.8), 'seal'),
                         box((2.85, 9.65, 8.1), (3.6, 12.7, 8.9), 'metal', rotate=('x',22.5,[3,9.65,8.5])),
                         box((2.55, 12.5, 9.1), (3.9, 14.0, 10.5), 'light_metal')])
    return sections


def screen(center):
    elements = []
    def strip(a, b, mat, **kw):
        elements.append(box(a,b,mat,**kw))
    if center:
        strip((0,0,-1.75),(16,1.5,1.5),'green')
        strip((0,14.5,3.5),(16,16,7.8),'green')
    for on_side in ([False] if center else [False, True]):
        rotate = ('z', -22.5, [-.5,1.5,8]) if on_side else ('x',22.5,[8,1.5,-.5])
        def segment(lo,hi,y1,y2,z1,z2,mat,**kwargs):
            if on_side: strip((z1,y1,lo),(z2,y2,hi),mat,rotate=rotate,**kwargs)
            else: strip((lo,y1,z1),(hi,y2,z2),mat,rotate=rotate,**kwargs)
        start = 0 if center else 2.7
        face = 'west' if on_side else 'north'
        inside = 'east' if on_side else 'south'
        segment(start,16,1.45,2.4,-.95,.75,'seal')
        segment(start,16,15,16.5,-.95,.75,'seal')
        segment(start,16,2.4,15,-.5,.0,'glass',
                faces={face:stamp('glass' if center else 'wiper'), inside:stamp('glass' if center else 'wiper')})
        if center: segment(7.25,8.75,2.4,15,-1.0,1.0,'seal')
        else:
            segment(2.7,4.35,2.35,15,-1.1,1.25,'green')
            if on_side: segment(14.8,16,2.35,15,-1,2,'green')
    if not center:
        strip((2.5,0,-1.75),(16,1.5,1.5),'green')
        strip((-1.75,0,2.5),(1.5,1.5,16),'green')
        strip((2.5,14.5,3.5),(16,16,7.8),'green')
        strip((3.5,14.5,2.5),(7.8,16,16),'green')
        for i in range(4):
            offset = i * 1.2
            strip((-.9+offset,i*4,-.9+offset),(4.3+offset,(i+1)*4,2.7+offset),'green')
            strip((-.9+offset,i*4,2.7+offset),(2.7+offset,(i+1)*4,4.3+offset),'green')
    return elements


def forehead_edge(x0, x1):
    # Car-end cap of the shoulder: green, stepping up into the grey roof behind it.
    return [box((x0,0,-1.98),(x1,7,16),'green',faces={'down':'cab_wall','up':'green'}),
            box((x0,7,.5),(x1,9.5,16),'green'), box((x0,9.5,4.5),(x1,11,16),'green')]


def forehead(z0, z1, near):
    # Car-end cap of the crown: green forehead, 2px deep, curving up into the grey crown (steps face the nose).
    a, b = (z0, z1) if near == 'low' else (z1, z0)
    def zr(d0, d1): return tuple(sorted((a + (b - a) * d0, a + (b - a) * d1)))
    return [box((0,0,z0),(16,7,z1),'green',faces={'down':'cab_wall','up':'green'}),
            box((.5,7,zr(.5,1)[0]),(15.5,9.5,zr(.5,1)[1]),'green'),
            box((1.5,9.5,zr(.9,1)[0]),(14.5,11,zr(.9,1)[1]),'green')]


def roof_edge(x0=0, x1=16):
    # Green skirt of the roof, then a stepped, rounded light-grey shoulder rising to the crown (12.5px).
    return [box((x0,0,-1.98),(x1,5,16),'green',faces={'down':'cab_wall','up':'roof'}),
            box((x0,4.6,-2),(x1,5.3,-1.8),'roof_seam'),
            box((x0,5,.5),(x1,8,16),'roof'),
            box((x0,8,4.5),(x1,10.5,16),'roof'),
            box((x0,10.5,9),(x1,12.5,16),'roof')]


def roof(center='plain', z0=0, z1=16):
    group = [box((0,0,z0),(16,12.5,z1),'roof',faces={'down':'cab_wall'})]
    if center == 'cap': return forehead(z0, z1, 'low' if z0 < 0 else 'high')
    if center == 'fan':
        group.append(box((.7,12.5,.65),(15.3,13.5,15.35),'roof_seam',faces={'up':stamp('roof_fan')}))
    elif center == 'headlamp':
        # Green forehead below, then the lamp on the grey roof front (scaled 0.75, centred 8.4px up).
        k, cy = .75, 6.4
        for width,height in ((8,4.2),(6.6,6.6),(4.4,8.55)):
            group.append(box((8-width*k/2,cy-height*k/2,-2.05),(8+width*k/2,cy+height*k/2,.05),'roof_seam',faces={'north': None}))
        # Axis-aligned strips form one faceted bezel with no coincident front faces.
        widths=[(-3.5,-2.5,4.1),(-2.5,-1.6,5.8),(-1.6,1.6,6.8),(1.6,2.5,5.8),(2.5,3.5,4.1)]
        for a,b,h in widths:
            group.append(box((8+a*k,cy-h*k/2,-2.1),(8+b*k,cy+h*k/2,-1.95),'metal'))
        for a,b,h in [(-2.6,-1.7,3.3),(-1.7,1.7,4.9),(1.7,2.6,3.3)]:
            group.append(box((8+a*k,cy-h*k/2,-2.28),(8+b*k,cy+h*k/2,-2.1),'lamp'))
    else:
        group.append(box((2,12.5,z0),(14,13.5,z1),'roof_seam'))
        group.append(box((0,12.5,.05),(16,13.05,1.05),'roof_seam'))
    return group


def pilot():
    # Red-orange snowplough, low and wide, in front of the deck; dark coupler between the beams.
    elements=[box((-14,10.5,1),(30,15.5,7),'underframe'),
              box((-13.4,15.5,-.45),(29.4,18.2,3.5),'plow'),
              box((-14.6,18.2,-.45),(30.6,21.5,3.5),'plow'),
              box((-16,21.5,-.45),(32,24.5,3.5),'plow'),
              box((4.5,8.9,-4.6),(11.5,13.9,4),'cast'),
              box((3.5,9.5,-6),(8,15,-3.65),'seal'),box((8,9.5,-6),(12,11.4,-3.65),'seal')]
    for y in [1,4.1,7.2]:
        elements.append(box((-13.2,y,-.35),(29.2,y+1.6,1.1),'plow'))
    for x in [-14,-4,7,17.5,28.5]:
        elements.append(box((x,1,1.1),(x+1.45,11,2.65),'plow'))
    return elements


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
        leaf += [box((0,12.3,-1.95),(16,14.75,-1.65),'belt'),
                 box((handle,5,-2.0),(handle+.9,11,-1.65),'light_metal'), box((handle-.5,10.4,-1.95),(handle+1.4,11.2,-1.65),'light_metal'),
                 box((handle-.5,4.8,-1.95),(handle+1.4,5.6,-1.65),'light_metal')]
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
    models = {'side': sidewall(), 'cooling_intake': cooling_intake(), 'grille': upper_side(False), 'cab_window': upper_side(True),
              'nose': cab_nose(), 'skirt': skirt(), 'tank_side': tank_side(), 'marker_panel': corner_skin(False), 'desk': corner_skin(True),
              'windscreen': screen(False), 'windscreen_center': screen(True), 'roof_edge': roof_edge(),
              'roof': roof(), 'headlamp': roof('headlamp'), 'radiator_roof': roof('fan'),
              'pilot': pilot(), 'diesel': diesel(), 'generator': generator()}
    models.update({'roof_edge_cap_a': forehead_edge(-2, 0), 'roof_edge_cap_b': forehead_edge(16, 18),
                   'cab_wall': upper_side(None),
                   'roof_cap_a': roof('cap', -2, 0), 'roof_cap_b': roof('cap', 16, 18), 'nose_header': sidewall()})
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
    for name, elems in models.items():
        default = 'roof' if name.startswith(('roof','headlamp','radiator_roof')) else (
            'cast' if name in ('diesel','generator','pilot') else 'green')
        save(name, elems, default, shift=name in ('side','cooling_intake','grille','cab_window','cab_wall'))


if __name__ == '__main__':
    main()
