"""top_view.mp4: plan view with the trajectories of the Mustang, police cars and camera, plus the camera's view wedge.
usage: python topview.py <anim_data.npz> <out.mp4>"""
import sys, math, subprocess, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import layout as L

D = np.load(sys.argv[1])
out = sys.argv[2]
W, H = 1920, 1080
NF = len(D['cam_pos'])


def font(sz):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


F12, F16, F22 = font(13), font(17), font(24)
COL = {'mustang': (255, 210, 40), 'suv1': (70, 140, 255), 'suv2': (60, 220, 235), 'suv3': (150, 120, 255), 'suv4': (120, 255, 190),
       'sedan': (240, 240, 240), 'dark': (200, 110, 220), 'o2': (130, 130, 130), 'o3': (130, 130, 130), 'o4': (130, 130, 130),
       'o5': (130, 130, 130), 'o6': (130, 130, 130)}
NAMES = {'mustang': '«Мустанг»', 'suv1': 'Полиция SUV 1', 'suv2': 'Полиция SUV 2', 'suv3': 'Полиция SUV 3', 'suv4': 'Полиция SUV 4',
         'sedan': 'Светлый седан', 'dark': 'Тёмный внедорожник'}
DIM = {'mustang': (4.61, 1.73), 'sedan': (4.75, 1.83), 'dark': (4.85, 1.93)}
BEATS = [(0, '1. Город с дрона'), (4, '2. Полиция подходит'), (8, '3. Зейд в окне'), (11, '4. Разворот'), (14, '5. Чуть не врезался'),
         (16.5, '6. Под полицейской машиной'), (18.5, '7. На двух колёсах'), (21, '8. Боковая улица'), (24.5, '9. В переулок'), (27, '10. Вверх над крышами')]


class View:
    """world (x east, y north) -> pixels; north to the right, east down"""
    def __init__(self, x0, y0, scale, ox, oy):
        self.x0, self.y0, self.s, self.ox, self.oy = x0, y0, scale, ox, oy

    def p(self, x, y):
        return (self.ox + (y - self.y0) * self.s, self.oy + (x - self.x0) * self.s)

    def rect(self, d, x0, x1, y0, y1, **kw):
        a, b = self.p(x0, y0), self.p(x1, y1)
        d.rectangle([min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])], **kw)

    def car(self, d, x, y, yaw, ln, w, fill, outline=None):
        c, s = math.cos(yaw), math.sin(yaw)
        pts = [self.p(x + c * a - s * b, y + s * a + c * b) for a, b in ((ln / 2, w / 2), (ln / 2, -w / 2), (-ln / 2, -w / 2), (-ln / 2, w / 2))]
        d.polygon(pts, fill=fill, outline=outline)


def base_map(v, wpx, hpx, detail):
    im = Image.new('RGB', (wpx, hpx), (34, 36, 40))
    d = ImageDraw.Draw(im)
    foot = D['foot']
    for (x0, x1, y0, y1, h) in foot:
        g = int(70 + min(h, 60) * 1.3)
        v.rect(d, x0, x1, y0, y1, fill=(g, g, g + 4), outline=(40, 40, 44))
    # monorail, median
    for bx in L.BEAMS_X:
        d.line([v.p(bx, -320), v.p(bx, 640)], fill=(190, 170, 120), width=max(1, int(0.9 * v.s)))
    for py in L.pillars(-320, 640):
        v.rect(d, -0.6, 0.6, py - 0.8, py + 0.8, fill=(230, 200, 140))
    for x in [L.MED, -L.MED]:
        d.line([v.p(x, -320), v.p(x, 640)], fill=(150, 120, 30), width=1)
    if detail:
        for x in (5.1, 8.6, 12.1, -5.1, -8.6, -12.1):
            d.line([v.p(x, -320), v.p(x, 640)], fill=(70, 72, 76), width=1)
    for (x, y, yaw, ln, w) in D['static']:
        v.car(d, x, y, yaw, ln, 1.85, (58, 62, 70))
    return im


MAIN = View(-250.0, -105.0, 3.42, 12, 14)             # shows x -250..60, y -105..265
MW, MH = 1272, 1052
main_bg = base_map(MAIN, MW + 24, MH + 28, False)
ZS = 11.0
ZW = 600


def wedge(d, v, cp, cd, focal, length, col):
    hf = math.atan(18.0 / focal)
    hz = math.hypot(cd[0], cd[1])
    if hz < 1e-3:
        return
    a = math.atan2(cd[1], cd[0])
    pts = [v.p(cp[0], cp[1])]
    for k in np.linspace(-hf, hf, 9):
        pts.append(v.p(cp[0] + math.cos(a + k) * length, cp[1] + math.sin(a + k) * length))
    ov = Image.new('RGBA', d.im.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.polygon(pts, fill=(*col, 55), outline=(*col, 200))
    return ov


ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '24', '-i', '-',
                       '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-an', out], stdin=subprocess.PIPE)
