"""Trajectories of all moving vehicles and of the drone camera (pure numpy, no bpy).
Fine time grid: 240 Hz; frame f (24 fps) = sample f*10."""
import math
import numpy as np
import layout as L
import calib

FPS = 24
SUB = 10
DT = 1.0 / (FPS * SUB)
T = np.arange(0, 30.0 + 1e-9, DT)
NF = 720


# ----------------------------------------------------------------------------
# numeric helpers
# ----------------------------------------------------------------------------
def gauss(a, sigma_s):
    a = np.asarray(a, float)
    sig = sigma_s / DT
    if sig <= 0:
        return a
    r = int(math.ceil(sig * 3))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sig) ** 2)
    k /= k.sum()
    one = a.ndim == 1
    if one:
        a = a[:, None]
    # odd reflection keeps the end points (and linear trends) exactly
    pad = np.vstack([2 * a[:1] - a[r:0:-1], a, 2 * a[-1:] - a[-2:-r - 2:-1]])
    out = np.stack([np.convolve(pad[:, i], k, mode='valid') for i in range(a.shape[1])], 1)
    return out[:, 0] if one else out


def pchip(xk, yk, x):
    xk = np.asarray(xk, float)
    yk = np.asarray(yk, float)
    h = np.diff(xk)
    d = np.diff(yk) / h
    m = np.zeros_like(yk)
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(yk) - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    x = np.asarray(x, float)
    idx = np.clip(np.searchsorted(xk, x) - 1, 0, len(xk) - 2)
    t = np.clip((x - xk[idx]) / h[idx], 0, 1)
    t2, t3 = t * t, t * t * t
    return ((2 * t3 - 3 * t2 + 1) * yk[idx] + (t3 - 2 * t2 + t) * h[idx] * m[idx]
            + (-2 * t3 + 3 * t2) * yk[idx + 1] + (t3 - t2) * h[idx] * m[idx + 1])


def sstep(x, a, b):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * t * (t * (6 * t - 15) + 10)


def keyf(pairs, x=None):
    """pchip through (t, value) pairs on the fine grid"""
    x = T if x is None else x
    return pchip([p[0] for p in pairs], [p[1] for p in pairs], x)


# ----------------------------------------------------------------------------
# paths
# ----------------------------------------------------------------------------
def line(p, q, step=0.1):
    p, q = np.asarray(p, float), np.asarray(q, float)
    n = max(2, int(np.linalg.norm(q - p) / step) + 1)
    return p + (q - p) * np.linspace(0, 1, n)[:, None]


def arc(c, r, a0, a1, step=0.1):
    """angles in degrees, counter-clockwise positive"""
    n = max(3, int(abs(math.radians(a1 - a0)) * r / step) + 1)
    a = np.radians(np.linspace(a0, a1, n))
    return np.stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a)], 1)


def catmull(pts, n=30):
    pts = np.asarray(pts, float)
    P = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        t0 = 0.0
        t1 = t0 + np.linalg.norm(p1 - p0) ** 0.5
        t2 = t1 + np.linalg.norm(p2 - p1) ** 0.5
        t3 = t2 + np.linalg.norm(p3 - p2) ** 0.5
        t = np.linspace(t1, t2, n, endpoint=False)[:, None]
        A1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
        A2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
        A3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
        B1 = (t2 - t) / (t2 - t0) * A1 + (t - t0) / (t2 - t0) * A2
        B2 = (t3 - t) / (t3 - t1) * A2 + (t - t1) / (t3 - t1) * A3
        out.append((t2 - t) / (t2 - t1) * B1 + (t - t1) / (t2 - t1) * B2)
    out.append(pts[-1:])
    return np.vstack(out)


class Track:
    def __init__(self, *pieces):
        pts = np.vstack(pieces)
        keep = np.r_[True, np.linalg.norm(np.diff(pts, axis=0), axis=1) > 1e-6]
        pts = pts[keep]
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        # resample uniformly (5 cm) for well behaved derivatives
        su = np.arange(0, s[-1], 0.05)
        self.s = su
        self.x = np.interp(su, s, pts[:, 0])
        self.y = np.interp(su, s, pts[:, 1])
        dx, dy = np.gradient(self.x, su), np.gradient(self.y, su)
        psi = np.unwrap(np.arctan2(dy, dx))
        sig = 6
        k = np.exp(-0.5 * (np.arange(-18, 19) / sig) ** 2)
        k /= k.sum()
        self.psi = np.convolve(np.r_[np.full(18, psi[0]), psi, np.full(18, psi[-1])], k, mode='valid')
        self.kappa = np.gradient(self.psi, su)
        self.length = su[-1]

    def at(self, s):
        s = np.clip(s, 0, self.length)
        return (np.interp(s, self.s, self.x), np.interp(s, self.s, self.y),
                np.interp(s, self.s, self.psi), np.interp(s, self.s, self.kappa))

    def s_of_point(self, x, y):
        return self.s[np.argmin((self.x - x) ** 2 + (self.y - y) ** 2)]


