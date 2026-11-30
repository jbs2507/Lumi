"""extractor_color.py — Módulo 2 de Lumi.

Responsabilidad: convertir los colores a LAB y calcular el color principal de
la piel con K-means.
Requisitos relacionados: RF-05.
"""

import cv2
import numpy as np
from sklearn.cluster import KMeans


# Valores iniciales (PLAN.md, sección 6). Se ajustan con las pruebas y los
# cambios se anotan en la tabla de decisiones de PLAN.md.
NUMERO_GRUPOS = 3         # K-means con 3 grupos
L_MINIMO = 15.0           # por debajo de esto: sombra (se descarta)
L_MAXIMO = 95.0           # por encima de esto: reflejo (se descarta)
MAXIMO_PIXELES = 20000    # si hay más píxeles, se usa una muestra (más rápido)
SEMILLA = 42              # para que el resultado se repita siempre igual


def _revisar_pixeles(pixeles):
    """Comprueba que sea una matriz (N, 3) con valores BGR entre 0 y 255."""
    if pixeles is None:
        raise ValueError("No se recibieron píxeles.")

    pixeles = np.asarray(pixeles)

    if pixeles.ndim != 2 or pixeles.shape[1] != 3:
        raise ValueError("Los píxeles deben tener una matriz con forma (N, 3).")

    if len(pixeles) == 0:
        raise ValueError("La muestra de píxeles está vacía.")

    if not np.issubdtype(pixeles.dtype, np.number):
        raise ValueError("Los píxeles deben contener valores numéricos.")

    if not np.all(np.isfinite(pixeles)):
        raise ValueError("Los píxeles contienen valores no válidos.")

    if np.any(pixeles < 0) or np.any(pixeles > 255):
        raise ValueError("Los valores de color deben estar entre 0 y 255.")

    return pixeles


def convertir_a_lab(pixeles):
    """Convierte píxeles BGR a la escala REAL de LAB.

    OpenCV guarda LAB de 0 a 255 para ahorrar espacio; aquí se devuelve a la
    escala normal para que coincida con los datos de entrenamiento:
    L de 0 a 100, a y b aproximadamente de -128 a 127.

    Recibe:
        pixeles: matriz (N, 3) en BGR.

    Devuelve:
        Matriz (N, 3) de decimales con columnas L, a, b.
    """
    pixeles = _revisar_pixeles(pixeles)

    # OpenCV necesita enteros de 8 bits y una imagen (N, 1, 3).
    imagen = np.rint(pixeles).astype(np.uint8).reshape(-1, 1, 3)
    lab_opencv = cv2.cvtColor(imagen, cv2.COLOR_BGR2LAB).reshape(-1, 3)

    lab = lab_opencv.astype(np.float64)
    lab[:, 0] = lab[:, 0] * 100.0 / 255.0   # L: de 0-255 a 0-100
    lab[:, 1] = lab[:, 1] - 128.0           # a: de 0-255 a -128..127
    lab[:, 2] = lab[:, 2] - 128.0           # b: de 0-255 a -128..127

    return lab


def calcular_color_principal(pixeles):
    """Calcula el color principal de la piel (el que más se repite).

    Pasos: convertir a LAB, descartar sombras y reflejos, agrupar con K-means
    (3 grupos) y quedarse con el centro del grupo que tenga más píxeles.

    Recibe:
        pixeles: matriz (N, 3) en BGR (salida de recortar_zonas_piel).

    Devuelve:
        Tupla (L, a, b) en la escala real de LAB.
    """
    lab = convertir_a_lab(pixeles)

    # Descartar píxeles muy oscuros (sombras) o muy brillantes (reflejos).
    util = lab[(lab[:, 0] >= L_MINIMO) & (lab[:, 0] <= L_MAXIMO)]

    if len(util) == 0:
        raise ValueError(
            "No pudimos leer el color de la piel. Prueba con luz natural."
        )

    # Si hay demasiados píxeles, usar una muestra fija (siempre la misma).
    if len(util) > MAXIMO_PIXELES:
        generador = np.random.default_rng(SEMILLA)
        indices = generador.choice(len(util), MAXIMO_PIXELES, replace=False)
        util = util[indices]

    # K-means no puede formar más grupos que colores distintos.
    colores_distintos = len(np.unique(util, axis=0))
    grupos = min(NUMERO_GRUPOS, colores_distintos)

    if grupos == 1:
        centro = util[0]
    else:
        kmeans = KMeans(n_clusters=grupos, n_init=10, random_state=SEMILLA)
        etiquetas = kmeans.fit_predict(util)

        # El grupo con más píxeles es el color principal.
        cantidades = np.bincount(etiquetas, minlength=grupos)
        centro = kmeans.cluster_centers_[int(np.argmax(cantidades))]

    L, a, b = centro
    return (round(float(L), 2), round(float(a), 2), round(float(b), 2))