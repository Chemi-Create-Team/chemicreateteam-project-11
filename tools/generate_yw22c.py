"""Build the YW22C modules. North is the exterior of a wall or the pillow end of a bunk."""
from pathlib import Path
import json
import random
import struct
import zlib

ASSETS = Path(__file__).resolve().parents[1] / "src/main/resources/assets/platform_doors"
MODELS = ASSETS / "models/block/stock"
TEXTURES = ASSETS / "textures/block/stock"
FACES = ("north", "south", "west", "east", "up", "down")
PALETTE = {
    "paint": (32, 81, 56), "lining": (202, 196, 169), "steel": (130, 139, 141),
    "silver": (208, 214, 212), "gasket": (41, 51, 48), "band": (255, 194, 0),
    "under": (46, 48, 48), "rubber": (30, 32, 32),
    "wood": (134, 94, 63), "sheet": (214, 214, 186), "quilt": (83, 123, 112),
    "pillow": (221, 214, 194), "ceramic": (191, 194, 180), "water": (107, 152, 149), "floor": (66, 69, 72),
}

def chunk(kind, payload):
    return (struct.pack(">I", len(payload)) + kind + payload
            + struct.pack(">I", zlib.crc32(kind + payload) & 0xffffffff))

def save_texture(name, pixels):
    def scan(row):
        return b"\x00" + bytes(component for color in row for component in color)
    image = b"\x89PNG\r\n\x1a\n"
    image += chunk(b"IHDR", struct.pack(">IIBBBBB", 16, 16, 8, 6, 0, 0, 0))
    image += chunk(b"IDAT", zlib.compress(b"".join(map(scan, pixels)), 9)) + chunk(b"IEND", b"")
    (TEXTURES / ("yw_" + name + ".png")).write_bytes(image)

def textures():
    for name, base in PALETTE.items():
        rng = random.Random("YW22C-" + name)
        rows = []
        for y in range(16):
            row = []
            for x in range(16):
                shade = rng.randrange(-3, 4)
                if name in ("steel", "silver"):
                    shade += (0, 2, -1, 2, 0, -2, 1, -1)[y % 8]
                if name == "wood":
                    shade += (1, -3, 2, -1, 1, 0)[(y + int(x > 9 and y == 6)) % 6]
                if name == "floor" and (x % 8 == 0 or y % 8 == 0):
                    shade -= 12
                if name in ("quilt", "sheet", "pillow") and (x + 2*y) % 8 == 0:
                    shade -= 5
                row.append(tuple(max(0, min(255, v + shade)) for v in base) + (255,))
            rows.append(row)
        save_texture(name, rows)
    glass = [[(0, 0, 0, 0) for _ in range(16)] for _ in range(16)]
    for x, y in [(1, 10), (2, 9), (3, 8), (11, 4), (12, 3), (14, 13)]:
        glass[y][x] = (174, 197, 196, 255)
    save_texture("glass", glass)
    glyphs = {"Y":("101","101","010","010","010"),"W":("101","101","101","111","101"),
              "2":("111","001","111","100","111"),"C":("111","100","100","100","111"),"Z":("111","001","010","100","111")}
    for name, letters in [("class_letters","YW"),("class_number","22C"),("class_letters_z","YZ"),("class_number_22","22")]:
        data = [[(0, 0, 0, 0) for _ in range(16)] for _ in range(16)]
        for index, letter in enumerate(letters):
            for y, row in enumerate(glyphs[letter]):
                for x, bit in enumerate(row):
                    if bit == "1": data[5+y][4*index+x] = (228, 222, 192, 255)
        save_texture(name, data)