def _spring(target, freq, zeta):
    """second-order spring-damper response (the body on its suspension): lags, overshoots and settles"""
    w = 2 * math.pi * freq
    out = np.empty_like(target)
    x, v = float(target[0]), 0.0
    for k in range(len(target)):
        v += (w * w * (target[k] - x) - 2 * zeta * w * v) * DT
        x += v * DT
        out[k] = x
    return out


def _noise(rng, cutoff_s):
    """band-limited noise with unit standard deviation"""
    n = gauss(rng.standard_normal(len(T)), cutoff_s)
    return n / (n.std() + 1e-9)


def drive(track, vkeys, wb=2.8, drift=None, s0=0.0, soft=0.8, freq=1.3, seed=0, calm=(), bumps=()):
    """vkeys: [(t, speed)] piecewise linear, smoothed. Returns state dict on the fine grid.
    Lessons from how real chases are shot (real cars at real speed): the car is never on rails. It hunts in its
    lane with small steering corrections, the body rolls, dives and squats on soft springs with a lag and an
    overshoot, and it rides the bumps of the road. `calm` = time windows where the line must stay exact."""
    rng = np.random.default_rng(4000 + seed)
    v = np.interp(T, [k[0] for k in vkeys], [k[1] for k in vkeys])
    v = gauss(v, 0.07)
    s = s0 + np.cumsum(v) * DT - v[0] * DT
    x, y, psi, kap = track.at(s)
    a = gauss(np.gradient(v, DT), 0.05)
    alat = gauss(v * v * kap, 0.05)
    beta = np.zeros_like(T) if drift is None else drift
    m = np.ones_like(T)
    for c0, c1 in calm:
        m *= 1 - sstep(T, c0 - 0.5, c0) * (1 - sstep(T, c1, c1 + 0.5))
    fast = np.clip((v - 5.0) / 10.0, 0, 1)
    # lane hunting: slow steering corrections of a driver at the limit
    ph = rng.uniform(0, 6.28, 3)
    n = (0.6 * np.sin(2 * math.pi * 0.31 * T + ph[0]) + 0.3 * np.sin(2 * math.pi * 0.73 * T + ph[1])
         + 0.15 * np.sin(2 * math.pi * 1.3 * T + ph[2])) * 0.26 * fast * m
    x = x - np.sin(psi) * n
    y = y + np.cos(psi) * n
    wyaw = np.arctan2(np.gradient(n, DT), np.maximum(v, 3.0))
    # weight transfer through the springs
    road = np.clip(v / 12.0, 0, 1) * m
    roll = _spring(np.clip(0.011 * soft * alat, -0.11, 0.11) + 0.006 * soft * road * _noise(rng, 0.12), freq, 0.30)
    pitch = _spring(np.clip(-0.0085 * soft * a, -0.075, 0.075) + 0.004 * soft * road * _noise(rng, 0.10), freq * 1.1, 0.32)
    kick = np.zeros_like(T)
    for tb, amp in bumps:
        kick += amp * np.exp(-0.5 * ((T - tb) / 0.05) ** 2)
    heave = _spring(0.012 * soft * road * _noise(rng, 0.09) + kick, freq * 1.25, 0.28)
    pitch = pitch + 0.25 * np.gradient(heave, DT) * 0.05
    return dict(track=track, s=s, x=x, y=y, psi=psi, yaw=psi + beta + wyaw, v=v, a=a, alat=alat, kappa=kap, beta=beta,
                steer=np.clip(np.arctan(wb * kap) - 0.9 * beta - 2.0 * wyaw, -0.6, 0.6), roll=roll, pitch=pitch, heave=heave)


def t_at(state, s_val):
    i = np.searchsorted(state['s'], s_val)
    return T[min(i, len(T) - 1)]


# ----------------------------------------------------------------------------
# vehicles
# ----------------------------------------------------------------------------
SEC2_X = L.SEC2_X       # narrow street the sedan comes out of (north side of the chase street)
CH_W = -6.5             # westbound line on the chase street (Mustang, SUV 1)
CH_E = -9.55            # eastbound lane (SUV 2)
ALLEY_XC = -130.2
SEDAN_DT = -0.020         # tuned so that the sedan passes ~0.3 m behind the Mustang's bumper
DARK_DX = 0.10          # tuned so that SUV 1 clears the dark SUV by ~0.5 m
DARK_DT = -0.50           # time shift of the dark SUV (tuned together with DARK_DX)


