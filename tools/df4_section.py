"""The DF4B's body section, shared by generate_df4_bbmodel.py (front, roof) and generate_df4_sides.py (side walls).
Everything is in model pixels; y = 0 is the floor top, the body is 52 px wide at its widest (y 16..20, the window-sill band)."""
# Side tumblehome: how far the outer skin lies inside the 52 px outline at height y. Convex in section: <= 1.8 px tuck at the
# solebar (the 48 px floor cubes end 2 px inside the outline, so a deeper tuck would bury the skirt in the concrete), vertical-ish in the middle, curving in through the top of the eave band (y 35..38; 1.13.0 raised the eave by 3 px) into the roof shoulder.
INSET = ((-20, 0.0), (35, 0.0), (38, 1.2))
# Front elevation: how far the centre of the cab front lies behind its furthest point (px), as a polyline over height.
# Furthest forward at the emblem / headlamp-pair level (y 9), receding below it to the lower band and above it along the
# windscreen (16..35) and forehead (35..38) back into the brow.
LEAN = ((-12, 2.0), (0, 3.0), (4.5, 1.2), (9, 0.0), (16, 0.6), (20, 1.0), (24, 2.2), (35, 4.5), (38, 5.5))


def interp(table, y):
    if y <= table[0][0]:
        return table[0][1]
    for (y0, v0), (y1, v1) in zip(table, table[1:]):
        if y <= y1:
            return v0 + (v1 - v0) * (y - y0) / (y1 - y0)
    return table[-1][1]


def inset(y):
    return interp(INSET, y)


def lean_at(y):
    return interp(LEAN, y)


# 1.15.0 size: the finished meshes are scaled about the floor top / the centre line (generate_df4_bbmodel.stretch). Height: the roof
# top stands 89.6 px above the rail (5.6 blocks); width: 52 px of the design -> 62.4 px (3.9 blocks).
SY = 1.2984   # heights above the floor
SX = 1.2      # across the train, about the centre line