def field(direction, start, end):
    x, y, z = start
    X, Y, Z = end
    plane = {"north": (16-X, 16-Y, 16-x, 16-y), "south": (x, 16-Y, X, 16-y),
             "west": (z, 16-Y, Z, 16-y), "east": (16-Z, 16-Y, 16-z, 16-y),
             "up": (x, z, X, Z), "down": (x, 16-Z, X, 16-z)}[direction]
    # Preserve continuous panel grain without sampling outside an atlas sprite.
    u, v, U, V = plane
    return [round(u % 16 if U-u + u%16 <= 16 else 0, 3), round(v % 16 if V-v + v%16 <= 16 else 0, 3),
            round(U%16 or 16, 3) if U-u + u%16 <= 16 else min(16,U-u),
            round(V%16 or 16, 3) if V-v + v%16 <= 16 else min(16,V-v)]

def box(start, end, material, overrides=None):
    overrides = overrides or {}
    faces = {}
    for d in FACES:
        faces[d] = {"texture":"#" + overrides.get(d, material), "uv": field(d, start, end)}
    return {"from":list(start), "to":list(end), "faces":faces}

def shifted(elements):
    # Side walls stand in the cell outside the floor; the same wall is drawn 16px further along local +z.
    for e in elements:
        e["from"][2] += 16; e["to"][2] += 16
    return elements

def model(name, elements, particle, shift=False, prefix="yw22c_"):
    if shift: elements = shifted(elements)
    mats = {f["texture"][1:] for e in elements for f in e["faces"].values()} | {particle}
    data = {"parent":"minecraft:block/block", "render_type":"minecraft:cutout",
            "textures":{m:"platform_doors:block/stock/yw_"+m for m in sorted(mats)}, "elements":elements}
    data["textures"]["particle"] = "#" + particle
    (MODELS / (prefix+name+".json")).write_text(json.dumps(data, indent=2)+"\n")

# 1.15 coach section (px). Wall cells are drawn 16px further along local z (shifted()): the outer skin 5.2px outside the floor edge
# (shifted z 10.8), the inner face 1.5px inside it (17.5) as before. Rows above the bogey row: 1 = skin 16..30 (below the sill),
# 2 = window 30..46 + header to 48, 3 = skin 48..52 under the roof shoulder. Floor top 12, ceiling 52.
OUT, IN = -5.2, 1.5

def side(marked, yz22=False):
    # Same stamped panel inside and out, with the painted stripes restricted to the exterior: 14px of skin up to the sill at 30px.
    parts = [box((0,0,OUT),(16,14,IN),"paint",{"south":"lining"}),
             box((0,.3,OUT-.2),(16,1.1,OUT),"steel"),
             box((0,9.6,OUT-.25),(16,11.2,OUT),"band"),box((0,12.3,OUT-.25),(16,13.9,OUT),"band")]
    if marked:
        # Looking at the north face, increasing x is to the viewer's left.
        # The YZ22 reads "YZ 22": two letters and two digits, 4.2px each.
        for x, X, mat, width in [(9,13.2,"class_letters_z",7),(4,8.2,"class_number_22",7)] if yz22 else [(9,13.2,"class_letters",7),(2,8.6,"class_number",11)]:
            parts.append({"from":[x,3.2,OUT-.32],"to":[X,6.2,OUT-.32],
                          "faces":{"north":{"texture":"#"+mat,"uv":[0,5,width,10]}}})
    return parts

def plain_side():
    # Skin between the window header (48px) and the roof shoulder (52px); its top lip is the rain-gutter edge.
    return [box((0,0,OUT),(16,4,IN),"paint",{"south":"lining","up":"silver"})]

def lower_plate(y0, y1):
    # 2px plate on the inside-edge line of a wall cell (local z 14..16); the outside is north.
    return [box((0,y0,14),(16,y1,16),"paint")]

