"""Build the YW22C swing door: models (north = exterior, leaf on the north edge = facing south), blockstate and item icon."""
from pathlib import Path
import json
from PIL import Image
from generate_yw22c import box, ASSETS

BLOCK_MODELS = ASSETS / "models/block"
TEX = {m: "platform_doors:block/stock/yw_" + m for m in ("paint", "lining", "band", "steel", "silver", "glass", "gasket", "rubber")}
TEX["brass"] = "platform_doors:block/brass"

LEAF_DZ = 1.65   # 1.15: the leaf's outer skin stands flush with the car end (cell edge), like the end doors beside it

def lower(hinge_x, handle_x):
    # 1.15: the leaf reaches down to the floor (model y -4: the cell is 4px above the 12px floor) and is laid out like the end
    # door's lower half: green with a cream band to 12px, the bottom of the window sash above it.
    parts = [box((0, -4, -1.65), (16, 12, 1.5), "paint", {"south": "lining"}),
             box((0.5, -4, -1.85), (15.5, -2.8, -1.65), "steel"),
             box((0, 9.6, -1.9), (16, 11.2, -1.65), "band"),
             box((0, 12, -1.72), (16, 13.2, 1.52), "silver"),
             box((0, 13.2, -1.72), (1.2, 16, 1.52), "silver"), box((14.8, 13.2, -1.72), (16, 16, 1.52), "silver"),
             box((1.2, 13.2, -.68), (14.8, 16, -.36), "glass")]
    # Raised panel outlined in cream, as on the side modules.
    for a, b in [((1.5, -.4, -1.78), (14.5, .2, -1.65)), ((1.5, 7.2, -1.78), (14.5, 7.8, -1.65)),
                 ((1.5, .2, -1.78), (2.1, 7.2, -1.65)), ((13.9, .2, -1.78), (14.5, 7.2, -1.65))]:
        parts.append(box(a, b, "band"))
    parts += [box((handle_x, 1, -2.0), (handle_x + .9, 7, -1.65), "brass"),
              box((handle_x - .5, .4, -1.95), (handle_x + 1.4, 1.2, -1.65), "brass"),
              box((handle_x - .5, 6.8, -1.95), (handle_x + 1.4, 7.6, -1.65), "brass"),
              box((handle_x - .3, 3, 1.5), (handle_x + 1.2, 4.2, 2.5), "brass")]
    for y in (-1.4, 7.2):
        parts.append(box((hinge_x[0], y, -1.95), (hinge_x[1], y + 2, -1.65), "brass"))
    return parts

def upper(hinge_x, handle_x):
    # Upper half: the window sash (model y 0..12.4) and the header up to 20 (the 52px ceiling line) with the band.
    parts = [box((0, 0, -1.72), (1.2, 12, 1.52), "silver"), box((14.8, 0, -1.72), (16, 12, 1.52), "silver"),
             box((1.2, 0, -.68), (14.8, 11.2, -.36), "glass"),
             box((0, 11.2, -1.72), (16, 12.4, 1.52), "silver"),
             box((0, 12.4, -1.65), (16, 20, 1.5), "paint", {"south": "lining"}),
             box((0, 14.5, -1.9), (16, 16, -1.65), "band")]
    for y in (1, 10):
        parts.append(box((hinge_x[0], y, -1.95), (hinge_x[1], y + 1.8, -1.65), "brass"))
    return parts

def bellows(x0, x1, y0, y1):
    # Folded rubber diaphragm 6px proud of the car end (z -6..0 after the LEAF_DZ shift), steel face frame at the outer end.
    d = LEAF_DZ
    el = [box((x0, y0, -5.4 - d), (x1, y1, -d), "rubber"), box((x0, y0, -6 - d), (x1, y1, -5.4 - d), "steel")]
    for z in (-1.2, -2.4, -3.6, -4.8):
        el.append(box((x0, y0, z - .3 - d), (x1, y1, z - d), "gasket"))
    return el

