"""Cajas Nautilus con bisel de piedras en otros colores, a partir de las cajas propias de Leo.

Base: case-naut-21 (oro rosa, piedras fucsia) y case-naut-24 (acero, piedras azules). Solo cambia el color de las piedras.
Uso: python3 scripts/builder/nautilus_gemas_variants.py
"""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

D = Path(__file__).resolve().parents[2] / "public/builder/leo/nautilus"
YY, XX = np.mgrid[0:2000, 0:1000].astype(np.float32)
RAD = np.hypot(XX - 500, YY - 1000)
FUCSIA = [(0, (20, 0, 12)), (45, (120, 2, 74)), (105, (205, 18, 128)), (175, (242, 104, 184)), (255, (255, 236, 248))]
VERDE = [(0, (0, 16, 10)), (45, (2, 78, 52)), (105, (6, 142, 92)), (175, (86, 212, 160)), (255, (236, 255, 246))]
BLANCO = [(0, (48, 50, 56)), (30, (134, 138, 146)), (80, (208, 212, 218)), (140, (242, 244, 247)), (255, (255, 255, 255))]


def gmap(L, stops):
    xs = [s[0] for s in stops]
    return np.dstack([np.interp(L, xs, [s[1][i] for s in stops]) for i in range(3)])


def stones(c, a, hue):
    """Aro de piedras: se miden sus bordes ángulo por ángulo y se suavizan, para no tocar el metal."""
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    sat = np.where((r - g) / np.maximum(r, 24) > 0.6, 1, 0) if hue == "fucsia" else (b - np.maximum(r, g)) / np.maximum(b, 30)
    m = (sat > 0.25) & (a > 128) & (RAD > 270) & (RAD < 440)
    m = ndi.binary_opening(ndi.binary_closing(m, iterations=3), iterations=5)
    n = 720
    th = np.arange(n) * 2 * np.pi / n
    rr = np.arange(270, 440)
    pol = ndi.map_coordinates(m.astype(np.float32), [1000 - rr[:, None] * np.cos(th), 500 + rr[:, None] * np.sin(th)], order=1) > 0.5
    ok = pol.any(0)
    lo = np.where(ok, 270 + pol.argmax(0), np.nan)
    hi = np.where(ok, 439 - pol[::-1].argmax(0), np.nan)

    def smooth(v):
        v = np.interp(np.arange(n), np.flatnonzero(~np.isnan(v)), v[~np.isnan(v)])
        # la caja es simétrica: el borde de cada ángulo se compara con sus tres reflejos
        k = np.arange(n)
        sym = np.median([v[k], v[-k % n], v[(n // 2 - k) % n], v[(n // 2 + k) % n]], axis=0)
        v = ndi.median_filter(np.clip(v, sym - 3, sym + 3), 31, mode="wrap")
        return ndi.gaussian_filter1d(v, 5, mode="wrap")

    ang = np.degrees(np.arctan2(XX - 500, 1000 - YY)) % 360 * 2
    at = lambda v: np.interp(ang, np.arange(n + 1), np.r_[v, v[0]])
    return np.clip(RAD - at(smooth(lo)) + 2, 0, 1) * np.clip(at(smooth(hi)) + 2.5 - RAD, 0, 1)


for base, hue, out in (("21", "fucsia", ((22, VERDE), (23, BLANCO))), ("24", "azul", ((25, FUCSIA), (26, VERDE), (27, BLANCO)))):
    im = np.array(Image.open(D / f"case-naut-{base}.webp").convert("RGBA")).astype(np.float32)
    c, a = im[..., :3], im[..., 3]
    m = stones(c, a, hue)
    V = c.max(-1) * 0.55 + c.mean(-1) * 0.45
    lo, hi = np.percentile(V[m > 0.9], [3, 97])
    V = np.clip((V - lo) / (hi - lo), 0, 1.25) * 190
    for n, st in out:
        col = gmap(np.clip(V, 0, 255), st)
        # orilla: el reflejo de la piedra original sobre el metal se vuelve neutro
        near = ndi.gaussian_filter(ndi.binary_dilation(m > 0.5, iterations=14).astype(np.float32), 2)
        r_, g_, b_ = c[..., 0], c[..., 1], c[..., 2]
        tint = np.clip(((r_ - g_) / np.maximum(r_, 24) - 0.5) / 0.1, 0, 1) if hue == "fucsia" else np.clip(((b_ - np.maximum(r_, g_)) / np.maximum(b_, 24) - 0.04) / 0.08, 0, 1)
        plain = c.mean(-1, keepdims=True) * (np.array([1.35, 0.95, 0.7]) if hue == "fucsia" else np.ones(3))
        metal = c + (plain - c) * (near * tint)[..., None]
        rgb = metal * (1 - m[..., None]) + col * m[..., None]
        Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a]).astype(np.uint8)).save(D / f"case-naut-{n}.webp", quality=90, method=6)
    print(base, int(m.sum()), lo, hi)
