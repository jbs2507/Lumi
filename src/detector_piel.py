"""detector_piel.py — Módulo 1 de Lumi.

Responsabilidad: validar la foto, detectar la cara y recortar las zonas de piel
(frente y mejillas) evitando ojos, boca y cabello.
"""

from pathlib import Path

import cv2
import numpy as np


# Valores iniciales de PLAN.md (sección 6). Se ajustan con las pruebas y los
# cambios se anotan en la tabla de decisiones de PLAN.md.
BRILLO_MINIMO = 60    # menos de esto = foto muy oscura (escala 0 a 255)
BRILLO_MAXIMO = 200   # más de esto = foto muy brillante (escala 0 a 255)

# Zonas de piel como fracción del rectángulo de la cara:
# (inicio_x, inicio_y, fin_x, fin_y)
ZONAS_PIEL = {
    "frente": (0.25, 0.05, 0.75, 0.20),
    "mejilla_izquierda": (0.15, 0.50, 0.35, 0.70),
    "mejilla_derecha": (0.65, 0.50, 0.85, 0.70),
}

EXTENSIONES_PERMITIDAS = (".jpg", ".jpeg", ".png")

# Mensajes de error (sección 18 de PROJECT_SPEC.md)
MENSAJE_FORMATO = "Formato no válido. Usa una foto JPG o PNG."
MENSAJE_NO_ABRE = "No pudimos abrir la foto. Prueba con otra."
MENSAJE_LUZ = "La luz no es suficiente. Prueba con luz natural."
MENSAJE_SIN_CARA = "No encontramos una cara. Prueba con una foto de frente."
MENSAJE_VARIAS_CARAS = "Hay varias personas. Sube una foto donde salgas sola."


def _revisar_imagen(imagen):
    """Comprueba que sea una imagen BGR de tres canales."""
    if imagen is None or not isinstance(imagen, np.ndarray):
        raise ValueError(MENSAJE_NO_ABRE)

    if imagen.ndim != 3 or imagen.shape[2] != 3:
        raise ValueError(MENSAJE_NO_ABRE)


def validar_foto(ruta):
    """Revisa que la foto sirva y la devuelve como imagen.

    Recibe:
        ruta: ruta del archivo elegido por el usuario, o imagen BGR en memoria
              capturada por la cámara (arreglo de NumPy).

    Devuelve:
        La imagen en formato BGR (arreglo de NumPy). Solo se lee: nunca se
        copia ni se guarda (RNF-02, RN-04).

    Lanza ValueError si el formato no es JPG/PNG, si el archivo no se puede
    abrir o si la luz es muy baja o muy alta (RN-02).
    """
    if ruta is None:
        raise ValueError(MENSAJE_NO_ABRE)

    # Si viene directo de la cámara (ya es un arreglo de NumPy en memoria)
    if isinstance(ruta, np.ndarray):
        imagen = ruta
    else:
        ruta = Path(ruta)

        # 1. Formato permitido.
        if ruta.suffix.lower() not in EXTENSIONES_PERMITIDAS:
            raise ValueError(MENSAJE_FORMATO)

        # 2. Abrir la imagen. Se usa imdecode + fromfile para que funcionen las
        #    rutas con tildes o eñes en Windows (cv2.imread falla con ellas).
        try:
            contenido = np.fromfile(str(ruta), dtype=np.uint8)
            imagen = cv2.imdecode(contenido, cv2.IMREAD_COLOR)
        except Exception:
            imagen = None

    if imagen is None or not isinstance(imagen, np.ndarray) or imagen.size == 0:
        raise ValueError(MENSAJE_NO_ABRE)

    # Si la cámara o un PNG trae 4 canales (BGRA), convertir a 3 canales (BGR)
    if imagen.ndim == 3 and imagen.shape[2] == 4:
        imagen = cv2.cvtColor(imagen, cv2.COLOR_BGRA2BGR)

    _revisar_imagen(imagen)

    # 3. Luz: brillo promedio en escala de grises.
    brillo = float(np.mean(cv2.cvtColor(imagen, cv2.COLOR_BGR2GRAY)))

    if brillo < BRILLO_MINIMO or brillo > BRILLO_MAXIMO:
        raise ValueError(MENSAJE_LUZ)

    return imagen