def build_vehicles():
    V = {}
    mx, my = L.MUSTANG_START
    # ---------------- Mustang
    R_U = 5.1
    R_T = 11.0
    R_A = 8.5
    tr = Track(line((mx, my - 2.6), (mx, my)),
               arc((mx - R_U, my), R_U, 0, 180),
               line((mx - 2 * R_U, my), (L.ONC[1], 4.5)),
               arc((L.ONC[1] - R_T, 4.5), R_T, 0, -90),
               line((L.ONC[1] - R_T, CH_W), (ALLEY_XC + R_A, CH_W)),
               arc((ALLEY_XC + R_A, CH_W - R_A), R_A, 90, 180),
               line((ALLEY_XC, CH_W - R_A), (ALLEY_XC, -66.0)))
    # speed: launch with wheelspin, gear changes (short flat spots), hard braking into the corners
    vk = [(0, 0), (0.8, 0), (1.6, 1.3), (2.8, 1.3), (3.6, 0), (11.2, 0), (11.5, 2.6), (12.2, 7.2), (13.5, 9.5), (14.25, 15.2),
          (14.42, 15.3), (15.25, 20.4), (15.42, 20.5), (16.0, 23.2), (18.55, 22.3), (19.3, 14.5), (20.28, 14.5), (21.0, 20.2), (21.16, 20.3),
          (21.75, 23.9), (24.72, 23.4), (25.2, 11.5), (25.95, 11.5), (26.6, 13.6), (28.05, 13.6), (29.45, 0), (30.1, 0)]
    # drift (extra yaw, +left): the tail steps out, the driver catches it and it swings back once or twice (fishtail)
    beta = keyf([(0, 0), (11.2, 0), (11.75, 0.17), (12.4, 0.45), (13.0, 0.38), (13.5, 0.06), (13.9, -0.16), (14.3, 0.08), (14.7, -0.03), (15.1, 0),
                 (19.1, 0), (19.45, -0.09), (19.95, -0.13), (20.4, 0.07), (20.8, -0.03), (21.2, 0), (25.05, 0), (25.4, 0.15), (25.8, 0.21),
                 (26.15, -0.08), (26.5, 0.035), (26.9, 0), (30, 0)])
    V['mustang'] = drive(tr, vk, wb=2.74, drift=beta, soft=1.0, freq=1.4, seed=1, calm=[(10.9, 13.9), (21.3, 22.4), (24.9, 30.1)],
                         bumps=[(16.25, 0.035), (19.0, 0.03), (20.45, 0.025), (25.95, 0.045)])
    # ---------------- SUV 1
    stop = (-2.3, 126.8)
    appr = catmull([(L.ONC[1], 252.0), (L.ONC[1], 200.0), (L.ONC[1], 160.0), (-6.7, 150.0), (-5.9, 141.0), (-4.5, 133.0), (-3.3, 129.0), stop], 40)
    pull = catmull([stop, (-1.35, 123.8), (-1.15, 120.0), (-2.3, 115.0), (-4.7, 109.5), (-6.5, 104.0), (L.ONC[1], 98.0), (L.ONC[1], 80.0)], 40)
    R1 = 13.0
    tr1 = Track(appr, pull[1:], line((L.ONC[1], 80.0), (L.ONC[1], CH_W + R1)),
                arc((L.ONC[1] - R1, CH_W + R1), R1, 0, -90),
                catmull([(L.ONC[1] - R1, CH_W), (-30.0, CH_W), (-37.0, CH_W - 0.3), (-43.0, -7.9), (SEC2_X, -8.25), (-53.0, -7.9), (-59.0, CH_W - 0.2),
                         (-66.0, CH_W), (-100.0, CH_W), (-220.0, CH_W), (-420.0, CH_W)], 40)[1:])
    s_stop = tr1.s_of_point(*stop)
    vk1 = [(0, 22.2), (3.4, 22.2), (6.6, 0), (11.5, 0), (14.8, 14.0), (16.2, 21.0), (18.2, 21.0), (19.9, 11.5), (21.1, 11.5), (22.9, 23.5), (30.1, 23.5)]
    kw1 = dict(soft=0.6, freq=1.2, seed=2, calm=[(0, 12.5), (14.2, 15.5), (16.0, 19.2), (22.9, 24.1)], bumps=[(21.1, 0.03)])
    st = drive(tr1, vk1, wb=3.0, **kw1)
    # shift so that it is exactly at the stop pose while parked
    i_park = int(9.0 / DT)
    V['suv1'] = drive(tr1, vk1, wb=3.0, s0=s_stop - st['s'][i_park], **kw1)
    # ---------------- dark civilian SUV (beat 5): gets cut off by SUV 1
    trd = Track(line((L.ONC[1], 290.0), (L.ONC[1], 118.0)),
                catmull([(L.ONC[1], 118.0), (-7.4 + DARK_DX * 0.4, 112.0), (-8.9 + DARK_DX, 106.0), (-9.6 + DARK_DX, 100.0), (-9.8 + DARK_DX, 92.0), (-10.2, 80.0), (-12.6, 70.0), (-13.6, 62.0), (-13.7, 40.0)], 40)[1:])
    vkd = [(0, 8), (7, 8), (9, 15), (14.25 + DARK_DT, 15), (15.0 + DARK_DT, 7.0), (16.6, 7.0), (18.0, 9), (19.5, 6), (21.2, 0), (30.1, 0)]
    std = drive(trd, vkd, wb=2.85)
    s_ref = trd.s_of_point(L.ONC[1], 118.0)
    V['dark'] = drive(trd, vkd, wb=2.85, s0=s_ref - std['s'][int((14.2 + DARK_DT) / DT)])
    # ---------------- light sedan (beat 8)
    trs = Track(line((SEC2_X, 45.0), (SEC2_X, -6.0)))
    vks = [(0, 0), (18.0 + SEDAN_DT, 0), (18.6 + SEDAN_DT, 9), (21.42 + SEDAN_DT, 9), (22.08 + SEDAN_DT, 0), (30.1, 0)]
    sts = drive(trs, vks, wb=2.78)
    s_end = trs.s_of_point(SEC2_X, -3.55)
    V['sedan'] = drive(trs, vks, wb=2.78, s0=s_end - sts['s'][-1])
    # ---------------- SUV 2 (comes head-on along the chase street)
    tr2 = Track(line((-345.0, CH_E), (30.0, CH_E)))
    vk2 = [(0, 0), (18.5, 0), (19.0, 26.5), (27.4, 26.5), (29.6, 7), (30.1, 7)]
    st2 = drive(tr2, vk2, wb=3.0)
    V['suv2'] = drive(tr2, vk2, wb=3.0, s0=tr2.s_of_point(ALLEY_XC, CH_E) - st2['s'][int(26.3 / DT)])
    # ---------------- SUV 3 (down the avenue, seen from above the alley at the end)
    tr3 = Track(line((L.ONC[1], 615.0), (L.ONC[1], -320.0)))
    V['suv3'] = drive(tr3, [(0, 25), (30.1, 25)], wb=3.0)
    # ---------------- SUV 4 (street at the far end of the alley)
    tr4 = Track(line((-360.0, -83.0), (60.0, -83.0)))
    vk4 = [(0, 0), (19.5, 0), (20.0, 22), (30.1, 22)]
    st4 = drive(tr4, vk4, wb=3.0)
    V['suv4'] = drive(tr4, vk4, wb=3.0, s0=tr4.s_of_point(ALLEY_XC, -83.0) - st4['s'][int(28.5 / DT)])
    # ---------------- ordinary cars on the opposite lanes; they pull over for the police
    V['o2'] = drive(Track(catmull([(L.ONC[1], 215), (-7.2, 208), (-9.6, 200), (L.ONC[2], 193), (L.ONC[2], 150)], 30)), [(0, 10), (2.0, 8), (5.0, 0), (30.1, 0)])
    V['o3'] = drive(Track(catmull([(L.ONC[0], 195), (-4.0, 187), (-8.0, 178), (-12.5, 171), (L.ONC[3], 165), (L.ONC[3], 130)], 30)), [(0, 10), (2.0, 8), (4.5, 0), (30.1, 0)])
    V['o4'] = drive(Track(line((L.ONC[1], 120), (L.ONC[1], -320))), [(0, 11), (30.1, 11)])
    V['o5'] = drive(Track(line((L.ONC[3], 70), (L.ONC[3], -320))), [(0, 10), (30.1, 10)])
    V['o6'] = drive(Track(line((L.ONC[2], 40), (L.ONC[2], -320))), [(0, 10.5), (30.1, 10.5)])
    return V