keys = ['mustang', 'suv1', 'suv2', 'suv3', 'suv4', 'sedan', 'dark', 'o2', 'o3', 'o4', 'o5', 'o6']
cam = D['cam_pos']
cdir = D['cam_dir']
foc = D['cam_focal']
for f in range(NF):
    t = f / 24.0
    fr = Image.new('RGB', (W, H), (18, 19, 22))
    m = main_bg.copy()
    d = ImageDraw.Draw(m)
    # trails
    for k in keys[:7]:
        tr = D['v_' + k][:f + 1]
        if len(tr) > 1:
            mv = np.r_[True, np.hypot(np.diff(tr[:, 0]), np.diff(tr[:, 1])) > 0.01]
            pts = [MAIN.p(x, y) for (x, y, _), ok in zip(tr, mv) if ok]
            if len(pts) > 1:
                d.line(pts, fill=COL[k], width=2)
    d.line([MAIN.p(x, y) for x, y, _ in cam[:f + 1]] + [MAIN.p(*cam[f][:2])], fill=(255, 60, 60), width=2)
    # future camera path (thin)
    d.line([MAIN.p(x, y) for x, y, _ in cam[f::6]] + [MAIN.p(*cam[-1][:2])], fill=(120, 40, 40), width=1)
    for k in keys:
        x, y, yaw = D['v_' + k][f]
        ln, w = DIM.get(k, (5.05, 2.0))
        MAIN.car(d, x, y, yaw, max(ln, 6.0), max(w, 2.6), COL[k], outline=(0, 0, 0))
    ov = wedge(d, MAIN, cam[f], cdir[f], foc[f], 45.0, (255, 70, 70))
    if ov is not None:
        m = Image.alpha_composite(m.convert('RGBA'), ov).convert('RGB')
        d = ImageDraw.Draw(m)
    cx, cy = MAIN.p(*cam[f][:2])
    d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=(255, 60, 60), outline=(255, 255, 255))
    d.text(MAIN.p(-246, -100), 'С →', fill=(220, 220, 220), font=F16)
    d.text(MAIN.p(-20, 215), 'авеню (пробка →)', fill=(210, 210, 210), font=F12)
    d.text(MAIN.p(-246, 2), 'улица погони ↓', fill=(210, 210, 210), font=F12)
    d.text(MAIN.p(-126, -72), 'переулок', fill=(255, 200, 120), font=F12)
    fr.paste(m.crop((0, 0, MW + 24, MH + 28)), (0, 0))
    # zoom inset centred between camera and its nearest hero car
    zc = cam[f][:2]
    Z = View(zc[0] - ZW / 2 / ZS, zc[1] - ZW / 2 / ZS, ZS, 0, 0)
    z = base_map(Z, ZW, ZW, True)
    zd = ImageDraw.Draw(z)
    for k in keys:
        x, y, yaw = D['v_' + k][f]
        ln, w = DIM.get(k, (5.05, 2.0))
        Z.car(zd, x, y, yaw, ln, w, COL[k], outline=(0, 0, 0))
        fx, fy = Z.p(x + math.cos(yaw) * ln * 0.3, y + math.sin(yaw) * ln * 0.3)
        zd.ellipse([fx - 3, fy - 3, fx + 3, fy + 3], fill=(0, 0, 0))
    ov = wedge(zd, Z, cam[f], cdir[f], foc[f], 22.0, (255, 70, 70))
    if ov is not None:
        z = Image.alpha_composite(z.convert('RGBA'), ov).convert('RGB')
        zd = ImageDraw.Draw(z)
    a, b = Z.p(*zc)
    zd.ellipse([a - 6, b - 6, a + 6, b + 6], fill=(255, 60, 60), outline=(255, 255, 255))
    zd.rectangle([0, 0, ZW - 1, ZW - 1], outline=(120, 120, 120))
    fr.paste(z, (1308, 14))
    D2 = ImageDraw.Draw(fr)
    beat = [b for b in BEATS if b[0] <= t][-1][1]
    yb = 630
    D2.text((1308, yb), f't = {t:5.2f} с   кадр {f}', fill=(255, 255, 255), font=F22)
    D2.text((1308, yb + 34), beat, fill=(255, 210, 40), font=F22)
    pitch = math.degrees(math.asin(max(-1, min(1, cdir[f][2]))))
    D2.text((1308, yb + 74), f'камера: высота {cam[f][2]:5.1f} м   наклон {pitch:5.1f}°   объектив {foc[f]:.0f} мм', fill=(255, 120, 120), font=F16)
    D2.text((1308, yb + 98), 'красный клин — горизонтальный угол обзора камеры', fill=(200, 200, 200), font=F12)
    yy = yb + 128
    for k in keys[:7]:
        D2.rectangle([1308, yy + 3, 1332, yy + 15], fill=COL[k])
        D2.text((1342, yy), NAMES[k], fill=(230, 230, 230), font=F16)
        yy += 24
    D2.rectangle([1308, yy + 3, 1332, yy + 15], fill=(255, 60, 60))
    D2.text((1342, yy), 'Камера (дрон): пройденный путь / тонкая линия — дальше', fill=(230, 230, 230), font=F16)
    D2.text((1308, yy + 30), 'Вставка: увеличенный план вокруг камеры (11 пикс/м)', fill=(170, 170, 170), font=F12)
    ff.stdin.write(fr.tobytes())
ff.stdin.close()
ff.wait()
print('top view written', out)
