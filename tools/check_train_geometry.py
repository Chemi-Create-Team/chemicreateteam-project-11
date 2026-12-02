"""Check the packaged train templates against their baked geometry. Requires Python 3 and nbtlib 2.

Usage: python tools/check_train_geometry.py path/to/platform-doors.jar path/to/create.jar
For a development check, src/main/resources may be used instead of the platform doors jar.
Coordinates are model pixels (16 per block); the schematic is placed one block above the rail block.
"""
import argparse
import gzip
import io
import itertools
import json
import math
from functools import cache
from pathlib import Path
from zipfile import ZipFile

import nbtlib

SY = 1.2984   # the DF4B's upward stretch above the floor (df4_section.SY; 1.15.0: 89.6px above the rail, 62.4px wide)


class Resources:
    def __init__(self, path):
        self.path = path
        self.archive = ZipFile(path) if path.is_file() else None

    @cache
    def read(self, name):
        return self.archive.read(name) if self.archive else (self.path / name).read_bytes()

    @cache
    def json(self, name):
        return json.loads(self.read(name))


def rotate(point, axis, degrees, origin):
    # Cyclic (y,z), (z,x), (x,y) planes follow Minecraft's positive element rotations.
    result = list(point)
    index = 'xyz'.index(axis)
    i, j = (index + 1) % 3, (index + 2) % 3
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    a, b = point[i] - origin[i], point[j] - origin[j]
    result[i], result[j] = origin[i] + c*a - s*b, origin[j] + s*a + c*b
    return result


def corners(low, high):
    return itertools.product(*zip(low, high))


def bounds(points):
    axes = list(zip(*points))
    return [min(v) for v in axes], [max(v) for v in axes]


def merge(boxes):
    return bounds(p for box in boxes for p in box)


