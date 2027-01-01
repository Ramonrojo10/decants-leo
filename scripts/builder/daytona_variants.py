"""Variantes de la clase Daytona (VK63) hechas sobre las piezas propias de Leo. Sin fotos de terceros.

Cajas 16-31, extensibles y correas 12-26, esferas 15-56. El bisel es parte de la caja.
Lienzo 1000 x 2000, centro de la esfera en 500,1000; subesferas a 157 px del centro.
Uso: PYTHONPATH=scripts/builder python3 scripts/builder/daytona_variants.py [case] [strap] [dial]
"""
import sys
from multiprocessing import get_context
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
import datejust_variants as dj
from datejust_variants import (ANG, ARAB, BL, GOLD, GOLDM, LEO, LOGO, RAD, ROSE, S, SANS, SANSB, STEEL, XX, YY, Layer, aventurine,
                               brilliant, capsule, gem, glyph, gmap, load, lum, mix, noise, paste_rgba, pearl, soft, solid, sun, tone, words)

OUT = LEO / "daytona"


def save(n, rgb, a):
    Image.fromarray(np.dstack([np.clip(rgb, 0, 255), np.clip(a, 0, 255)]).astype(np.uint8)).save(OUT / f"{n}.webp", quality=90, method=6)


# ---------- texturas ----------
def carbon(seed=2):
    """Carbono forjado: hojuelas al azar con vetas finas (1 = brillo medio)."""
    g = np.random.default_rng(seed)
    im = Image.new("L", (1000, 1000), 70)
    d = ImageDraw.Draw(im)
    for _ in range(5200):
        x, y, t = g.uniform(0, 1000), g.uniform(0, 1000), g.uniform(0, np.pi)
        a_, b_ = g.uniform(9, 26), g.uniform(4, 11)
        c_, s_ = np.cos(t), np.sin(t)
        d.polygon([(x + p * a_ * c_ - q * b_ * s_, y + p * a_ * s_ + q * b_ * c_) for p, q in ((-1, -0.6), (0.2, -1), (1, 0.3), (-0.3, 1))],
                  fill=int(np.clip(g.normal(78, 30), 18, 190)))
    w = np.array(im).astype(np.float32)
    w = ndi.gaussian_filter(w, 0.9) + ndi.gaussian_filter(g.normal(0, 1, w.shape), (0.6, 2.4)) * 16
    o = np.ones((2000, 1000), np.float32)
    o[500:1500] = w / w.mean()
    return o


def weave():
    """Tejido de nylon."""
    u_, v_ = XX / 9.0, YY / 9.0
    chk = (np.floor(u_) + np.floor(v_)) % 2
    fu, fv = u_ - np.floor(u_), v_ - np.floor(v_)
    bump = np.where(chk > 0, np.sin(np.pi * fu) * (0.72 + 0.28 * np.sin(np.pi * fv)), np.sin(np.pi * fv) * (0.66 + 0.2 * np.sin(np.pi * fu)))
    return soft(0.5 + 0.85 * bump, 0.9)


# ---------- cajas ----------
BZ = 369.0  # borde exterior del bisel


