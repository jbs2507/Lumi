"""Pruebas del detector de piel (RF-02, RF-03, RF-04). Ejecutar: python pruebas/test_detector_piel.py"""
import sys
import tempfile
from pathlib import Path
from unittest import mock

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import detector_piel
from src.detector_piel import validar_foto, detectar_cara, recortar_zonas_piel


def mensaje_de(funcion, *args):
    """Ejecuta la función y devuelve el mensaje del ValueError (o falla si no hubo error)."""
    try:
        funcion(*args)
    except ValueError as error:
        return str(error)
    raise AssertionError("Se esperaba un ValueError y no ocurrió.")


print("PRUEBAS DEL DETECTOR DE PIEL")
print("-" * 40)

with tempfile.TemporaryDirectory() as carpeta:
    carpeta = Path(carpeta)

    # CP-02: archivo que no es JPG/PNG.
    (carpeta / "nota.txt").write_text("hola")
    assert mensaje_de(validar_foto, carpeta / "nota.txt") == "Formato no válido. Usa una foto JPG o PNG."
    print("Correcto: .txt rechazado")

    # Archivo dañado con extensión .jpg y archivo inexistente.
    (carpeta / "rota.jpg").write_bytes(b"no soy una imagen")
    assert mensaje_de(validar_foto, carpeta / "rota.jpg") == "No pudimos abrir la foto. Prueba con otra."
    assert mensaje_de(validar_foto, carpeta / "no_existe.png") == "No pudimos abrir la foto. Prueba con otra."
    print("Correcto: archivo dañado e inexistente rechazados")

    # CP-03: foto muy oscura y foto muy brillante (RN-02).
    cv2.imwrite(str(carpeta / "negra.png"), np.zeros((200, 200, 3), np.uint8))
    cv2.imwrite(str(carpeta / "blanca.png"), np.full((200, 200, 3), 255, np.uint8))
    assert mensaje_de(validar_foto, carpeta / "negra.png") == "La luz no es suficiente. Prueba con luz natural."
    assert mensaje_de(validar_foto, carpeta / "blanca.png") == "La luz no es suficiente. Prueba con luz natural."
    print("Correcto: foto oscura y foto brillante rechazadas")

    # Foto normal: pasa y devuelve una imagen BGR; también con tilde en la ruta.
    carpeta_tilde = carpeta / "fotos mías"
    carpeta_tilde.mkdir()
    cv2.imwrite(str(carpeta / "normal.png"), np.full((200, 200, 3), 130, np.uint8))
    (carpeta_tilde / "normal.png").write_bytes((carpeta / "normal.png").read_bytes())
    for ruta in (carpeta / "normal.png", carpeta_tilde / "normal.png"):
        imagen = validar_foto(ruta)
        assert imagen.shape == (200, 200, 3)
    print("Correcto: foto normal aceptada (incluida ruta con tilde)")

    # CP-04: foto sin cara (ruido de paisaje).
    paisaje = np.random.default_rng(0).integers(60, 200, (400, 400, 3), dtype=np.uint8)
    assert mensaje_de(detectar_cara, paisaje) == "No encontramos una cara. Prueba con una foto de frente."
    print("Correcto: foto sin cara")

# CP-05 / RN-01: con más de una cara se rechaza (se simula el detector de OpenCV).
class DetectorFalso:
    def __init__(self, caras):
        self.caras = np.array(caras, dtype=np.int32).reshape(-1, 4)
    def empty(self):
        return False
    def detectMultiScale(self, *args, **kwargs):
        return self.caras

imagen_cualquiera = np.full((300, 300, 3), 130, np.uint8)

with mock.patch.object(detector_piel.cv2, "CascadeClassifier",
                       return_value=DetectorFalso([[10, 10, 100, 100], [150, 150, 90, 90]])):
    assert mensaje_de(detectar_cara, imagen_cualquiera) == "Hay varias personas. Sube una foto donde salgas sola."
print("Correcto: varias caras rechazadas")

with mock.patch.object(detector_piel.cv2, "CascadeClassifier",
                       return_value=DetectorFalso([[20, 30, 100, 110]])):
    assert detectar_cara(imagen_cualquiera) == (20, 30, 100, 110)
print("Correcto: una cara devuelve (x, y, ancho, alto)")

# CP-06: las tres zonas quedan DENTRO del rectángulo de la cara.
# Se pinta cada zona de un valor distinto para comprobar de dónde salen los píxeles.
imagen = np.zeros((400, 400, 3), np.uint8)
cara = (50, 60, 200, 240)
x, y, ancho, alto = cara
imagen[y:y + alto, x:x + ancho] = 100
pixeles = recortar_zonas_piel(imagen, cara)

assert pixeles.ndim == 2 and pixeles.shape[1] == 3 and len(pixeles) > 0
assert np.all(pixeles == 100), "Hay píxeles fuera de la cara"
print("Correcto: zonas dentro de la cara. Píxeles:", pixeles.shape)

# Cantidad esperada según los porcentajes del PLAN (frente + 2 mejillas).
esperado = 0
for ix, iy, fx, fy in detector_piel.ZONAS_PIEL.values():
    esperado += (int(ancho * fx) - int(ancho * ix)) * (int(alto * fy) - int(alto * iy))
assert len(pixeles) == esperado

# Las zonas no incluyen el centro de la cara (nariz/boca) ni los ojos.
imagen2 = imagen.copy()
cx1, cx2 = x + int(ancho * 0.40), x + int(ancho * 0.60)
imagen2[y + int(alto * 0.30):y + int(alto * 0.50), x:x + ancho] = 255   # franja de los ojos
imagen2[y + int(alto * 0.75):y + alto, x:x + ancho] = 255               # boca y mentón
assert np.all(recortar_zonas_piel(imagen2, cara) == 100)
print("Correcto: ojos, boca y mentón quedan fuera")

# Errores de recorte.
assert "fuera de los límites" in mensaje_de(recortar_zonas_piel, imagen, (300, 300, 200, 200))
assert "no son válidas" in mensaje_de(recortar_zonas_piel, imagen, (1, 2, 3))

print("\nTodas las pruebas del detector terminaron correctamente.")