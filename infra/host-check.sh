#!/usr/bin/env bash
# Verificación de host (A1-lite): confirma Docker, OVS y recursos.
set -uo pipefail
fail=0
need() { command -v "$1" >/dev/null 2>&1 || { echo "FALTA: $1"; fail=1; }; }
need docker; need python3; need iperf3; need tcpreplay; need nmap; need tshark; need flock
docker info >/dev/null 2>&1 || { echo "FALTA: daemon docker"; fail=1; }
[ -f .venv/bin/python ] || { echo "FALTA: venv (.venv/bin/python) — crear con python -m venv .venv && .venv/bin/pip install scapy paho-mqtt numpy pyyaml"; fail=1; }
echo "recursos: $(nproc) cpus, $(free -h | awk '/Mem:/{print $7}') RAM disponible"
[ "$fail" -eq 0 ] && echo "host-check OK" || exit 1