DIMS = {  # half length front/rear from origin, half width, height
    'mustang': (2.23, 2.38, 0.865, 1.31), 'suv1': (2.45, 2.60, 1.0, 2.2), 'suv2': (2.45, 2.60, 1.0, 2.0), 'suv3': (2.45, 2.60, 1.0, 2.0),
    'suv4': (2.45, 2.60, 1.0, 2.0), 'dark': (2.33, 2.52, 0.965, 1.75), 'sedan': (2.31, 2.44, 0.915, 1.45),
    'o2': (2.4, 2.4, 0.95, 1.6), 'o3': (2.4, 2.4, 0.95, 1.6), 'o4': (2.4, 2.4, 0.95, 1.6), 'o5': (2.4, 2.4, 0.95, 1.6), 'o6': (2.4, 2.4, 0.95, 1.6)}


def corners(st, i, dims):
    f, r, w, _ = dims
    c, s = math.cos(st['yaw'][i]), math.sin(st['yaw'][i])
    pts = [(f, w), (f, -w), (-r, -w), (-r, w)]
    return np.array([(st['x'][i] + c * a - s * b, st['y'][i] + s * a + c * b) for a, b in pts])


def rect_gap(A, B):
    """min distance between two convex quads (0 if overlapping)"""
    def seg_d(p, a, b):
        ab = b - a
        t = np.clip(np.dot(p - a, ab) / np.dot(ab, ab), 0, 1)
        return np.linalg.norm(p - (a + t * ab))

    def inside(p, Q):
        sgn = None
        for k in range(4):
            a, b = Q[k], Q[(k + 1) % 4]
            cr = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
            if sgn is None:
                sgn = cr > 0
            elif (cr > 0) != sgn:
                return False
        return True
    if any(inside(p, B) for p in A) or any(inside(p, A) for p in B):
        return 0.0
    d = 1e9
    for P, Q in ((A, B), (B, A)):
        for p in P:
            for k in range(4):
                d = min(d, seg_d(p, Q[k], Q[(k + 1) % 4]))
    return d


