"""Variantes GMT / Submariner creadas a partir de las capas propias de Leo (clase gmt).

Ids nuevos: gmt-12 en adelante (GMT) y sub-01 en adelante (Submariner). Sin fotos de terceros.
Uso: python3 scripts/builder/gmt_sub_variants.py
"""
from pathlib import Path
import shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

D = Path(__file__).resolve().parents[2] / "public/builder/leo/gmt"
SANS = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
YY, XX = np.mgrid[0:2000, 0:1000].astype(np.float32)
RAD = np.hypot(XX - 500, YY - 1000)
ANG = np.degrees(np.arctan2(XX - 500, 1000 - YY)) % 360  # 0 = las 12
S = 4


def load(n):
    a = np.array(Image.open(D / f"{n}.webp").convert("RGBA")).astype(np.float32)
    return a[..., :3], a[..., 3]


def save(n, rgb, a):
    Image.fromarray(np.dstack([np.clip(rgb, 0, 255), np.clip(a, 0, 255)]).astype(np.uint8)).save(D / f"{n}.webp", quality=90, method=6)


def lum(c):
    return c @ np.array([0.299, 0.587, 0.114], np.float32)


def gmap(L, stops):
    xs = [s[0] for s in stops]
    return np.dstack([np.interp(L, xs, [s[1][i] for s in stops]) for i in range(3)]).astype(np.float32)


def mix(a, b, m):
    return a * (1 - m[..., None]) + b * m[..., None]


def soft(m, s=0.8):
    return ndi.gaussian_filter(m.astype(np.float32), s)


def solid(c):
    return np.broadcast_to(np.array(c, np.float32), (2000, 1000, 3))


