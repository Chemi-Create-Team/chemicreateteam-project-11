"""Build the YW22C swing door: models (north = exterior, leaf on the north edge = facing south), blockstate and item icon."""
from pathlib import Path
import json
from PIL import Image
from generate_yw22c import box, ASSETS

BLOCK_MODELS = ASSETS / "models/block"
TEX = {m: "platform_doors:block/stock/yw_" + m for m in ("paint", "lining", "band", "steel", "silver", "glass", "gasket")}
TEX["brass"] = "platform_doors:block/brass"

def lower(hinge_x, handle_x):
    parts = [box((0, 0, -1.65), (16, 16, 1.5), "paint", {"south": "lining"}),
             box((0.5, .3, -1.85), (15.5, 2.4, -1.65), "steel"),
             box((0, 12.8, -1.9), (16, 13.6, -1.65), "band"), box((0, 14.3, -1.9), (16, 15, -1.65), "band"),
             box((0, .45, 1.5), (16, 1.1, 1.8), "gasket")]
    # Raised panel outlined in cream, as on the side modules.
    for a, b in [((1.5, 3.2, -1.78), (14.5, 3.8, -1.65)), ((1.5, 10.8, -1.78), (14.5, 11.4, -1.65)),
                 ((1.5, 3.8, -1.78), (2.1, 10.8, -1.65)), ((13.9, 3.8, -1.78), (14.5, 10.8, -1.65))]:
        parts.append(box(a, b, "band"))
    parts += [box((handle_x, 5, -2.0), (handle_x + .9, 11, -1.65), "brass"),
              box((handle_x - .5, 4.4, -1.95), (handle_x + 1.4, 5.2, -1.65), "brass"),
              box((handle_x - .5, 10.8, -1.95), (handle_x + 1.4, 11.6, -1.65), "brass"),
              box((handle_x - .3, 7, 1.5), (handle_x + 1.2, 8.2, 2.5), "brass")]
    for y in (2.6, 11.2):
        parts.append(box((hinge_x[0], y, -1.95), (hinge_x[1], y + 2, -1.65), "brass"))
    return parts

def upper(hinge_x, handle_x):
    parts = [box((0, 0, -1.65), (2.2, 16, 1.5), "paint", {"south": "lining"}),
             box((13.8, 0, -1.65), (16, 16, 1.5), "paint", {"south": "lining"}),
             box((2.2, 13.2, -1.65), (13.8, 16, 1.5), "paint", {"south": "lining"}),
             box((2.2, 0, -1.65), (13.8, 2.8, 1.5), "paint", {"south": "lining"}),
             box((0, 14.8, -2), (16, 15.55, -1.65), "band")]
    for a, b in [((2.2, 2.8, -1.72), (13.8, 3.5, 1.52)), ((2.2, 12.5, -1.72), (13.8, 13.2, 1.52)),
                 ((2.2, 3.5, -1.72), (2.9, 12.5, 1.52)), ((13.1, 3.5, -1.72), (13.8, 12.5, 1.52))]:
        parts.append(box(a, b, "silver"))
    parts.append(box((2.9, 3.5, -.68), (13.1, 12.5, -.36), "glass"))
    for y in (1.2, 13.4):
        parts.append(box((hinge_x[0], y, -1.95), (hinge_x[1], y + 1.8, -1.65), "brass"))
    return parts

def write_model(name, elements):
    used = {f["texture"][1:] for e in elements for f in e["faces"].values()} | {"paint"}
    data = {"parent": "minecraft:block/block", "render_type": "minecraft:cutout",
            "textures": {m: TEX[m] for m in sorted(used)}, "elements": elements}
    data["textures"]["particle"] = "#paint"
    (BLOCK_MODELS / f"swing_door_{name}.json").write_text(json.dumps(data, indent=2) + "\n")

def icon():
    green, band, brass, steel = (32, 81, 56, 255), (232, 216, 153, 255), (170, 141, 90, 255), (130, 139, 141, 255)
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
        write_model(f"lower_{hinge}", lower(hx, hd))
        write_model(f"upper_{hinge}", upper(hx, hd))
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
                        # The static open pose is only a fallback; the block entity renders the animated leaf.
                        turn = 0 if opened == "false" else (-90 if hinge == "right" else 90)
                        variants[f"facing={facing},half={half},hinge={hinge},open={opened},visible={visible}"] = {
                            "model": f"platform_doors:block/swing_door_{half}_{hinge}", "y": (y + turn) % 360}
    (ASSETS / "blockstates/swing_door.json").write_text(json.dumps({"variants": variants}, indent=2) + "\n")

if __name__ == "__main__":
    main()