def vehicle_gaps(V, pairs, t0=0.0, t1=30.0):
    out = {}
    for a, b in pairs:
        best = (1e9, 0)
        for i in range(int(t0 / DT), int(t1 / DT), 2):
            if (V[a]['x'][i] - V[b]['x'][i]) ** 2 + (V[a]['y'][i] - V[b]['y'][i]) ** 2 > 100:
                continue
            g = rect_gap(corners(V[a], i, DIMS[a]), corners(V[b], i, DIMS[b]))
            if g < best[0]:
                best = (g, T[i])
        out[(a, b)] = best
    return out


# ----------------------------------------------------------------------------
# two-wheel moment (Mustang, right-hand turn: inner = right wheels lift)
# ----------------------------------------------------------------------------
def two_wheel(t0=19.14):
    """returns dict of arrays: tilt (rad, whole car about the left tyres' contact line, + = right side up),
    body_roll (extra body roll on the suspension, + = leaning left/outwards), heave (m), droop (m, right wheels
    hanging down relative to the body), pitch (rad, + = nose down)"""
    t = T - t0
    # load builds on the outer springs first, then the inner wheels leave the ground
    tilt = np.radians(keyf([(-5, 0), (0.0, 0), (0.10, 0.4), (0.24, 4.0), (0.38, 8.6), (0.50, 10.6), (0.60, 10.9), (0.70, 10.2),
                            (0.80, 8.0), (0.90, 4.4), (0.98, 1.4), (1.04, 0.0), (6, 0)], t))
    pre = np.radians(keyf([(-5, 0), (-0.42, 0), (-0.18, 2.2), (0.0, 4.3), (0.15, 5.0), (0.55, 4.6), (0.95, 3.6), (1.04, 2.6), (6, 0)], t))
    # landing: springs compress, body rocks over to the other side and settles (damped ~2.1 Hz)
    tl = np.clip(t - 1.04, 0, None)
    osc = np.where(t > 1.04, np.exp(-tl * 3.4) * np.sin(2 * math.pi * 2.1 * tl), 0.0)
    land = np.where(t > 1.04, np.exp(-tl * 3.4) * np.cos(2 * math.pi * 2.1 * tl), 0.0)
    body_roll = pre * np.where(t > 1.04, 0.0, 1.0) + np.radians(2.6) * land - np.radians(1.6) * osc
    body_roll = gauss(body_roll, 0.02)
    heave = -0.045 * osc * np.where(t > 1.04, 1, 0) - 0.02 * sstep(t, -0.2, 0.1) * (1 - sstep(t, 0.9, 1.1))
    droop = 0.075 * sstep(t, 0.12, 0.36) * (1 - sstep(t, 0.86, 1.03))
    pitch = np.radians(keyf([(-5, 0), (0.0, 0), (0.3, -0.9), (0.7, -0.6), (1.04, 0.2), (1.2, 1.1), (1.5, -0.3), (1.9, 0), (6, 0)], t))
    return dict(tilt=tilt, body_roll=body_roll, heave=gauss(heave, 0.015), droop=droop, pitch=pitch, t0=t0)


