"""Variantes de la clase Santos creadas a partir de las capas propias de Leo.

Mismo lienzo 1000 x 2000 (centro de la esfera en 500,1000). No usa fotos de terceros.
Uso: python3 scripts/builder/santos_variants.py
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

D = Path(__file__).resolve().parents[2] / "public/builder/leo/santos"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
YY, XX = np.mgrid[0:2000, 0:1000].astype(np.float32)


def load(n):
    a = np.array(Image.open(D / f"{n}.webp").convert("RGBA")).astype(np.float32)
    return a[..., :3], a[..., 3]


def save(n, rgb, a):
    out = np.dstack([np.clip(rgb, 0, 255), a]).astype(np.uint8)
    Image.fromarray(out).save(D / f"{n}.webp", quality=90, method=6)


def lum(c):
    return c @ np.array([0.299, 0.587, 0.114], np.float32)


def gmap(L, stops):
    xs = [s[0] for s in stops]
    return np.dstack([np.interp(L, xs, [s[1][i] for s in stops]) for i in range(3)]).astype(np.float32)


def mix(a, b, m):
    return a * (1 - m[..., None]) + b * m[..., None]


def soft(m, s=1.0):
    return ndi.gaussian_filter(m.astype(np.float32), s)


ROSE = [(0, (10, 5, 3)), (70, (104, 58, 42)), (140, (186, 121, 95)), (200, (227, 168, 141)), (255, (255, 232, 219))]
GOLD = [(0, (16, 10, 2)), (70, (112, 78, 22)), (140, (190, 145, 62)), (200, (229, 191, 106)), (255, (255, 243, 205))]
BLUE = [(0, (3, 6, 18)), (50, (14, 34, 84)), (110, (34, 72, 146)), (180, (110, 150, 210)), (255, (235, 242, 255))]

# ---------- cajas ----------
c, a = load("case-santos-08")
gem = soft((XX > 922) & (c[..., 2] > c[..., 0] + 25), 1)
save("case-santos-18", mix(gmap(lum(c), ROSE), c, gem), a)  # oro rosa

c, a = load("case-santos-12")
yellow = np.clip((c[..., 0] - c[..., 2] - 14) / 30, 0, 1) * (XX < 830)
save("case-santos-19", mix(c, gmap(lum(c), ROSE), soft(yellow, 0.7)), a)  # bicolor oro rosa


def bezel_mask(L, alpha):
    dark = (L < 112) & (alpha > 200) & (XX < 835)
    dark = ndi.binary_opening(dark, iterations=3)
    lab, n = ndi.label(dark)
    m = lab == 1 + np.argmax(ndi.sum(dark, lab, range(1, n + 1)))
    # un reflejo claro arriba a la izquierda queda fuera del umbral: se cierra sin tomar los tornillos
    pad = np.pad(m, 60)
    m = ndi.binary_closing(pad, structure=np.ones((3, 3)), iterations=45)[60:-60, 60:-60] & (L < np.where((XX > 235) & (XX < 300) & (YY < 712), 175, 140)) & (alpha > 200) & (YY < 760) | m
    m |= (L < 150) & (XX > 215) & (XX < 296) & (YY > 654) & (YY < 704)  # esquina superior izquierda
    return ndi.binary_dilation(m, iterations=2)


c, a = load("case-santos-05")
bz = bezel_mask(lum(c), a)
save("case-santos-17", mix(c, gmap(lum(c) * 1.35 + 14, BLUE), soft(bz, 0.8)), a)  # bisel azul


def pushers(src, dst, stops, core, crown=None):
    """Caja de cronógrafo: pulsadores alargados y curvos, pegados al costado, arriba y abajo de la corona.

    core: brillo del centro del pulsador (bajo = reflejo oscuro pulido).
    """
    c, a = load(src)
    if crown:  # corona del color de los pulsadores, sin tocar la gema azul
        neutral = 1 - np.clip((c[..., 2] - c[..., 0] - 18) / 20, 0, 1)
        zone = soft((XX > 848) & (YY > 938) & (YY < 1068), 1.2)
        tone = gmap(lum(c) * 1.02, crown)
        c = mix(c, tone, zone * neutral)
    edge = np.array([np.where(r > 128)[0].max() if (r > 128).any() else 0 for r in a], np.float32)
    edge = ndi.gaussian_filter1d(edge, 5)
    lay = np.zeros((2000, 1000, 4), np.float32)
    for y0, y1, up in ((738.0, 890.0, True), (1118.0, 1270.0, False)):
        t = np.clip((YY - y0) / (y1 - y0), 0, 1)
        t = t if up else 1 - t  # t = 1 junto a la guarda de la corona
        q = np.power(t, 1.12)
        w = 36 * np.power(np.clip(1 - np.abs(2 * q - 1) ** 2.7, 0, 1), 0.8)
        # línea base recta: el costado de la caja, sin seguir el hombro ni la guarda de la corona
        base = float(np.median(edge[790:830])) + 1
        m = np.clip((base + w - XX) + 0.5, 0, 1) * (XX > base - 16) * (YY >= y0) * (YY <= y1)
        # cara superior plana y bisel pulido exterior, separados por una arista brillante
        cut = np.maximum(w - 11, w * 0.5)
        x = XX - base
        flat = core * (1.12 - 0.35 * np.clip(x / np.maximum(cut, 1), 0, 1))
        flat = flat + 80 * np.exp(-(((t - 0.24 - x * 0.004) / 0.07) ** 2)) + 34 * np.exp(-(((t - 0.80) / 0.05) ** 2))
        bevel = np.interp(np.clip((x - cut) / np.maximum(w - cut, 1), 0, 1), [0, 0.35, 1], [205, 120, 48])
        bevel = bevel * (1.12 - 0.5 * np.abs(t - 0.35))
        body = np.where(x < cut, flat, bevel)
        body = np.where(np.abs(x - cut) < 1.1, 235, body)
        body = np.where(x < 3.2, 16 + np.clip(x, 0, 3.2) * 14, body)
        body = ndi.gaussian_filter(body, 0.7) * np.clip(np.minimum(t, 1 - t) / 0.035, 0.4, 1)
        col = gmap(np.clip(body, 0, 255), stops)
        lay[..., :3] = lay[..., :3] * (1 - m[..., None]) + col * m[..., None]
        lay[..., 3] = np.maximum(lay[..., 3], m * 255)
    af, ab = a / 255, lay[..., 3] / 255
    out = af + ab * (1 - af)
    rgb = (c * af[..., None] + lay[..., :3] * (ab * (1 - af))[..., None]) / np.maximum(out, 1e-4)[..., None]
    save(dst, rgb, out * 255)


STEEL = [(0, (6, 7, 8)), (255, (246, 248, 250))]
PVD = [(0, (2, 2, 3)), (120, (30, 31, 33)), (255, (150, 152, 156))]
pushers("case-santos-16", "case-santos-20", PVD, 95)
pushers("case-santos-12", "case-santos-21", GOLD, 172, crown=GOLD)
pushers("case-santos-05", "case-santos-22", STEEL, 78)

# ---------- extensibles ----------
c, a = load("strap-santos-08")
save("strap-santos-18", gmap(lum(c), ROSE), a)
SCREWS = [(104, 161), (392, 159), (97, 244), (403, 242), (96, 339), (406, 336), (93, 1313), (409, 1309),
          (94, 1434), (407, 1431), (102, 1559), (402, 1555), (111, 1663), (395, 1660)]
m = np.zeros_like(a)
for sx, sy in SCREWS:
    cx, cy = 280 + sx / 1.1364, 300 + (sy - 18) / 1.1364
    ry = 15.5 if sy < 700 else 18.5
    m = np.maximum(m, np.clip((1 - np.hypot((XX - cx) / 24, (YY - cy) / ry)) * 14, 0, 1))
for n, st in (("strap-santos-17", BLUE), ("strap-santos-19", ROSE), ("strap-santos-20", GOLD)):
    save(n, mix(c, gmap(lum(c) * (0.62 if st is BLUE else 0.86), st), m), a)

# ---------- esferas ----------


def rrect(x0, y0, x1, y1, r):
    dx = np.maximum(np.maximum(x0 + r - XX, XX - (x1 - r)), 0)
    dy = np.maximum(np.maximum(y0 + r - YY, YY - (y1 - r)), 0)
    return np.clip(r + 0.5 - np.hypot(dx, dy), 0, 1)


INNER = rrect(250, 750, 750, 1250, 48)
S = 4  # sobremuestreo del dibujo


class Pen:
    """Dibuja sobre el lienzo con antialias; coordenadas del lienzo de 1000 x 2000."""

    def __init__(self, rgb):
        self.b = (230, 730, 770, 1270)
        im = Image.fromarray(np.clip(rgb[730:1270, 230:770], 0, 255).astype(np.uint8))
        self.im = im.resize((540 * S, 540 * S), Image.LANCZOS)
        self.d = ImageDraw.Draw(self.im)

    def p(self, x, y):
        return ((x - 230) * S, (y - 730) * S)

    def circle(self, x, y, r, **k):
        if "width" in k:
            k["width"] = int(k["width"] * S)
        (x0, y0), (x1, y1) = self.p(x - r, y - r), self.p(x + r, y + r)
        self.d.ellipse([x0, y0, x1, y1], **k)

    def line(self, x0, y0, x1, y1, w, fill):
        self.d.line([self.p(x0, y0), self.p(x1, y1)], fill=fill, width=int(w * S))

    def text(self, x, y, t, size, fill):
        self.d.text(self.p(x, y), t, font=ImageFont.truetype(FONT, int(size * S)), fill=fill, anchor="mm")

    def rect(self, x0, y0, x1, y1, r, **k):
        if "width" in k:
            k["width"] = int(k["width"] * S)
        self.d.rounded_rectangle([self.p(x0, y0), self.p(x1, y1)], r * S, **k)

    def done(self, rgb):
        out = rgb.copy()
        out[730:1270, 230:770] = np.array(self.im.resize((540, 540), Image.LANCZOS)).astype(np.float32)
        return out


def date6(rgb, frame, num="17", top=1166):
    """Quita el VI y pone la ventana de fecha a las 6."""
    out = rgb.copy()
    lft = np.median(rgb[top:1264, 443:449], axis=1)
    rgt = np.median(rgb[top:1264, 548:554], axis=1)
    t = np.linspace(0, 1, 554 - 446)[None, :, None]
    noise = np.random.default_rng(3).normal(0, 1.2, (1264 - top, 108, 1))
    out[top:1264, 446:554] = lft[:, None] * (1 - t) + rgt[:, None] * t + noise
    p = Pen(out)
    p.rect(464, 1166, 536, 1222, 5, fill=frame)
    p.rect(468, 1170, 532, 1218, 3, fill=(20, 20, 22))
    p.rect(470, 1172.5, 530, 1216, 2, fill=(243, 243, 240))
    p.text(500, 1194, num, 37, (18, 18, 20))
    return p.done(rgb)


w, wa = load("dial-santos-15")
wl = lum(w)
hands = (w[..., 2] - w[..., 0] > 22) & (INNER > 0)
hands = ndi.binary_opening(hands, iterations=1) | (hands & (np.hypot(XX - 500, YY - 1000) > 60))
hands = ndi.binary_dilation(hands, iterations=2)
hub = np.hypot(XX - 500, YY - 1000) < 23

# blanca limpia: sin números, minutería ni manecillas
ang = np.arctan2(YY - 1000, XX - 500)
rad = np.hypot(XX - 500, YY - 1000)
clean = 233 + 9 * np.cos(2 * ang + 0.6) + 4 * np.cos(6 * ang) - rad * 0.028
rng = np.random.default_rng(7)
rays = ndi.gaussian_filter1d(rng.normal(0, 1, 2048), 2, mode="wrap") * 5
clean = clean + np.interp((ang + np.pi) / (2 * np.pi) * 2047, np.arange(2048), rays) * np.clip(rad / 120, 0, 1)
clean = np.dstack([clean, clean + 1, clean + 2]).astype(np.float32)
clean = mix(w, clean, soft(INNER, 3))

# blanca, fecha a las 6
save("dial-santos-20", date6(w, (150, 152, 156)), wa)

# gris degradado, fecha a las 6
c, a = load("dial-santos-01")
L = lum(c)
white = np.clip((L - 135) / 60, 0, 1)
g = np.interp(rad, [0, 90, 200, 330], [150, 128, 74, 26]) * (0.86 + 0.14 * np.cos(2 * ang + 0.9))
g = g + (L - ndi.gaussian_filter(L, 5)) * 0.5 * (1 - white)
g = np.dstack([g, g, g * 1.02])
gray = mix(g.astype(np.float32), np.dstack([L, L, L]), np.maximum(white, 1 - soft(INNER, 2)))
hz = (rad < 26)
gray[hz] = np.dstack([L, L, L])[hz]
save("dial-santos-21", date6(gray, (190, 191, 194)), a)

# azul a rayas, fecha a las 6
c, a = load("dial-santos-08")
L = lum(c)
sat = c[..., 2] - c[..., 0]
num = np.clip((L - 95) / 50, 0, 1) * np.clip((150 - sat) / 60, 0, 1)


def capsule(x0, y0, x1, y1, r0, r1):
    t = np.clip(((XX - x0) * (x1 - x0) + (YY - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2), 0, 1)
    return np.clip(r0 + (r1 - r0) * t + 0.5 - np.hypot(XX - x0 - t * (x1 - x0), YY - y0 - t * (y1 - y0)), 0, 1)


hnd = np.maximum.reduce([capsule(503, 993, 394, 925, 6, 6), capsule(503, 993, 664, 882, 5, 5), capsule(503, 993, 398, 1186, 2, 1.5),
                         capsule(503, 993, 532, 943, 3, 5), np.clip(23 - np.hypot(XX - 503, YY - 993), 0, 1)])
c = mix(c, c * 1.25 + 14, hnd)
stripe = 0.80 + 0.34 * np.clip(np.sin(YY * 2 * np.pi / 13) * 1.6, -1, 1)
base = np.dstack([c[..., 0] * 0.8 + 4, c[..., 1] * 0.86 + 4, c[..., 2] * 0.92 + 4]) * stripe[..., None]
striped = mix(base, c, np.clip(np.maximum.reduce([num, hnd, 1 - INNER]), 0, 1))
save("dial-santos-19", date6(striped, (168, 176, 190), top=1160), a)

# Fuck 9,5 negra
c, a = load("dial-santos-05")
red = np.array([214, 26, 38], np.float32)
al = np.clip((c[..., 0] - np.maximum(c[..., 1], c[..., 2])) / 150, 0, 1)
blue = np.clip((c[..., 2] - c[..., 0] - 20) / 45, 0, 1) * INNER
v = np.clip((lum(c) - al * lum(red[None, None])) / np.maximum(1 - al, 0.12), 0, 255)
inv = np.interp(v, [0, 60, 200, 255], [236, 200, 30, 17])
o = np.dstack([inv, inv, inv + 1]).astype(np.float32)
o = mix(o, np.broadcast_to(red, o.shape), np.clip(al * 1.15, 0, 1))
steel = 120 + lum(c) * 0.9
o = mix(o, np.dstack([steel, steel + 2, steel + 5]), blue)
save("dial-santos-18", mix(c, o, soft(INNER, 1.5)), a)

# blanca arábiga: números de la arena arábiga sobre la blanca
c, a = load("dial-santos-16")
L = lum(c)
hat = L - ndi.grey_opening(L, size=(45, 45))
outer = 1 - rrect(334, 834, 666, 1167, 14)
n16 = np.clip((hat / np.maximum(228 - (L - hat), 40) - 0.45) / 0.3, 0, 1) * outer * rrect(258, 750, 742, 1246, 40)
hand16 = ndi.binary_dilation((L < 45) & (rad < 215), iterations=3)
n16 = n16 * (1 - hand16)
lab, n = ndi.label(n16 > 0.3)
n16 = n16 * ndi.binary_dilation((ndi.sum(n16 > 0.3, lab, range(n + 1)) > 90)[lab], iterations=2)
o = mix(clean, w, np.clip((1 - outer) + soft(hands, 0.8) + (1 - INNER), 0, 1))
save("dial-santos-17", mix(o, np.full_like(o, 22), n16), wa)

# cronógrafos plateados: minutero exterior, tres subesferas con aro y fecha en la de las 6
INK = (17, 17, 19)
SANS = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
bhat = ndi.grey_closing(wl, size=(41, 41)) - wl
numerals = np.clip((bhat - 50) / 90, 0, 1) * (1 - rrect(332, 832, 668, 1169, 6)) * rrect(255, 765, 744, 1246, 30)
numerals[:832, :302] = 0  # viñeta de la esquina
lab, n = ndi.label(numerals > 0.3)
numerals = numerals * ndi.binary_dilation((ndi.sum(numerals > 0.3, lab, range(n + 1)) > 160)[lab], iterations=2)
numerals[950:1052, :] = 0  # III y IX: los tapan las subesferas
numerals[1150:, 440:560] = 0  # VI: lo tapa la subesfera de abajo
k = 0.905  # se encogen hacia el centro para dejar sitio al minutero
numerals = ndi.affine_transform(numerals, [1 / k, 1 / k], offset=[1000 - 1000 / k, 500 - 500 / k], order=1)
logo = np.clip((215 - wl) / 110, 0, 1) * rrect(428, 878, 572, 916, 2)
logo = ndi.shift(logo, (-4, 0), order=1)

brush = ndi.gaussian_filter(rng.normal(0, 1, (2000, 1000)), (40, 0.7))
brush = brush / brush.std() * 2.6
plate = rrect(350, 850, 650, 1150, 16)
face = clean - 6 + np.clip(plate, 0, 1)[..., None] * (brush[..., None] + 7)
rim_hi = np.clip(rrect(348, 848, 652, 1152, 17) - rrect(351, 851, 654, 1154, 16), 0, 1)
rim_lo = np.clip(rrect(348, 848, 653, 1153, 17) - rrect(346, 846, 650, 1150, 16), 0, 1)
face = face + rim_hi[..., None] * 16 - rim_lo[..., None] * 52


def hand(p, cx, cy, x, y, half, body=True):
    """Manecilla negra con relleno claro."""
    n = np.hypot(x - cx, y - cy)
    ux, uy = (x - cx) / n, (y - cy) / n
    q = lambda d, o, s=(0, 0): p.p(cx + ux * d - uy * o + s[0], cy + uy * d + ux * o + s[1])
    tip = half * 2.4
    shape = lambda g, s=(0, 0): [q(0, -half * 0.45, s), q(n - tip, -half, s), q(n, 0, s), q(n - tip, half, s), q(0, half * 0.45, s)]
    if body:
        p.d.polygon(shape(0, (2.5, 3.5)), fill=(176, 178, 182))
    p.d.polygon(shape(0), fill=INK)
    a, b, h = n * 0.24, n - tip * 0.95, half * 0.56
    p.d.polygon([q(a, -h * 0.62), q(b, -h), q(b + tip * 0.52, 0), q(b, h), q(a, h * 0.62)], fill=(246, 247, 244))


def subdial(cx, cy, r, ring):
    d = np.hypot(XX - cx, YY - cy)
    an = np.arctan2(YY - cy, XX - cx)
    v = 226 + 17 * np.cos(2 * an - 0.9) + 4.5 * np.sin(d * 2 * np.pi / 4.2)
    return np.dstack([v, v + 1, v + 2]).astype(np.float32), np.clip(r + 0.5 - d, 0, 1)


for name, ring, ring_hi in (("dial-santos-22", (24, 25, 28), (112, 116, 122)), ("dial-santos-23", (178, 138, 62), (238, 210, 146))):
    o = mix(face, np.full_like(face, 18), np.clip(np.maximum(numerals, logo), 0, 1))
    subs = ((375, 1000, 72), (625, 1000, 72), (500, 1126, 90))
    for cx, cy, r in subs:
        v, m = subdial(cx, cy, r, ring)
        shade = np.clip(1 - np.abs(np.hypot(XX - cx - 2, YY - cy - 3) - r) / 7, 0, 1) * 34
        o = mix(o - shade[..., None], v, m)
    p = Pen(o)
    # minutero exterior sobre un cuadro; bloques en las horas
    for i in range(60):
        t = i * np.pi / 30
        ux, uy = np.sin(t), -np.cos(t)
        e = 1 / max(abs(ux), abs(uy))
        c0, c1 = 233 * e, 243 * e
        if e > 1.24:  # esquinas redondeadas
            c0, c1 = c0 * 0.955, c1 * 0.955
        if i % 5 == 0:
            p.line(500 + ux * (c0 - 1), 1000 + uy * (c0 - 1), 500 + ux * (c1 + 1), 1000 + uy * (c1 + 1), 7, INK)
            p.line(500 + ux * (c0 + 1.2), 1000 + uy * (c0 + 1.2), 500 + ux * (c1 - 1.2), 1000 + uy * (c1 - 1.2), 3.6, (240, 241, 242))
        else:
            p.line(500 + ux * c0, 1000 + uy * c0, 500 + ux * c1, 1000 + uy * c1, 1.5, INK)
    f = lambda z: ImageFont.truetype(SANS, int(z * S))
    for cx, cy, r in subs:
        p.circle(cx, cy, r + 3, outline=ring, width=6)
        p.circle(cx, cy, r + 0.6, outline=ring_hi, width=1.2)
        big = r > 80
        count = 60 if big else 12
        for i in range(count):
            t = i * 2 * np.pi / count
            if big and 26 <= i <= 34:
                continue
            r1 = r - 6
            r0 = r1 - (12 if big and i % 5 == 0 else 7 if big else 9)
            p.line(cx + r0 * np.sin(t), cy - r0 * np.cos(t), cx + r1 * np.sin(t), cy - r1 * np.cos(t),
                   (2.4 if i % 5 == 0 else 1.2) if big else 1.8, INK)
    for x, y, txt, z in ((375, 963, "60", 23), (375, 1039, "30", 23), (625, 963, "24", 23), (625, 1039, "12", 23), (500, 1077, "60", 23)):
        p.d.text(p.p(x, y), txt, font=f(z), fill=INK, anchor="mm")
    p.rect(484, 1165, 516, 1209, 2, fill=(196, 198, 202))
    p.rect(486, 1168, 516, 1209, 1, fill=(247, 247, 245))
    p.d.text(p.p(501, 1188), "7", font=f(39), fill=INK, anchor="mm")
    for cx, cy, tx, ty in ((375, 1000, 387, 952), (625, 1000, 650, 1040), (500, 1126, 500, 1062)):
        hand(p, cx, cy, tx, ty, 5, body=False)
        p.circle(cx, cy, 8, fill=INK, outline=(70, 72, 76), width=1)
        p.circle(cx, cy, 2.4, fill=(120, 122, 126))
    hand(p, 500, 1000, 384, 925, 11)
    hand(p, 500, 1000, 672, 872, 10)
    # segundero central del cronógrafo, con contrapeso
    sx, sy = np.sin(np.radians(262)), -np.cos(np.radians(262))
    p.line(500 - sx * 62, 1000 - sy * 62, 500 + sx * 222, 1000 + sy * 222, 2.6, INK)
    p.line(500 - sx * 62, 1000 - sy * 62, 500 - sx * 22, 1000 - sy * 22, 7, INK)
    p.circle(500 + sx * 150, 1000 + sy * 150, 7.5, fill=(246, 247, 244), outline=INK, width=2.2)
    p.circle(500, 1000, 19, fill=INK, outline=(74, 76, 80), width=1.5)
    p.circle(500, 1000, 11, fill=(38, 39, 42), outline=(96, 98, 102), width=1)
    p.circle(500, 1000, 3.4, fill=(150, 152, 156))
    save(name, p.done(o), wa)

# skeleton con romanos en otros colores: mismo puente y movimiento, cambian números, letras y manecillas
c, a = load("dial-santos-07")
L = lum(c)
spread = c.max(-1) - c.min(-1)
frame = (XX > 254) & (XX < 746) & (YY > 760) & (YY < 1254)
light = (L > 190) & (spread < 30) & frame
disk = np.hypot(*np.mgrid[-5:6, -5:6]) <= 5
thick = ndi.binary_opening(light, structure=disk)
# trazos finos de X, XI, XII y VI: solo en su zona, para no pintar brillos del movimiento
thin = np.zeros_like(light)
for x0, x1, y0, y1 in ((254, 412, 944, 1022), (425, 572, 760, 925), (490, 535, 1090, 1254),
                       (405, 455, 845, 905), (406, 442, 1160, 1207), (436, 516, 1064, 1106)):
    thin[y0:y1, x0:x1] = light[y0:y1, x0:x1]
# huecos por donde se ve el fondo, a la izquierda: blanco puro, no son números
holes = np.zeros_like(light)
for x0, x1, y0, y1 in ((302, 366, 915, 962), (270, 322, 938, 996), (288, 340, 1000, 1024), (274, 342, 1038, 1116)):
    holes[y0:y1, x0:x1] = L[y0:y1, x0:x1] > 249.5
holes = ndi.binary_dilation(ndi.binary_opening(holes, iterations=2), iterations=3)
holes &= (YY > 882 + (XX - 252) * 0.552) | (YY > 965)  # sin comerse el número de arriba
sel = (thick | thin) & ~holes
lab, n = ndi.label(sel)
sizes = ndi.sum(sel, lab, range(n + 1))
keep = sizes > 260
keep[0] = False
for i in range(1, n + 1):  # triángulos de las esquinas: son fondo
    cy, cx = ndi.center_of_mass(lab == i) if keep[i] else (1000, 500)
    if abs(cx - 500) > 165 and abs(cy - 1000) > 165:
        keep[i] = False
bars = ndi.binary_dilation(keep[lab], iterations=2) & frame & ~holes
bridge = np.clip((L - 135) / 75, 0, 1) * soft(bars, 0.6) * np.clip((44 - spread) / 14, 0, 1)
handb = np.clip((c[..., 2] - c[..., 0] - 26) / 40, 0, 1)
handb = handb * ndi.binary_dilation(ndi.binary_opening(handb > 0.5, iterations=1), iterations=3) * (YY < 1090)
second = np.clip(4 - np.hypot(XX - 308 - 190 * np.clip((XX - 308) / 190, 0, 1), YY - 1074 + 69 * np.clip((XX - 308) / 190, 0, 1)), 0, 1)
handb = np.maximum(handb, second * np.clip((c[..., 2] - c[..., 0] - 14) / 30, 0, 1))
text = rrect(438, 919, 563, 946, 1) * np.clip((190 - L) / 110, 0, 1) * (1 - handb)
shade = np.clip(L / 246, 0, 1.03)[..., None]
for name, col, hcol, tcol in (("dial-santos-24", (34, 35, 38), (222, 225, 230), (205, 208, 213)),
                              ("dial-santos-25", (58, 214, 194), (26, 27, 30), (16, 120, 108)),
                              ("dial-santos-26", (232, 184, 150), (104, 58, 44), (40, 24, 18))):
    o = mix(c, np.array(col, np.float32) * shade, bridge)
    relief = np.clip(ndi.shift(bridge, (1.6, 1.6), order=1) - bridge, 0, 1)
    o = o * (1 - 0.35 * relief[..., None])
    if name.endswith("24"):  # filo claro para que lo negro se lea sobre el movimiento
        o = o + np.clip(bridge - ndi.shift(bridge, (1.2, 1.2), order=1), 0, 1)[..., None] * 70
    o = mix(o, np.broadcast_to(np.array(col, np.float32), o.shape), rrect(434, 921, 567, 946, 1) * (1 - handb))
    o = mix(o, np.broadcast_to(np.array(tcol, np.float32), o.shape), text)
    hl = np.clip(0.72 + (L - 70) / 160, 0.6, 1.2)[..., None]
    o = mix(o, np.array(hcol, np.float32) * hl, handb)
    save(name, o, a)

# correa de caucho negra: misma forma y tornillos del extensible negro, con superficie mate
c, a = load("strap-santos-16")
L = lum(c)
screw = np.zeros_like(L)
for sx, sy in ((119, 80), (384, 80), (110, 150), (394, 150), (99, 242), (404, 242), (97, 334), (405, 334),
               (97, 1321), (403, 1321), (98, 1430), (399, 1430), (108, 1541), (394, 1541), (117, 1629), (386, 1629)):
    cx, cy = 280 + sx / 1.1364, 300 + (sy - 18) / 1.1364
    screw = np.maximum(screw, np.clip((1 - np.hypot((XX - cx) / 25, (YY - cy) / (17 if sy < 700 else 20))) * 12, 0, 1))
wgt = ((a > 40) & (screw < 0.01)).astype(np.float32)
matte = ndi.gaussian_filter(L * wgt, (1.2, 45)) / np.maximum(ndi.gaussian_filter(wgt, (1.2, 45)), 0.02)
matte = ndi.gaussian_filter(np.interp(matte, [0, 25, 60, 110, 255], [8, 31, 57, 74, 96]), (3, 0))
grain = ndi.gaussian_filter(np.random.default_rng(11).normal(0, 1, L.shape), 0.9)
matte = matte + grain / grain.std() * 2.4 * np.clip(matte / 40, 0.2, 1)
side = np.clip(np.minimum(XX - 296, 705 - XX) / 26, 0, 1)
matte = matte * (0.72 + 0.28 * side)
save("strap-santos-21", mix(np.dstack([matte, matte, matte + 1.5]), c, screw), a)