class Trains:
    def __init__(self, mod, create):
        self.assets = {'create': Resources(create), 'platform_doors': Resources(mod)}
        self.shapes = self.assets['platform_doors'].json('platform_doors/stock_shapes.json')

    @cache
    def elements(self, model):
        ns, name = model.split(':')
        data = self.assets[ns].json(f'assets/{ns}/models/{name}.json')
        if 'elements' not in data:
            return self.elements(data['parent'])
        return data['elements']

    def variant(self, name, properties):
        ns, block = name.split(':')
        blockstate = self.assets[ns].json(f'assets/{ns}/blockstates/{block}.json')
        # Structure palettes omit defaults (closed Create doors, non-waterlogged, etc.).
        props = dict.fromkeys(('open', 'waterlogged', 'virtual', 'turn'), 'false')
        props.update(visible='true', hinge='left')
        props.update(properties)
        if 'multipart' in blockstate:  # roof parts: the body plus the end caps whose end_a/end_b is set
            return [p['apply'] for p in blockstate['multipart']
                    if all(props.get(k) == v for k, v in p.get('when', {}).items())]
        variants = blockstate['variants']
        choices = [value for key, value in variants.items()
                   if not key or all(props.get(k) == v for k, v in
                                     (condition.split('=') for condition in key.split(',')))]
        if len(choices) != 1:
            raise ValueError((name, properties, choices))
        return choices[0]

    @cache
    def geometry(self, model, y):
        ns, name = model.split(':')
        data = self.assets[ns].json(f'assets/{ns}/models/{name}.json')
        if data.get('loader') == 'neoforge:composite':   # OBJ mesh shell plus JSON details
            return [box for child in data['children'].values() for box in self.geometry(child['parent'], y)]
        if data.get('loader') == 'neoforge:obj':   # mesh: its vertex bounds (OBJ units are blocks of the cell)
            obj = self.assets[ns].read(f"assets/{ns}/{data['model'].split(':')[1]}")
            points = [tuple(16 * float(c) for c in line.split()[1:4]) for line in obj.decode().splitlines() if line.startswith('v ')]
            return [bounds(rotate(p, 'y', -y, (8, 8, 8)) for p in points)]
        boxes = []
        for e in self.elements(model):
            vertices = list(corners(e['from'], e['to']))
            rotation = e.get('rotation', {})
            if rotation.get('angle'):
                assert not rotation.get('rescale'), 'Scaled element rotation is not implemented'
                vertices = [rotate(v, rotation['axis'], rotation['angle'], rotation['origin']) for v in vertices]
            boxes.append(bounds(rotate(v, 'y', -y, (8,8,8)) for v in vertices))
        return boxes

    @cache
    def running_gear(self, style):
        if style != 'create:standard':
            # Mod bogeys: generated static frame OBJ plus wheelsets (tools/generate_df4_bogie.py, Df4BogeyRenderer).
            prefix, height, axles = {'platform_doors:df4_three_axle': ('df4_bogie', .979, (-1.7, 0, 1.7)),
                                     'platform_doors:yw22c_two_axle': ('yw22c_bogie', .904, (-1.3, 1.3)),
                                     'platform_doors:yw22c_two_axle_drive': ('yw22c_drive_bogie', .904, (-1.3, 1.3))}[style]
            result = []
            for name, positions in (('frame', (0,)), ('wheelset', axles)):
                obj = self.assets['platform_doors'].read(f'assets/platform_doors/models/block/{prefix.replace("_drive", "") if name == "wheelset" else prefix}_{name}.obj')
                verts = [tuple(map(float, line.split()[1:4])) for line in obj.splitlines() if line.startswith(b'v ')]
                for pos in positions:
                    dy, dz = (0, 0) if name == 'frame' else (height, pos)
                    result.append(bounds((8+16*x, -16.125+16*(y+dy), 8+16*(z+dz)) for x,y,z in verts))
            return result
        # The native small bogey frame and wheels are rendered from OBJ partials by a BER.
        parts = self.assets['create']
        pitch = 1
        frame_scale = (1-1/512,)*3
        result = []
        for name in ('frame','wheel'):
            obj = parts.read(f'assets/create/models/block/track/bogey/bogey_{name}.obj')
            verts = [tuple(map(float, line.split()[1:4])) for line in obj.splitlines() if line.startswith(b'v ')]
            positions = (0,) if name == 'frame' else (-pitch,pitch)
            for pos in positions:
                if name == 'frame':
                    points = ((x*frame_scale[0],y*frame_scale[1],z*frame_scale[2]) for x,y,z in verts)
                else:
                    points = ((x,y+.75,z+pos) for x,y,z in verts)
                # BogeyStyle.render applies -1.5 - 1/128 block from the block center.
                result.append(bounds((8+16*x, -16.125+16*y, 8+16*z) for x,y,z in points))
        return result

    def cells(self, name):
        """(block id, (x, y, z)) of every block of a template."""
        path = f'data/platform_doors/structure/trains/{name}.nbt'
        template = nbtlib.File.parse(io.BytesIO(gzip.decompress(self.assets['platform_doors'].read(path)))).unpack()
        return [(template['palette'][b['state']]['Name'], tuple(b['pos'])) for b in template['blocks']]

    def measure(self, name):
        path = f'data/platform_doors/structure/trains/{name}.nbt'
        template = nbtlib.File.parse(io.BytesIO(gzip.decompress(self.assets['platform_doors'].read(path)))).unpack()
        body, collision, skin = [], [], []
        coach_windows = {'west': 0, 'east': 0}
        for block in template['blocks']:
            x,y,z = block['pos']
            local = template['palette'][block['state']]
            block_id, props = local['Name'], local.get('Properties', {})
            if block_id.startswith('platform_doors:yw22c_') and block_id.endswith(('window_left', 'window_right')):
                coach_windows[props['facing']] += 1
            if block_id == 'minecraft:gray_concrete':  # the interior floor: a plain full cube
                body.append([[16*x,16*(y+1),16*z], [16*x+16,16*(y+2),16*z+16]])
                collision.append(body[-1])
                continue
            if block_id == 'minecraft:deepslate_tile_slab':  # the YW22C floor in the bogey row: top slabs (1.13.5)
                assert props['type'] == 'top'
                body.append([[16*x,16*(y+1)+8,16*z], [16*x+16,16*(y+2),16*z+16]])
                collision.append(body[-1])
                continue
            states = self.variant(block_id, props)
            if not isinstance(states, list):
                states = [states]
            yaw = states[0].get('y', 0)
            assert not any(state.get('x') for state in states), 'Unexpected pitched blockstate'
            visuals = [box for state in states for box in self.geometry(state['model'], state.get('y', 0))]
            if block_id == 'create:small_bogey':
                assert props['axis'] == 'z'
                style = block.get('nbt', {}).get('BogeyData', {}).get('BogeyStyle', 'create:standard')
                assert style in ('create:standard','platform_doors:df4_three_axle','platform_doors:yw22c_two_axle','platform_doors:yw22c_two_axle_drive')
                visuals += self.running_gear(style)
            def world(box):
                return [[p[0]+16*x,p[1]+16*(y+1),p[2]+16*z] for p in box]
            body.extend(world(box) for box in visuals)
            if block_id != 'platform_doors:yw22c_end_door':   # the end doors' grab irons stand 1.6px outside the skin
                skin.extend(world(box) for box in visuals)
            if block_id.split(':')[1] in self.shapes:
                for s in self.shapes[block_id.split(':')[1]]:
                    collision.append(world(bounds(rotate(p,'y',-yaw,(8,8,8)) for p in corners(s[:3],s[3:]))))
            else:
                # The stock Create chair / closed door geometry bounds are used for native furniture.
                collision.extend(world(box) for box in visuals)
        if name in ('yw22c', 'df4b_yw22c') and tuple(coach_windows.values()) != (26, 26):
            raise ValueError(f'{name} must have thirteen two-block window pairs on each side: {coach_windows}')
        self.skin = merge(skin)
        return merge(body), collision


