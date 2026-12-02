"""Regenerate the three downloadable Create schematics. Requires Python 3 and nbtlib 2."""
import gzip
import io
from pathlib import Path

from nbtlib import Compound, Double, File, Float, Int, List, String

OUT = Path(__file__).resolve().parents[1] / "src/main/resources/data/platform_doors/structure/trains"


FLOOR = ("minecraft:gray_concrete", ())  # the interior floor: an ordinary grey smooth block
SLAB = ("minecraft:deepslate_tile_slab", (("type", "top"), ("waterlogged", "false")))  # what FLOOR becomes in the floor row


def part(name, facing, **flags):
    # Boolean states of the skirted side panel and the header-capable end/nose part are always written out.
    if name in ("df4_side", "yw22c_side"):
        flags.setdefault("skirt", "false")
    if name in ("df4_nose", "yw22c_end"):
        flags.setdefault("header", "false")
    return ("platform_doors:" + name, tuple(sorted({"facing": facing, **flags}.items())))


def create(name, **properties):
    return ("create:" + name, tuple(sorted(properties.items())))


def wall_x(x):
    # Side walls stand in the column outside the 3-wide floor; their models are drawn back over the floor edge.
    return x - 1 if x == 0 else x + 1


# Roof parts and the length axis they grow along when they have no neighbour (model-local x for eaves, z for roofs).
ROOFS = {"yw22c_roof", "yw22c_vented_roof", "yw22c_garland_roof"}
EAVES = {"yw22c_eave"}
STEP = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
CLOCKWISE = {"north": "east", "east": "south", "south": "west", "west": "north"}
OPPOSITE = {"north": "south", "south": "north", "east": "west", "west": "east"}


def put(blocks, pos, state):
    if pos in blocks:
        raise ValueError(f"Two parts try to occupy {pos}")
    blocks[pos] = state


def door(blocks, x, z, outward, hinge_side=None, block="swing_door", y0=2):
    # A door's model occupies the outside of the side cell when its facing points inward.
    inward = {"north": "south", "south": "north", "east": "west", "west": "east"}[outward]
    for y, half in ((y0, "lower"), (y0 + 1, "upper")):
        if hinge_side is None:
            put(blocks, (x, y, z), create("train_door", half=half, facing=inward))
        else:
            # The hinge is on the player's right when walking in through the door: that is the clockwise neighbour.
            clockwise = {"north": "east", "east": "south", "south": "west", "west": "north"}[inward]
            hinge = "right" if clockwise == hinge_side else "left"
            put(blocks, (x, y, z), ("platform_doors:" + block, (("facing", inward), ("half", half), ("hinge", hinge))))


def deck(length, bogeys, side):
    # Grey floor in the three inner columns; the outer cells at floor level hold the side panel as the dark underframe band
    # (skirt=true), so the walls above stand on it and the body is joined to the floor by face contact.
    blocks = {}
    for z in range(length):
        for x in range(3):
            put(blocks, (x, 1, z), FLOOR)
        put(blocks, (-1, 1, z), part(side, "west", skirt="true"))
        put(blocks, (3, 1, z), part(side, "east", skirt="true"))
    for z in bogeys:
        put(blocks, (1, 0, z), create("small_bogey", axis="z"))
    return blocks


# Lower equipment-room row of the hood, cells 4..19 (the same from both ends): louvre doors by the cabs, hatches between.
HOOD_LOWER = {z: n for z, n in zip(range(4, 20), "IISHSSSSSSSSHSII")}
LOWER = {"I": "df4_cooling_intake", "S": "df4_side", "H": "df4_hatch"}


