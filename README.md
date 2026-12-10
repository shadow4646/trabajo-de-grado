# Agentes de IA para decisiones de compra e inventario

Proyecto de grado de Ingeniería Industrial. Este repositorio contiene solo el código y los agentes: workflows de n8n, los scripts que los generan, los subagentes de Claude Code y la investigación que los sustenta.

## Estado del proyecto (diciembre de 2026)

| Fase | Estado |
|---|---|
| 1 a 3. Diagnóstico, planteamiento del problema y diseño de la arquitectura | Completadas |
| 4. Desarrollo del prototipo | Completada: los dos agentes funcionan en n8n (Variante B) y el agente de inventarios también en Python (Variante A) |
| 5. Integración y pruebas internas | Completada. Portar el agente de proveedores a Python y probar un modelo local con Ollama quedan como trabajo futuro |
| 6. Validación | Completada con un piloto: el agente de inventarios con 24 meses de ventas reales de un conjunto de datos público y el de proveedores con dos productos reales y auditoría de cada precio. Ver `validacion/README.md` |
| 7 y 8. Análisis e informe final | Completadas; entrega final del 6 al 13 de diciembre de 2026 |

La validación es un piloto con datos públicos, no un caso de una empresa: no hubo una organización que facilitara su kardex ni un responsable de compras que revisara las recomendaciones. Los resultados, incluidos los criterios que no se cumplieron, están en `validacion/README.md`.

## Panel web

Interfaz para que un comprador use los dos agentes sin abrir n8n: analiza el inventario del mes, permite aprobar y descargar el pedido, pasa un producto al agente de proveedores con un clic y muestra el cuadro de precios, los proveedores y el borrador de cotización. Se conecta con n8n por dos entradas web protegidas con clave.

```
python panel/configurar_n8n.py --flujos   # una vez; luego reiniciar n8n
python panel/servidor.py                  # http://127.0.0.1:8090
```

Detalle, seguridad y límites en `panel/README.md`.

## Informes generados por los agentes

La carpeta `evidencias/` reúne los informes reales que produjeron los agentes en la validación (3 y 4 de diciembre), en el panel web (9 y 10 de diciembre) y en las pruebas con productos de otros sectores (arroz, ladrillo y una moto, 10 de diciembre), con capturas del proceso y del resultado. Es una versión pública: se omitieron los correos, teléfonos y enlaces de WhatsApp que traen las páginas consultadas. Índice en `evidencias/README.md`.

## Cómo correr las pruebas

No necesitan claves de API ni n8n. Con Node.js y Python 3 instalados:

```
node n8n_agentes/inventarios_js/test_motor.js     # fórmulas del motor de inventarios y 200 000 movimientos
node n8n_agentes/inventarios_js/test_local.js     # agente de inventarios de punta a punta con los datos de ejemplo
node n8n_agentes/busqueda_js/test_logica.js       # relevancia del producto y detección de moneda
node n8n_agentes/busqueda_js/test_seguridad.js    # filtro SSRF (casos fijos y 207 360 variantes) y HTML hostil
node n8n_agentes/busqueda_js/test_unidades.js     # conversión de precios por resma, caja o rollo
python panel/test_servidor.py                      # 16 pruebas del servidor del panel
cd variante_python && python -m unittest discover -s pruebas -p "test_*.py" -t .   # 59 pruebas de la Variante A
```

Resultado de la última corrida (9 de diciembre de 2026): 0 fallos en las cinco pruebas de JavaScript, ninguna variante peligrosa aceptada por el filtro SSRF y 59 de 59 pruebas de Python correctas, incluida la equivalencia exacta con el motor de JavaScript en 7 casos.

## Estructura