def capsule(x0, y0, x1, y1, r):
    t = np.clip(((XX - x0) * (x1 - x0) + (YY - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2), 0, 1)
    return np.clip(r + 0.5 - np.hypot(XX - x0 - t * (x1 - x0), YY - y0 - t * (y1 - y0)), 0, 1)


def disc(x, y, r):
    return np.clip(r + 0.5 - np.hypot(XX - x, YY - y), 0, 1)


def rect(x0, y0, x1, y1):
    return ((XX >= x0) & (XX <= x1) & (YY >= y0) & (YY <= y1)).astype(np.float32)


GOLD = [(0, (20, 12, 3)), (60, (98, 69, 24)), (130, (186, 146, 72)), (195, (232, 200, 126)), (255, (255, 246, 214))]
ROSE = [(0, (24, 13, 6)), (60, (104, 66, 38)), (130, (190, 138, 96)), (195, (233, 194, 154)), (255, (255, 242, 228))]
STEEL = [(0, (4, 5, 6)), (255, (252, 252, 253))]
PVD = [(0, (3, 3, 4)), (120, (30, 31, 33)), (200, (56, 57, 60)), (255, (112, 114, 118))]

# ---------- cajas ----------
c, a = load("case-gmt-02")
save("case-gmt-12", gmap(lum(c), GOLD), a)
save("case-gmt-14", gmap(lum(c), PVD), a)
c7, a7 = load("case-gmt-07")
warm = np.clip((c7[..., 0] - c7[..., 2] - 22) / 30, 0, 1)
save("case-gmt-13", mix(c7, gmap(lum(c7), GOLD), soft(warm)), a7)
for n, src in (("12", "02"), ("13", "07"), ("14", "02")):
    shutil.copy(D / f"shadowbezel-gmt-{src}.webp", D / f"shadowbezel-gmt-{n}.webp")

# ---------- extensibles ----------
oy, oa = load("bracelet-gmt-08")
save("bracelet-gmt-12", gmap(lum(oy), GOLD), oa)
mid = soft((XX > 413.5) & (XX < 591.5), 0.6)
save("bracelet-gmt-13", mix(oy, gmap(lum(oy), GOLD), mid), oa)
save("bracelet-gmt-14", mix(oy, gmap(lum(oy), ROSE), mid), oa)
save("bracelet-gmt-15", gmap(lum(oy), PVD), oa)
ju, ja = load("bracelet-gmt-02")
save("bracelet-gmt-16", gmap(lum(ju), GOLD), ja)
save("bracelet-gmt-17", gmap(lum(ju), ROSE), ja)
# caucho: silueta del Oyster, sin eslabones
ra = np.where((XX > 293) & (XX < 707), oa, 0)
xc = np.clip(np.abs(XX - 500) / 205, 0, 1)
shade = 50 - 20 * xc ** 3 + 7 * np.exp(-(((XX - 455) / 60) ** 2))
fall = np.interp(YY, [600, 700, 1300, 1420, 1600], [0.95, 1.12, 0.8, 1.1, 0.8])
rub = shade * fall
for gx in (412, 588):  # canales laterales
    rub = rub * (1 - 0.55 * np.exp(-(((XX - gx) / 2.4) ** 2))) + 12 * np.exp(-(((XX - gx - 4.5) / 1.8) ** 2))
gr = soft(np.random.default_rng(4).normal(0, 1, rub.shape), 0.8)
rub = rub + gr / gr.std() * 1.8
save("bracelet-gmt-18", np.dstack([rub, rub, rub + 1.5]), ra)

# ---------- biseles ----------
B2, BA2 = load("bezel-gmt-02")
R_IN, R_OUT = 317.0, 391.0
sat = np.clip((B2[..., 0] - B2[..., 2] - 28) / 40, 0, 1) * (RAD < 394)
L2 = lum(B2)
na, nr = 1440, 90
ta, tr = np.meshgrid(np.arange(na) * 2 * np.pi / na, np.arange(nr) + 310, indexing="ij")
px, py = 500 + tr * np.sin(ta), 1000 - tr * np.cos(ta)
w = ndi.minimum_filter((sat > 0.85).astype(np.float32), 3)
pl, pw = (ndi.map_coordinates(q, [py, px], order=1) for q in (L2 * w, w))
g = ((18, 14), ("wrap", "nearest"))
pol = ndi.gaussian_filter(pl, g[0], mode=g[1]) / np.maximum(ndi.gaussian_filter(pw, g[0], mode=g[1]), 1e-3)
gloss = ndi.map_coordinates(np.vstack([pol, pol[:1]]), [np.radians(ANG) / (2 * np.pi) * na, np.clip(RAD - 310, 0, nr - 1)], order=1)
gloss = gloss / np.median(gloss[(RAD > 325) & (RAD < 385)])
ring = np.clip(RAD - R_IN + 0.5, 0, 1) * np.clip(R_OUT - RAD + 0.5, 0, 1)
ringw = np.clip((RAD - R_IN + 6) / 2, 0, 1) * np.clip((394 - RAD) / 2, 0, 1)

DIG = {
    "0": [[(0, 0), (1, 0), (1, 1), (0, 1), (0, 0), (1, 0)]],
    "1": [[(0.12, 0), (0.62, 0), (0.62, 1)]],
    "2": [[(0, 0), (1, 0), (1, 0.5), (0, 0.5), (0, 1), (1, 1)]],
    "3": [[(0, 0), (1, 0), (1, 1), (0, 1)], [(0.18, 0.5), (1, 0.5)]],
    "4": [[(0.62, 0), (0, 0.66), (1, 0.66)], [(0.72, 0.34), (0.72, 1)]],
    "5": [[(1, 0), (0, 0), (0, 0.45), (1, 0.45), (1, 1), (0, 1)]],
}


def number(txt, w_=34, h_=43, st=12, gap=18):
    im = Image.new("L", (150 * S, 90 * S), 0)
    d = ImageDraw.Draw(im)
    widths = [w_ * (0.62 if ch == "1" else 1) for ch in txt]
    x = 75 - (sum(widths) + gap * (len(txt) - 1)) / 2
    for ch, cw in zip(txt, widths):
        for path in DIG[ch]:
            pts = [((x + p[0] * w_) * S, (45 - h_ / 2 + p[1] * h_) * S) for p in path]
            d.line(pts, fill=255, width=int(st * S), joint="curve")
            for q in pts:
                r = st * S / 2
                d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=255)
        x += cw + gap
    return im