def locomotive():
    length = 24   # 1.15.0: coupling pitch 25 blocks = 24 cells + the 1-block gap of the consist; bogeys in cells 5 and 18
    bogeys = (5, 18)
    blocks = deck(length, bogeys, "df4_side")
    # The curved cab front narrows towards the nose: the flat side skirt panels and the outer floor cubes of the two end cells
    # would stick out of it, so only the centre floor cube (hidden behind the front) holds the nose to the deck.
    for z in (0, length - 1):
        del blocks[-1, 1, z], blocks[3, 1, z], blocks[0, 1, z], blocks[2, 1, z]
    # Underframe between the bogies, from the side panels: battery boxes, the fuel tank (4 cells, symmetric about its centre), air
    # reservoirs (light grey / light green). 1.15: the bogies are ~5 blocks long (frame ends 2.5 blocks from the bogey centre):
    # a cell within 2.6 blocks of a bogey centre has the shallow bogie skirt, the equipment stands at least 0.4 block clear of the
    # bogie ends (cells 9..14), also on curves.
    for z in range(1, length - 1):
        if any(z + 1 > b + .5 - 2.6 and z < b + .5 + 2.6 for b in bogeys):
            name = "df4_bogie_skirt"
        elif 9 <= z <= 14:
            name = "df4_battery_side" if z == 9 else "df4_reservoir_side" if z == 14 else "df4_tank_side"
        else:
            continue   # keeps the deck's plain side panel (the cell next to the pilot)
        blocks[-1, 1, z], blocks[3, 1, z] = part(name, "west"), part(name, "east")
    for z, end, driver, marker, port, starboard in (
        (0, "north", 0, 2, "north", "east"), (length - 1, "south", 2, 0, "south", "west")
    ):
        put(blocks, (1, 0, z), part("df4_pilot", end))
        for x, name in ((driver, "df4_desk"), (marker, "df4_marker_panel"), (1, "df4_nose")):
            put(blocks, (x, 2, z), part(name, end))
        for x, direction in ((driver, port), (marker, starboard)):
            put(blocks, (x, 3, z), part("df4_windscreen", direction))
            put(blocks, (x, 4, z), part("df4_visor", direction))
        put(blocks, (1, 3, z), part("df4_windscreen_center", end))
    cabs = (1, 2, 3, length - 4, length - 3, length - 2)
    last = length - 1
    # Hood upper row (z 4..19, mirror symmetric): square windows (W) alternating with the louvred grille panels (M), the small window (S,
    # straddling the two middle cells, front half then rear half) in the centre.
    upper = dict(zip(range(4, 20), "WMWMMMMSsMMMMWMW"))
    for z in range(length):
        cab = z in cabs
        for x, outward in ((0, "west"), (2, "east")):
            if z in (0, last):
                continue
            put(blocks, (x, 4, z), part("df4_cab_roof_edge" if cab else "df4_roof_edge", outward))
            if z in (2, last - 2):   # the door is right behind the cab side window (side-view photo)
                door(blocks, x, z, outward, "north" if z == 2 else "south", "df4_door")
                continue
            # Cab: side window next to the front, the door right behind it, then a plain wall with the number; hood: louvre doors
            # and hatches under windows and mesh louvres.
            lower = ("df4_side_number" if z in (3, last - 3) else "df4_side") if cab else \
                "df4_side_depot" if z == 11 else LOWER[HOOD_LOWER[z]]
            put(blocks, (wall_x(x), 2, z), part(lower, outward))
            if cab:
                top = "df4_cab_window" if z in (1, last - 1) else "df4_cab_wall"
            else:
                kind = upper[z]
                # Seen from outside the west wall's lower-z block is on the left, so the two halves swap on the east wall.
                top = {"W": "df4_side_window", "M": "df4_grille",
                       "S": "df4_small_window_l" if x == 0 else "df4_small_window",
                       "s": "df4_small_window" if x == 0 else "df4_small_window_l"}[kind]
            put(blocks, (wall_x(x), 3, z), part(top, outward))
        if z in (0, last):
            roof = "df4_headlamp"
        else:
            roof = "df4_cab_roof" if cab else "df4_radiator_roof" if 14 <= z <= 16 else "df4_roof"
        put(blocks, (1, 4, z), part(roof, "south" if z == last else "north"))
    # Controls face their driver, matching Create's CarriageContraption.inControl check.
    for z, facing in ((1, "south"), (last - 1, "north")):
        put(blocks, (1, 2, z), create("controls", facing=facing))
    for z in (2, last - 2):
        put(blocks, (1, 2, z), create("brown_seat"))
    for z in (6, 7, 16, 17):
        put(blocks, (1, 2, z), part("df4_generator", "north"))
    for z in range(8, 16):
        put(blocks, (1, 2, z), part("df4_diesel", "north"))
    # The DF4B's floor sits level with the bogey blocks (a Create bogey stands on the rail, one block above the track block):
    # the body is one block lower than the coach's. The bogey cells and the pilot cells replace the centre floor cube there.
    for z in (0, *bogeys, last):
        del blocks[1, 1, z]
    blocks = {(x, y - 1 if y else 0, z): state for (x, y, z), state in blocks.items()}
    # 1.14: top slabs like the coach's, so the bigger bogies show under the shallow skirt instead of behind full floor cubes.
    for pos, state in blocks.items():
        if state == FLOOR:
            blocks[pos] = SLAB
    return blocks, length, "platform_doors:df4_three_axle"


def upper_wall(x, z):
    # Continuous run of two-block windows over z=1..26, left/right halves alternating with no wall between pairs. The corridor-side
    # (x=2) pairs over the folding seats (the gap cell of a bay) also carry the folding table: all pairs but every third.
    first = (z - 1) % 2 == 0
    # Seen from outside the car the lower-z block is on the left of the west wall and on the right of the east wall.
    half = "left" if first == (x == 0) else "right"
    aisle = "aisle_" if x == 2 and (z - 1) // 2 % 3 != 0 else ""
    return f"yw22c_{aisle}window_{half}"