def validar_imagen(imagen):
    """Alias de validar_foto para imágenes capturadas en memoria por la cámara."""
    return validar_foto(imagen)


def detectar_cara(imagen):
    """Busca la cara con el detector Haar Cascade de OpenCV.

    Recibe:
        imagen: foto en formato BGR.

    Devuelve:
        (x, y, ancho, alto) de la única cara encontrada.

    Lanza ValueError si hay 0 caras o más de 1 (RN-01).
    """
    _revisar_imagen(imagen)

    gris = cv2.cvtColor(imagen, cv2.COLOR_BGR2GRAY)

    ruta_detector = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    detector = cv2.CascadeClassifier(ruta_detector)

    if detector.empty():
        raise ValueError(
            "No se pudo cargar el detector de caras. Reinstala opencv-python."
        )

    caras = detector.detectMultiScale(
        gris,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(80, 80),
    )

    if len(caras) == 0:
        raise ValueError(MENSAJE_SIN_CARA)

    if len(caras) > 1:
        raise ValueError(MENSAJE_VARIAS_CARAS)

    x, y, ancho, alto = caras[0]
    return (int(x), int(y), int(ancho), int(alto))


def recortar_zonas_piel(imagen, cara):
    """Recorta frente y mejillas, evitando ojos, boca y cabello.

    Recibe:
        imagen: foto en formato BGR.
        cara: (x, y, ancho, alto) devuelto por detectar_cara.

    Devuelve:
        Arreglo NumPy de píxeles BGR con forma (N, 3).
    """
    _revisar_imagen(imagen)

    if not isinstance(cara, (tuple, list, np.ndarray)) or len(cara) != 4:
        raise ValueError("Las coordenadas de la cara no son válidas.")

    if not all(isinstance(v, (int, np.integer)) for v in cara):
        raise ValueError("Las coordenadas de la cara deben ser números enteros.")

    x, y, ancho, alto = (int(v) for v in cara)

    if ancho <= 0 or alto <= 0:
        raise ValueError("El tamaño de la cara no es válido.")

    alto_imagen, ancho_imagen = imagen.shape[:2]

    if x < 0 or y < 0 or x + ancho > ancho_imagen or y + alto > alto_imagen:
        raise ValueError("La cara está fuera de los límites de la foto.")

    zonas = []

    for inicio_x, inicio_y, fin_x, fin_y in ZONAS_PIEL.values():
        x1 = x + int(ancho * inicio_x)
        x2 = x + int(ancho * fin_x)
        y1 = y + int(alto * inicio_y)
        y2 = y + int(alto * fin_y)

        recorte = imagen[y1:y2, x1:x2]

        if recorte.size > 0:
            zonas.append(recorte.reshape(-1, 3))

    if not zonas:
        raise ValueError("No pudimos leer la piel de la cara. Prueba con otra foto.")

    return np.vstack(zonas)