def window(aisle, right, table=False):
    # Half of a two-block pane, seen from outside. The left half is green at its left 5px (local x 11..16) with the glass
    # at x 0..11; the right half is the mirror image. 1.15: the opening is 30..46px (local y -2..14 of the row-2 cell); the part
    # also carries the header (to 48px) with the thin pair of cream bands.
    def at(x, X):
        return (16-X, 16-x) if right else (x, X)
    def put(x, y, z, X, Y, Z, material, overrides=None):
        x, X = at(x, X)
        parts.append(box((x,y,z),(X,Y,Z),material,overrides))
    parts = []
    put(11,-2,OUT,16,14,IN,"paint",{"south":"lining"})
    put(0,14,OUT,16,16,IN,"paint",{"south":"lining"})
    for y in (14.4, 15.4):
        put(0,y,OUT-.25,16,y+.6,OUT,"band")
    for x, y, X, Y in [(0,-2,11,-1.2),(0,13.2,11,14),(10.2,-1.2,11,13.2)]:
        put(x,y,OUT-.07,X,Y,IN+.02,"silver")
    put(0,-1.2,-2.0,10.2,13.2,-1.7,"glass")
    put(0,7.6,OUT-.07,10.2,8.4,-1.4,"silver")   # meeting rail of the two-pane (lower lifting) sash
    # Drawn pleats at the outer end leave sight lines through the glazing.
    for x, X, y, z in [(9.4,10.2,-.7,.42),(8.95,9.4,-.2,.67),(8.4,8.95,.3,.38)]:
        put(x,y,z,X,13.2,z+.35,"pillow")
    if aisle:
        # The corridor table spans both halves; its legs and folding flap sit under the glass.
        put(0,-2.9,1.5,10.5,-1.85,4.9,"wood")
        put(8.5,-3.9,1.51,9.5,-2.9,3.25,"steel")
        put(0,-11.5,1.52,9.5,-7,2.6,"wood")
        put(.2,-10.95,2.6,9.3,-7.1,3.15,"quilt")
    if table:
        # YZ22 seat bay: a fixed table between the two facing seats, top 18px over the floor (sill height), 14px long across the
        # pair's joint and 7px deep from the wall, with a wall bracket under it.
        put(0,-2.9,1.5,7.5,-1.85,8.5,"wood")
        put(0,-4.4,1.5,7,-2.9,2.4,"steel")
    return parts

BELLOWS = -6   # gangway bellows stand 4px proud of the end face (-2); a coupled pair still leaves an 8px gap

def bellows(x0, x1, y0, y1):
    # Folded rubber diaphragm: dark body with lighter fold lines, a steel face frame at the outer end.
    el = [box((x0,y0,BELLOWS+.6),(x1,y1,-2),"rubber"), box((x0,y0,BELLOWS),(x1,y1,BELLOWS+.6),"steel")]
    for z in (-2.9, -3.9, -4.9):
        el.append(box((x0,y0,z-.25),(x1,y1,z),"gasket"))
    return el

def end_header():
    # Plain end wall over a gangway door: same skin as the corner cheeks, same face line as the end corners.
    return [box((0,0,-2),(16,16,1.5),"paint",{"south":"lining"})] + bellows(0, 16, 0, 3)

def end_wall(with_bellows=False, axis=0):
    # Northwest corner. The other end cheeks use the three quarter-turn rotations.
    # with_bellows: the door-height corners carry the side posts of the gangway bellows at the gangway edge: model x 12.5..16
    # for the north/south-facing corners, model z 12.5..16 (end face at model x -2) for the east/west ones (model end_s).
    parts = [box((-2,0,-2),(12.5,16,1.5),"paint",{"south":"lining"}),
             box((-2,0,1.5),(1.5,16,12.5),"paint",{"east":"lining"})]
    # Each cheek borders both the center gangway and an adjacent vestibule door.
    # Folded jambs on both openings, in body paint (no dark rubber) so the corner works on either hand.
    folds = [(12.5,13.1,-1.85),(13.1,13.75,-1.25),(13.75,14.45,-2),
             (14.45,15.15,-1.3),(15.15,16,-2)]
    for start, end, outer in folds:
        parts.append(box((start,0,outer),(end,16,1.75),"paint"))
        parts.append(box((outer,0,start),(1.75,16,end),"paint"))
    if with_bellows:
        posts = bellows(12.5, 16, 0, 16)
        if axis == 2:
            for e in posts:
                (x0, y0, z0), (x1, y1, z1) = e["from"], e["to"]
                e.update(box((z0, y0, x0), (z1, y1, x1), e["faces"]["north"]["texture"][1:]))
        parts += posts
    return parts