def cases():
    c7, a7 = load("daytona/case-dt-07")
    L7 = lum(c7)
    out_ = np.clip((RAD - BZ) / 2, 0, 1)
    knob = np.maximum.reduce([((XX > 870) & (np.abs(YY - 1003) < 67)).astype(np.float32),
                              (np.hypot(XX - 862, YY - 808) < 66).astype(np.float32), (np.hypot(XX - 862, YY - 1206) < 66).astype(np.float32)])
    knob = soft(knob, 1) * np.clip((RAD - 373) / 3, 0, 1)
    # números del bisel, separados del brillo de la cerámica
    small = np.array(Image.fromarray(L7).resize((500, 1000), Image.BOX))
    lo = ndi.gaussian_filter(ndi.percentile_filter(small, 30, 25), 4)
    lo = np.array(Image.fromarray(lo).resize((1000, 2000), Image.BILINEAR))
    ring = np.clip((RAD - 303) / 2, 0, 1) * np.clip((362 - RAD) / 2, 0, 1)
    num = np.clip((L7 - lo - 22) / np.maximum(200 - lo, 45), 0, 1) * ring
    gloss = np.clip(lo, 0, 255)
    CB = carbon()

    def bezel(col, base, ink, edge=None):
        """Bisel con números: 'base' recibe el brillo de la cerámica."""
        r_ = mix(edge if edge is not None else c7, base, ring)
        return mix(mix(r_, solid(ink), num), col, out_)

    def ceramic(mid, k=1.0):
        m = np.array(mid, np.float32)
        return solid(m * 0.55) + (gloss / 255)[..., None] ** 1.3 * (m * 0.9 + 70) * k

    shade = np.interp(L7, [0, 60, 150, 215, 255], [0.45, 0.7, 1.0, 1.45, 2.3])
    GLOSSY = [(0, (2, 2, 3)), (120, (17, 17, 19)), (200, (44, 45, 48)), (236, (110, 112, 116)), (255, (226, 228, 232))]
    MATTE = [(0, (9, 9, 10)), (120, (30, 30, 32)), (215, (56, 57, 60)), (255, (104, 106, 110))]
    steel, gold, black = gmap(L7, STEEL), gmap(L7, GOLDM), gmap(L7, MATTE)
    fiber = lambda m, k=0.5: solid(m) * (shade * (1 + (CB - 1) * k))[..., None]
    cblack, cred, cturq = fiber((40, 41, 44), 1.0), fiber((196, 24, 32), 0.16), fiber((30, 150, 162), 0.16)
    CBZ = solid((34, 35, 38)) * (CB * (0.8 + gloss / 255))[..., None]
    W = (236, 238, 240)

    c2, a2 = load("daytona/case-dt-02")
    c1, a1 = load("daytona/case-dt-01")
    k1 = a1 * np.clip((370 - RAD) / 2, 0, 1)
    al = np.maximum(a2, k1)
    save("case-dt-16", mix(c2, c1, k1 / 255), al)
    save("case-dt-17", bezel(c7, ceramic((88, 44, 34)), W), a7)
    c5, a5 = load("daytona/case-dt-05")
    o5 = np.clip((RAD - 372) / 2, 0, 1)
    save("case-dt-18", mix(bezel(c7, ceramic((18, 38, 92)), W, gmap(L7, ROSE)), c5, o5), np.maximum(a5, a7 * (1 - o5)))
    c15, a15 = load("daytona/case-dt-15")
    st = np.clip((RAD - 303) / 2, 0, 1) * np.clip((359 - RAD) / 2, 0, 1)
    save("case-dt-19", mix(gmap(lum(c15), GOLDM), c15, st), a15)
    save("case-dt-20", bezel(black, solid((27, 27, 29)) * (0.85 + gloss / 420)[..., None], (78, 79, 83), black), a7)
    gl = gmap(L7, GLOSSY)
    save("case-dt-21", bezel(mix(gl, steel, knob), ceramic((14, 14, 16)), W, gl), a7)
    save("case-dt-22", bezel(mix(gl, gold, knob), ceramic((14, 14, 16)), (236, 206, 128), gl), a7)
    # transparente: deja ver la correa
    for n, tint, ink in ((23, (226, 232, 236), (40, 42, 46)), (24, (92, 156, 214), (244, 246, 248))):
        g_ = np.interp(L7, [0, 90, 180, 235, 255], [120, 176, 212, 242, 255])
        body = np.dstack([g_ * 0.96, g_ * 0.985, g_])
        bz = solid(tint) * np.interp(gloss, [0, 120, 255], [0.84, 0.98, 1.12])[..., None]
        r_ = mix(mix(body, steel, knob), steel, np.clip((304 - RAD) / 2, 0, 1))
        r_ = mix(mix(r_, bz, np.clip((RAD - 303) / 2, 0, 1) * (1 - out_)), solid(ink), num)
        edge = np.clip(ndi.gaussian_gradient_magnitude(L7, 1.5) / 26, 0, 1)
        al = np.where(RAD > BZ, 0.5 + 0.4 * edge, np.where(RAD > 304, 0.9, 1)) * (1 - knob) + knob
        save(f"case-dt-{n}", r_, a7 * soft(al, 0.8))
    save("case-dt-25", bezel(mix(cblack, black, knob), CBZ, W, black), a7)
    save("case-dt-26", bezel(mix(cblack, gold, knob), CBZ, (232, 204, 134), gold), a7)
    save("case-dt-27", bezel(mix(cblack, black, knob), CBZ, (52, 178, 168), black), a7)
    c14, a14 = load("daytona/case-dt-14")
    L14 = lum(c14)
    shade14 = np.interp(L14, [0, 60, 150, 215, 255], [0.45, 0.7, 1.0, 1.45, 2.3])
    g14 = gmap(L14, GOLDM)
    st = np.clip((RAD - 303) / 2, 0, 1) * np.clip((355 - RAD) / 2, 0, 1)
    for n, m, k in ((28, (40, 41, 44), 1.0), (30, (196, 24, 32), 0.16)):
        bd = mix(solid(m) * (shade14 * (1 + (CB - 1) * k))[..., None], g14, knob)
        save(f"case-dt-{n}", mix(mix(g14, c14, st), bd, np.clip((RAD - 364) / 2, 0, 1)), a14)
    save("case-dt-29", bezel(mix(cred, steel, knob), CBZ, W, black), a7)
    save("case-dt-31", bezel(mix(cturq, black, knob), CBZ, W, black), a7)