def aplicar_maquillaje_virtual(imagen, cara, color_base=None, color_rubor=None, color_labios=None):
    """Previsualiza tonos translúcidos sobre la cara sin modificar la foto original.

    Los colores opcionales deben usar ``#RRGGBB``. El rubor se centra en los
    pómulos dentro del rectángulo facial; el labial usa una elipse suave en la
    zona de la boca. La salida es una imagen BGR uint8 del mismo tamaño.
    """
    _revisar_imagen(imagen)
    if not isinstance(cara, (tuple, list, np.ndarray)) or len(cara) != 4:
        raise ValueError("Las coordenadas de la cara no son válidas.")
    if not all(isinstance(valor, (int, np.integer)) for valor in cara):
        raise ValueError("Las coordenadas de la cara deben ser números enteros.")

    x, y, ancho, alto = (int(valor) for valor in cara)
    alto_imagen, ancho_imagen = imagen.shape[:2]
    if (ancho <= 0 or alto <= 0 or x < 0 or y < 0
            or x + ancho > ancho_imagen or y + alto > alto_imagen):
        raise ValueError("La cara está fuera de los límites de la foto.")

    resultado = np.clip(imagen, 0, 255).astype(np.uint8, copy=True)

    def color_bgr(color):
        if (not isinstance(color, str) or len(color) != 7 or color[0] != "#"
                or any(c not in "0123456789abcdefABCDEF" for c in color[1:])):
            raise ValueError("Los colores de maquillaje deben tener formato #RRGGBB.")
        rojo, verde, azul = (int(color[i:i + 2], 16) for i in (1, 3, 5))
        return np.array([azul, verde, rojo], dtype=np.float32)

    def mezclar_color(color, mascara, opacidad):
        destino = color_bgr(color)
        peso = np.clip(mascara.astype(np.float32) * opacidad, 0.0, 1.0)[..., None]
        return np.clip(resultado.astype(np.float32) * (1.0 - peso) + destino * peso,
                       0, 255).astype(np.uint8)

    if color_base:
        # Tinte muy sutil limitado a la piel: identifica el color medio facial
        # y reduce la máscara en zonas con cromaticidad o luminosidad distante.
        lab = cv2.cvtColor(resultado, cv2.COLOR_BGR2LAB).astype(np.float32)
        elipse = np.zeros(resultado.shape[:2], dtype=np.uint8)
        centro = (x + ancho // 2, y + int(alto * 0.57))
        ejes = (max(1, int(ancho * 0.29)), max(1, int(alto * 0.31)))
        cv2.ellipse(elipse, centro, ejes, 0, 0, 360, 255, -1)
        pixeles_centrales = lab[elipse > 0]
        if len(pixeles_centrales):
            referencia = np.median(pixeles_centrales, axis=0)
            diferencia = np.sqrt(np.sum((lab[..., 1:] - referencia[1:]) ** 2, axis=2))
            diferencia_luz = np.abs(lab[..., 0] - referencia[0])
            piel = np.clip(1.0 - np.maximum(diferencia / 32.0, diferencia_luz / 48.0), 0, 1)
            mascara_base = cv2.GaussianBlur(piel * (elipse.astype(np.float32) / 255),
                                           (0, 0), max(1.0, ancho * 0.025))
            resultado = mezclar_color(color_base, mascara_base, 0.16)

    if color_rubor:
        mascara_rubor = np.zeros(resultado.shape[:2], dtype=np.float32)
        eje_x = max(2, int(ancho * 0.14))
        eje_y = max(2, int(alto * 0.055))
        # Los ejes inclinados acompañan la línea ascendente de cada pómulo.
        cv2.ellipse(mascara_rubor, (x + int(ancho * 0.25), y + int(alto * 0.56)),
                    (eje_x, eje_y), -18, 0, 360, 1.0, -1, cv2.LINE_AA)
        cv2.ellipse(mascara_rubor, (x + int(ancho * 0.75), y + int(alto * 0.56)),
                    (eje_x, eje_y), 18, 0, 360, 1.0, -1, cv2.LINE_AA)
        mascara_rubor = cv2.GaussianBlur(mascara_rubor, (0, 0), max(1.0, ancho * 0.045))
        resultado = mezclar_color(color_rubor, mascara_rubor, 0.40)

    if color_labios:
        mascara_labios = np.zeros(resultado.shape[:2], dtype=np.float32)
        centro_boca = (x + ancho // 2, y + int(alto * 0.81))
        ejes_boca = (max(2, int(ancho * 0.17)), max(2, int(alto * 0.045)))
        cv2.ellipse(mascara_labios, centro_boca, ejes_boca, 0, 0, 360, 1.0, -1, cv2.LINE_AA)
        mascara_labios = cv2.GaussianBlur(mascara_labios, (0, 0), max(1.0, ancho * 0.018))
        resultado = mezclar_color(color_labios, mascara_labios, 0.33)

    return resultado