def aisle_width(boxes, headroom=28.8, floor=32, z0=32, z1=352):
    # Largest straight strip in the corridor, floor (32px: level with the bogey blocks since 1.13.3) to 1.8-block player height through bays 2..21.
    # The floor is cells 1..3 (16..64px); the corridor is the outer cell 48..64 whose centre is 56. Side walls sit in cells 0 and 4.
    left, right = 48, 64
    for a,b in boxes:
        if b[1] <= floor + .00001 or a[1] >= floor + headroom or b[2] <= z0 + .00001 or a[2] >= z1 - .00001:
            continue
        if b[0] <= 56:
            left = max(left,b[0])
        elif a[0] >= 56:
            right = min(right,a[0])
        else:
            return 0
    return right-left


def centre_aisle(boxes, headroom, floor, z0, z1):
    # Straight strip in the middle column (x 32..48px, centre 40) between the seats over z0..z1, floor to floor + headroom.
    # Solids lower than a step (9.6px, the 4px bogey-block threshold at the two bogey cells) are walked over, not around.
    left, right = 32, 48
    for a, b in boxes:
        if b[1] <= floor + 9.6 or a[1] >= floor + headroom or b[2] <= z0 + .00001 or a[2] >= z1 - .00001:
            continue
        if b[0] <= 40:
            left = max(left, b[0])
        elif a[0] >= 40:
            right = min(right, a[0])
        else:
            return 0
    return right - left