# Rounded roof shoulder: seven flats (across from the outer face at -2 to the aisle side at 16, bottom, top). 1.13.6: the shoulder
# reaches 6px further down (to the 10px upper side panel) with the same top, about one block tall.
EAVE_PROFILE = [(-2,-.4,-1.35,1.45),(-.4,1.25,.15,3.15),(1.25,3.3,1.7,4.7),
                (3.3,5.9,3.25,6.15),(5.9,9.2,4.65,7.25),(9.2,12.5,5.85,8),(12.5,16,6.55,8.55)]
def drop(y):
    return 8.55 - (8.55 - y) * (8.55 + 7.35) / (8.55 + 1.35)

# 1.15 roof (row-3 local y; 48px above the row-0 base): crown top 19.9 (about 68px), the shoulder falls to 8.9 (56.9px; 4.9 before
# 1.15.5, the side skin above the windows now reaches 4px higher) at the outer
# skin 5.2px outside the floor edge. top_at(c): c = px across from the floor edge (the car's centre line is 24).
CROWN = 19.9
def top_at(c):
    return CROWN - 11*((24-c)/29.2)**2   # 1.15.5: 4px flatter shoulder (was 15)
EAVE_EDGES = (-5.2, -3.4, -1.6, 0, 1.8, 3.8, 6, 8.5, 11.5, 16)

def eave_flats():
    # (from, to, bottom, top) across the car. Over the wall (c < 1.5) the flats start at the ceiling line (local 4 = 52px), so
    # the side skin runs up unbroken to the gutter.
    flats = []
    for a, b in zip(EAVE_EDGES, EAVE_EDGES[1:]):
        lo = 16.0 if b >= 16 else top_at(a) - 2.2   # the last flat reaches down to meet the crown's underside
        flats.append((a, b, 4 if a < IN else round(lo, 2), round(top_at(b - (b-a)/4), 2)))   # wall flats stand on the 52px skin
    return flats

def eave(x0=0, x1=16):
    # Flats follow the rounded roof shoulder; the first one is the body side up to a dark rain-gutter groove, so the roof/side
    # boundary reads as a step. The inward (south) faces get the interior lining.
    flats = eave_flats()
    a0, b0, lo, hi = flats[0]
    gutter = hi - .9
    parts = [box((x0,lo,a0),(x1,gutter,b0),"paint",{"down":"lining","south":"lining"}),
             box((x0,gutter,a0+.6),(x1,hi,b0),"gasket",{"down":"lining","south":"lining"}),
             box((x0,gutter-.35,a0),(x1,gutter,a0+.6),"silver")]
    parts += [box((x0,lo,a),(x1,hi,b),"steel",{"down":"lining","south":"lining"}) for a, b, lo, hi in flats[1:]]
    return parts

def eave_plate(end):
    # End plate (cap models) closing the space under the shoulder at a car end, flush with the end wall below it.
    px0, px1, inner = (0, 1.6, "east") if end == "a" else (14.4, 16, "west")
    return [box((px0,4,a),(px1,lo+.3,b),"paint",{inner:"lining"}) for a, b, lo, hi in eave_flats() if lo > 4.05]

