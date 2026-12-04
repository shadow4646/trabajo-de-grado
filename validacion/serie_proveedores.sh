#!/usr/bin/env bash
# Serie de corridas reales del Agente Cotizador de Proveedores para la validacion (plan del experto de compras):
# por producto, 3 corridas rapidas iguales (repetibilidad) y 1 profunda. Antes de cada corrida espera a que respondan al
# menos 2 buscadores (los gratuitos suspenden la IP tras uso intenso) y deja una pausa entre corridas. Al final restaura
# el flujo de n8n con el texto de prueba por defecto y lo vuelve a publicar.
# Uso: bash serie_proveedores.sh   (registro en validacion/proveedores/serie.log)
set -uo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"
LOG="$AQUI/proveedores/serie.log"
mkdir -p "$AQUI/proveedores"
PAPEL="papel bond carta 75 g, resma de 500 hojas, caja de 10 resmas, 20 cajas por pedido, 240 cajas al ano, destino Bogota, Colombia"
TINTA="tinta original Videojet V467-D para codificadora de inyeccion continua Videojet serie 1000, botella de 750 ml, 6 botellas por pedido, 48 botellas al ano, destino Bogota, Colombia, solo distribuidor autorizado"
CORRIDAS=(
  "papel_rapida_1|rapida: $PAPEL"
  "tinta_rapida_1|rapida: $TINTA"
  "papel_rapida_2|rapida: $PAPEL"
  "tinta_rapida_2|rapida: $TINTA"
  "papel_rapida_3|rapida: $PAPEL"
  "tinta_rapida_3|rapida: $TINTA"
  "papel_profunda|profunda: $PAPEL"
  "tinta_profunda|profunda: $TINTA"
)
PAUSA=${PAUSA:-1500}

buscadores_ok() {
  curl -s -m 40 "http://127.0.0.1:8888/search?q=papel+bond+resma+bogota&format=json&language=es" | python -c "
import sys, json
try:
    d = json.load(sys.stdin)
except Exception:
    print(0); sys.exit()
print(len({e for r in d.get('results', []) for e in r.get('engines', [])}))"
}

for item in "${CORRIDAS[@]}"; do
  etiqueta="${item%%|*}"; texto="${item#*|}"
  if [ -f "$AQUI/proveedores/$etiqueta/corrida.txt" ]; then echo "$(date '+%F %T') ya existe $etiqueta, se omite" >> "$LOG"; continue; fi
  for intento in $(seq 1 36); do
    n=$(buscadores_ok)
    echo "$(date '+%F %T') $etiqueta: buscadores que responden = $n" >> "$LOG"
    [ "${n:-0}" -ge 2 ] && break
    sleep 600
  done
  echo "$(date '+%F %T') inicia $etiqueta" >> "$LOG"
  bash "$AQUI/correr_proveedores.sh" "$etiqueta" "$texto" >> "$LOG" 2>&1 || echo "$(date '+%F %T') FALLO $etiqueta" >> "$LOG"
  echo "$(date '+%F %T') termina $etiqueta ($(tail -1 "$AQUI/proveedores/$etiqueta/corrida.txt" 2>/dev/null))" >> "$LOG"
  sleep "$PAUSA"
done

# Restaurar el flujo con el texto de prueba por defecto y publicarlo
cd "$AQUI/../n8n_agentes"
python build_agente_proveedores.py >> "$LOG" 2>&1
timeout 240 n8n import:workflow --input=agente_cotizador_proveedores.json >> "$LOG" 2>&1 || timeout 400 n8n import:workflow --input=agente_cotizador_proveedores.json >> "$LOG" 2>&1
timeout 120 n8n publish:workflow --id=xW2L40lDsBNxvgBR >> "$LOG" 2>&1
echo "$(date '+%F %T') SERIE TERMINADA" >> "$LOG"