def seat_wall(x, z):
    # The seat coach has one two-block window per seat bay (3,4)..(23,24) with a table between the facing seats; the washroom
    # pairs (1,2) and (25,26) keep the plain sleeper window.
    first = (z - 1) % 2 == 0
    half = "left" if first == (x == 0) else "right"
    return ("yz22_window_" if 3 <= z <= 24 else "yw22c_window_") + half


def hard_seat(facing, x):
    # The seat's aisle side is the passenger's side towards the middle column (x=1): west column x=0 is east of the wall.
    right = {"north": "east", "south": "west"}[facing]
    toward_aisle = "east" if x == 0 else "west"
    return ("platform_doors:hard_seat", (("aisle", "right" if right == toward_aisle else "left"), ("facing", facing)))


# Vestibule corners (x = 0 west / 2 east, z = 0 north end / 27 south end): facing, hinge of the L-shaped end door (door/EndDoorBlock).
END_DOORS = {(0, 0): ("east", "left"), (0, 27): ("east", "right"), (2, 0): ("west", "right"), (2, 27): ("west", "left")}
# Underfloor equipment between the bogies (cells 6..21, both sides alike, mirror symmetric about the middle of the car).
UNDER = {6: "battery_box", 7: "battery_box", 20: "battery_box", 21: "battery_box", 9: "air_reservoir", 18: "air_reservoir",
         11: "water_tank", 12: "water_tank", 15: "water_tank", 16: "water_tank", 13: "pipe_box", 14: "pipe_box"}


def coach(seat=False):
    # 1.15: 28 cells z=0..27 (coupling pitch 29 blocks with the gap of the consist), 3.65 blocks wide (58.4px), 80.8px above the rail.
    # Rows: 0 bogey row (floor part 12px high, hem 5px, underframe equipment), 1-2 the interior (floor top 12px, ceiling 52px), 3 the
    # roof (eave shoulders and crown stand in the row-3 cells and are drawn up to 68px, ventilators to 70.4px).
    # z map: 0/27 vestibules (L-shaped end doors in the corner cells, gangway swing door and bellows in the middle), 1/26 washstands,
    # 2..25 eight berth bays of three cells (stack, aisle gap with the folding seat, stack), windows over 1..26, bogeys at 3 and 24.
    length = 28
    bogeys = {3: "platform_doors:yw22c_two_axle", 24: "platform_doors:yw22c_two_axle_drive"}
    blocks = {}
    for z in range(length):
        for x in range(3):
            put(blocks, (x, 0, z), part("coach_floor", "north"))
    for z in bogeys:
        del blocks[1, 0, z]
        put(blocks, (1, 0, z), create("small_bogey", axis="z"))
    for z in range(length):
        for x, outward in ((0, "west"), (2, "east")):
            wx = wall_x(x)
            put(blocks, (x, 3, z), part("yw22c_eave", outward))
            put(blocks, (wx, 3, z), part("yw22c_upper_side", outward))
            if z in (0, length - 1):
                # The end door fills the corner cell (rows 1-2); the wall cell outside it stays empty (the doorway) over a step.
                facing, hinge = END_DOORS[x, z]
                for y, half in ((1, "lower"), (2, "upper")):
                    put(blocks, (x, y, z), ("platform_doors:yw22c_end_door", (("facing", facing), ("half", half), ("hinge", hinge))))
                put(blocks, (wx, 0, z), part("yw22c_door_step", outward))
            else:
                put(blocks, (wx, 0, z), part("yw22c_" + UNDER.get(z, "hem"), outward))
                put(blocks, (wx, 1, z), part(("yz22_marked_side" if seat else "yw22c_marked_side") if z == 4 else "yw22c_side", outward))
                put(blocks, (wx, 2, z), part((seat_wall if seat else upper_wall)(x, z), outward))
        # Garland ventilators on every other crown cell (mirror symmetric), fan grilles kept at 5/13/14/22.
        crown = "yw22c_vented_roof" if z in (5, 13, 14, 22) else \
            "yw22c_garland_roof" if min(z, length - 1 - z) % 2 == 0 and 2 <= z <= length - 3 else "yw22c_roof"
        put(blocks, (1, 3, z), part(crown, "north"))
    door(blocks, 1, 0, "north", "west", y0=1)
    door(blocks, 1, length - 1, "south", "west", y0=1)
    # Eight open bays: two stacks of three bunks (lower in row 1, middle and upper in row 2) with a folding seat in the aisle gap
    # between them, and a continuous aisle at x=2. The washstands stand in the cells next to the vestibules.
    # The YZ22 seat coach instead has eleven bays z=3..24 of two cells: a seat in each outer column (x=0, 2) at z0 facing south and
    # one at z0+1 facing north (they face each other, a table on the window between them) and the aisle in the middle column;
    # z=2 and 25 stay free so the aisle reaches the washstands' passage beside the vestibule.
    for z0 in () if seat else range(2, 26, 3):
        # 1.15.8 semi-compartments: each stack carries the partition on its back (a: towards -z, b: towards +z).
        for z, w in ((z0, "a"), (z0 + 2, "b")):
            put(blocks, (1, 1, z), part(f"yw22c_lower_berth_partition_{w}", "west"))
            put(blocks, (1, 2, z), part(f"yw22c_upper_berth_partition_{w}", "west"))
        put(blocks, (1, 1, z0 + 1), create("green_seat"))
    for z0 in range(3, 24, 2) if seat else ():
        for x in (0, 2):
            put(blocks, (x, 1, z0), hard_seat("south", x))
            put(blocks, (x, 1, z0 + 1), hard_seat("north", x))
    for z in (1, length - 2):
        put(blocks, (1, 1, z), part("yw22c_washstand", "west"))
    return blocks, length, bogeys


