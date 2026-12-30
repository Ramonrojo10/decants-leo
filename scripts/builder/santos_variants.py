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


def pushers(src, dst, stops):
    """Caja de cronógrafo: la misma caja con pulsadores a las 2 y a las 4, detrás de la caja."""
    c, a = load(src)
    lay = np.zeros((2000, 1000, 4), np.float32)
    for y0, y1, tilt in ((792, 872, 0.12), (1128, 1208, -0.12)):
        xl, xr = 850.0, 934.0
        x = XX
        y = YY + tilt * (x - 890) * -1
        r = 9
        dx = np.maximum(np.maximum(xl + r - x, x - (xr - r)), 0)
        dy = np.maximum(np.maximum(y0 + r - y, y - (y1 - r)), 0)
        m = np.clip(r + 0.5 - np.hypot(dx, dy), 0, 1)
        t = (y - y0) / (y1 - y0)
        L = 95 + 125 * np.exp(-(((t - 0.3) / 0.2) ** 2)) - 55 * np.clip(t - 0.62, 0, 1) * 2
        L = np.where(x > xr - 11, L * 0.72, L)
        L = np.where(np.abs(x - (xr - 12)) < 1.5, 35, L)
        L = L * np.clip(np.minimum(np.minimum(y - y0, y1 - y), xr - x) / 4, 0.35, 1)
        col = gmap(L, stops)
        lay[..., :3] = lay[..., :3] * (1 - m[..., None]) + col * m[..., None]
        lay[..., 3] = np.maximum(lay[..., 3], m * 255)
    af, ab = a / 255, lay[..., 3] / 255
    out = af + ab * (1 - af)
    rgb = (c * af[..., None] + lay[..., :3] * (ab * (1 - af))[..., None]) / np.maximum(out, 1e-4)[..., None]
    save(dst, rgb, out * 255)


STEEL = [(0, (8, 9, 10)), (255, (245, 247, 249))]
PVD = [(0, (4, 4, 5)), (255, (108, 110, 114))]
pushers("case-santos-16", "case-santos-20", PVD)
pushers("case-santos-12", "case-santos-21", GOLD)
pushers("case-santos-05", "case-santos-22", STEEL)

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

# cronógrafos plateados, tres subesferas
bhat = ndi.grey_closing(wl, size=(41, 41)) - wl
numerals = np.clip((bhat - 50) / 90, 0, 1) * (1 - rrect(332, 832, 668, 1169, 6)) * rrect(255, 765, 744, 1246, 30)
numerals[:832, :302] = 0  # viñeta de la esquina
lab, n = ndi.label(numerals > 0.3)
sizes = ndi.sum(numerals > 0.3, lab, range(n + 1))
numerals = numerals * ndi.binary_dilation(sizes[lab] > 160, iterations=2)
logo = np.clip((215 - wl) / 110, 0, 1) * rrect(428, 878, 572, 916, 2)


def hand(p, x, y, half, tail=0):
    """Manecilla azul con filo claro, del centro (500,1000) hacia (x,y)."""
    n = np.hypot(x - 500, y - 1000)
    ux, uy = (x - 500) / n, (y - 1000) / n
    q = lambda d, o: p.p(500 + ux * d - uy * o, 1000 + uy * d + ux * o)
    for off, col in (((2.5, 3.5), (196, 199, 204)), ((0, 0), None)):
        sh = lambda pt: (pt[0] + off[0] * S, pt[1] + off[1] * S)
        a = [q(-tail, 0), q(6, half * 0.6), q(n - 16, half), q(n, 0)]
        b = [q(-tail, 0), q(6, -half * 0.6), q(n - 16, -half), q(n, 0)]
        p.d.polygon([sh(v) for v in a], fill=col or (17, 44, 84))
        p.d.polygon([sh(v) for v in b], fill=col or (40, 88, 140))


for name, ring in (("dial-santos-22", (120, 123, 128)), ("dial-santos-23", (196, 150, 62))):
    o = mix(clean, np.full_like(clean, 20), np.maximum(numerals, logo))
    p = Pen(o)
    for cx, cy, labels, ha in ((374, 1010, ("60", "20", "40"), 0.4), (626, 1010, ("24", "8", "16"), 2.3),
                               (500, 1134, ("60", "20", "40"), 5.2)):
        p.circle(cx, cy, 63, fill=(238, 239, 241), outline=ring, width=4)
        for r in range(12, 56, 5):
            p.circle(cx, cy, r, outline=(222, 224, 227), width=1)
        for k in range(24):
            t = k * np.pi / 12
            r0 = 47 if k % 2 == 0 else 51
            p.line(cx + r0 * np.sin(t), cy - r0 * np.cos(t), cx + 56 * np.sin(t), cy - 56 * np.cos(t), 1.6, (25, 26, 30))
        for k, t in enumerate(labels):
            an = k * 2 * np.pi / 3
            p.text(cx + 35 * np.sin(an), cy - 35 * np.cos(an), t, 13, (25, 26, 30))
        p.line(cx - 12 * np.sin(ha), cy + 12 * np.cos(ha), cx + 43 * np.sin(ha), cy - 43 * np.cos(ha), 4, (24, 45, 86))
        p.circle(cx, cy, 6, fill=(24, 45, 86))
    hand(p, 375, 919, 7)
    hand(p, 682, 884, 6)
    p.line(533, 950, 367, 1207, 2.4, (24, 58, 104))
    p.line(531, 952, 512, 981, 7, (24, 58, 104))
    p.circle(500, 1000, 18, fill=(17, 40, 76), outline=(60, 108, 160), width=2)
    p.circle(500, 1000, 9, fill=(34, 78, 128), outline=(12, 28, 56), width=1.5)
    p.circle(500, 1000, 3, fill=(200, 208, 216))
    save(name, p.done(o), wa)