def dive_marks():
    """Marcas del bisel de 60 minutos: triángulo, minutos hasta el 15, barras y decenas."""
    n = 840 * S
    big = Image.new("L", (n, n), 0)

    def put(cell, deg, r):
        t = np.radians(deg)
        cr = cell.rotate(-deg, Image.BICUBIC, expand=True)
        ox, oy_ = (420 + r * np.sin(t)) * S, (420 - r * np.cos(t)) * S
        big.paste(255, (int(ox - cr.width / 2), int(oy_ - cr.height / 2)), cr)

    for m in range(1, 60):
        if m % 10 == 0:
            put(number(str(m)), m * 6, 354)
        elif m % 5 == 0 or (m < 15 and m not in (9, 11)):
            bar = m % 5 == 0
            cell = Image.new("L", (30 * S, 80 * S), 0)
            ww, hh = (5.5, 21) if bar else (2.2, 13)
            ImageDraw.Draw(cell).rounded_rectangle([(15 - ww) * S, (40 - hh) * S, (15 + ww) * S, (40 + hh) * S], 1.5 * S, fill=255)
            put(cell, m * 6, 354 if bar else 362)
    d = ImageDraw.Draw(big)
    d.polygon([((420 - 38) * S, (420 - 382) * S), ((420 + 38) * S, (420 - 382) * S), (420 * S, (420 - 328) * S)], fill=255)
    out = np.zeros((2000, 1000), np.float32)
    out[580:1420, 80:920] = np.array(big.resize((840, 840), Image.LANCZOS)) / 255.0
    return out


MARKS = dive_marks()
PIP = disc(500, 638, 10.5)


def bezel(name, insert, marks, edge_src="bezel-gmt-02", edge=None, matte=False, m=MARKS, pip=True, relief=1.0):
    e, ea = load(edge_src)
    base = gmap(lum(e), edge) if edge else gmap(lum(e), STEEL) if edge_src == "bezel-gmt-02" else e
    v = 1 + (np.clip(gloss, 0.3, 2.2) - 1) * 0.42
    if matte:
        v = 1 + (v - 1) * 0.35
        gn = soft(np.random.default_rng(9).normal(0, 1, v.shape), 0.7)
        v = v + gn / gn.std() * 0.022
    ins = gmap(v * 100, [(30, tuple(k * 0.42 for k in insert)), (100, insert), (210, tuple(k + (255 - k) * 0.42 for k in insert))])
    ins = ins * (1 - 0.45 * np.exp(-(((RAD - R_IN - 1) / 3) ** 2)) - 0.55 * np.exp(-(((RAD - R_OUT + 1) / 2.6) ** 2)))[..., None]
    if matte:  # números en relieve pulido
        hi = np.clip(m - ndi.shift(m, (2, 2), order=1), 0, 1)
        lo = np.clip(m - ndi.shift(m, (-2, -2), order=1), 0, 1)
        face = gmap(np.clip(v * 100 + 18 * np.sin(np.radians(ANG * 3)), 0, 255), [(60, tuple(k * 0.7 for k in marks)), (100, marks), (160, tuple(min(255, k * 1.35) for k in marks))])
        face = face + (hi[..., None] * 70 - lo[..., None] * 60) * relief
        ins = ins * (1 - 0.5 * soft(ndi.shift(m, (3, 2), order=1), 1.6))[..., None]
        ins = mix(ins, face, m)
    else:
        ins = mix(ins, solid(marks) * np.clip(0.86 + 0.14 * v, 0.8, 1.06)[..., None], m)
    if pip:
        ins = mix(ins, solid((120, 122, 124)), disc(500, 638, 12.5))
        ins = mix(ins, solid((236, 246, 232)), PIP)
    save(name, mix(base, ins, ringw), ea)


WHITE = (244, 245, 246)
GN = (226, 190, 112)
bezel("bezel-sub-01", (22, 22, 24), WHITE)
bezel("bezel-sub-02", (22, 62, 168), WHITE)
bezel("bezel-sub-03", (18, 92, 66), WHITE)
bezel("bezel-sub-04", (22, 22, 24), GN, "bezel-gmt-01")
bezel("bezel-sub-05", (22, 58, 158), GN, "bezel-gmt-01")
bezel("bezel-sub-06", (168, 171, 175), (205, 208, 212), matte=True, pip=False)
bezel("bezel-sub-07", (34, 34, 36), (52, 53, 56), matte=True, pip=False)
bezel("bezel-sub-08", (34, 34, 36), (52, 53, 56), "bezel-gmt-01", matte=True, pip=False)
bezel("bezel-sub-09", (34, 34, 36), (52, 53, 56), "bezel-gmt-05", matte=True, pip=False)
bezel("bezel-sub-10", (34, 34, 36), (52, 53, 56), edge=PVD, matte=True, pip=False)
bezel("bezel-sub-11", (196, 134, 104), (232, 178, 148), "bezel-gmt-05", matte=True, pip=False)

