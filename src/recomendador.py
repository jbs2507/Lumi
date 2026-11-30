"""recomendador.py — Módulo 4 de Lumi.

Responsabilidad: buscar las bases de maquillaje y la paleta de ropa según el
tono y el subtono. Requisitos relacionados: RF-07, RF-08 y regla RN-05.
Todos los errores se avisan con ValueError y un mensaje en español.
"""

from pathlib import Path
import pandas as pd


# Rutas de los archivos CSV
RUTA_PROYECTO = Path(__file__).resolve().parent.parent
RUTA_BASES = RUTA_PROYECTO / "datos" / "catalogo_bases.csv"
RUTA_PALETAS = RUTA_PROYECTO / "datos" / "paletas_ropa.csv"


def cargar_csv(ruta, columnas):
    """
    Lee un archivo CSV y verifica que tenga las columnas necesarias.
    """

    if not ruta.exists():
        raise ValueError(
            f"No se encontró el archivo de datos: {ruta.name}."
        )

    try:
        datos = pd.read_csv(ruta, encoding="utf-8-sig")
    except Exception as error:
        raise ValueError(
            f"No se pudo leer {ruta.name}: {error}"
        )

    if not all(columna in datos.columns for columna in columnas):
        raise ValueError(
            f"El archivo {ruta.name} no tiene las columnas necesarias: "
            f"{', '.join(columnas)}."
        )

    return datos


def recomendar_bases(tono, subtono):
    """
    Recomienda tres bases según el tono y subtono.

    Si no encuentra tres coincidencias exactas,
    completa con bases del mismo tono y otros subtonos.

    Retorna:
        (lista_de_bases, aviso)
    """

    tonos_validos = ["claro", "medio", "oscuro"]
    subtonos_validos = ["frío", "neutro", "cálido"]

    tono = tono.strip().lower()
    subtono = subtono.strip().lower()

    if tono not in tonos_validos:
        raise ValueError("El tono debe ser claro, medio u oscuro.")

    if subtono not in subtonos_validos:
        raise ValueError("El subtono debe ser frío, neutro o cálido.")

    columnas = [
        "nombre",
        "marca",
        "tono",
        "subtono",
        "color_muestra"
    ]

    datos = cargar_csv(RUTA_BASES, columnas)

    # Limpiar espacios y unificar las letras minúsculas
    for columna in ["tono", "subtono"]:
        datos[columna] = datos[columna].astype(str).str.strip().str.lower()

    # Buscar primero las coincidencias exactas
    coincidencias = datos[
        (datos["tono"] == tono) &
        (datos["subtono"] == subtono)
    ].copy()

    aviso = None

    # Si faltan bases, completar con el mismo tono
    if len(coincidencias) < 3:

        otras_bases = datos[
            (datos["tono"] == tono) &
            (datos["subtono"] != subtono)
        ]

        otras_bases = otras_bases[
            ~otras_bases["nombre"].isin(coincidencias["nombre"])
        ]

        cantidad_faltante = 3 - len(coincidencias)

        coincidencias = pd.concat(
            [
                coincidencias,
                otras_bases.head(cantidad_faltante)
            ],
            ignore_index=True
        )

        aviso = (
            "No encontramos tres bases con coincidencia exacta. "
            "Completamos las recomendaciones con bases del mismo "
            "tono y otro subtono. Verifica el color antes de comprar."
        )

    # Convertir las filas en una lista de diccionarios
    bases = []

    for _, fila in coincidencias.head(3).iterrows():
        bases.append({
            "nombre": str(fila["nombre"]),
            "marca": str(fila["marca"]),
            "color_muestra": str(fila["color_muestra"])
        })

    if len(bases) < 3:
        aviso = (
            "El catálogo no tiene suficientes bases para completar "
            "tres recomendaciones de este tono."
        )

    return bases, aviso


def convertir_colores(texto):
    """
    Convierte un texto como:
    Terracota:#C65D3A;Mostaza:#D6A52B

    En una lista de tuplas:
    [("Terracota", "#C65D3A"), ("Mostaza", "#D6A52B")]
    """

    colores = []

    for elemento in str(texto).split(";"):

        if ":" not in elemento:
            raise ValueError(
                f"Formato de color incorrecto: {elemento}"
            )

        nombre, codigo = elemento.split(":", 1)

        nombre = nombre.strip()
        codigo = codigo.strip()

        if not nombre:
            raise ValueError("Hay un color sin nombre.")

        if (
            len(codigo) != 7
            or not codigo.startswith("#")
            or any(caracter not in "0123456789ABCDEFabcdef"
                   for caracter in codigo[1:])
        ):
            raise ValueError(
                f"El código HEX de {nombre} no es válido."
            )

        colores.append((nombre, codigo))

    return colores


def recomendar_paleta_ropa(subtono):
    """
    Busca la paleta de ropa correspondiente al subtono.

    Retorna un diccionario con:
    - recomendados
    - evitar
    """

    subtonos_validos = ["frío", "neutro", "cálido"]

    subtono = subtono.strip().lower()

    if subtono not in subtonos_validos:
        raise ValueError(
            "El subtono debe ser frío, neutro o cálido."
        )

    columnas = [
        "subtono",
        "colores_recomendados",
        "colores_evitar"
    ]

    datos = cargar_csv(RUTA_PALETAS, columnas)

    datos["subtono"] = (
        datos["subtono"].astype(str).str.strip().str.lower()
    )

    resultado = datos[datos["subtono"] == subtono]

    if resultado.empty:
        raise ValueError(
            f"No se encontró una paleta para el subtono {subtono}."
        )

    fila = resultado.iloc[0]

    recomendados = convertir_colores(
        fila["colores_recomendados"]
    )

    evitar = convertir_colores(
        fila["colores_evitar"]
    )

    if len(recomendados) < 5 or len(evitar) < 3:
        raise ValueError(
            "La paleta debe tener mínimo 5 colores recomendados "
            "y 3 colores a evitar."
        )

    return {
        "recomendados": recomendados,
        "evitar": evitar
    }
