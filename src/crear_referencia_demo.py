"""crear_referencia_demo.py — Genera datos/colores_referencia_DEMO.csv.

*** SOLO PARA PROBAR QUE EL PROGRAMA FUNCIONA DE PRINCIPIO A FIN. ***
*** NO son datos reales: NO sirven para medir la precisión del proyecto. ***

De dónde sale:
  - Los 10 colores de la escala Monk Skin Tone (Monk, Ellis. "Monk Skin Tone
    Scale", 2019, skintone.google; licencia CC BY 4.0). El grupo sale de la
    propia escala: claro = Monk 1-3, medio = Monk 4-6, oscuro = Monk 7-10.
  - La escala NO define el subtono. Aquí se simula moviendo a y b (cálido:
    más amarillo; frío: más rojizo-rosado; neutro: sin mover) y agregando un
    poco de variación al azar con semilla fija. Es una invención para la demo.

Limitación: los colores Monk son muestras digitales; la piel en una foto real
sale con otros valores L, a, b. Un modelo entrenado solo con esto NO es
confiable con fotos reales. Para el proyecto hay que usar fotos etiquetadas
(src/armar_referencia.py) y borrar este archivo y los modelos demo.

Uso, desde lumi/:   python -m src.crear_referencia_demo
"""

import numpy as np
import pandas as pd

from src.clasificador_tono import RUTA_REFERENCIA
from src.extractor_color import convertir_a_lab

SALIDA = RUTA_REFERENCIA.with_name("colores_referencia_DEMO.csv")

MONK = [
    "#f6ede4", "#f3e7db", "#f7ead0", "#eadaba", "#d7bd96",
    "#a07e56", "#825c43", "#604134", "#3a312a", "#292420",
]
GRUPOS = {"claro": MONK[0:3], "medio": MONK[3:6], "oscuro": MONK[6:10]}

# Cuánto se mueven (a, b) para simular cada subtono.
DESPLAZAMIENTO = {"cálido": (-3.0, 5.0), "frío": (4.0, -4.0), "neutro": (0.0, 0.0)}

EJEMPLOS_POR_CELDA = 8     # por cada combinación tono + subtono (72 filas en total)
SEMILLA = 42


def _hex_a_lab(codigo):
    """Convierte un color #RRGGBB a (L, a, b) con el mismo conversor de Lumi."""
    r, g, b = (int(codigo[i:i + 2], 16) for i in (1, 3, 5))
    return convertir_a_lab(np.array([[b, g, r]], dtype=np.uint8))[0]


def crear_referencia_demo():
    """Devuelve la tabla demo (columnas L, a, b, tono, subtono)."""
    azar = np.random.default_rng(SEMILLA)
    filas = []

    for tono, colores in GRUPOS.items():
        bases = [_hex_a_lab(c) for c in colores]

        for subtono, (da, db) in DESPLAZAMIENTO.items():
            for i in range(EJEMPLOS_POR_CELDA):
                L, a, b = bases[i % len(bases)]
                L += azar.normal(0, 1.5)
                a += da + azar.normal(0, 1.0)
                b += db + azar.normal(0, 1.0)
                filas.append((round(float(np.clip(L, 0, 100)), 2),
                              round(float(np.clip(a, -128, 127)), 2),
                              round(float(np.clip(b, -128, 127)), 2),
                              tono, subtono))

    return pd.DataFrame(filas, columns=["L", "a", "b", "tono", "subtono"])


if __name__ == "__main__":
    tabla = crear_referencia_demo()
    tabla.to_csv(SALIDA, index=False, encoding="utf-8")
    print(f"Guardado: {SALIDA}  ({len(tabla)} filas)  <- DATOS DE DEMOSTRACIÓN, NO REALES")
    print(pd.crosstab(tabla["tono"], tabla["subtono"], margins=True).to_string())
