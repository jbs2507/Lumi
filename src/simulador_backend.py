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


<<<<<<< HEAD
def recomendar_rubor(subtono):
    opciones = {
        "cálido": [("Durazno", "#E99578"), ("Coral cálido", "#E87968"), ("Terracota suave", "#C97962")],
        "frío": [("Rosa pétalo", "#D9829B"), ("Baya suave", "#B85F7D"), ("Malva", "#A97691")],
        "neutro": [("Rosa empolvado", "#C98288"), ("Melocotón neutro", "#D9907E"), ("Palo de rosa", "#A96E73")],
    }
    try:
        return [{"nombre": nombre, "color_muestra": color} for nombre, color in opciones[subtono.strip().lower()]]
    except (AttributeError, KeyError):
        raise ValueError("El subtono debe ser frío, neutro o cálido.")


def recomendar_labiales(subtono):
    tonos = {
        "cálido": [("Nude durazno", "#C98268"), ("Coral cálido", "#D85F4D"), ("Rosa canela", "#B96D5B"),
                   ("Ladrillo suave", "#A94F3E"), ("Rojo tomate", "#C44336")],
        "frío": [("Rosa malva", "#B86F89"), ("Baya", "#963F62"), ("Rosa frío", "#CB718B"),
                 ("Ciruela suave", "#854A68"), ("Rojo cereza", "#B3314B")],
        "neutro": [("Rosa nude", "#B97878"), ("Palo de rosa", "#A85F68"), ("Malva neutro", "#9B687B"),
                   ("Terracota rosada", "#B96D5E"), ("Rojo suave", "#B74648")],
    }
    try:
        return [{"nombre": nombre, "color_muestra": color} for nombre, color in tonos[subtono.strip().lower()]]
    except (AttributeError, KeyError):
        raise ValueError("El subtono debe ser frío, neutro o cálido.")


def aplicar_maquillaje_virtual(imagen, cara, color_base=None, color_rubor=None, color_labios=None):
    """Previsualización sencilla con OpenCV para el modo demo (no analiza fotos)."""
    if imagen is None or imagen.ndim != 3 or imagen.shape[2] != 3:
        raise ValueError("No pudimos abrir la foto. Prueba con otra.")
    if not isinstance(cara, (tuple, list, np.ndarray)) or len(cara) != 4:
        raise ValueError("Las coordenadas de la cara no son válidas.")
    x, y, ancho, alto = (int(valor) for valor in cara)
    salida = imagen.copy()

    def aplicar(color, mascara, opacidad):
        nonlocal salida
        if not color:
            return
        if len(color) != 7 or color[0] != "#":
            raise ValueError("Los colores de maquillaje deben tener formato #RRGGBB.")
        rgb = tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))
        bgr = np.array(rgb[::-1], dtype=np.float32)
        alpha = (mascara.astype(np.float32) * opacidad)[..., None]
        salida = np.clip(salida.astype(np.float32) * (1 - alpha) + bgr * alpha, 0, 255).astype(np.uint8)

    if color_base:
        mascara = np.zeros(salida.shape[:2], np.float32)
        cv2.ellipse(mascara, (x + ancho // 2, y + int(alto * .55)),
                    (max(1, int(ancho * .3)), max(1, int(alto * .32))), 0, 0, 360, 1, -1)
        aplicar(color_base, cv2.GaussianBlur(mascara, (0, 0), max(1, ancho * .025)), .12)
    if color_rubor:
        mascara = np.zeros(salida.shape[:2], np.float32)
        cv2.ellipse(mascara, (x + int(ancho * .25), y + int(alto * .56)),
                    (max(2, int(ancho * .14)), max(2, int(alto * .055))), -18, 0, 360, 1, -1)
        cv2.ellipse(mascara, (x + int(ancho * .75), y + int(alto * .56)),
                    (max(2, int(ancho * .14)), max(2, int(alto * .055))), 18, 0, 360, 1, -1)
        aplicar(color_rubor, cv2.GaussianBlur(mascara, (0, 0), max(1, ancho * .045)), .40)
    if color_labios:
        mascara = np.zeros(salida.shape[:2], np.float32)
        cv2.ellipse(mascara, (x + ancho // 2, y + int(alto * .81)),
                    (max(2, int(ancho * .17)), max(2, int(alto * .045))), 0, 0, 360, 1, -1)
        aplicar(color_labios, cv2.GaussianBlur(mascara, (0, 0), max(1, ancho * .018)), .33)
    return salida
=======
def recomendar_rubores(tono, subtono):
    paletas = {
        "frío": [("Rosa helado", "#D99AAA"), ("Frambuesa suave", "#B96F82"), ("Malva rosado", "#A87991")],
        "neutro": [("Rosa empolvado", "#C58C98"), ("Durazno claro", "#D7A58F"), ("Cereza suave", "#B66F72")],
        "cálido": [("Melocotón", "#DFA18A"), ("Coral suave", "#D98173"), ("Terracota claro", "#C68A70")],
    }
    return [{"nombre": nombre, "marca": "Tono recomendado", "color_muestra": color}
            for nombre, color in paletas[subtono]], None


def recomendar_labiales(tono, subtono):
    paletas = {
        "frío": [("Rosa frío", "#C56F86"), ("Frambuesa", "#9E405C"), ("Ciruela", "#743B66")],
        "neutro": [("Rosa nude", "#B8797C"), ("Mauve", "#956C78"), ("Rojo rosado", "#A84E5C")],
        "cálido": [("Coral", "#C96C5A"), ("Terracota", "#A85A43"), ("Rojo cálido", "#98433A")],
    }
    return [{"nombre": nombre, "marca": "Tono recomendado", "color_muestra": color}
            for nombre, color in paletas[subtono]], None
>>>>>>> ca52f5f (Despliegue)