def cap_roofs(car):
    """Set end_a/end_b on roof parts that have no stock part beside them along the car, as CappedStockPartBlock does."""
    stock = lambda state: state[0].split(":")[1].startswith(("stock_", "df4_", "yw22c_"))
    for (x, y, z), (name, properties) in list(car.items()):
        kind = name.split(":")[1]
        if kind not in ROOFS | EAVES:
            continue
        facing = dict(properties)["facing"]
        counter = OPPOSITE[CLOCKWISE[facing]]
        low, high = (facing, OPPOSITE[facing]) if kind in ROOFS else (counter, CLOCKWISE[facing])
        ends = {}
        for key, direction in (("end_a", low), ("end_b", high)):
            dx, dz = STEP[direction]
            ends[key] = "false" if (x + dx, y, z + dz) in car and stock(car[x + dx, y, z + dz]) else "true"
        car[x, y, z] = (name, tuple(sorted({**dict(properties), **ends}.items())))


def glue(start, length, height):
    # SuperGlueEntity stores its box relative to the bottom-centre entity position.
    mid = start + length / 2
    position = List[Double]([2.5, 0, mid])
    nbt = Compound({
        "id": String("create:super_glue"), "Pos": position, "Rotation": List[Float]([0, 0]),
        "Motion": List[Double]([0, 0, 0]), "From": List[Double]([-2.5, 0, -length / 2]),
        "To": List[Double]([2.5, height, length / 2]),
    })
    return Compound({"pos": position, "blockPos": List[Int]([2, 0, int(mid)]), "nbt": nbt})


def write(name, cars):
    states, palette, entries, boxes = {}, [], [], []
    offset, top = 0, 0
    for car, length, bogey_style in cars:
        cap_roofs(car)
        for (x, y, z), state in sorted(car.items(), key=lambda v: (v[0][1], v[0][2], v[0][0])):
            block, properties = state
            if state not in states:
                states[state] = len(palette)
                palette.append(Compound({"Name": String(block), "Properties": Compound({k: String(v) for k, v in properties})}))
            entry = Compound({"pos": List[Int]([x + 1, y, z + offset]), "state": Int(states[state])})
            if bogey_style and block == "create:small_bogey":
                style = bogey_style[z] if isinstance(bogey_style, dict) else bogey_style   # a car may give a style per bogey cell
                entry["nbt"] = Compound({"id": String("create:bogey"),
                                         "BogeyData": Compound({"BogeyStyle": String(style)})})
            entries.append(entry)
        height = max(y for _, y, _ in car) + 1
        boxes.append(glue(offset, length, height))
        top = max(top, height)
        offset += length + 1
    tag = File({"DataVersion": Int(3955), "size": List[Int]([5, top, offset - 1]),
                "palette": List[Compound](palette), "blocks": List[Compound](entries), "entities": List[Compound](boxes)})
    encoded = io.BytesIO()
    tag.write(encoded)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / (name + ".nbt")).write_bytes(gzip.compress(encoded.getvalue(), mtime=0))


if __name__ == "__main__":
    loco, sleeper, seats = locomotive(), coach(), coach(seat=True)
    write("df4b", [loco])
    write("yw22c", [sleeper])
    write("df4b_yw22c", [loco, sleeper])
    write("yz22", [seats])
    write("df4b_yw22c_yz22", [loco, sleeper, seats])
