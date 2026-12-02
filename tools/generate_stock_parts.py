"""Generate the registries' collision profiles and matching Minecraft resources. No third-party packages."""
import json
from pathlib import Path

from generate_yw22c import eave_flats   # the coach roof shoulder solid follows the model flats

ROOT = Path(__file__).resolve().parents[1] / "src/main/resources"
ASSETS = ROOT / "assets/platform_doors"
DATA = ROOT / "data/platform_doors"
ID = "platform_doors:"

def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def walls(depth):
    return [[0, 0, -2, 16, 16, depth]]

# Low-complexity north-facing selection/collision volumes. Opposite side panels rotate
# into the opposite edge cell, leaving the aisle and the actual doorways clear.
shapes = {
    "equipment": [[1, 3, 1, 15, 14, 15], [4, 14, 3, 12, 16, 13]],
    "tank": [[0, 3, 3, 16, 13, 13], [2, 5, 1, 14, 11, 15], [3, 13, 4, 13, 16, 12]],
    "wall": walls(2),
    # Side walls stand in the cell outside the 48px floor. Their model is drawn at local z 14..17.5 so the wall face is where it
    # always was; only the 14..16 part is solid, the 1.5px inside the interior column has no shape.
    "side": [[0, 0, 14, 16, 16, 16]],
    # Lower half of a 2px plate against the south edge (north = outside); the top-half shape is this one raised 8px in Java.
    "lower_plate": [[0, 0, 14, 16, 8, 16]],
    # 1.14 coach hem pieces in the bogey row (upper 7px of the plate; equipment under the floor has no shape) and the
    # door pocket jambs in front of a vestibule door (the gap between them is the way in).
    "under_plate": [[0, 5, 10.8, 16, 16, 16]],   # 1.15 coach hem: 5..16px from the outer skin 5.2px outside the floor edge
    # 1.15 coach walls (outer skin at z 10.8): side/window/lettered panel, skin under the roof shoulder (48..52px), door step with its jambs.
    "yw_side": [[0, 0, 10.8, 16, 16, 16]],
    "yw_upper": [[0, 0, 10.8, 16, 4, 16]],
    "yw_step": [[0, 5, 10.8, 1.4, 16, 16], [14.6, 5, 10.8, 16, 16, 16], [1.4, 10.5, 10.8, 14.6, 12, 16], [1.4, 0, 10.8, 14.6, 4, 16]],
    "coach_floor": [[0, 0, 0, 16, 12, 16]],
    "pocket": [[0, 0, 14, 1.2, 16, 16], [14.8, 0, 14, 16, 16, 16]],
    "right_cheek": walls(2) + [[14.5, 0, -2, 18, 16, 16]],
    # The windscreen leans back in small steps (about 9 degrees overall). Corner blocks are turned across the diagonal for the other side, so their
    # shapes are symmetric under swapping x and z.
    "windscreen": [[0, 0, -2, 16, 6, 2.6], [0, 6, 0, 16, 16, 6.5]],
    "corner_glass": [[-2, 0, -2, 16, 8, 2.6], [-2, 0, -2, 2.6, 8, 16], [0, 8, 0, 16, 16, 6.5], [0, 8, 0, 6.5, 16, 16],
                     [-2, 8, 0, 1.5, 16, 16], [0, 8, -2, 16, 16, 1.5]],
    "visor": [[-2, 0, 2, 16, 9, 16], [2, 0, -2, 16, 9, 16]],
    "end": [[-2, 0, -2, 1.5, 16, 16], [-2, 0, -2, 16, 16, 1.5]],
    "roof": [[0, 4, 0, 16, 16, 16]],
    "eave": [[0, 4, a, 16, hi, b] for a, b, lo, hi in eave_flats()],   # 1.15: row-3 shoulder, nothing below the 52px ceiling line
    # DF4B roof: a shallow arc over the two-block body, crown 9.6px over the ceiling (9px over the cab), no dome.
    "df4_eave": [[0, 0, -2, 16, 3, 16], [0, 3, 0, 16, 4.6, 16], [0, 4.6, 4, 16, 6.4, 16], [0, 6.4, 9, 16, 7.9, 16], [0, 7.9, 14, 16, 8.8, 16]],
    "cab_eave": [[0, 0, -2, 16, 3, 16], [0, 3, 0, 16, 4.4, 16], [0, 4.4, 4, 16, 6.1, 16], [0, 6.1, 9, 16, 7.5, 16], [0, 7.5, 14, 16, 8.4, 16]],
    "cab_crown": [[0, 0, 0, 16, 9, 16]],
    "df4_roof": [[0, 0, 0, 16, 9.6, 16]],
    "df4_fan_roof": [[0, 0, 0, 16, 11.4, 16]],
    "lower_berth": [[2, 1.35, -13, 14, 4.3, 16], [2.2, 0, 15.2, 6.45, 16, 15.8]],   # 1.15: lower berth only, top 8px over the 12px floor
    "upper_berth": [[2, 0, -13, 14, 2.3, 16], [2, 9.85, -13, 14, 12.8, 16], [2.2, 0, 15.2, 6.45, 13, 15.8]],   # middle (22px) and upper (32.5px) berths
    # 1.15.8 semi-compartment partitions (see generate_yw22c.berth): the berth plus its wall at local x 15.2..16 (a) or 0..0.8 (b).
    "lower_berth_partition_a": [[2, 1.35, -13, 14, 4.3, 16], [2.2, 0, 15.2, 6.45, 16, 15.8], [15.2, 0, -13.5, 16, 16, 16]],
    "lower_berth_partition_b": [[2, 1.35, -13, 14, 4.3, 16], [2.2, 0, 15.2, 6.45, 16, 15.8], [0, 0, -13.5, .8, 16, 16]],
    "upper_berth_partition_a": [[2, 0, -13, 14, 2.3, 16], [2, 9.85, -13, 14, 12.8, 16], [2.2, 0, 15.2, 6.45, 13, 15.8], [15.2, 0, -13.5, 16, 16, 16]],
    "upper_berth_partition_b": [[2, 0, -13, 14, 2.3, 16], [2, 9.85, -13, 14, 12.8, 16], [2.2, 0, 15.2, 6.45, 13, 15.8], [0, 0, -13.5, .8, 16, 16]],
    "washstand": [[.5, 0, .5, 15.5, 6.6, 11], [8, 6.6, 1.3, 8.8, 9.7, 4.5]],
    "pilot": [[-14, 0, -7, 30, 7, 2], [-14, 7, -2, 30, 16, 2], [3.5, 5, -6, 12, 10.6, 4]],
    "motor": [[2, 0, 0, 14, 13, 16], [1, 5, 0, 15, 11, 16]],
    "generator": [[2, 0, 0, 14, 13, 16]],
    "desk": walls(2) + [[-2, 0, -2, 1.5, 16, 16], [1.2, 0, 1.4, 15.3, 9.1, 12.4], [2, 9, 2, 14, 13, 7]],
}
# ID, English, Japanese, collision profile. Model IDs match the block IDs.
parts = [
    ("stock_equipment","Underframe Equipment Cabinet","床下機器箱","equipment"),
    ("stock_tank","Underframe Tank","床下タンク","tank"),
    ("df4_side","DF4B Side Panel","東風4B形 側板","side"),
    ("df4_bogie_skirt","DF4B Bogie Skirt Panel","東風4B形 台車部裾板","side"),
    ("df4_tank_side","DF4B Fuel Tank Side Panel","東風4B形 燃料タンク付き側板","side"),
    ("df4_battery_side","DF4B Battery Box Side Panel","東風4B形 蓄電池箱付き側板","side"),
    ("df4_reservoir_side","DF4B Air Reservoir Side Panel","東風4B形 空気だめ付き側板","side"),
    ("df4_grille","DF4B Upper Louvre Panel","東風4B形 上部ルーバー板","side"),
    ("df4_cooling_intake","DF4B Lower Louvre Door","東風4B形 下部ルーバー扉","side"),
    ("df4_side_window","DF4B Hood Side Window","東風4B形 機関室側窓","side"),
    ("df4_mesh_louvre","DF4B Mesh Louvre Panel","東風4B形 金網ルーバー板","side"),
    ("df4_small_window","DF4B Small Hood Window (Right-Edge Half)","東風4B形 機関室小窓（右縁の半分）","side"),
    ("df4_small_window_l","DF4B Small Hood Window (Left-Edge Half)","東風4B形 機関室小窓（左縁の半分）","side"),
    ("df4_side_number","DF4B Numbered Side Panel","東風4B形 番号入り側板","side"),
    ("df4_side_depot","DF4B Depot Lettered Side Panel","東風4B形 配属標記入り側板","side"),
    ("df4_hatch","DF4B Equipment Hatch","東風4B形 機器室点検扉","side"),
    ("df4_cab_wall","DF4B Cab Side Wall","東風4B形 運転室側壁","side"),
    ("df4_cab_window","DF4B Cab Side Window","東風4B形 運転室側窓","side"),
    ("df4_nose","DF4B Numbered Nose","東風4B形 前面標識板","wall"),
    ("df4_marker_panel","DF4B Marker Light Panel","東風4B形 標識灯パネル","right_cheek"),
    ("df4_windscreen","DF4B Cab Windscreen","東風4B形 前面窓","corner_glass"),
    ("df4_windscreen_center","DF4B Center Windscreen","東風4B形 中央前面窓","windscreen"),
    ("df4_visor","DF4B Cab Front Roof Corner","東風4B形 運転室前面屋根角","visor"),
    ("df4_cab_roof_edge","DF4B Cab Roof Shoulder","東風4B形 運転室屋根肩部","cab_eave"),
    ("df4_cab_roof","DF4B Cab Roof Crown","東風4B形 運転室屋根中央部","cab_crown"),
    ("df4_roof_edge","DF4B Hood Roof Shoulder","東風4B形 機関室屋根肩部","df4_eave"),
    ("df4_roof","DF4B Hood Roof Crown","東風4B形 機関室屋根中央部","df4_roof"),
    ("df4_headlamp","DF4B Headlight","東風4B形 前照灯","df4_roof"),
    ("df4_radiator_roof","DF4B Radiator Fan Roof","東風4B形 冷却ファン付き屋根","df4_fan_roof"),
    ("df4_pilot","DF4B Pilot and Coupler","東風4B形 排障器・連結器","pilot"),
    ("df4_diesel","DF4B Diesel Engine Section","東風4B形 ディーゼル機関","motor"),
    ("df4_generator","DF4B Main Generator","東風4B形 主発電機","generator"),
    ("df4_desk","DF4B Driver’s Instrument Desk","東風4B形 運転台計器盤","desk"),
    ("yw22c_side","YW22C Coach Side","YW22C形 客車側板","yw_side"),
    ("yw22c_upper_side","Coach Upper Side Panel","客車上部側板","yw_upper"),
    ("yw22c_lower_side_plate","Coach Lower Side Plate","客車下部側板","lower_plate"),
    ("yw22c_battery_box","YW22C Battery Box Hem","YW22C形 蓄電池箱付き裾板","under_plate"),
    ("yw22c_water_tank","YW22C Water Tank Hem","YW22C形 水タンク付き裾板","under_plate"),
    ("yw22c_air_reservoir","YW22C Air Reservoir Hem","YW22C形 空気だめ付き裾板","under_plate"),
    ("yw22c_pipe_box","YW22C Pipe Box Hem","YW22C形 配管箱付き裾板","under_plate"),
    ("yw22c_door_step","YW22C Door Step","YW22C形 乗降ステップ","yw_step"),
    ("yw22c_hem","YW22C Hem Plate","YW22C形 裾板","under_plate"),
    ("coach_floor","Coach Floor","客車床板","coach_floor"),
    ("yw22c_door_pocket","YW22C Door Pocket with Grab Irons","YW22C形 乗降口（手すり付き）","pocket"),
    ("yw22c_door_pocket_top","YW22C Upper Door Pocket","YW22C形 乗降口上部","pocket"),
    ("yw22c_marked_side","YW22C Lettered Coach Side","YW22C形 表記入り側板","yw_side"),
    ("yw22c_window_left","YW22C Compartment Window (Left Half)","YW22C形 寝台室窓（左半分）","yw_side"),
    ("yw22c_window_right","YW22C Compartment Window (Right Half)","YW22C形 寝台室窓（右半分）","yw_side"),
    ("yw22c_aisle_window_left","YW22C Corridor Window (Left Half)","YW22C形 通路側窓（左半分）","yw_side"),
    ("yw22c_aisle_window_right","YW22C Corridor Window (Right Half)","YW22C形 通路側窓（右半分）","yw_side"),
    ("yw22c_end","YW22C Vestibule Corner","YW22C形 デッキ妻角","end"),
    ("yw22c_end_top","YW22C Upper Vestibule Corner","YW22C形 デッキ妻角（屋根下）","end"),
    ("yw22c_eave","YW22C Curved Roof Shoulder","YW22C形 丸屋根肩部","eave"),
    ("yw22c_roof","YW22C Roof Crown","YW22C形 丸屋根中央部","roof"),
    ("yw22c_vented_roof","YW22C Roof Vent","YW22C形 通風器付き屋根","roof"),
    ("yw22c_garland_roof","YW22C Garland Ventilator Roof","YW22C形 ガーランド形通風器付き屋根","roof"),
    ("yw22c_lower_berth","YW22C Lower Berth","YW22C形 下段寝台","lower_berth"),
    ("yw22c_upper_berth","YW22C Middle and Upper Berths","YW22C形 中段・上段寝台","upper_berth"),
    ("yw22c_lower_berth_partition_a","YW22C Lower Berth with Partition (Right)","YW22C形 下段寝台（仕切り壁付き・右）","lower_berth_partition_a"),
    ("yw22c_lower_berth_partition_b","YW22C Lower Berth with Partition (Left)","YW22C形 下段寝台（仕切り壁付き・左）","lower_berth_partition_b"),
    ("yw22c_upper_berth_partition_a","YW22C Middle and Upper Berths with Partition (Right)","YW22C形 中段・上段寝台（仕切り壁付き・右）","upper_berth_partition_a"),
    ("yw22c_upper_berth_partition_b","YW22C Middle and Upper Berths with Partition (Left)","YW22C形 中段・上段寝台（仕切り壁付き・左）","upper_berth_partition_b"),
    ("yw22c_washstand","YW22C Washstand","YW22C形 洗面台","washstand"),
    ("yz22_marked_side","YZ22 Lettered Coach Side","YZ22形 表記入り側板","yw_side"),
    ("yz22_window_left","YZ22 Table Window (Left Half)","YZ22形 テーブル付き窓（左半分）","yw_side"),
    ("yz22_window_right","YZ22 Table Window (Right Half)","YZ22形 テーブル付き窓（右半分）","yw_side"),
]
def ingredient(item):
    return {"tag":item[1:]} if item.startswith("#") else {"item":item}

