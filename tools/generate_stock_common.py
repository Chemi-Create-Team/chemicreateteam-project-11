"""Common pressed-steel chassis parts. Coordinates in model pixels, 16px per block."""
from pathlib import Path
import json
from PIL import Image, ImageDraw

ASSETS = Path(__file__).resolve().parents[1] / "src/main/resources/assets/platform_doors"
MODELS = ASSETS / "models/block/stock"
TEXTURES = ASSETS / "textures/block/stock"
TEXTURES.mkdir(parents=True, exist_ok=True)
MODELS.mkdir(parents=True, exist_ok=True)

def texture(name, base, details):
    image=Image.new("RGB",(16,16),base)
    for x in range(16):
        for y in range(16):
            delta = ((x*11 + y*19 + x*y*3)%7)-3
            image.putpixel((x,y),tuple(c+delta for c in base))
    pen=ImageDraw.Draw(image)
    details(pen)
    image.save(TEXTURES/("stock_"+name+".png"))

def steel(d):
    d.line((0,0,15,0),fill=(74,78,77))
    d.line((0,15,15,15),fill=(36,40,40))
    for x,y in ((2,3),(13,3),(2,12),(13,12)):
        d.point((x,y),fill=(80,83,81));d.point((x,y+1),fill=(35,39,39))
def door(d):
    d.rectangle((0,1,15,15),outline=(34,38,37)); d.line((2,2,13,2),fill=(71,74,69))
    for y in (4,6,8):d.line((3,y,12,y),fill=(36,40,39))
    d.line((10,11,12,11),fill=(120,124,116));d.point((12,12),fill=(44,50,46))

texture("beam",(54,58,57),steel)
texture("cabinet",(57,61,57),door)
texture("strap",(62,64,61),steel)

def box(a,b,tx="beam",faces=None):
    return {"from":a,"to":b,"faces":{f:{"texture":"#"+(faces or {}).get(f,tx)} for f in ("up","down","north","south","east","west")}}

def model(name,elements):
    o={"parent":"minecraft:block/block","textures":{t:"platform_doors:block/stock/stock_"+t for t in ("beam","cabinet","strap")},"elements":elements}
    o["textures"]["particle"]="#beam"
    (MODELS/(name+".json")).write_text(json.dumps(o,indent=2)+"\n")

# Lower body side of the YW22C in the bogey row (yw22c_side, skirt=true; the DF4B has df4_skirt). Since 1.13.4 the green body runs
# down to the bogeys like the DF4B one: a green plate on the wall panels' face line (z 14.35) over a 3px dark beam, inside the cell.
def face_box(a,b,tx):
    v=[0,16-b[1],16,16-a[1]]
    uv={"north":v,"south":v,"east":[0,v[1],b[2]-a[2],v[3]],"west":[0,v[1],b[2]-a[2],v[3]],"up":[0,0,16,b[2]-a[2]],"down":[0,0,16,b[2]-a[2]]}
    return {"from":a,"to":b,"faces":{f:{"texture":"#"+tx,"uv":uv[f]} for f in uv}}
(MODELS/"stock_skirt.json").write_text(json.dumps({"parent":"minecraft:block/block",
    "textures":{"paint":"platform_doors:block/stock/yw_paint","beam":"platform_doors:block/stock/stock_beam","particle":"#paint"},
    "elements":[face_box([0,3,14.35],[16,16,16],"paint"),face_box([0,0,14.6],[16,3,16],"beam")]},indent=2)+"\n")
model("stock_equipment",[
    box([1,3,1],[15,14,15],faces={"north":"cabinet","south":"cabinet","west":"cabinet","east":"cabinet"}),
    box([2,14,2],[4,16,14],"strap"),box([12,14,2],[14,16,14],"strap")])
# Eight-flat tank along its length. Overlapping inner sections are hidden by the bands.
els=[box([3,2,0],[13,14,16]),box([1,4,0],[15,12,16])]
for x,angle in ((3,45),(13,-45)):
    for y,sgn in ((4,1),(12,-1)):
        e=box([x-1.4,y-1.4,0],[x+1.4,y+1.4,16])
        e["rotation"]={"origin":[x,y,8],"axis":"z","angle":angle*sgn}
        els.append(e)
for z in (1.5,13.5):
    els.extend([box([2.8,1.7,z],[13.2,14.2,z+1],"strap"),box([.8,4,z],[15.2,12,z+1],"strap"),box([4,14.2,z],[12,16,z+1],"strap")])
model("stock_tank",els)
