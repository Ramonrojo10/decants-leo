"""Esfera skeleton abierta (dial-santos-27) a partir de una foto frontal del reloj.

Uso: python3 scripts/builder/santos_skeleton_foto.py <foto>
Medidas tomadas de la foto de 1505 x 1600: centro de manecillas (771, 781).
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

D = Path(__file__).resolve().parents[2] / "public/builder/leo/santos"
SCALE, CX, CY = 0.978, 771.0, 779.5
im = Image.open(sys.argv[1]).convert("RGB")
s = 1 / SCALE
im = im.transform((1000, 2000), Image.AFFINE, (s, 0, CX - 500 * s, 0, s, CY - 1000 * s), Image.BICUBIC)
alpha = np.array(Image.open(D / "dial-santos-15.webp").convert("RGBA"))[..., 3]
Image.fromarray(np.dstack([np.array(im), alpha])).save(D / "dial-santos-27.webp", quality=90, method=6)
