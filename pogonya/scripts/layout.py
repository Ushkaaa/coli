"""World layout constants (metres). Avenue along +Y, X=0 = median centre. Derived from the
drone reference through calib.py (frame-0 camera at x=23.3, y=0, z=72)."""
import math

AVE_CURB = 17.0                       # avenue curb |x|
LANE_W = 3.5
JAM = [3.35, 6.85, 10.35, 13.85]      # jam lanes (traffic heads +Y)
ONC = [-3.35, -6.85, -10.35, -13.85]  # opposite lanes (traffic heads -Y)
MED = 1.6
BL_W = -26.8                          # west building line
BL_E = 23.0                           # east building line

EW0, EW_PITCH, EW_HW, EW_SW = 150.0, 73.0, 7.0, 5.0     # full cross streets y = EW0 + k*EW_PITCH
EW_NORTH = [EW0 + EW_PITCH * k for k in range(0, 20)]
S1_Y, S1_HW = 65.0, 5.0               # T-junction street seen at the bottom of the reference (west only): roadway y 60..70
S8_Y, S8_HW = -8.0, 5.0               # CHASE side street: roadway y -13..-3 (two lanes + kerb parking)
S8_N, S8_S = 1.0, -17.0               # building lines north / south of it
EW_SOUTH = [-81.0, -154.0, -227.0, -300.0]
W1_X = -215.0                         # first N-S street west of the avenue (roadway +-6, sidewalk 4)
NS_WEST = [W1_X - 170.0 * k for k in range(0, 7)]
NS_EAST = [215.0 + 170.0 * k for k in range(0, 5)]
NS_HW, NS_SW = 6.0, 4.0
SEC2_X = -48.0                        # narrow street between the chase street and S1 (sedan of beat 8)
SEC_X, SEC_HW = -60.5, 3.5            # narrow secondary street (sedan of beat 8 comes out of it onto the chase street)
ALLEY_X0, ALLEY_X1 = -131.75, -128.25
ALLEY_Y0, ALLEY_Y1 = -71.0, -17.0     # alley runs south from the chase street to the next street (y=-81)

PILLAR_Y0, PILLAR_PITCH = 104.0, 36.5
BEAMS_X = (-2.7, -6.8)
BEAM_TOP, BEAM_H, BEAM_W = 9.3, 1.5, 0.9

MUSTANG_START = (3.35, 111.0)

SUN_AZ = math.radians(27.4)           # sun direction: this far left of +Y
SUN_EL = math.radians(7.0)

HILL_Y0 = 620.0


def hill(x, y):
    """ground height: the avenue climbs a hill far ahead, falls away towards the bay on the left"""
    if y <= HILL_Y0:
        return 0.0
    t = min(1.0, max(0.0, (x + 700.0) / 450.0))
    t = t * t * (3 - 2 * t)
    return min(75.0, (y - HILL_Y0) * 0.075) * t


def shore_x(y):
    return -612.0 - max(0.0, y - 650.0) * 0.455


def pillars(y0=-320.0, y1=1500.0):
    k0 = math.ceil((y0 - PILLAR_Y0) / PILLAR_PITCH)
    out = []
    k = k0
    while PILLAR_Y0 + k * PILLAR_PITCH <= y1:
        p = PILLAR_Y0 + k * PILLAR_PITCH
        if not (S8_Y - S8_HW - 1 < p < S8_Y + S8_HW + 1):     # no pillar inside the chase-street junction
            out.append(p)
        k += 1
    return out