def frame(half):
    # Gangway bellows ring around the 40px door opening (floor 12px to ceiling 52px): two posts plus the bottom / top bar. It is
    # static, so it is a model of its own that the renderer draws without the swinging leaf.
    y0, y1 = (-4, 16) if half == "lower" else (0, 20)
    ring = bellows(0, 2.6, y0, y1) + bellows(13.4, 16, y0, y1)
    return ring + (bellows(2.6, 13.4, -4, -1.2) if half == "lower" else bellows(2.6, 13.4, 17.4, 20))

def write_model(name, elements, dz=0):
    for e in elements:
        e["from"][2] += dz; e["to"][2] += dz
    used = {f["texture"][1:] for e in elements for f in e["faces"].values()} | {"paint"}
    data = {"parent": "minecraft:block/block", "render_type": "minecraft:cutout",
            "textures": {m: TEX[m] for m in sorted(used)}, "elements": elements}
    data["textures"]["particle"] = "#paint"
    (BLOCK_MODELS / f"swing_door_{name}.json").write_text(json.dumps(data, indent=2) + "\n")

def icon():
    green, band, brass, steel = (32, 81, 56, 255), (241, 175, 21, 255), (170, 141, 90, 255), (130, 139, 141, 255)
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = im.load()
    for x in range(4, 12):
        for y in range(0, 16):
            px[x, y] = green
    for y in (0, 15):
        for x in range(4, 12): px[x, y] = steel
    for x in range(4, 12):
        px[x, 11] = band; px[x, 12] = band
        for y in (5, 6, 7, 8): px[x, y] = steel if x in (4, 11) or y in (5, 8) else (150, 190, 200, 255)
    for y in (5, 6, 7, 8): px[4, y] = px[11, y] = steel
    px[10, 12 + 1] = px[10, 14] = brass; px[10, 13] = brass
    px[9, 13] = brass
    for y in (3, 13): px[4, y] = brass
    im.save(ASSETS / "textures/item/swing_door.png")

def main():
    for hinge in ("left", "right"):
        hx = (0, 1.2) if hinge == "right" else (14.8, 16)   # facing south, looking from the exterior the right hinge is at x=0
        hd = 13.4 if hinge == "right" else 1.7
        for half, make in (("lower", lower), ("upper", upper)):
            write_model(f"{half}_{hinge}_leaf", make(hx, hd), LEAF_DZ)
            write_model(f"{half}_{hinge}", make(hx, hd) + frame(half), LEAF_DZ)
    for half in ("lower", "upper"):
        write_model(f"{half}_frame", frame(half), LEAF_DZ)
    (ASSETS / "textures/item").mkdir(parents=True, exist_ok=True)
    icon()
    (ASSETS / "models/item/swing_door.json").write_text(json.dumps(
        {"parent": "minecraft:item/generated", "textures": {"layer0": "platform_doors:item/swing_door"}}, indent=2) + "\n")
    base = {"south": 0, "west": 90, "north": 180, "east": 270}
    variants = {}
    for facing, y in base.items():
        for half in ("lower", "upper"):
            for hinge in ("left", "right"):
                for opened in ("false", "true"):
                    for visible in ("false", "true"):
                        # The static open pose (the leaf alone, without the bellows ring) is only a fallback; the block entity
                        # renders the animated leaf and the ring.
                        turn = 0 if opened == "false" else (-90 if hinge == "right" else 90)
                        variants[f"facing={facing},half={half},hinge={hinge},open={opened},visible={visible}"] = {
                            "model": f"platform_doors:block/swing_door_{half}_{hinge}" + ("" if opened == "false" else "_leaf"),
                            "y": (y + turn) % 360}
    (ASSETS / "blockstates/swing_door.json").write_text(json.dumps({"variants": variants}, indent=2) + "\n")

if __name__ == "__main__":
    main()
