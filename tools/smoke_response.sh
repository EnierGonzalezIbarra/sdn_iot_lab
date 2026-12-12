#!/usr/bin/env bash
# [HOST-ONLY] Smoke de respuesta (compuerta G3; no ejecutada en el entorno de
# desarrollo): una inundación MQTT debe producir
#   1) una decisión del sensor (runs/lab/decisions.jsonl),
#   2) una regla de mitigación instalada que CADUCA por timeout,
#   3) un dispositivo vecino intacto (sin decisiones y MQTT funcionando).
#
# Requiere laboratorio activo (sudo infra/lab.sh up, mirror-on y el profile ids
# de suricata). En entornos sin OVS/NET_ADMIN/Docker se aborta con mensaje
# claro: este script nunca fabrica resultados.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
ROOT="$PWD"
PY="$ROOT/.venv/bin/python"
DEC="$ROOT/runs/lab/decisions.jsonl"
TIEMPO_REGLA_S="${MIT_TIMEOUT_S:-15}"   # caducidad de la regla del sensor

echo "[HOST-ONLY] smoke-response: decisión + caducidad de regla + vecino intacto"

fail() { echo "FALLO smoke-response: $1" >&2; exit 1; }

# ---------- preconditiones (host dedicado) ----------
[ -x "$PY" ] || fail "falta .venv (crear con make ml-env)"
sudo ovs-vsctl list-br 2>/dev/null | grep -qx br0 \
  || fail "br0 no existe: laboratorio abajo (sudo infra/lab.sh up)"
for c in sdn-controller sdn-mqtt sdn-suricata; do
  docker ps --format '{{.Names}}' | grep -qx "$c" \
    || fail "contenedor $c no está corriendo (sudo infra/lab.sh up; suricata requiere el profile ids)"
done
ip netns list 2>/dev/null | grep -q lab-atk || fail "namespace lab-atk inexistente (laboratorio abajo)"

_hay_mitigacion() { sudo ovs-ofctl -O OpenFlow13 dump-flows br0 2>/dev/null | grep -Eq 'cookie=0x[234]'; }

_espera() { # $1=max_s $2:cmd — repite cmd hasta éxito o timeout
  local fin=$(( $(date +%s) + $1 ))
  while [ "$(date +%s)" -lt "$fin" ]; do
    "$@" && return 0
    sleep 0.5
  done
  return 1
}

_espera_decision() { # $1:líneas previas $2:max_s — primera decisión aplicable nueva
  "$PY" - "$DEC" "$1" "$2" <<'PY'
import json, sys, time
ruta, n0, max_s = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
fin = time.time() + max_s
aplicables = ("cuarentena", "bloqueo", "tasa", "redireccion")
while time.time() < fin:
    try:
        lineas = open(ruta).read().splitlines()[n0:]
    except FileNotFoundError:
        lineas = []
    for l in lineas:
        try:
            d = json.loads(l)
        except Exception:
            continue
        if d.get("ok") and d.get("accion") in aplicables:
            print(f"{d.get('accion')} contra {d.get('objetivo_ip')}")
            sys.exit(0)
    time.sleep(0.5)
sys.exit(1)
PY
}

# ---------- corrida ----------
n0=$(wc -l < "$DEC" 2>/dev/null || echo 0)
cleanup() {
  [ -n "${SENSOR:-}" ] && kill "$SENSOR" 2>/dev/null || true
  "$PY" - <<'PY' 2>/dev/null || true
import json, urllib.request
req = urllib.request.Request("http://127.0.0.1:8081/mitigar",
    data=json.dumps({"accion": "restablecer", "objetivo_ip": "10.20.0.66"}).encode(),
    headers={"Content-Type": "application/json"}, method="POST")
urllib.request.urlopen(req, timeout=10)
PY
}
trap cleanup EXIT

# sensor M3 en observación de eve.json con reglas de $TIEMPO_REGLA_S segundos
MIT_TIMEOUT_S="$TIEMPO_REGLA_S" "$PY" sensor/sensor.py --modo M3 --duracion 120 \
  >/dev/null 2>&1 &
SENSOR=$!
sleep 2

# inundación MQTT desde el namespace del atacante (la guarda de attacks.py
# valida rango y tasa; el objetivo es el servidor del laboratorio)
sudo -E ip netns exec lab-atk "$PY" attacks/attacks.py \
  --tipo mqtt_flood --objetivo 10.20.0.200 --duracion 10 >/dev/null 2>&1 &

# 1) decisión del sensor
if ! salida=$(_espera_decision "$n0" 45); then
  fail "el sensor no produjo decisión: revisar runs/lab/suricata/eve.json (mirror-on)"
fi
echo "PASS 1/3: decisión del sensor → $salida"

# 2) regla de mitigación instalada y caducidad por timeout
_espera _hay_mitigacion 20 || fail "ninguna regla de mitigación en dump-flows tras la decisión"
echo "PASS 2/3a: regla de mitigación instalada (cookie 0x2xx/3xx/4xx)"
_espera_not() { local fin=$(( $(date +%s) + $1 )); while [ "$(date +%s)" -lt "$fin" ]; do _hay_mitigacion || return 0; sleep 0.5; done; return 1; }
_espera_not $(( TIEMPO_REGLA_S + 20 )) \
  || fail "la regla no caducó en $(( TIEMPO_REGLA_S + 20 )) s (timeout de la mitigación)"
echo "PASS 2/3b: la regla caducó por timeout (≈${TIEMPO_REGLA_S} s)"

# 3) vecino intacto: sin decisiones nuevas contra dev02 (10.20.0.13) y MQTT vivo
"$PY" - "$DEC" "$n0" <<'PY'
import json, sys
ruta, n0 = sys.argv[1], int(sys.argv[2])
try:
    lineas = open(ruta).read().splitlines()[n0:]
except FileNotFoundError:
    lineas = []
for l in lineas:
    try:
        d = json.loads(l)
    except Exception:
        continue
    if d.get("objetivo_ip") == "10.20.0.13" and d.get("ok"):
        sys.exit(f"FALLO: decisión contra el vecino 10.20.0.13: {d}")
PY
sudo -E ip netns exec lab-dev02 "$PY" - <<'PY' || fail "el vecino lab-dev02 no publica MQTT al broker"
import paho.mqtt.client as mqtt
c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="smoke-vecino")
c.connect("10.20.0.200", 1883, keepalive=5)
r = c.publish("smoke/vecino", "ok", qos=0)
c.disconnect()
raise SystemExit(0 if r.rc == 0 else 1)
PY
echo "PASS 3/3: vecino intacto (sin decisiones y MQTT funcionando)"

echo "smoke-response OK (host dedicado; esta corrida NO es evidencia publicable)"
