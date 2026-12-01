"""Regenerate the three downloadable Create schematics. Requires Python 3 and nbtlib 2."""
import gzip
import io
from pathlib import Path

from nbtlib import Compound, Double, File, Float, Int, List, String

OUT = Path(__file__).resolve().parents[1] / "src/main/resources/data/platform_doors/structure/trains"


FLOOR = ("minecraft:gray_concrete", ())  # the interior floor: an ordinary grey smooth block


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
ROOFS = {"yw22c_roof", "yw22c_vented_roof", "df4_roof", "df4_headlamp", "df4_radiator_roof"}
EAVES = {"yw22c_eave", "df4_roof_edge"}
STEP = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
CLOCKWISE = {"north": "east", "east": "south", "south": "west", "west": "north"}
OPPOSITE = {"north": "south", "south": "north", "east": "west", "west": "east"}


def put(blocks, pos, state):
    if pos in blocks:
        raise ValueError(f"Two parts try to occupy {pos}")
    blocks[pos] = state


def door(blocks, x, z, outward, hinge_side=None):
    # A door's model occupies the outside of the side cell when its facing points inward.
    inward = {"north": "south", "south": "north", "east": "west", "west": "east"}[outward]
    for y, half in ((2, "lower"), (3, "upper")):
        if hinge_side is None:
            put(blocks, (x, y, z), create("train_door", half=half, facing=inward))
        else:
            # The hinge is on the player's right when walking in through the door: that is the clockwise neighbour.
            clockwise = {"north": "east", "east": "south", "south": "west", "west": "north"}[inward]
            hinge = "right" if clockwise == hinge_side else "left"
            put(blocks, (x, y, z), ("platform_doors:swing_door", (("facing", inward), ("half", half), ("hinge", hinge))))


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


def locomotive():
    length = 21
    blocks = deck(length, (3, 17), "df4_side")
    for z in range(7, 14):
        put(blocks, (1, 0, z), part("stock_tank" if 8 <= z <= 12 else "stock_equipment", "north"))
    for z, end, driver, marker, port, starboard in (
        (0, "north", 0, 2, "north", "east"), (20, "south", 2, 0, "south", "west")
    ):
        put(blocks, (1, 0, z), part("df4_pilot", end))
        for x, name in ((driver, "df4_desk"), (marker, "df4_marker_panel"), (1, "df4_nose")):
            put(blocks, (x, 2, z), part(name, end))
        for x, direction in ((driver, port), (marker, starboard)):
            put(blocks, (x, 3, z), part("df4_windscreen", direction))
        put(blocks, (1, 3, z), part("df4_windscreen_center", end))
        # Third interior layer: solid front header. The driver-side corner faces the front, the other one is a side wall.
        put(blocks, (driver, 4, z), part("df4_nose", port, header="true"))
        put(blocks, (wall_x(marker), 4, z), part("df4_side", starboard))
        put(blocks, (1, 4, z), part("df4_nose", end, header="true"))
    for z in range(length):
        for x, outward in ((0, "west"), (2, "east")):
            put(blocks, (x, 5, z), part("df4_roof_edge", outward))
            if z in (0, 20):
                continue
            put(blocks, (wall_x(x), 4, z), part("df4_side", outward))  # third interior layer
            if (x, z) in ((0, 3), (2, 17)):
                door(blocks, x, z, outward)
                continue
            lower = "df4_cooling_intake" if 13 <= z <= 16 else "df4_side"
            put(blocks, (wall_x(x), 2, z), part(lower, outward))
            upper = "df4_cab_window" if z <= 3 or z >= 17 else "df4_grille"
            put(blocks, (wall_x(x), 3, z), part(upper, outward))
        roof = "df4_headlamp" if z in (0, 20) else "df4_radiator_roof" if 14 <= z <= 16 else "df4_roof"
        put(blocks, (1, 5, z), part(roof, "south" if z == 20 else "north"))
    # Controls face their driver, matching Create's CarriageContraption.inControl check.
    for z, facing in ((1, "south"), (19, "north")):
        put(blocks, (1, 2, z), create("controls", facing=facing))
    for z in (2, 18):
        put(blocks, (1, 2, z), create("brown_seat"))
    for z in (6, 7):
        put(blocks, (1, 2, z), part("df4_generator", "north"))
    for z in range(8, 12):
        put(blocks, (1, 2, z), part("df4_diesel", "north"))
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
    for z in (6, 7, 8, 10, 11, 13, 15, 16, 17):
        put(blocks, (1, 0, z), part("stock_equipment" if z in (6, 7, 8, 13, 17) else "stock_tank", "north"))
    for z in range(length):
        for x, outward in ((0, "west"), (2, "east")):
            put(blocks, (x, 5, z), part("yw22c_eave", outward))
            if z in (0, 23):
                direction = {(0, 0): "north", (2, 0): "east", (2, 23): "south", (0, 23): "west"}[x, z]
                for y in (2, 3, 4):
                    put(blocks, (x, y, z), part("yw22c_end", direction))
            elif z in (1, 22):
                # Hinged towards the nearer end of the car so the opened leaf rests against the vestibule wall.
                door(blocks, x, z, outward, "north" if z == 1 else "south")
                put(blocks, (wall_x(x), 4, z), part("yw22c_side", outward))
            else:
                put(blocks, (wall_x(x), 4, z), part("yw22c_side", outward))
                put(blocks, (wall_x(x), 2, z), part("yw22c_marked_side" if z == 4 else "yw22c_side", outward))
                put(blocks, (wall_x(x), 3, z), part(upper_wall(x, z), outward))
        crown = "yw22c_vented_roof" if z in (4, 8, 12, 16, 20) else "yw22c_roof"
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
    return blocks, length, None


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


def glue(start, length):
    # SuperGlueEntity stores its box relative to the bottom-centre entity position.
    mid = start + length / 2
    position = List[Double]([2.5, 0, mid])
    nbt = Compound({
        "id": String("create:super_glue"), "Pos": position, "Rotation": List[Float]([0, 0]),
        "Motion": List[Double]([0, 0, 0]), "From": List[Double]([-2.5, 0, -length / 2]),
        "To": List[Double]([2.5, 6, length / 2]),
    })
    return Compound({"pos": position, "blockPos": List[Int]([2, 0, int(mid)]), "nbt": nbt})


def write(name, cars):
    states, palette, entries, boxes = {}, [], [], []
    offset = 0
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
        boxes.append(glue(offset, length))
        offset += length + 1
    tag = File({"DataVersion": Int(3955), "size": List[Int]([5, 6, offset - 1]),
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
