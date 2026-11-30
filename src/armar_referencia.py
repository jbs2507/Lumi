"""armar_referencia.py — Herramienta de T03 (no forma parte de la aplicación).

Lee una carpeta de fotos ETIQUETADAS POR EL NOMBRE DEL ARCHIVO, calcula el color
principal de la piel de cada una con los módulos de Lumi y escribe una fila por
foto en datos/colores_referencia.csv (L, a, b, tono, subtono).

Nombre de archivo:  <tono>_<subtono>_<número>.<jpg|png>
    claro_calido_01.jpg      medio_frio_03.png      oscuro_neutro_02.jpeg
(las tildes son opcionales: calido = cálido, frio = frío)

Uso, desde la carpeta lumi/:
    python -m src.armar_referencia                      # usa pruebas/fotos_prueba/
    python -m src.armar_referencia otra_carpeta
    python -m src.armar_referencia --reemplazar         # si el CSV ya existe

Privacidad: solo LEE las fotos y guarda números. Nunca copia ni guarda fotos.
La etiqueta (tono y subtono) la decide el equipo con el criterio escrito en el
README; esta herramienta NO adivina etiquetas.
"""

import argparse
from pathlib import Path

import pandas as pd

from src import clasificador_tono, detector_piel, extractor_color

RUTA_PROYECTO = Path(__file__).resolve().parent.parent
CARPETA_FOTOS = RUTA_PROYECTO / "pruebas" / "fotos_prueba"
SALIDA = clasificador_tono.RUTA_REFERENCIA

SUBTONOS = {"calido": "cálido", "cálido": "cálido", "frio": "frío",
            "frío": "frío", "neutro": "neutro"}
TONOS = {"claro", "medio", "oscuro"}


def leer_etiqueta(nombre_archivo):
    """Saca (tono, subtono) del nombre del archivo.

    Lanza ValueError si el nombre no sigue el formato <tono>_<subtono>_<n>.
    """
    partes = Path(nombre_archivo).stem.lower().split("_")

    if len(partes) < 2 or partes[0] not in TONOS or partes[1] not in SUBTONOS:
        raise ValueError(
            "el nombre debe ser <tono>_<subtono>_<número>, por ejemplo "
            "claro_calido_01.jpg"
        )

    return partes[0], SUBTONOS[partes[1]]


def armar_referencia(carpeta_fotos=None, salida=None, reemplazar=False):
    """Recorre las fotos, calcula L, a, b y guarda el CSV.

    Devuelve (tabla, omitidas) donde omitidas es una lista de (archivo, motivo).
    """
    carpeta = Path(carpeta_fotos) if carpeta_fotos is not None else CARPETA_FOTOS
    salida = Path(salida) if salida is not None else SALIDA

    if not carpeta.is_dir():
        raise ValueError(f"No existe la carpeta de fotos: {carpeta}")

    if salida.exists() and not reemplazar:
        raise ValueError(
            f"{salida.name} ya existe. Usa --reemplazar para sobrescribirlo."
        )

    filas, omitidas = [], []
    archivos = sorted(
        p for p in carpeta.iterdir()
        if p.suffix.lower() in detector_piel.EXTENSIONES_PERMITIDAS
    )

    for ruta in archivos:
        try:
            tono, subtono = leer_etiqueta(ruta.name)
            imagen = detector_piel.validar_foto(ruta)
            cara = detector_piel.detectar_cara(imagen)
            pixeles = detector_piel.recortar_zonas_piel(imagen, cara)
            L, a, b = extractor_color.calcular_color_principal(pixeles)
        except ValueError as error:
            omitidas.append((ruta.name, str(error)))
            continue

        filas.append({"L": L, "a": a, "b": b, "tono": tono, "subtono": subtono})

    tabla = pd.DataFrame(filas, columns=["L", "a", "b", "tono", "subtono"])

    if tabla.empty:
        raise ValueError("Ninguna foto se pudo procesar; no se escribió el CSV.")

    salida.parent.mkdir(parents=True, exist_ok=True)
    tabla.to_csv(salida, index=False, encoding="utf-8")

    return tabla, omitidas


def _imprimir_resumen(tabla, omitidas):
    print(f"\nFilas guardadas: {len(tabla)}")
    print("\nConteo por tono y subtono (T03 pide mínimo 20 por tono):")
    print(pd.crosstab(tabla["tono"], tabla["subtono"], margins=True).to_string())

    for archivo, motivo in omitidas:
        print(f"  OMITIDA {archivo}: {motivo}")


if __name__ == "__main__":
    lector = argparse.ArgumentParser(description="Arma datos/colores_referencia.csv")
    lector.add_argument("carpeta", nargs="?", default=None)
    lector.add_argument("--reemplazar", action="store_true")
    argumentos = lector.parse_args()

    try:
        tabla, omitidas = armar_referencia(argumentos.carpeta, reemplazar=argumentos.reemplazar)
    except ValueError as error:
        raise SystemExit(f"Error: {error}")

    _imprimir_resumen(tabla, omitidas)