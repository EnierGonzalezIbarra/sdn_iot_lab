#!/usr/bin/env bash
# [HOST-ONLY] Comprobación de servicios (tarea A5): MQTT plano (:1883), MQTT TLS
# (:8883), DNS, NTP, HTTP (:8080) y honeypot (10.20.0.201). Solo comprueba: no
# modifica servicios, contenedores ni configuración. Sale con código distinto
# de 0 si falla cualquier comprobación obligatoria.
#
# Opcionales: DNS_HOST=<ip> y NTP_HOST=<ip> activan esas sondas (la v0 no
# incluye servicios DNS/NTP; el mini-laboratorio dev/ sí tiene CoreDNS en
# 10.20.0.202).
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
echo "[HOST-ONLY] services-check: MQTT plain/TLS, DNS, NTP, HTTP, honeypot"
SRV=10.20.0.200
HP=10.20.0.201
PY="$ROOT/.venv/bin/python"
[ -x "$PY" ] || PY=python3
fail=0

echo "== MQTT plano $SRV:1883 =="
$PY - "$SRV" <<'PY' || fail=1
import socket, sys
host = sys.argv[1]
try:
    import paho.mqtt.client as mqtt
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="services-check",
                    protocol=mqtt.MQTTv311)
    c.connect(host, 1883, keepalive=5)
    c.disconnect()
    print("OK: CONNACK recibido en :1883")
except ImportError:
    with socket.create_connection((host, 1883), timeout=5):
        pass
    print("OK (parcial): :1883 acepta TCP (paho-mqtt no disponible en este python)")
except Exception as e:
    print(f"FALLO: {e}")
    sys.exit(1)
PY

echo "== MQTT TLS $SRV:8883 =="
$PY - "$SRV" <<'PY' || fail=1
import socket, ssl, sys
host = sys.argv[1]
def _rl(n: int) -> bytes:
    out = bytearray()
    while True:
        b = n % 128
        n //= 128
        if n:
            b |= 0x80
        out.append(b)
        if not n:
            return bytes(out)
cid = b"svcchk"
cuerpo = b"\x00\x04MQTT\x04\x02\x00\x1e" + len(cid).to_bytes(2, "big") + cid
paquete = bytes([0x10]) + _rl(len(cuerpo)) + cuerpo
ctx = ssl._create_unverified_context()  # certificado autofirmado de laboratorio
try:
    with socket.create_connection((host, 8883), timeout=5) as raw:
        with ctx.wrap_socket(raw, server_hostname="sdn-lab-srv") as s:
            s.sendall(paquete)
            if s.recv(4)[:1] != b"\x20":
                raise RuntimeError("CONNACK no recibido sobre TLS")
    print("OK: CONNACK sobre TLS :8883")
except Exception as e:
    print(f"FALLO: {e}")
    sys.exit(1)
PY

echo "== HTTP $SRV:8080/download.bin =="
$PY - "$SRV" <<'PY' || fail=1
import sys, urllib.request
host = sys.argv[1]
try:
    r = urllib.request.urlopen(f"http://{host}:8080/download.bin", timeout=5)
    body = r.read()
    if r.status != 200 or not body:
        raise RuntimeError(f"estado {r.status}, {len(body)} bytes")
    print(f"OK: 200, {len(body)} bytes")
except Exception as e:
    print(f"FALLO: {e}")
    sys.exit(1)
PY

echo "== honeypot $HP (vivacidad) =="
if ping -c1 -W2 "$HP" >/dev/null 2>&1; then
    echo "OK: $HP responde"
else
    echo "FALLO: $HP no responde"
    fail=1
fi
echo "nota: el honeypot v0 no expone puertos de servicio; es el destino de la"
echo "accion 'redireccion' del controlador (controller.py, honeypot_mac)."

echo "== DNS =="
if [ -n "${DNS_HOST:-}" ]; then
    echo "DNS $DNS_HOST:"
    if command -v dig >/dev/null 2>&1; then
        dig "@$DNS_HOST" +short +time=2 +tries=1 sdn-lab.local || { echo "FALLO: DNS"; fail=1; }
    elif command -v nslookup >/dev/null 2>&1; then
        nslookup sdn-lab.local "$DNS_HOST" || { echo "FALLO: DNS"; fail=1; }
    else
        echo "FALLO: ni dig ni nslookup disponibles en el host"
        fail=1
    fi
else
    echo "omitido: la v0 no incluye servicio DNS (el mini-lab dev/ usa CoreDNS en 10.20.0.202)"
    echo "para probarlo: DNS_HOST=<ip> $0"
fi

echo "== NTP =="
if [ -n "${NTP_HOST:-}" ]; then
    echo "NTP $NTP_HOST:"
    $PY - "$NTP_HOST" <<'PY' || fail=1
import socket, sys
host = sys.argv[1]
try:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(5)
    s.sendto(b"\x1b" + b"\x00" * 47, (host, 123))
    data, _ = s.recvfrom(64)
    if (data[0] & 0x07) != 4:  # modo server
        raise RuntimeError("la respuesta no es de un servidor NTP")
    print("OK: respuesta de servidor NTP")
except Exception as e:
    print(f"FALLO: {e}")
    sys.exit(1)
PY
else
    echo "omitido: la v0 no incluye servicio NTP (define NTP_HOST=<ip> para probar)"
fi

if [ "$fail" -eq 0 ]; then
    echo "services-check OK"
else
    echo "services-check FALLO"
    exit 1
fi
