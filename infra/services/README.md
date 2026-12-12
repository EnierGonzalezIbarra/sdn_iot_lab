# Servicios IoT del laboratorio v0 (tarea A5)

Servicios que corren sobre la IP `srv` (`10.20.0.200`, veth `srvhost`→`srvovs`
en `br0`) y el honeypot (`10.20.0.201`, namespace `lab-hp`). Definición viva
en `infra/docker-compose.yml` (contenedores con `network_mode: host`) y
`infra/topology.yml`.

| servicio | puerto | implementación |
| --- | --- | --- |
| MQTT plano | 1883 | `eclipse-mosquitto:2` con `services/mosquitto.conf` |
| MQTT TLS | 8883 | idem, certificado autofirmado de laboratorio (`services/certs`, generado por `services/gen_certs.sh`) |
| HTTP | 8080 | `python:3.12-slim` sirviendo `services/www` (descarga de `download.bin`) |
| iperf3 | 5201 | `networkstatic/iperf3` (`-B 10.20.0.200`) |
| honeypot | — | namespace `lab-hp`; sin puertos de servicio: destino de la acción `redireccion` del controlador |

Credenciales: solo las de laboratorio (`allow_anonymous true` en
`services/mosquitto.conf`); ningún secreto real.

## Comprobación

```bash
bash infra/services/services_check.sh   # [HOST-ONLY]; sale ≠0 si algo falla
```

Sonda MQTT plano (CONNACK con paho si está disponible; si no, aceptación TCP),
MQTT TLS (handshake + CONNACK sobre :8883 con el certificado autofirmado),
HTTP GET a `download.bin`, y vivacidad del honeypot por ping. DNS y NTP se
omite en v0 (no existen como servicio); con `DNS_HOST=`/`NTP_HOST=` fijados se
prueban. El script no modifica nada.

Las mediciones de carga (T04: k6 + paho, QoS 0/1 con y sin TLS) son
[HOST-ONLY] y viven en `bench/tests/T04.py`.
