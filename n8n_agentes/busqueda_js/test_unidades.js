// Prueba de la normalizacion de unidades de 07_verificar.js (baseDeUnidad), sin n8n.
// Agregada tras la validacion con papel bond: las ofertas "por resma" no se normalizaban y no habia mediana.
// Uso: node test_unidades.js
const fs = require('fs');
const path = require('path');

const fuente = fs.readFileSync(path.join(__dirname, '07_verificar.js'), 'utf8');
const ini = fuente.indexOf('const FACT_MASA');
const fin = fuente.indexOf('const soloDigitos');
const norm = (s) => String(s ?? '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').trim();
// Codigo del propio repositorio (no de terceros): se evalua el bloque de unidades del nodo para probarlo aislado
const baseDeUnidad = new Function('norm', fuente.slice(ini, fin) + '\nreturn baseDeUnidad;')(norm);

let fallos = 0;
const espera = (u, base, f) => {
  const r = baseDeUnidad(u);
  const ok = r && r.base === base && Math.abs(r.f - f) < 1e-9;
  if (!ok) { fallos++; console.log('FALLA', u, JSON.stringify(r), 'esperado', base, f); }
};
// Masa, volumen y unidad (comportamiento previo)
espera('kg', 'kg', 1); espera('g', 'kg', 0.001); espera('libra', 'kg', 0.45359237); espera('toneladas', 'kg', 1000);
espera('ml', 'l', 0.001); espera('litro', 'l', 1); espera('galones', 'l', 3.78541);
espera('unidades', 'unidad', 1); espera('docena', 'unidad', 12);
// Empaques: singular y plural deben caer en la misma base
for (const [s, p] of [['resma', 'resmas'], ['caja', 'cajas'], ['botella', 'botellas'], ['paquete', 'paquetes'], ['par', 'pares'],
                      ['millar', 'millares'], ['rollo', 'rollos'], ['bulto', 'bultos'], ['frasco', 'frascos'], ['hoja', 'hojas']]) {
  espera(s, s, 1); espera(p, s, 1);
}
// Sin unidad util
if (baseDeUnidad('') !== null || baseDeUnidad('x') !== null || baseDeUnidad('12') !== null) { fallos++; console.log('FALLA: unidad vacia, de una letra o numerica deberia ser null'); }
console.log('test_unidades: fallos', fallos);
process.exit(fallos ? 1 : 0);
