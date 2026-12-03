"""interfaz.py — La ventana de Lumi (hecha con Tkinter).

Responsable: Juliana Betancur Salcedo

QUÉ HACE ESTE ARCHIVO
Solo dibuja las pantallas y le pide el trabajo a los archivos de Daniela.
Aquí no se calcula nada del color de la piel ni del modelo.

PANTALLAS
  1. Inicio       -> botones "Subir foto" y "Usar cámara"
  2. Cámara       -> se ve la cámara en vivo y se toma la foto
  3. Analizando   -> muestra los pasos mientras se lee la foto
  4. Resultados   -> todo en una sola pantalla: tu foto con base, rubor y labial,
                     tono y subtono, colores y estilos de ropa
  5. Error        -> cuadro con el mensaje cuando algo sale mal

FUNCIONES QUE USA DE LOS ARCHIVOS DE DANIELA (en este orden)
  detector_piel.validar_foto(ruta)                -> revisa la foto y la devuelve abierta
  detector_piel.validar_imagen(imagen)            -> lo mismo, pero para la foto de la cámara
  detector_piel.detectar_cara(imagen)             -> (x, y, ancho, alto) de la cara
  detector_piel.recortar_zonas_piel(imagen, cara) -> los puntos de color de la piel
  extractor_color.calcular_color_principal(pixeles) -> (L, a, b), el color de la piel
    extractor_color.tonos_leidos(pixeles)           -> lista de (nombre, "#color") de la frente y mejillas
  clasificador_tono.clasificar_tono_subtono(L, a, b) -> (tono, subtono)
  recomendador.recomendar_bases(tono, subtono)    -> (3 bases, aviso)
  recomendador.recomendar_rubores(tono, subtono)  -> 3 tonos de rubor
  recomendador.recomendar_labiales(tono, subtono) -> 3 tonos de labial
  recomendador.recomendar_paleta_ropa(subtono)    -> colores de ropa que favorecen y que evitar
    recomendador.recomendar_rubor(subtono)          -> 3 diccionarios nombre/color_muestra
    recomendador.recomendar_labiales(subtono)       -> 4-5 diccionarios nombre/color_muestra
    recomendador.recomendar_estilos_ropa(tono, subtono) -> lista de (nombre del estilo, descripción)
    detector_piel.aplicar_maquillaje_virtual(imagen, cara, ...) -> imagen BGR maquillada

Si una función falla, debe avisar con:  raise ValueError("mensaje en español")
y la ventana mostrará ese mensaje tal cual.
(tonos_leidos y recomendar_estilos_ropa están disponibles en el backend real y en el simulador.)

Si los archivos de Daniela todavía no existen, se usa simulador_backend.py
(datos de ejemplo) y la ventana dice "MODO DEMO".
"""
import base64
import math
import os
import time
import tkinter as tk
from tkinter import filedialog

import cv2
import numpy as np

# Intentamos usar los archivos reales de Daniela.
# Si todavía no están, usamos el simulador con datos de ejemplo.
try:
    import detector_piel
    import extractor_color
    import clasificador_tono
    import recomendador
    MODO_DEMO = False
except ImportError:
    import simulador_backend
    detector_piel = extractor_color = clasificador_tono = recomendador = simulador_backend
    MODO_DEMO = True


# =============================================================================
# 1. COLORES, TAMAÑOS Y TEXTOS FIJOS
# =============================================================================
ANCHO, ALTO = 1120, 720         # tamaño de la ventana (en puntos)
ORBITA_X = ANCHO - 225          # dónde queda el centro de la esfera en las otras pantallas
LETRA = "Segoe UI"

FONDO = "#16101C"               # morado muy oscuro
ROSA = "#FF8FB1"                # color principal
BLANCO = "#FFFFFF"
SUAVE = "#CFC4D8"               # gris claro para textos secundarios
APAGADO = "#7D7188"             # gris para lo que todavía no pasa
TARJETA = "#29232E"             # fondo de las tarjetas
TARJETA_2 = "#322B38"           # fondo de lo que va dentro de las tarjetas
BORDE = "#3B3447"
OSCURO = "#2A2033"              # círculo mientras no hay foto

# Los 10 tonos de piel que giran alrededor de la esfera en la pantalla de inicio
TONOS_DE_PIEL = ["#F6E0CE", "#EBCBAE", "#DDB48F", "#CF9D74", "#BD8559",
                 "#A96F47", "#8F5A38", "#74462C", "#5A3623", "#43271A"]

# Dónde queda la perilla en las barras (0 = izquierda, 1 = derecha)
POSICION_TONO = {"claro": 0.12, "medio": 0.5, "oscuro": 0.88}
POSICION_SUBTONO = {"frío": 0.12, "frio": 0.12, "neutro": 0.5, "cálido": 0.88, "calido": 0.88}

# Puntitos de fondo que parecen estrellas: (x, y, tamaño, qué tan visibles)
ESTRELLAS = [(70, 90, 2, .5), (180, 520, 3, .35), (320, 640, 2, .45), (430, 60, 2, .4),
             (500, 600, 3, .3), (610, 40, 2, .5), (900, 70, 3, .4), (930, 380, 2, .35),
             (880, 640, 2, .5), (540, 400, 2, .3), (120, 330, 2, .3), (260, 120, 2, .4),
             (1010, 150, 2, .4), (1070, 500, 3, .35), (985, 665, 2, .4), (1050, 300, 2, .3)]

# Los 5 pasos de la pantalla "Analizando": (cómo se dice mientras trabaja, cómo se dice al terminar)
PASOS = [("Validando tu foto", "Foto validada"),
         ("Buscando tu cara", "Cara detectada"),
         ("Leyendo el color de tu piel", "Color de piel leído"),
         ("Clasificando tono y subtono", "Tono y subtono listos"),
         ("Buscando tus recomendaciones", "Recomendaciones listas")]


# =============================================================================
# 2. FUNCIONES PEQUEÑAS PARA TRABAJAR CON COLORES E IMÁGENES
# =============================================================================
def hex_a_numeros(color):
    """'#FF8FB1' -> (255, 143, 177)"""
    color = color.lstrip("#")
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))


def numeros_a_hex(rojo, verde, azul):
    """(255, 143, 177) -> '#FF8FB1'"""
    return "#%02X%02X%02X" % (round(rojo), round(verde), round(azul))


def mezclar(color_1, color_2, cantidad):
    """Mezcla dos colores. cantidad=0 deja el primero, cantidad=1 deja el segundo."""
    r1, g1, b1 = hex_a_numeros(color_1)
    r2, g2, b2 = hex_a_numeros(color_2)
    return numeros_a_hex(r1 + (r2 - r1) * cantidad,
                         g1 + (g2 - g1) * cantidad,
                         b1 + (b2 - b1) * cantidad)


def que_tan_claro(color):
    """Devuelve un número de 0 (negro) a 1 (blanco). Sirve para elegir letra oscura o clara."""
    rojo, verde, azul = hex_a_numeros(color)
    return (0.299 * rojo + 0.587 * verde + 0.114 * azul) / 255


def separar_letras(texto):
    """'LUMI' -> 'L U M I'  (Tkinter no puede separar las letras solo)."""
    return "   ".join(" ".join(palabra) for palabra in texto.split(" "))


def acortar(texto, maximo=13):
    """Corta los textos largos para que quepan: 'Terracotaaaaaa' -> 'Terracotaaaa…'"""
    texto = str(texto)
    return texto if len(texto) <= maximo else texto[:maximo - 1] + "…"


def color_de_piel_a_hex(L, a, b):
    """Convierte el color (L, a, b) que leyó el programa a un color de pantalla (#RRGGBB)."""
    try:
        color_lab = np.array([[[L, a, b]]], dtype=np.float32)
        azul, verde, rojo = cv2.cvtColor(color_lab, cv2.COLOR_LAB2BGR)[0, 0]
        return numeros_a_hex(min(1, max(0, rojo)) * 255,
                             min(1, max(0, verde)) * 255,
                             min(1, max(0, azul)) * 255)
    except Exception:
        return None             # si algo sale mal, la esfera usa sus colores normales


