# Suricata del laboratorio v0 (tarea A6)

## Reglas

- Archivo canónico: `sensor/rules/local.rules` (única copia versionada; el
  contenedor la monta en `/etc/suricata/rules/local.rules`).
- Cuatro reglas, una por señal del catálogo (los `sid` los consume
  `sensor/correlate.py:SIDS`):

| sid | regla | correlación |
| --- | --- | --- |
| 1000001 | `SCAN SYN escaneo de puertos` (15 SYN/fuente/5 s) | `escaneo` |
| 1000002 | `MQTT conexiones masivas` (60 SYN/fuente/5 s a :1883) | `mqtt_flood` |
| 1000003 | `HTTP conexiones masivas` (40 SYN/fuente/5 s a :8080) | `slowloris` |
| 1000004 | `ARP anómalo` (ARP con spa fuera de 10.20.0.0/24) | `arp_anomalo` |

- Hash fijado en `rules.sha256` (formato `sha256sum`, ruta relativa a la raíz
  del repo). Verificación sin cambios: `bash infra/suricata/check_rules.sh`
  ([HOST-ONLY]; sale con 0 si el hash coincide).

## Ejecución

- Contenedor `sdn-suricata` (perfil `ids` de `infra/docker-compose.yml`):
  `suricata -c /etc/suricata/suricata.yaml -S /etc/suricata/rules/local.rules
  -i mirhost --set stats.interval=1`, con `cap_add: [NET_ADMIN, NET_RAW]`.
- Entrada: puerto espejo `mirhost` (OVS `Mirror esp`, `select_all=true`; lo
  levanta `sudo infra/lab.sh mirror-on`).
- Salida: `runs/lab/suricata/eve.json` (montado desde el contenedor); lo lee
  `sensor/eve_feed.py` y lo correlaciona `sensor/sensor.py`.

## Verificación (criterios A6, [HOST-ONLY])

- Un escaneo del catálogo (`attacks/attacks.py --tipo escaneo`) genera alerta
  en `eve.json` (`bash tools/smoke_lab.sh` → `smoke-lab OK`).
- Diferencia de flujos entre espejo y conmutador < 1 % (T05).
- Hash estable tras reiniciar el contenedor: `check_rules.sh` +
  `docker compose -f infra/docker-compose.yml --profile ids restart suricata`.
