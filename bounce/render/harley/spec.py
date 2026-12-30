"""Shared anchor coordinates for harley.* parts.

Units are metres. Bike sits on the ground at z = 0, upright, front wheel toward +y,
rider's right side is +x (exhaust side), left side is -x (primary / belt side).
Each part module builds its own geometry at these anchors; do not move the shared
anchors without telling the other parts (they interlock).

Overall size: length ~4.2 m (y -2.05..2.30), width ~1.55 m (bars), height ~2.95 m
(3.3 m with rider, 3.05 m with touring windshield).
"""

# ---- wheels (both outer radii 0.70 -> ground contact at z = 0.000)
WHEEL_Z = 0.70
FRONT_AXLE = (0.0, 1.86, WHEEL_Z)
REAR_AXLE = (0.0, -1.54, WHEEL_Z)
FRONT_TYRE = dict(r_out=0.70, r_rim=0.43, width=0.26)   # 130/90-16 style front
REAR_TYRE = dict(r_out=0.70, r_rim=0.37, width=0.36)    # fat 180/65-16 style rear

# ---- fenders: arc around the axle, angle 0 = straight up (+z), +angle tilts toward +y
FRONT_FENDER = dict(r=0.742, width=0.32, a0=-56.0, a1=42.0)
REAR_FENDER = dict(r=0.742, width=0.42, a0=34.0, a1=124.0)

# ---- frame & suspension
FORK_X = 0.19
FORK_TOP = (0.19, 1.16, 2.05)       # fork cap (top of tubes)
FORK_TRIPLE_TOP = (0.0, 1.10, 2.10)
FORK_TRIPLE_BOT = (0.0, 1.25, 1.72)
RAKE_DEG = 26.5                     # fork inclination from vertical
SWINGARM_PIVOT = (0.16, -0.36, 0.68)
SHOCK_TOP = (0.225, -0.92, 1.28)
SHOCK_BOT = (0.215, -1.32, 0.80)
KICK_PIVOT = (-0.20, -0.08, 0.48)
KICK_FOOT = (-0.47, -0.18, 0.03)

# ---- engine (45-degree V-twin), exhaust, pegs
CRANK_C = (0.0, 0.16, 0.72)
CYL_BASE_Y = 0.125                  # +/- y offset of the two cylinder bases from CRANK_C
CYL_TILT_DEG = 22.5                 # each cylinder axis tilts 22.5 deg out from vertical
PRIMARY_X = -0.30                   # outer face of left-side primary / belt cover
AIRBOX_X = 0.40                     # outer face of right-side air cleaner
EXHAUST_TIPS = ((0.38, -1.64, 0.60), (0.38, -1.98, 0.44))   # upper/rear + lower/front muffler tips
FOOTBOARD = dict(x=0.40, y=0.74, z=0.55, size=(0.22, 0.38, 0.045))

# ---- bodywork
TANK = dict(y0=0.22, y1=1.18, z_bot=1.43, z_top=1.94, half_width=0.36)
SEAT = dict(y_front=0.20, y_rear=-1.36, z_bot=1.13, z_top=1.46)
TAIL_LAMP = (0.0, -1.83, 1.16)
PLATE = (0.0, -1.99, 0.80)

# ---- front end
HEADLAMP_C = (0.0, 1.42, 1.72)
HEADLAMP_R = 0.235
GAUGE_POS = ((0.14, 1.22, 2.03), (-0.14, 1.22, 2.03))       # speedo (+x) / tach (-x)
BAR_CENTER = (0.0, 1.14, 2.18)
GRIP_R = (0.71, 0.82, 2.35)         # right grip centre
GRIP_L = (-0.71, 0.82, 2.35)        # left grip centre

# ---- touring kit
SADDLEBAG = dict(x=0.475, y=-1.35, z=1.12, size=(0.29, 0.74, 0.56))
SISSYBAR_TOP = (0.0, -1.42, 2.26)
WINDSHIELD = dict(z0=1.84, z1=2.48, y_top=1.19, half_width=0.46)

# ---- rider (Roblox-style blocky character, seated)
RIDER_SEAT = (0.0, -0.30, 1.44)     # hip centre on the seat
RIDER_HANDS = (GRIP_R, GRIP_L)
RIDER_FEET = ((0.36, 0.70, 0.63), (-0.36, 0.70, 0.63))
