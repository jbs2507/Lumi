"""Pruebas del extractor de color (RF-05). Ejecutar: python pruebas/test_extractor_color.py"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.extractor_color import convertir_a_lab, calcular_color_principal


def mensaje_de(funcion, *args):
    try:
        funcion(*args)
    except ValueError as error:
        return str(error)
    raise AssertionError("Se esperaba un ValueError y no ocurrió.")


print("PRUEBAS DEL EXTRACTOR DE COLOR")
print("-" * 40)

# Conversión con colores de valor conocido (BGR -> LAB real).
lab = convertir_a_lab(np.array([[0, 0, 0], [255, 255, 255], [0, 0, 255]], dtype=np.uint8))
assert abs(lab[0, 0] - 0) < 1 and abs(lab[0, 1]) < 1 and abs(lab[0, 2]) < 1          # negro
assert abs(lab[1, 0] - 100) < 1 and abs(lab[1, 1]) < 1.5 and abs(lab[1, 2]) < 1.5    # blanco
assert abs(lab[2, 0] - 53.2) < 1.5 and abs(lab[2, 1] - 80.1) < 2 and abs(lab[2, 2] - 67.2) < 2  # rojo puro
print("Correcto: conversión a la escala real de LAB (negro, blanco y rojo)")

# El color principal es el del grupo más grande, no un promedio con los demás.
piel = [[120, 150, 180]] * 80                      # 80 píxeles de un color de piel
sombra_y_reflejo = [[10, 10, 10]] * 10 + [[250, 250, 250]] * 10
color = calcular_color_principal(np.array(piel + sombra_y_reflejo, dtype=np.uint8))
esperado = convertir_a_lab(np.array([[120, 150, 180]], dtype=np.uint8))[0]
assert len(color) == 3
assert all(abs(c - e) < 0.1 for c, e in zip(color, esperado)), (color, esperado)
print("Correcto: ignora sombras y reflejos. Color:", color)

# Dominante con dos tonos de piel mezclados: gana el grupo más grande.
mezcla = [[120, 150, 180]] * 70 + [[90, 110, 140]] * 30
color = calcular_color_principal(np.array(mezcla, dtype=np.uint8))
esperado = convertir_a_lab(np.array([[120, 150, 180]], dtype=np.uint8))[0]
assert all(abs(c - e) < 0.1 for c, e in zip(color, esperado))
print("Correcto: gana el grupo con más píxeles")

# La L es más alta en piel clara que en piel oscura (criterio de T10).
clara = calcular_color_principal(np.full((50, 3), [190, 205, 235], dtype=np.uint8))
oscura = calcular_color_principal(np.full((50, 3), [40, 60, 100], dtype=np.uint8))
assert clara[0] > oscura[0]
print("Correcto: L clara", clara[0], "> L oscura", oscura[0])

# Rangos válidos y resultado repetible (misma entrada, mismo resultado).
rng = np.random.default_rng(1)
grande = rng.integers(100, 200, (50000, 3), dtype=np.uint8)   # más píxeles que el máximo de la muestra
c1, c2 = calcular_color_principal(grande), calcular_color_principal(grande)
assert c1 == c2
assert 0 <= c1[0] <= 100 and -128 <= c1[1] <= 127 and -128 <= c1[2] <= 127
print("Correcto: resultado repetible y dentro de rango")

# Un solo color distinto no debe fallar.
assert len(calcular_color_principal(np.array([[120, 150, 180]], dtype=np.uint8))) == 3

# Errores.
assert mensaje_de(calcular_color_principal, np.empty((0, 3), dtype=np.uint8)) == "La muestra de píxeles está vacía."
assert "forma (N, 3)" in mensaje_de(calcular_color_principal, np.array([[100, 150]]))
assert "entre 0 y 255" in mensaje_de(calcular_color_principal, np.array([[300, 150, 100]]))
assert "No pudimos leer el color" in mensaje_de(calcular_color_principal, np.zeros((20, 3), dtype=np.uint8))
print("Correcto: errores con mensaje en español")

print("\nTodas las pruebas del extractor terminaron correctamente.")