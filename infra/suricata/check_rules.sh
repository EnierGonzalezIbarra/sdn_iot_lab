#!/usr/bin/env bash
# [HOST-ONLY] Verifica el hash fijado de las reglas de Suricata (A6: "hash
# estable tras reiniciar"). Solo comprueba: no modifica reglas, no reinicia
# Suricata ni toca contenedores.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
echo "[HOST-ONLY] check_rules: verificando hash de sensor/rules/local.rules"
if sha256sum --check infra/suricata/rules.sha256; then
  echo "check_rules OK: las reglas coinciden con el hash fijado"
else
  echo "FALLO: las reglas NO coinciden con infra/suricata/rules.sha256"
  echo "No edites sensor/rules/local.rules sin registrar el cambio y fijar"
  echo "el nuevo hash aquí (cambios de pruebas van en bench/plans/CHANGES/)."
  exit 1
fi