# ----------------------------------------------------------------------------
# camera
# ----------------------------------------------------------------------------
def build_camera(V):
    """One continuous drone take built from the storyboard (agents/02-storyboard.md).
    No hover rigs: every segment is a moving path, so the drone never stops; the only slow part is the creeping
    push-in on the three faces. Positions are keyed in time and interpolated with monotone cubics."""
    mu, s1 = V['mustang'], V['suv1']
    N = len(T)
    c = calib.CAM
    P0 = np.array([c['x'], c['y'], c['z']])
    d0 = np.array([-math.sin(c['yaw']) * math.cos(c['pitch']), math.cos(c['yaw']) * math.cos(c['pitch']), -math.sin(c['pitch'])])
    mpos = np.stack([mu['x'], mu['y'], np.full(N, 0.75)], 1)
    mx, my = L.MUSTANG_START
    I = lambda t: int(round(t / DT))

    def look(pos, tgt):
        d = tgt - pos
        return d / np.linalg.norm(d, axis=1)[:, None]

    def world(keys):
        return np.stack([keyf([(k[0], k[1][j]) for k in keys]) for j in range(3)], 1)

    def carframe(st, keys, smooth=0.28):
        """keys: (t, (forward, left, z)) offsets in the car's own frame (yaw smoothed like a drone that lags)"""
        f = keyf([(k[0], k[1][0]) for k in keys])
        l = keyf([(k[0], k[1][1]) for k in keys])
        z = keyf([(k[0], k[1][2]) for k in keys])
        yw = gauss(st['yaw'], smooth)
        return np.stack([st['x'] + np.cos(yw) * f - np.sin(yw) * l, st['y'] + np.sin(yw) * f + np.cos(yw) * l, z], 1)

    # ---- A (0 - 14 s): starts LOW, 3-4 m above the road, skimming the roofs of the jam toward the Mustang (no dive
    # from height: a wide aerial view of hundreds of tiny cars is what the video model cannot hold steady), slides to
    # the driver's side, wraps round the nose to the windshield (the one slow moment), then gets pushed back and up by
    # the lunging car, hooking left outside its U-turn
    A = world([(0.0, (6.3, my - 102.0, 3.9)), (2.0, (5.7, my - 66.0, 3.6)), (4.0, (4.3, my - 33.0, 3.4)), (5.0, (3.1, my - 19.0, 3.25)),
               (6.1, (1.95, my - 7.2, 3.0)), (7.0, (0.2, my - 1.4, 2.2)), (8.0, (0.4, my + 4.4, 1.6)),
               (9.0, (mx - 0.45, my + 4.4, 1.42)), (10.0, (mx + 0.05, my + 3.5, 1.34)), (10.8, (mx + 0.5, my + 3.35, 1.3)),
               (11.2, (mx + 0.85, my + 3.9, 1.4)), (11.7, (mx + 1.35, my + 5.5, 1.9)), (12.4, (mx + 1.2, my + 9.4, 3.5)), (13.2, (mx - 0.9, my + 9.9, 4.1)),
               (14.0, (mx - 3.6, my + 7.6, 4.5)), (15.0, (mx - 7.5, my + 1.0, 4.6))])
    w1 = sstep(T, 1.6, 5.2)[:, None]
    tgtA = np.array([mx - 1.2, my + 45.0, 2.2]) * (1 - w1) + np.array([mx - 0.2, my + 2.5, 0.8]) * w1
    w3 = sstep(T, 7.4, 9.0)[:, None]
    tgtA = tgtA * (1 - w3) + np.array([mx, my - 0.6, 1.03]) * w3                 # the three faces behind the windshield
    w4 = sstep(T, 11.0, 11.9)[:, None]
    tgtA = tgtA * (1 - w4) + mpos * [1, 1, 0.9] * w4
    # ---- B (14 - 18.5 s): falls into the police SUV's wake, sinks, passes under it rear to front, comes out ahead
    d = keyf([(0, -9.6), (14.9, -9.6), (15.7, -7.3), (16.4, -4.6), (17.6, 1.4), (18.0, 4.2), (18.6, 7.0), (30, 7.0)])
    zB = keyf([(0, 4.5), (14.9, 4.5), (15.7, 2.3), (16.25, 0.52), (16.5, 0.245), (17.6, 0.24), (18.0, 0.4), (18.6, 0.58), (30, 0.6)])
    latB = keyf([(0, 1.5), (14.9, 1.5), (16.0, 0.4), (16.4, 0.15), (17.8, 0.15), (18.6, -0.9), (30, -0.9)])
    fx, fy, fpsi, _ = s1['track'].at(s1['s'] + d)
    B = np.stack([fx - np.sin(fpsi) * latB, fy + np.cos(fpsi) * latB, zB], 1)
    ax_, ay_, _, _ = s1['track'].at(s1['s'] + d + 30.0)
    wB = sstep(T, 16.0, 16.6)[:, None]
    s1pos = np.stack([s1['x'], s1['y'], np.full(N, 1.0)], 1)
    tgtB = (0.6 * s1pos + 0.4 * mpos) * (1 - wB) + np.stack([ax_, ay_, np.full(N, 0.55)], 1) * wB
    # ---- C (18.5 - 21 s): low on the INSIDE rear quarter of the Mustang through the right-hander, so the lifted
    # right-hand wheels and the gap under them are large in frame; then up and behind
    Cc = carframe(mu, [(18.4, (-9.6, -0.9, 0.58)), (19.0, (-9.4, -1.5, 0.6)), (19.35, (-6.0, -2.2, 0.5)), (20.3, (-5.4, -2.2, 0.5)),
                       (20.6, (-7.0, -1.2, 1.6)), (21.0, (-10.4, 0.5, 3.5)), (21.4, (-10.0, 1.0, 4.3))])
    yw = gauss(mu['yaw'], 0.28)
    sill = np.stack([mu['x'] + np.sin(yw) * 0.55, mu['y'] - np.cos(yw) * 0.55, np.full(N, 0.35)], 1)
    # ---- D (21 - 24 s): chase from behind and above along the Mustang's own line; once the sedan is behind us the
    # drone swoops down and closes in on the rear-left quarter of the car, close enough to read it as a hero shot
    dD = keyf([(0, -10.0), (21.0, -10.0), (21.9, -11.5), (22.5, -10.8), (23.3, -5.6), (24.0, -5.6), (30, -5.6)])
    latD = keyf([(0, 1.0), (22.4, 1.0), (23.3, 1.5), (30, 1.5)])
    zD = keyf([(0, 4.5), (22.4, 4.5), (23.3, 2.1), (24.0, 2.2), (30, 2.2)])
    gx, gy, gpsi, _ = mu['track'].at(mu['s'] + dD)
    D = np.stack([gx - np.sin(gpsi) * latD, gy + np.cos(gpsi) * latD, zD], 1)
    aD = keyf([(0, 7.0), (22.4, 7.0), (23.3, 2.5), (30, 2.5)])
    hx, hy, _, _ = mu['track'].at(mu['s'] + aD)
    tgtD = np.stack([hx, hy, np.full(N, 0.85)], 1)
    # ---- E (24 - 30 s): the Mustang brakes and dives left into the alley; the camera overshoots like the police,
    # swings wide over the far kerb opposite the alley mouth, then climbs above the roofs
    p24 = D[I(24.0)]
    ax0 = ALLEY_XC + 0.2
    E = world([(23.6, tuple(D[I(23.6)])), (24.0, tuple(p24)), (25.0, (mu['x'][I(24.0)] - 10.5, p24[1] + 0.3, 5.0)), (26.0, (ax0 + 5.7, -4.2, 6.2)),
               (27.0, (ax0, -2.2, 7.0)), (28.0, (ax0, -5.0, 14.0)), (29.0, (ax0 + 0.1, -9.6, 27.0)), (30.0, (ax0 + 0.2, -14.0, 35.0))])
    wE = sstep(T, 27.6, 29.6)[:, None]
    far = np.array([ax0 + 60.0 * math.sin(math.radians(10)), -14.0 - 60.0 * math.cos(math.radians(10)), 0.0])
    tgtE = mpos * (1 - wE) + far * wE

    rigs = [(A, look(A, tgtA)), (B, look(B, tgtB)), (Cc, look(Cc, sill)), (D, look(D, tgtD)), (E, look(E, tgtE))]
    edges = [(13.7, 15.0), (18.0, 19.0), (20.6, 21.4), (23.7, 24.3)]
    W = np.zeros((len(rigs), N))
    prev = np.ones(N)
    for i, (a, b) in enumerate(edges):
        w = sstep(T, a, b)
        W[i] = prev * (1 - w)
        prev = prev * w
    W[len(edges)] = prev
    pos = sum(W[i][:, None] * rigs[i][0] for i in range(len(rigs)))
    dirv = sum(W[i][:, None] * rigs[i][1] for i in range(len(rigs)))
    pos = gauss(pos, 0.07)
    dirv = gauss(dirv, 0.06)
    dirv /= np.linalg.norm(dirv, axis=1)[:, None]

    # a real drone is never perfectly still: slight breathing of position and aim, growing with speed.
    # Off on frame 0, during the faces (7-11 s) and under the SUV.
    rngc = np.random.default_rng(77)
    spd = np.linalg.norm(np.gradient(pos, DT, axis=0), axis=1)
    life = sstep(T, 0.5, 2.0) * (1 - sstep(T, 6.6, 7.2) * (1 - sstep(T, 11.0, 11.8))) * (1 - sstep(T, 15.8, 16.3) * (1 - sstep(T, 18.0, 18.6)))
    amp = (0.02 + 0.045 * np.clip(spd / 20.0, 0, 1)) * life
    pos = pos + np.stack([_noise(rngc, 0.35), _noise(rngc, 0.35), 0.6 * _noise(rngc, 0.35)], 1) * amp[:, None]
    aim = (0.002 + 0.004 * np.clip(spd / 20.0, 0, 1)) * life
    dirv = dirv + np.stack([_noise(rngc, 0.3), _noise(rngc, 0.3), _noise(rngc, 0.3)], 1) * aim[:, None]
    dirv /= np.linalg.norm(dirv, axis=1)[:, None]

    # bank from lateral acceleration, like a drone leaning into its turns; horizon level while the car is on two wheels
    vel = np.gradient(pos, DT, axis=0)
    acc = gauss(np.gradient(vel, DT, axis=0), 0.32)
    right = np.stack([dirv[:, 1], -dirv[:, 0], np.zeros(N)], 1)
    right /= np.linalg.norm(right, axis=1)[:, None]
    a_r = np.sum(acc * right, axis=1)
    bank = np.clip(0.42 * np.arctan(a_r / 9.81), -math.radians(15), math.radians(15))
    mask = sstep(T, 0.3, 1.5) * (1 - sstep(T, 8.6, 9.0) * (1 - sstep(T, 11.0, 11.6))) * (1 - sstep(T, 15.8, 16.3) * (1 - sstep(T, 18.0, 18.6))) \
        * (1 - 0.8 * sstep(T, 18.9, 19.2) * (1 - sstep(T, 20.5, 21.0))) * (1 - sstep(T, 26.3, 27.0))
    bank = gauss(bank * mask, 0.2)
    focal = keyf([(0, 22), (3.5, 24), (7.0, 28), (9.0, 50), (9.8, 56), (10.9, 56), (12.6, 28), (14.9, 28), (16.3, 18), (18.0, 18), (19.5, 24),
                  (21.0, 24), (24.0, 28), (27.0, 24), (30, 24)])
    up0 = np.cross(right, dirv)
    up = up0 * np.cos(bank)[:, None] + right * np.sin(bank)[:, None]
    return dict(pos=pos, dir=dirv, up=up, right=right, bank=bank, focal=focal, W=W)


