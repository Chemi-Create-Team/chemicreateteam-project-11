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


def door(blocks, x, z, outward, hinge_side=None, block="swing_door"):
    # A door's model occupies the outside of the side cell when its facing points inward.
    inward = {"north": "south", "south": "north", "east": "west", "west": "east"}[outward]
    for y, half in ((2, "lower"), (3, "upper")):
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


# Lower equipment-room row of the hood, cells 4..16 (the same from both ends): louvre doors by the cabs, hatches between.
HOOD_LOWER = {z: n for z, n in zip(range(4, 17), "IISHSSSSSHSII")}
LOWER = {"I": "df4_cooling_intake", "S": "df4_side", "H": "df4_hatch"}


def locomotive():
    length = 21
    blocks = deck(length, (3, 17), "df4_side")
    # The curved cab front narrows towards the nose: the flat side skirt panels and the outer floor cubes of the two end cells
    # would stick out of it, so only the centre floor cube (hidden behind the front) holds the nose to the deck.
    for z in (0, length - 1):
        del blocks[-1, 1, z], blocks[3, 1, z], blocks[0, 1, z], blocks[2, 1, z]
    # Underframe between the bogies, from the side panels: battery boxes, the fuel tank, air reservoirs (light grey).
    # 1.14: the bigger three-axle bogies (wheels and sandboxes reach 2.48 blocks from the bogey centre) show under a shallow
    # skirt (cells 1..6 and 14..19); the equipment moved inwards to stay clear of them, also on curves.
    for z in range(1, 20):
        if 7 <= z <= 13:
            name = "df4_battery_side" if z in (7, 8) else "df4_reservoir_side" if z in (12, 13) else "df4_tank_side"
        else:
            name = "df4_bogie_skirt"
        blocks[-1, 1, z], blocks[3, 1, z] = part(name, "west"), part(name, "east")
    for z, end, driver, marker, port, starboard in (
        (0, "north", 0, 2, "north", "east"), (20, "south", 2, 0, "south", "west")
    ):
        put(blocks, (1, 0, z), part("df4_pilot", end))
        for x, name in ((driver, "df4_desk"), (marker, "df4_marker_panel"), (1, "df4_nose")):
            put(blocks, (x, 2, z), part(name, end))
        for x, direction in ((driver, port), (marker, starboard)):
            put(blocks, (x, 3, z), part("df4_windscreen", direction))
            put(blocks, (x, 4, z), part("df4_visor", direction))
        put(blocks, (1, 3, z), part("df4_windscreen_center", end))
    for z in range(length):
        cab = z in (1, 2, 3, 17, 18, 19)
        for x, outward in ((0, "west"), (2, "east")):
            if z in (0, 20):
                continue
            put(blocks, (x, 4, z), part("df4_cab_roof_edge" if cab else "df4_roof_edge", outward))
            if z in (2, 18):   # the door is right behind the cab side window (side-view photo)
                door(blocks, x, z, outward, "north" if z == 2 else "south", "df4_door")
                continue
            # Cab: side window next to the front, the door right behind it, then a plain wall; hood: big louvre panels over louvre doors and hatches.
            lower = "df4_side" if cab else LOWER[HOOD_LOWER[z]]
            put(blocks, (wall_x(x), 2, z), part(lower, outward))
            upper = "df4_cab_window" if z in (1, 19) else "df4_cab_wall" if z in (3, 17) else "df4_grille"
            put(blocks, (wall_x(x), 3, z), part(upper, outward))
        if z in (0, 20):
            roof = "df4_headlamp"
        else:
            roof = "df4_cab_roof" if cab else "df4_radiator_roof" if 14 <= z <= 16 else "df4_roof"
        put(blocks, (1, 4, z), part(roof, "south" if z == 20 else "north"))
    # Controls face their driver, matching Create's CarriageContraption.inControl check.
    for z, facing in ((1, "south"), (19, "north")):
        put(blocks, (1, 2, z), create("controls", facing=facing))
    for z in (2, 18):
        put(blocks, (1, 2, z), create("brown_seat"))
    for z in (6, 7):
        put(blocks, (1, 2, z), part("df4_generator", "north"))
    for z in range(8, 12):
        put(blocks, (1, 2, z), part("df4_diesel", "north"))
    # The DF4B's floor sits level with the bogey blocks (a Create bogey stands on the rail, one block above the track block):
    # the body is one block lower than the coach's. The bogey cells and the pilot cells replace the centre floor cube there.
    for z in (0, 3, 17, length - 1):
        del blocks[1, 1, z]
    blocks = {(x, y - 1 if y else 0, z): state for (x, y, z), state in blocks.items()}
    # 1.14: top slabs like the coach's, so the bigger bogies show under the shallow skirt instead of behind full floor cubes.
    for pos, state in blocks.items():
        if state == FLOOR:
            blocks[pos] = SLAB
    return blocks, length, "platform_doors:df4_three_axle"


