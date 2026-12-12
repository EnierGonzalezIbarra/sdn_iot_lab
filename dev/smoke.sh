#!/usr/bin/env bash
# [HOST-ONLY] Humo del mini-laboratorio dev/ (tarea C0): MQTT pub/sub, DNS
# resolve, HTTP GET y escaneo del catálogo → alerta en
# dev/logs/suricata/eve.json. Solo necesita Docker (ni OVS ni namespaces).
# Cada paso imprime una línea [HOST-ONLY]. No levanta el laboratorio real
# (infra/docker-compose.yml): dev/ usa la misma subred, así que NO ejecutar
# ambos a la vez (ver cabecera de dev/docker-compose.yml).
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE="docker compose -f $ROOT/dev/docker-compose.yml"
PY="$ROOT/.venv/bin/python"
[ -x "$PY" ] || PY=python3
NET="sdn-lab-dev_devnet"   # nombre de red del proyecto dev/docker-compose.yml
fail=0

echo "[HOST-ONLY] dev smoke: arrancando servicios (mqtt, httpd, dns, device, suricata)"
$COMPOSE up -d >/dev/null 2>&1 || { echo "FALLO: docker compose up"; exit 1; }
$COMPOSE --profile ids up -d suricata >/dev/null 2>&1 || true

echo "[HOST-ONLY] dev smoke [1/4]: MQTT pub/sub por 10.20.0.200:1883"
$PY - <<'PY' || fail=1
import sys, time
try:
    import paho.mqtt.client as mqtt
except ImportError:
    print("FALLO: paho-mqtt no disponible (.venv)")
    sys.exit(1)
recibido = []
c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="smoke-dev",
                protocol=mqtt.MQTTv311)
c.on_connect = lambda cl, u, f, rc, p: cl.subscribe("smoke/dev", qos=0)
c.on_message = lambda cl, u, m: recibido.append(m.payload)
try:
    c.connect("10.20.0.200", 1883, keepalive=5)
    c.loop_start()
    time.sleep(1.5)
    c.publish("smoke/dev", b"hola-dev", qos=0)
    time.sleep(2)
finally:
    c.loop_stop()
    c.disconnect()
if recibido != [b"hola-dev"]:
    print(f"FALLO: round-trip MQTT pub/sub falló (recibido: {recibido})")
    sys.exit(1)
print("OK: MQTT pub/sub round-trip")
PY

echo "[HOST-ONLY] dev smoke [2/4]: DNS resolve (CoreDNS 10.20.0.202)"
if docker network inspect "$NET" >/dev/null 2>&1; then
  ip=$(docker run --rm --network "$NET" --dns 10.20.0.202 python:3.12-slim \
       python3 -c "import socket; print(socket.gethostbyname('mqtt.dev'))" 2>/dev/null)
  if [ "$ip" = "10.20.0.200" ]; then
    echo "OK: mqtt.dev → 10.20.0.200"
  else
    echo "FALLO: DNS no resolvió mqtt.dev a 10.20.0.200 (obtenido: ${ip:-nada})"
    fail=1
  fi
else
  echo "FALLO: red $NET no existe (¿está arriba dev/docker-compose.yml?)"
  fail=1
fi

echo "[HOST-ONLY] dev smoke [3/4]: HTTP GET http://10.20.0.201:8080/download.bin"
st=$($COMPOSE exec -T httpd python3 -c \
  "import urllib.request as u; print(u.urlopen('http://10.20.0.201:8080/download.bin', timeout=5).status)" \
  2>/dev/null)
if [ "$st" = "200" ]; then
  echo "OK: HTTP 200"
else
  echo "FALLO: HTTP GET (estado: ${st:-ninguno})"
  fail=1
fi

echo "[HOST-ONLY] dev smoke [4/4]: escaneo del catálogo → alerta en eve.json"
# El escaneo apunta a la IP de Suricata (10.20.0.203): en un bridge Docker un
# tercer contenedor solo ve el tráfico dirigido a él; el espejo OVS del
# laboratorio real (Mirror select_all=true) no tiene esa limitación.
$COMPOSE --profile tools run --rm attacker \
  --objetivo 10.20.0.203 --puertos 80 --duracion 10 --timeout 0.1 >/dev/null 2>&1 || true
# detection_filter sid:1000001: 15 SYN por fuente cada 5 s; se espera la alerta.
for _ in $(seq 1 12); do
  grep -q '"SCAN SYN' "$ROOT/dev/logs/suricata/eve.json" 2>/dev/null && break
  sleep 5
done
if grep -q '"SCAN SYN' "$ROOT/dev/logs/suricata/eve.json" 2>/dev/null; then
  echo "OK: alerta de escaneo en dev/logs/suricata/eve.json"
else
  echo "FALLO: sin alerta SCAN en dev/logs/suricata/eve.json (¿perfil ids arriba?)"
  fail=1
fi

if [ "$fail" -eq 0 ]; then
  echo "dev smoke OK"
else
  echo "dev smoke FALLO"
  exit 1
fi
