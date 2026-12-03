"""Prueba de la vista previa de rubor y labial."""
import sys
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "src"))

from src.interfaz import a_lab, probar_rubor_y_labial


foto = np.full((300, 300, 3), (145, 165, 185), dtype=np.uint8)
cara = (60, 30, 180, 240)
maquillada = probar_rubor_y_labial(foto, cara, "#C96F5D", "#A85A43")

mejilla = maquillada[174, 182]
labios = maquillada[205, 150]
cambio_mejilla = np.linalg.norm(mejilla.astype(int) - foto[174, 182].astype(int))
cambio_labios = np.linalg.norm(labios.astype(int) - foto[205, 150].astype(int))
cambio_borde = np.linalg.norm(maquillada[174, 80].astype(int) - foto[174, 80].astype(int))
assert 20 < cambio_mejilla < 60
assert 20 < cambio_labios < 60
assert cambio_borde < cambio_mejilla * 0.2
assert abs(a_lab(maquillada)[174, 182, 0] - a_lab(foto)[174, 182, 0]) < 1
assert np.array_equal(maquillada[80, 80], foto[80, 80])
assert np.array_equal(probar_rubor_y_labial(foto, None, "#C96F5D", "#A85A43"), foto)

print("Correcto: color natural en mejillas y labios, sin teñir fuera del rostro.")
