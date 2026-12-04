# Validación: piloto con datos públicos de demanda real

Validación de los dos agentes (Fase 6). El de inventarios se valida con un conjunto de datos público, porque no se contó con una empresa que facilitara su kardex en el tiempo del proyecto. Se presenta como **piloto con datos públicos de demanda real**, no como caso de una empresa.

## Datos

[Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) (UCI Machine Learning Repository, licencia CC BY 4.0): 1 067 371 líneas de factura de una tienda en línea de regalos del Reino Unido, del 1 de diciembre de 2009 al 9 de diciembre de 2011. Los datos no se suben al repositorio; `preparar_datos.py` los lee desde `datos/` después de descargarlos:

```
mkdir datos
curl -L -o datos/online_retail_ii.zip "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
python -c "import zipfile; zipfile.ZipFile('datos/online_retail_ii.zip').extractall('datos')"
python preparar_datos.py
```

Limpieza (`preparar_datos.py`, el detalle queda en `datos/limpieza.json`):

- Se excluyen los códigos que no son productos (portes, comisiones, ajustes, tarjetas de regalo), las líneas con precio nulo o negativo y diciembre de 2011, que está incompleto.
- Cada cancelación (factura que empieza con C) se empareja con la venta anterior más cercana del mismo cliente, producto y cantidad, y se anulan las dos. Las cancelaciones sin pareja se descartan, para no sumar al stock unidades que quizá nunca salieron.
- Los pedidos mayoristas extremos (más de 1000 unidades y más de 20 veces la mediana del producto) se marcan como atípicos. El simulador se corre con ellos y sin ellos.

## Método

`simulador.py` reproduce 12 meses de operación (diciembre de 2010 a noviembre de 2011) para los productos que vendieron en el año de entrenamiento. No reimplementa el agente: en cada revisión mensual llama al motor de `variante_python/agente_inventarios` con el kardex que vería la empresa simulada.

- Cada día la demanda observada se atiende con el stock simulado. Lo que no alcanza es venta perdida y no queda registrada como venta, así que el agente ve la demanda censurada como la vería en una empresa real.
- Plazo de entrega fijo para todos los productos: 30 días, con sensibilidad a 15 y 45. Sin pedido mínimo. Stock inicial igual para todas las políticas: un mes de demanda promedio del entrenamiento. Las métricas excluyen el arranque (los primeros L + R días).
- Políticas comparadas: el agente con tres multiplicadores de Z (0.5, 1 y 1.5); reponer lo vendido el mes anterior (×1 y ×1.5); y revisión periódica con pronóstico ingenuo y cobertura fija, sin stock de seguridad por clase (×1, ×1.5 y ×2). Así se compara servicio frente a capital y no solo servicio.
- Métricas: fill rate en unidades y en valor, servicio por ciclo por clase ABC (porcentaje de meses sin venta perdida, frente al objetivo de 98 %, 95 % y 90 %), tasa de quiebre, días de inventario, capital promedio y número de pedidos, más una serie mensual para ver el efecto de la estacionalidad.
- Backtest de origen móvil: en cada corte mensual, el pronóstico del agente, el ingenuo (últimos 30 días) y el ingenuo estacional (misma ventana del año anterior) se comparan con la demanda observada de los 30 días siguientes y del horizonte L + R, con la misma información para los tres. Se reportan WAPE y sesgo por clase.

El diseño fue revisado por el subagente `experto-inventarios` (aprobado con observaciones, todas incorporadas).

```
python simulador.py                 # todos los escenarios, con los pedidos atípicos
python simulador.py --sin-atipicas  # los mismos escenarios sin los pedidos atípicos
python simulador.py --rapido        # solo el escenario base, para probar
```

Los resultados quedan en `resultados/resultados.json` y `resultados/resultados_sin_atipicas.json`.

## Resultados del agente de inventarios

Detalle en `resultados/resumen.md` y figuras en `resultados/figuras/` (se regeneran con `python analizar.py`).

