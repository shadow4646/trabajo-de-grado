# Validación: piloto con datos públicos de demanda real

Validación del Agente Gestor de Inventarios (Fase 6) con un conjunto de datos público, porque no se contó con una empresa que facilitara su kardex en el tiempo del proyecto. Se presenta como **piloto con datos públicos de demanda real**, no como caso de una empresa.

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

## Limitaciones

- La demanda es la **observada** por la empresa real, que también tuvo quiebres: es una cota inferior de la demanda verdadera y las ventas perdidas simuladas están subestimadas para todas las políticas por igual. La comparación entre políticas es válida; una tasa absoluta de quiebre no.
- No hay stock, plazos ni costos reales: el stock inicial y el plazo son supuestos, y los montos se valoran a precio de venta mediano, así que no son capital real.
- No hay responsable de compras que revise las recomendaciones, ni lo que hizo realmente la empresa: la línea base es una política típica de PYME, no la práctica de esta empresa.
- El agente no modela estacionalidad y los datos la tienen fuerte (picos de septiembre a noviembre). Se reporta por mes en lugar de ocultarlo.
- Los productos que aparecen por primera vez en 2011 quedan fuera del piloto.
