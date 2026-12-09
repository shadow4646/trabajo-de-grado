// Nodo "Armar informe": junta los calculos con el comentario de Claude (si hubo) y prepara los archivos.
const calc = $('Calcular inventario').first().json;
let textoIA = '';
let usoIA = null;
try {
  const r = $('Claude: comentario').first().json;
  textoIA = r && r.content && r.content[0] ? String(r.content[0].text || '') : '';
  usoIA = r && r.usage ? r.usage : null;
} catch (e) { /* no se uso IA en esta corrida */ }

const comentario = textoIA ? limpiarComentario(textoIA, calc.entrada_ia) : '';
const uso = usoIA ? { llamadas: 1, entrada: usoIA.input_tokens || 0, salida: usoIA.output_tokens || 0, costo: ((usoIA.input_tokens || 0) * PRECIO_MTOK.entrada + (usoIA.output_tokens || 0) * PRECIO_MTOK.salida) / 1e6 } : null;
const inf = armarInforme({ res: calc.res, ind: calc.ind, cfg: calc.cfg, comentario, uso, tiempos: calc.ms });

const base = `${CARPETA_INFORMES}\\inventario_${calc.res.ym}`;
const salidaChat = `${inf.chat}\n\nInforme completo (tablas, indicadores y supuestos): ${base}.html\nPedido sugerido para Excel: ${base}_pedido.csv`;
const bin = async (contenido, nombre, mime) => this.helpers.prepareBinaryData(Buffer.from(contenido, 'utf8'), nombre, mime);

// Datos ordenados para el panel web (la respuesta del chat sigue siendo solo el texto de "output")
const ind = calc.ind;
const fin = (x) => (typeof x === 'number' && Number.isFinite(x) ? x : null);
const panel = {
  tipo: 'inventario',
  mes: calc.res.ym,
  generado: new Date().toISOString(),
  fuente: calc.cfg.fuente,
  moneda: calc.cfg.moneda,
  indicadores: {
    productos: ind.productos, productos_con_ventas_12m: ind.productos_con_ventas_12m, valor_inventario: fin(ind.valor_inventario),
    rotacion_anual: fin(ind.rotacion_anual), dias_inventario: fin(ind.dias_inventario), tasa_quiebre: fin(ind.tasa_quiebre),
    productos_en_quiebre: ind.productos_en_quiebre, quiebre_clase_a: ind.quiebre_clase_a, productos_clase_a: ind.productos_clase_a,
    disponibilidad: fin(ind.disponibilidad_ponderada), valor_muerto: fin(ind.valor_muerto), pct_muerto: fin(ind.pct_muerto),
    capital_exceso: fin(ind.capital_exceso), compra_total: fin(ind.compra_total), ventas_perdidas_valor: fin(ind.ventas_perdidas_valor),
    wape: fin(ind.pronostico && ind.pronostico.wape), wape_ingenuo: fin(ind.pronostico && ind.pronostico.wape_ingenuo),
  },
  acciones: ind.cuenta_acciones,
  compra_por_proveedor: ind.compra_por_proveedor,
  compra_por_clase: ind.compra_por_clase,
  productos: calc.res.resultados.map((r) => ({
    sku: r.sku, nombre: r.nombre, unidad: r.unidad || '', clase: r.clase, xyz: r.xyz || '', accion: r.accion, motivo: r.motivo || '',
    stock: fin(r.stock), transito: fin(r.transito), cantidad: fin(r.cantidad), valor_compra: fin(r.valor_compra), proveedor: r.proveedor || '',
    salidas_mes: fin(r.salidas_mes), promedio_3m: fin(r.promedio_3m), dias_en_cero: fin(r.dias_en_cero), cobertura: fin(r.cobertura),
    dias_sin_salida: fin(r.dias_sin_salida), confianza: r.confianza || '', revisar_manual: r.revisar_manual || '',
  })),
  avisos: (calc.res.avisos || []).map(String),
  comentario,
  costo_ia_usd: uso ? Math.round(uso.costo * 10000) / 10000 : 0,
  archivos: { informe: `inventario_${calc.res.ym}.html`, pedido: `inventario_${calc.res.ym}_pedido.csv`, detalle: `inventario_${calc.res.ym}_detalle.csv` },
  ms: calc.ms,
};

return [
  { json: { ruta: `${base}.html`, output: salidaChat, panel }, binary: { data: await bin(inf.html, 'informe.html', 'text/html') } },
  { json: { ruta: `${base}.md`, output: salidaChat }, binary: { data: await bin(inf.md, 'informe.md', 'text/markdown') } },
  { json: { ruta: `${base}_pedido.csv`, output: salidaChat }, binary: { data: await bin(inf.csvPedido, 'pedido.csv', 'text/csv') } },
  { json: { ruta: `${base}_detalle.csv`, output: salidaChat }, binary: { data: await bin(inf.csvDetalle, 'detalle.csv', 'text/csv') } },
];
