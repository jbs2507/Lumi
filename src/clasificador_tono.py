"""clasificador_tono.py — Módulo 3 de Lumi.

Responsabilidad: entrenar, evaluar, guardar, cargar y usar los dos modelos KNN
(uno para el tono y otro para el subtono).
Requisitos relacionados: RF-06, RNF-06, CA-04 y CA-05.

Los modelos aprenden de datos/colores_referencia.csv (columnas L, a, b, tono,
subtono) y se guardan con pickle en modelos/.
"""

import math
import pickle
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier


RUTA_PROYECTO = Path(__file__).resolve().parent.parent
RUTA_REFERENCIA = RUTA_PROYECTO / "datos" / "colores_referencia.csv"
CARPETA_MODELOS = RUTA_PROYECTO / "modelos"
NOMBRE_MODELO_TONO = "modelo_tono.pkl"
NOMBRE_MODELO_SUBTONO = "modelo_subtono.pkl"

TONOS = ["claro", "medio", "oscuro"]
SUBTONOS = ["cálido", "frío", "neutro"]
COLUMNAS = ["L", "a", "b", "tono", "subtono"]

# Valores iniciales de PLAN.md (secciones 6 y 8).
VECINOS = 5               # k del KNN
SEMILLA = 42              # para que el entrenamiento se repita igual
PROPORCION_PRUEBA = 0.20  # 80 % entrenar, 20 % probar
MINIMO_POR_TONO = 20      # mínimo de ejemplos por tono (PLAN.md, sección 8)

# Metas de la especificación (CA-04 y CA-05; propuestas y ajustables).
META_PRECISION = 70.0
META_DIFERENCIA = 15.0


# ----------------------------------------------------------------------
# Datos
# ----------------------------------------------------------------------

def cargar_datos_referencia(ruta=None):
    """Lee y valida colores_referencia.csv.

    Devuelve un DataFrame con las columnas L, a, b, tono y subtono.
    Lanza ValueError (con mensaje en español) si falta el archivo, faltan
    columnas, hay valores vacíos o no permitidos, o hay pocos ejemplos.
    """
    ruta = Path(ruta) if ruta is not None else RUTA_REFERENCIA

    if not ruta.exists():
        raise ValueError(f"No se encontró el archivo de datos: {ruta.name}.")

    try:
        datos = pd.read_csv(ruta, encoding="utf-8-sig")
    except Exception as error:
        raise ValueError(f"No se pudo leer {ruta.name}: {error}")

    faltan = [c for c in COLUMNAS if c not in datos.columns]
    if faltan:
        raise ValueError(
            f"El archivo {ruta.name} no tiene las columnas: {', '.join(faltan)}."
        )

    datos = datos[COLUMNAS].copy()

    if datos.isnull().any().any():
        raise ValueError(f"El archivo {ruta.name} tiene valores vacíos.")

    for columna in ["tono", "subtono"]:
        datos[columna] = datos[columna].astype(str).str.strip().str.lower()

    if not datos["tono"].isin(TONOS).all():
        raise ValueError("La columna tono solo puede tener: claro, medio u oscuro.")

    if not datos["subtono"].isin(SUBTONOS).all():
        raise ValueError("La columna subtono solo puede tener: cálido, frío o neutro.")

    for columna in ["L", "a", "b"]:
        datos[columna] = pd.to_numeric(datos[columna], errors="coerce")

    if datos[["L", "a", "b"]].isnull().any().any():
        raise ValueError("Las columnas L, a y b deben tener solo números.")

    if not datos["L"].between(0, 100).all():
        raise ValueError("Hay valores de L fuera del rango de 0 a 100.")

    if not datos["a"].between(-128, 127).all() or not datos["b"].between(-128, 127).all():
        raise ValueError("Hay valores de a o b fuera del rango de -128 a 127.")

    conteo = datos["tono"].value_counts()
    for tono in TONOS:
        if conteo.get(tono, 0) < MINIMO_POR_TONO:
            raise ValueError(
                f"Faltan ejemplos de tono {tono}: hay {conteo.get(tono, 0)} "
                f"y se necesitan mínimo {MINIMO_POR_TONO}."
            )

    return datos.reset_index(drop=True)