| Ruta | Contenido |
|---|---|
| `evidencias/` | Informes reales de los agentes (versión pública, sin datos de contacto) y capturas del panel web y de n8n. Ver `evidencias/README.md`. |
| `panel/` | Panel web para la empresa: interfaz que ejecuta los dos agentes de n8n y muestra los resultados en tarjetas, tablas y gráficos. Ver `panel/README.md`. |
| `validacion/` | Piloto de validación: preparación del conjunto de datos público, simulador de la política de inventario, análisis y auditoría del agente de proveedores. Ver `validacion/README.md`. |
| `variante_python/` | Variante A: el agente de inventarios portado a Python, sin n8n, con pruebas de equivalencia contra el prototipo. Ver `variante_python/README.md`. |
| `n8n_agentes/build_agente_inventarios.py` | Genera el workflow "Agente Gestor de Inventarios". |
| `n8n_agentes/inventarios_js/` | Código del agente de inventarios: lectura de datos de CSV, Excel, SQL o API, motor de cálculo, generador del informe y pruebas. Ver `GUIA_CONEXION.md`. |
| `n8n_agentes/build_agente_proveedores.py` | Genera el workflow "Agente Cotizador de Proveedores" (búsqueda y comparación de proveedores). |
| `n8n_agentes/busqueda_js/` | Código de los nodos del agente de proveedores (búsqueda rápida y profunda). `00_lib.js` es la biblioteca común, `01` a `09` son los nodos, `test_local.js` los prueba sin n8n, `test_logica.js` y `test_seguridad.js` son pruebas automáticas y `mock_claude.js` simula la API de Claude para probar sin gastar. |
| `n8n_agentes/*.json` | Workflows ya generados, listos para importar en n8n. |
| `n8n_agentes/inventario_historico.csv` | CSV de ejemplo para probar el agente de inventarios. |
| `n8n_agentes/searxng/` | Plantilla de configuración del buscador local SearXNG. |
| `n8n_agentes/conocimiento_experto/` | Investigación citada de gestión de inventarios y de compras que sustenta a los agentes. |
| `.claude/agents/` | Subagentes de Claude Code: `experto-inventarios`, `experto-compras`, `experto-n8n`. |
| `.claude/skills/revision-experta-proyecto/` | Skill que convoca a los tres expertos como una junta de revisión. |

## Variantes de despliegue y estado

El motor de cálculo y verificación de los dos agentes es independiente de la plataforma. El diseño contempla dos variantes de ejecución y un proveedor de lenguaje intercambiable:

| Capa | Opción | Estado |
|---|---|---|
| Orquestación | Variante B: n8n (lo que contiene este repositorio) | Construida y probada |
| Orquestación | Variante A: paquete de Python autónomo, sin n8n (carpeta `variante_python/`) | Agente de inventarios portado y verificado contra el prototipo; agente de proveedores por portar |
| Proveedor de lenguaje | Claude Haiku 4.5 por API | Probado en corridas reales |
| Proveedor de lenguaje | Modelo local con Ollama | Implementado en la variante de Python y probado solo con un servidor simulado, no con un Ollama real |
| Proveedor de lenguaje | Ninguno (agente de inventarios con `usar_ia: false`) | El motor se prueba sin IA |

En el prototipo con n8n el nombre del modelo y la dirección del servicio son constantes en `00_lib.js` de cada agente; en la variante de Python son configurables.

## Cómo usar los workflows de n8n

1. Genera los JSON: `python n8n_agentes/build_agente_inventarios.py` y `python n8n_agentes/build_agente_proveedores.py`.
2. Impórtalos: `n8n import:workflow --input=<archivo>.json`, o desde la interfaz de n8n.
3. Crea en n8n las credenciales (Anthropic, y las que necesite cada nodo) y selecciónalas en los nodos. Las claves nunca se guardan en este repositorio.

## Búsqueda local con SearXNG

1. Copia `n8n_agentes/searxng/settings.example.yml` como `settings.yml` y cambia `secret_key`.
2. Levanta el contenedor, publicado solo en tu equipo:

```
docker run -d --name searxng --restart unless-stopped -p 127.0.0.1:8888:8080 -v "<ruta>/n8n_agentes/searxng:/etc/searxng" searxng/searxng
```

Consulta de prueba: `http://127.0.0.1:8888/search?q=harina+de+trigo&format=json`

## Qué devuelve el agente de inventarios

