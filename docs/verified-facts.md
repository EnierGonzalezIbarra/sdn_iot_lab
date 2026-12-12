# Hechos verificados y pendientes

**Estado: demo, no publicable.** Las compuertas humanas G0–G5 están **asumidas,
no ejecutadas**. Este documento separa dos clases de hechos:

- **A. Hechos arquitectónicos visibles en el código**: comprobables leyendo la
  fuente del repositorio (se cita `archivo:línea`). No requieren host.
- **B. Hechos externos**: requieren el host dedicado (Linux + OVS + Docker).
  Todos marcados **PENDIENTE**, con el comando exacto que los probará. Ninguna
  fila de esta tabla se ha ejecutado en el entorno de desarrollo.

Las versiones instaladas en la corrida demo quedan registradas en
`evidence-demo/*/env.json` y `versions.lock`; eso **no** verifica el host
dedicado.

## A. Hechos arquitectónicos (comprobados en fuente)

| Hecho | Evidencia en código |
| --- | --- |
| `br0` se configura en OpenFlow13 | `infra/lab.sh:45` (`ovsc set bridge br0 protocols=OpenFlow13 other_config:disable-in-band=true`) |
| `fail_mode=secure` es intencional: la tabla de flujos sobrevive a la caída del controlador | `infra/lab.sh:47-48` (comentario + `ovsc set Bridge br0 fail_mode=secure`) |
| El puerto espejo `mirhost` alimenta a Suricata (mirror OVS del bridge) | `infra/lab.sh:118-126` (`mirror_on`), montaje de logs en `infra/docker-compose.yml:51-52` |
| Suricata corre en el perfil `ids` de compose (imagen `jasonish/suricata:latest`) | `infra/docker-compose.yml:44-52` |
| Regla ufw `sdn-lab-v0` abre el tráfico del lab (INPUT DROP del host) | `infra/lab.sh:40-42` |
| Los namespaces del lab no tienen ruta por defecto (lo verifica `egress_check`) | `infra/lab.sh:203-215` (`egress_check`: FUGA si hay ruta default o si `atk` alcanza 1.1.1.1) |
| La guarda de ataques limita objetivo a `10.20.0.0/24` y tasa a 5000 pps | `attacks/run.py:8-9` (`RANGO_LAB`, `TASA_MAX_PPS`), `:16-25` (`validar_objetivo` aborta), `:28-32` (`validar_tasa` limita) |
| Toda ejecución de ataque deja ground truth (`ts_inicio`, `ts_fin`, `ataque`, `variante`, `objetivo_ip`) | `attacks/run.py:36-47` (`fila_ground_truth`, `guardar_gt`) |
| Interruptor general: `make panic` baja contenedores, dispositivos, ataques y la interfaz espejo | `infra/lab.sh:225-233` (`panic`), `Makefile:33-34` |
| Contrato de dispositivos: MAC `02:00:00:00:00:<último octeto IP en hex>`, IPs en `10.20.0.0/24`; atacante = `10.20.0.66` | `contracts/devices.yml:5-7`, `tools/test_contracts.py:29-31` |
| El controlador arranca os-ken por `AppManager.run_apps` (sin CLI) | `controller/run.py:1-6`, `controller/Dockerfile:2-5` |

## B. Hechos externos (PENDIENTE en host dedicado)

Cada fila indica el comando exacto que la verificará. Salida esperada = lo que
el hecho afirma. **Ninguna se ha ejecutado aquí.**

| # | Hecho externo | Comando exacto en el host | Salida esperada | Estado |
| --- | --- | --- | --- | --- |
| 1 | Herramientas del host presentes (Docker, OVS, iperf3, tcpreplay, nmap, tshark, flock, venv) | `make host-check` | `host-check OK` | PENDIENTE |
| 2 | Versión de OVS instalada (env.json demo registró 4.0.0) | `ovs-vsctl --version` | `ovs-vsctl (Open vSwitch) <versión>` | PENDIENTE |
| 3 | OVS soporta meters y cuarentenas por tasa (T07) | `make bench T=T07` y `sudo ovs-ofctl -O OpenFlow13 dump-flows br0` | métricas de T07 dentro de umbrales; regla de mitigación visible en dump-flows | PENDIENTE |
| 4 | `fail_mode=secure` conserva los flujos tras caída del controlador (T14) | `make bench T=T14`; manual: `sudo ovs-ofctl -O OpenFlow13 dump-flows br0` antes y después de `docker compose -f infra/docker-compose.yml stop controller` | misma tabla de flujos antes/después | PENDIENTE |
| 5 | os-ken 5.0 compatible con apps estilo Ryu (`AppManager.run_apps`) | `docker compose -f infra/docker-compose.yml build controller` + `docker compose -f infra/docker-compose.yml up -d controller` + `sudo ovs-vsctl show` + `docker compose -f infra/docker-compose.yml exec controller pip show os-ken` | `is_connected: true`; os-ken 5.x instalado | PENDIENTE |
| 6 | Suricata sobre espejo OVS detecta y registra | `sudo infra/lab.sh mirror-on` + `docker compose -f infra/docker-compose.yml --profile ids up -d suricata` + `docker exec sdn-suricata suricata -V` + `bash tools/smoke_lab.sh` | `smoke-lab OK`; alerta de escaneo en `runs/lab/suricata/eve.json` | PENDIENTE |
| 7 | Reloj sincronizado (las mediciones lo suponen) | `make clock` | sincronía confirmada | PENDIENTE |
| 8 | Aislamiento de egreso en corridas reales | `sudo -E infra/lab.sh egress-check` (`make verify-egress`) | `egress OK: laboratorio aislado` | PENDIENTE |
| 9 | CICIoT2023: licencia y registro personal en unb.ca | Sin comando: registro manual en <https://www.unb.ca/cic/research/datasets/ciot2023.html> y lectura de la licencia | descarga autorizada por G0 | PENDIENTE (no descargado; detenido por instrucción del usuario) |
| 10 | IoT-23: licencia CC BY 4.0 y tarball oficial "small" de CTU | Verificación manual en <https://www.stratosphereips.org/datasets-iot23>; tras terminar la descarga en `data/iot23/`: `sha256sum data/iot23/iot_23_datasets_small.tar.gz` | licencia CC BY 4.0; SHA-256 final registrado por el coordinador | PENDIENTE (descarga iniciada 2026-12-12, puede seguir en curso; no hashear archivo parcial) |
| 11 | Contención: ninguna corrida salió de `10.20.0.0/24` | Revisión de `runs/lab/ground_truth.jsonl` y `logs/agents/*.log` en el host | todo `objetivo_ip` dentro del rango | PENDIENTE (ver `reports/security-review.md`) |
| 12 | Reproducibilidad desde clon limpio (V1) | Clon nuevo → `python3 -m venv .venv && .venv/bin/pip install scapy paho-mqtt numpy pyyaml` → `make test-contracts` → `bash tools/smoke_lab.sh` → `make bench T=T00` → `make check-prereg` + `make check-evidence` | mismos pasos en verde con semilla 20261120 | PENDIENTE (ver `reports/audit.md`) |

## Registro

- Las salidas reales se pegarán aquí **en el host**, con fecha y comando, antes
  de marcar cualquier fila como verificada.
- Fuente del registro de pendientes: `reports/pending-external-machine.md`
  (§2 Verificación de hechos externos).
