"""Build the YW22C L-shaped end door (end wall + side door in one block).

Model frame = facing south, hinge right: exterior is north, the end wall is the west face (x 0..4) and the leaf sits on the
north edge, 1.5px behind the car skin (z -5.2). Left hinge is the x-mirror. Lower model y -4..16, upper model y 0..20 (cell-local).
The leaf is its own model (renderer swings it about the hinge at the wall's inner face); the static model is wall (+ leaf when visible).
"""
import json
from generate_yw22c import box, ASSETS
from generate_swing_door import BLOCK_MODELS, TEX

WALL_X = 4.0                    # end wall thickness
SKIN = -5.2                     # car skin line (outside the cell's side face)
LZ = (-3.7, -1.5)               # leaf thickness range
LX = (WALL_X, 16.0)             # leaf width range (12px)

MIRROR = False

def B(start, end, material, overrides=None):
    """box() in the right-hinge frame; x-mirrored for the left hinge (west/east overrides swap too)."""
    if not MIRROR:
        return box(start, end, material, overrides)
    o = {{"west": "east", "east": "west"}.get(k, k): v for k, v in (overrides or {}).items()}
    return box((16 - end[0], start[1], start[2]), (16 - start[0], end[1], end[2]), material, o)

def wall(half):
    y0, y1 = (-4, 16) if half == "lower" else (0, 20)
    parts = [B((0, y0, SKIN), (WALL_X, y1, 16), "paint", {"east": "lining"}),
             B((WALL_X - .1, y0, SKIN + .3), (WALL_X, y1, -3.7), "steel")]   # jamb liner next to the leaf
    if half == "lower":
        parts.append(B((0, -4, SKIN - .2), (WALL_X, -3, SKIN), "steel"))
        parts.append(B((0, 9.6, SKIN - .25), (WALL_X, 11.2, SKIN), "band"))
    else:
        parts.append(B((0, 14.5, SKIN - .25), (WALL_X, 16, SKIN), "band"))
    # Grab iron on the corner beside the door: two stand-offs and a vertical silver bar.
    gx = (1.2, 2.4)
    if half == "lower":
        parts += [B((gx[0], -2, SKIN - 1.6), (gx[1], 16, SKIN - 1.0), "silver"),
                  B((gx[0], 0, SKIN - 1.0), (gx[1], .8, SKIN), "silver"), B((gx[0], 12, SKIN - 1.0), (gx[1], 12.8, SKIN), "silver")]
    else:
        parts += [B((gx[0], 0, SKIN - 1.6), (gx[1], 12, SKIN - 1.0), "silver"),
                  B((gx[0], 6, SKIN - 1.0), (gx[1], 6.8, SKIN), "silver")]
    return parts

def leaf(half):
    a, b = LX
    z0, z1 = LZ
    if half == "lower":   # y -4..12 green with the end of the band, 12..16 window sash bottom
        return [B((a, -4, z0), (b, 12, z1), "paint", {"south": "lining"}),
                B((a, -4, z0 - .2), (b, -2.8, z1), "steel"),
                B((a, 9.6, z0 - .25), (b, 11.2, z1), "band"),
                B((a, 12, z0), (b, 13.2, z1 + .1), "silver"),
                B((a, 13.2, z0), (a + 1.2, 16, z1 + .1), "silver"), B((b - 1.2, 13.2, z0), (b, 16, z1 + .1), "silver"),
                B((a + 1.2, 13.2, z0 + .8), (b - 1.2, 16, z0 + 1.1), "glass")]
    return [B((a, 0, z0), (a + 1.2, 12, z1 + .1), "silver"), B((b - 1.2, 0, z0), (b, 12, z1 + .1), "silver"),
            B((a + 1.2, 0, z0 + .8), (b - 1.2, 11.2, z0 + 1.1), "glass"),
            B((a, 11.2, z0), (b, 12.4, z1 + .1), "silver"),
            B((a, 12.4, z0), (b, 20, z1), "paint", {"south": "lining"}),
            B((a, 14.5, z0 - .25), (b, 16, z1), "band"),
            B((b - 3, 3, z0 - .6), (b - 1.9, 8, z0), "silver"), B((b - 3, 3, z0 - .6), (b - 1.2, 3.8, z0), "silver"),
            B((b - 3, 7.2, z0 - .6), (b - 1.2, 8, z0), "silver")]

def write(name, elements):
    used = {f["texture"][1:] for e in elements for f in e["faces"].values()} | {"paint"}
    data = {"parent": "minecraft:block/block", "render_type": "minecraft:cutout",
            "textures": {m: TEX[m] for m in sorted(used)}, "elements": elements}
    data["textures"]["particle"] = "#paint"
    (BLOCK_MODELS / f"yw22c_end_door_{name}.json").write_text(json.dumps(data, indent=2) + "\n")

def main():
    for hinge in ("right", "left"):
        global MIRROR
        MIRROR = hinge == "left"
        for half in ("lower", "upper"):
            write(f"{half}_{hinge}_wall", wall(half))
            write(f"{half}_{hinge}_leaf", leaf(half))
            write(f"{half}_{hinge}", wall(half) + leaf(half))
    (ASSETS / "models/item/yw22c_end_door.json").write_text(json.dumps(
        {"parent": "platform_doors:block/yw22c_end_door_lower_right"}, indent=2) + "\n")
    base = {"south": 0, "west": 90, "north": 180, "east": 270}
    variants = {}
    for facing, y in base.items():
        for half in ("lower", "upper"):
            for hinge in ("left", "right"):
                for opened in ("false", "true"):
                    for visible in ("false", "true"):
                        suffix = "" if visible == "true" else "_wall"
                        variants[f"facing={facing},half={half},hinge={hinge},open={opened},visible={visible}"] = {
                            "model": f"platform_doors:block/yw22c_end_door_{half}_{hinge}{suffix}", "y": y}
    (ASSETS / "blockstates/yw22c_end_door.json").write_text(json.dumps({"variants": variants}, indent=2) + "\n")

if __name__ == "__main__":
    main()
