import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.recomendador import (
    recomendar_bases,
    recomendar_paleta_ropa,
    recomendar_rubores,
    recomendar_labiales
)

tonos = ["claro", "medio", "oscuro"]
subtonos = ["frío", "neutro", "cálido"]

print("PRUEBAS DEL RECOMENDADOR LUMI")
print("-" * 40)

# Probar las 9 combinaciones de bases
for tono in tonos:
    for subtono in subtonos:

        bases, aviso = recomendar_bases(tono, subtono)

        assert len(bases) == 3, (
            f"Error: {tono} - {subtono}"
        )

        print(f"\nTono: {tono} | Subtono: {subtono}")

        for base in bases:
            print(f"- {base['nombre']} ({base['marca']})")

        print("Aviso:", aviso)

# Probar las 3 paletas
for subtono in subtonos:

    paleta = recomendar_paleta_ropa(subtono)

    assert len(paleta["recomendados"]) >= 5
    assert len(paleta["evitar"]) >= 3

    print(f"\nPaleta: {subtono}")
    print("Recomendados:", paleta["recomendados"])
    print("A evitar:", paleta["evitar"])

# Probar las 3 recomendaciones de rubor y labial para las 9 combinaciones.
for tono in tonos:
    for subtono in subtonos:
        rubores, aviso_rubor = recomendar_rubores(tono, subtono)
        labiales, aviso_labial = recomendar_labiales(tono, subtono)
        assert len(rubores) == 3
        assert len(labiales) == 3
        assert aviso_rubor is None
        assert aviso_labial is None
        print(f"\nMaquillaje: {tono} - {subtono}")
        print("Rubores:", [rubor["nombre"] for rubor in rubores])
        print("Labiales:", [labial["nombre"] for labial in labiales])


# RN-05: si no hay 3 bases exactas, se completa con el mismo tono y se avisa.
from unittest import mock
import pandas as pd
from src import recomendador

catalogo = pd.DataFrame([
    ["Base A", "Marca", "medio", "cálido", "#D8A66E"],
    ["Base B", "Marca", "medio", "frío", "#D9AA94"],
    ["Base C", "Marca", "medio", "neutro", "#D7A982"],
    ["Base D", "Marca", "claro", "cálido", "#EFD3AD"],
], columns=["nombre", "marca", "tono", "subtono", "color_muestra"])

with mock.patch.object(recomendador, "cargar_csv", return_value=catalogo):
    bases, aviso = recomendar_bases("medio", "cálido")
    assert [b["nombre"] for b in bases][0] == "Base A" and len(bases) == 3
    assert aviso is not None and "mismo tono" in aviso
    print("\nCorrecto: sin 3 coincidencias exactas se completa y se avisa (RN-05)")

# Errores con mensaje claro en español.
def mensaje_de(funcion, *args):
    try:
        funcion(*args)
    except ValueError as error:
        return str(error)
    raise AssertionError("Se esperaba un ValueError y no ocurrió.")

assert "tono debe ser" in mensaje_de(recomendar_bases, "morado", "frío")
assert "subtono debe ser" in mensaje_de(recomendar_paleta_ropa, "rojo")

with mock.patch.object(recomendador, "RUTA_BASES", recomendador.RUTA_BASES.with_name("no_existe.csv")):
    assert "No se encontró el archivo de datos" in mensaje_de(recomendar_bases, "claro", "frío")
print("Correcto: errores con mensaje claro (incluye CSV faltante)")

print("\n¡Todas las pruebas terminaron correctamente!")
