#!/usr/bin/env python3
"""Split Leo's Day-Date (round, fluted bezel, day window + cyclops) photos into builder layers.

Input : fotos-leo/daydate/originales/dd-NN-*.jpg   (864x1152 studio photos, frontal, white background)
Output: public/builder/leo/daydate/{case,dial,strap}-dd-NN.webp + shadowdial.webp
        fotos-leo/daydate/partes/{catalogo,mezclas}.jpg   (review sheets)

Same convention as the Daytona work (scripts/builder/leo_daytona_split.py): canvas 1000x2000 RGBA, dial centre
at (500,1000), layers strap / dial / shadowdial / case stacked in that order.

 * Every photo is warped with an affine map that turns the fitted INNER edge of the fluted bezel (an ellipse,
   found as the radius where the flute pattern starts) into a true circle of radius INC centred on (500,1000).
   All photos then share one scale, one centre and one bezel size (the photos have different scales).
 * case  = case + fluted bezel + crown. The dial opening (RO) and the strap zones (everything between the lug
           horns, down to the outer bezel arc) are transparent. The bezel is part of the case: no bezel step.
 * dial  = everything inside the bezel (hands, day window, cyclops...), taken with its OWN affine map that turns
           the outer edge of the printed minute track into a circle of radius TKC centred on (500,1000)
           (the dial sits ~3 px off the bezel centre in the photos). Cut at RCUT, a little larger than the case
           opening so it tucks under the glass ring; never inside its own track.
 * strap = everything beyond the lug seams (CT / CB) plus the end links between the horns up to the outer bezel
           arc (smeared under the bezel), width = canonical lug width, faded at both ends.

Run (venv with Pillow/NumPy/OpenCV):  python scripts/builder/leo_daydate_split.py [export|sheets|all]
"""
import glob
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRCD = os.path.join(ROOT, "fotos-leo", "daydate")
OUT = os.path.join(SRCD, "partes")
WEB = os.path.join(ROOT, "public", "builder", "leo", "daydate")
Q = 85
CW, CH = 1000, 2000
CX, CY = 500, 1000
INC = 315.0               # canonical radius of the inner edge of the fluted bezel (metal), 1000 px = 48 mm
OUTR = 345.0 / 300.0      # outer flute edge / inner edge measured on the photos
OUTC = INC * OUTR         # canonical outer flute radius
TKR = 0.865               # printed minute track outer edge / inner bezel edge, measured on the photos
TKC = INC * TKR           # canonical track outer radius
RO = 0.89 * INC           # case opening radius (the dark dial rim stays in the dial, the glass ring in the case)
RCUT = RO + 4.0           # dial cut radius: tucks 4 px under the case lip
EROSION = {}              # source-edge erosion (px), default 2
DECAY = 60.0              # the radial outer-bezel correction fades out over this many px beyond the bezel

CASE_IDS = os.environ.get("DD_CASES", "05 07 08").split()      # env overrides: candidate evaluation only
OUT = os.environ.get("DD_OUT", OUT)
WEB = os.environ.get("DD_WEB", WEB)
DIAL_IDS = ["01", "02", "03", "04", "05", "06", "07", "08"]
STRAP_IDS = os.environ.get("DD_STRAPS", "01 03 02 07 08").split()
ALL_IDS = ["%02d" % k for k in range(1, 9)]
CASE_NAMES = {"05": "acero", "07": "oro amarillo", "08": "oro rosa"}
STRAP_NAMES = {"01": "President acero", "03": "President oro rosa", "02": "Jubilee acero",
               "07": "Jubilee oro amarillo", "08": "Jubilee oro rosa"}

# (centre, radius) of the printed track in source pixels (HoughCircles seed of the ring searches)
GUESS = {
    '01': ((431.5, 559.0), 189.6), '02': ((431.3, 552.6), 166.0), '03': ((431.4, 562.6), 191.0),
    '04': ((431.4, 553.0), 189.0), '05': ((429.8, 571.4), 179.4), '06': ((431.4, 549.6), 183.0),
    '07': ((431.5, 573.1), 177.7), '08': ((431.5, 571.8), 182.0),
}


def src_path(i):
    return glob.glob(os.path.join(SRCD, "originales", f"dd-{i}-*"))[0]


