"""Clase Datejust / Oyster: cajas con su bisel (una sola pieza), esferas y extensibles hechos sobre las piezas propias de Leo.

Base: caja, manecillas, fecha y extensibles del Day-Date (misma forma de caja). Sin fotos de terceros.
Lienzo 1000 x 2000, centro de la esfera en 500,1000.
Uso: python3 scripts/builder/datejust_variants.py
"""
import glob
import shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
import daydate_variants as dd
from daydate_variants import ANG, BL, GOLD, GOLDM, RAD, ROSE, STEEL, XX, YY, alpha, base, capsule, fg, gmap, hands, lens, lum, mix, rim

LEO = dd.D.parent
OUT = LEO / "datejust"
S = 4
SANSB = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
SANS = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
SERIFB = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
DEJA = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def first(*pats):
    for p in pats:
        hit = sorted(glob.glob(f"/usr/share/fonts/**/{p}", recursive=True))
        if hit:
            return hit[0]
    return DEJA


ARAB = first("NotoNaskhArabic-Bold.ttf", "Amiri-Bold.ttf", "NotoKufiArabic-Bold.ttf")
HANDW = first("Caveat*.ttf", "PatrickHand*.ttf", "DancingScript*.ttf", "Pacifico*.ttf", "ComicRelief-Regular.ttf")


def load(n):
    a = np.array(Image.open(LEO / f"{n}.webp").convert("RGBA")).astype(np.float32)
    return a[..., :3], a[..., 3]


PIEZAS = {}  # cajas y biseles sueltos, solo para armar la caja completa


def save(n, rgb, a):
    if __name__ != "__main__" and n not in ("case-base-01",):
        return  # importado por daytona_variants.py: solo se usan las funciones
    if n.startswith(("case-base", "bezel")):
        PIEZAS[n] = np.array(rgb, np.float32), np.clip(a, 0, 255)[..., None] / 255
        return
    Image.fromarray(np.dstack([np.clip(rgb, 0, 255), np.clip(a, 0, 255)]).astype(np.uint8)).save(OUT / f"{n}.webp", quality=90, method=6)


def solid(c):
    return np.broadcast_to(np.array(c, np.float32), (2000, 1000, 3))


def soft(m, s=0.8):
    return ndi.gaussian_filter(np.asarray(m, np.float32), s)


METAL = {"acero": STEEL, "oro": GOLDM, "rosa": ROSE}

# ---------- cajas (sin bisel) y biseles ----------
c, a = load("daydate/case-dd-05")
Lc = lum(c)
body = a * np.clip((RAD - 338) / 2, 0, 1)
R0, R1 = 307.0, 366.5
u = np.clip((RAD - (R0 + R1) / 2) / ((R1 - R0) / 2), -1, 1)
dx, dy = (XX - 500) / np.maximum(RAD, 1), (YY - 1000) / np.maximum(RAD, 1)
nx, ny = np.sin(u * 1.15) * dx, np.sin(u * 1.15) * dy
v = -ny * 0.92 - nx * 0.38
dome = np.interp(v, [-1, -0.75, -0.5, -0.3, -0.1, 0.06, 0.22, 0.42, 0.66, 0.85, 1],
                 [44, 62, 150, 238, 226, 128, 84, 196, 252, 232, 150])
dome = ndi.gaussian_filter(dome, 1.5)
dome = dome * (1 - 0.55 * np.exp(-(((RAD - R1) / 3) ** 2)) - 0.5 * np.exp(-(((RAD - R0) / 2.5) ** 2)))
under = np.clip((367 - RAD) / 2, 0, 1)  # bajo el bisel la caja es lisa
crown = soft((XX > 861) & (np.abs(YY - 1000) < 78), 0.6)
for n_, m_, k_ in ((1, STEEL, None), (2, GOLDM, None), (3, ROSE, None), (4, STEEL, GOLDM), (5, STEEL, ROSE)):
    col = c if m_ is STEEL else gmap(Lc, m_)
    col = mix(col, gmap(dome * 0.72, m_), under)
    save(f"case-base-{n_:02d}", mix(col, gmap(Lc, k_), crown) if k_ else col, body)

ringA = a * np.clip((367 - RAD) / 1.5, 0, 1)
inner = np.clip((311 - RAD) / 3, 0, 1)  # cristal y rehaut: los de la caja
fl = {"acero": c, "oro": gmap(Lc, GOLDM), "rosa": gmap(Lc, ROSE)}
for i, k in enumerate(("acero", "oro", "rosa"), 1):
    save(f"bezel-dj-{i:02d}", mix(fl[k], c, inner * 0.75), ringA)

ringS = 255 * np.clip((R1 - RAD) + 0.5, 0, 1)
ringS = np.where(RAD < 312, np.minimum(ringS, np.maximum(a, 255 * (RAD > 300))), ringS)
for i, k in enumerate(("acero", "oro", "rosa"), 4):
    save(f"bezel-dj-{i:02d}", mix(gmap(dome, METAL[k]), c, inner), ringS)


