"""Camera model fitted to the drone reference (lok-dron-avenyu). World: metres, Z up,
avenue runs along +Y, X=0 is the centre of the median. Image coords are in the
original 2048x1152 reference pixels."""
import math
import numpy as np

W, H = 2048, 1152
F_MM = 24.0
FPX = F_MM / 36.0 * W

# fitted values (see fit() below)
CAM = dict(x=23.3, y=0.0, z=72.0, yaw=math.radians(9.5), pitch=math.radians(22.9))


def basis(cam=CAM):
    yaw, p = cam['yaw'], cam['pitch']
    # forward: +Y rotated towards -X by yaw, pitched down by p
    f = np.array([-math.sin(yaw) * math.cos(p), math.cos(yaw) * math.cos(p), -math.sin(p)])
    r = np.array([math.cos(yaw), math.sin(yaw), 0.0])
    u = np.cross(r, f)
    return r, u, f


def project(P, cam=CAM):
    r, u, f = basis(cam)
    d = np.asarray(P, float) - np.array([cam['x'], cam['y'], cam['z']])
    zc = d @ f
    return (W / 2 + FPX * (d @ r) / zc, H / 2 - FPX * (d @ u) / zc)


def unproject(px, py, z=0.0, cam=CAM):
    r, u, f = basis(cam)
    ray = f + r * (px - W / 2) / FPX + u * (H / 2 - py) / FPX
    t = (z - cam['z']) / ray[2]
    o = np.array([cam['x'], cam['y'], cam['z']])
    return o + ray * t


def height_at(px, py, x=None, y=None, cam=CAM):
    """height of an image point known to lie above ground point with given world x or y"""
    r, u, f = basis(cam)
    ray = f + r * (px - W / 2) / FPX + u * (H / 2 - py) / FPX
    o = np.array([cam['x'], cam['y'], cam['z']])
    t = (x - o[0]) / ray[0] if x is not None else (y - o[1]) / ray[1]
    return o + ray * t


if __name__ == '__main__':
    import sys
    S = 1.024  # displayed(2000) -> original
    print('island centre (905,950)->', unproject(905, 950).round(1))
    for nm, pts in {'lane1': [(937, 980), (965, 902), (990, 837)], 'lane2': [(995, 945), (1016, 877), (1037, 797)],
                    'lane3': [(1027, 960), (1042, 900), (1070, 800)], 'curbR': [(1097, 1060), (1125, 885), (1150, 810)]}.items():
        print(nm, [tuple(unproject(*p).round(1)[:2]) for p in pts])
    for nm, pts in {'beamR': [(752, 1110), (910, 750), (1080, 350)], 'beamL': [(680, 1110), (867, 750), (1057, 350)]}.items():
        print(nm, [tuple(unproject(*p, z=7.5).round(1)[:2]) for p in pts])
    print('crosswalk near', unproject(880, 1062).round(1), unproject(1090, 1090).round(1))
    print('crossing y665', unproject(1100, 665).round(1), 'y460', unproject(1000, 460).round(1))