# ----------------------------------------------------------------------------- mask
def fg_mask(rgb):
    """Hard foreground mask: flood fill of 'smooth near-white' from the borders."""
    f = rgb.astype(np.float32)
    lum = f.mean(2)
    sat = f.max(2) - f.min(2)
    g = cv2.GaussianBlur(lum, (0, 0), 1.5)
    grad = np.hypot(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)) / 8
    cand = ((lum >= 206) & (sat < 14) & (grad < 5)).astype(np.uint8)
    n, lab = cv2.connectedComponents(cand, connectivity=4)
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    fg = (~np.isin(lab, list(border))).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(fg)
    fg = (lab == 1 + np.argmax(st[1:, 4])).astype(np.uint8)
    cnt, _ = cv2.findContours(fg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    out = np.zeros_like(fg)
    cv2.drawContours(out, cnt, -1, 1, -1)
    return out


def extend_colors(rgb, valid, iters):
    img = rgb.astype(np.float32)
    v = valid.astype(np.float32)
    acc = img * v[..., None]
    w = v.copy()
    for _ in range(iters):
        a = cv2.blur(acc, (3, 3))
        b = cv2.blur(w, (3, 3))
        new = a / np.maximum(b, 1e-6)[..., None]
        fill = (w < 0.5) & (b > 1e-6)
        img = np.where(fill[..., None], new, img)
        w = np.where(fill, 1.0, w)
        acc = img * w[..., None]
    return img


def ramp(v, a, b):
    return np.clip((v - a) / (b - a), 0, 1)


# ----------------------------------------------------------------------------- ring fits
def dp_path(cost):
    """Closed minimum-cost (here maximum-gain) path across angles, radius changes by at most 1 bin per step."""
    nr, na = cost.shape
    best = None
    for start in (0, na // 2):
        cst = np.roll(cost, -start, 1)
        acc = np.zeros_like(cst)
        bp = np.zeros(cst.shape, np.int8)
        acc[:, 0] = cst[:, 0]
        for k in range(1, na):
            p = acc[:, k - 1]
            c3 = np.stack([np.r_[-1e9, p[:-1]], p, np.r_[p[1:], -1e9]])
            j = np.argmax(c3, 0)
            acc[:, k] = c3[j, np.arange(nr)] + cst[:, k]
            bp[:, k] = j - 1
        r = int(np.argmax(acc[:, -1]))
        path = [r]
        for k in range(na - 1, 0, -1):
            r = int(np.clip(r + int(bp[r, k]), 0, nr - 1))
            path.append(r)
        path = np.roll(np.array(path[::-1]), start)
        sc = acc[:, -1].max()
        if best is None or sc > best[0]:
            best = (sc, path)
    return best[1]


def fit_ell(th, rr, c, iters=5):
    pts = np.stack([c[0] + rr * np.cos(th), c[1] + rr * np.sin(th)], 1).astype(np.float32)
    keep = np.ones(len(pts), bool)
    for _ in range(iters):
        (ex, ey), (ma, mi), an = cv2.fitEllipse(pts[keep])
        a = np.deg2rad(an)
        d = pts - [ex, ey]
        u = d[:, 0] * np.cos(a) + d[:, 1] * np.sin(a)
        v = -d[:, 0] * np.sin(a) + d[:, 1] * np.cos(a)
        res = np.abs(np.hypot(u / (ma / 2), v / (mi / 2)) - 1) * (ma + mi) / 4
        keep = res < max(1.5, np.percentile(res[keep], 80) * 1.5)
    return cv2.fitEllipse(pts[keep])


def energy_polar(img, c, r0, r1, na=1440, step=0.5):
    """Tangential energy |dI/dtheta| (the fluted bezel has a lot of it, glass / dial rim almost none)."""
    f = cv2.GaussianBlur(img.astype(np.float32), (0, 0), 0.8).mean(2)
    t = np.linspace(0, 2 * np.pi, na, endpoint=False)[None, :]
    rs = np.arange(r0, r1, step)[:, None]
    P = cv2.remap(f, (c[0] + rs * np.cos(t)).astype(np.float32), (c[1] + rs * np.sin(t)).astype(np.float32),
                  cv2.INTER_LINEAR)
    E = np.abs(np.roll(P, -1, 1) - P)
    E = cv2.GaussianBlur(E, (0, 0), sigmaX=6, sigmaY=3)
    return t[0], rs[:, 0], E


def edge_path(E, sign, lo_i, hi_i):
    g = cv2.GaussianBlur(np.diff(E, axis=0) * sign, (0, 0), sigmaX=4, sigmaY=2)
    g = np.clip(g[:, ::2], 0, None)
    g = g / (g.max() + 1e-6)
    return dp_path(g[lo_i:hi_i]) + lo_i


def fit_inner(rgb, c, r_tk):
    """Inner edge of the fluted bezel = where the flute pattern (tangential energy) starts."""
    R = r_tk
    for _ in range(2):
        t, rs, E = energy_polar(rgb, c, R * 0.95, R * 1.45)
        path = edge_path(E, +1, int(R * 0.10 / 0.5), int(R * 0.25 / 0.5))
        e = fit_ell(t[::2][:len(path)], rs[path], c)
        c = e[0]
        R = (e[1][0] + e[1][1]) / 4 / 1.115
    return e


def tk_ring(rgb, c, R, lo, hi, na=720, step=0.5):
    f = cv2.GaussianBlur(rgb.astype(np.float32), (0, 0), 0.8)
    lab = cv2.cvtColor(f.astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)
    t = np.linspace(0, 2 * np.pi, na, endpoint=False)[None, :]
    rs = np.arange(R * lo, R * hi, step)[:, None]
    mx = (c[0] + rs * np.cos(t)).astype(np.float32)
    my = (c[1] + rs * np.sin(t)).astype(np.float32)
    P = np.stack([cv2.remap(lab[..., k], mx, my, cv2.INTER_LINEAR) for k in range(3)], -1)
    d = cv2.GaussianBlur(np.linalg.norm(np.diff(P, axis=0), axis=2), (0, 0), sigmaX=2.5, sigmaY=0.8)
    d = d * (1 + 0.15 * np.linspace(0, 1, d.shape[0])[:, None])
    return t[0], rs[:-1, 0][dp_path(d)]


def circ_fit(x, y, w):
    A = np.c_[2 * x, 2 * y, np.ones_like(x)]
    sol = np.linalg.lstsq(A * w[:, None], (x * x + y * y) * w, rcond=None)[0]
    return sol[0], sol[1], np.sqrt(sol[2] + sol[0] ** 2 + sol[1] ** 2)


def fit_track(w):
    """Outer edge of the printed minute track in the bezel-normalised photo w: a circle (robust fit).
    The dial sits ~3 px below the bezel centre in the photos, so it is fitted as its own circle."""
    th, rr = tk_ring(w, (CX, CY), INC * TKR, 0.95, 1.02)
    x = CX + rr * np.cos(th)
    y = CY + rr * np.sin(th)
    wt = np.ones_like(x)
    for _ in range(8):
        cx, cy, r = circ_fit(x, y, wt)
        res = np.abs(np.hypot(x - cx, y - cy) - r)
        sg = max(0.8, 1.4826 * np.median(res))
        wt = np.clip(1 - (res / (3 * sg)) ** 2, 0, 1) ** 2
    return cx, cy, r


def circle_affine(ell, rad):
    """src -> canonical: ellipse becomes the circle of radius rad centred on (500,1000)."""
    (ex, ey), (ma, mi), ang = ell
    a = np.deg2rad(ang)
    c, s_ = np.cos(a), np.sin(a)
    Rm = np.array([[c, s_], [-s_, c]])
    L = Rm.T @ np.diag([rad / (ma / 2), rad / (mi / 2)]) @ Rm
    t = np.array([CX, CY]) - L @ np.array([ex, ey])
    return np.hstack([L, t[:, None]]).astype(np.float64)


# ----------------------------------------------------------------------------- measures
def find_cuts(m, win):
    """Seam rows = where the case outline flares out from the strap/lug block."""
    l, t, r, b = win
    H = b - t
    x0 = max(0, int(l - 0.5 * (r - l)))
    x1 = int(r + 0.02 * (r - l))
    wid = np.zeros(m.shape[0], np.float32)
    for y in range(m.shape[0]):
        xs = np.where(m[y, x0:x1])[0]
        wid[y] = (xs[-1] - xs[0] + 1) if len(xs) else 0
    wid = cv2.GaussianBlur(wid[:, None], (1, 0), sigmaX=0.1, sigmaY=2.0)[:, 0]
    d = np.gradient(wid)
    thr_hi = 0.005 * (r - l)
    thr_lo = 0.0018 * (r - l)
    res = []
    for sgn in (-1, 1):
        y = int((t if sgn < 0 else b) + sgn * 0.02 * H)
        seen = False
        while 5 < y < len(wid) - 6:
            g = -sgn * d[y]
            if g > thr_hi:
                seen = True
            elif seen and g < thr_lo:
                break
            y += sgn
        res.append(y)
    return res


def strip_fit(m, y0, y1):
    """Straight-sided strap strip from the widest rows of the mask between y0..y1."""
    ys, ls, rs = [], [], []
    for y in range(min(y0, y1), max(y0, y1)):
        xs = np.where(m[y, 250:750])[0]
        if len(xs):
            ys.append(y)
            ls.append(xs[0] + 250)
            rs.append(xs[-1] + 250)
    ys, ls, rs = map(np.array, (ys, ls, rs))
    w = rs - ls
    ok = w >= 0.93 * np.percentile(w, 90)
    return np.polyfit(ys[ok], ls[ok], 1), np.polyfit(ys[ok], rs[ok], 1)


# ----------------------------------------------------------------------------- analysis
_CACHE = {}


def analyse(i):
    """Case-space version of photo i: warped so that the inner bezel edge is the circle INC at (500,1000),
    the outer flute edge is corrected to OUTC, seams measured."""
    if i in _CACHE:
        return _CACHE[i]
    rgb = np.array(Image.open(src_path(i)).convert("RGB"))
    c0, r0 = GUESS[i]
    ein = fit_inner(rgb, c0, r0)
    fg = fg_mask(rgb)
    M = circle_affine(ein, INC)
    w = cv2.warpAffine(rgb, M, (CW, CH), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    wf = (cv2.warpAffine(fg * 255, M, (CW, CH), flags=cv2.INTER_LINEAR) > 127).astype(np.uint8)
    tk = fit_track(w)
    # outer flute edge: measured in the warped photo, then corrected radially to OUTC
    t, rs, E = energy_polar(w, (CX, CY), INC * 0.95, INC * 1.5)
    path = edge_path(E, -1, int(INC * 0.17 / 0.5), int(INC * 0.45 / 0.5))
    rout = fit_ell(t[::2][:len(path)], rs[path], (CX, CY), iters=8)
    rout_m = float(np.mean(np.hypot(rout[1][0], rout[1][1]) / 2 / np.sqrt(2)))
    rout_m = (rout[1][0] + rout[1][1]) / 4
    X, Y = np.meshgrid(np.arange(CW, dtype=np.float64), np.arange(CH, dtype=np.float64))
    dx, dy = X - CX, Y - CY
    rho = np.hypot(dx, dy)
    th = np.arctan2(dy, dx)
    D_ = rout_m - OUTC
    rsrc = np.where(rho <= INC, rho,
                    np.where(rho <= OUTC, INC + (rho - INC) * (rout_m - INC) / (OUTC - INC),
                             rho + D_ * np.maximum(0, 1 - (rho - OUTC) / DECAY)))
    sx = (CX + rsrc * np.cos(th)).astype(np.float32)
    sy = (CY + rsrc * np.sin(th)).astype(np.float32)
    w = cv2.remap(w, sx, sy, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    wf = (cv2.remap(wf.astype(np.float32), sx, sy, cv2.INTER_LINEAR, borderValue=0) > 0.5).astype(np.uint8)
    win = (CX - OUTC, CY - OUTC, CX + OUTC, CY + OUTC)
    ct, cb = find_cuts(wf, win)
    lt, rt = strip_fit(wf, ct - 220, ct - 30)
    lb, rb = strip_fit(wf, cb + 30, cb + 220)
    wt_ = np.polyval(rt, ct) - np.polyval(lt, ct)
    wb_ = np.polyval(rb, cb) - np.polyval(lb, cb)
    a = dict(id=i, rgb=w, fg=wf, ein=ein, M=M, tk=tk, rout=rout_m, ct=ct, cb=cb, lt=lt, rt=rt, lb=lb, rb=rb,
             ls=(wt_ + wb_) / 2, ctc=(np.polyval(rt, ct) + np.polyval(lt, ct)) / 2,
             cbc=(np.polyval(rb, cb) + np.polyval(lb, cb)) / 2, btop=int(round(CY - OUTC)), bbot=int(round(CY + OUTC)))
    _CACHE[i] = a
    return a


# ----------------------------------------------------------------------------- piecewise map
def piece_arrays(a, canon):
    """Per canvas row: source row (warped space), horizontal scale and strap centre."""
    CT, CB = canon["CT"], canon["CB"]
    ss = canon["lug"] / a["ls"]
    bt, bb = a["btop"], a["bbot"]
    Y = np.arange(CH, dtype=np.float64)
    yw = np.empty(CH)
    hs = np.empty(CH)
    xc = np.empty(CH)
    for k, yy in enumerate(Y):
        if yy < CT:
            yw[k] = a["ct"] - (CT - yy) / ss
            hs[k] = ss
            xc[k] = a["ctc"]
        elif yy < bt:
            u = (yy - CT) / (bt - CT)
            yw[k] = a["ct"] + u * (bt - a["ct"])
            hs[k] = ss + u * (1 - ss)
            xc[k] = a["ctc"] + u * (CX - a["ctc"])
        elif yy <= bb:
            yw[k] = yy
            hs[k] = 1.0
            xc[k] = CX
        elif yy < CB:
            u = (yy - bb) / (CB - bb)
            yw[k] = bb + u * (a["cb"] - bb)
            hs[k] = 1 + u * (ss - 1)
            xc[k] = CX + u * (a["cbc"] - CX)
        else:
            yw[k] = a["cb"] + (yy - CB) / ss
            hs[k] = ss
            xc[k] = a["cbc"]
    return Y, yw, hs, xc


def arcs(bt, bb, shift=0.0):
    """Outer bezel arc rows (top, bottom) per canvas column: the outer flute circle."""
    X = np.arange(CW, dtype=np.float64)
    k = np.sqrt(np.clip(1 - ((X - CX) / OUTC) ** 2, 0, 1))
    return CY - (CY - bt - shift) * k, CY + (bb + shift - CY) * k


def canvas_maps(a, canon, clamp_arcs=None, xclamp=None):
    Y, yw, hs, xc = piece_arrays(a, canon)
    X = np.arange(CW, dtype=np.float64)
    yy = np.repeat(Y[:, None], CW, 1)
    if clamp_arcs is not None:
        at, ab = clamp_arcs
        yy = np.where(yy < CY, np.minimum(yy, at[None, :]), np.maximum(yy, ab[None, :]))
    Xe = np.repeat(X[None, :], CH, 0)
    if xclamp is not None:
        inz = (Y >= canon["CT"] - 1) & (Y <= canon["CB"] + 1)
        xcl = np.broadcast_to(np.asarray(xclamp, np.float64), Y.shape)[:, None]
        Xe = np.where(inz[:, None], np.clip(Xe, CX - xcl, CX + xcl), Xe)
    wy = np.interp(yy, Y, yw)
    h = np.interp(yy, Y, hs)
    c = np.interp(yy, Y, xc)
    wx = c + (Xe - CX) / h
    return wx, wy


def sample(a, wx, wy, kind):
    if kind == "rgb":
        return cv2.remap(a["rgb"], wx.astype(np.float32), wy.astype(np.float32), cv2.INTER_CUBIC,
                         borderMode=cv2.BORDER_REPLICATE)
    return cv2.remap(a["fgsoft"], wx.astype(np.float32), wy.astype(np.float32), cv2.INTER_LINEAR, borderValue=0)


def sharpen(col):
    bl = cv2.GaussianBlur(col, (0, 0), 1.3)
    return np.clip(col + 0.4 * (col - bl), 0, 255)


def disc(r, ss=4):
    im = Image.new("L", (CW * ss, CH * ss), 0)
    ImageDraw.Draw(im).ellipse([(CX - r) * ss, (CY - r) * ss, (CX + r) * ss - 1, (CY + r) * ss - 1], fill=255)
    return np.asarray(im.resize((CW, CH), Image.LANCZOS), np.float32) / 255.0


def to_rgba(col, alpha):
    return Image.fromarray(np.dstack([col.astype(np.uint8), (np.clip(alpha, 0, 1) * 255 + 0.5).astype(np.uint8)]), "RGBA")


# ----------------------------------------------------------------------------- layers
def dial_layer(i):
    """Dial centred on its own track (= hands axis), scaled so the track edge lands on TKC, cut at RCUT."""
    a = analyse(i)
    rgb = np.array(Image.open(src_path(i)).convert("RGB"))
    cx, cy, r = a["tk"]
    k = TKC / r
    S = np.array([[k, 0, CX - k * cx], [0, k, CY - k * cy], [0, 0, 1]])
    Md = (S @ np.vstack([a["M"], [0, 0, 1]]))[:2]
    col = cv2.warpAffine(rgb, Md, (CW, CH), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return to_rgba(sharpen(col.astype(np.float32)), disc(RCUT))


def strip_alpha(a):
    """Warped-space strap strip (straight sides, inset 2 px, valid rows only)."""
    h, w = CH, CW
    yy = np.arange(h, dtype=np.float64)[:, None]
    xx = np.arange(w, dtype=np.float64)[None, :]
    out = np.zeros((h, w), np.float32)
    for sgn in (-1, 1):
        lo, ro = (a["lt"], a["rt"]) if sgn < 0 else (a["lb"], a["rb"])
        ref = a["ct"] if sgn < 0 else a["cb"]
        L = np.polyval(lo, yy) + 2.5
        Rr = np.polyval(ro, yy) - 2.5
        zone = (yy < ref) if sgn < 0 else (yy >= ref)
        col = a["fg"][:, 490:510].mean(1) > 0.5
        rows = np.where(col & ((np.arange(h) < ref) if sgn < 0 else (np.arange(h) >= ref)))[0]
        if len(rows) == 0:
            continue
        lim = rows.min() if sgn < 0 else rows.max()
        valid = (yy >= lim) if sgn < 0 else (yy <= lim)
        inside = ramp(xx, L - 0.5, L + 0.5) * (1 - ramp(xx, Rr - 0.5, Rr + 0.5))
        out = np.maximum(out, (inside * zone * valid).astype(np.float32))
    return out


def case_layer(a, canon):
    CT, CB = canon["CT"], canon["CB"]
    lw = canon["lug"] / 2
    yy = np.arange(CH, dtype=np.float32)[:, None]
    xx = np.arange(CW, dtype=np.float32)[None, :]
    wx, wy = canvas_maps(a, canon)
    a["fgsoft"] = cv2.GaussianBlur(cv2.erode(a["fg"], np.ones((3, 3), np.uint8),
                                             iterations=EROSION.get(a["id"], 2)).astype(np.float32), (0, 0), 0.8)
    rgb = sample(a, wx, wy, "rgb")
    al = np.clip((sample(a, wx, wy, "mask") - 0.55) / 0.3, 0, 1)
    valid = (al > 0.98).astype(np.uint8)
    col = sharpen(np.clip(extend_colors(rgb, cv2.erode(valid, np.ones((3, 3), np.uint8)), 6), 0, 255))
    opening = disc(RO)
    zone_case = ramp(yy, CT - 0.5, CT + 0.5) * (1 - ramp(yy, CB - 0.5, CB + 0.5))
    band_w = 1 - ramp(np.abs(xx - CX), lw - 2, lw - 1)
    t_arc, b_arc = arcs(a["btop"], a["bbot"], 0.0)
    t_arc = t_arc[None, :] - 3
    b_arc = b_arc[None, :] + 3
    rows_t = ramp(yy, CT - 1.5, CT - 0.5) * (1 - ramp(yy, t_arc - 0.5, t_arc + 0.5))
    rows_b = ramp(yy, b_arc - 0.5, b_arc + 0.5) * (1 - ramp(yy, CB + 0.5, CB + 1.5))
    cut = np.clip(band_w * (rows_t + rows_b), 0, 1)
    case_a = al * zone_case * (1 - opening) * (1 - cut)
    return to_rgba(col, case_a)


def case_ext(cases):
    """Half-width per row up to which a strap may show beside the lug band: never wider than the
    narrowest case silhouette (so it can't poke out of any case)."""
    ext = np.full(CH, 1e9)
    for im in cases.values():
        al = np.array(im)[..., 3] > 128
        for y in range(CH):
            xs = np.where(al[y])[0]
            if len(xs):
                ext[y] = min(ext[y], CX - xs.min() - 4, xs.max() - CX - 4)
            else:
                ext[y] = 0.0
    return np.clip(ext, 0, 1e9)


def strap_layer(a, canon, deep, ext):
    CT, CB = canon["CT"], canon["CB"]
    lw = canon["lug"] / 2
    yy = np.arange(CH, dtype=np.float32)[:, None]
    xx = np.arange(CW, dtype=np.float32)[None, :]
    Xs = np.arange(CW, dtype=np.float64)
    k = np.sqrt(np.clip(1 - ((Xs - CX) / OUTC) ** 2, 0, 1))
    # end links as photographed between the horns; rows repeat under the own bezel arc
    at = CY - (CY - a["btop"] + 8) * k
    ab = CY + (a["bbot"] - 8 - CY) * k
    # the horn tip chamfer of the source leaks into the strap edge columns right at each seam: there the edge
    # columns are repeated from a few px further in
    Yr = np.arange(CH, dtype=np.float64)
    tap_t = np.clip(1 - (Yr - (CT + 6)) / 20.0, 0, 1) * np.clip((Yr - (CT - 22)) / 14.0, 0, 1)
    tap_b = np.clip(1 - ((CB - 6) - Yr) / 20.0, 0, 1) * np.clip(((CB + 22) - Yr) / 14.0, 0, 1)
    xcl = lw - 3 - 17.0 * np.maximum(tap_t, tap_b)
    wx, wy = canvas_maps(a, canon, (at, ab), xclamp=xcl)
    rgb = sample(a, wx, wy, "rgb").astype(np.float32)
    a["fgsoft"] = cv2.GaussianBlur(cv2.erode(a["fg"], np.ones((3, 3), np.uint8), iterations=4).astype(np.float32),
                                   (0, 0), 0.8)
    valid = (sample(a, wx, wy, "mask") > 0.97).astype(np.uint8)
    col = sharpen(np.clip(extend_colors(rgb, cv2.erode(valid, np.ones((3, 3), np.uint8)), 90), 0, 255))
    sa = strip_alpha(a)
    wxs, wys = canvas_maps(a, canon)
    sa_c = cv2.remap(sa, wxs.astype(np.float32), wys.astype(np.float32), cv2.INTER_LINEAR, borderValue=0)
    # the lug tip highlight leaks into the 1-2 rows above each seam: pull the strap edges in a few px there
    wseam = np.clip(1 - np.abs(yy - CT + 2) / 12.0, 0, 1) * (yy < CT) + np.clip(1 - np.abs(yy - CB - 2) / 12.0, 0, 1) * (yy >= CB)
    sa_c = sa_c * (1 - wseam) + cv2.erode(sa_c, np.ones((1, 11), np.uint8)) * wseam
    zone_case = ramp(yy, CT - 0.5, CT + 0.5) * (1 - ramp(yy, CB - 0.5, CB + 0.5))
    dt, db = deep
    dtop, dbot = arcs(dt, db, 0.0)
    e = np.clip(ext, lw + 3, lw + 70)[:, None]
    band_s = 1 - ramp(np.abs(xx - CX), e - 1, e)
    rows_s = (ramp(yy, CT - 1.5, CT - 0.5) * (1 - ramp(yy, dtop[None, :] + 0.5, dtop[None, :] + 1.5))
              + ramp(yy, dbot[None, :] - 1.5, dbot[None, :] - 0.5) * (1 - ramp(yy, CB + 0.5, CB + 1.5)))
    strap_a = np.maximum(sa_c * (1 - zone_case), np.clip(rows_s * band_s, 0, 1))
    rows = np.where(strap_a.max(1) > 0.5)[0]
    top_end, bot_end = rows[0], rows[-1]
    fade = 150.0
    f_top = ramp(yy, top_end, top_end + fade)
    f_bot = 1 - ramp(yy, bot_end - fade, bot_end)
    strap_a = strap_a * np.where(yy < CY, f_top, f_bot)
    return to_rgba(col, strap_a)


def shadow_layer():
    ins = disc(RO + 2)
    outside = 1 - ins
    M = np.float32([[1, 0, 3], [0, 1, 6]])
    sh = cv2.GaussianBlur(cv2.warpAffine(outside, M, (CW, CH), borderValue=1), (0, 0), 8)
    near = cv2.GaussianBlur(outside, (0, 0), 3)
    a = np.clip(0.34 * sh * ins + 0.09 * near * ins, 0, 0.45)
    return Image.fromarray(np.dstack([np.zeros((CH, CW, 3), np.uint8), (a * 255).astype(np.uint8)]), "RGBA")


def stack(layers, bg=(0, 0, 0, 255)):
    base = Image.new("RGBA", (CW, CH), bg)
    for im in layers:
        base.alpha_composite(im)
    return base


# ----------------------------------------------------------------------------- main
# (case, dial, strap) deliberately mixing sources. Sources used: case acero = photo 05 (neutral grey glass ring;
# the blue / sky photos tint the ring), oro amarillo = 07, oro rosa = 08; extensibles: President acero 01,
# President oro rosa 03, Jubilee acero 02, Jubilee oro amarillo 07, Jubilee oro rosa 08; dials: all eight.
MIXES = [m for m in [
    ("05", "03", "03"), ("05", "07", "07"), ("05", "04", "08"), ("05", "06", "01"),
    ("07", "01", "01"), ("07", "05", "02"), ("07", "03", "08"), ("07", "02", "03"),
    ("08", "04", "08"), ("08", "01", "02"), ("08", "02", "01"), ("08", "05", "07"),
    ("08", "07", "03"), ("05", "08", "02"), ("07", "06", "07"), ("08", "03", "01"),
    ("05", "02", "03"), ("07", "04", "01"),
] if m[0] in CASE_IDS and m[2] in STRAP_IDS]


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    AC = {i: analyse(i) for i in CASE_IDS}
    AS = {i: analyse(i) for i in STRAP_IDS}
    parts = list(AC.values()) + list(AS.values())
    canon = dict(lug=float(np.median([a["ls"] for a in parts])),
                 CT=float(np.median([a["ct"] for a in parts])),
                 CB=float(np.median([a["cb"] for a in parts])))
    print("canon", canon, "INC", INC, "OUTC", OUTC, "TKC", round(TKC, 1), "RO", round(RO, 1))
    for i in ALL_IDS:
        a = analyse(i)
        print(i, "ct", a["ct"], "cb", a["cb"], "lug", round(a["ls"]), "rout", round(a["rout"], 1),
              "track dx,dy,r", [round(a["tk"][0] - CX, 1), round(a["tk"][1] - CY, 1), round(a["tk"][2], 1)])
    deep = (max(a["btop"] for a in parts) + 12, min(a["bbot"] for a in parts) - 12)
    os.makedirs(OUT, exist_ok=True)
    shadow = shadow_layer()
    L = {"case": {}, "dial": {}, "strap": {}}
    for i in DIAL_IDS:
        L["dial"][i] = dial_layer(i)
    cases0 = {i: case_layer(a, canon) for i, a in AC.items()}
    ext = case_ext(cases0)
    L["case"] = cases0
    for i, a in AS.items():
        L["strap"][i] = strap_layer(a, canon, deep, ext)
    if mode in ("export", "all"):
        os.makedirs(WEB, exist_ok=True)
        for i in CASE_IDS:
            L["case"][i].save(os.path.join(WEB, f"case-dd-{i}.webp"), "WEBP", quality=Q, method=6)
        for i in DIAL_IDS:
            L["dial"][i].save(os.path.join(WEB, f"dial-dd-{i}.webp"), "WEBP", quality=Q, method=6)
        for i in STRAP_IDS:
            L["strap"][i].save(os.path.join(WEB, f"strap-dd-{i}.webp"), "WEBP", quality=Q, method=6)
        shadow.save(os.path.join(WEB, "shadowdial.webp"), "WEBP", quality=Q, method=6)
    if mode in ("export", "sheets", "all"):
        sheets(L, shadow)
    print("ok")


def sheets(L, shadow):
    tiles = []
    for c, d, s in MIXES:
        im = stack([L["strap"][s], L["dial"][d], shadow, L["case"][c]]).convert("RGB")
        tiles.append(im.crop((50, 330, 950, 1670)).resize((300, 447), Image.LANCZOS))
    cols = 6
    rows = (len(tiles) + cols - 1) // cols
    sh = Image.new("RGB", (300 * cols, 447 * rows), "black")
    for k, t in enumerate(tiles):
        sh.paste(t, ((k % cols) * 300, (k // cols) * 447))
    sh.save(os.path.join(OUT, "mezclas.jpg"), quality=90)
    cells = []
    for i in CASE_IDS:
        cells.append(("case dd-" + i, stack([L["case"][i]])))
    for i in DIAL_IDS:
        cells.append(("dial dd-" + i, stack([L["dial"][i], shadow])))
    for i in STRAP_IDS:
        cells.append(("strap dd-" + i, stack([L["strap"][i]])))
    cols = 8
    rows = (len(cells) + cols - 1) // cols
    cw, ch = 250, 420
    sh = Image.new("RGB", (cw * cols, ch * rows), "black")
    dr = ImageDraw.Draw(sh)
    for k, (name, im) in enumerate(cells):
        t = im.convert("RGB").crop((0, 250, 1000, 1750)).resize((cw - 6, int((cw - 6) * 1.5)), Image.LANCZOS)
        x, y = (k % cols) * cw, (k // cols) * ch
        sh.paste(t, (x + 3, y + 20))
        dr.text((x + 6, y + 4), name, fill=(255, 80, 80))
    sh.save(os.path.join(OUT, "catalogo.jpg"), quality=90)


if __name__ == "__main__":
    sys.exit(main())
