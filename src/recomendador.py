"""recomendador.py — Módulo 4 de Lumi.

Responsabilidad: buscar las bases de maquillaje y la paleta de ropa según el
tono y el subtono. Requisitos relacionados: RF-07, RF-08 y regla RN-05.
Todos los errores se avisan con ValueError y un mensaje en español.
"""

from pathlib import Path
import random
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

    else:
        # Cambiar la selección entre consultas y priorizar marcas distintas.
        seleccionadas = []
        marcas = coincidencias["marca"].dropna().unique().tolist()
        random.shuffle(marcas)

        for marca in marcas:
            opciones_marca = coincidencias[coincidencias["marca"] == marca]
            seleccionadas.append(opciones_marca.iloc[random.randrange(len(opciones_marca))])
            if len(seleccionadas) == 3:
                break

        if len(seleccionadas) < 3:
            nombres_seleccionados = [fila["nombre"] for fila in seleccionadas]
            restantes = coincidencias[
                ~coincidencias["nombre"].isin(nombres_seleccionados)
            ]
            indices = random.sample(list(restantes.index), min(3 - len(seleccionadas), len(restantes)))
            seleccionadas.extend(restantes.loc[indice] for indice in indices)

        coincidencias = pd.DataFrame(seleccionadas)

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
        "recomendados": random.sample(recomendados, min(5, len(recomendados))),
        "evitar": random.sample(evitar, min(3, len(evitar)))
    }


def recomendar_estilos_ropa(tono, subtono):
    """Sugiere tres estilos según profundidad y subtono, en formato (título, descripción)."""
    tonos_validos = ["claro", "medio", "oscuro"]
    subtonos_validos = ["frío", "neutro", "cálido"]

    tono = tono.strip().lower()
    subtono = subtono.strip().lower()

    if tono not in tonos_validos:
        raise ValueError("El tono debe ser claro, medio u oscuro.")
    if subtono not in subtonos_validos:
        raise ValueError("El subtono debe ser frío, neutro o cálido.")

    paleta_estilos = {
        "frío": (
            ("Casual urbano", "Combina denim índigo y prendas lisas en azul, ciruela o rosa frío."),
            ("Elegante moderno", "Elige cortes limpios en azul marino o gris y suma un acento vino o plateado."),
            ("Romántico contemporáneo", "Prueba capas suaves en lavanda, frambuesa o verde esmeralda."),
        ),
        "neutro": (
            ("Casual equilibrado", "Mezcla básicos de tonos medios con verde jade, topo o azul suave."),
            ("Minimalista versátil", "Usa líneas sencillas y combina neutros cálidos y fríos en distintas texturas."),
            ("Creativo natural", "Añade un color apagado —ciruela, rosa empolvado o verde azulado— como acento."),
        ),
        "cálido": (
            ("Casual natural", "Combina denim con prendas en terracota, oliva o crema y texturas mate."),
            ("Elegante cálido", "Prueba siluetas limpias en camel o chocolate con detalles dorados discretos."),
            ("Bohemio actual", "Integra capas ligeras, estampados orgánicos y acentos coral o mostaza."),
        ),
    }

    ajustes_tono = {
        "claro": " Prefiere contrastes suaves y colores de intensidad media.",
        "medio": " Puedes equilibrar tonos suaves con acentos de mayor intensidad.",
        "oscuro": " Los contrastes definidos y los colores saturados pueden dar presencia al conjunto.",
    }

    return [
        (nombre, descripcion + ajustes_tono[tono])
        for nombre, descripcion in paleta_estilos[subtono]
    ]


<<<<<<< HEAD
def _validar_subtono_maquillaje(subtono):
    subtono = subtono.strip().lower()
    if subtono not in ("cálido", "frío", "neutro"):
        raise ValueError("El subtono debe ser frío, neutro o cálido.")
    return subtono


def recomendar_rubor(subtono):
    """Devuelve tres tonos de rubor como diccionarios nombre/color_muestra."""
    subtono = _validar_subtono_maquillaje(subtono)
    paletas = {
        "cálido": [
            {"nombre": "Durazno", "color_muestra": "#E99578"},
            {"nombre": "Coral cálido", "color_muestra": "#E87968"},
            {"nombre": "Terracota suave", "color_muestra": "#C97962"},
        ],
        "frío": [
            {"nombre": "Rosa pétalo", "color_muestra": "#D9829B"},
            {"nombre": "Baya suave", "color_muestra": "#B85F7D"},
            {"nombre": "Malva", "color_muestra": "#A97691"},
        ],
        "neutro": [
            {"nombre": "Rosa empolvado", "color_muestra": "#C98288"},
            {"nombre": "Melocotón neutro", "color_muestra": "#D9907E"},
            {"nombre": "Palo de rosa", "color_muestra": "#A96E73"},
        ],
    }
    return [dict(color) for color in paletas[subtono]]