plate = "create:iron_sheet"
df_side, yw_side = ID+"df4_side", ID+"yw22c_side"
glass = "minecraft:glass_pane"
# Most profiles are cut from a matching panel. Windows, bedding and machinery use their own materials.
craft = {
    "df4_side": ([plate,"minecraft:green_dye","minecraft:lime_dye"], 3),
    "yw22c_side": ([plate,"minecraft:green_dye","minecraft:yellow_dye"], 3),
    "df4_cab_window": ([df_side, glass], 2),
    "df4_headlamp": ([df_side, glass, "minecraft:glowstone_dust"], 1),
    "df4_marker_panel": ([df_side,"minecraft:redstone_torch"], 2),
    "df4_radiator_roof": ([df_side, "create:propeller"], 1),
    "df4_diesel": ([plate, "minecraft:piston", "create:shaft"], 2),
    "df4_generator": ([plate, "create:shaft", "minecraft:copper_ingot"], 1),
    "df4_desk": ([df_side, "minecraft:lever", "minecraft:compass"], 1),
    "yw22c_window_left": ([yw_side, glass], 2),
    "yz22_window_left": ([yw_side, glass, "#minecraft:planks"], 2),
    "yw22c_lower_berth": ([plate, "#minecraft:planks", "#minecraft:wool", "minecraft:ladder"], 1),
    "yw22c_upper_berth": ([plate, "#minecraft:wool", "minecraft:ladder"], 1),
    "yw22c_washstand": (["minecraft:bucket", plate, "#minecraft:planks"], 1),
}
WINDOWS = ("yw22c_window_right","yw22c_aisle_window_left","yw22c_aisle_window_right")
# Roof parts grow 2px at a car end with no neighbour (see CappedStockPartBlock): model family, and the axis it extends along.
CAPPED = {"yw22c_roof":"yw22c_roof","yw22c_vented_roof":"yw22c_roof","yw22c_garland_roof":"yw22c_roof","yw22c_eave":"yw22c_eave"}
# Corner blocks drawn for the port side; the starboard block (turned 90 degrees) uses the model mirrored across the diagonal.
CORNERS = ("df4_windscreen", "df4_visor", "yw22c_end_top")
# Parts with an extra boolean state and the model it selects: skirt = the dark underframe band of a floor-level side panel,
# header = the plain wall over a door / windscreen (see SkirtedStockPartBlock, HeaderStockPartBlock).
FLAGGED = {"df4_side":("skirt","platform_doors:block/stock/df4_skirt"), "yw22c_side":("skirt","platform_doors:block/stock/stock_skirt"),
           "df4_nose":("header",ID+"block/stock/df4_nose_header"), "yw22c_end":("header",ID+"block/stock/yw22c_end_header")}