# ---------- extensibles y correas ----------
def straps():
    cr, ar = load("daytona/strap-dt-11")
    L = lum(cr)
    L = np.clip((L - 40) * 1.16 + 30, 0, 255)
    mid = soft((np.abs(XX - 494) < 85), 1)
    gold = gmap(L, GOLDM)
    steel = gmap(np.clip(L * 1.02, 0, 255), [(0, (10, 11, 12)), (120, (108, 110, 113)), (200, (186, 188, 190)), (255, (250, 251, 252))])
    save("strap-dt-12", gold, ar)
    save("strap-dt-13", mix(steel, gold, mid), ar)
    save("strap-dt-14", gmap(L, [(0, (6, 6, 7)), (120, (24, 24, 26)), (215, (50, 51, 54)), (255, (92, 94, 98))]), ar)
    save("strap-dt-15", gmap(L, [(0, (1, 1, 2)), (130, (12, 12, 14)), (200, (34, 35, 38)), (235, (120, 122, 126)), (255, (232, 234, 238))]), ar)
    cj, aj = load("daydate/strap-dd-02")
    save("strap-dt-16", cj, aj)
    cb, ab = load("daytona/strap-dt-08")
    Lb = lum(cb)
    far = np.abs(YY - 1000)
    half = np.interp(far, [340, 430, 450, 700], [205, 200, 188, 172])
    xc = np.clip(np.abs(XX - 500) / half, 0, 1)
    vol = (1.08 - 0.42 * xc ** 4) * np.interp(far, [330, 440, 520, 720], [0.72, 1.02, 1.1, 0.86])
    groove = 1 - 0.4 * (np.exp(-(((XX - 418) / 2.6) ** 2)) + np.exp(-(((XX - 582) / 2.6) ** 2)))
    hl = np.exp(-(((XX - 450) / 60) ** 2)) * 0.1
    for n, m in ((17, (14, 98, 62)), (18, (54, 134, 206)), (19, (22, 36, 94)), (20, (78, 50, 38)), (21, (222, 223, 225)), (22, (176, 179, 182))):
        t = vol * groove if n < 21 else 1 - (1 - vol * groove) * 0.75
        save(f"strap-dt-{n}", solid(m) * (t + hl)[..., None] + (noise_like(Lb) * 1.6)[..., None], ab)
    W = weave()
    for n, m, th in ((23, (34, 34, 37), None), (24, (34, 34, 37), (196, 30, 38)), (25, (88, 54, 42), (126, 84, 66)), (26, (176, 24, 34), (36, 30, 32))):
        col = solid(m) * (W * vol)[..., None]
        if th:
            inset = half - 17
            dash = ((YY / 17.0) % 1 < 0.66) & (np.abs(np.abs(XX - 500) - inset) < 2.6)
            dash = soft(dash & (far > 395), 0.7)
            col = mix(col * (1 - 0.45 * ndi.gaussian_filter(dash, 2.2))[..., None], solid(th) * np.clip(vol, 0.6, 1.1)[..., None], dash)
        save(f"strap-dt-{n}", col, ab)


def noise_like(a):
    g = ndi.gaussian_filter(np.random.default_rng(9).normal(0, 1, a.shape), 0.8)
    return g / g.std()


# ---------- esferas ----------
SUBS = ((-157, 0), (157, 0), (0, 159))
SUBNUM = ((60, 15, 30, 45), (24, 6, 12, 18), (60, None, None, None))
WHITE, BLACK = (238, 239, 240), (20, 20, 22)
DIAL_A = np.clip(296.5 - RAD, 0, 1) * 255


def P(x, y):
    return (x * S, y * S)


def subdial(im, k, face, ring, ink, hand, line=None, card=None):
    """Una subesfera: aro con números y centro; 'ring' igual a 'face' la hace lisa."""
    d = ImageDraw.Draw(im)
    cx, cy = 300 + SUBS[k][0], 300 + SUBS[k][1]
    el = lambda r, **kw: d.ellipse([P(cx - r, cy - r)[0], P(cx, cy - r)[1], P(cx + r, cy)[0], P(cx, cy + r)[1]], **kw)
    el(86, fill=tuple(ring) + (255,))
    if tuple(face) != tuple(ring):
        el(52, fill=tuple(face) + (255,))
    el(86, outline=tuple(line or ink) + (255,), width=int(1.8 * S))
    if line:
        el(52, outline=tuple(line) + (255,), width=int(1.6 * S))
    f = ImageFont.truetype(SANSB, 25 * S)
    nums = {0: SUBNUM[k][0], 90: SUBNUM[k][1], 180: SUBNUM[k][2], 270: SUBNUM[k][3]} if k < 2 else {0: 60, 120: 20, 240: 40}
    for i in range(60 if k != 1 else 48):
        deg = i * (6 if k != 1 else 7.5)
        if any(abs((deg - n + 180) % 360 - 180) < 20 for n in nums):
            continue
        t = np.radians(deg)
        big = i % (5 if k != 1 else 4) == 0
        r0 = 62 if big else 76
        d.line([P(cx + r0 * np.sin(t), cy - r0 * np.cos(t)), P(cx + 83 * np.sin(t), cy - 83 * np.cos(t))], fill=tuple(ink) + (255,), width=int((2.6 if big else 1.1) * S))
    for deg, n in nums.items():
        c = Image.new("RGBA", (50 * S, 30 * S), (0, 0, 0, 0))
        ImageDraw.Draw(c).text((25 * S, 15 * S), str(n), font=f, fill=tuple(ink) + (255,), anchor="mm")
        c = c.rotate(-deg, Image.BICUBIC, expand=True)
        t = np.radians(deg)
        x, y = P(cx + 68 * np.sin(t), cy - 68 * np.cos(t))
        im.alpha_composite(c, (int(x - c.width / 2), int(y - c.height / 2)))
    if card:
        c = Image.new("RGBA", (80 * S, 80 * S), (0, 0, 0, 0))
        q = ImageDraw.Draw(c)
        q.rounded_rectangle([20 * S, 12 * S, 60 * S, 68 * S], 5 * S, fill=(244, 244, 240, 255))
        red = (200, 30, 36, 255) if k != 1 else (20, 20, 22, 255)
        q.polygon([(40 * S, 24 * S), (52 * S, 40 * S), (40 * S, 56 * S), (28 * S, 40 * S)], fill=red)
        c = c.rotate((-14, 12, 0)[k], Image.BICUBIC)
        im.alpha_composite(c, (int((cx - 40) * S), int((cy - 40) * S)))
    # aguja
    t = np.radians((0, 335, 180)[k])
    ux, uy = np.sin(t), -np.cos(t)
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    for o, col, tgt in ((3, (0, 0, 0, 90), sh), (0, tuple(hand) + (255,), sh)):
        q = ImageDraw.Draw(tgt)
        q.polygon([P(cx - uy * 3.4 + o, cy + ux * 3.4 + o), P(cx + uy * 3.4 + o, cy - ux * 3.4 + o), P(cx + ux * 66 + uy * 1.2 + o, cy + uy * 66 - ux * 1.2 + o), P(cx + ux * 66 - uy * 1.2 + o, cy + uy * 66 + ux * 1.2 + o)], fill=col)
        q.ellipse([*P(cx - 8 + o, cy - 8 + o), *P(cx + 8 + o, cy + 8 + o)], fill=col)
    ImageDraw.Draw(sh).ellipse([*P(cx - 3, cy - 3), *P(cx + 3, cy + 3)], fill=(90, 92, 96, 255))
    im.alpha_composite(sh)