def end_top(axis=0):
    # Vestibule corner in the row under the eave: the end wall stops under each shoulder flat (its bottom, one row up), so
    # the corner follows the rounded roof instead of standing square above it. The across-the-car axis runs from the outer
    # face (-2) inwards: local x for the north/south-facing corners, local z for the east/west ones (model end_top_s).
    parts = []
    for e in end_wall():
        tex = {d: f["texture"][1:] for d, f in e["faces"].items()}
        lo_, hi_ = e["from"][axis], e["to"][axis]
        cuts = sorted({lo_, hi_} | {c for lo, hi, _, _ in EAVE_PROFILE for c in (lo, hi) if lo_ < c < hi_})
        for a, b in zip(cuts, cuts[1:]):
            low = next((l for lo, hi, l, _ in EAVE_PROFILE if lo <= (a + b) / 2 < hi), 99)
            start, end = list(e["from"]), list(e["to"])
            start[axis], end[axis] = a, b
            end[1] = min(end[1], drop(low) + 16)
            if end[1] > start[1]:
                parts.append(box(start, end, tex["north"], tex))
    return parts

DY = 10.8   # 1.15: the old crown (top 9.1) now stands 10.8 higher in the row-3 cell: crown 19.9 (67.9px), garland ventilators 22.4 (70.4px)

def lift(parts, dy):
    for e in parts:
        e["from"][1] += dy; e["to"][1] += dy
    return parts

def roof(vent, z0=0, z1=16):
    parts = [box((0,6.85,z0),(3,8.8,z1),"steel",{"down":"lining"}),
             box((3,7.1,z0),(13,9.1,z1),"steel",{"down":"lining"}),
             box((13,6.85,z0),(16,8.8,z1),"steel",{"down":"lining"})]
    if vent == "garland":
        # 1.14: garland (mushroom) ventilator on the crown: round-ish base, wide cap with a dark gap under it.
        parts.extend([box((5.9,9.1,5.9),(10.1,10.2,10.1),"steel"), box((6.6,9.1,5.3),(9.4,10.2,10.7),"steel"),
                      box((5.3,9.1,6.6),(10.7,10.2,9.4),"steel"), box((6.3,10.2,6.3),(9.7,10.5,9.7),"gasket"),
                      box((5.2,10.5,5.2),(10.8,11.2,10.8),"silver"), box((6.2,11.2,6.2),(9.8,11.6,9.8),"silver")])
    elif vent:
        # Roof stays within the gauge. The fan grille and interior light are separate from the coach shell.
        parts.extend([box((5,9.1,5.2),(11,9.5,10.8),"silver"),
                      box((5.3,6.3,4),(10.7,7.1,12),"silver"),
                      box((6,6,4.6),(10,6.3,11.4),"pillow")])
        for z in (6,7.3,8.6):
            parts.append(box((5.6,9.5,z),(10.4,9.51,z+.55),"gasket"))
    return lift(parts, DY)

# 1.15: bogey-row wall cells. The plate is the body hem (5..16) from the outer skin (shifted z 10.8) to the inner face (17.5), with the
# skirting board above the 12px floor; equipment hangs inwards under the floor slab (local z > 16, y < 8), below the hem line.
HEM = 5
def hem():
    return [box((0,HEM,10.8),(16,16,17.5),"paint",{"south":"lining"}), box((0,HEM,10.6),(16,HEM+.8,10.8),"steel"),
            box((0,12,17.5),(16,13,17.8),"gasket")]

def battery_box():
    el = hem()
    for x in (.8, 8.4):
        el += [box((x,0,16.4),(x+6.8,7.6,27),"under"), box((x-.2,6.4,16.2),(x+7,7.6,27.2),"steel"),
               box((x+2.4,3,16.1),(x+4.4,3.8,16.4),"silver")]
    return el

def water_tank():
    el = hem() + [box((0,-.5,18),(16,7.6,30),"under"), box((0,1,16.8),(16,6.2,31.2),"under")]
    for x in (1, 7.5, 14):
        el.append(box((x,-.8,17.8),(x+1,7.6,30.2),"steel"))
    return el + [box((3,4.6,16.4),(5,5.6,16.8),"silver")]

