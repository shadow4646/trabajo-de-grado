'use strict';
// Panel de compras e inventario. Todo el contenido que llega de los agentes se inserta como texto (nunca como HTML)
// y los enlaces solo se aceptan si son http o https.

// ---------- utilidades ----------
const $ = (s, r = document) => r.querySelector(s);
function h(tag, props, ...hijos) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === 'class') el.className = v;
    else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? '' : v);
  }
  for (const c of hijos.flat(Infinity)) {
    if (c === null || c === undefined || c === false) continue;
    el.append(c instanceof Node ? c : String(c));
  }
  return el;
}
const vaciar = (el, ...hijos) => { el.replaceChildren(...hijos.flat(Infinity).filter((x) => x !== null && x !== undefined && x !== false)); };
const nf = (dec) => new Intl.NumberFormat('es-CO', { minimumFractionDigits: dec, maximumFractionDigits: dec });
const num = (x, dec = 0) => (typeof x === 'number' && Number.isFinite(x) ? nf(dec).format(x) : '-');
const dinero = (x, m = '$') => (typeof x === 'number' && Number.isFinite(x) ? `${m} ${nf(0).format(x)}` : '-');
const pct = (x, dec = 1) => (typeof x === 'number' && Number.isFinite(x) ? `${nf(dec).format(x * 100)} %` : '-');
const urlSegura = (u) => (typeof u === 'string' && /^https?:\/\/[^\s"<>]+$/i.test(u) ? u : null);
const enlace = (u, texto) => { const s = urlSegura(u); return s ? h('a', { href: s, target: '_blank', rel: 'noopener noreferrer' }, texto || s) : (texto || ''); };
const MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
const nombreMes = (ym) => { const [a, m] = String(ym).split('-'); return `${MESES[Number(m) - 1] || ''} de ${a}`; };
const quitarTitulo = (t) => String(t || '').replace(/^\s*#+[^\n]*\n+/, '').replace(/\*\*/g, '').trim();

// Iconos de trazo (24 x 24) dibujados para el panel; se insertan como SVG por DOM (sin HTML)
const ICONOS = {
  inicio: 'M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z',
  inventario: 'M21 8 12 3 3 8v8l9 5 9-5zM3 8l9 5 9-5M12 13v8',
  caja: 'M21 8 12 3 3 8v8l9 5 9-5zM3 8l9 5 9-5M12 13v8M7.5 5.5l9 5',
  proveedores: 'M4 10v10h16V10M3 4h18l1 4a3 3 0 0 1-5.5 1.5 3 3 0 0 1-4.5 0 3 3 0 0 1-4.5 0A3 3 0 0 1 2 8zM10 20v-5h4v5',
  historial: 'M3 12a9 9 0 1 0 2.6-6.4L3 8M3 3v5h5M12 7v5l3 2',
  carrito: 'M3 4h2l2.4 11.2a1 1 0 0 0 1 .8h9.2a1 1 0 0 0 1-.8L21 8H6M9 20h.01M18 20h.01',
  alerta: 'M10.3 4.2 2.6 18a2 2 0 0 0 1.7 3h15.4a2 2 0 0 0 1.7-3L13.7 4.2a2 2 0 0 0-3.4 0zM12 9v4M12 17h.01',
  escudo: 'M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6zM8.5 12l2.5 2.5 4.5-5',
  archivo: 'M3 4h18v4H3zM5 8v11a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V8M10 12h4',
  rotacion: 'M21 12a9 9 0 0 1-15.4 6.4L3 16M3 12a9 9 0 0 1 15.4-6.4L21 8M21 3v5h-5M3 21v-5h5',
  objetivo: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM12 12h.01',
  etiqueta: 'M3 3h8l10 10-8 8L3 11zM7.5 7.5h.01',
  verificado: 'M20 6 9 17l-5-5',
  matriz: 'M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z',
  globo: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM3 12h18M12 3c2.4 2.5 3.6 5.5 3.6 9s-1.2 6.5-3.6 9c-2.4-2.5-3.6-5.5-3.6-9S9.6 5.5 12 3z',
  reloj: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 7v5l3 2',
  buscar: 'M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14zM20 20l-4-4',
  llave: 'M15.5 3a5.5 5.5 0 1 0 0 11 5.5 5.5 0 0 0 0-11zM11.5 12.5 3 21M6 18l2.5 2.5M8.5 15.5 11 18',
  documento: 'M14 3H6a1 1 0 0 0-1 1v16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V8zM14 3v5h5M9 13h6M9 17h6',
  descargar: 'M12 4v11M7 10l5 5 5-5M5 20h14',
  chispa: 'M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8zM19 15l.7 1.8 1.8.7-1.8.7L19 20l-.7-1.8-1.8-.7 1.8-.7z',
  rayo: 'M13 2 4 14h7l-1 8 9-12h-7z',
  dinero: 'M3 6h18v12H3zM12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM6.5 9.5h.01M17.5 14.5h.01',
  datos: 'M12 3c4.4 0 8 1.3 8 3s-3.6 3-8 3-8-1.3-8-3 3.6-3 8-3zM4 6v6c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6',
  engranaje: 'M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z',
  camion: 'M3 6h11v10H3zM14 10h4l3 3v3h-7M7.5 19a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3zM17.5 19a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3z',
  copiar: 'M9 9h11v11H9zM5 15H4V4h11v1',
  externo: 'M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5',
  ojo: 'M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12zM12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z',
};
function ico(nombre) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('class', 'svg');
  svg.setAttribute('aria-hidden', 'true');
  const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  path.setAttribute('d', ICONOS[nombre] || ICONOS.documento);
  svg.append(path);
  return svg;
}
const titulo = (icono, texto, ...extra) => h('div', { class: 'titulo-caja' }, h('h2', null, ico(icono), texto), ...extra);
function ponerIconos(raiz = document) {
  raiz.querySelectorAll('[data-ico]').forEach((el) => { if (!el.querySelector('svg')) el.prepend(ico(el.dataset.ico)); });
}

function aviso(texto, error = false) {
  const el = $('#aviso');
  el.textContent = texto;
  el.className = 'aviso' + (error ? ' error' : '');
  el.hidden = false;
  clearTimeout(aviso.t);
  aviso.t = setTimeout(() => { el.hidden = true; }, error ? 9000 : 4000);
}

async function api(ruta, cuerpo) {
  const op = cuerpo ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(cuerpo) } : {};
  const r = await fetch(ruta, op);
  let d;
  try { d = await r.json(); } catch (e) { throw new Error('El servidor del panel no respondió con datos válidos.'); }
  if (!r.ok || d.ok === false) throw new Error(d.error || `Error ${r.status}`);
  return d;
}

function tarjeta(etq, valor, nota, color, icono, destacada = false) {
  return h('div', { class: 'tarjeta' + (color ? ' ' + color : '') + (destacada ? ' destacada' : '') },
    h('div', { class: 'cabeza' }, h('span', { class: 'chip' }, ico(icono || 'objetivo')), h('div', { class: 'etq' }, etq)),
    h('div', { class: 'valor' }, conUnidad(valor)), nota ? h('div', { class: 'nota' }, nota) : null);
}
// "798 COP/unidad" -> la cifra grande y la unidad mas pequena, para que la unidad no se parta a mitad de palabra en tarjetas angostas
function conUnidad(valor) {
  const m = typeof valor === 'string' ? valor.match(/^([0-9][0-9.,]*)\s+(\S.*)$/) : null;
  return m ? [m[1], ' ', h('span', { class: 'unidad' }, m[2])] : valor;
}
const vacio = (texto, icono = 'documento') => h('div', { class: 'vacio' }, ico(icono), texto);
const notaIa = (texto) => h('div', { class: 'nota-ia' }, ico('chispa'), h('span', null, texto));

// Progreso: los agentes no informan su avance, asi que las etapas se muestran por tiempo y se marcan como aproximadas
function progreso(cont, titulo, pasos, tiempos) {
  const inicio = Date.now();
  const lista = h('ul', { class: 'pasos' });
  const reloj = h('span', { class: 'reloj' });
  vaciar(cont, h('div', { class: 'caja progreso-caja', role: 'status' }, h('div', { class: 'barra-indet', 'aria-hidden': 'true' }),
    h('div', { class: 'progreso' }, h('div', { class: 'giro', 'aria-hidden': 'true' }),
      h('div', null, h('strong', null, titulo), reloj, lista, h('div', { class: 'nota-ia' }, h('span', null, 'Etapas aproximadas: el agente corre en n8n y entrega el resultado al terminar.'))))));
  const pintar = () => {
    const s = (Date.now() - inicio) / 1000;
    reloj.textContent = `${Math.floor(s)} s`;
    let actual = 0;
    tiempos.forEach((t, i) => { if (s >= t) actual = i; });
    vaciar(lista, pasos.map((p, i) => h('li', { class: i < actual ? 'hecho' : i === actual ? 'actual' : '' }, p)));
  };
  pintar();
  const id = setInterval(pintar, 500);
  return () => { clearInterval(id); vaciar(cont); };
}

// CSV para Excel: separador ';' y textos neutralizados para que Excel no los ejecute como formula (mismo criterio que el agente)
const esFormula = (f) => { const t = f.replace(/^\s+/, ''); if (!t) return false; if ('=@＝＠'.includes(t[0])) return true; return '+-＋－'.includes(t[0]) && t.slice(1).trim() !== ''; };
const neutralizar = (s) => s.split(/([,;\t\r\n])/).map((f, i) => (i % 2 === 0 && esFormula(f) ? `'${f}` : f)).join('');
const campoCsv = (v) => {
  const esNum = typeof v === 'number';
  let s = esNum ? String(Math.round(v * 100) / 100).replace('.', ',') : neutralizar(String(v ?? ''));
  return /[;,"\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
};
function descargarCsv(nombre, enc, filas) {
  const texto = '﻿' + [enc, ...filas].map((f) => f.map(campoCsv).join(';')).join('\r\n') + '\r\n';
  const url = URL.createObjectURL(new Blob([texto], { type: 'text/csv;charset=utf-8' }));
  const a = h('a', { href: url, download: nombre });
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}

// ---------- navegacion ----------
const TITULOS = { inicio: 'Inicio', inventario: 'Inventario: qué surtir este mes', proveedores: 'Proveedores: precios y dónde comprar', historial: 'Historial' };
function mostrarVista(nombre) {
  if (!TITULOS[nombre]) nombre = 'inicio';
  document.querySelectorAll('.vista').forEach((v) => { v.hidden = v.id !== `vista-${nombre}`; });
  document.querySelectorAll('.lateral nav a').forEach((a) => a.classList.toggle('activo', a.dataset.vista === nombre));
  $('#titulo-vista').textContent = TITULOS[nombre];
  vaciar($('#barra-der'));
  if (nombre === 'proveedores' && prov.datos) ponerBotonContactos();
  if (nombre === 'historial') cargarHistorial();
  if (nombre === 'inicio') cargarInicio();
  if (nombre === 'inventario' && !inv.datos) cargarUltimo('inventario_');
  if (nombre === 'proveedores' && !prov.datos) cargarUltimo('proveedores_');
}
window.addEventListener('hashchange', () => mostrarVista(location.hash.slice(1)));
document.addEventListener('click', (e) => {
  const b = e.target.closest('[data-ir]');
  if (b) location.hash = b.dataset.ir;
});

// ---------- estado de los servicios ----------
let estado = null;
async function actualizarEstado() {
  try { estado = await api('/api/estado'); } catch (e) { estado = { n8n: false, buscador: false, clave: false, sinPanel: true }; }
  const fila = (ok, texto) => h('div', null, h('span', { class: 'punto ' + (ok ? 'ok' : 'mal') }), texto);
  vaciar($('#estado-lateral'), h('div', { class: 'titulo' }, 'Estado del sistema'), fila(estado.n8n, 'n8n (orquestador)'), fila(estado.buscador, 'Buscador local'), fila(estado.clave, 'Clave del panel'));
  if (!$('#vista-inicio').hidden) pintarServicios();
}
function pintarServicios() {
  if (!estado) return;
  const s = (ok, icono, nombre, bien, mal, si = 'Encendido', no = 'Apagado') => h('div', { class: 'tarjeta servicio ' + (ok ? 'verde' : 'rojo') },
    h('div', { class: 'cabeza' }, h('span', { class: 'chip' }, ico(icono)), h('div', { class: 'etq' }, nombre)),
    h('div', null, h('span', { class: 'etiqueta ' + (ok ? 'verde' : 'rojo') }, ok ? si : no)), h('div', { class: 'nota' }, ok ? bien : mal));
  vaciar($('#estado-servicios'),
    s(estado.n8n, 'engranaje', 'n8n (orquestador)', 'Los agentes pueden ejecutarse.', 'Inicia n8n para ejecutar los agentes.'),
    s(estado.buscador, 'buscar', 'Buscador local (SearXNG)', 'La búsqueda de proveedores está disponible.', 'Inicia Docker Desktop.', 'Responde', 'No responde'),
    s(estado.clave, 'llave', 'Conexión segura con n8n', 'Clave del panel configurada.', 'Corre panel/configurar_n8n.py.', 'Configurada', 'Falta la clave'),
    s(true, 'documento', 'Informes guardados', 'En la carpeta de informes de n8n.', '', `${estado.informes || 0} archivos`));
}

// ---------- inicio ----------
async function cargarInicio() {
  pintarServicios();
  try {
    const d = await api('/api/historial');
    const ult = d.resultados.find((r) => r.nombre.startsWith('inventario_'));
    if (ult) {
      const r = await api('/api/resultado/' + encodeURIComponent(ult.nombre));
      const p = r.panel; const i = p.indicadores; const a = p.acciones || {};
      vaciar($('#inicio-ultimo'), h('div', { class: 'resumen-ultimo' },
        h('div', null, h('strong', null, `Inventario de ${nombreMes(p.mes)}`), h('span', { class: 'sub tenue' }, ` · calculado el ${ult.fecha.replace('T', ' ')}`)),
        h('div', { class: 'tarjetas' }, tarjeta('Compra sugerida', dinero(i.compra_total, p.moneda), `${(a['COMPRAR URGENTE'] || 0) + (a.COMPRAR || 0)} productos`, '', 'carrito', true),
          tarjeta('Urgentes', String(a['COMPRAR URGENTE'] || 0), 'comprar ya', 'rojo', 'alerta')),
        h('div', null, h('button', { class: 'btn secundario', 'data-ir': 'inventario' }, 'Ver el detalle', ico('externo')))));
    }
    const ultP = d.resultados.find((r) => r.nombre.startsWith('proveedores_'));
    if (ultP) {
      const r = await api('/api/resultado/' + encodeURIComponent(ultP.nombre));
      const p = r.panel; const mayor = p.mas_barato && p.mas_barato.mayor; const detal = p.mas_barato && p.mas_barato.detal;
      vaciar($('#inicio-prov'), h('div', { class: 'resumen-ultimo' },
        h('div', null, h('strong', null, p.producto), h('span', { class: 'sub tenue' }, ` · consulta del ${p.fecha}, búsqueda ${p.modo === 'profunda' ? 'profunda' : 'rápida'}`)),
        h('div', { class: 'tarjetas' }, tarjeta('Más barato al por mayor', mayor ? mayor.comparable_txt : 'Por cotización', mayor ? mayor.proveedor : 'sin precio público', '', 'etiqueta', true),
          tarjeta('Ofertas verificadas', String(p.ofertas.length), detal ? `al detal desde ${detal.comparable_txt}` : 'con su página citada', 'verde', 'verificado')),
        h('div', null, h('button', { class: 'btn secundario', 'data-ir': 'proveedores' }, 'Ver el detalle', ico('externo')))));
    }
  } catch (e) { /* sin historial */ }
}

// ---------- inventario ----------
const ACC = {
  'COMPRAR URGENTE': ['rojo', 'Comprar urgente', 0], COMPRAR: ['ambar', 'Comprar', 1], 'DEMANDA ESPORADICA': ['fucsia', 'Demanda esporádica', 2],
  'SIN STOCK, PEDIDO EN CAMINO': ['azul', 'En camino', 3], 'REVISAR DATOS': ['fucsia', 'Revisar datos', 4], SOBRESTOCK: ['azul', 'Sobrestock', 5],
  'SIN MOVIMIENTO': ['', 'Sin movimiento', 6], 'NUNCA SE MOVIO': ['', 'Nunca se movió', 7], 'SIN DEMANDA': ['', 'Sin demanda', 8],
  'NO COMPRAR': ['verde', 'No comprar', 9], INACTIVO: ['', 'Inactivo', 10],
};
const accMeta = (a) => ACC[a] || ['', a, 11];
const esCompra = (r) => r.accion === 'COMPRAR' || r.accion === 'COMPRAR URGENTE';
const inv = { datos: null, filtro: 'SURTIR', busca: '', orden: { campo: 'accion', dir: 1 }, cant: new Map(), sel: new Set(), abiertos: new Set() };

function mesPorDefecto() {
  const d = new Date(); d.setDate(1); d.setMonth(d.getMonth() - 1);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`;
}

async function cargarUltimo(prefijo) {
  try {
    const d = await api('/api/historial');
    const ult = d.resultados.find((r) => r.nombre.startsWith(prefijo));
    if (!ult) { if (prefijo === 'inventario_' && !$('#inv-mes').value) $('#inv-mes').value = mesPorDefecto(); return; }
    abrirResultado(ult.nombre, false);
  } catch (e) { /* sin historial */ }
}

async function abrirResultado(nombre, navegar = true) {
  try {
    const r = await api('/api/resultado/' + encodeURIComponent(nombre));
    if (r.panel && r.panel.tipo === 'inventario') { pintarInventario(r); if (navegar) location.hash = 'inventario'; }
    else if (r.panel && r.panel.tipo === 'proveedores') { pintarProveedores(r); if (navegar) location.hash = 'proveedores'; }
  } catch (e) { aviso(e.message, true); }
}

$('#inv-correr').addEventListener('click', async () => {
  const mes = $('#inv-mes').value;
  if (!/^\d{4}-\d{2}$/.test(mes)) { aviso('Elige el mes a analizar.', true); return; }
  const boton = $('#inv-correr');
  boton.disabled = true;
  const parar = progreso($('#inv-progreso'), `Analizando el inventario de ${nombreMes(mes)}`,
    ['Leyendo los movimientos de la fuente configurada', 'Calculando demanda, quiebres y política de reposicion', 'Redactando el comentario del analista (IA)', 'Guardando el informe y el pedido sugerido'], [0, 1.2, 2.5, 4.5]);
  try {
    const r = await api('/api/inventario', { mes });
    parar();
    if (!r.panel) { vaciar($('#inv-resultado'), h('div', { class: 'caja' }, h('p', null, quitarTitulo(r.output) || 'El agente no devolvió datos.'))); return; }
    pintarInventario(r);
    aviso(`Análisis listo en ${num(r.segundos, 1)} s.`);
  } catch (e) { parar(); aviso(e.message, true); } finally { boton.disabled = false; }
});

function pintarInventario(r) {
  const p = r.panel;
  inv.datos = r; inv.cant = new Map(); inv.sel = new Set(); inv.abiertos = new Set();
  p.productos.filter(esCompra).forEach((x) => { inv.cant.set(x.sku, x.cantidad || 0); inv.sel.add(x.sku); });
  $('#inv-mes').value = p.mes;
  const dato = (et, v) => h('span', { class: 'dato' }, et, h('b', null, v));
  vaciar($('#inv-info'), dato('Fuente', String(p.fuente || '').toUpperCase()), dato('Productos', String(p.productos.length)),
    r.segundos ? dato('Tiempo', `${num(r.segundos, 1)} s`) : null, dato('Costo IA', `US$ ${num(p.costo_ia_usd, 4)}`));
  const i = p.indicadores; const a = p.acciones || {}; const m = p.moneda;
  const surtir = (a['COMPRAR URGENTE'] || 0) + (a.COMPRAR || 0);
  const muertos = (a['SIN MOVIMIENTO'] || 0) + (a['NUNCA SE MOVIO'] || 0);

  const tarjetas = h('div', { class: 'tarjetas' },
    tarjeta('Compra sugerida', dinero(i.compra_total, m), `${surtir} productos por surtir, ${a['COMPRAR URGENTE'] || 0} urgentes`, '', 'carrito', true),
    tarjeta('Productos en quiebre', String(i.productos_en_quiebre ?? '-'), `llegaron a cero este mes; ${i.quiebre_clase_a} de clase A`, 'rojo', 'alerta'),
    tarjeta('Disponibilidad', pct(i.disponibilidad), 'días con stock, ponderada por valor', 'verde', 'escudo'),
    tarjeta('Capital inmovilizado', dinero(i.valor_muerto, m), `${pct(i.pct_muerto)} del inventario; ${muertos} productos quietos`, 'fucsia', 'archivo'),
    tarjeta('Rotación anual', num(i.rotacion_anual, 1), `${num(i.dias_inventario)} días de inventario`, 'azul', 'rotacion'),
    tarjeta('Error del pronóstico', pct(i.wape), `WAPE de 3 meses; método ingenuo ${pct(i.wape_ingenuo)}`, 'ambar', 'objetivo'));

  // filtros por accion
  const filtros = h('div', { class: 'filtros' });
  const cuerpo = h('tbody');
  const pie = h('div', { class: 'pie-tabla' });
  const busca = h('input', { class: 'buscar', type: 'search', placeholder: 'Buscar producto o código', value: inv.busca, 'aria-label': 'Buscar producto' });
  busca.addEventListener('input', () => { inv.busca = busca.value; pintarFilas(); });
  const opciones = [['SURTIR', 'Qué surtir', surtir], ['TODOS', 'Todos', p.productos.length],
    ...Object.keys(a).sort((x, y) => accMeta(x)[2] - accMeta(y)[2]).map((k) => [k, accMeta(k)[1], a[k]])];
  const pintarFiltros = () => vaciar(filtros, opciones.map(([k, t, n]) => h('button', { class: 'filtro' + (inv.filtro === k ? ' activo' : ''), onclick: () => { inv.filtro = k; pintarFiltros(); pintarFilas(); } }, t, h('b', null, n))), busca);

  const cols = [['', null], ['Acción', 'accion'], ['Producto', 'nombre'], ['Clase', 'clase'], ['Stock', 'stock', 1], ['Salidas del mes', 'salidas_mes', 1],
    ['Días en cero', 'dias_en_cero', 1], ['Cobertura (días)', 'cobertura', 1], ['Pedir', 'cantidad', 1], ['Valor', 'valor_compra', 1], ['Proveedor', 'proveedor'], ['', null]];
  const cabeza = h('thead', null, h('tr', null, cols.map(([t, c, n]) => h('th', { class: (n ? 'num ' : '') + (c ? 'ordenable' : ''), onclick: c ? () => { inv.orden = { campo: c, dir: inv.orden.campo === c ? -inv.orden.dir : 1 }; pintarFilas(); } : null }, t, c && inv.orden.campo === c ? (inv.orden.dir > 0 ? ' ▴' : ' ▾') : ''))));

  const costoUnit = (x) => (x.cantidad > 0 ? x.valor_compra / x.cantidad : 0);
  const valorDe = (x) => (esCompra(x) ? (inv.cant.get(x.sku) || 0) * costoUnit(x) : 0);
  function pintarPie() {
    const elegidos = p.productos.filter((x) => esCompra(x) && inv.sel.has(x.sku) && (inv.cant.get(x.sku) || 0) > 0);
    const total = elegidos.reduce((s, x) => s + valorDe(x), 0);
    vaciar(pie,
      h('div', { class: 'total-pedido' }, h('strong', null, `${elegidos.length} líneas aprobadas`), h('span', { class: 'monto' }, dinero(total, m)), h('span', { class: 'tenue' }, 'Puedes cambiar cantidades y desmarcar líneas.')),
      h('div', { class: 'barra-der' },
        h('button', { class: 'btn', onclick: () => {
          if (!elegidos.length) { aviso('No hay líneas aprobadas.', true); return; }
          descargarCsv(`pedido_aprobado_${p.mes}.csv`, ['Proveedor', 'Código', 'Producto', 'Unidad', 'Cantidad', 'Costo unitario', 'Valor', 'Acción', 'Motivo'],
            elegidos.sort((x, y) => String(x.proveedor).localeCompare(String(y.proveedor)) || accMeta(x.accion)[2] - accMeta(y.accion)[2])
              .map((x) => [x.proveedor, x.sku, x.nombre, x.unidad, inv.cant.get(x.sku), costoUnit(x), valorDe(x), accMeta(x.accion)[1], x.motivo]));
          aviso('Pedido aprobado descargado.');
        } }, ico('descargar'), 'Descargar pedido aprobado'),
        h('a', { class: 'btn fantasma', href: `/informes/${encodeURIComponent(p.archivos.pedido)}?descargar=1` }, ico('documento'), 'Pedido sugerido (CSV)'),
        h('a', { class: 'btn fantasma', href: `/informes/${encodeURIComponent(p.archivos.informe)}`, target: '_blank', rel: 'noopener' }, ico('externo'), 'Informe completo')));
  }

  function pintarFilas() {
    const q = inv.busca.trim().toLowerCase();
    let filas = p.productos.filter((x) => (inv.filtro === 'TODOS' ? true : inv.filtro === 'SURTIR' ? esCompra(x) : x.accion === inv.filtro));
    if (q) filas = filas.filter((x) => `${x.nombre} ${x.sku} ${x.proveedor}`.toLowerCase().includes(q));
    const { campo, dir } = inv.orden;
    filas.sort((x, y) => {
      if (campo === 'accion') return (accMeta(x.accion)[2] - accMeta(y.accion)[2]) * dir || (y.valor_compra || 0) - (x.valor_compra || 0);
      const vx = x[campo]; const vy = y[campo];
      if (typeof vx === 'number' || typeof vy === 'number') return ((vx ?? -Infinity) - (vy ?? -Infinity)) * dir;
      return String(vx ?? '').localeCompare(String(vy ?? '')) * dir;
    });
    const filasHtml = [];
    for (const x of filas) {
      const [color, texto] = accMeta(x.accion);
      const compra = esCompra(x);
      const casilla = compra ? h('input', { type: 'checkbox', 'aria-label': 'Aprobar línea', checked: inv.sel.has(x.sku), onclick: (e) => e.stopPropagation(), onchange: (e) => { if (e.target.checked) inv.sel.add(x.sku); else inv.sel.delete(x.sku); pintarPie(); } }) : '';
      const valorCelda = h('td', { class: 'num' }, compra ? dinero(valorDe(x), m) : '');
      const cantidad = compra ? h('input', { class: 'cant', type: 'number', min: '0', step: '1', value: String(inv.cant.get(x.sku) ?? 0), 'aria-label': 'Cantidad a pedir', onclick: (e) => e.stopPropagation(),
        oninput: (e) => { const v = Math.max(0, Math.round(Number(e.target.value) || 0)); inv.cant.set(x.sku, v); valorCelda.textContent = dinero(valorDe(x), m); pintarPie(); } }) : '';
      const fila = h('tr', { class: 'fila' + (inv.abiertos.has(x.sku) ? ' abierta' : ''), title: 'Clic para ver por qué', onclick: () => { if (inv.abiertos.has(x.sku)) inv.abiertos.delete(x.sku); else inv.abiertos.add(x.sku); pintarFilas(); } },
        h('td', null, casilla),
        h('td', { class: 'acc' }, h('span', { class: 'etiqueta ' + color }, texto)),
        h('td', null, x.nombre, h('span', { class: 'sub' }, x.sku)),
        h('td', null, x.clase || '-', x.xyz ? h('span', { class: 'sub' }, x.xyz) : null),
        h('td', { class: 'num' }, num(x.stock)), h('td', { class: 'num' }, num(x.salidas_mes)),
        h('td', { class: 'num' }, x.dias_en_cero ? h('strong', { class: 'alerta' }, num(x.dias_en_cero)) : '0'),
        h('td', { class: 'num' }, x.cobertura === null ? '-' : num(x.cobertura)),
        h('td', { class: 'num' }, cantidad), valorCelda,
        h('td', null, x.proveedor || '-'),
        h('td', null, compra ? h('button', { class: 'btn chico secundario', title: 'Buscar precios y proveedores de este producto', onclick: (e) => { e.stopPropagation(); buscarProveedorDe(x); } }, 'Cotizar') : ''));
      filasHtml.push(fila);
      if (inv.abiertos.has(x.sku)) {
        filasHtml.push(h('tr', { class: 'detalle' }, h('td', null), h('td', { colspan: String(cols.length - 1) },
          h('strong', null, 'Por qué: '), x.motivo || 'Sin detalle.', x.revisar_manual ? h('div', null, h('strong', null, 'Revisar: '), x.revisar_manual) : null,
          h('div', { class: 'linea' }, `Confianza del pronóstico: ${x.confianza || '-'} | Promedio de salidas de 3 meses: ${num(x.promedio_3m, 1)} | Días sin salidas: ${num(x.dias_sin_salida)}`))));
      }
    }
    vaciar(cuerpo, filasHtml.length ? filasHtml : h('tr', null, h('td', { colspan: String(cols.length) }, vacio('No hay productos con este filtro.', 'buscar'))));
    pintarPie();
  }

  // lado derecho: comentario, compras por proveedor y avisos
  const porProv = Object.entries(p.compra_por_proveedor || {}).sort((x, y) => y[1] - x[1]);
  const maxProv = porProv.length ? porProv[0][1] : 1;
  const derecha = h('div', null,
    p.comentario ? h('div', { class: 'caja' }, titulo('chispa', 'Comentario del analista', h('span', { class: 'etiqueta fucsia' }, 'IA')), h('div', { class: 'comentario' }, quitarTitulo(p.comentario)),
      notaIa('Redactado por IA a partir de los indicadores; las cantidades y los cálculos los hace el motor del agente.')) : null,
    porProv.length ? h('div', { class: 'caja' }, titulo('camion', 'Compra sugerida por proveedor'),
      h('div', { class: 'barras' }, porProv.slice(0, 10).map(([n, v]) => h('div', { class: 'barra-fila' }, h('span', { class: 'nom', title: n }, n),
        h('div', { class: 'pista' }, relleno(v / maxProv)), h('span', { class: 'val' }, dinero(v, m)))))) : null,
    p.avisos && p.avisos.length ? h('div', { class: 'caja' }, titulo('datos', 'Calidad de los datos'), h('ul', { class: 'lista-avisos calidad' }, p.avisos.slice(0, 8).map((t) => h('li', null, t)))) : null);

  vaciar($('#inv-resultado'), tarjetas,
    h('div', { class: 'tres-col' }, [...derecha.children]),
    h('div', { class: 'caja' }, titulo('inventario', `Productos de ${nombreMes(p.mes)}`), filtros, h('div', { class: 'tabla-envoltura' }, h('table', null, cabeza, cuerpo)), pie));
  pintarFiltros();
  pintarFilas();
}

function relleno(frac) {
  const el = h('div', { class: 'relleno' });
  el.style.width = `${Math.max(2, frac * 100).toFixed(1)}%`; // por CSSOM: la política de seguridad no admite estilos en el HTML
  return el;
}

function buscarProveedorDe(x) {
  $('#prov-producto').value = x.nombre;
  $('#prov-espec').value = '';
  $('#prov-pedido').value = `${inv.cant.get(x.sku) || x.cantidad || ''} ${x.unidad || 'unidades'}`.trim();
  $('#prov-anual').value = '';
  $('#prov-venta').value = 'mayor';
  location.hash = 'proveedores';
  $('#prov-producto').focus();
  aviso('Revisa los datos del producto y pulsa "Buscar proveedores".');
}

// ---------- proveedores ----------
// Los contactos se ocultan por defecto: algunos son correos y celulares de personas y la pantalla puede proyectarse
const prov = { datos: null, modo: 'rapida', venta: 'TODAS', ocultar: true };
const KRALJIC = { no_critico: 'No crítico', apalancable: 'Apalancable', estrategico: 'Estratégico', cuello_de_botella: 'Cuello de botella' };
const nombreProv = (nombre, dominio, url) => (nombre && nombre !== dominio ? [nombre, h('span', { class: 'sub' }, enlace(url, dominio))] : enlace(url, dominio || nombre));
document.querySelectorAll('#prov-modo button').forEach((b) => b.addEventListener('click', () => {
  prov.modo = b.dataset.modo;
  document.querySelectorAll('#prov-modo button').forEach((x) => x.classList.toggle('activo', x === b));
}));

$('#prov-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const cuerpo = { producto: $('#prov-producto').value, especificacion: $('#prov-espec').value, cantidad_pedido: $('#prov-pedido').value,
    cantidad_anual: $('#prov-anual').value, ciudad: $('#prov-ciudad').value, venta: $('#prov-venta').value, modo: prov.modo };
  if (!cuerpo.producto.trim()) { aviso('Escribe el producto.', true); return; }
  const boton = $('#prov-correr');
  boton.disabled = true;
  const f = prov.modo === 'profunda' ? 2.2 : 1;
  const parar = progreso($('#prov-progreso'), `Buscando proveedores de ${cuerpo.producto.trim()}`,
    ['Interpretando la solicitud (IA)', 'Consultando varios buscadores', 'Leyendo las páginas de los candidatos', 'Extrayendo precios y verificando cada dato contra su página', 'Redactando el resumen y la solicitud de cotización'],
    [0, 6 * f, 18 * f, 38 * f, 60 * f]);
  vaciar($('#prov-resultado'));
  try {
    const r = await api('/api/proveedores', cuerpo);
    parar();
    if (!r.panel) { vaciar($('#prov-resultado'), h('div', { class: 'caja' }, h('p', null, quitarTitulo(r.output) || 'El agente no devolvió datos.'))); return; }
    pintarProveedores(r);
    aviso(`Búsqueda lista en ${num(r.segundos, 0)} s.`);
  } catch (err) { parar(); aviso(err.message, true); } finally { boton.disabled = false; }
});

function ponerBotonContactos() {
  vaciar($('#barra-der'), h('label', { class: 'dato' }, ico('ojo'), h('input', { type: 'checkbox', checked: prov.ocultar, onchange: (e) => { prov.ocultar = e.target.checked; $('#prov-resultado').classList.toggle('oculto-contacto', prov.ocultar); } }), ' Ocultar contactos'));
}

const VENTA = { mayor: 'Al por mayor', detal: 'Al detal', sin_clasificar: 'Sin indicar' };
function veredictoEtiqueta(v, finalista) {
  if (!finalista) return h('span', { class: 'etiqueta' }, 'Con precio publicado');
  const t = String(v || '');
  const color = t.startsWith('Preseleccionado') ? 'verde' : t.startsWith('Condicionado') ? 'ambar' : t.startsWith('Descartado') ? 'rojo' : '';
  const [cabeza, ...resto] = t.split(':');
  return h('span', null, h('span', { class: 'etiqueta ' + color }, cabeza), resto.length ? h('span', { class: 'sub' }, resto.join(':').trim()) : null);
}

function pintarProveedores(r) {
  const p = r.panel;
  prov.datos = r;
  if (!$('#vista-proveedores').hidden) ponerBotonContactos();
  const comparables = p.ofertas.filter((o) => o.es_comparable).length;
  const barato = (o) => (o ? o.comparable_txt : 'Sin precios públicos');
  const kr = p.kraljic && p.kraljic.cuadrante ? (KRALJIC[p.kraljic.cuadrante] || p.kraljic.cuadrante.replace(/_/g, ' ')) : 'No determinada';
  const cob = p.cobertura || {};

  const tarjetas = h('div', { class: 'tarjetas' },
    tarjeta('Más barato al por mayor', barato(p.mas_barato.mayor), p.mas_barato.mayor ? p.mas_barato.mayor.proveedor : 'se pide por cotización', '', 'etiqueta', true),
    tarjeta('Más barato al detal', barato(p.mas_barato.detal), p.mas_barato.detal ? p.mas_barato.detal.proveedor : 'sin precio al detal', 'verde', 'dinero'),
    tarjeta('Ofertas verificadas', String(p.ofertas.length), `${comparables} con precio comparable`, 'azul', 'verificado'),
    tarjeta('Matriz de Kraljic', kr, 'clasificación provisional del agente', 'fucsia', 'matriz'),
    tarjeta('Cobertura', `${cob.paginas_leidas_ok ?? '-'} páginas`, `${cob.consultas ?? '-'} consultas, ${cob.dominios_distintos ?? '-'} sitios distintos`, '', 'globo'),
    tarjeta('Costo y tiempo', `US$ ${num(p.costo_usd, 3)}`, `${p.llamadas_ia} llamadas a IA${r.segundos ? `, ${num(r.segundos)} s` : ''}`, 'ambar', 'reloj'));

  // cuadro de precios
  const filtros = h('div', { class: 'filtros' });
  const cuerpo = h('tbody');
  const ventas = ['TODAS', ...['mayor', 'detal', 'sin_clasificar'].filter((v) => p.ofertas.some((o) => o.venta === v))];
  const pintarPrecios = () => {
    vaciar(filtros, ventas.map((v) => h('button', { class: 'filtro' + (prov.venta === v ? ' activo' : ''), onclick: () => { prov.venta = v; pintarPrecios(); } },
      v === 'TODAS' ? 'Todas' : VENTA[v], h('b', null, v === 'TODAS' ? p.ofertas.length : p.ofertas.filter((o) => o.venta === v).length))));
    const lista = p.ofertas.filter((o) => prov.venta === 'TODAS' || o.venta === prov.venta);
    vaciar(cuerpo, lista.length ? lista.map((o) => h('tr', { class: 'fila' },
      h('td', null, nombreProv(o.proveedor, o.dominio, o.url)),
      h('td', null, h('span', { class: 'etiqueta ' + (o.venta === 'mayor' ? 'azul' : '') }, VENTA[o.venta] || o.venta)),
      h('td', null, o.cantidad),
      h('td', { class: 'num' }, `${num(o.precio, o.precio < 100 ? 2 : 0)} ${o.moneda || ''}`),
      h('td', { class: 'num' }, o.es_comparable ? h('strong', null, o.comparable_txt) : h('span', { class: 'tenue' }, o.comparable_txt))))
      : h('tr', null, h('td', { colspan: '5' }, vacio('No se encontraron precios públicos verificables. Los precios por volumen se piden con la solicitud de cotización.', 'etiqueta'))));
  };
  if (!ventas.includes(prov.venta)) prov.venta = 'TODAS';

  const tablaProv = h('table', null,
    h('thead', null, h('tr', null, ['#', 'Proveedor', 'Mejor precio', 'Veredicto', 'Tipo', 'Cobertura', 'Contacto'].map((t) => h('th', null, t)))),
    h('tbody', null, p.proveedores.map((f, k) => h('tr', { class: 'fila' },
      h('td', null, String(k + 1)),
      h('td', null, nombreProv(f.nombre, f.dominio, f.url)),
      h('td', null, f.mejor),
      h('td', null, veredictoEtiqueta(f.veredicto, f.finalista)),
      h('td', null, f.tipo || '-'),
      h('td', null, f.cobertura || '-'),
      h('td', { class: 'contacto' }, f.contacto)))));

  const copiar = h('button', { class: 'btn chico secundario', onclick: async () => {
    try { await navigator.clipboard.writeText(p.rfq); aviso('Solicitud de cotización copiada.'); } catch (e) { aviso('No se pudo copiar; selecciónala a mano.', true); }
  } }, ico('copiar'), 'Copiar');

  const derecha = h('div', null,
    h('div', { class: 'caja' }, titulo('dinero', 'Cuánto cuesta'), h('ul', { class: 'lista-avisos' }, p.resumen.map((t) => h('li', null, t)))),
    p.recomendacion ? h('div', { class: 'caja' }, titulo('chispa', 'Recomendación', h('span', { class: 'etiqueta fucsia' }, 'IA')), h('div', { class: 'comentario' }, p.recomendacion),
      notaIa('Redactada por IA con los datos ya verificados; no menciona precios (esos los calcula el código).')) : null,
    p.riesgos.length ? h('div', { class: 'caja' }, titulo('alerta', 'Riesgos y advertencias'), h('ul', { class: 'lista-avisos riesgos' }, p.riesgos.map((t) => h('li', null, t)))) : null,
    p.rfq ? h('div', { class: 'caja' }, titulo('documento', 'Solicitud de cotización (borrador)', copiar), h('div', { class: 'rfq' }, p.rfq)) : null,
    h('a', { class: 'btn fantasma', href: `/informes/${encodeURIComponent(p.archivos.informe)}`, target: '_blank', rel: 'noopener' }, ico('externo'), 'Abrir el informe completo'));

  const resultado = $('#prov-resultado');
  resultado.classList.toggle('oculto-contacto', prov.ocultar);
  vaciar(resultado,
    h('div', { class: 'caja cabecera-resultado' }, h('span', { class: 'chip-grande' }, ico('etiqueta')),
      h('div', null, h('h2', null, `Precios de ${p.producto}`), h('span', { class: 'tenue' }, `Consulta del ${p.fecha}`)),
      h('div', { class: 'datos' }, h('span', { class: 'dato' }, 'Destino', h('b', null, p.destino)), h('span', { class: 'dato' }, 'Búsqueda', h('b', null, p.modo === 'profunda' ? 'profunda' : 'rápida')))),
    tarjetas,
    h('div', { class: 'col-ancha' },
      h('div', null,
        h('div', { class: 'caja' }, titulo('etiqueta', 'Cuadro de precios'), filtros,
          h('div', { class: 'tabla-envoltura' }, h('table', null, h('thead', null, h('tr', null, ['Proveedor', 'Venta', 'Cantidad', 'Precio publicado', 'Precio comparable'].map((t, k) => h('th', { class: k >= 3 ? 'num' : '' }, t)))), cuerpo)),
          h('div', { class: 'nota-ia' }, ico('verificado'), h('span', null, 'Cada precio aparece textualmente en la página citada el día de la consulta. Pueden faltar flete e impuestos.'))),
        h('div', { class: 'caja' }, titulo('proveedores', 'Dónde conseguirlo'), h('div', { class: 'tabla-envoltura' }, tablaProv))),
      derecha));
  pintarPrecios();
}

// ---------- historial ----------
async function cargarHistorial() {
  try {
    const d = await api('/api/historial');
    const etiquetaRes = (n) => {
      let m = /^inventario_(\d{4}-\d{2})\.json$/.exec(n);
      if (m) return ['Inventario', `Mes de ${nombreMes(m[1])}`];
      m = /^proveedores_(\d{4}-\d{2}-\d{2})_(.+)_(rapida|profunda)\.json$/.exec(n);
      if (m) return ['Proveedores', `${m[2].replace(/_/g, ' ')} (${m[3]}, ${m[1]})`];
      return ['Resultado', n];
    };
    vaciar($('#hist-resultados'), d.resultados.length ? h('ul', { class: 'lista-hist' }, d.resultados.map((x) => {
      const [tipo, texto] = etiquetaRes(x.nombre);
      return h('li', null, h('div', null, h('span', { class: 'etiqueta ' + (tipo === 'Inventario' ? 'marca' : 'verde') }, tipo), ' ', texto, h('span', { class: 'sub' }, x.fecha.replace('T', ' '))),
        h('div', { class: 'acciones' }, h('button', { class: 'btn chico', onclick: () => abrirResultado(x.nombre) }, 'Abrir')));
    })) : vacio('Aún no hay análisis guardados. Se guardan solos al ejecutar un agente desde el panel.', 'historial'));
    vaciar($('#hist-informes'), d.informes.length ? h('ul', { class: 'lista-hist' }, d.informes.slice(0, 40).map((x) => h('li', null,
      h('div', null, x.nombre, h('span', { class: 'sub' }, `${x.fecha.replace('T', ' ')} | ${num(x.bytes / 1024)} KB`)),
      h('div', { class: 'acciones' },
        x.nombre.endsWith('.html') ? h('a', { class: 'btn chico secundario', href: `/informes/${encodeURIComponent(x.nombre)}`, target: '_blank', rel: 'noopener' }, 'Ver') : null,
        h('a', { class: 'btn chico fantasma', href: `/informes/${encodeURIComponent(x.nombre)}?descargar=1` }, ico('descargar'), 'Descargar'))))) : vacio('No hay informes en la carpeta de n8n.'));
  } catch (e) { aviso(e.message, true); }
}

// ---------- arranque ----------
ponerIconos();
actualizarEstado();
setInterval(actualizarEstado, 30000);
mostrarVista(location.hash.slice(1) || 'inicio');
