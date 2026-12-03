#!/usr/bin/env bash
# Corre el Agente Cotizador de Proveedores (n8n + SearXNG + Claude real) con un texto de solicitud y guarda una copia
# del informe en validacion/proveedores/<etiqueta>/, porque n8n sobrescribe el archivo si el producto y la fecha se repiten.
# Uso: bash correr_proveedores.sh <etiqueta> "<texto de la solicitud>"
# Requiere Docker Desktop con el contenedor searxng arriba y n8n instalado (la credencial de Claude vive en n8n).
# Al terminar todas las corridas hay que volver a generar e importar el flujo sin --prueba.
set -euo pipefail
ETIQUETA="$1"
TEXTO="$2"
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
DESTINO="$RAIZ/validacion/proveedores/$ETIQUETA"
INFORMES="$HOME/.n8n-files/informes"
mkdir -p "$DESTINO"

cd "$RAIZ/n8n_agentes"
python build_agente_proveedores.py --prueba "$TEXTO"
# La importacion por CLI a veces se cuelga con el servidor en uso: un reintento basta
timeout 240 n8n import:workflow --input=agente_cotizador_proveedores.json > "$DESTINO/import.log" 2>&1 \
  || timeout 400 n8n import:workflow --input=agente_cotizador_proveedores.json >> "$DESTINO/import.log" 2>&1
marca="$DESTINO/.inicio"
touch "$marca"
inicio=$(date +%s)
N8N_RUNNERS_BROKER_PORT=5681 timeout 900 n8n execute --id=xW2L40lDsBNxvgBR > "$DESTINO/ejecucion.log" 2>&1 || echo "n8n execute termino con codigo $?" >> "$DESTINO/ejecucion.log"
fin=$(date +%s)
# Copia los informes escritos durante esta corrida
find "$INFORMES" -maxdepth 1 -type f -name "sourcing_*" -newer "$marca" -exec cp {} "$DESTINO/" \;
rm -f "$marca"
{
  echo "etiqueta: $ETIQUETA"
  echo "solicitud: $TEXTO"
  echo "inicio: $(date -d @$inicio '+%Y-%m-%d %H:%M:%S')"
  echo "segundos: $((fin - inicio))"
} > "$DESTINO/corrida.txt"
ls -1 "$DESTINO"