def hands(metal, sec, lume=(240, 243, 238)):
    """Manecillas a las 10:10 y segundero del cronógrafo a las 12."""
    im = Image.new("RGBA", (600 * S, 600 * S), (0, 0, 0, 0))

    def baton(deg, ln, w, tail):
        t = np.radians(deg)
        ux, uy, vx, vy = np.sin(t), -np.cos(t), np.cos(t), np.sin(t)
        q = lambda a, b: P(300 + ux * a + vx * b, 300 + uy * a + vy * b)
        d = ImageDraw.Draw(im)
        lit, dark = tone(metal, 236), tone(metal, 120)
        if 90 < deg < 270 or deg > 270:
            lit, dark = dark, lit
        d.polygon([q(-tail, 0), q(-tail, -w * 1.25), q(ln - w * 1.4, -w), q(ln, 0)], fill=lit)
        d.polygon([q(-tail, 0), q(-tail, w * 1.25), q(ln - w * 1.4, w), q(ln, 0)], fill=dark)
        d.polygon([q(62, -w * 0.5), q(ln - w * 1.9, -w * 0.5), q(ln - w * 1.9, w * 0.5), q(62, w * 0.5)], fill=tuple(lume) + (255,))

    baton(306, 172, 11.5, 42)
    baton(54, 250, 10.5, 48)
    d = ImageDraw.Draw(im)
    d.ellipse([*P(281, 281), *P(319, 319)], fill=tone(metal, 176))
    c = tuple(sec) + (255,) if sec else tone(metal, 206)
    d.polygon([P(296.4, 352), P(303.6, 352), P(301.5, 50), P(298.5, 50)], fill=c)
    d.polygon([P(300, 30), P(307, 60), P(293, 60)], fill=c)
    d.ellipse([*P(288, 288), *P(312, 312)], fill=c)
    d.ellipse([*P(296, 296), *P(304, 304)], fill=(70, 72, 76, 255))
    return im


def onto(rgb, im, sh=0.42, off=(4, 3), blur=2.4):
    l = Layer()
    l.im = im
    ar = np.array(im.resize((600, 600), Image.LANCZOS)).astype(np.float32)
    m = np.zeros((2000, 1000), np.float32)
    col = np.zeros((2000, 1000, 3), np.float32)
    m[700:1300, 200:800] = ar[..., 3] / 255
    col[700:1300, 200:800] = ar[..., :3]
    return mix(rgb * (1 - sh * ndi.gaussian_filter(ndi.shift(m, off, order=1), blur))[..., None], col, m)