def recipe_for(name):
    result = {"id":ID+name,"count":1}
    if name in craft:
        ingredients, result["count"] = craft[name]
        return {"type":"minecraft:crafting_shapeless","category":"building","ingredients":list(map(ingredient,ingredients)),"result":result}, ingredients[0]
    source = df_side if name.startswith("df4_") else yw_side if name.startswith("yw22c_") else plate
    if name.startswith("df4_windscreen"): source = ID+"df4_cab_window"
    if name in WINDOWS: source = ID+"yw22c_window_left"
    if name == "yz22_window_right": source = ID+"yz22_window_left"
    elif name.startswith("yz22_"): source = yw_side
    return {"type":"minecraft:stonecutting","ingredient":ingredient(source),"result":result}, source

def generate():
    write(ROOT/"platform_doors/stock_shapes.json", {key:shapes[shape] for key, en, ja, shape in parts})
    for key, en, ja, shape in parts:
        model = ID+"block/stock/"+key
        turns = list(zip((0,90,180,270),("north","east","south","west")))
        if key in CAPPED:
            fam = ID+"block/stock/"+CAPPED[key]
            state = {"multipart":[{"when":{"facing":face},"apply":{"model":model,**({"y":angle} if angle else {})}}
                                  for angle,face in turns]+[
                {"when":{"facing":face,"end_"+end:"true"},"apply":{"model":f"{fam}_cap_{end}",**({"y":angle} if angle else {})}}
                for angle,face in turns for end in "ab"]}
        elif key == "yw22c_lower_side_plate":
            state = {"variants":{f"facing={face},half={half}":{"model":model+("_top" if half=="top" else ""),**({"y":angle} if angle else {})}
                                 for angle,face in turns for half in ("bottom","top")}}
        elif key in FLAGGED:
            flag, flagged = FLAGGED[key]
            cases = [({flag:"false"},model),({flag:"true"},flagged)]
            # The YW22C corner's gangway bellows post sits on the other model edge when the corner is turned east/west.
            side = lambda m, face: m + "_s" if key == "yw22c_end" and m == model and face in ("east","west") else m
            state = {"multipart":[{"when":{"facing":face,**when},"apply":{"model":side(m,face),**({"y":angle} if angle else {})}}
                                  for angle,face in turns for when,m in cases]}
        elif key in CORNERS:
            state = {"variants":{"facing="+face:{"model":model+("_s" if face in ("east","west") else ""),**({"y":angle} if angle else {})}
                                 for angle,face in turns}}
        else:
            state = {"variants":{"facing="+face:{"model":model,**({"y":angle} if angle else {})} for angle,face in turns}}
        write(ASSETS/f"blockstates/{key}.json", state)
        # The material profile itself is the inventory icon. Give tall/wide pieces a little more room.
        item = {"parent":model}
        if key=="df4_pilot": item["display"]={"gui":{"rotation":[30,225,0],"translation":[0,1,0],"scale":[.32,.32,.32]}}
        write(ASSETS/f"models/item/{key}.json",item)
        recipe, unlock = recipe_for(key)
        write(DATA/f"recipe/{key}.json",recipe)
        write(DATA/f"advancement/recipes/building_blocks/{key}.json", {
            "parent":"minecraft:recipes/root","criteria":{
                "has_material":{"trigger":"minecraft:inventory_changed","conditions":{"items":[{"items":unlock}]}},
                "has_the_recipe":{"trigger":"minecraft:recipe_unlocked","conditions":{"recipe":ID+key}}},
            "requirements":[["has_material","has_the_recipe"]],"rewards":{"recipes":[ID+key]}})
        write(DATA/f"loot_table/blocks/{key}.json",{"type":"minecraft:block","pools":[{"rolls":1,
            "entries":[{"type":"minecraft:item","name":ID+key}],"conditions":[{"condition":"minecraft:survives_explosion"}]}]})
    for lang, i, tab in (("ja_jp",2,"中国鉄道の車両部品"),("en_us",1,"Chinese Rolling Stock")):
        path=ASSETS/f"lang/{lang}.json"
        s=json.loads(path.read_text())
        s["itemGroup.platform_doors.rolling_stock"]=tab
        s["platform_doors.bogey.df4_three_axle"]="東風4B形 三軸台車" if lang=="ja_jp" else "DF4B Three-Axle Bogey"
        s["platform_doors.bogey.yw22c_two_axle"]="YW22C形 二軸台車" if lang=="ja_jp" else "YW22C Two-Axle Bogey"
        s["platform_doors.bogey.yw22c_two_axle_drive"]="YW22C形 二軸台車（発電機駆動）" if lang=="ja_jp" else "YW22C Two-Axle Bogey (Generator Drive)"
        s.update({"block.platform_doors."+p[0]:p[i] for p in parts})
        write(path,s)
    path=ROOT/"data/minecraft/tags/block/mineable/pickaxe.json"
    tag=json.loads(path.read_text())
    tag["values"]=list(dict.fromkeys([*tag["values"],*(ID+p[0] for p in parts)]))
    write(path,tag)

if __name__=="__main__":
    generate()
