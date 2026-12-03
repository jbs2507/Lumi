# Lumi

<<<<<<< HEAD
Aplicación de escritorio (Python) que recibe una foto de una cara, detecta el **tono** y el **subtono** de la piel y recomienda **bases de maquillaje, rubores, labiales y colores de ropa**. En resultados permite previsualizar rubor en los pómulos y color en los labios.
=======
Aplicación de escritorio (Python) que recibe una foto de una cara, detecta el **tono** y el **subtono** de la piel y recomienda **bases, rubores, labiales** y **colores de ropa**.
>>>>>>> ca52f5f (Despliegue)

> Proyecto final de Machine Learning · Daniela Bonilla Urrego y Juliana Betancur Salcedo
> Documentos del proyecto: `CONSTITUTION.md`, `PROJECT_SPEC.md`, `PLAN.md`, `TASKS.md`.

## Cómo ejecutar la interfaz

En Windows, abre PowerShell en la carpeta del proyecto y usa el mismo Python del entorno virtual para instalar y ejecutar. Si `.venv` todavía no existe, créalo primero:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -c "import cv2; print(cv2.__version__)"
.\.venv\Scripts\python.exe pruebas\probar_entorno.py
.\.venv\Scripts\python.exe src\interfaz.py
```

No mezcles `pip`/`python` del sistema con los del entorno virtual: OpenCV (`cv2`) debe instalarse en el mismo intérprete que ejecuta la interfaz. En Linux, Tkinter se instala aparte: `sudo apt install python3-tk`.

### Modo demo

Si los módulos de procesamiento todavía no existen en `src/`, la ventana usa `simulador_backend.py` y muestra **"MODO DEMO · datos de ejemplo"** arriba. Así se puede probar la interfaz sin esperar el backend. Los resultados en ese modo **no son reales**.

Para probar el cuadro de error en modo demo, usa una foto cuyo nombre contenga `sin_cara` (por ejemplo `foto_sin_cara.jpg`).

Cuando se integren los módulos reales (tarea T16) hay que borrar `src/simulador_backend.py`.

## Contrato entre la interfaz y los módulos

La interfaz (`src/interfaz.py`) solo dibuja y llama a estas funciones **en este orden**. Si una función falla, debe lanzar `ValueError("mensaje en español")` y la ventana mostrará ese mensaje tal cual.

| Módulo | Función | Recibe | Devuelve |
|---|---|---|---|
| `detector_piel` | `validar_foto(ruta)` | ruta del archivo | imagen BGR (arreglo de NumPy) |
| `detector_piel` | `detectar_cara(imagen)` | imagen | `(x, y, ancho, alto)` |
| `detector_piel` | `recortar_zonas_piel(imagen, cara)` | imagen y rectángulo de la cara | píxeles de piel, forma `(N, 3)` |
| `extractor_color` | `calcular_color_principal(pixeles)` | píxeles de piel | `(L, a, b)` en la escala real de LAB |
| `clasificador_tono` | `clasificar_tono_subtono(L, a, b)` | tres números | `(tono, subtono)`, por ejemplo `("medio", "cálido")` |
| `recomendador` | `recomendar_bases(tono, subtono)` | dos textos | `(lista_de_3_bases, aviso)` |
| `recomendador` | `recomendar_rubores(tono, subtono)` | tono y subtono | `(lista_de_3_rubores, aviso)` |
| `recomendador` | `recomendar_labiales(tono, subtono)` | tono y subtono | `(lista_de_3_labiales, aviso)` |
| `recomendador` | `recomendar_paleta_ropa(subtono)` | un texto | diccionario con `recomendados` y `evitar` |
| `recomendador` | `recomendar_rubor(subtono)` | un texto | 3 diccionarios con `nombre` y `color_muestra` |
| `recomendador` | `recomendar_labiales(subtono)` | un texto | 4-5 diccionarios con `nombre` y `color_muestra` |
| `detector_piel` | `aplicar_maquillaje_virtual(imagen, cara, color_base=None, color_rubor=None, color_labios=None)` | imagen BGR, rectángulo facial y colores opcionales | imagen BGR con maquillaje simulado |

Formatos:

- **tono:** `"claro"`, `"medio"` u `"oscuro"`. **subtono:** `"frío"`, `"neutro"` o `"cálido"`.
- **base:** diccionario `{"nombre": ..., "marca": ..., "color_muestra": "#RRGGBB"}`.
- **rubor y labial:** listas de diccionarios `{"nombre": ..., "color_muestra": "#RRGGBB"}`, filtradas por subtono.
- Los selectores de resultados activan/desactivan cada tono y actualizan la vista comparativa. Rubor y labial son una **previsualización visual aproximada**, no una aplicación cosmética real ni una evaluación clínica.
- **aviso:** texto (por ejemplo, cuando se completa con bases de otro subtono, regla RN-05) o `None`.
- **paleta:** `{"recomendados": [("Mostaza", "#D98E3F"), ...], "evitar": [("Azul hielo", "#B9C4E8"), ...]}`. La interfaz usa hasta 5 recomendados y hasta 3 a evitar.
- Para abrir fotos con tildes o eñes en la ruta (Windows), `validar_foto` debe leer con `cv2.imdecode(np.fromfile(ruta, dtype=np.uint8), cv2.IMREAD_COLOR)` en lugar de `cv2.imread`.

## Privacidad

- La foto del usuario solo existe en memoria. No se guarda en el disco ni se envía a internet.
- Al presionar "Nueva foto" o cerrar la aplicación se descarta.
- `pruebas/fotos_prueba/` está en `.gitignore`: no se suben fotos de personas al repositorio.

## Estructura

```
lumi/
├── CONSTITUTION.md  PROJECT_SPEC.md  PLAN.md  TASKS.md
├── requirements.txt  .gitignore
├── datos/        catalogo_bases.csv, LEEME_catalogo.txt, colores_referencia.csv, paletas_ropa.csv
├── modelos/      modelos entrenados (.pkl)
├── notebooks/    entrenamiento_modelo.ipynb
├── src/          interfaz.py, simulador_backend.py (temporal) y los módulos de Daniela
└── pruebas/      probar_entorno.py, capturas_interfaz/, fotos_prueba/ (no se sube)
```

## Estado actual

| Parte | Responsable | Estado |
|---|---|---|
| Interfaz (`interfaz.py`) | Juliana | Lista en modo demo; falta probarla con los módulos reales |
| `catalogo_bases.csv` (T04) | Juliana | Listo: 27 bases reales de L'Oréal True Match; falta verificar disponibilidad en Colombia |
| Entorno (T02) | Juliana | Listo; falta correr `probar_entorno.py` en cada computador |
| Módulos de procesamiento | Daniela | Pendiente |
| Integración, pruebas y documentación | Ambas | Pendiente |

## Limitaciones conocidas de la interfaz

- La ventana está pensada para 960 × 700 píxeles. En pantallas más pequeñas se reduce sola de forma proporcional.
- La fuente es Segoe UI (Windows). En otros sistemas Tkinter usa una parecida y el texto puede verse un poco distinto.
- Los degradados no existen en Tkinter; se simulan con círculos concéntricos y franjas de color.
