# Mini-laboratorio dev/ (tareas C0/C1-lite)

Alternativa al laboratorio real para desarrollarlo **solo con Docker**: ni OVS
ni namespaces. Usa los mismos puertos y la misma subred (`devnet` =
10.20.0.0/24) que `infra/docker-compose.yml`, así que **no levantar ambos a la
vez**.

## Componentes

| servicio | IP | qué es |
| --- | --- | --- |
| mqtt | 10.20.0.200 | `eclipse-mosquitto:2` con `services/mosquitto.conf` (1883/8883) |
| httpd | 10.20.0.201 | `python:3.12-slim` sirviendo `services/www` (:8080) |
| dns | 10.20.0.202 | CoreDNS solo local (`dev/Corefile`: mqtt.dev, http.dev, dns.dev) |
| device | — | `dev/device_sim.py`: MQTT + HTTP periódicos (equivalente mínimo de `devices/device.py`) |
| suricata | 10.20.0.203 | perfil `ids`, reglas de `sensor/rules/local.rules`, logs en `dev/logs/suricata/` |
| attacker | — | perfil `tools`, `dev/attacker_sim.py`: escaneo del catálogo solo con la stdlib |
| tools / nmap | — | perfil `tools`: busybox y nmap para diagnóstico |

## Uso

```bash
docker compose -f dev/docker-compose.yml up -d                    # servicios base
docker compose -f dev/docker-compose.yml --profile ids up -d suricata
bash dev/smoke.sh        # [HOST-ONLY]: MQTT pub/sub, DNS, HTTP, escaneo → alerta
docker compose -f dev/docker-compose.yml down
```

`dev/smoke.sh` termina con `dev smoke OK` o `dev smoke FALLO` (salida ≠ 0).
Limitación conocida del paso de alerta: en un bridge Docker, Suricata solo ve
el tráfico dirigido a su propia IP, por eso el escaneo apunta a 10.20.0.203;
el laboratorio real usa el espejo OVS (`sudo infra/lab.sh mirror-on`) sin esa
limitación.

## Relación con el laboratorio real

- El humo del laboratorio real (namespaces + OVS) es `bash tools/smoke_lab.sh`
  (`smoke-lab OK`), no este script.
- `docker-compose.dev.yml` (raíz del repo) es el equivalente v0 de la imagen
  `ids-sensor:<sha>` planeada (B7): sensor construido de `sensor/Dockerfile`
  con `NET_RAW`/`NET_ADMIN`, sin `privileged`.
- Dispositivos y ataques reales: `devices/device.py` y `attacks/` (ver
  `attacks/catalog.md`).