# GMT de 24 horas
top = np.clip((1000 - YY) + 0.5, 0, 1)
blk = gmap(np.clip(L2 * 0.62 - 12, 0, 255), [(0, (4, 4, 6)), (60, (26, 26, 29)), (140, (120, 122, 128)), (255, (220, 222, 226))])
save("bezel-gmt-12", mix(B2, blk, sat * top), BA2)  # Coke negro y rojo
b1, ba1 = load("bezel-gmt-01")
wm = np.clip((b1[..., 0] - b1[..., 2] - 20) / 30, 0, 1)
save("bezel-gmt-13", mix(b1, gmap(lum(b1), ROSE), soft(wm, 0.6)), ba1)  # negro y gris, oro rosa
inside = np.clip((394 - RAD) / 2, 0, 1)
white_m = np.clip((L2 - 150) / 70, 0, 1) * (1 - sat) * ring * (RAD < 388) * (RAD > 321)
br = ndi.gaussian_filter1d(np.random.default_rng(2).normal(0, 1, 5760), 2, mode="wrap")
sv = 176 + 30 * np.cos(np.radians(2 * ANG - 60)) + 5 * np.interp(ANG, np.arange(5760) / 16, br / br.std())
sv = sv * (1 - 0.4 * np.exp(-(((RAD - R_OUT + 1) / 2.6) ** 2)) - 0.3 * np.exp(-(((RAD - R_IN - 1) / 3) ** 2)))
save("bezel-gmt-14", mix(gmap(L2, STEEL), mix(np.dstack([sv, sv, sv + 2]), solid((20, 20, 22)), white_m), inside), BA2)  # acero 24 h

# negro mate 24 h: fondo gris mate y números negros en relieve (con borde de acero y con borde PVD)
mate24 = dict(matte=True, m=white_m, pip=False, relief=0.55)
bezel("bezel-gmt-16", (72, 73, 76), (17, 17, 19), **mate24)
bezel("bezel-gmt-17", (72, 73, 76), (17, 17, 19), edge=PVD, **mate24)

# ---------- carátulas ----------
M, MA = load("dial-gmt-11")
L = lum(M)
green = np.clip((M[..., 1] - M[..., 0] - 18) / 25, 0, 1)
FACE = np.clip((281 - RAD) / 2, 0, 1)
crop = (slice(690, 1310), slice(190, 810))
bgL = np.zeros_like(L)
dark = ((ndi.maximum_filter(L, 7) < 72) & (RAD < 279)).astype(np.float32)[crop]
bgL[crop] = ndi.gaussian_filter(L[crop] * dark, 16) / np.maximum(ndi.gaussian_filter(dark, 16), 1e-3)
secH = np.maximum.reduce([capsule(500, 1000, 310, 1174, 4.5), disc(390, 1099.5, 18), capsule(500, 1000, 567, 942, 4.5), disc(567.5, 941.5, 13.5)])
hub = disc(500, 1003, 33)
hourH = np.maximum(capsule(500, 1000, 372, 926, 17), disc(414, 951, 33))
hourH = np.maximum(hourH, capsule(414, 951, 361, 922, 13))
minH = capsule(500, 1000, 700, 896, 19)
minH = np.maximum(minH, capsule(690, 901, 719, 886, 9))
HANDS = np.maximum.reduce([secH, hub, hourH, minH])
fa = np.clip((L - bgL - 9) / 55, 0, 1)
fa_g = fa.copy()  # con aguja GMT
px_ = M.copy()

# sin aguja GMT: se borra y el marcador de las 4 se copia del de las 8
gm = np.maximum(capsule(512, 1008, 680, 1108, 13), disc(690, 1114, 42)) * (1 - np.maximum.reduce([secH, hourH, minH, disc(500, 1003, 31)]))
mir_c, mir_a = M[:, ::-1], fa[:, ::-1]
mir_c, mir_a = ndi.shift(mir_c, (0, 1, 0), order=1), ndi.shift(mir_a, (0, 1), order=1)
near = disc(696, 1117, 37)
fa = fa * (1 - (gm > 0))
fa = np.where(near > 0, mir_a, fa)
px_ = np.where(near[..., None] > 0, mir_c, px_)
fa = fa * (1 - np.clip(green * (1 - near) * 2, 0, 1))
grn = green * hub  # restos verdes en el centro
px_ = mix(px_, np.dstack([L, L, L]), grn)
# textos: se quitan las dos líneas y el bloque de abajo, respetando las manecillas
_im = Image.new("L", (4000, 8000), 0)
_d = ImageDraw.Draw(_im)
for poly in ([(360, 922), (394, 929), (383, 956)], [(530, 983), (672, 890), (721, 878), (686, 912), (547, 997), (520, 1000)]):
    _d.polygon([(x * 4, y * 4) for x, y in poly], fill=255)