def brilliant(size, seed):
    """Diamante redondo visto de frente, con facetas."""
    r = np.random.default_rng(seed)
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    h = size / 2
    d.ellipse([0, 0, size - 1, size - 1], fill=(196, 202, 212, 255))
    t0 = r.uniform(0, 0.4)
    P = lambda t, q: (h + h * q * np.cos(t), h + h * q * np.sin(t))
    for k in range(16):
        t = t0 + k * np.pi / 8
        g = int(r.choice([120, 150, 190, 225, 250, 255]))
        d.polygon([P(t, 0.98), P(t + np.pi / 8, 0.98), P(t + np.pi / 16, 0.56)], fill=(g, g, min(255, g + 6), 255))
    for k in range(8):
        t = t0 + k * np.pi / 4
        g = int(r.choice([150, 205, 240, 255]))
        d.polygon([P(t, 0.9), P(t + np.pi / 8, 0.52), P(t, 0.36), P(t - np.pi / 8, 0.52)], fill=(g, g, min(255, g + 5), 255))
    d.regular_polygon((h, h, h * 0.44), 8, rotation=float(np.degrees(t0)), fill=(236, 240, 246, 255))
    d.polygon([P(t0, 0.4), P(t0 + 1.1, 0.4), (h, h)], fill=(255, 255, 255, 255))
    d.polygon([P(t0 + 2.6, 0.4), P(t0 + 3.5, 0.4), (h, h)], fill=(176, 184, 196, 255))
    return im


def paste_rgba(rgb, big, box):
    im = np.array(big.resize((box[2] - box[0], box[3] - box[1]), Image.LANCZOS)).astype(np.float32)
    out = rgb.copy()
    m = im[..., 3:] / 255
    sl = (slice(box[1], box[3]), slice(box[0], box[2]))
    out[sl] = out[sl] * (1 - m) + im[..., :3] * m
    return out


N = 46
big = Image.new("RGBA", (760 * S, 760 * S), (0, 0, 0, 0))
for k in range(N):
    t = 2 * np.pi * k / N
    sz = int(41 * S)
    x, y = (380 + 337 * np.sin(t)) * S, (380 - 337 * np.cos(t)) * S
    ImageDraw.Draw(big).ellipse([x - sz / 2 - 5, y - sz / 2 - 2, x + sz / 2 + 7, y + sz / 2 + 10], fill=(20, 18, 16, 150))
    b = brilliant(sz, 100 + k)
    big.paste(b, (int(x - sz / 2), int(y - sz / 2)), b)
for i, k in enumerate(("acero", "oro", "rosa"), 7):
    flat = gmap(np.clip(dome * 0.8, 0, 255), METAL[k])
    save(f"bezel-dj-{i:02d}", mix(paste_rgba(flat, big, (120, 620, 880, 1380)), c, inner), ringS)

# El bisel es parte de la caja (no se cambia): cada caja sale ya con el suyo, del color que le toca.
for i, (k_, m_) in enumerate(((k_, m_) for k_ in range(1, 6) for m_ in range(3)) if __name__ == "__main__" else (), 1):
    (r0, a0), (r1, a1) = PIEZAS[f"case-base-{k_:02d}"], PIEZAS[f"bezel-dj-{m_ * 3 + (0, 1, 2, 1, 2)[k_ - 1] + 1:02d}"]
    a_ = a1 + a0 * (1 - a1)
    save(f"case-dj-{i:02d}", (r1 * a1 + r0 * a0 * (1 - a1)) / np.maximum(a_, 1e-4), 255 * a_[..., 0])

# ---------- extensibles ----------
for src, dst in (("dd-02", "01"), ("dd-07", "02"), ("dd-08", "03"), ("dd-01", "06"), ("dd-09", "07"), ("dd-03", "08")):
    shutil.copy(LEO / f"daydate/strap-{src}.webp", OUT / f"strap-dj-{dst}.webp")
ju, ja = load("daydate/strap-dd-02")
midj = soft((np.abs(XX - 500) < 69), 0.7)
save("strap-dj-04", mix(ju, gmap(lum(ju), GOLDM), midj), ja)
save("strap-dj-05", mix(ju, gmap(lum(ju), ROSE), midj), ja)
# Oyster: la mitad superior izquierda del Daytona (la más limpia), en espejo
oy, oa = load("daytona/strap-dt-02")
q = np.dstack([oy, oa])[:1000, :500]
top = np.concatenate([q, q[:, ::-1]], axis=1)
full = np.concatenate([top, top[::-1]], axis=0)
Lo = np.clip((lum(full[..., :3]) - 20) * 1.12, 0, 255)
Lo[1000:] *= 0.9
oa2 = full[..., 3]
mido = soft(np.abs(XX - 500) < 84, 0.7)
gaps = soft((np.abs(XX - 500) > 190) & (Lo < 70) & (np.abs(YY - 1000) > 330), 1)
for i, (out_, mid_) in enumerate(((STEEL, STEEL), (GOLDM, GOLDM), (ROSE, ROSE), (STEEL, GOLDM), (STEEL, ROSE)), 9):
    save(f"strap-dj-{i:02d}", mix(gmap(Lo, out_), gmap(Lo, mid_), mido), oa2)