def dividir_datos(datos):
    """Divide los datos en entrenamiento (80 %) y prueba (20 %).

    Mantiene la misma proporción de cada grupo (tono + subtono) y usa una
    semilla fija, así el resultado es repetible.
    """
    grupos = datos["tono"] + "_" + datos["subtono"]

    # Si algún grupo tiene muy pocos ejemplos, se separa solo por tono.
    if grupos.value_counts().min() < 2:
        grupos = datos["tono"]

    entrenamiento, prueba = train_test_split(
        datos,
        test_size=PROPORCION_PRUEBA,
        stratify=grupos,
        random_state=SEMILLA,
    )
    return entrenamiento.reset_index(drop=True), prueba.reset_index(drop=True)


# ----------------------------------------------------------------------
# Entrenar, guardar y cargar
# ----------------------------------------------------------------------

def entrenar_modelo(ruta_datos=None, carpeta_modelos=None):
    """Entrena los dos modelos KNN y los guarda con pickle.

    Recibe:
        ruta_datos: CSV de colores de referencia (por defecto el del proyecto).
        carpeta_modelos: dónde guardar los .pkl (por defecto modelos/).

    Devuelve:
        (modelo_tono, modelo_subtono, prueba), donde prueba es la tabla del 20 %
        que el modelo no vio, para pasarla a evaluar_modelo.
    """
    carpeta = Path(carpeta_modelos) if carpeta_modelos is not None else CARPETA_MODELOS

    datos = cargar_datos_referencia(ruta_datos)
    entrenamiento, prueba = dividir_datos(datos)

    X = entrenamiento[["L", "a", "b"]].to_numpy()

    modelo_tono = KNeighborsClassifier(n_neighbors=VECINOS)
    modelo_tono.fit(X, entrenamiento["tono"])

    modelo_subtono = KNeighborsClassifier(n_neighbors=VECINOS)
    modelo_subtono.fit(X, entrenamiento["subtono"])

    carpeta.mkdir(parents=True, exist_ok=True)

    with open(carpeta / NOMBRE_MODELO_TONO, "wb") as archivo:
        pickle.dump(modelo_tono, archivo)

    with open(carpeta / NOMBRE_MODELO_SUBTONO, "wb") as archivo:
        pickle.dump(modelo_subtono, archivo)

    _cargar_modelos.cache_clear()

    return modelo_tono, modelo_subtono, prueba


@lru_cache(maxsize=4)
def _cargar_modelos(carpeta):
    """Carga los dos .pkl (una sola vez por carpeta)."""
    carpeta = Path(carpeta)
    modelos = []

    for nombre in (NOMBRE_MODELO_TONO, NOMBRE_MODELO_SUBTONO):
        ruta = carpeta / nombre

        if not ruta.exists():
            raise ValueError(
                f"No se encontró el modelo entrenado ({nombre}). "
                "Primero hay que entrenarlo (entrenar_modelo)."
            )

        try:
            with open(ruta, "rb") as archivo:
                modelos.append(pickle.load(archivo))
        except Exception as error:
            raise ValueError(f"No se pudo abrir {nombre}: {error}")

    return tuple(modelos)


# ----------------------------------------------------------------------
# Evaluar
# ----------------------------------------------------------------------

def _precision_por_grupo(real, predicho):
    """Porcentaje de aciertos dentro de cada tono real (claro, medio, oscuro)."""
    resultado = {}

    for tono in TONOS:
        mascara = (real["tono"] == tono).to_numpy()

        if mascara.sum() == 0:
            resultado[tono] = None
        else:
            resultado[tono] = round(
                100.0 * accuracy_score(real.loc[mascara, predicho.name], predicho[mascara]), 2
            )

    return resultado


