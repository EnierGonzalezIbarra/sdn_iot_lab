#!/usr/bin/env bash
# Suite demo completa: T00..T15 en orden, con registro y lease por prueba.
# Uso: bash bench/run_all_demo.sh
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
mkdir -p runs/logs
FALLAS=()
for T in T00 T01 T02 T03 T04 T05 T06 T07 T08 T09 T10 T11 T12 T13 T14 T15; do
  echo "=== [$T] $(date -u +%H:%M:%S) ==="
  if .venv/bin/python -m bench.lib.harness "$T" --demo >"runs/logs/$T.log" 2>&1; then
    echo "[$T] OK"
  else
    echo "[$T] FALLO (ver runs/logs/$T.log)"
    FALLAS+=("$T")
  fi
done
echo "=== FIN $(date -u +%H:%M:%S) ==="
if [ ${#FALLAS[@]} -gt 0 ]; then
  echo "Pruebas con repeticiones fallidas: ${FALLAS[*]}"
  exit 1
fi
echo "Suite demo completa: 16/16 pruebas con 10 repeticiones válidas"
.venv/bin/python bench/lib/check_prereg.py || true