tight = np.array(_im.resize((1000, 2000), Image.LANCZOS)) / 255.0
tight = np.maximum.reduce([tight, disc(413.5, 951.5, 28), capsule(567.5, 941.5, 520, 982, 3.5), disc(567.5, 941.5, 12.5)])
txt_top = rect(366, 917, 632, 941) * (tight < 0.6)
txt_low = rect(398, 1084, 604, 1150) * (secH < 0.05)
fa_t = fa * (1 - txt_top) * (1 - txt_low) * (1 - rect(527, 999, 552, 1026) * (minH < 0.05) * (RAD > 28))
LENS = np.clip((1.0 - np.maximum(np.abs(XX - 707.5) / 76, np.abs(YY - 1001) / 64)) * 40, 0, 1)
LENS = LENS * np.clip((1.18 - np.hypot((XX - 707.5) / 76, (YY - 1001) / 64)) * 20, 0, 1)
DATE = rect(655, 974, 756, 1046)
SEIKO = rect(414, 872, 586, 912)

rays = ndi.gaussian_filter1d(np.random.default_rng(6).normal(0, 1, 2880), 1.8, mode="wrap")
sun = 1 + 0.26 * np.cos(np.radians(2 * ANG - 50)) + 0.03 * np.interp(ANG, np.arange(2880) / 8, rays / rays.std()) * np.clip(RAD / 90, 0, 1)
sun = sun * np.interp(RAD, [0, 180, 285], [1.12, 1.0, 0.7])


def paint(mid, k=1.0):
    v = 1 + (sun - 1) * k
    return gmap(v * 100, [(40, tuple(q * 0.4 for q in mid)), (100, mid), (170, tuple(q + (255 - q) * 0.38 for q in mid))])


def label(rgb, lines, color):
    im = Image.new("L", (300 * S, 100 * S), 0)
    d = ImageDraw.Draw(im)
    for txt, y, z in lines:
        d.text((150 * S, y * S), txt, font=ImageFont.truetype(SANS, int(z * S)), fill=255, anchor="mm")
    m = np.zeros_like(L)
    m[1075:1175, 350:650] = np.array(im.resize((300, 100), Image.LANCZOS)) / 255.0
    return mix(rgb, solid(color), m * (1 - secH))


def dial(name, bg, metal=None, second=None, text=(240, 241, 242)):
    shadow = np.clip((L + 6) / np.maximum(bgL + 2, 1), 0.35, 1)
    shadow = np.where((gm > 0) | (near > 0) | (rect(362, 868, 640, 944) * (tight < 0.02) > 0) | (rect(394, 1080, 608, 1154) > 0), 1, shadow)
    shadow = soft(shadow, 0.8)
    face = bg * shadow[..., None]
    fc = px_
    Lp = lum(px_)
    if metal:
        ringm = 1 - np.clip((Lp - 206) / 26, 0, 1)
        only = np.where((RAD > 255) & (HANDS < 0.05), 0, 1) * (1 - LENS)
        fc = mix(fc, gmap(Lp, metal), ringm * only)
    if second:
        keep = np.clip((Lp - 60) / 60, 0, 1)
        fc = mix(fc, solid(second) * np.clip(Lp / 190, 0.45, 1.15)[..., None], secH * keep * (1 - disc(390, 1099.5, 12)) * (1 - disc(500, 1000, 17)))
    out = mix(face, fc, fa_t)
    out = label(out, [("AUTOMATIC", 18, 16.5), ("PROFESSIONAL", 38, 13), ("300m", 56, 13)], text)
    lens = np.clip(bg * 0.75 + M * 0.85, 0, 255)
    lens = mix(lens, M, np.maximum(DATE, np.clip((L - 150) / 60, 0, 1)))
    out = mix(out, lens, LENS)
    save(name, mix(M, out, FACE), MA)


