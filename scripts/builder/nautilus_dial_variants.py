"""Esferas Nautilus 01-30 dibujadas sobre la geometría de las piezas propias de Leo. Sin fotos de terceros.

Las 01-19 conservan los colores de las fotos de Leo, con líneas rectas. El volante del corazón abierto
(piezas/volante-nautilus.png) y la maquinaria del skeleton de dial-santos-27, ambas fotos de Leo.
Uso: PYTHONPATH=scripts/builder python3 scripts/builder/nautilus_dial_variants.py [números]
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
from datejust_variants import ANG, ARAB, BL, LEO, LOGO, RAD, ROSE, S, SANS, XX, YY, Layer, gmap, glyph, load, lum, mix, paste_rgba, solid, sun, tone

OUT = LEO / "nautilus"
BOX = (150, 650, 850, 1350)  # zona de dibujo
N, C = 700, 350
GUN = [(0, (10, 11, 12)), (110, (62, 64, 67)), (180, (128, 130, 133)), (230, (190, 192, 194)), (255, (236, 238, 240))]
LIT = [(0, (30, 31, 33)), (110, (128, 130, 133)), (180, (196, 198, 201)), (230, (236, 237, 239)), (255, (252, 253, 254))]
DIM = [(0, (6, 6, 8)), (110, (30, 31, 35)), (180, (62, 64, 69)), (230, (122, 125, 130)), (255, (190, 193, 198))]
LUME = (240, 243, 240)

# ---------- forma: radio de la abertura de la caja por ángulo ----------
_, ca = load("nautilus/case-naut-03")
th = np.radians(np.arange(360))
rr = np.arange(200, 420)
pol = ndi.map_coordinates(ca, [1000 - rr[:, None] * np.cos(th), 500 + rr[:, None] * np.sin(th)], order=1) > 128
R = 200 + pol.argmax(0).astype(np.float32)
k_ = np.arange(360)
R = np.mean([R, R[-k_], R[(180 - k_) % 360], R[(180 + k_) % 360], R[(90 - k_) % 360], R[(90 + k_) % 360], R[(270 - k_) % 360], R[(270 + k_) % 360]], axis=0)
R = ndi.gaussian_filter1d(R, 2, mode="wrap")
RA = np.interp(ANG, np.arange(361), np.r_[R, R[0]])
Q = RAD / RA  # 1 = orilla de la caja
rad = lambda deg, k: np.interp(deg % 360, np.arange(361), np.r_[R, R[0]]) * k


def P(x, y):
    return (x * S, y * S)


def canvas():
    return Image.new("RGBA", (N * S, N * S), (0, 0, 0, 0))


def onto(rgb, im, sh=0.45, off=(4, 3), blur=2.4):
    ar = np.array(im.resize((N, N), Image.LANCZOS)).astype(np.float32)
    m = np.zeros((2000, 1000), np.float32)
    col = np.zeros((2000, 1000, 3), np.float32)
    m[650:1350, 150:850] = ar[..., 3] / 255
    col[650:1350, 150:850] = ar[..., :3]
    return mix(rgb * (1 - sh * ndi.gaussian_filter(ndi.shift(m, off, order=1), blur))[..., None], col, m)


def put(im, c, x, y, deg=0):
    if deg:
        c = c.rotate(-deg, Image.BICUBIC, expand=True)
    im.alpha_composite(c, (int(x * S - c.width / 2), int(y * S - c.height / 2)))


def bar(st, w, l):
    c = Image.new("RGBA", (60 * S, 120 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(c)
    d.rectangle([*P(30 - w, 60 - l), *P(30 + w, 60 + l)], fill=tone(st, 120))
    d.polygon([P(30 - w, 60 - l), P(30 + w, 60 - l), P(30 - w, 60 + l)], fill=tone(st, 214))
    d.rectangle([*P(30 - w + 2, 60 - l + 2), *P(30 + w - 2, 60 + l - 2)], fill=tone(st, 166))
    d.rectangle([*P(30 - w + 4, 60 - l + 4), *P(30 + w - 4, 60 + l - 4)], fill=LUME + (255,))
    return c


def hands(st, h=302, m=60, s=214, sec=None):
    im = canvas()

    def leaf(deg, a, ln, w):
        """Manecilla de puntas redondas con relleno luminoso."""
        c = Image.new("RGBA", (80 * S, 640 * S), (0, 0, 0, 0))
        d = ImageDraw.Draw(c)
        d.polygon([P(33, 320), P(47, 320), P(44.5, 320 - a), P(35.5, 320 - a)], fill=tone(st, 150))
        for g, t in ((0, tone(st, 118)), (1.6, tone(st, 220)), (3.4, tone(st, 168))):
            d.rounded_rectangle([*P(40 - w + g, 320 - ln + g), *P(40 + w - g, 320 - a + 8 - g)], (w - g) * S, fill=t)
        d.rounded_rectangle([*P(40 - w + 5.4, 320 - ln + 6), *P(40 + w - 5.4, 320 - a + 2)], (w - 5.4) * S, fill=LUME + (255,))
        put(im, c, C, C, deg)

    leaf(h, 40, 166, 13.5)
    leaf(m, 40, 254, 13.5)
    c = Image.new("RGBA", (80 * S, 640 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(c)
    t = tuple(sec) + (255,) if sec else tone(st, 176)
    d.polygon([P(38.2, 320), P(41.8, 320), P(40.7, 72), P(39.3, 72)], fill=t)
    d.polygon([P(38.5, 320), P(41.5, 320), P(46.5, 388), P(40, 404), P(33.5, 388)], fill=t)
    dd = ImageDraw.Draw(im)
    for r_, tn in ((26, tone(st, 104)), (23.5, tone(st, 186)), (17, tone(st, 128))):
        dd.ellipse([*P(C - r_, C - r_), *P(C + r_, C + r_)], fill=tn)
    put(im, c, C, C, s)
    for r_, tn in ((13, t), (7, tone(st, 96)), (4, tone(st, 220))):
        dd.ellipse([*P(C - r_, C - r_), *P(C + r_, C + r_)], fill=tn)
    return im


def grooves(rgb, depth=1.0):
    """Ranuras horizontales de la esfera."""
    f = ((YY - 1000) / 27.0 + 0.5) % 1
    w = np.interp(f, [0, 0.045, 0.09, 0.15, 0.5, 0.9, 1], [0.62, 0.5, 1.28, 1.07, 1.0, 0.95, 0.72])
    return rgb * (1 + (w - 1) * depth)[..., None]


def degr(mid, dark, k=1.0):
    """Centro con luz y orilla oscura."""
    t = np.clip((Q - 0.28) / 0.62, 0, 1)
    return mix(sun(mid, k, 1.0), solid(dark), t * t * (3 - 2 * t))


def dial(num, bg, kind, st=GUN, ink=None, groove=1.0, date="23", heart=False, text=True, skel=False, hand=None, sec=None):
    light = lum(bg)[1060:1100, 420:580].mean() > 120
    ink = ink or ((26, 27, 30) if light else (238, 240, 242))
    num_st = st if st is not GUN else DIM if light else LIT  # números y logo en acero
    out = grooves(bg, groove * (0.62 if light else 1)) if groove else bg
    im = canvas()
    d = ImageDraw.Draw(im)
    if kind:
        for i in range(60):  # puntos de los minutos
            if i % 5 == 0 and kind == "bar" and i != 15:
                continue
            g = i * 6
            x, y = C + rad(g, 0.89) * np.sin(np.radians(g)), C - rad(g, 0.89) * np.cos(np.radians(g))
            d.ellipse([*P(x - 3.4, y - 3.4), *P(x + 3.4, y + 3.4)], fill=ink + (255,))
    out = onto(out, im, 0)
    im = canvas()
    for h in range(1, 13) if kind else ():
        g = h * 30
        t = np.radians(g)
        if h == 3 and date:
            continue
        if kind == "bar":
            r0 = 223 if h % 3 == 0 else 240
            if h == 12:
                for o in (-14, 14):
                    put(im, bar(st, 12, 40), C + o, C - 221)
            elif h == 9 and heart:
                continue
            elif h == 8 and heart:
                put(im, bar(st, 12, 27), C - 219, C + 128, g)
            else:
                put(im, bar(st, 12, 40), C + r0 * np.sin(t), C - r0 * np.cos(t), g)
        else:
            n = "".join("٠١٢٣٤٥٦٧٨٩"[int(x)] for x in str(h))
            r0 = rad(g, 0.755)
            put(im, glyph(n, ARAB, 74, None, metal=num_st), C + r0 * np.sin(t), C - r0 * np.cos(t))
    out = onto(out, im)
    if heart:
        src = np.zeros((2000, 1000, 3), np.float32)
        src[905:1125, 252:472] = np.array(Image.open(Path(__file__).parent / "piezas/volante-nautilus.png")).astype(np.float32)
        r_ = np.hypot(XX - 362, YY - 1015)
        bal = src
        if st is GUN:  # aro de acero en lugar de oro rosa
            ring = np.clip((r_ - 91) / 2, 0, 1)[..., None]
            bal = src * (1 - ring) + gmap(lum(src), GUN) * ring
        out = out * (1 - 0.35 * np.exp(-np.clip(r_ - 99, 0, 99) / 4))[..., None]
        out = mix(out, bal, np.clip(100.5 - r_, 0, 1))
    if date:
        im = canvas()
        d = ImageDraw.Draw(im)
        x, y = C + 217, C
        fr = gmap(np.array([[190.0]]), st)[0, 0] if kind else np.array([196, 198, 201])
        for g, k in ((0, 0.62), (2, 1.0), (7, 0.72)):
            d.rectangle([*P(x - 36 + g, y - 27 + g), *P(x + 36 - g, y + 27 - g)], fill=tuple(int(v) for v in np.clip(fr * k, 0, 255)) + (255,))
        d.rectangle([*P(x - 28, y - 19), *P(x + 28, y + 19)], fill=(246, 246, 244, 255))
        d.text(P(x, y + 0.5), date, font=ImageFont.truetype(SANS, 35 * S), fill=(18, 18, 20, 255), anchor="mm")
        out = onto(out, im, 0.15)
    if text:
        up = -33
        lg, lb = ndi.shift(LOGO, (-up, 0), order=1), ndi.shift(BL, (-up, 0), order=1)
        col = gmap(np.clip(lb, 0, 255), num_st) if not light else gmap(np.clip(lb * 0.42, 0, 255), st)
        out = mix(out * (1 - 0.4 * ndi.shift(lg, (2, 1.5), order=1))[..., None], col, lg)
        im = canvas()
        ImageDraw.Draw(im).text(P(C, C + 125), "AUTOMATIC", font=ImageFont.truetype(SANS, 21 * S), fill=ink + (255,), anchor="mm")
        out = onto(out, im, 0)
    out = onto(out, hands(hand or st, *((306, 55, 203) if skel else (302, 60, 214)), sec), 0.45, (5, 3), 2.8)
    # paredes interiores de la caja: aro oscuro con reflejos
    a_ = np.radians(ANG)
    w = 0.42 + 0.20 * np.cos(4 * a_ + 0.6) + 0.14 * np.cos(2 * a_ - 1.1)
    wall = mix(bg * 0.35, solid((120, 122, 126)) * np.clip(w, 0.06, 1)[..., None], np.full(Q.shape, 0.55, np.float32))
    e = np.clip((Q - 0.945) / 0.012, 0, 1)
    out = out * (1 - 0.42 * np.clip((Q - 0.87) / 0.075, 0, 1) ** 1.6 * (0.7 + 0.3 * np.cos(a_)))[..., None]
    out = mix(out, wall, e)
    a = np.clip(RA + 10 - RAD, 0, 1) * 255
    Image.fromarray(np.dstack([np.clip(out, 0, 255), a]).astype(np.uint8)).save(OUT / f"dial-naut-{num:02d}.webp", quality=91, method=6)


def smooth():
    """Plata lisa: reflejo vertical suave."""
    v = 1 + 0.17 * np.cos(2 * np.radians(ANG)) * np.clip(RAD / 120, 0, 1)
    return solid((199, 201, 204)) * v[..., None]


def vertical(stops):
    """Degradado de arriba hacia abajo."""
    return gmap(np.clip((YY - 720) / 560, 0, 1) * 100, stops) * (0.93 + 0.07 * np.cos(2 * np.radians(ANG) - 0.8))[..., None]


def lateral(a_, b_):
    """De un color a otro, de izquierda a derecha."""
    t = np.clip((XX - 430) / 330, 0, 1)
    return mix(sun(a_, 0.5), degr(b_, a_, 0.6), t * t * (3 - 2 * t))


def skeleton():
    src, _ = load("santos/dial-santos-27")
    L = lum(src)
    gear = gmap(np.clip(L * 1.08, 0, 255), [(0, (8, 6, 6)), (60, (52, 42, 40)), (130, (122, 108, 102)), (200, (196, 184, 176)), (255, (250, 244, 238))])
    brown = degr((74, 40, 30), (18, 10, 9), 0.6)
    smoke = np.interp(XX, [380, 760], [0.12, 0.5])
    gear = mix(gear, brown * np.clip(L / 90, 0.5, 1.7)[..., None], smoke.astype(np.float32))
    return mix(gear, brown, np.clip((RAD - 224) / 12, 0, 1))


def jobs():
    oh = dict(date=None, heart=True)
    return {
        1: lambda: dial(1, vertical([(0, (250, 226, 10)), (38, (226, 226, 14)), (62, (110, 204, 22)), (100, (4, 156, 32))]), "bar"),
        2: lambda: dial(2, degr((12, 38, 150), (4, 9, 40), 0.9), "bar"),
        3: lambda: dial(3, sun((240, 142, 192), 0.3, 0.95), "bar"),
        4: lambda: dial(4, vertical([(0, (242, 146, 204)), (34, (222, 140, 214)), (60, (140, 112, 222)), (100, (30, 64, 214))]), "bar"),
        5: lambda: dial(5, sun((20, 20, 22), 0.6), "bar"),
        6: lambda: dial(6, sun((160, 157, 149), 0.5, 0.9), "bar"),
        7: lambda: dial(7, degr((6, 124, 76), (4, 26, 18), 0.8), "bar"),
        8: lambda: dial(8, degr((134, 78, 16), (30, 14, 5), 0.8), "bar", ROSE),
        9: lambda: dial(9, sun((234, 233, 228), 0.12, 0.97), "bar"),
        10: lambda: dial(10, sun((46, 54, 62), 0.8), "bar"),
        11: lambda: dial(11, sun((128, 208, 218), 0.35, 0.95), "bar"),
        12: lambda: dial(12, sun((26, 26, 28), 0.7), "bar", **oh),
        13: lambda: dial(13, degr((16, 32, 150), (5, 8, 44), 0.9), "bar", **oh),
        14: lambda: dial(14, degr((10, 150, 158), (3, 62, 70), 0.6), "bar", ink=(238, 240, 242), **oh),
        15: lambda: dial(15, sun((36, 62, 104), 0.9), "bar", **oh),
        16: lambda: dial(16, lateral((14, 14, 17), (18, 34, 128)), "bar", **oh),
        17: lambda: dial(17, sun((92, 42, 32), 0.8), "bar", ROSE),
        18: lambda: dial(18, degr((122, 62, 32), (24, 11, 7), 0.8), "bar", ROSE, **oh),
        19: lambda: dial(19, sun((32, 32, 34), 0.7), "bar", ROSE, **oh),
        20: lambda: dial(20, sun((92, 202, 168), 0.35, 0.95), "arab", date="26"),
        21: lambda: dial(21, sun((34, 35, 37), 0.7), "arab", date="15"),
        22: lambda: dial(22, sun((226, 226, 227), 0.12, 0.97), "arab", ROSE, ink=(60, 40, 32), date="28"),
        23: lambda: dial(23, degr((104, 50, 32), (20, 9, 7), 0.6), "arab", ROSE, date="15"),
        24: lambda: dial(24, smooth(), None, groove=0, text=False, date="23"),
        25: lambda: dial(25, sun((26, 27, 29), 0.8), "bar", ROSE, date="26"),
        26: lambda: dial(26, sun((32, 64, 128), 1.0), "bar", date="29", hand=ROSE),
        27: lambda: dial(27, degr((206, 16, 22), (14, 3, 4), 0.5), "bar", ROSE, date="21"),
        28: lambda: dial(28, degr((60, 80, 46), (30, 42, 26), 0.6), "bar", date=None, heart=True),
        29: lambda: dial(29, sun((206, 208, 213), 0.3, 0.95), "bar", date=None, heart=True),
        30: lambda: dial(30, skeleton(), "bar", date=None, groove=0, text=False, skel=True),
    }


if __name__ == "__main__":
    J = jobs()
    for n in [int(x) for x in sys.argv[1:]] or J:
        J[n]()
