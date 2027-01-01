"""Limpia las orillas de cajas y correas Nautilus: contorno parejo, sin flecos claros ni puntas sueltas.

Las correas de piel negra y café salen de la azul (strap-naut-15), que es la más limpia.
Se corre una vez sobre las capas originales. Uso: python3 scripts/builder/nautilus_limpieza.py
"""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

D = Path(__file__).resolve().parents[2] / "public/builder/leo/nautilus"
TOP, BOT = 541, 1472  # cortes entre caja y correa


def load(n):
    a = np.array(Image.open(D / f"{n}.webp").convert("RGBA")).astype(np.float32)
    return a[..., :3], a[..., 3]


def save(n, c, a):
    Image.fromarray(np.dstack([np.clip(c, 0, 255), np.clip(a, 0, 255)]).astype(np.uint8)).save(D / f"{n}.webp", quality=91, method=6)


def outline(m, inset=2.5):
    """Contorno suavizado y metido unos píxeles."""
    s = ndi.gaussian_filter(m.astype(np.float32), 3.2) > 0.5
    lab, n = ndi.label(s)
    if n > 1:
        size = ndi.sum(s, lab, range(1, n + 1))
        s = np.isin(lab, 1 + np.flatnonzero(size > 3000))
    dist = ndi.gaussian_filter(ndi.distance_transform_edt(s), 1.6)
    return np.clip(dist - inset + 0.5, 0, 1)


def defringe(c, e, depth):
    """El color de la orilla se toma de más adentro."""
    inner = ndi.distance_transform_edt(e > 0.5) > depth
    idx = ndi.distance_transform_edt(~inner, return_distances=False, return_indices=True)
    near = c[idx[0], idx[1]]
    near = np.dstack([ndi.gaussian_filter(near[..., i], 1.0) for i in range(3)])
    w = np.clip((depth + 1 - ndi.distance_transform_edt(e > 0.5)) / 3, 0, 1)[..., None]
    return c * (1 - w) + near * w


def case(n):
    c, a = load(n)
    m = a > 128
    y0, y1 = np.flatnonzero(m.any(1))[[0, -1]]
    pad = m.copy()
    pad[:y0] = m[y0 + 2]
    pad[y1 + 1:] = m[y1 - 2]
    filled = ndi.binary_fill_holes(m | (np.hypot(*(np.mgrid[0:2000, 0:1000] - np.array([1000, 500])[:, None, None])) < 280))
    full = pad | filled
    full[:y0] = filled[y0 + 2]
    full[y1 + 1:] = filled[y1 - 2]
    e = outline(full)
    hole = np.clip(a / 255, 0, 1)  # la abertura de la esfera queda como está
    yy, xx = np.mgrid[0:2000, 0:1000]
    inside = np.hypot(xx - 500, yy - 1000) < 350
    c = defringe(c, e, 5)
    al = np.where(inside, hole, e)
    al[:y0] = 0
    al[y1 + 1:] = 0
    save(n, c, al * 255)


def strap(n, leather=False):
    c, a = load(n)
    row = a.max(1, keepdims=True)
    m = (a > 0.5 * row) & (row > 8)
    for top in (True, False):
        ys = np.flatnonzero(m.any(1) & ((np.arange(2000) < 1000) == top))
        fit = ys[(ys < TOP - 45) & (ys > TOP - 150)] if top else ys[(ys > BOT + 45) & (ys < BOT + 190)]
        L = np.polyfit(fit, [np.flatnonzero(m[y])[0] for y in fit], 1)
        R = np.polyfit(fit, [np.flatnonzero(m[y])[-1] for y in fit], 1)
        for y in ys:
            x = np.arange(1000)
            if leather:
                m[y] = (x >= np.polyval(L, y)) & (x <= np.polyval(R, y))
        cut = ys[-1] if top else ys[0]
        if top:
            m[cut + 1:1000] = m[cut - 2]
            m[:ys[0]] = m[ys[0]]
        else:
            m[1000:cut] = m[cut + 2]
            m[ys[-1] + 1:] = m[ys[-1]]
    e = outline(m)
    c = np.where((a > 100)[..., None], c, 0)
    solid = a > 0.6 * np.maximum(row, 1)
    idx = ndi.distance_transform_edt(~solid, return_distances=False, return_indices=True)
    c = defringe(c[idx[0], idx[1]], e, 6 if leather else 4)
    return c, e * row


def gmap(L, stops):
    xs = [s[0] for s in stops]
    return np.dstack([np.interp(L, xs, [s[1][i] for s in stops]) for i in range(3)])


if __name__ == "__main__":
    for n in ("03", "05", "08", "20", "21", "24"):
        case(f"case-naut-{n}")
    for n in ("03", "05", "08"):
        save(f"strap-naut-{n}", *strap(f"strap-naut-{n}"))
    c, a = strap("strap-naut-15", True)
    L = c @ np.array([0.3, 0.5, 0.2])
    save("strap-naut-15", c, a)
    save("strap-naut-16", gmap(L, [(0, (4, 4, 5)), (50, (30, 30, 32)), (110, (74, 75, 78)), (200, (176, 178, 182))]), a)
    save("strap-naut-17", gmap(L, [(0, (16, 6, 4)), (50, (74, 34, 24)), (110, (134, 76, 58)), (200, (222, 176, 156))]), a)