Se conecta a un sistema de inventario por CSV, Excel, SQL (PostgreSQL, MySQL o SQL Server) o API, analiza los movimientos del mes y entrega un informe con: qué surtir y cuánta cantidad (urgente o para el próximo ciclo), qué productos se quedaron en cero (desde cuándo y por cuánto tiempo), qué tanto se movió cada uno frente a los tres meses anteriores, qué no se ha movido o nunca se movió, qué está en sobrestock y los indicadores del mes (rotación, quiebre, capital inmovilizado, exactitud del pronóstico). Todo el cálculo es código determinista; Claude solo redacta un comentario corto y es opcional. También genera un CSV de pedido sugerido listo para Excel. Las cuatro fuentes se probaron con los mismos datos de ejemplo y dan el mismo resultado. Guía de conexión en `n8n_agentes/inventarios_js/GUIA_CONEXION.md`; se validó con un piloto de datos públicos de ventas reales (`validacion/`), no con datos de una empresa.

## Qué devuelve el agente de proveedores

Un informe centrado en precios: cuánto cuesta (rango y valor típico por kilo, al detal y al por mayor), un cuadro con proveedor, cantidad, precio publicado y precio comparable por kilo en la moneda del destino, y dónde conseguirlo con contacto. Si no se indica destino se asume Colombia (Bogotá). El chat recibe un resumen corto y el informe completo (fichas, borrador de cotización, cobertura y fuentes) se guarda en HTML y Markdown. Cada precio se verifica por código contra el texto de la página; los precios al por mayor casi nunca son públicos y se piden por cotización.

Los tipos de cambio salen de [ExchangeRate-API](https://www.exchangerate-api.com) (`open.er-api.com`, gratuita y sin clave, solo como referencia). Es la única llamada a un servicio externo, además de Claude y de los buscadores que consulta SearXNG.

## Probar la búsqueda de proveedores sin gastar

```
cd n8n_agentes/busqueda_js
node test_local.js "rapida: harina de trigo panadera, 5 toneladas por pedido, destino Bogota"
```

Usa SearXNG y páginas reales, pero respuestas de Claude simuladas. La prueba real con Claude gasta unos centavos de dólar por informe (modelo Haiku 4.5, estimación propia sin verificar).

## Seguridad

No subir claves de API, archivos `.env` ni `settings.yml`. El `.gitignore` ya los excluye, junto con los documentos de las entregas. Si una clave llega a publicarse por error, hay que rotarla.

### Protección contra SSRF en la lectura de páginas

El agente de proveedores descarga páginas cuyas URLs salen de buscadores y de otras páginas, es decir, de contenido ajeno. `busqueda_js/05_leer.js` aplica `urlInsegura()` (en `00_lib.js`) a cada descarga y a cada redirección, que se sigue a mano con un máximo de 4 saltos. Funciona como lista blanca estricta, sin intentar interpretar formas ambiguas: rechaza barras invertidas, espacios y caracteres de control, `usuario@` en la URL, cualquier host que no sea ASCII alfanumérico con puntos (así cae el IPv6 literal, el `%` y el unicode), puertos fuera de 80, 443, 8080 y 8443, `localhost`, nombres internos (`.local`, `.internal`, `.lan` y similares) y nombres sin dominio. Si la última etiqueta del host es numérica o hexadecimal, solo acepta IPv4 decimal estricta, sin ceros a la izquierda, y rechaza las privadas o reservadas (127/8, 10/8, 172.16/12, 192.168/16, 169.254/16, 100.64/10, 0/8, 224+).

Se prueba con `node busqueda_js/test_seguridad.js`: casos fijos y una prueba diferencial que genera 207.360 variantes hostiles y verifica, con el parser WHATWG real de Node, que ninguna de las que el filtro deja pasar se interprete como dirección interna.

Limitación conocida: el entorno de los nodos Code de n8n no permite resolver DNS, así que un nombre público que apunte a una IP privada (rebinding) no se detecta. En un servidor de empresa, complementarlo con reglas de salida del firewall o de Docker que impidan que el contenedor de n8n llegue a la red interna.