def pill(st, lume=(240, 243, 238)):
    """Marcador de barra con punta hacia el centro."""
    im = Image.new("RGBA", (60 * S, 100 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for w, l, f in ((14, 30, tone(st, 120)), (12.2, 28.4, tone(st, 228)), (8.8, 24.6, tuple(lume) + (255,))):
        d.polygon([P(30 - w, 50 - l), P(30 + w, 50 - l), P(30 + w, 50 + l - 9), P(30, 50 + l), P(30 - w, 50 + l - 9)], fill=f)
    return im


def square(st, lume=(240, 243, 238)):
    im = Image.new("RGBA", (40 * S, 40 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([*P(8.5, 8.5), *P(31.5, 31.5)], fill=tone(st, 150))
    d.rectangle([*P(11.5, 11.5), *P(28.5, 28.5)], fill=tuple(lume) + (255,))
    return im


def tri(st, lume=(240, 243, 238)):
    im = Image.new("RGBA", (80 * S, 80 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([P(18, 12), P(62, 12), P(40, 70)], fill=tone(st, 190))
    d.polygon([P(24, 15.5), P(56, 15.5), P(40, 59)], fill=tuple(lume) + (255,))
    return im


def baguette(col, st):
    im = Image.new("RGBA", (50 * S, 90 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = np.array(col, np.float32)
    f = lambda k: tuple(int(x) for x in np.clip(c * k + (k - 1) * 40 * (k > 1), 0, 255)) + (255,)
    d.rectangle([*P(15, 17), *P(35, 73)], fill=tone(st, 200))
    d.rectangle([*P(17.5, 19.5), *P(32.5, 70.5)], fill=f(0.72))
    d.polygon([P(17.5, 19.5), P(32.5, 19.5), P(28.5, 25), P(21.5, 25)], fill=f(1.5))
    d.polygon([P(17.5, 19.5), P(21.5, 25), P(21.5, 65), P(17.5, 70.5)], fill=f(1.2))
    d.rectangle([*P(21.5, 25), *P(28.5, 65)], fill=f(1.0))
    d.polygon([P(21.5, 40), P(28.5, 32), P(28.5, 42), P(21.5, 52)], fill=f(1.45))
    return im


RAINBOW = {12: (210, 32, 44), 1: (214, 176, 112), 2: (226, 150, 50), 4: (36, 128, 72), 5: (30, 120, 88), 7: (38, 64, 150), 8: (112, 60, 150), 10: (206, 50, 60), 11: (214, 40, 46)}


def markers(ly, kind, st, lume, stone, ink):
    for h in range(1, 13):
        g = h * 30
        t = np.radians(g)
        if kind in ("pill", "num", "ind", "gem") and h == 12:
            ly.cell(tri(st, lume).resize((88 * S, 84 * S), Image.LANCZOS), 0, 238)
        elif h in (3, 6, 9):
            if kind == "bag":
                ly.cell(baguette(stone if isinstance(stone, tuple) else (60, 90, 170), st).resize((36 * S, 40 * S), Image.LANCZOS), g, 260)
            elif kind == "line":
                ly.cell(baguette((214, 216, 218), st).resize((30 * S, 40 * S), Image.LANCZOS), g, 260)
            elif kind != "none":
                ly.cell(square(st, lume), g, 259)
        elif kind == "pill":
            ly.cell(pill(st, lume), g, 239)
        elif kind == "bag":
            ly.cell(baguette(stone if isinstance(stone, tuple) else stone[h], st).resize((58 * S, 100 * S), Image.LANCZOS), g, 236)
        elif kind == "line":
            ly.cell(baguette(tuple(int(x) for x in gmap(np.array([[150.0]]), st)[0, 0]), st).resize((36 * S, 90 * S), Image.LANCZOS), g, 240)
        elif kind == "gem":
            ly.cell(gem(st, 70 + h), g, 242, False)
        elif kind == "num":
            ly.cell(glyph(str(h), SANSB, 60, None, metal=st, lume=True), 0, 0, False, (300 + 232 * np.sin(t), 300 - 232 * np.cos(t)))
        elif kind == "ind":
            n = "".join("٠١٢٣٤٥٦٧٨٩"[int(x)] for x in str(h))
            ly.cell(glyph(n, ARAB, 66, None, metal=st), 0, 0, False, (300 + 230 * np.sin(t), 300 - 230 * np.cos(t)))


def ticks(rgb, ink):
    im = Image.new("RGBA", (600 * S, 600 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i in range(300):
        t = np.radians(i * 1.2)
        r0 = 276 if i % 25 == 0 else 280 if i % 5 == 0 else 286
        d.line([P(300 + r0 * np.sin(t), 300 - r0 * np.cos(t)), P(300 + 292 * np.sin(t), 300 - 292 * np.cos(t))], fill=tuple(ink) + (255,),
               width=int((2.6 if i % 25 == 0 else 1.9 if i % 5 == 0 else 0.9) * S))
    return paste_rgba(rgb, im, (200, 700, 800, 1300))


def roulette(rgb):
    im = Image.new("RGBA", (600 * S, 600 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    seq = [0, 32, 15, 19, 4, 21, 2, 25, 17, 34, 6, 27, 13, 36, 11, 30, 8, 23, 10, 5, 24, 16, 33, 1, 20, 14, 31, 9, 22, 18, 29, 7, 28, 12, 35, 3, 26]
    w = 360 / 37
    box = lambda r: [*P(300 - r, 300 - r), *P(300 + r, 300 + r)]
    f = ImageFont.truetype(SANSB, 21 * S)
    for i, n in enumerate(seq):
        a = i * w - 90
        d.pieslice(box(292), a - w / 2, a + w / 2, fill=(16, 122, 70, 255) if n == 0 else (190, 28, 36, 255) if i % 2 else (18, 18, 20, 255))
    for i, n in enumerate(seq):
        t = np.radians((i + 0.5) * w)
        d.line([P(300 + 244 * np.sin(t), 300 - 244 * np.cos(t)), P(300 + 292 * np.sin(t), 300 - 292 * np.cos(t))], fill=(214, 190, 120, 255), width=int(1.4 * S))
    hole = Image.new("L", im.size, 255)
    ImageDraw.Draw(hole).ellipse(box(244), fill=0)
    im.putalpha(Image.fromarray(np.minimum(np.array(im.getchannel("A")), np.array(hole))))
    d = ImageDraw.Draw(im)
    d.ellipse(box(244), outline=(214, 190, 120, 255), width=2 * S)
    for i, n in enumerate(seq):
        c = Image.new("RGBA", (40 * S, 30 * S), (0, 0, 0, 0))
        ImageDraw.Draw(c).text((20 * S, 15 * S), str(n), font=f, fill=(244, 244, 242, 255), anchor="mm")
        c = c.rotate(-i * w, Image.BICUBIC, expand=True)
        t = np.radians(i * w)
        x, y = P(300 + 268 * np.sin(t), 300 - 268 * np.cos(t))
        im.alpha_composite(c, (int(x - c.width / 2), int(y - c.height / 2)))
    return paste_rgba(rgb, im, (200, 700, 800, 1300))


def arc(rgb, ink, txt="CHRONOGRAPH"):
    """Texto curvo sobre la subesfera de abajo."""
    im = Image.new("RGBA", (600 * S, 600 * S), (0, 0, 0, 0))
    f = ImageFont.truetype(SANSB, 16 * S)
    w = [f.getlength(c) / S + 1.2 for c in txt]
    x = -sum(w) / 2
    for c, k in zip(txt, w):
        a = np.degrees((x + k / 2) / 98)
        x += k
        g = Image.new("RGBA", (30 * S, 30 * S), (0, 0, 0, 0))
        ImageDraw.Draw(g).text((15 * S, 15 * S), c, font=f, fill=tuple(ink) + (255,), anchor="mm")
        g = g.rotate(-a, Image.BICUBIC, expand=True)
        t = np.radians(a)
        px, py = P(300 + 98 * np.sin(t), 459 - 98 * np.cos(t))
        im.alpha_composite(g, (int(px - g.width / 2), int(py - g.height / 2)))
    return paste_rgba(rgb, im, (200, 700, 800, 1300))


def telemeter(rgb):
    im = Image.new("RGBA", (600 * S, 600 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    box = lambda r: [*P(300 - r, 300 - r), *P(300 + r, 300 + r)]
    d.ellipse(box(252), outline=(40, 40, 44, 255), width=int(1.4 * S))
    for r in (150, 205):
        d.ellipse(box(r), outline=(206, 44, 44, 255), width=int(1.6 * S))
    f, F = ImageFont.truetype(SANS, 17 * S), ImageFont.truetype(SANSB, 44 * S)
    for i in range(1, 20):
        deg = i * 18
        c = Image.new("RGBA", (40 * S, 26 * S), (0, 0, 0, 0))
        ImageDraw.Draw(c).text((20 * S, 13 * S), str(i), font=f, fill=(30, 30, 34, 255), anchor="mm")
        c = c.rotate(-deg, Image.BICUBIC, expand=True)
        t = np.radians(deg)
        x, y = P(300 + 264 * np.sin(t), 300 - 264 * np.cos(t))
        im.alpha_composite(c, (int(x - c.width / 2), int(y - c.height / 2)))
    for h in (1, 2, 4, 5, 7, 8, 10, 11, 12):
        t = np.radians(h * 30)
        d.text(P(300 + 226 * np.sin(t), 300 - 226 * np.cos(t)), str(h), font=F, fill=(24, 24, 27, 255), anchor="mm")
    return paste_rgba(rgb, im, (200, 700, 800, 1300))


def dial(num, bg, subs, kind="pill", metal=STEEL, ink=None, band=None, sec=None, lume=(240, 243, 238), stone=None, date=None, line=None, hand=None, card=False, pre=None, tick=None):
    """subs: una terna (centro, aro, tinta) o tres, una por subesfera."""
    light = lum(bg)[900:960, 480:520].mean() > 128
    ink = ink or (BLACK if light else WHITE)
    if light and metal is STEEL:  # acero más oscuro para que se lea sobre fondo claro
        metal = [(0, (6, 7, 8)), (130, (70, 73, 78)), (206, (128, 131, 136)), (236, (176, 179, 183)), (255, (236, 238, 240))]
    out = bg
    if band:
        m = np.clip(RAD - 231, 0, 1)
        out = mix(out, solid(band) * np.interp(RAD, [231, 290], [1.0, 0.93])[..., None], m)
        out = mix(out, solid((18, 18, 20)), np.clip(1.2 - np.abs(RAD - 231), 0, 1))
    if pre:
        out = pre(out)
    if pre not in (roulette,):
        out = ticks(out, tick or ((BLACK if np.mean(band) > 128 else WHITE) if band else ink))
    # subesferas, con surcos concéntricos y brillo
    subs = [subs] * 3 if isinstance(subs[0][0], int) else subs
    im = Image.new("RGBA", (600 * S, 600 * S), (0, 0, 0, 0))
    for k, (face, ring, si) in enumerate(subs):
        h_ = hand[k] if isinstance(hand, list) else hand
        subdial(im, k, face, ring, si, h_ or (tuple(si) if tuple(si) != tuple(face) else WHITE), line, card)
    base_ = out
    out = onto(out, im, 0.18, (1, 1), 1.5)
    for sx, sy in SUBS:
        r = np.hypot(XX - 500 - sx, YY - 1000 - sy)
        an = np.arctan2(XX - 500 - sx, 1000 + sy - YY)
        tex = 1 + 0.055 * np.sin(r * 1.7) + 0.17 * np.cos(2 * an - 0.9) * np.clip(r / 30, 0, 1)
        out = out * (1 + (tex - 1) * np.clip(85 - r, 0, 1))[..., None]
    ly = Layer()
    markers(ly, kind, metal, lume, stone, ink)
    out = ly.onto(out)
    if date:
        im = Image.new("RGBA", (600 * S, 600 * S), (0, 0, 0, 0))
        c = Image.new("RGBA", (60 * S, 50 * S), (0, 0, 0, 0))
        q = ImageDraw.Draw(c)
        q.rectangle([*P(11, 9), *P(49, 41)], fill=tone(metal, 170))
        q.rectangle([*P(13, 11), *P(47, 39)], fill=(246, 246, 244, 255))
        q.text((30 * S, 25 * S), date, font=ImageFont.truetype(SANSB, 23 * S), fill=(24, 24, 26, 255), anchor="mm")
        im.alpha_composite(c, (int((300 + 149 - 30) * S), int((300 + 149 - 25) * S)))
        out = onto(out, im, 0.2)
    # logo
    up = -4
    lg, lb = ndi.shift(LOGO, (-up, 0), order=1), ndi.shift(BL, (-up, 0), order=1)
    st = gmap(np.clip(lb, 0, 255), metal) if not light else gmap(np.clip(lb * 0.34, 0, 255), STEEL)
    out = mix(out, st, lg)
    out = words(out, [("MECA-QUARTZ", 300, 184, SANSB, 15, None), ("JAPAN MOVEMENT VK63", 300, 202, SANSB, 13, None)], ink)
    mid_ = bg[1085:1095, 490:510].reshape(-1, 3).mean(0)
    out = arc(out, (212, 44, 48) if mid_[0] < 50 and mid_.max() < 120 or mid_.min() > 120 else ink)
    out = onto(out, hands(metal, sec, lume), 0.4, (5, 3), 2.6)
    edge = np.clip((RAD - 291) / 5, 0, 1)
    out = out * (1 - 0.4 * edge)[..., None]
    save(f"dial-dt-{num:02d}", out, DIAL_A)


def jobs():
    J = []
    job = lambda *a_, **k_: J.append((a_, k_))
    K, D2, W_ = (20, 20, 22), (38, 39, 42), (236, 237, 238)
    black = sun((19, 19, 21), 0.9)
    white = sun((234, 234, 233), 0.1, 0.95)
    bl = (K, K, WHITE)  # subesfera negra
    pan = (K, W_, K)  # centro negro, aro blanco
    inv = (W_, K, WHITE)  # centro blanco, aro negro
    rosa, oro, plata = (206, 148, 122), (206, 172, 104), (206, 208, 210)
    RED, TURQ = (204, 40, 40), (40, 176, 188)
    red3 = lambda c_: (c_, c_, (WHITE if np.mean(c_) < 128 else K))
    job(15, black, (rosa, rosa, K), metal=ROSE)
    job(16, sun((84, 42, 30)), ((70, 34, 25), (70, 34, 25), (232, 206, 192)), "num", ROSE, line=(214, 158, 134))
    sky = (108, 184, 214)
    job(17, sun(sky, 0.7), (sky, K, WHITE), ink=K, hand=K)
    job(18, white, (W_, (22, 124, 82), WHITE), hand=K)
    nac = np.clip(pearl() * 0.35 + 158, 0, 255)
    nac = nac.mean(-1, keepdims=True) * 0.5 + nac * 0.5 + (noise(20, 33) * 7)[..., None]
    job(19, nac, bl, ink=K)
    job(20, white, inv, hand=K)
    g1 = ((14, 62, 40), (14, 62, 40), WHITE)
    job(21, sun((16, 84, 52)), [g1, g1, ((110, 20, 30), (110, 20, 30), WHITE)], band=W_, sec=(150, 226, 176), hand=[(150, 226, 176)] * 2 + [(240, 206, 60)])
    job(22, "aventurina", bl, sec=(240, 204, 50), hand=(240, 204, 50), line=(120, 124, 136))
    job(23, sun((24, 52, 128)), [bl, bl, (RED, RED, WHITE)], band=W_, hand=[(90, 190, 232)] * 3)
    c1 = ((40, 26, 20), (40, 26, 20), WHITE)
    job(24, sun((66, 42, 32)), [c1, c1, ((112, 22, 28), (112, 22, 28), WHITE)], band=W_, sec=WHITE, hand=[(240, 206, 60)] * 3)
    job(25, sun((232, 158, 130), 0.6), red3(D2), ink=K, date="24")
    job(26, sun((132, 212, 172), 0.6), red3(D2), ink=K, date="28")
    job(27, white, (W_, rosa, K), "line", ROSE, hand=K)
    job(28, black, (K, oro, K), "line", GOLD, hand=(226, 196, 130))
    job(29, black, (K, plata, K), "gem", hand=WHITE)
    job(30, sun((142, 212, 222), 0.5), bl, metal=GOLD, ink=K)
    sl = (74, 88, 108)
    job(31, sun(sl, 0.5), [bl, bl, (RED, RED, WHITE)], band=W_, sec=RED, hand=[(240, 206, 60), RED, WHITE])
    job(32, sun((18, 112, 66), 0.6), (K, K, WHITE), "none", pre=roulette, card=True, line=(214, 190, 120), hand=(226, 200, 130))
    job(33, sun((26, 62, 150)), red3((20, 44, 108)), line=(206, 60, 70))
    job(34, sun((140, 194, 224), 0.6), [bl, bl, (RED, RED, WHITE)], ink=K)
    job(35, sun((14, 100, 58)), red3((10, 66, 40)), line=(190, 70, 70))
    job(36, white, bl)
    job(37, sun((64, 186, 184), 0.4), bl, ink=K)
    job(38, white, (W_, oro, K), metal=GOLD, hand=K)
    job(39, black, [bl, bl, (K, TURQ, K)], sec=(90, 170, 232), hand=[(64, 170, 220)] * 3, line=(70, 72, 78))
    w1 = (W_, W_, K)
    job(40, white, [w1, w1, ((20, 92, 62), W_, K)], band=(16, 84, 56), sec=RED, hand=[RED, RED, (226, 176, 60)])
    job(41, sun((228, 182, 52), 0.5), bl, metal=[(0, (10, 10, 12)), (150, (34, 35, 38)), (255, (150, 152, 156))], ink=K)
    job(42, black, ((226, 206, 176), (226, 206, 176), (92, 60, 30)), "bag", GOLD, stone=RAINBOW, hand=(40, 30, 22))
    job(43, sun((228, 212, 172), 0.3), bl, "ind", [(0, (24, 14, 4)), (150, (128, 92, 36)), (255, (226, 190, 110))], ink=K)
    job(44, black, bl, "num", line=(196, 44, 48), sec=(230, 232, 234), hand=(226, 228, 230))
    am = (222, 150, 34)
    job(45, sun(am, 0.5), (am, K, WHITE), ink=K, hand=K)
    mat = solid((23, 23, 25)) * np.interp(RAD, [0, 290], [1.1, 0.9])[..., None]
    job(46, mat, ((23, 23, 25), (23, 23, 25), WHITE), "none", hand=WHITE)
    job(47, black, pan, hand=WHITE)
    GR = [(0, (20, 20, 22)), (150, (70, 72, 76)), (255, (150, 152, 158))]
    job(48, mat, bl, metal=GR, lume=(120, 123, 128), sec=WHITE, hand=WHITE)
    job(49, black, ((26, 26, 29), (26, 26, 29), (222, 190, 120)), "bag", GOLD, stone=(232, 88, 28))
    job(50, white, [(W_, W_, (214, 110, 40)), (W_, W_, (190, 60, 50)), ((20, 92, 62), W_, K)], band=(16, 84, 56), sec=(238, 130, 40), hand=[(238, 130, 40), RED, WHITE])
    job(51, sun((12, 104, 66)), ((188, 156, 92), (188, 156, 92), K), sec=WHITE)
    job(52, "carbono", (RED, RED, K), sec=RED)
    job(53, "carbono", (TURQ, TURQ, K))
    job(54, white, bl, band=(52, 196, 208), ink=K, tick=WHITE)
    job(55, white, (W_, W_, K), "none", pre=telemeter, ink=K, metal=[(0, (10, 10, 12)), (150, (34, 35, 38)), (255, (150, 152, 156))])
    job(56, sun((112, 108, 103)), bl)
    return J


def run(j):
    a_, k_ = j
    bg = a_[1]
    if isinstance(bg, str):
        bg = aventurine() * np.array([1.5, 1.35, 1.1], np.float32) + np.abs(noise(9, 4))[..., None] * 12 if bg == "aventurina" else solid((56, 57, 61)) * (1 + (carbon(6) - 1) * 0.9)[..., None]
    dial(a_[0], bg, *a_[2:], **k_)


if __name__ == "__main__":
    what = sys.argv[1:] or ["case", "strap", "dial"]
    if "case" in what:
        cases()
    if "strap" in what:
        straps()
    if "dial" in what:
        only = {int(x) for x in what if x.isdigit()}
        with get_context("fork").Pool(2) as pool:
            pool.map(run, [j for j in jobs() if not only or j[0][0] in only], 1)
