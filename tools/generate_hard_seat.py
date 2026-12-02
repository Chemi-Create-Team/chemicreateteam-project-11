"""Build the YZ22 hard seat: textures, two models (aisle on the right / left of a passenger facing north) and the blockstate.

Seats stand in the outer floor columns of a 3-block car. The wall's inner face is 1.5 px inside its column, and the
central aisle is 10 px wide (x 19..29 of the 48 px floor), so a seat reaches from the wall to AISLE_EDGE px, i.e. 3 px
into the middle column. HardSeatBlock.WALL_FACE and AISLE_OVERHANG repeat these numbers.
The 22-series coach floor top is 12 px above the bogey-row base, i.e. 4 px below the base of the cell the seat stands in (row 1),
so the legs reach down FLOOR_DROP px below the block to stand on the floor. The Create seat entity (and so the passenger) stays at
the cell base, which puts the cushion 12 px over the floor and the feet 4 px above it.
"""
from pathlib import Path
import json
import random
from PIL import Image
from generate_yw22c import box, ASSETS

WALL_FACE, AISLE_EDGE, FLOOR_DROP = 1.5, 19.0, 4
TEXTURES = ASSETS / "textures/block"
MATERIALS = {  # name: (base rgb, noise)
    "fabric": ((95, 115, 165), 7), "shade": ((60, 74, 118), 5),
    "steel": ((112, 118, 124), 8), "chrome": ((208, 214, 220), 6)}

def texture(name, base, noise):
    rng = random.Random(name)
    im = Image.new("RGBA", (16, 16))
    for x in range(16):
        for y in range(16):
            weave = 4 if name in ("fabric", "shade") and (x + y) % 4 == 0 else 0
            n = rng.randint(-noise, noise) - weave
            im.putpixel((x, y), tuple(max(0, min(255, c + n)) for c in base) + (255,))
    im.save(TEXTURES / f"hard_seat_{name}.png")

def elements(right):
    a, b = WALL_FACE, AISLE_EDGE
    def bx(x0, y0, z0, x1, y1, z1, material, overrides=None):  # the left model is the right one mirrored about x = 8
        lo, hi = (x0, x1) if right else (16 - x1, 16 - x0)
        return box((lo, y0, z0), (hi, y1, z1), material, overrides)
    return [
        bx(a, 6, 14, b - .6, 23.2, 16, "fabric"),         # tall flat backrest panel
        bx(a, 23.2, 14.2, b - .6, 24, 15.8, "shade"),      # darker rounded top edge
        bx(b - .6, 6, 13.8, b, 23.2, 16, "chrome"),        # chrome edge on the aisle end
        bx(a, 6, 7.2, b, 8, 14, "fabric"),                 # cushion
        bx(a, 6.4, 6, b, 7.8, 7.2, "shade"),               # rolled front edge
        bx(a, -FLOOR_DROP, 8, a + 1.4, 6, 13, "steel"),              # wall-side support
        bx(b - 1.4, -FLOOR_DROP, 8, b, 6, 13, "steel"),              # aisle-side leg
        bx(a + 1.4, 4, 9.5, b - 1.4, 5, 11.5, "steel")]    # cross rail

def write(name, parts):
    used = {f["texture"][1:] for e in parts for f in e["faces"].values()}
    data = {"parent": "minecraft:block/block", "ambientocclusion": False, "render_type": "minecraft:cutout",
            "textures": {m: f"platform_doors:block/hard_seat_{m}" for m in sorted(used)}, "elements": parts}
    data["textures"]["particle"] = "#fabric"
    (ASSETS / f"models/block/hard_seat_{name}.json").write_text(json.dumps(data, indent=2) + "\n")

def icon():
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    def fill(x0, y0, x1, y1, rgb):
        for x in range(x0, x1):
            for y in range(y0, y1): im.putpixel((x, y), rgb + (255,))
    fill(4, 1, 12, 11, (95, 115, 165)); fill(4, 1, 12, 2, (60, 74, 118)); fill(11, 2, 12, 11, (208, 214, 220))
    fill(2, 9, 12, 13, (80, 98, 146)); fill(2, 12, 12, 13, (60, 74, 118))
    fill(3, 13, 5, 15, (112, 118, 124)); fill(10, 13, 12, 15, (112, 118, 124))
    im.save(ASSETS / "textures/item/hard_seat.png")

if __name__ == "__main__":
    for n, (c, k) in MATERIALS.items(): texture(n, c, k)
    write("right", elements(True)); write("left", elements(False)); icon()
    states = {}
    for i, f in enumerate(("south", "west", "north", "east")):
        for side in ("right", "left"):
            states[f"facing={f},aisle={side}"] = {"model": f"platform_doors:block/hard_seat_{side}", "y": (i * 90 + 180) % 360}
    (ASSETS / "blockstates/hard_seat.json").write_text(json.dumps({"variants": states}, indent=2) + "\n")
    (ASSETS / "models/item/hard_seat.json").write_text(json.dumps(
        {"parent": "minecraft:item/generated", "textures": {"layer0": "platform_doors:item/hard_seat"}}, indent=2) + "\n")
