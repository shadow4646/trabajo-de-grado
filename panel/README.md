# Panel web de compras e inventario

Pantalla para que un comprador use los dos agentes sin abrir n8n. Cada botón le envía la orden a una entrada web de los flujos de n8n, que ejecutan el agente y devuelven los resultados ordenados (indicadores, tablas y cuadro de precios); el panel los muestra en tarjetas, tablas y gráficos.

| Vista | Qué permite |
|---|---|
| Inicio | Ver si n8n, el buscador local y la conexión segura están funcionando, y el último análisis de inventario. |
| Inventario | Analizar un mes; ver indicadores, comentario del analista, compra por proveedor y la tabla de productos filtrable por acción; revisar por qué se recomienda cada compra; ajustar cantidades y aprobar líneas; descargar el pedido aprobado para Excel; pasar un producto al agente de proveedores con el botón "Cotizar". |
| Proveedores | Buscar precios de un producto (rápida o profunda); ver lo más barato al por mayor y al detal, el cuadro de precios, los proveedores con su veredicto, Kraljic, la recomendación, los riesgos y el borrador de la solicitud de cotización para copiar. Los contactos se ocultan por defecto. |
| Historial | Volver a abrir análisis anteriores sin repetir la consulta y abrir o descargar los informes que guardaron los agentes. |

No necesita instalar nada: el servidor usa solo la biblioteca estándar de Python y la página es HTML, CSS y JavaScript sin dependencias.

Diseño: tema claro de alto contraste pensado para proyector, color de marca índigo separado de los colores de estado (rojo urgente,
ámbar comprar, verde sano, fucsia revisar, azul en camino) e íconos propios en SVG. La tipografía es Figtree, incluida en
`web/figtree.woff2` bajo la licencia SIL Open Font License (`web/OFL-figtree.txt`), así que la página no descarga nada de
internet. La dirección de diseño está en `PRODUCT.md`.

## Cómo ponerlo en marcha

Requisitos: n8n con los dos flujos de `n8n_agentes/`, Docker Desktop con SearXNG para la búsqueda de proveedores y Python 3.

```
python panel/configurar_n8n.py --flujos   # una sola vez: crea la clave del panel e importa y publica los flujos
# reiniciar n8n para que se activen las entradas web
python panel/servidor.py                  # abre http://127.0.0.1:8090
```

`configurar_n8n.py` crea una clave aleatoria en `panel/.token` (no se sube al repositorio) y la registra en n8n como la credencial "Token del panel web" (Header Auth, encabezado `X-Panel-Token`). Los flujos reciben las órdenes del panel en `POST /webhook/panel-inventarios` y `POST /webhook/panel-proveedores` y rechazan cualquier petición sin esa clave.

Variables opcionales: `PANEL_PUERTO` (8090), `PANEL_N8N_URL` (`http://127.0.0.1:5678`), `PANEL_SEARXNG_URL` (`http://127.0.0.1:8888`) y `PANEL_INFORMES` (carpeta de informes de n8n, por defecto `~/.n8n-files/informes`).

## Seguridad

- El servidor escucha solo en `127.0.0.1` y rechaza peticiones con otro nombre de host (rebinding de DNS), de otro origen o que no sean JSON, así que una página externa abierta en el mismo navegador no puede ejecutar los agentes.
- La clave nunca viaja a otro destino: el servidor no sigue redirecciones.
- Solo entrega archivos de la carpeta de informes con nombres simples (sin rutas), y la página usa una política de seguridad de contenido estricta. Los informes HTML de los agentes se abren aislados (sandbox) y sin permiso para ejecutar scripts.
- Todo lo que devuelven los agentes se inserta como texto, nunca como HTML, y solo se aceptan enlaces http o https.
- El pedido aprobado se descarga con los textos neutralizados para que Excel no los ejecute como fórmula (mismo criterio que el agente).
- Los resultados que guarda en `panel/resultados/` pueden traer contactos de personas: esa carpeta no se sube al repositorio.

Pruebas (sin n8n): `python panel/test_servidor.py` (16 pruebas: armado de la solicitud, validaciones, rutas fuera de la carpeta, host y origen ajenos, clave y paso por n8n con un n8n simulado).

## Límites

Es un prototipo para un solo usuario en el mismo equipo: no tiene cuentas ni permisos por rol, no registra quién aprobó cada pedido ni se integra con el sistema de compras (el pedido aprobado sale como archivo). El avance que muestra mientras el agente trabaja es aproximado, porque n8n solo responde al terminar. Para varias áreas de una empresa harían falta autenticación de usuarios, publicación con HTTPS detrás de un servidor y un registro de auditoría.
