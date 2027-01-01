"""Variantes de la clase Day-Date creadas a partir de las capas propias de Leo.

La esfera azul (dial-dd-01) sirve de base: se separa el fondo azul de lo demás
(marcadores, manecillas, textos) y se vuelve a pintar. No usa fotos de terceros.
Uso: python3 scripts/builder/daydate_variants.py
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

D = Path(__file__).resolve().parents[2] / "public/builder/leo/daydate"
SERIF = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
YY, XX = np.mgrid[0:2000, 0:1000].astype(np.float32)
RAD = np.hypot(XX - 500, YY - 1000)
ANG = np.degrees(np.arctan2(XX - 500, 1000 - YY)) % 360  # 0 = las 12


def load(n):
    a = np.array(Image.open(D / f"{n}.webp").convert("RGBA")).astype(np.float32)
    return a[..., :3], a[..., 3]


def save(n, rgb, a):
    Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a]).astype(np.uint8)).save(D / f"{n}.webp", quality=91, method=6)


def lum(c):
    return c @ np.array([0.299, 0.587, 0.114], np.float32)


def gmap(L, stops):
    xs = [s[0] for s in stops]
    return np.dstack([np.interp(L, xs, [s[1][i] for s in stops]) for i in range(3)]).astype(np.float32)


def mix(a, b, m):
    return a * (1 - m[..., None]) + b * m[..., None]


def capsule(x0, y0, x1, y1, r):
    t = np.clip(((XX - x0) * (x1 - x0) + (YY - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2), 0, 1)
    return np.clip(r + 0.5 - np.hypot(XX - x0 - t * (x1 - x0), YY - y0 - t * (y1 - y0)), 0, 1)


GOLD = [(0, (30, 18, 4)), (70, (112, 76, 22)), (140, (188, 142, 60)), (200, (232, 196, 114)), (255, (255, 246, 214))]
ROSE = [(0, (30, 14, 8)), (70, (116, 66, 46)), (140, (196, 132, 104)), (200, (236, 184, 158)), (255, (255, 238, 226))]
STEEL = [(0, (6, 7, 8)), (255, (250, 251, 252))]

# ---------- extensible President oro amarillo: forma del President de acero, tono del Jubilee oro ----------
c, a = load("strap-dd-01")
GOLDM = [(0, (22, 13, 3)), (60, (96, 68, 24)), (130, (184, 145, 72)), (195, (232, 201, 130)), (255, (255, 246, 214))]
if __name__ == "__main__":
    save("strap-dd-09", gmap(lum(c), GOLDM), a)

# ---------- esferas ----------
base, alpha = load("dial-dd-01")
BL = lum(base)
chroma = (base[..., 2] - base[..., 0]) / np.maximum(base[..., 2], 30)
fg = np.clip(1 - (chroma - 0.10) / 0.40, 0, 1)  # 1 = no es fondo azul
lens = np.hypot((XX - 694) / 72, (YY - 1002) / 62) < 1
window = (RAD > 178) & (RAD < 252) & ((ANG < 25.5) | (ANG > 334.5)) & (YY < 833)
window = ndi.binary_closing(window & (fg > 0.5), iterations=8) & window
rim = np.clip((RAD - 279) / 3, 0, 1)

hands = np.maximum.reduce([capsule(535, 1035, 376, 911, 15), capsule(465, 1032, 690, 857, 14), capsule(511, 922, 466, 1248, 6),
                           np.clip(24 - RAD, 0, 1)])
bars = np.zeros_like(BL)
bar_of = {}
for h in (1, 2, 4, 5, 6, 7, 8, 9, 10, 11):
    t = np.radians(h * 30)
    ux, uy = np.sin(t), -np.cos(t)
    along = (XX - 500) * ux + (YY - 1000) * uy
    across = -(XX - 500) * uy + (YY - 1000) * ux
    bar_of[h] = ((along > 176) & (along < 254.5) & (np.abs(across) < 21)).astype(np.float32)

# fondo: solo la luz del cepillado, sin marcadores ni textos
wgt = (1 - np.clip(fg * 2.2, 0, 1)) * (RAD < 262) * ~lens * ~window
wgt = ndi.minimum_filter(wgt, 5)
na, nr = 1440, 300
ta, tr = np.meshgrid(np.arange(na) * 2 * np.pi / na, np.arange(nr), indexing="ij")
px, py = 500 + tr * np.sin(ta), 1000 - tr * np.cos(ta)
pl = ndi.map_coordinates(BL * wgt, [py, px], order=1)
pw = ndi.map_coordinates(wgt, [py, px], order=1)
s = (14, 12)
pol = ndi.gaussian_filter(pl, s, mode=("wrap", "nearest")) / np.maximum(ndi.gaussian_filter(pw, s, mode=("wrap", "nearest")), 1e-3)
low = ndi.gaussian_filter(pl, (60, 40), mode=("wrap", "nearest")) / np.maximum(ndi.gaussian_filter(pw, (60, 40), mode=("wrap", "nearest")), 1e-3)
ok = np.clip(ndi.gaussian_filter(pw, s, mode=("wrap", "nearest")) * 6, 0, 1)
pol = pol * ok + low * (1 - ok)
light = ndi.map_coordinates(np.vstack([pol, pol[:1]]), [np.radians(ANG) / (2 * np.pi) * na, np.minimum(RAD, nr - 1)], order=1)
light = light / np.median(light[RAD < 250])  # 1 = brillo medio
rays = ndi.gaussian_filter1d(np.random.default_rng(5).normal(0, 1, 2880), 1.6, mode="wrap")
light = light * (1 + 0.022 * np.interp(ANG, np.arange(2880) / 8, rays / rays.std()) * np.clip(RAD / 90, 0, 1))


def paint(dark, mid, hi, gamma=1.0):
    v = np.power(np.clip(light, 0.2, 2.4), gamma)
    v = v * np.interp(RAD, [0, 200, 285], [1.04, 1.0, 0.80])
    return gmap(v * 100, [(30, dark), (100, mid), (190, hi)])


S = 4


def appliques(kind, stops, bg):
    """Marcadores aplicados: 'roman' (pares en romanos, nones en barra) o 'baguette'."""
    n = 640 * S
    metal = Image.new("L", (n, n), 0)
    mask = Image.new("L", (n, n), 0)
    roman = {2: "II", 4: "IIII", 6: "VI", 8: "VIII", 10: "X"}
    for h in (1, 2, 4, 5, 6, 7, 8, 9, 10, 11):
        cell = Image.new("L", (130 * S, 100 * S), 0)
        tone = Image.new("L", cell.size, 0)
        d, e = ImageDraw.Draw(cell), ImageDraw.Draw(tone)
        cx, cy = 65 * S, 50 * S
        if kind == "roman" and h in roman:
            f = ImageFont.truetype(SERIF, 66 * S)
            g = Image.new("L", (400 * S, 100 * S), 0)
            ImageDraw.Draw(g).text((200 * S, 50 * S), roman[h], font=f, fill=255, anchor="mm")
            bb = g.getbbox()
            g = g.crop(bb)
            wd = {"II": 40, "IIII": 64, "VI": 52, "VIII": 74, "X": 44}[roman[h]] * S
            g = g.resize((wd, 52 * S), Image.LANCZOS)
            cell.paste(g, (cx - wd // 2, cy - 26 * S))
            m = np.array(cell).astype(np.float32) / 255
            edge = ndi.gaussian_filter(m, 1.6 * S)
            gx = np.gradient(edge, axis=1) * S * 3.2
            tn = np.clip(176 + 150 * gx * 2.2, 60, 255)
            tone = Image.fromarray((tn * (m > 0)).astype(np.uint8))
        else:
            w, l = (6.5, 27) if kind == "roman" else (10, 24)
            box = [cx - w * S, cy - l * S, cx + w * S, cy + l * S]
            d.rectangle(box, fill=255)
            if kind == "roman":
                e.rectangle(box, fill=150)
                e.rectangle([cx - w * S, cy - l * S, cx - 1.2 * S, cy + l * S], fill=236)
                e.rectangle([cx - 1.2 * S, cy - l * S, cx + 1.2 * S, cy + l * S], fill=205)
            else:  # piedra talla baguette con facetas
                q = 4 * S
                x0, y0, x1, y1 = box
                e.polygon([(x0, y0), (x1, y0), (x1 - q, y0 + q), (x0 + q, y0 + q)], fill=250)
                e.polygon([(x0, y0), (x0 + q, y0 + q), (x0 + q, y1 - q), (x0, y1)], fill=214)
                e.polygon([(x1, y0), (x1 - q, y0 + q), (x1 - q, y1 - q), (x1, y1)], fill=150)
                e.polygon([(x0, y1), (x1, y1), (x1 - q, y1 - q), (x0 + q, y1 - q)], fill=120)
                e.rectangle([x0 + q, y0 + q, x1 - q, y1 - q], fill=232)
                e.polygon([(x0 + q, y0 + 16 * S), (x1 - q, y0 + 9 * S), (x1 - q, y0 + 20 * S), (x0 + q, y0 + 28 * S)], fill=178)
                e.line([(x0 + q, cy + 6 * S), (x1 - q, cy + 1 * S)], fill=255, width=2 * S)
        rot = -h * 30 + (180 if h == 6 and kind == "roman" else 0)
        t = np.radians(h * 30)
        r = 222
        ox, oy = int((320 + r * np.sin(t)) * S), int((320 - r * np.cos(t)) * S)
        cr = cell.rotate(rot, Image.BICUBIC, expand=True)
        tr_ = tone.rotate(rot, Image.BICUBIC, expand=True)
        pos = (ox - cr.width // 2, oy - cr.height // 2)
        metal.paste(tr_, pos, cr)
        mask.paste(255, pos, cr)
    m = np.zeros_like(BL)
    v = np.zeros_like(BL)
    m[680:1320, 180:820] = np.array(mask.resize((640, 640), Image.LANCZOS)) / 255.0
    v[680:1320, 180:820] = np.array(metal.resize((640, 640), Image.LANCZOS)).astype(np.float32) / np.maximum(m[680:1320, 180:820], 0.05)
    sh = ndi.gaussian_filter(ndi.shift(m, (4, 3), order=1), 2.2) * 0.5
    out = bg * (1 - sh[..., None])
    return mix(out, gmap(np.clip(v, 0, 255), stops), m)


def dial(name, bg, metal, text=None, kind=None, stone=None):
    drop = np.zeros_like(BL)
    if kind:  # se quitan las barras originales
        for m in bar_of.values():
            drop = np.maximum(drop, m)
    keep = fg * (1 - drop * (1 - hands))
    out = appliques(kind, stone or metal, bg) if kind else bg
    # metal: gris medio toma el tono; el relleno luminoso queda claro
    body = gmap(np.clip(BL * 1.02, 0, 255), metal)
    lume = np.clip((BL - 206) / 22, 0, 1)
    body = mix(body, np.dstack([BL, BL, BL * 0.985]), lume)
    shadow = np.clip((78 - BL) / 60, 0, 1) * fg
    bars_or_hands = np.maximum(hands, np.maximum.reduce(list(bar_of.values())))
    logo = ((np.abs(XX - 500) < 72) & (YY > 836) & (YY < 868)).astype(np.float32)
    plain = np.dstack([BL] * 3) if text is None else np.broadcast_to(np.array(text, np.float32), base.shape)
    col = mix(plain, body, np.maximum(bars_or_hands, logo))
    col = mix(col, bg * 0.35, shadow * (1 - bars_or_hands))
    out = mix(out, col, keep)
    # ventana del día, lupa y borde: tal como son, quitando solo el tinte azul
    neutral = np.dstack([BL, BL, BL * 1.01])
    red = np.clip((base[..., 0] - base[..., 2] - 25) / 40, 0, 1)
    out = mix(out, mix(neutral, base, red), ndi.gaussian_filter(window.astype(np.float32), 0.8) * np.clip(fg * 1.6, 0, 1))
    lm = ndi.gaussian_filter(lens.astype(np.float32), 1)
    inside = mix(bg * np.clip(BL / 62, 0.5, 2.0)[..., None], neutral, np.clip(fg * 1.15, 0, 1))
    out = mix(out, inside, lm)
    edge = gmap(BL, metal)
    out = mix(out, mix(bg * 0.8, edge, np.clip(fg + 0.15, 0, 1)), rim)
    save(name, out, alpha)


GREEN = paint((18, 28, 18), (58, 78, 52), (150, 172, 138), 1.15)
OLIVE = paint((26, 32, 16), (74, 84, 48), (164, 172, 122), 1.1)
BLACK = paint((6, 6, 7), (19, 19, 21), (72, 72, 76), 1.1)
CHOC = paint((36, 14, 7), (104, 50, 30), (196, 122, 88), 1.05)
CHAMP = paint((128, 92, 38), (206, 166, 92), (250, 226, 166), 0.75)

if __name__ == "__main__":
    dial("dial-dd-09", GREEN, STEEL)
    dial("dial-dd-10", BLACK, GOLD)
    dial("dial-dd-11", OLIVE, ROSE, kind="roman")
    dial("dial-dd-12", CHOC, ROSE, kind="roman")
    dial("dial-dd-13", CHAMP, GOLD, text=(74, 48, 16), kind="roman")
    dial("dial-dd-14", CHOC, ROSE, kind="baguette", stone=STEEL)