def cam_euler(cam):
    """yaw (deg, 0 = +Y, + to the left), pitch (deg, - = down), roll (deg, + = right side down)"""
    d = cam['dir']
    yaw = np.degrees(np.unwrap(np.arctan2(-d[:, 0], d[:, 1])))
    pitch = np.degrees(np.arcsin(np.clip(d[:, 2], -1, 1)))
    return yaw, pitch, np.degrees(cam['bank'])


# ----------------------------------------------------------------------------
# validation
# ----------------------------------------------------------------------------
def validate_camera(cam, V, obst, margin=0.30):
    """returns list of problems; obst = [(x0,x1,y0,y1,z0,z1,name)]"""
    P = cam['pos']
    probs = []
    O = np.array([o[:6] for o in obst], float)
    names = [o[6] for o in obst]
    worst = {}
    for i in range(0, len(T), 2):
        p = P[i]
        if p[2] < 0.12:
            probs.append((T[i], 'ground', p[2]))
        dx = np.maximum(np.maximum(O[:, 0] - p[0], p[0] - O[:, 1]), 0)
        dy = np.maximum(np.maximum(O[:, 2] - p[1], p[1] - O[:, 3]), 0)
        dz = np.maximum(np.maximum(O[:, 4] - p[2], p[2] - O[:, 5]), 0)
        dd = np.sqrt(dx * dx + dy * dy + dz * dz)
        j = int(np.argmin(dd))
        if dd[j] < margin:
            probs.append((T[i], names[j], float(dd[j])))
        if names[j] not in worst or dd[j] < worst[names[j]][0]:
            worst[names[j]] = (float(dd[j]), float(T[i]))
        # vehicles (oriented boxes)
        for nm, st in V.items():
            f, r, w, h = DIMS[nm]
            ex, ey = p[0] - st['x'][i], p[1] - st['y'][i]
            cs, sn = math.cos(st['yaw'][i]), math.sin(st['yaw'][i])
            lx, ly = cs * ex + sn * ey, -sn * ex + cs * ey
            ddx = max(-r - lx, lx - f, 0)
            ddy = max(abs(ly) - w, 0)
            ddz = max(p[2] - h, 0)
            dv = math.sqrt(ddx * ddx + ddy * ddy + ddz * ddz)
            if nm == 'suv1' and 16.6 < T[i] < 19.0 and p[2] < 0.36:
                continue          # the intended pass underneath (floor is at 0.40 m)
            if dv < margin + 0.25:
                probs.append((T[i], 'veh:' + nm, dv))
    return probs, worst
