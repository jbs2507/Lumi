# Especificación de Lumi — alcance de maquillaje virtual

## Alcance del producto

Lumi analiza una fotografía en memoria para clasificar el tono y subtono de piel y ofrecer recomendaciones visuales de bases, rubor, labiales, ropa y estilos. Las sugerencias de maquillaje y su vista previa son orientativas; no representan una aplicación cosmética real ni una evaluación médica o dermatológica.

## Requisitos de maquillaje

- **RF-09 — Recomendación de rubor:** `recomendar_rubor(subtono)` recibe `cálido`, `frío` o `neutro` y devuelve tres opciones como lista de diccionarios `{"nombre": ..., "color_muestra": "#RRGGBB"}`. Los tonos deben armonizar con el subtono.
- **RF-10 — Recomendación de labiales:** `recomendar_labiales(subtono)` recibe los mismos valores permitidos y devuelve entre cuatro y cinco opciones con el mismo formato de datos.
- **RF-11 — Previsualización facial:** `aplicar_maquillaje_virtual(imagen, cara, color_base=None, color_rubor=None, color_labios=None)` recibe una imagen BGR, un rectángulo facial `(x, y, ancho, alto)` y colores HEX opcionales. Devuelve una imagen BGR nueva, sin modificar la imagen recibida. El rubor se centra aproximadamente en ambos pómulos; los tintes deben tener bordes difuminados y opacidad moderada para conservar la textura.
- **RF-12 — Controles interactivos:** en Resultados, la persona puede activar un tono recomendado o desactivarlo volviendo a pulsar la muestra. Cada cambio actualiza la mitad de previsualización maquillada; la mitad “Antes” permanece original.

## Restricciones y validación

- La implementación de visión utiliza únicamente OpenCV (`cv2`) y NumPy (`numpy`), ya presentes en el proyecto; no se agregan dependencias.
- Se conservan las firmas de `calcular_color_principal(pixeles)` y `recortar_zonas_piel(imagen, cara)`.
- Las fotos y las imágenes de previsualización permanecen en memoria; no se guardan ni se transmiten.
- Los selectores deben ofrecer una opción para quitar rubor o labial y mantener la selección de base independiente.
- Ejecutar las pruebas unitarias de `pruebas/test_*.py` para validar que el flujo previo siga funcionando.
