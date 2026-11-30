"""interfaz.py — Ventana de Lumi (Tkinter).

Responsable: Juliana Betancur Salcedo (T15).

Esta capa SOLO dibuja pantallas y llama a los módulos de procesamiento
(según CONSTITUTION.md: la interfaz no contiene lógica de ML ni de imagen).

Pantallas: Inicio -> Analizando -> Resultados (y un cuadro de error).

Contrato con los módulos de Daniela (ver README.md):
    detector_piel.validar_foto(ruta)                  -> imagen BGR (numpy)
    detector_piel.detectar_cara(imagen)               -> (x, y, ancho, alto)
    detector_piel.recortar_zonas_piel(imagen, cara)   -> píxeles de piel (N, 3)
    extractor_color.calcular_color_principal(pixeles) -> (L, a, b)
    clasificador_tono.clasificar_tono_subtono(L,a,b)  -> (tono, subtono)
    recomendador.recomendar_bases(tono, subtono)      -> (lista_de_3_bases, aviso | None)
    recomendador.recomendar_paleta_ropa(subtono)      -> {"recomendados": [...], "evitar": [...]}
Las funciones que fallen deben lanzar ValueError con un mensaje en español.

Si los módulos reales todavía no existen, se usa simulador_backend.py y la
ventana muestra "MODO DEMO" para que no se confunda con resultados reales.
"""
import base64
import math
import queue
import threading
import tkinter as tk
from tkinter import filedialog

import cv2
import numpy as np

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

# ----------------------------------------------------------------------------
# Constantes de diseño (coordenadas pensadas para una ventana de 960 x 700)
# ----------------------------------------------------------------------------
ANCHO, ALTO = 960, 700
FUENTE = "Segoe UI"

FONDO = "#16101C"
ROSA = "#FF8FB1"
BLANCO = "#FFFFFF"
SUAVE = "#CFC4D8"
APAGADO = "#7D7188"
VIDRIO = "#29232E"
VIDRIO_2 = "#322B38"
BORDE = "#3B3447"
PLACEHOLDER = "#2A2033"

TONOS_PIEL = ["#F6E0CE", "#EBCBAE", "#DDB48F", "#CF9D74", "#BD8559",
              "#A96F47", "#8F5A38", "#74462C", "#5A3623", "#43271A"]
POS_TONO = {"claro": 0.12, "medio": 0.5, "oscuro": 0.88}
POS_SUBTONO = {"frío": 0.12, "frio": 0.12, "neutro": 0.5, "cálido": 0.88, "calido": 0.88}
ESTRELLAS = [(70, 90, 2, .5), (180, 520, 3, .35), (320, 640, 2, .45), (430, 60, 2, .4),
             (500, 600, 3, .3), (610, 40, 2, .5), (900, 70, 3, .4), (930, 380, 2, .35),
             (880, 640, 2, .5), (540, 400, 2, .3), (120, 330, 2, .3), (260, 120, 2, .4)]
# (texto mientras trabaja, texto cuando termina)
PASOS = [("Validando tu foto", "Foto validada"),
         ("Buscando tu cara", "Cara detectada"),
         ("Leyendo el color de tu piel", "Color de piel leído"),
         ("Clasificando tono y subtono", "Tono y subtono listos"),
         ("Buscando tus recomendaciones", "Recomendaciones listas")]


# ----------------------------------------------------------------------------
# Funciones pequeñas de color e imagen
# ----------------------------------------------------------------------------
def a_rgb(color):
    color = color.lstrip("#")
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))


def a_hex(rgb):
    return "#%02X%02X%02X" % tuple(max(0, min(255, int(round(v)))) for v in rgb)


def mezclar(c1, c2, t):
    """Mezcla dos colores hex. t=0 devuelve c1, t=1 devuelve c2."""
    r1, r2 = a_rgb(c1), a_rgb(c2)
    return a_hex([r1[i] + (r2[i] - r1[i]) * t for i in range(3)])


def luminancia(color):
    r, g, b = a_rgb(color)
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255


def espaciado(texto):
    """Simula el espacio entre letras (Tkinter no lo trae)."""
    return "   ".join(" ".join(palabra) for palabra in texto.split(" "))


def corto(texto, limite=13):
    texto = str(texto)
    return texto if len(texto) <= limite else texto[:limite - 1] + "…"


