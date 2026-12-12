# Pendiente exclusivo de otra máquina (host dedicado)

Este archivo es el registro acordado con el usuario: todo lo que **no se puede ejecutar ni verificar en el entorno de desarrollo actual** (contenedor sin OVS, sin `NET_ADMIN`, sin módulos del kernel) y debe hacerse en un host Linux dedicado con Docker, Open vSwitch, KVM y herramientas de red.

Estado: **pendiente**. Ninguna de estas líneas se ha ejecutado aquí. No se ha fabricado evidencia: `evidence/` debe generarse solo con corridas reales en el host.

## 0. Human gates (asumidas por esta sesión, deben confirmarse por escrito)

- [ ] G0: aprobar contratos y host; confirmar licencias de CICIoT2023 e IoT-23.
- [ ] G1: elegir plataforma (la v0 usa namespaces + OVS en host; alternativa containerlab+KVM) y controlador (os-ken 5.0); revisar guarda de ataques y umbrales.
- [ ] G2: autorizar o rechazar malware real (**por defecto rechazado**; no habilitar sin firma en `approvals/malware.yml`) y autorizar recolección del dataset propio.
- [ ] G3: revisar de principio a fin el registro de decisiones de una inundación MQTT (`make smoke-response` primero, target pendiente de ejecutar en host).
- [ ] G4: revisar resultados y congelar datos/modelos con hash antes de redactar.
- [ ] G5: aprobar artículo y entrega con V1/V2 sin hallazgos abiertos.

## 1. Aprovisionamiento y arranque del laboratorio

- [ ] Instalar Docker, Open vSwitch (módulo `openvswitch`), `iperf3`, `tcpreplay`, `nmap`, `tshark`, `flock`, ufw y Python 3.14 con venv (`scapy paho-mqtt numpy pyyaml pandas jsonschema pytest`).
- [ ] `make host-check` → debe imprimir `host-check OK` (y comprobar OVS/KVM; la versión v0 solo comprueba herramientas).
- [ ] `docker compose -f infra/docker-compose.yml build controller` (os-ken 5.0).
- [ ] `sudo infra/lab.sh reset`, `sudo infra/lab.sh mirror-on`, `sudo -E infra/lab.sh egress-check`.
- [ ] `bash tools/smoke_lab.sh` → `smoke-lab OK` (ping al broker, microsegmentación, alerta de escaneo en `eve.json`).
- [ ] `sudo infra/lab.sh status` → `is_connected: true`.
- [ ] `make verify-egress` y `make panic` (interruptor) probados en el host.

## 2. Verificación de hechos externos

- [ ] os-ken 5.0 compatible con aplicaciones estilo Ryu: `AppManager.run_apps` y ejemplo OF1.3.
- [ ] OVS soporta meters (T07 `tasa`) y `fail_mode=secure` conserva flujos (T14).
- [ ] Suricata sobre espejo OVS: pérdida medida y reglas con hash estable tras reinicio.
- [ ] CICIoT2023 e IoT-23: licencias y SHA-256/tamaños congelados (`versions.lock`, `data/README.md`).
- [ ] Registrar salidas reales en `docs/verified-facts.md`.

## 3. Corridas publicables (solo en host, sin `--demo`)

Cada una: 10 repeticiones válidas por condición, `reset-lab` por repetición, lease exclusivo, semilla 20261120, fallos conservados, `env.json` con commit real, `summary.csv` por script, `manifest.sha256`, y `check-prereg`/`check-evidence` en verde. Las ventanas completas están en `bench/plans/T00..T15.yml` y `bench/demo_profile.json`.

- [ ] `make bench T=T00 … T=T15` (las 16 pruebas del catálogo; T11/T12/T13 requieren ventanas nocturnas de 1–3 h por repetición; suite completa medida antes en ~6 h).
- [ ] T01: confirmar restos=0 tras la corrección de `lab.sh down()` (pendiente desde el informe v0).
- [ ] T02/T03/T04/T05/T06/T07/T08: plano de datos y servicios reales.
- [ ] T09/T10: reejecutar con datos reales congelados en G0 (ahora sintéticos).
- [ ] T11/T12/T13: estabilidad de 1 h (B7 en T11, C1 en T12) y escenarios S1–S6.
- [ ] T14/T15: fallo del plano de control y escala 10/50/100 con perfiles activos reales (la v0 limita perfiles a 30 por RAM).

## 4. Entregables que requieren esas corridas

- [ ] Poblar `evidence/<tarea>/` con el esquema completo de 9 archivos (no `evidence-demo/`, que no es publicable).
- [ ] `reports/controlplane.md`, `reports/escala.md`, `reports/feature_validation.md`, `reports/latency.md`, `reports/comparacion.md`, `reports/audit.md`, `reports/security-review.md` con cifras trazadas a `summary.csv`.
- [ ] Ejecutar los cuadernos en `notebooks/` desde `runs/` con semilla fija; verificar `paper/check_numbers.py`.
- [ ] CONTENTACIÓN: confirmar que ninguna corrida salió de `10.20.0.0/24`; revisar `logs/agents/*.log`; V2 sin hallazgos.
- [ ] V1: desde un clon limpio, reejecutar cuadernos y `make smoke` con la misma semilla.
- [ ] A14: agente sin contexto sigue `docs/runbook.md` y reproduce el resultado (la prueba T15 usa `docs/runbook-demo.md`).

## 5. Datos, malware y artículo

- [ ] Descargar y congelar CICIoT2023/IoT-23 si G0 confirma licencias; actualizar `data/README.md`, `data/lab_v1/`, `DATASHEET.md` y reentrenar.
- [ ] Malware real: permanece desactivado. Solo con `approvals/malware.yml` firmado, máquina aparte con instantánea y G2; `attacks/malware/replay.py` solo usa PCAP congelado autorizado.
- [ ] C9b: redactar artículo en Word con figuras generadas desde los cuadernos; G4/G5.

## 6. Nota sobre evidencia histórica

`evidence-demo/` conserva sus hashes originales; el cambio de rutas relative al clon se registró en `bench/plans/CHANGES/01.md`. Por eso `make check-prereg` marca los scripts demo anteriores como modificados hasta que se regeneren en el host. No se han alterado `manifest.sha256` ni CSV históricos.
