#!/usr/bin/env bash
# Certificado autofirmado del broker MQTT (solo laboratorio).
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/certs"
mkdir -p "$DIR"
if [ -f "$DIR/server.crt" ]; then echo "certs ya existen"; exit 0; fi
openssl req -x509 -newkey rsa:2048 -nodes -days 30 \
  -keyout "$DIR/server.key" -out "$DIR/server.crt" \
  -subj "/CN=sdn-lab-srv" >/dev/null 2>&1
chmod 600 "$DIR/server.key"
echo "certs generados en $DIR"
