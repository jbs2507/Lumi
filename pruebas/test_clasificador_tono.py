"""Pruebas del clasificador (RF-06). Ejecutar: python pruebas/test_clasificador_tono.py

IMPORTANTE: los datos de esta prueba se inventan aquí SOLO para comprobar que el
código funciona (entrenar, guardar, cargar, clasificar, evaluar). NO son datos
reales ni sirven para medir la precisión del proyecto: esa medición se hace con
datos/colores_referencia.csv (tarea T03), que arma el equipo.
"""
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import clasificador_tono as ct


def mensaje_de(funcion, *args, **kwargs):
    try:
        funcion(*args, **kwargs)
    except ValueError as error:
        return str(error)
    raise AssertionError("Se esperaba un ValueError y no ocurrió.")


def datos_de_juguete(por_grupo=8):
    """Tabla inventada con 9 grupos bien separados (solo para probar el código)."""
    rng = np.random.default_rng(0)
    centros_L = {"oscuro": 25, "medio": 55, "claro": 85}
    centros_ab = {"cálido": (2, 22), "frío": (22, 2), "neutro": (12, 12)}
    filas = []
    for tono, L in centros_L.items():
        for subtono, (a, b) in centros_ab.items():
            for _ in range(por_grupo):
                filas.append((L + rng.normal(0, 1), a + rng.normal(0, 1), b + rng.normal(0, 1), tono, subtono))
    return pd.DataFrame(filas, columns=["L", "a", "b", "tono", "subtono"])


print("PRUEBAS DEL CLASIFICADOR DE TONO")
print("-" * 40)

with tempfile.TemporaryDirectory() as carpeta:
    carpeta = Path(carpeta)
    csv = carpeta / "referencia.csv"
    modelos = carpeta / "modelos"
    datos_de_juguete().to_csv(csv, index=False)

    # Sin modelos guardados: mensaje claro.
    assert "No se encontró el modelo" in mensaje_de(ct.clasificar_tono_subtono, 55, 0, 20, carpeta_modelos=modelos)
    print("Correcto: falta el modelo -> mensaje claro")

    # Entrenar: guarda los dos .pkl y deja 80/20.
    modelo_tono, modelo_subtono, prueba = ct.entrenar_modelo(csv, modelos)
    assert (modelos / "modelo_tono.pkl").exists() and (modelos / "modelo_subtono.pkl").exists()
    assert len(prueba) == 15   # 20 % de 72 filas (scikit-learn redondea hacia arriba)
    assert modelo_tono.n_neighbors == 5
    print("Correcto: modelos guardados. Datos de prueba:", len(prueba))

    # Repetible: entrenar dos veces da la misma división.
    _, _, prueba2 = ct.entrenar_modelo(csv, modelos)
    assert prueba.equals(prueba2)
    print("Correcto: la división 80/20 se repite igual")

    # Las 9 combinaciones (CP-08, CP-09): siempre valores permitidos.
    esperados = [(85, 2, 22, "claro", "cálido"), (85, 22, 2, "claro", "frío"), (85, 12, 12, "claro", "neutro"),
                 (55, 2, 22, "medio", "cálido"), (55, 22, 2, "medio", "frío"), (55, 12, 12, "medio", "neutro"),
                 (25, 2, 22, "oscuro", "cálido"), (25, 22, 2, "oscuro", "frío"), (25, 12, 12, "oscuro", "neutro")]
    for L, a, b, tono, subtono in esperados:
        resultado = ct.clasificar_tono_subtono(L, a, b, carpeta_modelos=modelos)
        assert resultado == (tono, subtono), (L, a, b, resultado)
        assert resultado[0] in ct.TONOS and resultado[1] in ct.SUBTONOS
    print("Correcto: las 9 combinaciones")

    # Evaluar: devuelve precisión general, por grupo, diferencia y matrices.
    informe = ct.evaluar_modelo(modelo_tono, modelo_subtono, prueba)
    assert set(informe["precision_por_tono"]) == {"claro", "medio", "oscuro"}
    assert 0 <= informe["precision_tono"] <= 100
    assert np.array(informe["matriz_tono"]).shape == (3, 3)
    assert np.array(informe["matriz_tono"]).sum() == len(prueba)
    print("Correcto: evaluación ->", informe["precision_tono"], "% tono,", informe["precision_subtono"], "% subtono")

    # Datos malos.
    malo = datos_de_juguete(); malo.loc[0, "tono"] = "morado"; malo.to_csv(csv, index=False)
    assert "claro, medio u oscuro" in mensaje_de(ct.cargar_datos_referencia, csv)
    pocos = datos_de_juguete(por_grupo=1); pocos.to_csv(csv, index=False)
    assert "Faltan ejemplos" in mensaje_de(ct.cargar_datos_referencia, csv)
    assert "No se encontró el archivo de datos" in mensaje_de(ct.cargar_datos_referencia, carpeta / "nada.csv")
    print("Correcto: datos de referencia inválidos rechazados")

    # Valores LAB inválidos.
    datos_de_juguete().to_csv(csv, index=False)
    ct.entrenar_modelo(csv, modelos)
    assert "entre 0 y 100" in mensaje_de(ct.clasificar_tono_subtono, 150, 10, 10, carpeta_modelos=modelos)
    assert "fuera del rango" in mensaje_de(ct.clasificar_tono_subtono, 50, 300, 10, carpeta_modelos=modelos)
    assert "numéricos" in mensaje_de(ct.clasificar_tono_subtono, "50", 10, 10, carpeta_modelos=modelos)
    print("Correcto: valores LAB inválidos rechazados")

print("\nTodas las pruebas del clasificador terminaron correctamente.")