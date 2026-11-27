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
DARK_DX = 0.24          # tuned so that SUV 1 clears the dark SUV by ~0.5 m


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
    vk1 = [(0, 22), (3.2, 22), (6.9, 0), (11.85, 0), (14.9, 14.5), (16.3, 19.5), (18.5, 19.5), (20.25, 11.5), (21.4, 11.5), (23.2, 23.5), (30.1, 23.5)]
    kw1 = dict(soft=0.6, freq=1.2, seed=2, calm=[(0, 12.5), (14.2, 15.5), (16.0, 19.2), (22.9, 24.1)], bumps=[(21.1, 0.03)])
    st = drive(tr1, vk1, wb=3.0, **kw1)
    # shift so that it is exactly at the stop pose while parked
    i_park = int(9.0 / DT)
    V['suv1'] = drive(tr1, vk1, wb=3.0, s0=s_stop - st['s'][i_park], **kw1)
    # ---------------- dark civilian SUV (beat 5): gets cut off by SUV 1
    trd = Track(line((L.ONC[1], 290.0), (L.ONC[1], 118.0)),
                catmull([(L.ONC[1], 118.0), (-7.4 + DARK_DX * 0.4, 112.0), (-8.9 + DARK_DX, 106.0), (-9.6 + DARK_DX, 100.0), (-9.8 + DARK_DX, 92.0), (-10.2, 80.0), (-12.6, 70.0), (-13.6, 62.0), (-13.7, 40.0)], 40)[1:])
    vkd = [(0, 8), (7, 8), (9, 15), (14.25, 15), (15.0, 7.0), (16.6, 7.0), (18.0, 9), (19.5, 6), (21.2, 0), (30.1, 0)]
    std = drive(trd, vkd, wb=2.85)
    s_ref = trd.s_of_point(L.ONC[1], 118.0)
    V['dark'] = drive(trd, vkd, wb=2.85, s0=s_ref - std['s'][int(14.2 / DT)])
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
    V['suv2'] = drive(tr2, vk2, wb=3.0, s0=tr2.s_of_point(ALLEY_XC, CH_E) - st2['s'][int(26.45 / DT)])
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
    mu, s1 = V['mustang'], V['suv1']
    N = len(T)
    c = calib.CAM
    P0 = np.array([c['x'], c['y'], c['z']])
    d0 = np.array([-math.sin(c['yaw']) * math.cos(c['pitch']), math.cos(c['yaw']) * math.cos(c['pitch']), -math.sin(c['pitch'])])
    mpos = np.stack([mu['x'], mu['y'], np.full(N, 0.75)], 1)
    mx, my = L.MUSTANG_START

    rigs = []  # (pos Nx3, dir Nx3)

    def look(pos, tgt):
        d = tgt - pos
        return d / np.linalg.norm(d, axis=1)[:, None]

    # A: dive from the reference pose along the jam
    Ta = 6.4
    u = 0.35 * np.clip(T / Ta, 0, 1.4) + 0.65 * sstep(T, 0, Ta)
    u = np.clip(u, 0, 1.25)
    A = np.stack([P0[0] + (-0.6 - P0[0]) * u, P0[1] + (97.0 - P0[1]) * u, 4.0 + (P0[2] - 4.0) * np.clip(1 - u, 0, 1) ** 1.5], 1)
    tgtA0 = P0 + d0 * 150.0
    wA = sstep(T, 0.4, 4.6)[:, None]
    tgtA = tgtA0 * (1 - wA) + np.array([mx - 0.3, my + 2.0, 0.8]) * wA
    rigs.append((A, look(A, tgtA)))
    # B: rear-left three-quarter, sliding forward along the driver's side
    B = np.stack([np.full(N, -2.7), 104.6 + 1.0 * (T - 6.5), np.full(N, 2.5)], 1)
    rigs.append((B, look(B, np.tile([mx - 0.6, my + 3.2, 0.9], (N, 1)))))
    # C: front-left three-quarter: the drone swings round the nose of the car
    C = np.tile([mx - 3.6, my + 4.6, 1.7], (N, 1))
    rigs.append((C, look(C, np.tile([mx, my + 0.4, 1.0], (N, 1)))))
    # D: straight in front, low over the hood, looking back through the windshield at all three of them
    # (driver right of frame, passenger left, the girl in the back between them); slow push-in
    yD = my + 4.9 - 1.7 * sstep(T, 8.6, 10.8)
    D = np.stack([np.full(N, mx - 0.03), yD, np.full(N, 1.24)], 1)
    rigs.append((D, look(D, np.tile([mx, my - 0.75, 1.02], (N, 1)))))
    # E: pulled back and up, inside the U-turn circle, panning with the car; then eases back over the median to watch
    # SUV 1 pull out and nearly hit the dark SUV
    wE = sstep(T, 13.3, 14.9)
    E = np.stack([mx - 5.1 + 0.45 - 1.2 * wE, my + 0.5 + 8.0 * wE, 4.0 + 0.6 * wE], 1)
    mid = np.stack([0.5 * (s1['x'] + V['dark']['x']), 0.5 * (s1['y'] + V['dark']['y']) - 3.0, np.full(N, 0.8)], 1)
    wT = sstep(T, 13.5, 14.6)[:, None]
    rigs.append((E, look(E, mpos * [1, 1, 0.8] * (1 - wT) + mid * wT)))
    # F: behind SUV 1 along its track, then under it and out in front (d = metres ahead of its centre)
    d = keyf([(0, -10), (15.6, -10), (16.4, -7.6), (16.9, -4.7), (17.15, -3.2), (18.35, 2.9), (18.8, 5.0), (19.4, 7.0), (30, 7.0)])
    zF = keyf([(0, 3.0), (15.8, 3.0), (16.4, 1.9), (16.9, 0.62), (17.12, 0.24), (18.35, 0.22), (18.6, 0.30), (19.2, 1.2), (30, 1.2)])
    fx, fy, fpsi, _ = s1['track'].at(s1['s'] + d)
    lat = keyf([(0, 1.5), (15.9, 1.5), (16.8, 0.15), (18.4, 0.15), (19.2, 0.5), (30, 0.5)])     # off to the side so the Mustang is seen past the SUV
    F = np.stack([fx - np.sin(fpsi) * lat, fy + np.cos(fpsi) * lat, zF], 1)
    ax_, ay_, _, _ = s1['track'].at(s1['s'] + d + 30.0)
    zt = keyf([(0, 0.9), (16.4, 0.9), (17.0, 0.5), (18.3, 0.55), (19.0, 0.8), (30, 0.8)])
    rigs.append((F, look(F, np.stack([ax_, ay_, zt], 1))))
    # H: outside-rear three-quarter of the Mustang through the right-hand turn, LOW while the inner wheels are in
    # the air (so the gap under them reads), then rising along the outer arc. Offsets in the car frame (back, left, z).
    rel = [(18.6, (-12.0, 0.6, 0.9)), (19.05, (-8.6, 1.3, 0.85)), (19.45, (-5.6, 1.9, 0.68)), (19.8, (-5.0, 2.0, 0.64)), (20.15, (-5.2, 1.8, 0.85)),
           (20.5, (-6.5, 1.2, 2.0)), (21.0, (-9.0, 0.4, 3.8)), (21.5, (-10.0, 0.0, 4.4))]
    ob = keyf([(k[0], k[1][0]) for k in rel])
    ol = keyf([(k[0], k[1][1]) for k in rel])
    oz = keyf([(k[0], k[1][2]) for k in rel])
    yw = gauss(mu['yaw'], 0.28)
    H = np.stack([mu['x'] + np.cos(yw) * ob - np.sin(yw) * ol, mu['y'] + np.sin(yw) * ob + np.cos(yw) * ol, oz], 1)
    rigs.append((H, look(H, mpos * [1, 1, 0.9])))
    # G: chase along the Mustang's own track: behind/above on the side street, closing in and dropping into the alley
    dG = keyf([(0, -10.0), (21.3, -10.0), (21.9, -12.5), (22.6, -12.5), (23.5, -9.5), (24.3, -8.0), (25.3, -6.5), (30, -6.5)])
    zG = keyf([(0, 4.4), (21.3, 4.4), (21.9, 4.9), (22.6, 4.9), (23.5, 4.2), (24.3, 4.0), (25.4, 2.2), (26.4, 1.7), (30, 1.7)])
    gx, gy, _, _ = mu['track'].at(mu['s'] + dG)
    G = np.stack([gx, gy, zG], 1)
    hx, hy, _, _ = mu['track'].at(mu['s'] + keyf([(0, 7.0), (24.2, 7.0), (25.2, 2.5), (30, 2.5)]))
    rigs.append((G, look(G, np.stack([hx, hy, np.full(N, 0.7)], 1))))
    # K: stop just inside the alley, rise straight up to ~35 m, tilting down, easing round towards the avenue
    zK = 1.7 + 33.3 * sstep(T, 26.95, 30.35)
    K = np.stack([np.full(N, ALLEY_XC + 0.12), L.ALLEY_Y1 - 3.3 - 1.4 * sstep(T, 26.2, 27.8), zK], 1)
    wK = sstep(T, 27.3, 29.7)[:, None]
    far = np.array([K[0, 0] + 67.0 * math.sin(math.radians(11)), K[-1, 1] - 67.0 * math.cos(math.radians(11)), 0.0])
    rigs.append((K, look(K, mpos * (1 - wK) + far * wK)))

    # partition of unity over time
    edges = [(5.3, 6.6), (6.7, 7.9), (7.7, 8.9), (10.6, 12.1), (14.9, 16.3), (18.4, 19.9), (20.7, 21.6), (26.0, 27.3)]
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
    # keep the very first frames exactly on the calibrated pose
    w0 = sstep(T, 0.0, 0.5)[:, None]
    dirv = d0 * (1 - w0) + dirv * w0
    dirv /= np.linalg.norm(dirv, axis=1)[:, None]

    # a real drone is never perfectly still: slight breathing of position and aim, growing with speed.
    # Off in the first half second (frame 0 must match the reference), under the SUV, and in the close two-shot.
    rngc = np.random.default_rng(77)
    spd = np.linalg.norm(np.gradient(pos, DT, axis=0), axis=1)
    life = sstep(T, 0.5, 2.0) * (1 - sstep(T, 16.2, 16.8) * (1 - sstep(T, 18.5, 19.2))) * (1 - 0.75 * sstep(T, 8.0, 8.8) * (1 - sstep(T, 10.8, 11.5)))
    amp = (0.025 + 0.05 * np.clip(spd / 20.0, 0, 1)) * life
    pos = pos + np.stack([_noise(rngc, 0.35), _noise(rngc, 0.35), 0.6 * _noise(rngc, 0.35)], 1) * amp[:, None]
    aim = (0.0025 + 0.004 * np.clip(spd / 20.0, 0, 1)) * life
    dirv = dirv + np.stack([_noise(rngc, 0.3), _noise(rngc, 0.3), _noise(rngc, 0.3)], 1) * aim[:, None]
    dirv /= np.linalg.norm(dirv, axis=1)[:, None]

    # bank from horizontal lateral acceleration (only a drone-like lean, never in the tight passes)
    vel = np.gradient(pos, DT, axis=0)
    acc = gauss(np.gradient(vel, DT, axis=0), 0.32)
    right = np.stack([dirv[:, 1], -dirv[:, 0], np.zeros(N)], 1)
    right /= np.linalg.norm(right, axis=1)[:, None]
    a_r = np.sum(acc * right, axis=1)
    bank = np.clip(0.42 * np.arctan(a_r / 9.81), -math.radians(15), math.radians(15))
    mask = (1 - sstep(T, 7.4, 8.2) * (1 - sstep(T, 10.9, 11.6))) * (1 - sstep(T, 16.3, 16.9) * (1 - sstep(T, 18.5, 19.1))) * (1 - sstep(T, 26.6, 27.4)) * sstep(T, 0.3, 1.5)
    mask = mask * (1 - 0.8 * sstep(T, 18.9, 19.3) * (1 - sstep(T, 20.4, 20.9)))      # keep the horizon level while the car is on two wheels
    bank = gauss(bank * mask, 0.2)
    focal = keyf([(0, 24), (4.0, 28), (6.5, 33), (7.5, 35), (8.2, 40), (8.9, 50), (10.7, 50), (11.8, 32), (12.6, 28), (16.2, 28), (16.9, 18),
                  (18.5, 18), (19.4, 24), (21.0, 24), (21.8, 28), (24.4, 28), (25.2, 24), (30, 24)])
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