def air_reservoir():
    el = hem() + [box((.5,1.2,17.8),(15.5,6.4,23),"under"), box((.5,2,17),(15.5,5.6,23.8),"under")]
    for x in (1.5, 13.5):
        el.append(box((x,.9,17.6),(x+1,7.6,23.2),"steel"))
    return el

def pipe_box():
    el = hem() + [box((0,3.4,17),(16,7.6,25),"under")]
    for z in (16.2, 16.9):
        el.append(box((0,2,z),(16,2.6,z+.5),"steel"))
    return el + [box((6,3.8,16.6),(10,7,17),"steel")]

def door_step():
    # Under the vestibule door: the hem is cut away between two jambs (z 10.8..17.5, nothing outside the skin line). Floor-level sill,
    # a first tread 8px (half a block) under the floor and a lower one, hanging below the 5px hem on silver stanchions.
    return [box((0,HEM,10.8),(1.4,16,17.5),"paint",{"south":"lining"}), box((14.6,HEM,10.8),(16,16,17.5),"paint",{"south":"lining"}),
            box((1.4,10.5,10.8),(14.6,12,17.5),"steel"), box((1.4,8,16),(14.6,10.5,17.5),"under"),
            box((1.4,3,10.8),(14.6,4,16),"steel"), box((1.4,0,15.6),(14.6,3,16),"under"),
            box((1.4,-4,10.8),(14.6,-3,13.6),"steel"), box((1.4,-3,13.2),(14.6,0,13.6),"under"),
            box((1.4,3,11.2),(2.2,10.5,12),"silver"), box((13.8,3,11.2),(14.6,10.5,12),"silver")]

def door_pocket(upper):
    # The empty wall cell in front of a vestibule door: jambs in body paint and a vertical grab iron each side.
    el = [box((0,0,14),(1.2,16,16),"paint",{"south":"lining"}), box((14.8,0,14),(16,16,16),"paint",{"south":"lining"})]
    y0, y1 = (2, 16) if not upper else (0, 10)
    for x in (1.8, 13.6):
        el += [box((x,y0,14.1),(x+.6,y1,14.7),"silver")]
        for y in ((y0+.5, y1-1.1) if not upper else (y1-1.1,)):
            el.append(box((x,y,14.7),(x+.6,y+.6,16),"silver"))
    if upper:
        el.append(box((0,14.8,14),(16,16,16),"paint"))
    return el

def berth(upper):
    # 1.15: tops (quilt) above the 12px floor: lower 8px (row-1 local 4), middle 22px (row-2 local 2), upper 32.5px (row-2 local 12.5).
    # lower_berth is the row-1 cell (posts reach down to the floor, 4px under the cell), upper_berth the row-2 cell with the other two.
    parts = []
    def shelf(top):
        y = top - 2.65
        parts.extend([box((2,y,-13),(14,y+.8,16),"wood"),
                      box((2.2,y+.8,-12.85),(13.8,y+2.1,15.8),"sheet"),
                      box((2.2,y+2.1,-4.1),(13.8,y+2.65,15.6),"quilt"),
                      box((3.1,y+2.1,-12.3),(12.9,y+2.95,-7.9),"pillow")])
    bottom = 0 if upper else -4
    shelf(2) if upper else shelf(4)
    if upper:
        shelf(12.5)
    # Guards at the sleeper's feet and a narrow fixed ladder at the aisle side.
    for x in (2.2,5.85):
        parts.append(box((x,bottom,15.2),(x+.58,16,15.8),"silver"))
    for y in (2.8,8.5,14.2):
        parts.append(box((2.78,y,15.26),(5.85,y+.55,15.75),"silver"))
    for y in ((-.65, 9.85) if upper else ()):
        top = min(15.9,y+5.25)
        for x in (7,13.15):
            parts.append(box((x,y+.8,14.9),(x+.45,top,15.4),"steel"))
        parts.append(box((7.45,top-.5,14.95),(13.15,top,15.35),"steel"))
    # Head rail visibly joins the two modules through the ceiling seam.
    parts.append(box((2,bottom,-13),(2.75,16,-12.25),"wood"))
    return parts