def recomendar_labiales(subtono):
    """Devuelve cinco labiales sugeridos en formato nombre/color_muestra."""
    subtono = _validar_subtono_maquillaje(subtono)
    paletas = {
        "cálido": [
            {"nombre": "Nude durazno", "color_muestra": "#C98268"},
            {"nombre": "Coral cálido", "color_muestra": "#D85F4D"},
            {"nombre": "Rosa canela", "color_muestra": "#B96D5B"},
            {"nombre": "Ladrillo suave", "color_muestra": "#A94F3E"},
            {"nombre": "Rojo tomate", "color_muestra": "#C44336"},
        ],
        "frío": [
            {"nombre": "Rosa malva", "color_muestra": "#B86F89"},
            {"nombre": "Baya", "color_muestra": "#963F62"},
            {"nombre": "Rosa frío", "color_muestra": "#CB718B"},
            {"nombre": "Ciruela suave", "color_muestra": "#854A68"},
            {"nombre": "Rojo cereza", "color_muestra": "#B3314B"},
        ],
        "neutro": [
            {"nombre": "Rosa nude", "color_muestra": "#B97878"},
            {"nombre": "Palo de rosa", "color_muestra": "#A85F68"},
            {"nombre": "Malva neutro", "color_muestra": "#9B687B"},
            {"nombre": "Terracota rosada", "color_muestra": "#B96D5E"},
            {"nombre": "Rojo suave", "color_muestra": "#B74648"},
        ],
    }
    return [dict(color) for color in paletas[subtono]]
=======
def recomendar_rubores(tono, subtono):
    """Recomienda tres tonos de rubor según el tono y subtono."""
    tonos_validos = ["claro", "medio", "oscuro"]
    subtonos_validos = ["frío", "neutro", "cálido"]

    tono = tono.strip().lower()
    subtono = subtono.strip().lower()

    if tono not in tonos_validos:
        raise ValueError("El tono debe ser claro, medio u oscuro.")
    if subtono not in subtonos_validos:
        raise ValueError("El subtono debe ser frío, neutro o cálido.")

    paletas = {
        "claro": {
            "frío": [("Rosa helado", "#D99AAA"), ("Frambuesa suave", "#B96F82"), ("Malva rosado", "#A87991")],
            "neutro": [("Rosa empolvado", "#C58C98"), ("Durazno claro", "#D7A58F"), ("Cereza suave", "#B66F72")],
            "cálido": [("Melocotón", "#DFA18A"), ("Coral suave", "#D98173"), ("Terracota claro", "#C68A70")],
        },
        "medio": {
            "frío": [("Rosa baya", "#B86F82"), ("Frambuesa", "#9E5368"), ("Ciruela suave", "#8F6278")],
            "neutro": [("Rosa tierra", "#B9787E"), ("Durazno medio", "#C98D70"), ("Café rosado", "#A56D68")],
            "cálido": [("Coral cálido", "#C96F5D"), ("Terracota", "#A85F48"), ("Bronce rosado", "#B56F59")],
        },
        "oscuro": {
            "frío": [("Baya intensa", "#8E405E"), ("Ciruela", "#70455D"), ("Frambuesa profunda", "#8A3F52")],
            "neutro": [("Cereza", "#963F4E"), ("Cacao rosado", "#854A4D"), ("Granate suave", "#75464E")],
            "cálido": [("Terracota intenso", "#964936"), ("Rojo ladrillo", "#873D36"), ("Bronce cálido", "#92513C")],
        },
    }

    return [
        {"nombre": nombre, "marca": "Tono recomendado", "color_muestra": color}
        for nombre, color in paletas[tono][subtono]
    ], None


def recomendar_labiales(tono, subtono):
    """Recomienda tres tonos de labial según el tono y subtono."""
    tonos_validos = ["claro", "medio", "oscuro"]
    subtonos_validos = ["frío", "neutro", "cálido"]

    tono = tono.strip().lower()
    subtono = subtono.strip().lower()

    if tono not in tonos_validos:
        raise ValueError("El tono debe ser claro, medio u oscuro.")
    if subtono not in subtonos_validos:
        raise ValueError("El subtono debe ser frío, neutro o cálido.")

    paletas = {
        "frío": [
            ("Rosa frío", "#C56F86"),
            ("Frambuesa", "#9E405C"),
            ("Ciruela", "#743B66"),
        ],
        "neutro": [
            ("Rosa nude", "#B8797C"),
            ("Mauve", "#956C78"),
            ("Rojo rosado", "#A84E5C"),
        ],
        "cálido": [
            ("Coral", "#C96C5A"),
            ("Terracota", "#A85A43"),
            ("Rojo cálido", "#98433A"),
        ],
    }

    ajustes_tono = {
        "claro": {
            "Rosa frío": "#D58BA0", "Frambuesa": "#B45A73", "Ciruela": "#86536F",
            "Rosa nude": "#C99091", "Mauve": "#A47A84", "Rojo rosado": "#B75D68",
            "Coral": "#D68070", "Terracota": "#BC7057", "Rojo cálido": "#AD5749",
        },
        "medio": {},
        "oscuro": {
            "Rosa frío": "#A44F66", "Frambuesa": "#803548", "Ciruela": "#5C304F",
            "Rosa nude": "#96575E", "Mauve": "#7A5560", "Rojo rosado": "#843D49",
            "Coral": "#A84F40", "Terracota": "#86412F", "Rojo cálido": "#7D302D",
        },
    }

    resultado = []
    for nombre, color in paletas[subtono]:
        color = ajustes_tono[tono].get(nombre, color)
        resultado.append({"nombre": nombre, "marca": "Tono recomendado", "color_muestra": color})
    return resultado, None
>>>>>>> ca52f5f (Despliegue)