def upper_wall(x, z):
    # Continuous run of two-block windows over z=2..21, left/right halves alternating with no wall between pairs. The
    # corridor-side (x=2) pairs over the three seats (z=4, 10, 16) also carry the folding table.
    first = (z - 2) % 2 == 0
    # Seen from outside the car the lower-z block is on the left of the west wall and on the right of the east wall.
    half = "left" if first == (x == 0) else "right"
    aisle = "aisle_" if x == 2 and (z - 2) // 2 % 3 == 1 else ""
    return f"yw22c_{aisle}window_{half}"


def coach():
    # 24 cells z=0..23 (end walls, which stand 2px past the end cells, are included in the 24): end walls 0 and 23, side doors 1 and 22, windows 2..21,
    # berth bays 3..20 (three cells each), washstand 21, gangway doors at both ends, bogeys under cells 3 and 20.
    length = 24
    blocks = deck(length, (3, 20), "yw22c_side")
    for z in range(length):
        for x, outward in ((0, "west"), (2, "east")):
            put(blocks, (x, 5, z), part("yw22c_eave", outward))
            if z in (0, 23):
                direction = {(0, 0): "north", (2, 0): "east", (2, 23): "south", (0, 23): "west"}[x, z]
                for y in (2, 3, 4):   # the top one follows the roof shoulder (1.13.6)
                    put(blocks, (x, y, z), part("yw22c_end_top" if y == 4 else "yw22c_end", direction))
            elif z in (1, 22):
                # Hinged towards the nearer end of the car so the opened leaf rests against the vestibule wall.
                door(blocks, x, z, outward, "north" if z == 1 else "south")
                put(blocks, (wall_x(x), 4, z), part("yw22c_upper_side", outward))
            else:
                put(blocks, (wall_x(x), 4, z), part("yw22c_upper_side", outward))
                put(blocks, (wall_x(x), 2, z), part("yw22c_marked_side" if z == 4 else "yw22c_side", outward))
                put(blocks, (wall_x(x), 3, z), part(upper_wall(x, z), outward))
        # 1.14: garland ventilators on every other crown cell between the vestibules, fan grilles kept at 4/12/20.
        crown = "yw22c_vented_roof" if z in (4, 12, 20) else "yw22c_garland_roof" if z % 2 == 0 and 2 <= z <= 20 else "yw22c_roof"
        put(blocks, (1, 5, z), part(crown, "north"))
    door(blocks, 1, 0, "north", "west")
    door(blocks, 1, length - 1, "south", "west")
    put(blocks, (1, 4, 0), part("yw22c_end", "north", header="true"))
    put(blocks, (1, 4, length - 1), part("yw22c_end", "south", header="true"))
    # Six open bays: two stacks of three bunks per bay, with a continuous aisle at x=2.
    for z in (3, 5, 6, 8, 9, 11, 12, 14, 15, 17, 18, 20):
        put(blocks, (1, 2, z), part("yw22c_lower_berth", "west"))
        put(blocks, (1, 3, z), part("yw22c_upper_berth", "west"))
    for z in (4, 10, 16):
        put(blocks, (1, 2, z), create("green_seat"))
    put(blocks, (1, 2, 21), part("yw22c_washstand", "west"))
    # Like the DF4B (1.13.3), the floor sits level with the bogey blocks: every row above the bogeys drops by one block, the
    # bogey cells replace the centre floor cube there, and the side skirts (which hang 8px below their cell) cover the underframe.
    for z in (3, 20):
        del blocks[1, 1, z]
    blocks = {(x, y - 1 if y else 0, z): state for (x, y, z), state in blocks.items()}
    # 1.13.5: in the bogey row the floor is a top deepslate-tile slab and the body side the upper half of the coach lower side
    # plate, so the bogeys show under an 8px body band and the floor top stays where it was.
    for (x, y, z), state in list(blocks.items()):
        if y == 0 and state == FLOOR:
            blocks[x, y, z] = SLAB
        elif y == 0 and state[0] == "platform_doors:yw22c_side":
            blocks[x, y, z] = part("yw22c_lower_side_plate", dict(state[1])["facing"], half="top")
    # 1.14: underfloor equipment between the bogies (both sides alike), steps under the vestibule doors, and door pockets
    # with grab irons in the wall cells in front of the doors.
    under = {6: "battery_box", 7: "battery_box", 9: "water_tank", 10: "water_tank", 11: "water_tank",
             13: "air_reservoir", 15: "pipe_box", 16: "pipe_box", 1: "door_step", 22: "door_step"}
    for x, outward in ((-1, "west"), (3, "east")):
        for z, name in under.items():
            blocks[x, 0, z] = part("yw22c_" + name, outward)
        for z in (1, length - 2):
            blocks[x, 1, z] = part("yw22c_door_pocket", outward)
            blocks[x, 2, z] = part("yw22c_door_pocket_top", outward)
    return blocks, length, "platform_doors:yw22c_two_axle"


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
                entry["nbt"] = Compound({"id": String("create:bogey"),
                                         "BogeyData": Compound({"BogeyStyle": String(bogey_style)})})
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
    loco, sleeper = locomotive(), coach()
    write("df4b", [loco])
    write("yw22c", [sleeper])
    write("df4b_yw22c", [loco, sleeper])
