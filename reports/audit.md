# Auditoría de reproducibilidad (V1)

**Estado: demo, no publicable.** Compuertas G0–G5 **asumidas, no ejecutadas**
(`wp/V1.yml` depende de G4 asumida). Esta auditoría es una **lista de
comprobación pendiente**: la reejecución desde clon limpio en el host dedicado
aún no se ha hecho. Las únicas líneas ya ejecutadas son las de desarrollo
(entorno actual, sin lab), marcadas como tales.

Fuente del checklist: `wp/V1.yml`, `docs/runbook-demo.md`,
`reports/pending-external-machine.md` §4, `bench/plans/CHANGES/01.md`.

## Checklist de clon limpio

### Ya ejecutado en el entorno de desarrollo (sin lab; no equivale a auditoría)

- [x] `make test-contracts` → `ejemplos OK: 5 esquemas draft-07 validados` /
      `contratos OK: 100 dispositivos, MAC↔IP coherentes` (exit 0).
- [x] `make verify WP=V1` → `verify V1: fuente OK; verificacion en host
      PENDIENTE` (exit 0; solo comprobación de fuente).
- [x] `make check-prereg` → `check-prereg OK: 30 avisos documentados en
      bench/plans/CHANGES/; planes congelados y hashes verificados` (exit 0).
      Los 30 AVISOs son esperados: los planes se re-congelaron el 2026-12-12
      tras el refactor de rutas y `evidence-demo/` conserva sus hashes
      originales (`bench/plans/CHANGES/01.md`).
- [x] `make check-evidence` → `check-evidence OK` (exit 0).
- [x] `.venv/bin/python -B notebooks/run_notebooks.py --all` → `resumen: 5
      ejecutados, 0 fallidos` (salida en `runs/notebooks/`, gitignored; semilla
      maestra 20261120).
- [x] `.venv/bin/python -B paper/check_numbers.py` → `check_numbers OK: 0
      tokens numericos, todos trazados a paper/numbers.json` (exit 0; el
      manifiesto está vacío a propósito: no hay corrida publicable).

### PENDIENTE en el host dedicado (ninguna ejecutada aquí)

- [ ] Clon limpio del repo en el host; `python3 -m venv .venv &&
      .venv/bin/pip install scapy paho-mqtt numpy pyyaml`.
- [ ] `make test-contracts` en el clon limpio → mismo resultado verde.
- [ ] `make host-check` → `host-check OK` (Docker, OVS, iperf3, tcpreplay,
      nmap, tshark, flock, venv).
- [ ] `docker compose -f infra/docker-compose.yml build controller`.
- [ ] `sudo infra/lab.sh reset` + `sudo infra/lab.sh mirror-on` +
      `sudo -E infra/lab.sh egress-check` → `egress OK: laboratorio aislado`.
- [ ] `bash tools/smoke_lab.sh` → `smoke-lab OK` (device→broker sí,
      device→device bloqueado, escaneo del catálogo alerta en
      `runs/lab/suricata/eve.json`).
- [ ] `make bench T=T00` (10 repeticiones; medición, no solo fuente).
- [ ] Reejecutar cuadernos desde clon limpio con la misma semilla:
      `.venv/bin/python -B notebooks/run_notebooks.py --all` y
      `.venv/bin/python -B paper/check_numbers.py`.
- [ ] `make check-prereg` + `make check-evidence` en verde tras las corridas.
- [ ] T01: confirmar restos=0 tras la corrección de `lab.sh down()` (pendiente
      desde `reports/informe_ejecucion_v0.md` §4).
- [ ] A14: un agente sin contexto sigue `docs/runbook.md` y reproduce el
      resultado (T15 demo usa `docs/runbook-demo.md`).

## Criterio de cierre de V1

V1 solo se da por cerrada cuando, desde un clon limpio en el host, todos los
pasos de arriba terminan en verde con la semilla maestra 20261120 y los
artefactos (`env.json`, `manifest.sha256`, `summary.csv`) pasan
`check-prereg`/`check-evidence`. El formato de referencia de los artefactos es
el de `evidence-demo/T*/summary.csv` (p. ej. `evidence-demo/T00/summary.csv`),
que `make check-evidence` valida; la versión publicable debe vivir en
`evidence/<tarea>/` tras corridas reales. Hasta entonces: **PENDIENTE**.

- Fuente de la tarea: `wp/V1.yml` (compuertas de fuente `verify/X1.sh`,
  `verify/X2.sh` y runbook ya existen; `reports/audit.md` y la reejecución real
  quedaban marcadas "pendiente" en la tarjeta).
- No se afirma evidencia generada: `evidence/V1/` pendiente.
