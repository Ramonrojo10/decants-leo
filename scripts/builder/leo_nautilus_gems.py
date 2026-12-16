#!/usr/bin/env python3
"""Cajas Nautilus con bisel de gemas (piedras + aro metalico interior) para el armador.

Entrada : fotos-leo/nautilus/nuevas-dic/enderezadas/<foto>.png   (1440x1920, frente recto)
Salida  : public/builder/leo/nautilus/case-<id>.webp              (lienzo 1000x2000)
          fotos-leo/nautilus/nuevas-dic/partes/<id>/case.png      (capa sin comprimir)
          fotos-leo/nautilus/nuevas-dic/partes/mezclas.jpg        (hoja de revision sobre negro)

uso:  python scripts/builder/leo_nautilus_gems.py naut-20 naut-21=naut-25-v1 naut-24 [--sheet]
      cada argumento es  <id>  o  <id>=<archivo sin extension>  (por defecto el archivo se llama como el id)

Reusa de leo_nautilus_split.py: mascara de fondo, geometria de la caja, cortes de asas, warps
vertical/horizontal y la apertura canonica (la del lienzo comun), de modo que las 19 esferas
existentes encajan. Diferencias con las cajas normales:

 * La abertura de la esfera se busca en el ARO INTERIOR de metal (no en las piedras): se ajusta
   el contorno canonico (extraido de case-naut-08.webp) a la foto maximizando el borde
   esfera -> metal, y se refina con programacion dinamica en una banda estrecha.
 * Ese borde se lleva al contorno canonico menos 3 px y el hueco se recorta 1.5 px mas
   adentro de ese borde: no queda hueco ni rastro de la esfera original, y las esferas
   existentes (que llegan 22 px bajo la caja) lo cubren por completo.
 * El color del metal se iguala al de la correa de acero (naut-03) o de oro rosa (naut-08) en las
   filas de corte, solo sobre el metal: las piedras no se tocan.
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leo_nautilus_split as M  # noqa: E402

ROOT = M.ROOT
SRC = os.path.join(ROOT, "fotos-leo", "nautilus", "nuevas-dic", "enderezadas")
PART = os.path.join(ROOT, "fotos-leo", "nautilus", "nuevas-dic", "partes")
WEB = os.path.join(ROOT, "public", "builder", "leo", "nautilus")
Q = 85
CW, CH, CX0, CY0, NB = M.CW, M.CH, M.CX0, M.CY0, M.NB
YT, YB = 541, 1471                      # filas de corte canonicas
DT, DB = CY0 - YT, YB - CY0             # 459 / 471
INSET = 24.5                            # borde del aro = apertura canonica (hueco existente) - 24.5 px
HOLE_IN = 1.5                           # el hueco se recorta 1.5 px dentro del borde del aro
CASE_OF = {"rose": "naut-08", "steel": "naut-03"}   # correa de referencia por material


def webp_rgba(name):
    return np.array(Image.open(os.path.join(WEB, name)).convert("RGBA"))


# --------------------------------------------------------------------------- canon
def canon():
    """Apertura canonica (hueco de las cajas existentes), anchos de asa en los cortes."""
    al = webp_rgba("case-naut-08.webp")[..., 3] > 127
    band = np.zeros_like(al)
    band[YT + 1:YB] = True
    op = (~al) & band
    n, lab = cv2.connectedComponents(op.astype(np.uint8), connectivity=4)
    hole = (lab == lab[int(CY0), int(CX0)]).astype(np.uint8)
    sd = (cv2.distanceTransform(hole, cv2.DIST_L2, 5) -
          cv2.distanceTransform(1 - hole, cv2.DIST_L2, 5)).astype(np.float32)  # >0 dentro
    cnt, _ = cv2.findContours((sd > INSET).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cnt, key=cv2.contourArea)[:, 0, :].astype(np.float64)
    R_edge = M.radii_table(c - [CX0, CY0])          # contorno del aro (canvas)
    wt, wb = [], []
    for f in sorted(os.listdir(WEB)):
        if f.startswith("case-naut-") and f[10:12] != "20":
            a = webp_rgba(f)[..., 3] > 127
            wt.append(M.row_width(a.astype(np.uint8), YT + 4, YT + 10))
            wb.append(M.row_width(a.astype(np.uint8), YB - 10, YB - 4))
    return sd, R_edge, float(np.median(wt)), float(np.median(wb))


# --------------------------------------------------------------------------- aro interior
def rim_edge(rgb, geo, s, R_edge):
    """Contorno esfera->metal del aro interior. Ajusta el contorno canonico (cx,cy,escala x/y)
    y refina con DP en una banda de +-9 px."""
    L = cv2.GaussianBlur(cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)[..., 0].astype(np.float32), (0, 0), 1.2)
    th = np.linspace(0, 2 * np.pi, NB, endpoint=False)
    c, sn = np.cos(th), np.sin(th)
    ks = np.arange(-8, 9, 1.0)

    def sample(p, ks_):
        cx, cy, sx, sy = p
        rr = R_edge / s  # radio canonico en px de la foto
        bx, by = rr * c * sx, rr * sn * sy
        nr = np.hypot(bx, by)
        ux, uy = bx / nr, by / nr
        X = (cx + bx[:, None] + ux[:, None] * ks_[None]).astype(np.float32)
        Y = (cy + by[:, None] + uy[:, None] * ks_[None]).astype(np.float32)
        return cv2.remap(L, X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE), X, Y

    def score(p):
        P, _, _ = sample(p, np.array([-4.0, 4.0]))
        d = P[:, 1] - P[:, 0]            # sube hacia fuera: esfera oscura -> metal claro
        return float(np.minimum(np.clip(d, 0, None), 30).mean())

    # centro inicial: eje de la caja y centro del hueco aproximado
    p = np.array([geo["cx"], geo["yc"], 1.0, 1.0])
    best = score(p)
    steps = np.array([12.0, 12.0, 0.03, 0.03])
    lo = np.array([p[0] - 60, p[1] - 80, 0.9, 0.9])
    hi = np.array([p[0] + 60, p[1] + 80, 1.12, 1.12])
    for _ in range(80):
        imp = False
        for i in range(4):
            for dd in (-1, 1):
                q = p.copy()
                q[i] = np.clip(q[i] + dd * steps[i], lo[i], hi[i])
                sq = score(q)
                if sq > best + 1e-6:
                    p, best, imp = q, sq, True
        if not imp:
            steps *= 0.5
            if steps[0] < 0.3:
                break
    # refinar: DP en la banda
    P, X, Y = sample(p, ks)
    d = np.zeros_like(P)
    d[:, 2:-2] = P[:, 4:] - P[:, :-4]
    Ed = np.clip(d, 0, None)
    Ed = np.minimum(Ed, np.percentile(Ed, 97)) / max(np.percentile(Ed, 97), 1e-3)
    cost = -Ed + 0.04 * np.abs(ks[None]) / 8
    T = np.concatenate([cost, cost, cost], 0)
    n, Rn = T.shape
    acc = np.zeros_like(T)
    bk = np.zeros(T.shape, np.int16)
    acc[0] = T[0]
    for i in range(1, n):
        bestv = acc[i - 1].copy()
        arg = np.zeros(Rn, np.int16)
        for dsh, pen in ((-1, 0.06), (1, 0.06), (-2, 0.25), (2, 0.25)):
            sh = np.full(Rn, 1e9, np.float32)
            if dsh > 0:
                sh[dsh:] = acc[i - 1][:-dsh] + pen
            else:
                sh[:dsh] = acc[i - 1][-dsh:] + pen
            m = sh < bestv
            bestv = np.where(m, sh, bestv)
            arg = np.where(m, dsh, arg)
        acc[i] = bestv + T[i]
        bk[i] = arg
    j = int(np.argmin(acc[-1]))
    path = np.zeros(n, int)
    path[-1] = j
    for i in range(n - 1, 0, -1):
        path[i - 1] = path[i] - bk[i][path[i]]
    kk = ks[path[NB:2 * NB]]
    kk = np.convolve(np.pad(kk, 24, mode="wrap"), np.ones(49) / 49, "valid")[:NB]
    xs = np.array([X[i, :].mean() for i in range(NB)])  # centro de banda
    r0 = np.hypot(R_edge / s * c * p[2], R_edge / s * sn * p[3])
    ux, uy = R_edge / s * c * p[2] / r0, R_edge / s * sn * p[3] / r0
    pts = np.stack([p[0] + (R_edge / s * c * p[2]) + ux * kk, p[1] + (R_edge / s * sn * p[3]) + uy * kk], 1)
    return pts, p, best


# --------------------------------------------------------------------------- color
def lin(x):
    return M.to_lin(x)


def metal_mask(col):
    """1 en metal, 0 en piedras (azules, fucsia/rubi, oscuras saturadas)."""
    f = col.astype(np.float32)
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    stone = (b > r + 8) | ((g < r - 55) & (g < b - 10)) | ((f.max(2) < 70))
    st = cv2.dilate(stone.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    st = cv2.GaussianBlur(st.astype(np.float32), (0, 0), 1.5)
    return 1 - np.clip(st * 1.4, 0, 1)


REG = ((547, 590), (1425, 1466))   # filas junto a los cortes (asas), columnas 300..700


def ref_metal(mat):
    """mediana lineal del metal en las filas de corte de la caja de referencia (naut-08 oro rosa /
    naut-03 acero), que ya esta igualada a su correa."""
    a = webp_rgba("case-%s.webp" % CASE_OF[mat]).astype(np.float32)
    v = np.concatenate([a[y0:y1, 300:700][a[y0:y1, 300:700, 3] > 250][:, :3] for y0, y1 in REG])
    return np.median(lin(v), 0)


# --------------------------------------------------------------------------- proceso
def build(pid, fname, C, debug=False):
    sd_h, R_edge, WLt, WLb = C
    rgb = np.array(Image.open(os.path.join(SRC, fname + ".png")).convert("RGB"))
    hard = M.fg_mask(rgb)
    geo = M.case_geom(hard)
    pts, fitp, sc = rim_edge(rgb, geo, (M.CASE_MM * M.PX_PER_MM / 2) / geo["hc"], R_edge)
    cx, cy = M.poly_centroid(pts)
    yt, yb = M.find_cuts(rgb, cx, cy, geo["hc"])
    hcg = geo["hc"]
    if not 1.08 * hcg <= yb - cy <= 1.17 * hcg:   # corte inferior mal elegido (las piedras dan bordes fuertes)
        g_ = cv2.GaussianBlur(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32), (0, 0), 1.2)
        gy_ = np.abs(cv2.Sobel(g_, cv2.CV_32F, 0, 1))
        prof = sum(gy_[:, int(cx + a_ * hcg):int(cx + b_ * hcg)].mean(1) for a_, b_ in ((-0.58, -0.42), (0.42, 0.58)))
        ys_ = np.arange(int(cy + 1.08 * hcg), int(cy + 1.17 * hcg))
        yb = int(ys_[np.argmax(prof[ys_])])
    s = (M.CASE_MM * M.PX_PER_MM / 2) / geo["hc"]
    dt, db = (cy - yt) * s, (yb - cy) * s
    print("%s <- %s  hc=%.1f s=%.4f dial centre=(%.1f,%.1f) cuts=%d/%d edge score=%.1f fit=%s"
          % (pid, fname, geo["hc"], s, cx, cy, yt, yb, sc, np.round(fitp, 3).tolist()))

    rel = (pts - [cx, cy]) * s
    rel[:, 1] = M.fwd_vert(rel[:, 1], dt, db, DT, DB)
    R_src = M.radii_table(rel)

    wl_t = (M.row_width(hard, yt + 4, yt + 10) or 0) * s
    ws_t = (M.row_width(hard, yt - 10, yt - 4) or 0) * s
    wl_b = (M.row_width(hard, yb - 10, yb - 4) or 0) * s
    ws_b = (M.row_width(hard, yb + 4, yb + 10) or 0) * s
    clipf = lambda v: float(np.clip(v, 0.88, 1.12))
    f_tc, f_ts = clipf(WLt / wl_t), clipf(WLt / ws_t)
    f_bc, f_bs = clipf(WLb / wl_b), clipf(WLb / ws_b)

    uu, vv = np.meshgrid(np.arange(CW, dtype=np.float32), np.arange(CH, dtype=np.float32))
    dx, dy = uu - CX0, vv - CY0
    ang = np.arctan2(dy, dx)
    rr = np.hypot(dx, dy)
    Rc_map = M.polar_interp(R_edge, ang).astype(np.float32)
    target_w = M.CASE_MM * M.PX_PER_MM

    h0, w0 = hard.shape
    nw, nh = int(round(w0 * s)), int(round(h0 * s))
    rgb_s = cv2.resize(rgb, (nw, nh), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    hs = (cv2.resize(hard.astype(np.float32), (nw, nh), interpolation=cv2.INTER_AREA) > 0.5).astype(np.uint8)
    er = cv2.erode(hs, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    alpha_s = cv2.GaussianBlur(er.astype(np.float32), (0, 0), 0.9)
    inner = cv2.erode(hs, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    rgb_s = M.extend_colors(rgb_s, inner, 3)

    r_src = M.polar_interp(R_src, ang).astype(np.float32)
    rfar = np.maximum(r_src, Rc_map) + 0.25 * target_w / 2
    r_in = np.where(rr <= Rc_map, rr * r_src / np.maximum(Rc_map, 1e-3),
                    np.where(rr < rfar, r_src + (rr - Rc_map) * (rfar - r_src) / (rfar - Rc_map), rr))
    k = r_in / np.maximum(rr, 1e-3)
    dx2, dy2 = dx * k, dy * k
    dy3 = M.inv_vert(dy2, dt, db, DT, DB)
    fx = M.hscale(dy2, f_ts, f_tc, f_bs, f_bc, DT, DB)
    mapx = (cx * s + dx2 / fx).astype(np.float32)
    mapy = (cy * s + dy3).astype(np.float32)
    warp = cv2.remap(rgb_s.astype(np.float32) * alpha_s[..., None], mapx, mapy, cv2.INTER_LANCZOS4,
                     borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    a = np.clip(cv2.remap(alpha_s, mapx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0), 0, 1)
    col = np.clip(np.where(a[..., None] > 1e-3, warp / np.maximum(a, 1e-3)[..., None], 0), 0, 255).astype(np.float32)

    band = ((vv >= YT) & (vv <= YB)).astype(np.float32)
    hole = np.clip(sd_h - (INSET - HOLE_IN) + 0.5, 0, 1)   # el hueco se come HOLE_IN px del aro (borde en sd=INSET)

    # --- color: igualar metal a la correa de referencia en las filas de corte
    metal_ref_mask = metal_mask(col)
    sel = np.zeros((CH, CW), bool)
    for y0, y1 in REG:
        sel[y0:y1, 300:700] = True
    px = col[sel & (a > 0.99) & (metal_ref_mask > 0.99)]
    med = np.median(lin(px), 0)
    mat = "rose" if px[:, 0].mean() - px[:, 2].mean() > 28 else "steel"
    tgt = ref_metal(mat)
    g = np.clip(tgt / np.maximum(med, 1e-6), 0.6, 1.7)
    print("   metal %s  gain %s" % (mat, np.round(g, 3).tolist()))
    w = metal_mask(col)[..., None]
    out = lin(col) * (1 + (g - 1) * w)
    col_n = M.unsharp(M.to_srgb(out))

    case_a = a * band * (1 - hole)
    # decontaminar el borde exterior: el color de los pixeles con alpha < 1 viene de extend_colors (sin blanco)
    rgba = np.dstack([np.clip(col_n, 0, 255), np.clip(case_a, 0, 1) * 255]).astype(np.uint8)
    os.makedirs(os.path.join(PART, pid), exist_ok=True)
    Image.fromarray(rgba).save(os.path.join(PART, pid, "case.png"), optimize=True)
    Image.fromarray(rgba).save(os.path.join(WEB, "case-%s.webp" % pid), "WEBP", quality=Q, method=6)
    if debug:
        o = rgb.copy()
        cv2.polylines(o, [pts.astype(np.int32)], True, (0, 255, 0), 1)
        Image.fromarray(o).save(os.path.join(PART, "dbg-%s.png" % pid))
    return rgba


# --------------------------------------------------------------------------- hoja
def sheet(ids):
    def L(kind, i):
        return np.array(Image.open(os.path.join(WEB, "%s-%s.webp" % (kind, i))).convert("RGBA")).astype(np.float32) / 255

    sh = L("shadowdial", "")[..., :] if False else np.array(Image.open(os.path.join(WEB, "shadowdial.webp")).convert("RGBA")).astype(np.float32) / 255
    dials = ["naut-02", "naut-05", "naut-09", "naut-12", "naut-07"]
    straps = ["naut-03", "naut-08", "naut-05", "naut-17", "naut-15", "naut-16"]
    tiles = []
    k = 0
    for cid in ids:
        for j, d in enumerate(dials[:5]):
            st = straps[(k) % len(straps)]
            k += 1
            cv = np.zeros((CH, CW, 3), np.float32)
            for lay in (L("strap", st), L("dial", d), sh, L("case", cid)):
                al = lay[..., 3:4]
                cv = lay[..., :3] * 255 * al + cv * (1 - al)
            im = Image.fromarray(np.clip(cv, 0, 255).astype(np.uint8)).crop((0, 380, 1000, 1620)).resize((500, 620), Image.LANCZOS)
            tiles.append(im)
    cols = 5
    rows = (len(tiles) + cols - 1) // cols
    S = Image.new("RGB", (500 * cols, 620 * rows), "black")
    for i, t in enumerate(tiles):
        S.paste(t, ((i % cols) * 500, (i // cols) * 620))
    os.makedirs(PART, exist_ok=True)
    S.save(os.path.join(PART, "mezclas.jpg"), quality=92)
    print("hoja ->", os.path.join(PART, "mezclas.jpg"))


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    if not args:
        print(__doc__)
        return 1
    C = canon()
    ids = []
    for a in args:
        pid, _, f = a.partition("=")
        build(pid, f or pid, C, debug="--debug" in argv)
        ids.append(pid)
    if "--sheet" in argv:
        sheet(ids)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
