"""simulador_backend.py — SOLO PARA PROBAR LA INTERFAZ.

Imita (con datos de ejemplo) las funciones que Daniela está programando en
detector_piel.py, extractor_color.py, clasificador_tono.py y recomendador.py,
con las mismas firmas. La interfaz lo usa únicamente si esos módulos todavía
no existen, y entonces muestra "MODO DEMO" en pantalla.

NO analiza nada de verdad. Se borra del repositorio cuando se integren los
módulos reales (tarea T16).

Truco para probar el cuadro de error: usa una foto cuyo nombre contenga
"sin_cara" y la interfaz mostrará el mensaje de "no encontramos una cara".
"""
import os
import time

import cv2
import numpy as np

PAUSA = 0.1   # pausa corta dentro de cada paso (la ventana ya espera entre pasos)
_ultima_ruta = ""


def validar_foto(ruta):
    global _ultima_ruta
    _ultima_ruta = os.path.basename(ruta).lower()
    time.sleep(PAUSA)
    if not ruta.lower().endswith((".jpg", ".jpeg", ".png")):
        raise ValueError("Formato no válido. Usa una foto JPG o PNG.")
    # np.fromfile + imdecode sí abre rutas con tildes y eñes en Windows
    imagen = cv2.imdecode(np.fromfile(ruta, dtype=np.uint8), cv2.IMREAD_COLOR)
    if imagen is None:
        raise ValueError("No pudimos abrir la foto. Prueba con otra.")
    return imagen


def validar_imagen(imagen):
    """Igual que validar_foto, pero para la imagen que tomó la cámara (no hay archivo)."""
    time.sleep(PAUSA)
    if imagen is None or imagen.size == 0:
        raise ValueError("No pudimos leer la imagen de la cámara. Prueba de nuevo.")
    return imagen


def detectar_cara(imagen):
    time.sleep(PAUSA)
    if "sin_cara" in _ultima_ruta:
        raise ValueError("No encontramos una cara. Prueba con una foto de frente.")
    alto, ancho = imagen.shape[:2]
    return (ancho // 4, alto // 6, ancho // 2, alto // 2)


def recortar_zonas_piel(imagen, cara):
    time.sleep(PAUSA)
    x, y, w, h = cara
    return imagen[y:y + h, x:x + w].reshape(-1, 3)[:50]


def calcular_color_principal(pixeles):
    time.sleep(PAUSA)
    return (62.0, 14.0, 22.0)       # L, a, b de ejemplo (piel media cálida)


def tonos_leidos(pixeles):
    """Colores que se leyeron de la piel: lista de (nombre, "#color")."""
    return [("Frente", "#E3BE9B"), ("Mejilla izq.", "#D8AE88"), ("Mejilla der.", "#DDB48F")]


def clasificar_tono_subtono(L, a, b):
    time.sleep(PAUSA)
    return ("medio", "cálido")


def recomendar_bases(tono, subtono):
    time.sleep(PAUSA)
    bases = [
        {"nombre": "Base 1", "marca": "[Marca]", "color_muestra": "#E3BE9B"},
        {"nombre": "Base 2", "marca": "[Marca]", "color_muestra": "#D8AE88"},
        {"nombre": "Base 3", "marca": "[Marca]", "color_muestra": "#CDA17B"},
    ]
    return bases, None              # (bases, aviso o None)


def recomendar_paleta_ropa(subtono):
    return {
        "recomendados": [("Mostaza", "#D98E3F"), ("Terracota", "#A5532F"),
                         ("Verde oliva", "#6B7A3A"), ("Coral", "#E2725B"),
                         ("Café", "#8C5A3C")],
        "evitar": [("Azul hielo", "#B9C4E8"), ("Lila", "#C9A6D9"), ("Gris azulado", "#8FA3A8")],
    }


def recomendar_estilos_ropa(tono, subtono):
    """Estilos de ropa de ejemplo: lista de (nombre del estilo, descripción corta)."""
    return [("Casual relajado", "Camisetas y prendas suaves en tonos tierra, con jeans claros."),
            ("Elegante sencillo", "Blusas y vestidos de líneas limpias, con accesorios dorados."),
            ("Natural y fresco", "Telas ligeras y estampados pequeños en colores cálidos.")]