BLACK = paint((17, 17, 19), 0.9)
dial("dial-sub-01", BLACK)
dial("dial-sub-02", paint((18, 50, 150)))
dial("dial-sub-03", paint((14, 78, 48)))
deg = np.interp(YY, [720, 900, 1080, 1290], [1.0, 0.72, 0.16, 0.0])
dial("dial-sub-04", mix(solid((9, 9, 12)), paint((20, 56, 170), 0.5), deg))
dial("dial-sub-05", paint((84, 86, 90)), second=(40, 190, 214))
dial("dial-sub-06", paint((20, 60, 172)), second=(222, 34, 40))
dial("dial-sub-07", paint((74, 40, 28)), ROSE)
dial("dial-sub-08", BLACK, GOLD)
dial("dial-sub-09", BLACK, ROSE)
dial("dial-sub-10", paint((18, 50, 150)), GOLD)

# GMT negra con detalles dorados: la de oro rosa con el tono cambiado
c5, a5 = load("dial-gmt-05")
wm5 = np.clip((c5[..., 0] - c5[..., 2] - 12) / 26, 0, 1)
save("dial-gmt-12", mix(c5, gmap(np.clip(lum(c5) * 1.04, 0, 255), GOLD), soft(wm5, 0.6)), a5)

# GMT blanca con aguja naranja
wb = 236 + 7 * np.cos(np.radians(2 * ANG - 50)) - RAD * 0.02
wbg = np.dstack([wb, wb, wb + 1]).astype(np.float32)
flat = np.clip((RAD - 252) * 1.0, 0, 1) * (HANDS < 0.05) + np.maximum(SEIKO, txt_low)
flat = np.clip(flat, 0, 1)
a2 = np.clip((L - bgL - 14) / 44, 0, 1) * (1 - LENS) * (1 - txt_top)
grow = soft(ndi.maximum_filter(a2 * (1 - flat), 3), 0.6)
lume = np.clip((L - 206) / 22, 0, 1)
inkm = mix(solid((24, 24, 26)), np.dstack([L, L, L]), lume)
sh = soft(ndi.shift(grow, (3, 2), order=1), 2.5) * 0.22
o = wbg * (1 - sh[..., None])
o = mix(o, inkm, grow)
o = mix(o, solid((22, 22, 24)), fa_g * flat * (1 - txt_top) * (1 - grow * (1 - flat)))
o = mix(o, solid((238, 112, 22)), np.clip(green * 1.3, 0, 1))
lz = mix(np.clip(wbg * np.interp(YY, [936, 960, 1050, 1066], [0.98, 0.9, 0.93, 1.02])[..., None], 0, 255), M, DATE)
lz = mix(lz, solid((150, 153, 158)), np.clip((L - 110) / 90, 0, 1) * (1 - DATE) * 0.55 * (np.hypot((XX - 707.5) / 76, (YY - 1001) / 64) > 0.86))
o = mix(o, lz, LENS)
save("dial-gmt-13", mix(M, o, FACE), MA)

# ---------- zurdo: corona a la izquierda y fecha a las 9 ----------
c, a = load("case-gmt-02")
save("case-gmt-15", c[:, ::-1], a[:, ::-1])
sb, sa = load("shadowbezel-gmt-02")
save("shadowbezel-gmt-15", sb[:, ::-1], sa[:, ::-1])
lens_m = soft(ndi.maximum_filter((LENS > 0.4).astype(np.float32), 3), 1.0)
for src, dst in (("dial-gmt-11", "dial-gmt-15"), ("dial-sub-01", "dial-sub-12")):
    c, a = load(src)
    lc = lum(c)
    gr = np.clip((c[..., 1] - c[..., 0] - 14) / 20, 0, 1)
    out = c.copy()
    # a las 3: el marcador y el minutero de las 9, en espejo
    right = soft(rect(626, 926, 786, 1076) * (gr < 0.2) * (minH < 0.05), 5) * (RAD < 283)
    out = mix(out, c[:, ::-1], right)
    # a las 9: se quita la barra y se pone la lupa con la fecha (trasladada, no en espejo)
    bgm = ndi.gaussian_filter(np.where((lc < 60)[..., None], c, 0), (12, 12, 0)) / np.maximum(ndi.gaussian_filter((lc < 60).astype(np.float32), 12), 1e-3)[..., None]
    out = mix(out, bgm, soft(rect(238, 986, 340, 1044), 1))
    moved = np.zeros_like(c)
    mm = np.zeros_like(lc)
    moved[:, 0:585] = c[:, 415:1000]
    mm[:, 0:585] = lens_m[:, 415:1000]
    top = np.maximum(tight, capsule(500, 1000, 413, 951, 14))
    out = mix(out, moved, mm * (1 - soft(top, 0.5)))
    save(dst, out, a)