def lab_a_hex(L, a, b):
    """Convierte el color de piel (L, a, b) a un color hex para pintar la esfera."""
    try:
        lab = np.array([[[L, a, b]]], dtype=np.float32)
        bgr = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)[0, 0]
        return a_hex([min(1.0, max(0.0, float(v))) * 255 for v in (bgr[2], bgr[1], bgr[0])])
    except Exception:
        return None


def recorte_circular(imagen, cara, diametro):
    """Recorta la cara en un cuadrado, lo vuelve círculo y lo deja del tamaño pedido."""
    alto, ancho = imagen.shape[:2]
    if cara:
        x, y, cw, ch = cara
        cx, cy = x + cw // 2, y + ch // 2
        lado = int(max(cw, ch) * 1.7)
    else:
        cx, cy, lado = ancho // 2, alto // 2, min(ancho, alto)
    lado = max(2, min(lado, ancho, alto))
    x0 = min(max(cx - lado // 2, 0), ancho - lado)
    y0 = min(max(cy - lado // 2, 0), alto - lado)
    recorte = imagen[y0:y0 + lado, x0:x0 + lado]
    recorte = cv2.resize(recorte, (diametro, diametro), interpolation=cv2.INTER_AREA)
    mascara = np.zeros((diametro, diametro), np.uint8)
    cv2.circle(mascara, (diametro // 2, diametro // 2), diametro // 2, 255, -1)
    return np.dstack([recorte, mascara])        # BGR + canal alfa: fuera del círculo es transparente


def a_photoimage(imagen_bgr):
    """OpenCV -> PNG (con transparencia) -> PhotoImage de Tkinter (así no hace falta Pillow)."""
    ok, buffer = cv2.imencode(".png", imagen_bgr)
    return tk.PhotoImage(data=base64.b64encode(buffer.tobytes()).decode("ascii"))


# ----------------------------------------------------------------------------
# La aplicación
# ----------------------------------------------------------------------------
class Lumi:
    def __init__(self, root):
        self.root = root
        root.title("Lumi")
        root.configure(bg=FONDO)
        root.resizable(False, False)

        # Si la pantalla es pequeña, se reduce todo el diseño proporcionalmente.
        self.esc = min(1.0,
                       (root.winfo_screenheight() - 120) / ALTO,
                       (root.winfo_screenwidth() - 40) / ANCHO)
        self.canvas = tk.Canvas(root, width=self.s(ANCHO), height=self.s(ALTO),
                                bg=FONDO, highlightthickness=0)
        self.canvas.pack()

        self.cola = queue.Queue()
        self.ocupado = False
        self.pantalla = None
        self.imagenes = []          # referencias para que Tkinter no borre las imágenes
        self.foto_cara = None       # (imagen, cara) SOLO en memoria, nunca se guarda
        self.datos = None
        self.paso = 1
        self.t_escaner = 0.0
        self.scan_ids = ()
        self.velo = 0.0             # >0 oscurece lo que se dibuja (fondo del cuadro de error)
        self.tags_botones = []

        root.update_idletasks()
        x = (root.winfo_screenwidth() - root.winfo_reqwidth()) // 2
        y = max(0, (root.winfo_screenheight() - root.winfo_reqheight()) // 2 - 20)
        root.geometry("+%d+%d" % (x, y))

        self.pantalla_inicio()

    # ------------------------------------------------------------------ dibujo
    def s(self, valor):
        return int(round(valor * self.esc))

    def fuente(self, px, peso="normal"):
        return (FUENTE, -max(8, self.s(px)), peso)

    def limpiar(self):
        self.canvas.delete("all")
        self.imagenes = []
        self.pantalla = None
        self.tags_botones = []
        self.canvas.config(cursor="")

    def _velo(self, kw):
        if self.velo:
            for clave in ("fill", "outline"):
                if kw.get(clave):
                    kw[clave] = mezclar(kw[clave], "#0A060E", self.velo)
        return kw

    def circulo(self, cx, cy, r, **kw):
        self._velo(kw)
        if "width" in kw:
            kw["width"] = max(1, self.s(kw["width"]))
        return self.canvas.create_oval(self.s(cx - r), self.s(cy - r),
                                       self.s(cx + r), self.s(cy + r), **kw)

    def rect(self, x1, y1, x2, y2, **kw):
        self._velo(kw)
        if "width" in kw:
            kw["width"] = max(1, self.s(kw["width"]))
        return self.canvas.create_rectangle(self.s(x1), self.s(y1), self.s(x2), self.s(y2), **kw)

    def rect_redondo(self, x1, y1, x2, y2, r, **kw):
        self._velo(kw)
        r = min(r, (x2 - x1) / 2, (y2 - y1) / 2)
        pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
               x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
        if "width" in kw:
            kw["width"] = max(1, self.s(kw["width"]))
        return self.canvas.create_polygon([self.s(v) for v in pts], smooth=True, **kw)

    def linea(self, x1, y1, x2, y2, **kw):
        self._velo(kw)
        kw["width"] = max(1, self.s(kw.get("width", 1)))
        return self.canvas.create_line(self.s(x1), self.s(y1), self.s(x2), self.s(y2), **kw)

    def texto(self, x, y, txt, px, color=BLANCO, peso="normal", anchor="nw",
              ancho=None, tags=()):
        if self.velo:
            color = mezclar(color, "#0A060E", self.velo)
        return self.canvas.create_text(self.s(x), self.s(y), text=txt, fill=color,
                                       anchor=anchor, font=self.fuente(px, peso),
                                       width=self.s(ancho) if ancho else 0, tags=tags)

    def pildora(self, x, y, w, h, color, tags):
        """Rectángulo con los extremos totalmente redondos."""
        r = h / 2
        self.circulo(x + r, y + r, r, fill=color, outline="", tags=tags)
        self.circulo(x + w - r, y + r, r, fill=color, outline="", tags=tags)
        self.rect(x + r, y, x + w - r, y + h, fill=color, outline="", tags=tags)

    def boton(self, x, y, w, h, texto, comando, relleno=ROSA, color_texto=FONDO,
              borde="", px=16):
        tag = "btn%d_%d" % (x, y)
        self.tags_botones.append(tag)
        if relleno == ROSA and not borde:
            self.pildora(x - 3, y - 3, w + 6, h + 6, mezclar(FONDO, ROSA, 0.25), ())
        if borde:
            self.pildora(x, y, w, h, borde, (tag,))
            self.pildora(x + 2, y + 2, w - 4, h - 4, relleno, (tag,))
        else:
            self.pildora(x, y, w, h, relleno, (tag,))
        self.texto(x + w / 2, y + h / 2, texto, px, color_texto, "bold",
                   anchor="center", tags=(tag,))
        self.canvas.tag_bind(tag, "<Button-1>", lambda e: comando())
        self.canvas.tag_bind(tag, "<Enter>", lambda e: self.canvas.config(cursor="hand2"))
        self.canvas.tag_bind(tag, "<Leave>", lambda e: self.canvas.config(cursor=""))

    def resplandor(self, cx, cy, radio=330, intensidad=0.26):
        pasos = 24
        for i in range(pasos):
            t = i / (pasos - 1)
            self.circulo(cx, cy, radio * (1 - 0.95 * t),
                         fill=mezclar(FONDO, ROSA, intensidad * t ** 1.6), outline="")

    def estrellas(self):
        for x, y, z, o in ESTRELLAS:
            self.circulo(x, y, z / 2 + 0.5, fill=mezclar(FONDO, BLANCO, o), outline="")

    def esfera(self, cx, cy, radio, base=None):
        """Esfera con volumen, hecha con círculos concéntricos (Tkinter no tiene degradados)."""
        if base:
            sombra = mezclar(base, "#3A1020", 0.5)
            medio = base
            luz = mezclar(base, BLANCO, 0.35)
        else:
            sombra, medio, luz = "#8E4F63", "#D89A7A", "#F8D7B8"
        pasos = 40
        for i in range(pasos):
            t = i / (pasos - 1)
            color = mezclar(sombra, medio, t * 2) if t < 0.5 else mezclar(medio, luz, (t - 0.5) * 2)
            self.circulo(cx - 0.30 * radio * t, cy - 0.32 * radio * t,
                         radio * (1 - 0.9 * t), fill=color, outline="")

    def esquinas(self, cx, cy, mitad=165, largo=30):
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = cx + sx * mitad, cy + sy * mitad
                self.linea(x, y, x - sx * largo, y, fill=ROSA, width=3)
                self.linea(x, y, x, y - sy * largo, fill=ROSA, width=3)

    def anillos(self, cx, cy, r1, r2, color2=None):
        self.circulo(cx, cy, r1, outline=mezclar(FONDO, BLANCO, 0.14), width=1)
        self.circulo(cx, cy, r2, outline=color2 or mezclar(FONDO, BLANCO, 0.22), width=1)

    def logo(self):
        self.texto(56, 36, espaciado("LUMI"), 14, BLANCO, "bold")
        if MODO_DEMO:
            self.texto(ANCHO / 2, 24, "MODO DEMO · datos de ejemplo", 11, ROSA, "bold", anchor="n")

    @staticmethod
    def en_orbita(cx, cy, r, k, n):
        ang = math.radians(-90 + 360 * k / n)
        return cx + r * math.cos(ang), cy + r * math.sin(ang)

    # ---------------------------------------------------------------- Inicio
    def pantalla_inicio(self):
        self.limpiar()
        self.pantalla = "inicio"
        cx, cy = 735, 350
        self.resplandor(cx, cy)
        self.estrellas()
        self.anillos(cx, cy, 260, 190)
        self.esfera(cx, cy, 150)
        self.esquinas(cx, cy)
        self.linea(cx - 150, cy, cx + 150, cy, fill=mezclar(FONDO, ROSA, 0.3), width=8)
        self.linea(cx - 150, cy, cx + 150, cy, fill=ROSA, width=2)

        for k, color in enumerate(TONOS_PIEL):
            x, y = self.en_orbita(cx, cy, 190, k, 10)
            self.circulo(x, y, 21, fill=mezclar(FONDO, color, 0.22), outline="")
            self.circulo(x, y, 17, fill=FONDO, outline="")
            self.circulo(x, y, 14, fill=color, outline="")
        x, y = self.en_orbita(cx, cy, 190, 4, 10)
        self.circulo(x, y, 21, outline=ROSA, width=2)
        self.rect_redondo(x - 18, y + 30, x + 18, y + 54, 12, fill=ROSA, outline="")
        self.texto(x, y + 42, "Tú", 12, FONDO, "bold", anchor="center")

        self.logo()
        self.texto(56, 150, espaciado("ANÁLISIS DE COLOR"), 12, ROSA, "bold")
        self.texto(56, 190, "Tu piel", 48, BLANCO, "bold")
        self.texto(56, 246, "tiene un tono.", 48, BLANCO, "bold")
        self.texto(56, 302, "Encuéntralo.", 48, ROSA, "bold")
        self.texto(56, 380, "Sube una foto y recibe tu base ideal y los colores "
                            "de ropa que te iluminan.", 16, SUAVE, ancho=380)
        self.boton(56, 455, 190, 56, "Subir foto", self.abrir_foto)
        self.texto(56, 540, "Tu foto no se guarda ni sale de tu computador.", 12, SUAVE)

    # ------------------------------------------------------------ Subir foto
    def abrir_foto(self):
        if self.ocupado:
            return
        ruta = filedialog.askopenfilename(
            parent=self.root, title="Elige tu foto",
            filetypes=[("Imágenes", "*.jpg *.jpeg *.png"), ("Todos los archivos", "*.*")])
        if not ruta:            # cerró el selector sin elegir: no pasa nada
            return
        self.pantalla_analizando()
        self.ocupado = True
        threading.Thread(target=self._trabajo, args=(ruta,), daemon=True).start()
        self.root.after(60, self._revisar_cola)

    def _trabajo(self, ruta):
        """Corre en otro hilo para que la ventana no se congele."""
        try:
            self.cola.put(("paso", 1))
            imagen = detector_piel.validar_foto(ruta)
            self.cola.put(("paso", 2))
            cara = detector_piel.detectar_cara(imagen)
            self.cola.put(("cara", imagen, cara))
            self.cola.put(("paso", 3))
            pixeles = detector_piel.recortar_zonas_piel(imagen, cara)
            L, a, b = extractor_color.calcular_color_principal(pixeles)
            self.cola.put(("paso", 4))
            tono, subtono = clasificador_tono.clasificar_tono_subtono(L, a, b)
            self.cola.put(("paso", 5))
            bases, aviso = recomendador.recomendar_bases(tono, subtono)
            paleta = recomendador.recomendar_paleta_ropa(subtono)
            self.cola.put(("fin", {"tono": tono, "subtono": subtono, "bases": bases,
                                   "aviso": aviso, "paleta": paleta,
                                   "color_hex": lab_a_hex(L, a, b)}))
        except ValueError as error:
            self.cola.put(("error", str(error)))
        except Exception as error:      # cualquier otro fallo: mensaje claro, sin cerrar
            print("Error inesperado:", repr(error))
            self.cola.put(("error", "Ocurrió un problema inesperado. Prueba con otra foto."))

    def _revisar_cola(self):
        try:
            while True:
                mensaje = self.cola.get_nowait()
                tipo = mensaje[0]
                if tipo == "paso":
                    self.paso = mensaje[1]
                    if self.pantalla == "analizando":
                        self.dibujar_pasos()
                elif tipo == "cara":
                    self.foto_cara = (mensaje[1], mensaje[2])
                    if self.pantalla == "analizando":
                        self.dibujar_foto_analisis()
                elif tipo == "fin":
                    self.ocupado = False
                    self.datos = mensaje[1]
                    try:
                        self.pantalla_resultados()
                    except Exception as error:
                        print("No se pudo mostrar el resultado:", repr(error))
                        self.pantalla_error("No pudimos mostrar los resultados. Prueba con otra foto.")
                    return
                elif tipo == "error":
                    self.ocupado = False
                    self.foto_cara = None
                    self.pantalla_error(mensaje[1])
                    return
        except queue.Empty:
            pass
        if self.ocupado:
            self.root.after(60, self._revisar_cola)

    # -------------------------------------------------------------- Analizando
    def pantalla_analizando(self):
        self.limpiar()
        self.pantalla = "analizando"
        self.paso = 1
        cx, cy = 735, 350
        self.resplandor(cx, cy)
        self.estrellas()
        self.anillos(cx, cy, 260, 190, mezclar(FONDO, ROSA, 0.4))
        self.circulo(cx, cy, 150, fill=PLACEHOLDER, outline="", tags=("foto",))
        self.esquinas(cx, cy)
        self.scan_ids = (
            self.linea(cx - 140, cy, cx + 140, cy, fill=mezclar(FONDO, ROSA, 0.35), width=9),
            self.linea(cx - 140, cy, cx + 140, cy, fill=ROSA, width=3))

        self.logo()
        self.texto(56, 150, espaciado("ANALIZANDO"), 12, ROSA, "bold")
        self.texto(56, 188, "Leyendo el color\nde tu piel", 40, BLANCO, "bold")
        self.dibujar_pasos()
        self.t_escaner = 0.0
        self._animar_escaner()

    def dibujar_pasos(self):
        self.canvas.delete("pasos")
        for i, (presente, pasado) in enumerate(PASOS, start=1):
            y = 312 + (i - 1) * 40
            if i < self.paso:
                self.circulo(68, y + 12, 12, fill=ROSA, outline="", tags=("pasos",))
                self.texto(68, y + 12, "✓", 13, FONDO, "bold", anchor="center", tags=("pasos",))
                self.texto(96, y + 12, pasado, 15, SUAVE, anchor="w", tags=("pasos",))
            elif i == self.paso:
                self.circulo(68, y + 12, 12, outline=ROSA, width=2, tags=("pasos",))
                self.circulo(68, y + 12, 5, fill=ROSA, outline="", tags=("pasos",))
                self.texto(96, y + 12, presente, 15, BLANCO, "bold", anchor="w", tags=("pasos",))
            else:
                self.circulo(68, y + 12, 12, outline=mezclar(FONDO, BLANCO, 0.22), width=2,
                             tags=("pasos",))
                self.texto(96, y + 12, presente, 15, APAGADO, anchor="w", tags=("pasos",))
        # barra de progreso
        fraccion = min(self.paso, 5) / 5
        self.rect_redondo(56, 530, 316, 538, 4, fill=mezclar(FONDO, BLANCO, 0.12),
                          outline="", tags=("pasos",))
        self.rect_redondo(56, 530, 56 + 260 * fraccion, 538, 4, fill=ROSA, outline="",
                          tags=("pasos",))
        self.texto(332, 534, "Paso %d de 5" % min(self.paso, 5), 12, SUAVE, anchor="w",
                   tags=("pasos",))

    def dibujar_foto_analisis(self):
        """Cambia el círculo oscuro por la foto del usuario (solo en memoria)."""
        if not self.foto_cara:
            return
        imagen, cara = self.foto_cara
        recorte = recorte_circular(imagen, cara, self.s(300))
        foto = a_photoimage(recorte)
        self.imagenes.append(foto)
        self.canvas.delete("foto")
        self.canvas.create_image(self.s(735), self.s(350), image=foto, tags=("foto",))
        for ident in self.scan_ids:
            self.canvas.tag_raise(ident)

    def _animar_escaner(self):
        if self.pantalla != "analizando":
            return
        self.t_escaner += 0.07
        dy = 125 * math.sin(self.t_escaner)
        mitad = math.sqrt(max(0.0, 150 ** 2 - dy ** 2)) - 6
        for ident in self.scan_ids:
            self.canvas.coords(ident, self.s(735 - mitad), self.s(350 + dy),
                               self.s(735 + mitad), self.s(350 + dy))
        self.root.after(33, self._animar_escaner)

    # -------------------------------------------------------------- Resultados
    def barra_degradado(self, x, y, ancho, alto, colores, posicion):
        pasos = max(2, int(ancho / 3))
        for i in range(pasos):
            t = i / (pasos - 1)
            if len(colores) == 2:
                color = mezclar(colores[0], colores[1], t)
            elif t < 0.5:
                color = mezclar(colores[0], colores[1], t * 2)
            else:
                color = mezclar(colores[1], colores[2], (t - 0.5) * 2)
            self.rect(x + i * ancho / pasos, y, x + (i + 1) * ancho / pasos + 1, y + alto,
                      fill=color, outline="")
        px, py = x + ancho * posicion, y + alto / 2
        self.circulo(px, py, 17, fill=mezclar(VIDRIO, ROSA, 0.3), outline="")
        self.circulo(px, py, 10, fill=FONDO, outline=ROSA, width=3)

    def etiquetas_escala(self, x, y, ancho, nombres, activo):
        anclas = ("w", "center", "e")
        xs = (x, x + ancho / 2, x + ancho)
        for nombre, ax, ancla in zip(nombres, xs, anclas):
            es_activo = nombre.lower() == activo
            self.texto(ax, y, nombre, 12, ROSA if es_activo else SUAVE,
                       "bold" if es_activo else "normal", anchor=ancla)

    def pantalla_resultados(self):
        datos = self.datos
        tono = str(datos["tono"]).lower()
        subtono = str(datos["subtono"]).lower()
        base_hex = datos.get("color_hex")
        recomendados = list(datos["paleta"]["recomendados"])[:5]
        evitar = list(datos["paleta"]["evitar"])[:3]
        bases = list(datos["bases"])[:3]

        # La miniatura se crea ANTES de borrar la pantalla y la foto original se descarta.
        miniatura = None
        if self.foto_cara:
            imagen, cara = self.foto_cara
            miniatura = a_photoimage(recorte_circular(imagen, cara, self.s(60)))
        self.foto_cara = None

        self.limpiar()
        self.pantalla = "resultados"
        if miniatura:
            self.imagenes.append(miniatura)

        cx, cy = 270, 355
        self.resplandor(cx, cy, 300)
        self.estrellas()
        self.logo()
        self.boton(774, 26, 130, 44, "Nueva foto", self.nueva_foto, relleno=FONDO,
                   color_texto=ROSA, borde=ROSA, px=14)

        # ---- órbita de colores de ropa
        self.anillos(cx, cy, 215, 150)
        n = len(recomendados)
        for k in range(n):
            x, y = self.en_orbita(cx, cy, 215, k, n)
            self.linea(cx, cy, x, y, fill=mezclar(FONDO, ROSA, 0.4), width=1)
        self.esfera(cx, cy, 85, base_hex)
        color_txt = FONDO if luminancia(base_hex or "#D89A7A") > 0.45 else BLANCO
        self.texto(cx, cy - 10, str(datos["tono"]).capitalize(), 26, color_txt, "bold", anchor="center")
        self.texto(cx, cy + 22, str(datos["subtono"]).capitalize(), 15, color_txt, anchor="center")
        for k, (nombre, color) in enumerate(recomendados):
            x, y = self.en_orbita(cx, cy, 215, k, n)
            self.circulo(x, y, 30, fill=mezclar(FONDO, color, 0.25), outline="")
            self.circulo(x, y, 26, fill=FONDO, outline="")
            self.circulo(x, y, 23, fill=color, outline="")
            self.texto(x, y + 40, corto(nombre), 12, SUAVE, anchor="center")
        self.texto(cx, 620, espaciado("COLORES QUE TE FAVORECEN"), 11, ROSA, "bold", anchor="center")

        # ---- columna derecha
        x0, ancho = 540, 364
        self.circulo(570, 130, 31, outline=ROSA, width=2, dash=(4, 3))
        if miniatura:
            self.canvas.create_image(self.s(570), self.s(130), image=miniatura)
        else:
            self.circulo(570, 130, 28, fill=PLACEHOLDER, outline="")
        self.texto(612, 130, "Analizamos frente y mejillas.\nTu foto no se guardó.", 12, SUAVE, anchor="w")

        self.rect_redondo(x0, 175, x0 + ancho, 372, 22, fill=VIDRIO, outline=BORDE, width=1)
        self.texto(x0 + 20, 192, espaciado("TU TONO"), 11, SUAVE)
        self.barra_degradado(x0 + 20, 222, ancho - 40, 10, ["#F6E0CE", "#43271A"],
                             POS_TONO.get(tono, 0.5))
        self.etiquetas_escala(x0 + 20, 254, ancho - 40, ("Claro", "Medio", "Oscuro"), tono)
        self.texto(x0 + 20, 286, espaciado("TU SUBTONO"), 11, SUAVE)
        self.barra_degradado(x0 + 20, 316, ancho - 40, 10, ["#B9C4E8", "#E8D5CC", "#E8B96A"],
                             POS_SUBTONO.get(subtono, 0.5))
        sub_norm = {"frio": "frío", "calido": "cálido"}.get(subtono, subtono)
        self.etiquetas_escala(x0 + 20, 344, ancho - 40, ("Frío", "Neutro", "Cálido"), sub_norm)

        self.rect_redondo(x0, 386, x0 + ancho, 544, 22, fill=VIDRIO, outline=BORDE, width=1)
        self.texto(x0 + 20, 400, "Tus bases ideales", 14, BLANCO, "bold")
        if bases:
            w = (ancho - 40 - 10 * (len(bases) - 1)) / len(bases)
            for i, base in enumerate(bases):
                bx = x0 + 20 + i * (w + 10)
                self.rect_redondo(bx, 430, bx + w, 530, 14, fill=VIDRIO_2, outline="")
                self.circulo(bx + w / 2, 459, 23, fill=base["color_muestra"], outline="")
                self.texto(bx + w / 2, 492, corto(base["nombre"], 12), 14, BLANCO, "bold", anchor="center")
                self.texto(bx + w / 2, 512, corto(base["marca"], 14), 12, SUAVE, anchor="center")

        self.texto(x0 + 4, 578, espaciado("MEJOR EVITAR"), 11, SUAVE)
        for i, (nombre, color) in enumerate(evitar):
            x = x0 + 150 + i * 78
            self.circulo(x, 585, 19, fill=color, outline="")
            self.linea(x - 14, 599, x + 14, 571, fill=FONDO, width=3)
            self.texto(x, 614, corto(nombre, 12), 12, SUAVE, anchor="center")

        if datos.get("aviso"):
            self.texto(x0 + 4, 636, datos["aviso"], 11, ROSA, ancho=ancho)
        self.texto(x0 + 4, 658, "Son sugerencias basadas en colorimetría, no una verdad absoluta.",
                   11, SUAVE, ancho=ancho)

    def nueva_foto(self):
        self.datos = None
        self.foto_cara = None
        self.pantalla_inicio()

    # ------------------------------------------------------------------ Error
    def pantalla_error(self, mensaje):
        self.velo = 0.62
        self.pantalla_inicio()
        self.velo = 0.0
        self.pantalla = "error"
        for tag in self.tags_botones:           # el fondo no debe responder a clics
            self.canvas.tag_unbind(tag, "<Button-1>")
            self.canvas.tag_unbind(tag, "<Enter>")
        self.canvas.config(cursor="")
        self.rect_redondo(240, 230, 720, 440, 22, fill=PLACEHOLDER, outline=BORDE, width=1)
        self.circulo(292, 300, 26, fill=ROSA, outline="")
        self.texto(292, 300, "!", 28, FONDO, "bold", anchor="center")
        self.texto(338, 272, "No pudimos analizar la foto", 18, BLANCO, "bold")
        self.texto(338, 304, mensaje, 14, SUAVE, ancho=340)
        self.boton(562, 374, 130, 46, "Aceptar", self.pantalla_inicio, px=15)


def main():
    root = tk.Tk()
    Lumi(root)
    root.mainloop()


if __name__ == "__main__":
    main()