- **Defecto encontrado y corregido.** Croston con corrección SBA sobrestimaba los productos con una venta única muy grande seguida de meses sin ventas (en un corte, 94 536 unidades pronosticadas frente a 9 786 vendidas). Se reemplazó por TSB (Teunter, Syntetos y Babai, 2011), se acotan los meses atípicos y se agregó la decisión DEMANDA ESPORADICA (comprar contra pedido). Los resultados anteriores quedan en `resultados/v1_croston_*`.
- **Pronóstico** (WAPE, 12 cortes): agente 0.686 frente a 0.656 del ingenuo a un mes, y 0.653 frente a 0.669 al horizonte de compra (antes del cambio: 0.863 y 0.845). No supera al ingenuo a un mes en las clases A y B.
- **Política a igual capital** (L = 30, sin los productos esporádicos): entre 0.4 y 2.2 puntos más de fill rate que reponer lo vendido y entre 0.8 y 7.3 más que la revisión con pronóstico ingenuo, con la mitad de pedidos que reponer lo vendido. Con todos los productos, 0.6 puntos menos que reponer lo vendido con poco inventario y entre 0.5 y 5.0 más con más inventario.
- **No alcanza el servicio objetivo** por clase (A 94.1 % frente a 98 %, con Z × 1) y cae en el pico de octubre y noviembre (84 % y 83 %) porque no modela la estacionalidad.

## Validación del agente de proveedores

Dos productos que compraría una empresa en Bogotá: papel bond carta 75 g en resmas de 500 hojas (apalancable, muchos proveedores) y tinta original Videojet V467-D para una codificadora de inyección continua (cuello de botella, solo distribuidor autorizado). Tres corridas rápidas iguales y una profunda por producto, con el flujo real de n8n, SearXNG y Claude Haiku 4.5:

```
bash serie_proveedores.sh        # las 8 corridas, espaciadas 25 min; espera a que respondan al menos 2 buscadores
python auditar_proveedores.py    # vuelve a buscar cada precio en su página y calcula el Jaccard de finalistas
```

Los informes y la auditoría quedan en `proveedores/`, que no se sube al repositorio porque los informes traen correos y teléfonos de personas.

- **Defecto encontrado y corregido.** Las ofertas por resma, caja o rollo no se normalizaban (no había mediana de precios). Ahora la palabra de empaque es la unidad base (`n8n_agentes/busqueda_js/test_unidades.js`).
- **Entorno.** Los buscadores gratuitos suspenden la dirección del equipo tras una o dos corridas seguidas; con un solo buscador el agente propuso un diccionario y un blog como finalistas.
- **Corridas:** rápidas de 46 a 79 s y 0.02 a 0.06 USD; profundas de 114 y 174 s y 0.05 y 0.11 USD (costo estimado con tokens medidos).
- **Auditoría del papel** (31 ofertas únicas): ninguna fabricada; las 21 que se pudieron volver a revisar tienen el precio de la página. Solo 8 son del producto pedido y comparables: el agente no filtra la especificación (115 g, A4, tamaño oficio) y no convirtió una caja de 10 resmas. Precio típico al por mayor: 25.68 COP por hoja, pero de un solo proveedor.
- **Tinta:** ningún precio publicado en 4 corridas y no recomendó por precio, pero tampoco encontró un distribuidor autorizado en Colombia; tomó una página de la plataforma de videos Vidyard por un proveedor y, en la profunda, listas de expositores de ferias.
- **Repetibilidad** (Jaccard de finalistas entre corridas rápidas): 0.73 en promedio en el papel y 0.47 en la tinta.
- **Kraljic:** propuso "no crítico" para el papel y "estratégico" para la tinta; coincide con el perfil experto en el riesgo de suministro y difiere en el impacto (apalancable y cuello de botella).
- **No evaluado:** contraste con una cotización real (se pidió una, sin respuesta), búsqueda manual cronometrada, cobertura frente a una lista del sector y resistencia a páginas con instrucciones ocultas.

## Limitaciones

- La demanda es la **observada** por la empresa real, que pudo tener quiebres no registrados: es una cota inferior de la demanda verdadera y las ventas perdidas simuladas están subestimadas para todas las políticas por igual. La comparación entre políticas es válida; una tasa absoluta de quiebre no.
- No hay stock, plazos ni costos reales: el stock inicial y el plazo son supuestos, y los montos se valoran a precio de venta mediano, así que no son capital real.
- No hay responsable de compras que revise las recomendaciones, ni lo que hizo realmente la empresa: la línea base es una política típica de PYME, no la práctica de esta empresa.
- El agente no modela estacionalidad y los datos la tienen fuerte (picos de septiembre a noviembre). Se reporta por mes en lugar de ocultarlo.
- Los productos que aparecen por primera vez en 2011 quedan fuera del piloto.
