#!/usr/bin/env bash
# Humo del laboratorio v0: un dispositivo alcanza el broker, otro no alcanza a
# un vecino (microseg), y un escaneo genera alerta en eve.json.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
echo "[1/3] dev00 → broker (debe funcionar)"
sudo ip netns exec lab-dev00 ping -c2 -W2 10.20.0.200 | tail -1
echo "[2/3] dev00 → dev01 (debe estar bloqueado por microsegmentación)"
if sudo ip netns exec lab-dev00 ping -c1 -W1 10.20.0.12 >/dev/null 2>&1; then
  echo "FALLO: microsegmentación no bloquea device→device"; exit 1
fi
echo "OK: device→device bloqueado"
echo "[3/3] escaneo del catálogo → alerta en eve.json (requiere espejo + suricata)"
timeout 30 sudo ip netns exec lab-atk /home/enier/Projects/sdn/.venv/bin/python /home/enier/Projects/sdn/attacks/attacks.py --tipo escaneo --objetivo 10.20.0.12 --duracion 6 >/dev/null 2>&1 || true
sleep 8
if grep -q '"SCAN SYN escaneo' "$ROOT/runs/lab/suricata/eve.json" 2>/dev/null; then
  echo "smoke-lab OK"
else
  echo "FALLO: sin alerta de escaneo en eve.json"; exit 1
fi