def recortar_cuadrado(imagen, cara, lado_final):
    """Recorta un cuadrado de la foto (alrededor de la cara si la conocemos).
    Devuelve el cuadrado y dónde quedó la cara dentro de él."""
    alto, ancho = imagen.shape[:2]
    if cara:
        x, y, ancho_cara, alto_cara = cara
        centro_x, centro_y = x + ancho_cara // 2, y + alto_cara // 2
        lado = int(max(ancho_cara, alto_cara) * 1.7)
    else:
        centro_x, centro_y, lado = ancho // 2, alto // 2, min(ancho, alto)
    lado = max(2, min(lado, ancho, alto))
    esquina_x = min(max(centro_x - lado // 2, 0), ancho - lado)
    esquina_y = min(max(centro_y - lado // 2, 0), alto - lado)
    cuadrado = imagen[esquina_y:esquina_y + lado, esquina_x:esquina_x + lado]
    cuadrado = cv2.resize(cuadrado, (lado_final, lado_final), interpolation=cv2.INTER_AREA)

    cara_nueva = None
    if cara:                                    # la cara cambia de lugar y de tamaño al recortar
        razon = lado_final / lado
        cara_nueva = (int((x - esquina_x) * razon), int((y - esquina_y) * razon),
                      int(ancho_cara * razon), int(alto_cara * razon))
    return cuadrado, cara_nueva


def en_circulo(cuadrado):
    """Convierte un cuadrado en círculo. Las esquinas quedan transparentes para que no se vea un cuadro."""
    diametro = cuadrado.shape[0]
    # La "máscara" es un círculo blanco sobre negro: lo blanco se ve, lo negro es transparente
    mascara = np.zeros((diametro, diametro), np.uint8)
    cv2.circle(mascara, (diametro // 2, diametro // 2), diametro // 2, 255, -1)
    return np.dstack([cuadrado, mascara])


def recortar_en_circulo(imagen, cara, diametro):
    """Recorta la foto en forma de círculo (alrededor de la cara si la conocemos)."""
    cuadrado, _ = recortar_cuadrado(imagen, cara, diametro)
    return en_circulo(cuadrado)


REALCE_ENTRE_BASES = 2.5   # qué tanto se exagera la diferencia entre una base y otra (1 = real, sin exagerar)
COBERTURA_BASE = 0.65      # 0 = la base no se nota, 1 = tapa por completo el color de la piel
FUERZA_TONO = 0.1          # cuánto se acerca la claridad de la piel a la del frasco (los frascos son más claros que la piel real)
LIMITE_ACLARAR = 4         # tope para aclarar la piel (si se aclara de más, la piel se ve pálida y grisácea)
LIMITE_OSCURECER = 7       # tope para oscurecerla
LIMITE_COLOR = 4           # tope del cambio en a y b
FRACCION_COMPARACION = 0.42


def a_lab(imagen_bgr):
    """Pasa una imagen de OpenCV (BGR, 0 a 255) al modo LAB: L = claridad, a y b = color."""
    return cv2.cvtColor(imagen_bgr.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)


def hex_a_lab(color):
    rojo, verde, azul = hex_a_numeros(color)
    return a_lab(np.array([[[azul, verde, rojo]]], np.uint8))[0, 0]


def probar_base(cuadrado, cara, color_base, todas_las_bases=None):
    """Imita cómo se vería la base de maquillaje puesta en la cara.
    Solo es para mostrar: la foto original no se toca.
    todas_las_bases: los colores de las 3 bases. Sirve para que se note la diferencia entre ellas
    (las 3 son del mismo tono y se parecen mucho entre sí).

    Una base de verdad hace dos cosas, y aquí se imitan las dos:
      - empareja el COLOR de la piel (tapa rojeces y manchas) -> se acerca el color (a, b) al de la base
      - aclara u oscurece TODA la cara igual, pero deja las sombras -> se mueve la luz (L) parejo"""
    alto, ancho = cuadrado.shape[:2]
    x, y, ancho_cara, alto_cara = cara
    centro_ovalo = (x + ancho_cara // 2, y + int(alto_cara * 0.55))

    # 1. Un óvalo que cubre la cara
    zona = np.zeros((alto, ancho), np.uint8)
    cv2.ellipse(zona, centro_ovalo, (max(1, int(ancho_cara * 0.5)), max(1, int(alto_cara * 0.62))),
                0, 0, 360, 255, -1)
    if (zona > 0).sum() < 50:
        return cuadrado

    # 2. El color típico de la piel: el valor del medio de la parte central de la cara
    #    (mejillas, frente y nariz; así el pelo, las cejas y el borde no cuentan)
    lab = a_lab(cuadrado)
    centro = np.zeros((alto, ancho), np.uint8)
    cv2.ellipse(centro, centro_ovalo, (max(1, int(ancho_cara * 0.3)), max(1, int(alto_cara * 0.3))),
                0, 0, 360, 1, -1)
    muestra = lab[centro > 0] if (centro > 0).sum() > 50 else lab[zona > 0]
    color_de_la_piel = np.median(muestra, axis=0)

    # 3. Qué tanto "es piel" cada punto (de 0 a 1, sin cortes bruscos). Se mira sobre todo el color:
    #    ojos, cejas, pelo, labios y dientes se alejan del color de la piel y no se tocan.
    lejos_en_color = np.sqrt(((lab[..., 1:] - color_de_la_piel[1:]) ** 2).sum(axis=2)) / 14.0
    lejos_en_luz = np.abs(lab[..., 0] - color_de_la_piel[0]) / 30.0
    es_piel = np.clip(2.0 - np.maximum(lejos_en_color, lejos_en_luz), 0, 1)
    borde = cv2.GaussianBlur(zona, (0, 0), max(2, ancho_cara // 14)).astype(np.float32) / 255
    es_piel = cv2.GaussianBlur(es_piel * borde, (0, 0), max(1.5, ancho_cara / 45))
    peso = es_piel[..., None]

    # 4. El color al que hay que llegar: el de la base, con un límite para que se vea natural.
    #    El límite se aplica al promedio de las 3 bases y encima se suma lo que hace distinta a cada una
    #    (si no, cuando la piel está lejos de la base, las 3 fotos salían idénticas).
    base_lab = hex_a_lab(color_base)
    ancla_lab = np.mean([hex_a_lab(c) for c in todas_las_bases], axis=0) if todas_las_bases else base_lab
    # Claridad: un empujón pequeño hacia el tono de las bases + lo que hace distinta a cada base.
    # Color (a, b): solo lo que hace distinta a cada base. Así la piel conserva su color natural
    # (si el color se acercaba al del frasco, la piel se veía grisácea).
    cambio = (base_lab - ancla_lab) * REALCE_ENTRE_BASES
    cambio[0] += (ancla_lab[0] - color_de_la_piel[0]) * FUERZA_TONO
    # Tope SUAVE sobre el cambio total (tanh): nunca pasa del límite, pero una base más clara sigue
    # viéndose más clara que la siguiente (con un corte seco, las dos quedaban iguales).
    tope_luz = LIMITE_ACLARAR if cambio[0] > 0 else LIMITE_OSCURECER
    cambio[0] = tope_luz * np.tanh(cambio[0] / tope_luz)
    cambio[1:] = LIMITE_COLOR * np.tanh(cambio[1:] / LIMITE_COLOR)
    objetivo = color_de_la_piel + cambio

    # 5. Poner la base: luz parejo (con piel un poco más lisa) y color emparejado hacia el objetivo.
    #    El cambio de luz se hace más pequeño donde la foto ya está muy clara (o muy oscura),
    #    para no "quemar" en blanco las zonas donde pega la luz.
    luz = lab[..., 0]
    if cambio[0] >= 0:
        espacio = np.clip((100 - luz) / max(100 - color_de_la_piel[0], 1), 0, 1.2)
    else:
        espacio = np.clip(luz / max(color_de_la_piel[0], 1), 0, 1.2)
    lab_lisa = a_lab(cv2.bilateralFilter(cuadrado, 9, 40, 40))
    con_base = lab.copy()
    con_base[..., 0] = 0.6 * luz + 0.4 * lab_lisa[..., 0] + cambio[0] * espacio
    con_base[..., 1:] = (lab[..., 1:] * (1 - COBERTURA_BASE) + objetivo[1:] * COBERTURA_BASE
                         + (lab[..., 1:] - color_de_la_piel[1:]) * 0.2)   # un poquito de variación natural
    resultado = lab * (1 - peso) + con_base * peso
    maquillada = cv2.cvtColor(resultado.astype(np.float32), cv2.COLOR_LAB2BGR)
    return np.clip(maquillada * 255, 0, 255).astype(np.uint8)


def probar_rubor_y_labial(cuadrado, cara, color_rubor, color_labial):
    """Aplica rubor y labial con color suave, conservando la luz y textura."""
    if cara is None:
        return cuadrado.copy()

    alto, ancho = cuadrado.shape[:2]
    x, y, ancho_cara, alto_cara = cara
    lab = a_lab(cuadrado)

    # Limita el difuminado al óvalo facial para que no pinte fuera de la cara.
    mascara_cara = np.zeros((alto, ancho), np.uint8)
    cv2.ellipse(
        mascara_cara,
        (int(x + ancho_cara * 0.5), int(y + alto_cara * 0.53)),
        (max(1, int(ancho_cara * 0.45)), max(1, int(alto_cara * 0.55))),
        0, 0, 360, 255, -1
    )
    mascara_cara = cv2.GaussianBlur(mascara_cara, (0, 0), 2).astype(np.float32) / 255

    mascara = np.zeros((alto, ancho), np.uint8)
    centro_izq = (int(x + ancho_cara * 0.32), int(y + alto_cara * 0.60))
    centro_der = (int(x + ancho_cara * 0.68), int(y + alto_cara * 0.60))
    radio_mejilla = (max(7, int(ancho_cara * 0.105)), max(5, int(alto_cara * 0.06)))
    cv2.ellipse(mascara, centro_izq, radio_mejilla, -8, 0, 360, 255, -1)
    cv2.ellipse(mascara, centro_der, radio_mejilla, 8, 0, 360, 255, -1)
    mascara = cv2.GaussianBlur(
        mascara, (0, 0), max(2, int(ancho_cara * 0.035))
    ).astype(np.float32) / 255
    fuerza_rubor = (mascara * mascara_cara * 0.48)[..., None]
    rubor = hex_a_lab(color_rubor)
    lab[..., 1:] = lab[..., 1:] * (1 - fuerza_rubor) + rubor[1:] * fuerza_rubor

    labio = np.zeros((alto, ancho), np.uint8)
    centro_labio = (int(x + ancho_cara * 0.50), int(y + alto_cara * 0.73))
    cv2.ellipse(labio, centro_labio,
                (max(7, int(ancho_cara * 0.09)), max(3, int(alto_cara * 0.035))),
                0, 0, 360, 255, -1)
    labio = cv2.GaussianBlur(
        labio, (0, 0), max(1, int(ancho_cara * 0.015))
    ).astype(np.float32) / 255
    fuerza_labial = (labio * mascara_cara * 0.42)[..., None]
    labial = hex_a_lab(color_labial)
    lab[..., 1:] = lab[..., 1:] * (1 - fuerza_labial) + labial[1:] * fuerza_labial

    resultado = cv2.cvtColor(lab.astype(np.float32), cv2.COLOR_LAB2BGR)
    resultado = np.clip(resultado * 255, 0, 255).astype(np.uint8)
    mascara_aplicada = np.maximum(fuerza_rubor[..., 0], fuerza_labial[..., 0]) > 0.005
    return np.where(mascara_aplicada[..., None], resultado, cuadrado)


def imagen_para_tkinter(imagen):
    """Prepara una imagen de OpenCV para poder ponerla dentro de la ventana de Tkinter."""
    ok, datos_png = cv2.imencode(".png", imagen)
    texto = base64.b64encode(datos_png.tobytes()).decode("ascii")
    return tk.PhotoImage(data=texto)


# =============================================================================
# 3. LA VENTANA
# =============================================================================
class Lumi:
    # -------------------------------------------------------------------------
    # 3.1 Preparar la ventana
    # -------------------------------------------------------------------------
    def __init__(self, ventana):
        self.ventana = ventana
        ventana.title("Lumi")
        ventana.configure(bg=FONDO)
        ventana.resizable(False, False)
        ventana.protocol("WM_DELETE_WINDOW", self.cerrar)

        # Si la pantalla del computador es pequeña, achicamos todo el diseño
        # (escala = 1 significa tamaño normal).
        self.escala = min(1.0,
                          (ventana.winfo_screenheight() - 120) / ALTO,
                          (ventana.winfo_screenwidth() - 40) / ANCHO)
        self.lienzo = tk.Canvas(ventana, width=self.medida(ANCHO), height=self.medida(ALTO),
                                bg=FONDO, highlightthickness=0)
        self.lienzo.pack()

        # Lo que la ventana recuerda mientras se usa
        self.pantalla = None            # nombre de la pantalla que se está viendo
        self.imagenes = []              # Tkinter pierde las imágenes si no las guardamos
        self.foto_y_cara = None         # la foto y la cara, solo en memoria (nunca se guarda)
        self.recorte_foto = None        # cuadrado de la foto de la persona (solo en memoria)
        self.cara_en_recorte = None     # dónde está la cara dentro de ese cuadrado
        self.fotos_probadas = {}        # foto con cada base puesta (se hace una vez por base)
        self.base_elegida = 0           # cuál de las 3 bases se está probando
<<<<<<< HEAD
        self.rubor_elegido = None       # None = desactivado; de lo contrario, índice de la muestra
        self.labial_elegido = None      # None = desactivado; de lo contrario, índice de la muestra
=======
        self.rubor_elegido = 0
        self.labial_elegido = 0
>>>>>>> ca52f5f (Despliegue)
        self.datos = None               # los resultados del análisis
        self.paso = 1                   # paso del análisis en que vamos
        self.camara = None              # la cámara, cuando está abierta
        self.ultimo_cuadro = None       # lo último que vio la cámara
        self.imagen_en_vivo = None
        self.lineas_de_escaneo = ()
        self.tiempo_escaneo = 0.0
        self.oscurecer = 0.0            # si es mayor que 0, todo se dibuja más oscuro
        self.nombres_de_botones = []

        # Poner la ventana en el centro de la pantalla
        ventana.update_idletasks()
        izquierda = (ventana.winfo_screenwidth() - ventana.winfo_reqwidth()) // 2
        arriba = max(0, (ventana.winfo_screenheight() - ventana.winfo_reqheight()) // 2 - 20)
        ventana.geometry("+%d+%d" % (izquierda, arriba))

        self.mostrar_inicio()

    def cerrar(self):
        """Se llama al cerrar la ventana: apaga la cámara antes de salir."""
        self.cerrar_camara()
        self.ventana.destroy()

    # -------------------------------------------------------------------------
    # 3.2 Herramientas para dibujar
    # (todas reciben las medidas del diseño de 960 x 700; aquí se ajustan a la pantalla)
    # -------------------------------------------------------------------------
    def medida(self, valor):
        """Ajusta una medida del diseño al tamaño real de la pantalla."""
        return int(round(valor * self.escala))

    def tipo_de_letra(self, tamano, grosor="normal"):
        return (LETRA, -max(8, self.medida(tamano)), grosor)

    def limpiar(self):
        """Borra todo lo que hay en la ventana para dibujar una pantalla nueva."""
        self.cerrar_camara()
        self.lienzo.delete("all")
        self.imagenes = []
        self.pantalla = None
        self.nombres_de_botones = []
        self.lienzo.config(cursor="")

    def _con_oscurecer(self, opciones):
        """Cuando se muestra el cuadro de error, el fondo se dibuja más oscuro."""
        if self.oscurecer:
            for clave in ("fill", "outline"):
                if opciones.get(clave):
                    opciones[clave] = mezclar(opciones[clave], "#0A060E", self.oscurecer)
        return opciones

    def circulo(self, centro_x, centro_y, radio, **opciones):
        self._con_oscurecer(opciones)
        if "width" in opciones:
            opciones["width"] = max(1, self.medida(opciones["width"]))
        return self.lienzo.create_oval(self.medida(centro_x - radio), self.medida(centro_y - radio),
                                       self.medida(centro_x + radio), self.medida(centro_y + radio),
                                       **opciones)

    def rectangulo(self, x1, y1, x2, y2, **opciones):
        self._con_oscurecer(opciones)
        if "width" in opciones:
            opciones["width"] = max(1, self.medida(opciones["width"]))
        return self.lienzo.create_rectangle(self.medida(x1), self.medida(y1),
                                            self.medida(x2), self.medida(y2), **opciones)

    def rectangulo_redondeado(self, x1, y1, x2, y2, curva, **opciones):
        """Rectángulo con las esquinas redondeadas."""
        self._con_oscurecer(opciones)
        curva = min(curva, (x2 - x1) / 2, (y2 - y1) / 2)
        puntos = [x1 + curva, y1, x2 - curva, y1, x2, y1, x2, y1 + curva,
                  x2, y2 - curva, x2, y2, x2 - curva, y2, x1 + curva, y2,
                  x1, y2, x1, y2 - curva, x1, y1 + curva, x1, y1]
        if "width" in opciones:
            opciones["width"] = max(1, self.medida(opciones["width"]))
        return self.lienzo.create_polygon([self.medida(p) for p in puntos], smooth=True, **opciones)

    def linea(self, x1, y1, x2, y2, **opciones):
        self._con_oscurecer(opciones)
        opciones["width"] = max(1, self.medida(opciones.get("width", 1)))
        return self.lienzo.create_line(self.medida(x1), self.medida(y1),
                                       self.medida(x2), self.medida(y2), **opciones)

    def texto(self, x, y, contenido, tamano, color=BLANCO, grosor="normal",
              ancla="nw", ancho=None, etiquetas=()):
        """Escribe un texto. 'ancla' dice qué parte del texto queda en (x, y):
        'nw' = esquina de arriba a la izquierda, 'center' = el centro, 'w' = el borde izquierdo."""
        if self.oscurecer:
            color = mezclar(color, "#0A060E", self.oscurecer)
        return self.lienzo.create_text(self.medida(x), self.medida(y), text=contenido, fill=color,
                                       anchor=ancla, font=self.tipo_de_letra(tamano, grosor),
                                       width=self.medida(ancho) if ancho else 0, tags=etiquetas)

    def pildora(self, x, y, ancho, alto, color, etiquetas):
        """Forma alargada con los dos extremos completamente redondos."""
        radio = alto / 2
        self.circulo(x + radio, y + radio, radio, fill=color, outline="", tags=etiquetas)
        self.circulo(x + ancho - radio, y + radio, radio, fill=color, outline="", tags=etiquetas)
        self.rectangulo(x + radio, y, x + ancho - radio, y + alto, fill=color, outline="", tags=etiquetas)

    def boton(self, x, y, ancho, alto, texto, que_hacer, relleno=ROSA, color_texto=FONDO,
              borde="", tamano=16):
        """Dibuja un botón. 'que_hacer' es la función que se ejecuta al hacer clic."""
        nombre = "boton_%d_%d" % (x, y)
        if relleno == ROSA and not borde:        # brillito rosado alrededor del botón principal
            self.pildora(x - 3, y - 3, ancho + 6, alto + 6, mezclar(FONDO, ROSA, 0.25), ())
        if borde:
            self.pildora(x, y, ancho, alto, borde, (nombre,))
            self.pildora(x + 2, y + 2, ancho - 4, alto - 4, relleno, (nombre,))
        else:
            self.pildora(x, y, ancho, alto, relleno, (nombre,))
        self.texto(x + ancho / 2, y + alto / 2, texto, tamano, color_texto, "bold",
                   ancla="center", etiquetas=(nombre,))
        self.hacer_clic(nombre, que_hacer)

    def hacer_clic(self, nombre, que_hacer):
        """Hace que todo lo que tenga la etiqueta 'nombre' responda al clic."""
        if nombre not in self.nombres_de_botones:
            self.nombres_de_botones.append(nombre)
        self.lienzo.tag_bind(nombre, "<Button-1>", lambda evento: que_hacer())
        self.lienzo.tag_bind(nombre, "<Enter>", lambda evento: self.lienzo.config(cursor="hand2"))
        self.lienzo.tag_bind(nombre, "<Leave>", lambda evento: self.lienzo.config(cursor=""))

    def resplandor(self, centro_x, centro_y, radio=330, fuerza=0.26):
        """Luz rosada suave detrás de la esfera (varios círculos, del más grande al más pequeño)."""
        for i in range(24):
            avance = i / 23
            self.circulo(centro_x, centro_y, radio * (1 - 0.95 * avance),
                         fill=mezclar(FONDO, ROSA, fuerza * avance ** 1.6), outline="")

    def estrellas(self):
        for x, y, tamano, brillo in ESTRELLAS:
            self.circulo(x, y, tamano / 2 + 0.5, fill=mezclar(FONDO, BLANCO, brillo), outline="")

    def esfera(self, centro_x, centro_y, radio, color_base=None):
        """Dibuja una esfera con volumen. Tkinter no tiene degradados, así que apilamos
        círculos cada vez más pequeños y más claros, corridos hacia arriba a la izquierda."""
        if color_base:
            sombra = mezclar(color_base, "#3A1020", 0.5)
            medio = color_base
            luz = mezclar(color_base, BLANCO, 0.35)
        else:
            sombra, medio, luz = "#8E4F63", "#D89A7A", "#F8D7B8"
        for i in range(40):
            avance = i / 39
            if avance < 0.5:
                color = mezclar(sombra, medio, avance * 2)
            else:
                color = mezclar(medio, luz, (avance - 0.5) * 2)
            self.circulo(centro_x - 0.30 * radio * avance, centro_y - 0.32 * radio * avance,
                         radio * (1 - 0.9 * avance), fill=color, outline="")

    def esquinas_de_escaner(self, centro_x, centro_y, mitad=165, largo=30):
        """Las cuatro esquinas rosadas que parecen un marco de cámara."""
        for lado_x in (-1, 1):
            for lado_y in (-1, 1):
                x, y = centro_x + lado_x * mitad, centro_y + lado_y * mitad
                self.linea(x, y, x - lado_x * largo, y, fill=ROSA, width=3)
                self.linea(x, y, x, y - lado_y * largo, fill=ROSA, width=3)

    def anillos(self, centro_x, centro_y, radio_grande, radio_chico, color_chico=None):
        self.circulo(centro_x, centro_y, radio_grande, outline=mezclar(FONDO, BLANCO, 0.14), width=1)
        self.circulo(centro_x, centro_y, radio_chico,
                     outline=color_chico or mezclar(FONDO, BLANCO, 0.22), width=1)

    def encabezado(self):
        """El nombre LUMI arriba a la izquierda y el aviso de modo demo."""
        self.texto(56, 36, separar_letras("LUMI"), 14, BLANCO, "bold")
        if MODO_DEMO:
            self.texto(ANCHO / 2, ALTO - 24, "MODO DEMO · datos de ejemplo", 11, ROSA, "bold", ancla="n")

    @staticmethod
    def punto_en_orbita(centro_x, centro_y, radio, numero, cuantos):
        """Calcula dónde poner el elemento 'numero' de 'cuantos' repartidos en un círculo."""
        angulo = math.radians(-90 + 360 * numero / cuantos)
        return centro_x + radio * math.cos(angulo), centro_y + radio * math.sin(angulo)

    # -------------------------------------------------------------------------
    # 3.3 Pantalla 1: Inicio
    # -------------------------------------------------------------------------
    def mostrar_inicio(self):
        self.limpiar()
        self.pantalla = "inicio"
        centro_x, centro_y = ORBITA_X, 350

        self.resplandor(centro_x, centro_y)
        self.estrellas()
        self.anillos(centro_x, centro_y, 260, 190)
        self.esfera(centro_x, centro_y, 150)
        self.esquinas_de_escaner(centro_x, centro_y)
        self.linea(centro_x - 150, centro_y, centro_x + 150, centro_y, fill=mezclar(FONDO, ROSA, 0.3), width=8)
        self.linea(centro_x - 150, centro_y, centro_x + 150, centro_y, fill=ROSA, width=2)

        # Los 10 tonos de piel dando vueltas alrededor de la esfera
        for numero, color in enumerate(TONOS_DE_PIEL):
            x, y = self.punto_en_orbita(centro_x, centro_y, 190, numero, 10)
            self.circulo(x, y, 21, fill=mezclar(FONDO, color, 0.22), outline="")
            self.circulo(x, y, 17, fill=FONDO, outline="")
            self.circulo(x, y, 14, fill=color, outline="")
        x, y = self.punto_en_orbita(centro_x, centro_y, 190, 4, 10)   # el tono marcado con "Tú"
        self.circulo(x, y, 21, outline=ROSA, width=2)
        self.rectangulo_redondeado(x - 18, y + 30, x + 18, y + 54, 12, fill=ROSA, outline="")
        self.texto(x, y + 42, "Tú", 12, FONDO, "bold", ancla="center")

        # Textos y botones de la izquierda
        self.encabezado()
        self.texto(56, 150, separar_letras("ANÁLISIS DE COLOR"), 12, ROSA, "bold")
        self.texto(56, 190, "Tu piel", 48, BLANCO, "bold")
        self.texto(56, 246, "tiene un tono.", 48, BLANCO, "bold")
        self.texto(56, 302, "Encuéntralo.", 48, ROSA, "bold")
        self.texto(56, 380, "Sube una foto o usa tu cámara y recibe tu base ideal, "
                            "los colores y los estilos de ropa que te iluminan.", 16, SUAVE, ancho=400)
        self.boton(56, 455, 170, 56, "Subir foto", self.elegir_foto)
        self.boton(242, 455, 170, 56, "Usar cámara", self.abrir_camara,
                   relleno=FONDO, color_texto=ROSA, borde=ROSA)
        self.texto(56, 540, "Tu foto no se guarda ni sale de tu computador.", 12, SUAVE)

    # -------------------------------------------------------------------------
    # 3.4 Subir una foto desde el computador
    # -------------------------------------------------------------------------
    def elegir_foto(self):
        ruta = filedialog.askopenfilename(
            parent=self.ventana, title="Elige tu foto",
            filetypes=[("Imágenes", "*.jpg *.jpeg *.png"), ("Todos los archivos", "*.*")])
        if not ruta:            # si cerró el selector sin elegir nada, no pasa nada
            return
        self.analizar(ruta=ruta)

    # -------------------------------------------------------------------------
    # 3.5 Pantalla 2: Cámara
    # -------------------------------------------------------------------------
    def abrir_camara(self):
        # En Windows, CAP_DSHOW abre la cámara más rápido y con menos problemas.
        if os.name == "nt":
            camara = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        else:
            camara = cv2.VideoCapture(0)
        if not camara.isOpened():
            camara.release()
            self.mostrar_error("No pudimos abrir la cámara. Revisa que ninguna otra "
                               "aplicación la esté usando y que tenga permiso.")
            return

        self.mostrar_pantalla_camara()
        self.camara = camara                    # se guarda después de limpiar la pantalla
        self.ultimo_cuadro = None
        self.actualizar_camara()

    def mostrar_pantalla_camara(self):
        self.limpiar()
        self.pantalla = "camara"
        centro_x, centro_y = ORBITA_X, 350
        self.resplandor(centro_x, centro_y)
        self.estrellas()
        self.anillos(centro_x, centro_y, 260, 190, mezclar(FONDO, ROSA, 0.4))
        self.circulo(centro_x, centro_y, 150, fill=OSCURO, outline="")
        self.esquinas_de_escaner(centro_x, centro_y)

        self.encabezado()
        self.texto(56, 150, separar_letras("CÁMARA"), 12, ROSA, "bold")
        self.texto(56, 188, "Mírate de frente\na la cámara", 40, BLANCO, "bold")
        consejos = ["Busca luz natural, sin sombras en la cara",
                    "Mira de frente y sin inclinar la cabeza",
                    "Sin filtros de ningún tipo"]
        for numero, consejo in enumerate(consejos):
            y = 312 + numero * 40
            self.circulo(68, y + 12, 6, fill=ROSA, outline="")
            self.texto(90, y + 12, consejo, 15, SUAVE, ancla="w")
        self.boton(56, 460, 170, 56, "Tomar foto", self.tomar_foto)
        self.boton(242, 460, 130, 56, "Volver", self.mostrar_inicio,
                   relleno=FONDO, color_texto=ROSA, borde=ROSA)

    def actualizar_camara(self):
        """Muestra lo que ve la cámara y se vuelve a llamar sola unas 15 veces por segundo."""
        if self.pantalla != "camara" or self.camara is None:
            return
        salio_bien, cuadro = self.camara.read()
        if salio_bien:
            self.ultimo_cuadro = cuadro
            como_espejo = cv2.flip(cuadro, 1)       # se ve como un espejo, más natural
            circulo = recortar_en_circulo(como_espejo, None, self.medida(300))
            self.imagen_en_vivo = imagen_para_tkinter(circulo)
            self.lienzo.delete("en_vivo")
            self.lienzo.create_image(self.medida(ORBITA_X), self.medida(350),
                                     image=self.imagen_en_vivo, tags=("en_vivo",))
        self.ventana.after(66, self.actualizar_camara)

    def tomar_foto(self):
        if self.ultimo_cuadro is None:          # la cámara todavía no mostró nada
            return
        foto = self.ultimo_cuadro.copy()
        self.cerrar_camara()
        self.analizar(imagen=foto)

    def cerrar_camara(self):
        if self.camara is not None:
            self.camara.release()
            self.camara = None

    # -------------------------------------------------------------------------
    # 3.6 Pantalla 3: Analizando
    # -------------------------------------------------------------------------
    def analizar(self, ruta=None, imagen=None):
        """Hace todo el análisis, un paso a la vez, mostrando el avance.
        Recibe la ruta de una foto, o la imagen que tomó la cámara."""
        self.mostrar_pantalla_analizando()
        try:
            self.avanzar_al_paso(1)
            if ruta:
                imagen = detector_piel.validar_foto(ruta)
            else:
                imagen = detector_piel.validar_imagen(imagen)

            self.avanzar_al_paso(2)
            cara = detector_piel.detectar_cara(imagen)
            self.foto_y_cara = (imagen, cara)
            self.mostrar_foto_en_analisis()

            self.avanzar_al_paso(3)
            pixeles = detector_piel.recortar_zonas_piel(imagen, cara)
            L, a, b = extractor_color.calcular_color_principal(pixeles)
            tonos_leidos = extractor_color.tonos_leidos(pixeles)
            self.mostrar_tonos_en_analisis(tonos_leidos)

            self.avanzar_al_paso(4)
            tono, subtono = clasificador_tono.clasificar_tono_subtono(L, a, b)

            self.avanzar_al_paso(5)
            bases, aviso = recomendador.recomendar_bases(tono, subtono)
            rubores, _ = recomendador.recomendar_rubores(tono, subtono)
            labiales, _ = recomendador.recomendar_labiales(tono, subtono)
            paleta = recomendador.recomendar_paleta_ropa(subtono)
            rubores = recomendador.recomendar_rubor(subtono)
            labiales = recomendador.recomendar_labiales(subtono)
            estilos = recomendador.recomendar_estilos_ropa(tono, subtono)
            self.avanzar_al_paso(6)             # todos los pasos terminados

        except ValueError as error:             # error esperado: mensaje claro para la persona
            self.foto_y_cara = None
            self.mostrar_error(str(error))
            return
        except Exception as error:              # cualquier otro problema
            print("Error inesperado:", repr(error))
            self.foto_y_cara = None
            self.mostrar_error("Ocurrió un problema inesperado. Prueba con otra foto.")
            return

        self.datos = {"tono": tono, "subtono": subtono, "bases": bases, "aviso": aviso,
<<<<<<< HEAD
                  "paleta": paleta, "estilos": estilos, "tonos_leidos": tonos_leidos,
                  "rubores": rubores, "labiales": labiales,
=======
                      "rubores": rubores, "labiales": labiales,
                      "paleta": paleta, "estilos": estilos, "tonos_leidos": tonos_leidos,
>>>>>>> ca52f5f (Despliegue)
                      "color_de_piel": color_de_piel_a_hex(L, a, b)}
        self.guardar_recorte()
        self.mostrar_resultados()

    def guardar_recorte(self):
        """Guarda un cuadrado de la foto para probar las bases y descarta la foto grande."""
        self.recorte_foto = None
        self.cara_en_recorte = None
        self.fotos_probadas = {}
        self.base_elegida = 0
        self.rubor_elegido = 0
        self.labial_elegido = 0
        if self.foto_y_cara and self.foto_y_cara[1]:
            imagen, cara = self.foto_y_cara
            self.recorte_foto, self.cara_en_recorte = recortar_cuadrado(imagen, cara, self.medida(260))
        self.foto_y_cara = None             # la foto original se olvida aquí

    def esperar(self, segundos):
        """Espera sin congelar la ventana (así el escáner sigue moviéndose)."""
        hasta = time.time() + segundos
        while time.time() < hasta:
            self.ventana.update()
            time.sleep(0.03)

    def avanzar_al_paso(self, numero):
        self.paso = numero
        self.dibujar_pasos()
        try:
            self.esperar(0.35)                  # una pausa corta para alcanzar a ver el paso
        except tk.TclError:                     # si cerraron la ventana, terminamos
            raise SystemExit

    def mostrar_pantalla_analizando(self):
        self.limpiar()
        self.pantalla = "analizando"
        self.paso = 1
        centro_x, centro_y = ORBITA_X, 350
        self.resplandor(centro_x, centro_y)
        self.estrellas()
        self.anillos(centro_x, centro_y, 260, 190, mezclar(FONDO, ROSA, 0.4))
        self.circulo(centro_x, centro_y, 150, fill=OSCURO, outline="", tags=("foto",))
        self.esquinas_de_escaner(centro_x, centro_y)

        # La línea rosada que sube y baja sobre la foto (una gruesa y apagada, otra fina y brillante)
        self.lineas_de_escaneo = (
            self.linea(centro_x - 140, centro_y, centro_x + 140, centro_y, fill=mezclar(FONDO, ROSA, 0.35), width=9),
            self.linea(centro_x - 140, centro_y, centro_x + 140, centro_y, fill=ROSA, width=3))

        self.encabezado()
        self.texto(56, 150, separar_letras("ANALIZANDO"), 12, ROSA, "bold")
        self.texto(56, 188, "Leyendo el color\nde tu piel", 40, BLANCO, "bold")
        self.dibujar_pasos()
        self.tiempo_escaneo = 0.0
        self.mover_escaner()

    def dibujar_pasos(self):
        """Dibuja la lista de 5 pasos: los terminados con ✓, el actual resaltado y los demás apagados."""
        self.lienzo.delete("pasos")
        for numero, (mientras_trabaja, al_terminar) in enumerate(PASOS, start=1):
            y = 312 + (numero - 1) * 40
            if numero < self.paso:                       # paso terminado
                self.circulo(68, y + 12, 12, fill=ROSA, outline="", tags=("pasos",))
                self.texto(68, y + 12, "✓", 13, FONDO, "bold", ancla="center", etiquetas=("pasos",))
                self.texto(96, y + 12, al_terminar, 15, SUAVE, ancla="w", etiquetas=("pasos",))
            elif numero == self.paso:                    # paso actual
                self.circulo(68, y + 12, 12, outline=ROSA, width=2, tags=("pasos",))
                self.circulo(68, y + 12, 5, fill=ROSA, outline="", tags=("pasos",))
                self.texto(96, y + 12, mientras_trabaja, 15, BLANCO, "bold", ancla="w", etiquetas=("pasos",))
            else:                                        # paso que falta
                self.circulo(68, y + 12, 12, outline=mezclar(FONDO, BLANCO, 0.22), width=2, tags=("pasos",))
                self.texto(96, y + 12, mientras_trabaja, 15, APAGADO, ancla="w", etiquetas=("pasos",))

        # Barra de progreso
        parte = min(self.paso, 5) / 5
        self.rectangulo_redondeado(56, 530, 316, 538, 4, fill=mezclar(FONDO, BLANCO, 0.12),
                                   outline="", tags=("pasos",))
        self.rectangulo_redondeado(56, 530, 56 + 260 * parte, 538, 4, fill=ROSA, outline="", tags=("pasos",))
        self.texto(332, 534, "Paso %d de 5" % min(self.paso, 5), 12, SUAVE, ancla="w", etiquetas=("pasos",))

    def mostrar_foto_en_analisis(self):
        """Cambia el círculo oscuro por la foto de la persona (solo en memoria)."""
        imagen, cara = self.foto_y_cara
        circulo = recortar_en_circulo(imagen, cara, self.medida(300))
        foto = imagen_para_tkinter(circulo)
        self.imagenes.append(foto)
        self.lienzo.delete("foto")
        self.lienzo.create_image(self.medida(ORBITA_X), self.medida(350), image=foto, tags=("foto",))
        for linea_de_escaneo in self.lineas_de_escaneo:     # la línea rosada debe quedar encima
            self.lienzo.tag_raise(linea_de_escaneo)

    def mostrar_tonos_en_analisis(self, tonos_leidos):
        """Debajo de la foto aparecen los tonos que se leyeron de la cara."""
        if not tonos_leidos:
            return
        self.texto(ORBITA_X, 520, separar_letras("TONOS QUE LEÍMOS"), 11, ROSA, "bold", ancla="center")
        cuantos = min(len(tonos_leidos), 4)
        for numero, (nombre, color) in enumerate(tonos_leidos[:cuantos]):
            x = ORBITA_X + (numero - (cuantos - 1) / 2) * 90
            self.circulo(x, 556, 17, fill=color, outline=mezclar(FONDO, BLANCO, 0.3), width=1)
            self.texto(x, 584, acortar(nombre, 12), 11, SUAVE, ancla="center")

    def mover_escaner(self):
        """Mueve la línea rosada hacia arriba y hacia abajo, dentro del círculo de la foto."""
        if self.pantalla != "analizando":
            return
        self.tiempo_escaneo += 0.07
        subida = 125 * math.sin(self.tiempo_escaneo)                 # cuánto sube o baja
        mitad = math.sqrt(max(0.0, 150 ** 2 - subida ** 2)) - 6      # largo de la línea en esa altura
        for linea_de_escaneo in self.lineas_de_escaneo:
            self.lienzo.coords(linea_de_escaneo, self.medida(ORBITA_X - mitad), self.medida(350 + subida),
                               self.medida(ORBITA_X + mitad), self.medida(350 + subida))
        self.ventana.after(33, self.mover_escaner)

    # -------------------------------------------------------------------------
    # 3.7 Pantalla 4: Resultados (todo en una sola pantalla, en 3 columnas)
    #     Columna 1: tu foto con la base puesta, las bases y los tonos que leímos
    #     Columna 2: tu tono y subtono y tu paleta de ropa
    #     Columna 3: tu resultado en grande y los estilos de ropa
    # -------------------------------------------------------------------------
    def barra_con_perilla(self, x, y, ancho, alto, colores, posicion):
        """Barra de colores con una perilla que marca dónde está la persona."""
        franjas = max(2, int(ancho / 3))
        for i in range(franjas):
            avance = i / (franjas - 1)
            if len(colores) == 2:
                color = mezclar(colores[0], colores[1], avance)
            elif avance < 0.5:
                color = mezclar(colores[0], colores[1], avance * 2)
            else:
                color = mezclar(colores[1], colores[2], (avance - 0.5) * 2)
            self.rectangulo(x + i * ancho / franjas, y, x + (i + 1) * ancho / franjas + 1, y + alto,
                            fill=color, outline="")
        perilla_x, perilla_y = x + ancho * posicion, y + alto / 2
        self.circulo(perilla_x, perilla_y, 17, fill=mezclar(TARJETA, ROSA, 0.3), outline="")
        self.circulo(perilla_x, perilla_y, 10, fill=FONDO, outline=ROSA, width=3)

    def nombres_bajo_la_barra(self, x, y, ancho, nombres, el_elegido):
        """Escribe 'Claro  Medio  Oscuro' (o similar) y resalta el que le tocó a la persona."""
        posiciones = (x, x + ancho / 2, x + ancho)
        anclas = ("w", "center", "e")
        for nombre, posicion, ancla in zip(nombres, posiciones, anclas):
            es_el_elegido = nombre.lower() == el_elegido
            self.texto(posicion, y, nombre, 12, ROSA if es_el_elegido else SUAVE,
                       "bold" if es_el_elegido else "normal", ancla=ancla)

    def tarjeta(self, x1, y1, x2, y2):
        self.rectangulo_redondeado(x1, y1, x2, y2, 22, fill=TARJETA, outline=BORDE, width=1)

    def foto_con_base_puesta(self, numero):
        """La foto de la persona: mitad sin maquillaje (izquierda) y mitad con la base elegida (derecha)."""
        clave = (numero, self.rubor_elegido, self.labial_elegido)
        if clave not in self.fotos_probadas:
            color_base = self.datos["bases"][numero]["color_muestra"]
            colores_bases = [b["color_muestra"] for b in list(self.datos["bases"])[:3]]
            con_base = probar_base(self.recorte_foto, self.cara_en_recorte, color_base, colores_bases)
<<<<<<< HEAD
            color_rubor = (self.datos["rubores"][self.rubor_elegido]["color_muestra"]
                           if self.rubor_elegido is not None else None)
            color_labios = (self.datos["labiales"][self.labial_elegido]["color_muestra"]
                            if self.labial_elegido is not None else None)
            if color_rubor or color_labios:
                con_base = detector_piel.aplicar_maquillaje_virtual(
                    con_base, self.cara_en_recorte,
                    color_rubor=color_rubor, color_labios=color_labios,
=======
            rubores = list(self.datos.get("rubores") or [])[:3]
            labiales = list(self.datos.get("labiales") or [])[:3]
            if rubores and labiales:
                rubor = rubores[min(self.rubor_elegido, len(rubores) - 1)]["color_muestra"]
                labial = labiales[min(self.labial_elegido, len(labiales) - 1)]["color_muestra"]
                con_base = probar_rubor_y_labial(
                    con_base, self.cara_en_recorte, rubor, labial
>>>>>>> ca52f5f (Despliegue)
                )
            mezcla = self.recorte_foto.copy()
            mitad = int(mezcla.shape[1] * FRACCION_COMPARACION)
            mezcla[:, mitad:] = con_base[:, mitad:]
            self.fotos_probadas[clave] = imagen_para_tkinter(en_circulo(mezcla))
        return self.fotos_probadas[clave]

    def elegir_base(self, numero):
        """Al tocar una base, se vuelve a dibujar la pantalla con esa base puesta."""
        self.base_elegida = numero
        self.fotos_probadas = {}
        self.mostrar_resultados()

    def elegir_rubor(self, numero):
        self.rubor_elegido = numero
        self.fotos_probadas = {}
        self.mostrar_resultados()

    def elegir_labial(self, numero):
        self.labial_elegido = numero
        self.fotos_probadas = {}
        self.mostrar_resultados()

    def elegir_maquillaje(self, tipo, numero):
        """Activa un tono de rubor/labial; volver a tocarlo lo desactiva."""
        atributo = "rubor_elegido" if tipo == "rubor" else "labial_elegido"
        actual = getattr(self, atributo)
        setattr(self, atributo, None if actual == numero else numero)
        self.fotos_probadas = {}
        self.mostrar_resultados()

    def mostrar_resultados(self):
        self.limpiar()
        self.pantalla = "resultados"
        self.estrellas()
        self.encabezado()
        self.boton(ANCHO - 56 - 130, 26, 130, 44, "Nueva foto", self.empezar_de_nuevo,
                   relleno=FONDO, color_texto=ROSA, borde=ROSA, tamano=14)
        self.dibujar_columna_foto()
        self.dibujar_columna_color()
        self.dibujar_columna_estilos()

    def dibujar_columna_foto(self):
        """Columna 1: la foto con la base puesta, las 3 bases y los tonos leídos."""
        bases = list(self.datos["bases"])[:3]
        tonos_leidos = list(self.datos.get("tonos_leidos") or [])[:4]
        centro_x, centro_y = 220, 240

<<<<<<< HEAD
        self.texto(centro_x, 92, separar_letras("TU FOTO CON TU BASE"), 11, ROSA, "bold", ancla="center")
        self.resplandor(centro_x, centro_y, 195, 0.22)
        self.anillos(centro_x, centro_y, 175, 145)
=======
        self.texto(centro_x, 92, separar_letras("TU FOTO CON MAQUILLAJE"), 11, ROSA, "bold", ancla="center")
        self.resplandor(centro_x, centro_y, 230, 0.22)
        self.anillos(centro_x, centro_y, 200, 168)
>>>>>>> ca52f5f (Despliegue)
        if self.recorte_foto is not None and bases:
            self.base_elegida = min(self.base_elegida, len(bases) - 1)
            foto = self.foto_con_base_puesta(self.base_elegida)
            self.imagenes.append(foto)
            self.lienzo.create_image(self.medida(centro_x), self.medida(centro_y), image=foto)
        else:
            self.circulo(centro_x, centro_y, 150, fill=OSCURO, outline="")
        self.esquinas_de_escaner(centro_x, centro_y, mitad=135)

        # Línea del medio: a la izquierda la foto normal, a la derecha con la base puesta
<<<<<<< HEAD
        self.linea(centro_x, centro_y - 130, centro_x, centro_y + 130, fill=ROSA, width=2)
        self.circulo(centro_x, centro_y, 13, fill=FONDO, outline=ROSA, width=2)
        self.texto(centro_x, centro_y, "↔", 13, ROSA, "bold", ancla="center")
        self.texto(centro_x - 75, 382, "Antes", 12, SUAVE, ancla="center")
        self.texto(centro_x + 75, 382, "Con tu base", 12, ROSA, "bold", ancla="center")

        self.selector_maquillaje("rubor", self.datos.get("rubores", []), 398)
        self.selector_maquillaje("labial", self.datos.get("labiales", []), 440)
=======
        frontera_x = centro_x - 150 + 300 * FRACCION_COMPARACION
        self.linea(frontera_x, centro_y - 150, frontera_x, centro_y + 150, fill=ROSA, width=2)
        self.circulo(frontera_x, centro_y, 13, fill=FONDO, outline=ROSA, width=2)
        self.texto(frontera_x, centro_y, "↔", 13, ROSA, "bold", ancla="center")
        self.texto(centro_x - 150 + 150 * FRACCION_COMPARACION, 455, "Antes", 12, SUAVE,
                   ancla="center")
        self.texto(centro_x - 150 + 300 * FRACCION_COMPARACION
                   + 150 * (1 - FRACCION_COMPARACION), 455, "Con maquillaje", 12,
                   ROSA, "bold", ancla="center")
>>>>>>> ca52f5f (Despliegue)

        # Las bases: se toca una para probarla
        self.texto(40, 477, "Toca una base para probarla", 13, BLANCO, "bold")
        ancho_base = (360 - 20) / 3
        for numero, base in enumerate(bases):
            x = 40 + numero * (ancho_base + 10)
            elegida = (numero == self.base_elegida)
            etiqueta = "base_%d" % numero
            self.rectangulo_redondeado(x, 500, x + ancho_base, 584, 14,
                                       fill=mezclar(TARJETA_2, ROSA, 0.12) if elegida else TARJETA_2,
                                       outline=ROSA if elegida else "", width=2, tags=(etiqueta,))
            self.circulo(x + ancho_base / 2, 519, 16, fill=base["color_muestra"], outline="", tags=(etiqueta,))
            self.texto(x + ancho_base / 2, 544, acortar(base["nombre"], 12), 11, BLANCO, "bold",
                       ancla="center", etiquetas=(etiqueta,))
            self.texto(x + ancho_base / 2, 565, acortar(base["marca"], 14), 10, SUAVE,
                       ancla="center", etiquetas=(etiqueta,))
            self.hacer_clic(etiqueta, lambda numero=numero: self.elegir_base(numero))

        # Cada tono ocupa su propia tarjeta, igual que las opciones de base.
        rubores = list(self.datos.get("rubores") or [])[:3]
        labiales = list(self.datos.get("labiales") or [])[:3]
        ancho_opcion = (360 - 20) / 3
        self.texto(40, 590, "Toca un rubor", 11, BLANCO, "bold")
        for numero, rubor in enumerate(rubores):
            x = 40 + numero * (ancho_opcion + 10)
            elegida = numero == self.rubor_elegido
            etiqueta = "rubor_%d" % numero
            self.rectangulo_redondeado(
                x, 606, x + ancho_opcion, 637, 10,
                fill=mezclar(TARJETA_2, ROSA, 0.12) if elegida else TARJETA_2,
                outline=ROSA if elegida else BORDE, width=1, tags=(etiqueta,)
            )
            self.circulo(x + 16, 621, 10, fill=rubor["color_muestra"], outline="", tags=(etiqueta,))
            self.texto(x + 31, 621, acortar(rubor["nombre"], 11), 10,
                       ROSA if elegida else BLANCO, "bold" if elegida else "normal",
                       ancla="w", etiquetas=(etiqueta,))
            self.hacer_clic(etiqueta, lambda numero=numero: self.elegir_rubor(numero))

        self.texto(40, 644, "Toca un labial", 11, BLANCO, "bold")
        for numero, labial in enumerate(labiales):
            x = 40 + numero * (ancho_opcion + 10)
            elegida = numero == self.labial_elegido
            etiqueta = "labial_%d" % numero
            self.rectangulo_redondeado(
                x, 660, x + ancho_opcion, 691, 10,
                fill=mezclar(TARJETA_2, ROSA, 0.12) if elegida else TARJETA_2,
                outline=ROSA if elegida else BORDE, width=1, tags=(etiqueta,)
            )
            self.circulo(x + 16, 675, 10, fill=labial["color_muestra"], outline="", tags=(etiqueta,))
            self.texto(x + 31, 675, acortar(labial["nombre"], 11), 10,
                       ROSA if elegida else BLANCO, "bold" if elegida else "normal",
                       ancla="w", etiquetas=(etiqueta,))
            self.hacer_clic(etiqueta, lambda numero=numero: self.elegir_labial(numero))


    def selector_maquillaje(self, tipo, opciones, y):
        """Dibuja muestras circulares clicables para activar o quitar el tono."""
        titulo = "Rubor" if tipo == "rubor" else "Labial"
        atributo = "rubor_elegido" if tipo == "rubor" else "labial_elegido"
        elegido = getattr(self, atributo)
        self.texto(40, y + 9, titulo, 11, BLANCO, "bold", ancla="w")

        muestras = [None] + list(opciones)
        inicio_x = 122
        espacio = min(54, 264 / max(1, len(muestras) - 1))
        for numero, muestra in enumerate(muestras):
            x = inicio_x + numero * espacio
            activo = (numero - 1 == elegido) if numero > 0 else elegido is None
            etiqueta = "%s_%d" % (tipo, numero - 1)
            if muestra is None:
                self.circulo(x, y + 9, 11, fill=TARJETA_2,
                             outline=ROSA if activo else BORDE, width=2, tags=(etiqueta,))
                self.texto(x, y + 9, "×", 13, SUAVE, "bold", ancla="center", etiquetas=(etiqueta,))
                nombre = "Sin"
                indice = None
            else:
                self.circulo(x, y + 9, 12, fill=muestra["color_muestra"],
                             outline=ROSA if activo else BORDE, width=2, tags=(etiqueta,))
                nombre = acortar(muestra["nombre"], 8)
                indice = numero - 1
            self.texto(x, y + 25, nombre, 8, SUAVE, ancla="center", etiquetas=(etiqueta,))
            self.hacer_clic(etiqueta, lambda indice=indice: self.elegir_maquillaje(tipo, indice))

    def dibujar_columna_color(self):
        """Columna 2: tono y subtono (barras) y la paleta de ropa."""
        datos = self.datos
        tono = str(datos["tono"]).lower()
        subtono = str(datos["subtono"]).lower()
        subtono_con_tilde = {"frio": "frío", "calido": "cálido"}.get(subtono, subtono)
        recomendados = list(datos["paleta"]["recomendados"])[:5]
        evitar = list(datos["paleta"]["evitar"])[:3]
        izquierda, ancho = 430, 330

        # Tarjeta de tono y subtono
        self.tarjeta(izquierda, 100, izquierda + ancho, 300)
        self.texto(izquierda + 20, 116, separar_letras("TU TONO"), 11, SUAVE)
        self.barra_con_perilla(izquierda + 20, 146, ancho - 40, 10, ["#F6E0CE", "#43271A"],
                               POSICION_TONO.get(tono, 0.5))
        self.nombres_bajo_la_barra(izquierda + 20, 178, ancho - 40, ("Claro", "Medio", "Oscuro"), tono)
        self.texto(izquierda + 20, 208, separar_letras("TU SUBTONO"), 11, SUAVE)
        self.barra_con_perilla(izquierda + 20, 238, ancho - 40, 10, ["#B9C4E8", "#E8D5CC", "#E8B96A"],
                               POSICION_SUBTONO.get(subtono, 0.5))
        self.nombres_bajo_la_barra(izquierda + 20, 268, ancho - 40, ("Frío", "Neutro", "Cálido"),
                                   subtono_con_tilde)

        # Tarjeta de la paleta de ropa
        self.tarjeta(izquierda, 316, izquierda + ancho, 556)
        self.texto(izquierda + 20, 332, "Tu paleta de ropa", 14, BLANCO, "bold")
        self.texto(izquierda + 20, 360, separar_letras("TE FAVORECEN"), 11, ROSA, "bold")
        for numero, (nombre, color) in enumerate(recomendados):
            x = izquierda + 40 + numero * 62
            self.circulo(x, 398, 22, fill=mezclar(FONDO, color, 0.25), outline="")
            self.circulo(x, 398, 19, fill=color, outline="")
            self.texto(x, 428, acortar(nombre, 11), 11, SUAVE, ancla="center")
        self.texto(izquierda + 20, 458, separar_letras("MEJOR EVITAR"), 11, SUAVE)
        for numero, (nombre, color) in enumerate(evitar):
            x = izquierda + 40 + numero * 62
            self.circulo(x, 494, 17, fill=color, outline="")
            self.linea(x - 12, 506, x + 12, 482, fill=TARJETA, width=3)      # raya: "no usar"
            self.texto(x, 520, acortar(nombre, 11), 11, SUAVE, ancla="center")

        if datos.get("aviso"):
            self.texto(izquierda + 4, 574, datos["aviso"], 11, ROSA, ancho=ancho)
        self.texto(izquierda + 4, 612, "Son sugerencias basadas en colorimetría, no una verdad absoluta.",
                   11, SUAVE, ancho=ancho)

    def dibujar_columna_estilos(self):
        """Columna 3: el resultado en grande y los estilos de ropa."""
        datos = self.datos
        estilos = list(datos.get("estilos") or [])[:3]
        izquierda, ancho = 790, 290

        # Tarjeta con el resultado: esfera del color de piel, tono y subtono
        self.tarjeta(izquierda, 100, izquierda + ancho, 200)
        self.esfera(izquierda + 46, 150, 34, datos.get("color_de_piel"))
        self.texto(izquierda + 98, 118, separar_letras("TU RESULTADO"), 11, SUAVE)
        self.texto(izquierda + 98, 136, str(datos["tono"]).capitalize(), 24, BLANCO, "bold")
        self.texto(izquierda + 98, 168, str(datos["subtono"]).capitalize(), 16, ROSA, "bold")

        # Tarjeta con los estilos de ropa
        self.tarjeta(izquierda, 216, izquierda + ancho, 556)
        self.texto(izquierda + 20, 232, "Estilos que te quedan bien", 14, BLANCO, "bold")
        if not estilos:
            self.texto(izquierda + 20, 270, "Todavía no hay estilos para mostrar.", 13, SUAVE)
        for numero, (nombre, descripcion) in enumerate(estilos):
            y = 268 + numero * 96
            self.circulo(izquierda + 34, y + 14, 14, fill=ROSA, outline="")
            self.texto(izquierda + 34, y + 14, str(numero + 1), 13, FONDO, "bold", ancla="center")
            self.texto(izquierda + 60, y + 2, acortar(nombre, 22), 14, BLANCO, "bold")
            self.texto(izquierda + 60, y + 26, descripcion, 12, SUAVE, ancho=ancho - 80)

    def empezar_de_nuevo(self):
        """Botón 'Nueva foto': olvida todo y vuelve al inicio."""
        self.datos = None
        self.foto_y_cara = None
        self.recorte_foto = None
        self.cara_en_recorte = None
        self.fotos_probadas = {}
        self.base_elegida = 0
        self.rubor_elegido = 0
        self.labial_elegido = 0
        self.mostrar_inicio()

    # -------------------------------------------------------------------------
    # 3.8 Pantalla 5: Error
    # -------------------------------------------------------------------------
    def mostrar_error(self, mensaje):
        """Muestra un cuadro con el mensaje, encima de la pantalla de inicio oscurecida."""
        self.oscurecer = 0.62
        self.mostrar_inicio()
        self.oscurecer = 0.0
        self.pantalla = "error"
        for nombre in self.nombres_de_botones:      # los botones de atrás ya no deben funcionar
            self.lienzo.tag_unbind(nombre, "<Button-1>")
            self.lienzo.tag_unbind(nombre, "<Enter>")
        self.lienzo.config(cursor="")

        izquierda = (ANCHO - 480) / 2               # el cuadro queda en el centro de la ventana
        self.rectangulo_redondeado(izquierda, 230, izquierda + 480, 440, 22, fill=OSCURO, outline=BORDE, width=1)
        self.circulo(izquierda + 52, 300, 26, fill=ROSA, outline="")
        self.texto(izquierda + 52, 300, "!", 28, FONDO, "bold", ancla="center")
        self.texto(izquierda + 98, 272, "No pudimos continuar", 18, BLANCO, "bold")
        self.texto(izquierda + 98, 304, mensaje, 14, SUAVE, ancho=340)
        self.boton(izquierda + 322, 374, 130, 46, "Aceptar", self.mostrar_inicio, tamano=15)


def main():
    ventana = tk.Tk()
    Lumi(ventana)
    ventana.mainloop()


if __name__ == "__main__":
    main()