def cab_headroom(boxes, floor=48):
    # Floor top is 48px (32px for the DF4B, whose floor is level with the bogey blocks). Lowest overhead surface (anything starting a block or more above the floor) over the three interior
    # columns (x 18..62px, clear of the side plates) in the seat and engine bays z=1..19 (16..320px). Desk, seat and engine tops stand on the floor and the thin door leaves are not ceilings.
    low = min(a[1] for a,b in boxes if a[1] >= floor + 15.9 and b[0]-a[0] > 4 and b[2]-a[2] > 4 and b[0] > 18 and a[0] < 62 and b[2] > 18 and a[2] < 318)
    return low - floor


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mod', type=Path)
    parser.add_argument('create', type=Path)
    args = parser.parse_args()
    trains = Trains(args.mod, args.create)
    track = trains.variant('create:track', {'shape':'zo'})
    rail_head = merge(trains.geometry(track['model'], track.get('y',0)))[1][1]
    print(f'Rail head: {rail_head:.5f}px above track block base')
    # 1.14 bogies: the frames stay under the lowest body edge over them (DF4B bogie skirt solebar 10px, YW22C hem 9px above
    # the bogey cell base), so a bogie turning against the body on a curve never cuts into it; the wheel tread sits on the rail.
    for prefix, hem, axle, radius in (('df4_bogie', 10, .979, .625), ('yw22c_bogie', 5, .904, .55), ('yw22c_drive_bogie', 5, .904, .55)):
        obj = trains.assets['platform_doors'].read(f'assets/platform_doors/models/block/{prefix}_frame.obj')
        top = max(-16.125 + 16*float(line.split()[2]) for line in obj.splitlines() if line.startswith(b'v '))
        tread = -16.125 + 16*(axle - radius) - (rail_head - 16)
        print(f'{prefix}: frame top {top:.2f}px under the {hem}px body edge, tread {tread:+.2f}px from the rail head')
        assert top < hem and abs(tread) < .2
    for name in ('df4b','yw22c','yz22','df4b_yw22c'):
        (low, high), boxes = trains.measure(name)
        width, length, height = high[0]-low[0], high[2]-low[2], high[1]-rail_head
        if name in ('yw22c', 'yz22'):
            print(f'{name}: width incl. the end doors grab irons {width:.2f}px')
            width = trains.skin[1][0] - trains.skin[0][0]
        print(f'{name}: width {width:.2f}px, length {length:.2f}px, height above rail {height:.2f}px')
        # Both cars stand 84px above the rail with their floors level with the bogey blocks: the YW22C has a three-block interior,
        # the DF4B a two-block one whose body above the floor is stretched upwards (SY in generate_df4_bbmodel.py, 1.13.5) to match,
        # and widened by the same ratio (1.13.6): the coach is 52px wide, the DF4B (and so the whole consist) 52 * SY = 61.5px.
        # 1.14: the YW22C's garland ventilators stand about 2.1px over the 84px roof crown.
        assert abs(width-(58.4 if name in ('yw22c', 'yz22') else 62.4)) < 1 and abs(height-(89.6 if name in ('df4b', 'df4b_yw22c') else 80.8)) < 1, f'Outside the specified loading gauge: {name}'
        if name == 'df4b':
            assert 384 <= length <= 400, f'24 cells of 16px plus the nose and pilot, not {length}px'
            clear = cab_headroom(boxes, 32)
            print(f'DF4B clear height above the floor in the cabs and engine room: {clear:.2f}px ({clear/16:.2f} blocks)')
            assert clear >= 28.8, 'The cab needs 1.8 blocks of headroom'
            # Front proportions against the photos: the cab front is 52px wide and stands 61.6px from the pilot's lower edge (the
            # pilot cell starts 16px above the track block base) to the headlamp top; the apron and pilot are the lowest 12px.
            front = high[1] - 16
            print(f'DF4B cab front: {width:.1f}px wide, {front:.1f}px from pilot to headlamp top ({width/front:.2f}), apron+pilot {12/front:.0%}')
            assert 0.74 <= width / front <= 0.84 and 0.14 <= 12 / front <= 0.19, 'The cab front is too tall or its apron too big for the photos'
            # The side skin is a bulged mesh: its outer face sits further in at the eave (y 32) than at the window sill (y 16).
            wall = trains.assets['platform_doors'].read('assets/platform_doors/models/block/stock/df4_cab_wall.obj').decode()
            outer = {}
            for line in wall.splitlines():
                if line.startswith('v '):
                    _, x, y, z = line.split()
                    outer[round(float(y) * 16, 2)] = min(outer.get(round(float(y) * 16, 2), 99), float(z) * 16)
            near = lambda y: outer[min(outer, key=lambda k: abs(k - y))]   # df4_cab_wall is the row 16..32 above the floor, stretched by SY
            tuck = near(32 * SY - 16) - near(16 * SY - 16)
            print(f'DF4B side skin tucks in {tuck:.2f}px from the sill band to the eave')
            assert tuck <= 1.5, 'The DF4B body side must be vertical; only the eave rounds into the roof'
        if name == 'yw22c':
            # 1.15: 28 cells of 16px, the end faces flush with the cell ends and the gangway bellows 6px proud at both ends.
            assert abs(length-460) < .5, f'28 cells of 16px plus the 6px gangway bellows at both ends, not {length}px'
            # Floor top 12px above the bogey-row base (the schematic row 0 starts at 16px), ceiling 52px: bays z=2..25 (32..416px).
            floor, ceiling = 16 + 12, 16 + 52
            width = aisle_width(boxes, 28.8, floor, 32, 416)
            print(f'Straight sleeper aisle at standing height: {width:.2f}px (player 9.60px)')
            assert width >= 9.6
            width = aisle_width(boxes, ceiling - floor, floor, 32, 416)
            print(f'Straight sleeper aisle up to the 52px ceiling: {width:.2f}px')
            assert width >= 9.6, 'The sleeper interior must be 2.5 blocks tall'
            # Lowest overhead solid over the three interior columns (x 16..64px) in the bays: the roof shoulders start at the ceiling line.
            low = min(a[1] for a, b in boxes if a[1] >= 16 + 48 - .01 and b[0] > 16 and a[0] < 64 and b[2] > 32 and a[2] < 416)
            print(f'Sleeper clear height above the floor: {low - floor:.2f}px ({(low - floor) / 16:.2f} blocks)')
            assert low - floor >= 40 - .01, 'The sleeper needs 2.5 blocks of clear height'
            # Berth tops above the floor (lower 8, middle 22, upper 32.5px): the collision tops of the stack at x=1 (16..32px).
            tops = sorted({round(b[1] - floor, 1) for a, b in boxes if 16 <= a[0] < 33 and b[0] <= 48 and a[2] >= 48 and b[2] <= 80 and 29 < b[1] < 62})
            print(f'Berth bedding tops above the floor: {tops}')
            assert any(abs(t - 8.3) < .5 for t in tops) and any(abs(t - 22.3) < .5 for t in tops) and any(abs(t - 32.8) < .5 for t in tops)
            # The underfloor equipment stands at least half a block clear of the bogie frame ends (+-1.94 blocks about the bogey centre).
            cells = trains.cells(name)
            bogeys = [z for blk, (x, y, z) in cells if blk == 'create:small_bogey']
            equipment = [z for blk, (x, y, z) in cells if blk.split(':')[1] in ('yw22c_battery_box', 'yw22c_water_tank', 'yw22c_air_reservoir', 'yw22c_pipe_box')]
            gap = min(abs(z - b) - 1.94 - .5 for z in equipment for b in bogeys)   # equipment cell edge to the frame end, in blocks
            print(f'Underfloor equipment clear of the bogie frame ends: {gap * 16:.1f}px (needs 8px)')
            assert gap >= .5 - 1e-4 and len(bogeys) == 2
        if name == 'yz22':
            # Seat coach: same body as the sleeper. Seats in the outer columns (x=0, 2) at z=3..24 facing in pairs, aisle in the middle column.
            assert abs(length-460) < .5, f'28 cells of 16px plus the 6px gangway bellows at both ends, not {length}px'
            floor, ceiling = 16 + 12, 16 + 52
            width = centre_aisle(boxes, 28.8, floor, 48, 400)
            print(f'Straight seat-coach aisle at standing height: {width:.2f}px (player 9.60px)')
            assert width >= 9.6
            width = centre_aisle(boxes, ceiling - floor, floor, 48, 400)
            print(f'Straight seat-coach aisle up to the 52px ceiling: {width:.2f}px')
            assert width >= 9.6
            low = min(a[1] for a, b in boxes if a[1] >= 16 + 48 - .01 and b[0] > 16 and a[0] < 64 and b[2] > 48 and a[2] < 400)
            print(f'Seat coach clear height above the floor: {low - floor:.2f}px ({(low - floor) / 16:.2f} blocks)')
            assert low - floor >= 40 - .01
            cells = trains.cells(name)
            seats = sorted(z for blk, (x, y, z) in cells if blk == 'platform_doors:hard_seat')
            windows = sorted({z for blk, (x, y, z) in cells if blk.startswith('platform_doors:yz22_window')})
            print(f'Seats: {len(seats)} in {len(set(seats))} rows, table windows over z={windows[0]}..{windows[-1]}')
            assert len(seats) == 44 and set(seats) == set(windows) == set(range(3, 25)), 'One table window pair per seat bay'
            rest = trains.variant('platform_doors:hard_seat', {'facing': 'north', 'aisle': 'right'})
            legs = min(a[1] for a, b in trains.geometry(rest['model'], rest.get('y', 0)))
            print(f'Seat legs reach {32 + legs - floor:+.1f}px from the floor top; cushion top {32 + 8 - floor:.0f}px above it')
            assert abs(32 + legs - floor) < .01, 'The seat legs must stand on the 12px floor'

