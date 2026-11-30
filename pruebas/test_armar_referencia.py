"""Pruebas de la herramienta armar_referencia. Ejecutar: python pruebas/test_armar_referencia.py"""
import sys
import tempfile
from pathlib import Path
from unittest import mock

import cv2
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import armar_referencia as ar


def mensaje_de(funcion, *args, **kwargs):
    try:
        funcion(*args, **kwargs)
    except ValueError as error:
        return str(error)
    raise AssertionError("Se esperaba un ValueError y no ocurrió.")


print("PRUEBAS DE ARMAR_REFERENCIA")
print("-" * 40)

# Etiquetas por nombre de archivo.
assert ar.leer_etiqueta("claro_calido_01.jpg") == ("claro", "cálido")
assert ar.leer_etiqueta("Medio_Frío_3.PNG") == ("medio", "frío")
assert ar.leer_etiqueta("oscuro_neutro.png") == ("oscuro", "neutro")
assert "<tono>_<subtono>" in mensaje_de(ar.leer_etiqueta, "foto1.jpg")
assert "<tono>_<subtono>" in mensaje_de(ar.leer_etiqueta, "moreno_calido_1.jpg")
print("Correcto: lectura de etiquetas")

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    fotos, salida = tmp / "fotos", tmp / "salida" / "ref.csv"
    fotos.mkdir()

    # Imágenes normales (el detector de caras se simula: aquí solo se prueba la herramienta).
    for nombre in ["claro_calido_01.png", "medio_frio_01.png", "foto_sin_etiqueta.png"]:
        cv2.imwrite(str(fotos / nombre), np.full((300, 300, 3), (120, 150, 200), np.uint8))
    (fotos / "oscuro_neutro_01.png").write_bytes(b"danada")
    (fotos / "notas.txt").write_text("se ignora")

    with mock.patch.object(ar.detector_piel, "detectar_cara", return_value=(50, 50, 200, 200)):
        tabla, omitidas = ar.armar_referencia(fotos, salida)

    assert len(tabla) == 2 and set(tabla["tono"]) == {"claro", "medio"}
    assert {n for n, _ in omitidas} == {"foto_sin_etiqueta.png", "oscuro_neutro_01.png"}
    guardado = pd.read_csv(salida)
    assert list(guardado.columns) == ["L", "a", "b", "tono", "subtono"] and len(guardado) == 2
    print("Correcto: 2 filas guardadas, 2 fotos omitidas con su motivo")

    # No se sobrescribe sin permiso.
    assert "--reemplazar" in mensaje_de(ar.armar_referencia, fotos, salida)
    assert "No existe la carpeta" in mensaje_de(ar.armar_referencia, tmp / "nada", salida)

    # Privacidad: no se creó ninguna imagen nueva.
    imagenes = sorted(p.name for p in tmp.rglob("*") if p.suffix.lower() in (".png", ".jpg", ".jpeg"))
    assert imagenes == sorted(["claro_calido_01.png", "medio_frio_01.png", "foto_sin_etiqueta.png", "oscuro_neutro_01.png"])
    print("Correcto: no sobrescribe sin permiso y no guarda fotos")

print("\nTodas las pruebas terminaron correctamente.")
