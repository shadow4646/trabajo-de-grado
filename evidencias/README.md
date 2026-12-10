# Evidencias: informes generados por los agentes

Esta carpeta reúne los informes que produjeron los dos agentes en las corridas reales que se reportan en el trabajo de grado
(Resultados 5, 6 y 7), con las capturas del panel web y del editor de n8n. Cada informe está en tres formatos: `.pdf` (para leer o
imprimir; GitHub lo muestra directamente), `.html` (para abrir en el navegador) y `.md` (texto).

**Versión pública.** Los informes originales incluyen los datos de contacto que publican las páginas consultadas, y algunos son
correos y celulares de personas. Aquí se reemplazaron los correos, los teléfonos, los enlaces de WhatsApp y la columna
"Contacto" por `[omitido en la versión pública]`. Todo lo demás (precios, cantidades, citas textuales, enlaces a las páginas,
veredictos, riesgos y borradores de solicitud de cotización) está tal como lo generó el agente, incluidos sus errores, que el
documento analiza.

Los precios son los publicados en cada página el día de la consulta; pueden haber cambiado y no incluyen flete ni impuestos.

## 1. Validación del agente de proveedores (3 y 4 de diciembre de 2026)

Corresponde al Resultado 6. Dos productos reales comprados en Bogotá, cada uno con tres búsquedas rápidas iguales (para medir la
repetibilidad) y una profunda.

| Carpeta | Producto | Modo |
|---|---|---|
| `papel_rapida_1` a `papel_rapida_3` | Papel bond carta 75 g, resma de 500 hojas (artículo apalancable) | Rápida |
| `papel_profunda` | El mismo papel | Profunda |
| `tinta_rapida_1` a `tinta_rapida_3` | Tinta original Videojet V467-D, 750 ml (cuello de botella, canal autorizado) | Rápida |
| `tinta_profunda` | La misma tinta | Profunda |

`auditoria.md` y `auditoria.csv`: verificación de cada oferta de precio contra su página de origen. En el documento, la Tabla 21
resume el veredicto manual de las ofertas del papel.

## 2. Panel web (9 y 10 de diciembre de 2026)

Corresponde al Resultado 7.

- `inventario_septiembre_2026/`: análisis del agente de inventarios con los datos de ejemplo (inventados) del repositorio: informe,
  pedido sugerido y detalle por producto en CSV.
- `papel_9_dic/`: búsqueda rápida del papel lanzada desde el panel (Figura 11 del documento).
- `guantes_10_dic/`: búsqueda rápida de guantes de nitrilo lanzada con el botón "Cotizar" de la tabla de inventario (Figuras 15 a 17).
- `capturas/`: el recorrido completo del panel (Figuras 10 a 18): inicio, análisis de inventario en curso, tabla con el pedido
  aprobado, búsqueda en curso, resultados e historial.

## 3. Pruebas con productos de otros sectores (10 de diciembre de 2026)

Corresponde a la subsección "Pruebas con productos de otros sectores" del Resultado 7 (Tabla 23 y Figuras 19 a 23).

| Carpeta | Producto | Desde dónde | Resultado |
|---|---|---|---|
| `1_arroz_panel_web` | Arroz blanco, bulto de 50 kg | Panel web | 10 ofertas verificadas y comparables; más barato al por mayor 3 200 COP/kg |
| `2_ladrillo_panel_web` | Ladrillo común macizo de arcilla | Panel web | 5 ofertas con precio por unidad, ninguna comparable (la cantidad publicada son las medidas) |
| `3_moto_chat_n8n` | Moto doble propósito de 150 a 200 cc | Chat del editor de n8n | Solo respondió un buscador; sin ofertas, y el informe lo advierte |

Cada carpeta trae sus capturas del proceso (formulario, búsqueda en curso) y del resultado. Las búsquedas planeadas de tela drill,
resmas de papel y alimento concentrado para pollo de engorde no se hicieron porque los buscadores gratuitos bloquearon la
dirección del equipo durante la tarde.