def _diferencia(precisiones):
    """Diferencia en puntos entre el mejor y el peor grupo."""
    valores = [v for v in precisiones.values() if v is not None]
    return round(max(valores) - min(valores), 2) if valores else None


def evaluar_modelo(modelo_tono, modelo_subtono, prueba):
    """Mide qué tan bien funcionan los modelos con datos que no vieron.

    Devuelve un diccionario con:
        precision_tono, precision_subtono: porcentaje de aciertos general.
        precision_por_tono: aciertos al clasificar el TONO en cada grupo.
        precision_subtono_por_tono: aciertos al clasificar el SUBTONO dentro
            de cada grupo de tono.
        diferencia_tono, diferencia_subtono: puntos entre el mejor y el peor
            grupo (RNF-06 / CA-05).
        matriz_tono, matriz_subtono: matrices de confusión (listas) y
            etiquetas_tono, etiquetas_subtono con su orden.
        cumple_ca04, cumple_ca05: si se llegó a las metas (70 % y 15 puntos).
    """
    X = prueba[["L", "a", "b"]].to_numpy()

    pred_tono = pd.Series(modelo_tono.predict(X), name="tono")
    pred_subtono = pd.Series(modelo_subtono.predict(X), name="subtono")

    precision_tono = round(100.0 * accuracy_score(prueba["tono"], pred_tono), 2)
    precision_subtono = round(100.0 * accuracy_score(prueba["subtono"], pred_subtono), 2)

    por_tono = _precision_por_grupo(prueba, pred_tono)
    subtono_por_tono = _precision_por_grupo(prueba, pred_subtono)

    dif_tono = _diferencia(por_tono)
    dif_subtono = _diferencia(subtono_por_tono)

    return {
        "precision_tono": precision_tono,
        "precision_subtono": precision_subtono,
        "precision_por_tono": por_tono,
        "precision_subtono_por_tono": subtono_por_tono,
        "diferencia_tono": dif_tono,
        "diferencia_subtono": dif_subtono,
        "etiquetas_tono": TONOS,
        "etiquetas_subtono": SUBTONOS,
        "matriz_tono": confusion_matrix(prueba["tono"], pred_tono, labels=TONOS).tolist(),
        "matriz_subtono": confusion_matrix(prueba["subtono"], pred_subtono, labels=SUBTONOS).tolist(),
        "cumple_ca04": precision_tono >= META_PRECISION and precision_subtono >= META_PRECISION,
        "cumple_ca05": (
            dif_tono is not None and dif_subtono is not None
            and dif_tono <= META_DIFERENCIA and dif_subtono <= META_DIFERENCIA
        ),
    }


# ----------------------------------------------------------------------
# Usar
# ----------------------------------------------------------------------

def clasificar_tono_subtono(L, a, b, carpeta_modelos=None):
    """Clasifica el tono y el subtono de un color de piel.

    Recibe:
        L, a, b: color principal en la escala real de LAB.
        carpeta_modelos: (opcional) carpeta con los .pkl; por defecto modelos/.

    Devuelve:
        (tono, subtono), por ejemplo ("medio", "cálido").
    """
    valores = (L, a, b)

    if any(isinstance(v, bool) or not isinstance(v, (int, float, np.integer, np.floating))
           for v in valores):
        raise ValueError("Los valores LAB deben ser numéricos.")

    if not all(math.isfinite(v) for v in valores):
        raise ValueError("Los valores LAB deben ser finitos.")

    if not 0 <= L <= 100:
        raise ValueError("El valor L debe estar entre 0 y 100.")

    if not -128 <= a <= 127 or not -128 <= b <= 127:
        raise ValueError("Los valores a y b están fuera del rango LAB.")

    carpeta = Path(carpeta_modelos) if carpeta_modelos is not None else CARPETA_MODELOS
    modelo_tono, modelo_subtono = _cargar_modelos(str(carpeta))

    muestra = np.array([[L, a, b]], dtype=np.float64)

    tono = str(modelo_tono.predict(muestra)[0])
    subtono = str(modelo_subtono.predict(muestra)[0])

    return tono, subtono
