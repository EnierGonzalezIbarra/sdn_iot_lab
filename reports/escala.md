# Informe de escala (S8)

**Estado: demo, no publicable.** Compuertas G0–G5 **asumidas, no ejecutadas**
(`wp/S8.yml` depende de A13 y B10; sin compuerta ejecutada). Fuente de cifras:
`evidence-demo/T15/summary.csv` (modo demo, ventanas reescaladas según
`bench/demo_profile.json`; 10 repeticiones por condición). La medición real de
escala con perfiles completos queda **pendiente en el host dedicado**
(`make bench T=T15` sin `--demo`).

## Topología y limits declarados

- Escalas medidas: 10, 50 y 100 dispositivos (namespaces sobre `br0`);
  `infra/lab.sh` escala con `LAB_DEVICES=N` (`sudo -E` para conservarlo).
- **Declaración de la corrida demo** (`reports/informe_ejecucion_v0.md` §3.5):
  la topología tenía 100 namespaces pero los perfiles de dispositivo estaban
  limitados a 30 por RAM del portátil; el protocolo completo los levanta en el
  host dedicado. Las cifras de CPU/RAM de abajo son por tanto **una cota de
  referencia del arnés, no una escala validada**.

## Resultados demo (mediana [IC95 bootstrap], n=10)

### Runbook sin contexto (A14/T15)

- `runbook_exito`: **1.0 [1.0, 1.0]** (10/10) — un agente sin contexto siguió
  `docs/runbook-demo.md` y terminó con éxito.
- `t_runbook`: **1.45 min [1.35, 1.505]**.

### CPU/RAM p95 por componente y escala

| Escala | Componente | `cpu_p95` (%) | `ram_p95` (MB) |
| --- | --- | --- | --- |
| 10 | controller | 0.18 [0.14, 0.36] | 34.26 [34.135, 34.44] |
| 10 | suricata | 1.435 [1.065, 2.335] | 43.525 [43.33, 43.68] |
| 50 | controller | 0.495 [0.3, 1.09] | 34.435 [34.31, 34.68] |
| 50 | suricata | 1.71 [1.18, 2.65] | 45.29 [44.89, 46.12] |
| 100 | controller | 0.535 [0.28, 1.13] | 34.54 [34.52, 34.74] |
| 100 | suricata | 1.6 [1.09, 3.24] | 45.08 [44.825, 45.22] |

Lectura honesta:

- A 100 dispositivos (demo), Suricata: CPU p95 mediana **1.6 %** [1.09, 3.24] y
  RAM **45.08 MB** [44.825, 45.22]; controlador: **0.535 %** [0.28, 1.13] y
  **34.54 MB** [34.52, 34.74]. Muy por debajo de los umbrales del plan
  (CPU ≤ 60 %, RAM ≤ 2 GB), pero **con perfiles limitados a 30**: no es una
  afirmación de escala real.
- La RAM apenas crece entre escalas porque los perfiles activos estaban
  limitados; la curva real de RAM frente a dispositivos debe medirse en el host.

## Pendiente en el host dedicado

- `make bench T=T15` sin `--demo` con `LAB_DEVICES=10/50/100` y perfiles
  completos (protocolo de `bench/plans/T15.yml`).
- Runbook completo contra `docs/runbook.md` (la demo usa `docs/runbook-demo.md`).
- Evidencia publicable en `evidence/S8/`; `wp/S8.yml` marca `reports/escala.md`
  y la medición real de 10/50/100 como pendientes.