def washstand():
    # 1.15: the cell sits 4px above the floor, so the cabinet reaches down to it (model y -4).
    return lift([box((1,0,1),(15,9,10),"wood"),
            box((.5,9,.5),(15.5,9.8,11),"ceramic"),
            box((.5,9.8,.5),(15.5,10.6,2.8),"ceramic"),box((.5,9.8,9.8),(15.5,10.6,11),"ceramic"),
            box((.5,9.8,2.8),(2.5,10.6,9.8),"ceramic"),box((13.5,9.8,2.8),(15.5,10.6,9.8),"ceramic"),
            box((4,9.8,4.5),(12.3,9.89,8.7),"water"),box((8,10.6,1.3),(8.8,13.7,2.1),"silver"),
            box((8,13,2.1),(8.8,13.7,4.5),"silver"),box((7,5.5,10),(9,6,10.38),"silver")], -4)

def coach_floor():
    # The floor is a full cell for collision (0..12); only the 8..12 slab is drawn so the underframe stays visible from outside.
    return [box((0,8,0),(16,12,16),"under",{"up":"floor"})]

def main():
    TEXTURES.mkdir(parents=True,exist_ok=True)
    MODELS.mkdir(parents=True,exist_ok=True)
    textures()
    for name,parts,particle in [
        ("eave_cap_a",eave(-.6,0)+eave_plate("a"),"steel"),("eave_cap_b",eave(16,16.6)+eave_plate("b"),"steel"),
        ("roof_cap_a",roof(False,-.6,0)+[box((0,4,0),(16,18,1.6),"paint",{"south":"lining"})],"steel"),
        ("roof_cap_b",roof(False,16,16.6)+[box((0,4,14.4),(16,18,16),"paint",{"north":"lining"})],"steel"),
        ("end_header",end_header(),"paint"),
        ("end",end_wall(True),"paint"),("end_s",end_wall(True,2),"paint"),("end_top",end_top(),"paint"),("end_top_s",end_top(2),"paint"),
        ("eave",eave(),"steel"),("roof",roof(False),"steel"),("vented_roof",roof(True),"steel"),("garland_roof",roof("garland"),"steel"),
        ("battery_box",battery_box(),"under"),("water_tank",water_tank(),"under"),("air_reservoir",air_reservoir(),"under"),
        ("pipe_box",pipe_box(),"under"),("door_step",door_step(),"steel"),("hem",hem(),"paint"),
        ("door_pocket",door_pocket(False),"paint"),("door_pocket_top",door_pocket(True),"paint"),
        ("lower_berth",berth(False),"quilt"),("upper_berth",berth(True),"quilt"),("washstand",washstand(),"ceramic")]:
        model(name,parts,particle)
    model("coach_floor",coach_floor(),"under",prefix="")
    # Wall pieces standing in the outer cell, drawn 16px along local z.
    model("lower_side_plate",lower_plate(0,8),"paint")
    model("lower_side_plate_top",lower_plate(HEM,16),"paint")
    for name,parts in [("side",side(False)),("upper_side",plain_side()),("marked_side",side(True)),
                       *((f"{kind}_{half}",window(kind=="aisle_window",half=="right"))
                         for kind in ("window","aisle_window") for half in ("left","right"))]:
        model(name,parts,"paint",shift=True)
    for name,parts in [("yz22_marked_side",side(True,True)),*((f"yz22_window_{half}",window(False,half=="right",True)) for half in ("left","right"))]:
        model(name,parts,"paint",shift=True,prefix="")

if __name__ == "__main__":
    main()