def fit(name, sx, shift):
    """Ajusta una correa de Santos al ancho de las asas: escala en x y acerca las dos mitades a la caja."""
    im = Image.open(LEO / f"{name}.webp").convert("RGBA")
    w = int(1000 * sx)
    im = im.resize((w, 2000), Image.LANCZOS)
    out = Image.new("RGBA", (1000, 2000), (0, 0, 0, 0))
    out.paste(im.crop((0, 0, w, 1000 - shift)), ((1000 - w) // 2, shift))
    out.paste(im.crop((0, 1000 + shift, w, 2000)), ((1000 - w) // 2, 1000))
    ar = np.array(out).astype(np.float32)
    return ar[..., :3], ar[..., 3]


for i, src in ((14, "santos-15"), (15, "santos-12"), (16, "santos-09")):
    r_, a_ = fit(f"santos/strap-{src}", 0.925, 46)
    save(f"strap-dj-{i:02d}", r_, a_)
# caucho: liso con dos canales
half = np.interp(np.abs(YY - 1000), [0, 420, 560, 760], [192, 192, 183, 172])
inside = np.clip(half - np.abs(XX - 500) + 0.5, 0, 1)
far = np.abs(YY - 1000)
fade = np.interp(far, [300, 560, 680], [1, 1, 0])
xc = np.abs(XX - 500) / half
rb = (48 - 22 * np.clip(xc, 0, 1) ** 4 + 7 * np.exp(-(((XX - 455) / 55) ** 2))) * np.interp(far, [330, 430, 520, 700], [0.7, 1.05, 1.2, 0.8])
for gx in (-78, 78):
    rb = rb * (1 - 0.55 * np.exp(-(((XX - 500 - gx) / 2.3) ** 2))) + 11 * np.exp(-(((XX - 504 - gx) / 1.8) ** 2))
gn = soft(np.random.default_rng(4).normal(0, 1, rb.shape), 0.8)
rb = rb + gn / gn.std() * 1.7
save("strap-dj-17", np.dstack([rb, rb, rb + 1.5]), 255 * inside * fade * (far > 300))
if __name__ == "__main__":
    shutil.copy(LEO / "daydate/shadowdial.webp", OUT / "shadowdial.webp")

# ---------- esferas ----------
RING = [(r, 1000) for r in ()]
tail = np.maximum.reduce([capsule(535, 1035, 376, 911, 15), capsule(465, 1032, 690, 857, 14), capsule(511, 922, 499, 1008, 6), capsule(499, 1008, 466, 1246, 3.1), np.clip(24 - RAD, 0, 1)])
handA = np.clip(fg * 1.1, 0, 1) * np.minimum(hands, tail)
LENS = soft(lens, 1)
INK, PAPER = (20, 20, 22), (240, 241, 243)
rng = np.random.default_rng(21)
rays = ndi.gaussian_filter1d(np.random.default_rng(6).normal(0, 1, 2880), 1.8, mode="wrap")
rays = np.interp(ANG, np.arange(2880) / 8, rays / rays.std())


def sun(mid, k=1.0, edge=0.72):
    """Soleado: la luz gira con el ángulo."""
    w = 1 + k * (0.24 * np.cos(np.radians(2 * ANG - 50)) + 0.028 * rays * np.clip(RAD / 90, 0, 1))
    w = w * np.interp(RAD, [0, 180, 285], [1.1, 1.0, edge])
    return gmap(w * 100, [(40, tuple(x * 0.4 for x in mid)), (100, mid), (170, tuple(x + (255 - x) * 0.45 for x in mid))])


def flat(mid):
    return sun(mid, 0.12, 0.9)


def pleat(mid, depth=0.16):
    """Rayos plisados."""
    w = 1 + depth * np.sign(np.sin(np.radians(ANG * 60))) * np.clip((RAD - 20) / 60, 0, 1)
    return sun(mid, 0.8) * soft(w, 0.7)[..., None]


def radial(a_, b_, r0=60, r1=270):
    t = np.clip((RAD - r0) / (r1 - r0), 0, 1)
    return mix(sun(a_, 0.7, 1), solid(b_), t * t * (3 - 2 * t))


def aventurine():
    n = np.zeros((2000, 1000), np.float32)
    g = np.random.default_rng(3)
    for cnt, amp, sg in ((5200, 60, 0.6), (900, 260, 0.8), (160, 900, 1.1)):
        m = np.zeros_like(n)
        m[g.integers(715, 1285, cnt), g.integers(215, 785, cnt)] = g.uniform(0.3, 1, cnt) * amp * 3
        n += ndi.gaussian_filter(m, sg)
    b = sun((16, 20, 44), 0.5)
    return b + n[..., None] * np.array([0.75, 0.85, 1.1], np.float32)


def noise(scale, seed):
    w = ndi.gaussian_filter(np.random.default_rng(seed).normal(0, 1, (660, 660)), scale)
    o = np.zeros((2000, 1000), np.float32)
    o[670:1330, 170:830] = w / w.std()
    return o


def pearl():
    a_, b_ = noise(52, 1), noise(26, 2)
    t = np.clip(0.5 + 0.17 * np.sin(a_ * 1.2 + b_ * 0.8) + 0.05 * b_, 0, 1)
    k = gmap(t * 100, [(0, (70, 110, 150)), (35, (112, 158, 190)), (60, (150, 176, 206)), (80, (176, 170, 204)), (100, (196, 214, 222))])
    return k * (0.95 + 0.05 * b_)[..., None]


def moon():
    g = np.random.default_rng(12)
    hgt = noise(16, 5) * 2.4 + noise(4, 6) * 0.7 + noise(1.2, 7) * 0.28
    for _ in range(240):
        x, y = g.uniform(220, 780), g.uniform(720, 1280)
        r = min(64, 5.5 / g.uniform(0.045, 1) ** 0.85)
        d = np.hypot(XX - x, YY - y) / r
        hgt += r * 0.3 * (np.where(d < 1, np.maximum(d ** 4 - 1, -0.8), 0) + 0.34 * np.exp(-(((d - 1.02) / 0.16) ** 2)))
    gy, gx = np.gradient(hgt)
    L = 148 - (gx * 0.75 + gy * 0.75) * 52
    L = np.clip(ndi.gaussian_filter(L, 0.7), 40, 236)
    return np.dstack([L, L * 0.985, L * 0.955]).astype(np.float32)


def dunes():
    w = np.zeros((2000, 1000), np.float32)
    bend = noise(70, 9) * 13
    ph = (YY + bend + 16 * np.sin(XX / 95) + 9 * np.sin(XX / 41 + 1)) / 52
    f = ph - np.floor(ph)
    w = np.interp(f, [0, 0.06, 0.5, 0.92, 1], [0.70, 1.16, 1.03, 0.94, 0.70])
    return solid((214, 164, 110)) * soft(w, 1.2)[..., None] * (1 + 0.02 * noise(1, 10))[..., None]


def splatter():
    o = Image.new("RGB", (600 * S, 600 * S), (16, 16, 19))
    d = ImageDraw.Draw(o)
    g = np.random.default_rng(8)
    for _ in range(1100):
        x, y = g.uniform(0, 600, 2) * S
        r = min(7, 0.8 / g.uniform(0.09, 1) ** 0.9) * S
        col = (236, 238, 242) if g.random() > 0.08 else [(236, 190, 70), (210, 70, 130), (90, 120, 220)][g.integers(3)]
        d.ellipse([x - r, y - r, x + r, y + r], fill=tuple(col))
    out = np.array(solid((16, 16, 19)))
    out[700:1300, 200:800] = np.array(o.resize((600, 600), Image.LANCZOS)).astype(np.float32)
    return out


def leaves():
    o = Image.new("L", (600 * S, 600 * S), 90)
    d = ImageDraw.Draw(o)
    g = np.random.default_rng(14)
    for _ in range(26):
        x, y, t = g.uniform(0, 600) * S, g.uniform(0, 600) * S, g.uniform(0, 2 * np.pi)
        ln = g.uniform(190, 300) * S
        sh = int(g.choice([64, 76, 104, 118]))
        for s_ in np.linspace(0.08, 1, 17):
            px, py = x + np.cos(t) * ln * s_, y + np.sin(t) * ln * s_
            for sg in (-1, 1):
                tt = t + sg * 0.85
                l2 = ln * 0.34 * np.sin(np.pi * min(1, s_ * 0.9 + 0.08))
                qx, qy = px + np.cos(tt) * l2, py + np.sin(tt) * l2
                wx, wy = -np.sin(tt) * 5 * S, np.cos(tt) * 5 * S
                d.polygon([(px, py), ((px + qx) / 2 + wx, (py + qy) / 2 + wy), (qx, qy), ((px + qx) / 2 - wx, (py + qy) / 2 - wy)], fill=sh)
    m = np.full((2000, 1000), 90, np.float32)
    m[700:1300, 200:800] = np.array(o.resize((600, 600), Image.LANCZOS))
    return sun((26, 74, 104), 0.8) * (m / 90)[..., None]


def dots():
    """Círculos de colores al azar sobre azul claro."""
    o = Image.new("RGB", (600 * S, 600 * S), (132, 196, 222))
    d = ImageDraw.Draw(o)
    g = np.random.default_rng(31)
    pal = [(226, 62, 58), (240, 206, 78), (30, 92, 74), (236, 190, 216), (245, 245, 240), (238, 138, 52)]
    placed = []
    for r in [30] * 10 + [22] * 26 + [14] * 50 + [8] * 120:
        for _ in range(60):
            x, y = g.uniform(20, 580), g.uniform(20, 580)
            if all(np.hypot(x - a_, y - b_) > r + c_ + 3 for a_, b_, c_ in placed):
                placed.append((x, y, r))
                d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=pal[g.integers(len(pal))])
                break
    out = np.array(solid((132, 196, 222)))
    out[700:1300, 200:800] = np.array(o.resize((600, 600), Image.LANCZOS)).astype(np.float32)
    return out


class Layer:
    """Dibujo de marcadores: color y alfa a 4x sobre la zona 200..800, 700..1300."""

    def __init__(self):
        self.im = Image.new("RGBA", (600 * S, 600 * S), (0, 0, 0, 0))

    def cell(self, im, deg, r, turn=True, at=None):
        t = np.radians(deg)
        x, y = at or (300 + r * np.sin(t), 300 - r * np.cos(t))
        if turn:
            im = im.rotate(-deg, Image.BICUBIC, expand=True)
        self.im.alpha_composite(im, (int(x * S - im.width / 2), int(y * S - im.height / 2)))

    def onto(self, rgb, shadow=True):
        ar = np.array(self.im.resize((600, 600), Image.LANCZOS)).astype(np.float32)
        m = np.zeros((2000, 1000), np.float32)
        col = np.zeros((2000, 1000, 3), np.float32)
        m[700:1300, 200:800] = ar[..., 3] / 255
        col[700:1300, 200:800] = ar[..., :3]
        out = rgb
        if shadow:
            out = out * (1 - 0.42 * ndi.gaussian_filter(ndi.shift(m, (4, 3), order=1), 2.4))[..., None]
        return mix(out, col, m)


def tone(stops, g):
    return tuple(int(x) for x in gmap(np.array([[g]], np.float32), stops)[0, 0]) + (255,)


def bar(st, w=8, l=29, lume=True):
    im = Image.new("RGBA", (60 * S, 100 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, cy = 30 * S, 50 * S
    d.rectangle([cx - w * S, cy - l * S, cx + w * S, cy + l * S], fill=tone(st, 104))
    d.polygon([(cx - w * S, cy - l * S), (cx + w * S, cy - l * S), (cx, cy), (cx - w * S, cy + l * S)], fill=tone(st, 205))
    q = 3
    if lume:
        d.rectangle([cx - (w - q) * S, cy - (l - q) * S, cx + (w - q) * S, cy + (l - q) * S], fill=(240, 243, 238, 255))
    else:
        d.rectangle([cx - 1 * S, cy - l * S, cx + 1 * S, cy + l * S], fill=tone(st, 246))
    return im


def gem(st, seed):
    im = Image.new("RGBA", (60 * S, 60 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    h, w = 30 * S, 14 * S
    d.rounded_rectangle([h - w, h - w, h + w, h + w], 3 * S, fill=tone(st, 150))
    d.rounded_rectangle([h - w, h - w, h + w - 2 * S, h + w - 2 * S], 3 * S, fill=tone(st, 212))
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = h + sx * 11 * S, h + sy * 11 * S
            d.ellipse([x - 2.6 * S, y - 2.6 * S, x + 2.6 * S, y + 2.6 * S], fill=tone(st, 248))
    b = brilliant(23 * S, seed)
    im.alpha_composite(b, (h - b.width // 2, h - b.height // 2))
    return im


def glyph(txt, font, size, fill, width=None, height=None, metal=None, lume=False):
    """Texto como pieza: plano o con relieve metálico."""
    f = ImageFont.truetype(font, int(size * S))
    g = Image.new("L", (400 * S, 200 * S), 0)
    ImageDraw.Draw(g).text((200 * S, 100 * S), txt, font=f, fill=255, anchor="mm")
    g = g.crop(g.getbbox())
    if width:
        g = g.resize((int(width * S), int((height or g.height / S) * S)), Image.LANCZOS)
    pad = 8 * S
    G = Image.new("L", (g.width + pad * 2, g.height + pad * 2), 0)
    G.paste(g, (pad, pad))
    m = np.array(G).astype(np.float32) / 255
    if metal is None:
        rgb = np.broadcast_to(np.array(fill, np.float32), m.shape + (3,))
    else:
        e = ndi.gaussian_filter(m, 1.3 * S)
        gy, gx = np.gradient(e)
        rgb = gmap(np.clip(170 + (gx * 0.8 + gy * 0.6) * S * 480, 40, 255), metal)
        if lume:
            core = np.clip((ndi.gaussian_filter((ndi.distance_transform_edt(m > 0.5) > 2.1 * S).astype(np.float32), S * 0.3)), 0, 1)
            rgb = rgb * (1 - core[..., None]) + np.array([240, 243, 238], np.float32) * core[..., None]
    return Image.fromarray(np.dstack([rgb, m * 255]).clip(0, 255).astype(np.uint8), "RGBA")


def triangle(st, fill=(240, 243, 238), flatc=None):
    im = Image.new("RGBA", (80 * S, 80 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    p = lambda k: [((40 - 25 * k) * S, (40 - 22 * k) * S), ((40 + 25 * k) * S, (40 - 22 * k) * S), (40 * S, (40 + 25 * k) * S)]
    d.polygon(p(1), fill=tone(st, 150))
    d.polygon([((40 - 15) * S, 21.5 * S), ((40 + 15) * S, 21.5 * S), (40 * S, 53 * S)], fill=flatc + (255,) if flatc else tuple(fill) + (255,))
    return im


ROM = {1: ("I", 13), 2: ("II", 27), 4: ("IIII", 50), 5: ("V", 36), 6: ("VI", 42), 7: ("VII", 52), 8: ("VIII", 62), 10: ("X", 37), 11: ("XI", 42), 12: ("XII", 54)}
DARK = [(0, (8, 8, 10)), (160, (44, 45, 50)), (255, (168, 170, 176))]
IND = "٠١٢٣٤٥٦٧٨٩"
GREEN_R = (22, 96, 66)


def markers(rgb, kind, st, date, ink, tint=None):
    ly = Layer()
    light = np.mean(ink) > 128
    hrs = [h for h in range(1, 13) if not (h == 3 and date)]
    for h in hrs:
        g = h * 30
        if kind in ("bar", "sky"):
            if h == 12 and kind == "bar":
                for o in (-9.5, 9.5):
                    ly.cell(bar(st, 7), 0, 0, False, (300 + o, 300 - 221))
            else:
                ly.cell(bar(st), g, 221)
        elif kind == "op":  # Oyster: barras dobles a las 3, 6 y 9
            if h in (3, 6, 9, 12):
                t = np.radians(g)
                for o in (-9.5, 9.5):
                    ly.cell(bar(st, 7, 27), g, 0, True, (300 + 219 * np.sin(t) + o * np.cos(t), 300 - 219 * np.cos(t) + o * np.sin(t)))
            else:
                ly.cell(bar(st, 7, 25), g, 222)
        elif kind == "optri":
            ly.cell(triangle(st) if h == 12 else bar(st, 7, 25), g, 219)
        elif kind == "gem":
            ly.cell(gem(st, 40 + h), g, 219, False)
        elif kind == "roman":
            if h in (2, 4, 6, 8, 10, 12):
                n, w = ROM[h]
                ly.cell(glyph(n, SERIFB, 60, None, w, 48, metal=DARK if not light else st), 0 if h == 6 else g, 216, h != 6, None if h != 6 else (300, 300 + 216))
            else:
                ly.cell(bar(st, 5.5, 25, False), g, 222)
        elif kind == "wim":
            if h == 12:
                ly.cell(triangle(st), 0, 212)
            elif h == 9:
                ly.cell(bar(st, 8, 23), g, 212)
            elif h != 3:
                n, w = ROM[h]
                ly.cell(glyph(n, SERIFB, 60, tint or GREEN_R, w, 46), g, 208)
        elif kind == "arab":
            n = "".join(IND[int(x)] for x in str(h))
            ly.cell(glyph(n, ARAB, 62, None, metal=DARK if not light else st), 0, 0, False, (300 + 205 * np.sin(np.radians(g)), 300 - 205 * np.cos(np.radians(g))))
        elif kind in ("369", "369v"):
            lum_c = (224, 156, 92) if kind == "369v" else None
            if h in (3, 6, 9):
                gl = glyph(str(h), SANSB, 74, lum_c, 42, 54, metal=None if lum_c else st, lume=True)
                ly.cell(gl, 0, 0, False, (300 + 204 * np.sin(np.radians(g)), 300 - 204 * np.cos(np.radians(g))))
            elif h == 12:
                ly.cell(triangle(st, flatc=lum_c), 0, 214)
            elif lum_c:
                im = Image.new("RGBA", (40 * S, 80 * S), (0, 0, 0, 0))
                ImageDraw.Draw(im).rectangle([14 * S, 14 * S, 26 * S, 66 * S], fill=lum_c + (255,))
                ly.cell(im, g, 218)
            else:
                ly.cell(bar(st, 7, 25), g, 219)
        elif kind == "mil":
            im = bar(st, 8, 25)
            if h in (3, 6, 9):
                d = ImageDraw.Draw(im)
                d.rectangle([(30 - 5) * S, 28 * S, 35 * S, 72 * S], fill=(238, 118, 34, 255))
            ly.cell(triangle(st) if h == 12 else im, g, 214)
    return ly.onto(rgb, shadow=kind != "wim" or True)


def track(rgb, kind, ink):
    """Minutero impreso: 'ticks', 'num' (cada 5 minutos) o nada."""
    if not kind:
        return rgb
    im = Image.new("L", (600 * S, 600 * S), 0)
    d = ImageDraw.Draw(im)
    for i in range(60):
        t = np.radians(i * 6)
        r0, r1 = (257, 269) if i % 5 else (255, 270)
        if kind == "num" and i % 5 == 0:
            f = ImageFont.truetype(SANS, 15 * S)
            n = Image.new("L", (40 * S, 24 * S), 0)
            ImageDraw.Draw(n).text((20 * S, 12 * S), str(i or 60).zfill(2), font=f, fill=255, anchor="mm")
            n = n.rotate(-i * 6, Image.BICUBIC, expand=True)
            x, y = (300 + 263 * np.sin(t)) * S, (300 - 263 * np.cos(t)) * S
            im.paste(255, (int(x - n.width / 2), int(y - n.height / 2)), n)
            continue
        d.line([((300 + r0 * np.sin(t)) * S, (300 - r0 * np.cos(t)) * S), ((300 + r1 * np.sin(t)) * S, (300 - r1 * np.cos(t)) * S)],
               fill=255, width=int((3.4 if i % 5 == 0 else 1.5) * S))
    m = np.zeros((2000, 1000), np.float32)
    m[700:1300, 200:800] = np.array(im.resize((600, 600), Image.LANCZOS)) / 255.0
    return mix(rgb, solid(ink), m)


def sky_disc(rgb, ink, disc):
    """Disco de 24 horas impreso, descentrado, con triángulo rojo."""
    cx, cy = 300, 332
    im = Image.new("RGBA", (600 * S, 600 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([(cx - 122) * S, (cy - 122) * S, (cx + 122) * S, (cy + 122) * S], fill=tuple(int(x) for x in disc) + (120,))
    d.ellipse([(cx - 84) * S, (cy - 84) * S, (cx + 84) * S, (cy + 84) * S], fill=tuple(int(x * 0.9) for x in disc) + (255,))
    d.ellipse([(cx - 84) * S, (cy - 84) * S, (cx + 84) * S, (cy + 84) * S], outline=ink + (150,), width=S)
    f = ImageFont.truetype(SANSB, 20 * S)
    for i in range(24):
        deg = i * 15 - 330
        t = np.radians(deg)
        x, y = (cx + 103 * np.sin(t)) * S, (cy - 103 * np.cos(t)) * S
        if i % 2:
            d.ellipse([x - 2.6 * S, y - 2.6 * S, x + 2.6 * S, y + 2.6 * S], fill=ink + (255,))
        else:
            n = Image.new("RGBA", (40 * S, 30 * S), (0, 0, 0, 0))
            ImageDraw.Draw(n).text((20 * S, 15 * S), str(i or 24), font=f, fill=ink + (255,), anchor="mm")
            n = n.rotate(-deg, Image.BICUBIC, expand=True)
            im.alpha_composite(n, (int(x - n.width / 2), int(y - n.height / 2)))
    d.polygon([((cx - 13) * S, (cy - 142) * S), ((cx + 13) * S, (cy - 142) * S), (cx * S, (cy - 124) * S)], fill=(206, 40, 40, 255))
    return paste_rgba(rgb, im, (200, 700, 800, 1300))


def words(rgb, items, ink):
    im = Image.new("RGBA", (600 * S, 600 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for txt, x, y, font, size, col in items:
        d.text((x * S, y * S), txt, font=ImageFont.truetype(font, int(size * S)), fill=tuple(col or ink) + (255,), anchor="mm")
    return paste_rgba(rgb, im, (200, 700, 800, 1300))


# logo: el de la esfera base, aislado
LOGO = np.clip(fg * 1.05, 0, 1) * ((np.abs(XX - 500) < 72) & (YY > 836) & (YY < 870)) * (1 - hands)


def dial(num, bg, kind, metal=STEEL, ink=None, date=True, trk="ticks", sec=None, extra=None, text=True, tint=None, sky=None, up=None):
    up = (-4 if kind in ("roman", "arab") else 14) if up is None else up
    light_bg = lum(bg)[900:1100, 320:420].mean() > 128
    ink = ink or (INK if light_bg else PAPER)
    out = track(bg, trk, ink)
    if sky:
        out = sky_disc(out, ink, sky)
    if extra:
        out = words(out, extra, ink)
    out = markers(out, kind, metal, date, ink, tint) if kind else out
    # logo y textos
    if text:
        lg = ndi.shift(LOGO, (-up, 0), order=1)
        lb = ndi.shift(BL, (-up, 0), order=1)
        st = gmap(np.clip(lb, 0, 255), metal) if not light_bg else gmap(np.clip(lb * 0.34, 0, 255), STEEL)
        out = mix(out, st, lg)
        if not sky:
            out = words(out, [("AUTOMATIC", 300, 404, SANSB, 16, None)], ink)
    # fecha con lupa
    if date:
        neutral = np.dstack([BL, BL, BL * 1.01])
        ins = mix(bg * np.clip(BL / 62, 0.55, 1.7 if not light_bg else 1.12)[..., None], neutral, np.clip(fg * 1.15, 0, 1))
        out = mix(out, ins, LENS)
    # manecillas
    hc = gmap(np.clip(BL * 1.02, 0, 255), metal)
    lume = np.clip((BL - 206) / 22, 0, 1)
    hc = mix(hc, np.dstack([BL, BL, BL * 0.985]), lume)
    if light_bg:  # contorno para que se lean sobre fondo claro
        hc = hc * np.interp(ndi.minimum_filter(handA, 3), [0, 0.9], [0.5, 1])[..., None]
    if sec:
        sm = capsule(511, 922, 466, 1248, 6) * (RAD > 16)
        hc = mix(hc, solid(sec) * np.clip(BL / 175, 0.55, 1.1)[..., None], sm)
    hA = handA
    if kind == "mil":
        hA = handA * (1 - capsule(511, 922, 466, 1248, 7) * (1 - np.maximum(capsule(535, 1035, 376, 911, 13), capsule(465, 1032, 690, 857, 12))) * (RAD > 24))
    sh = ndi.gaussian_filter(ndi.shift(hA, (5, 3), order=1), 2.6) * 0.34
    out = out * (1 - sh * (1 - hA))[..., None]
    out = mix(out, hc, hA)
    if kind == "mil":
        im = Image.new("RGBA", (600 * S, 600 * S), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        P = [(238, 262), (286, 292), (300, 300), (348, 332), (340, 352), (392, 396), (384, 420), (440, 470)]
        d.line([(x * S, y * S) for x, y in P], fill=(238, 118, 34, 255), width=int(5.5 * S), joint="curve")
        d.polygon([(452 * S, 484 * S), (428 * S, 470 * S), (446 * S, 456 * S)], fill=(238, 118, 34, 255))
        d.ellipse([291 * S, 291 * S, 309 * S, 309 * S], fill=(176, 178, 182, 255), outline=(70, 72, 76, 255), width=S)
        out = paste_rgba(out, im, (200, 700, 800, 1300))
    edge = gmap(BL, STEEL)
    out = mix(out, mix(bg * 0.8, edge, np.clip(fg + 0.15, 0, 1)), rim)
    save(f"dial-dj-{num:02d}", out, alpha)


if __name__ == "__main__":
    from multiprocessing import get_context

    jobs = []
    job = lambda *a_, **k_: jobs.append((a_, k_))
    SILVER = sun((196, 197, 198), 0.55, 0.86)
    WHITE = sun((232, 232, 230), 0.12, 0.95)
    CREAM = flat((238, 238, 236))
    AV = aventurine()
    # Datejust: barras
    job(1, sun((34, 72, 132)), "bar", trk="num")
    job(2, sun((20, 20, 22)), "bar")
    job(3, sun((104, 101, 98)), "bar")
    job(4, SILVER, "bar")
    job(5, sun((72, 84, 54)), "bar")
    job(6, sun((100, 48, 28)), "bar")
    job(7, sun((206, 124, 142)), "bar", ink=INK)
    job(8, leaves(), "optri")
    # números romanos
    job(9, sun((98, 94, 90)), "roman")
    job(10, sun((126, 186, 208), 0.7), "roman", ink=INK)
    job(11, sun((92, 40, 24)), "roman")
    job(12, sun((16, 98, 58)), "roman")
    job(13, SILVER, "roman")
    job(14, sun((84, 84, 86)), "wim", trk="num")
    job(15, SILVER, "wim", trk="num", tint=(14, 124, 72))
    # diamantes
    job(16, AV, "gem")
    job(17, sun((104, 48, 28)), "gem", ROSE)
    job(18, SILVER, "gem")
    job(19, sun((54, 74, 52)), "gem")
    job(20, radial((168, 22, 38), (12, 4, 6)), "gem", GOLD)
    # números arábigos orientales
    job(21, pleat((62, 66, 76)), "arab")
    job(22, sun((74, 146, 200)), "arab", ink=INK)
    job(23, sun((18, 18, 20)), "arab")
    job(24, sun((26, 32, 156)), "arab")
    job(25, pleat((26, 28, 36)), "arab")
    job(26, sun((66, 78, 46)), "arab", trk="num")
    job(27, pearl(), "arab", ink=INK, trk="num")
    job(28, pleat((196, 197, 198), 0.055), "arab")
    job(29, sun((10, 104, 70)), "arab")
    # 3-6-9 con fecha y disco de 24 horas
    job(30, SILVER, "369")
    job(31, sun((20, 20, 22)), "sky", sky=(30, 30, 33))
    job(32, sun((104, 54, 34)), "sky", ROSE, sky=(116, 66, 46))
    job(33, sun((92, 108, 72)), "sky", sky=(84, 99, 66))
    job(34, sun((8, 104, 68)), "sky", sky=(8, 92, 60))
    job(35, sun((84, 160, 200)), "sky", ink=INK, sky=(96, 170, 208))
    # Oyster: colores lisos, sin fecha
    job(36, flat((98, 196, 210)), "op", ink=INK, date=False)
    job(37, CREAM, "op", date=False)
    job(38, flat((238, 214, 82)), "op", ink=INK, date=False)
    job(39, flat((236, 92, 32)), "bar", ink=INK)
    job(40, flat((170, 148, 220)), "optri", ink=INK, date=False)
    job(41, flat((112, 152, 96)), "optri", ink=INK, date=False)
    job(42, dots(), "op", ink=INK, date=False)
    job(43, AV, None, trk="num")
    # Oyster 3-6-9
    job(44, sun((20, 20, 22)), "369", date=False)
    job(45, CREAM, "369", date=False)
    job(46, sun((20, 20, 22)), "369", date=False, sec=(70, 200, 214))
    job(47, flat((20, 19, 18)), "369v", date=False, ink=(214, 170, 120))
    job(48, splatter(), "369", date=False, ink=PAPER)
    # Oyster especiales
    job(49, moon(), None, trk=None, text=False)
    job(50, dunes(), "op", ink=(84, 50, 24), date=False)
    job(51, flat((22, 22, 24)), "mil", date=False, trk="num", ink=(236, 190, 150))
    g = np.random.default_rng(17)
    pos = [(150, 322), (196, 292), (172, 392), (226, 420), (236, 350), (262, 462), (292, 402), (318, 446), (352, 396), (392, 428), (370, 346), (420, 372)]
    nums = [1, 6, 10, 2, 4, 5, 8, 11, 12, 7, 3, 9]
    late = [("Who cares,", 232, 120, HANDW, 44, None), ("I'm already late", 282, 166, HANDW, 44, None)]
    late += [(str(n), x, y, HANDW, 40, None) for n, (x, y) in zip(nums, pos)]
    job(52, flat((240, 239, 236)), None, trk=None, text=False, ink=(196, 52, 46), extra=late)
    with get_context("fork").Pool() as pool:
        for r_ in [pool.apply_async(dial, a_, k_) for a_, k_ in jobs]:
            r_.get()
