# Informe del plano de control (S7)

**Estado: demo, no publicable.** Compuertas G0–G5 **asumidas, no ejecutadas**
(`wp/S7.yml` depende de A12 y G3 asumida). Fuente de cifras:
`evidence-demo/T14/summary.csv` (modo demo, ventanas reescaladas según
`bench/demo_profile.json`; 10 repeticiones por escenario, fallos conservados).
Las cifras de host dedicado quedan **pendientes** (`make bench T=T14` sin
`--demo`).

## Escenarios medidos (T14)

Tres fallos del plano de control con cuarentena vigente previa y perfil benigno
activo (`bench/plans/T14.yml`): `caida_proceso` (docker stop 60 s),
`latencia_alta` (netem 500 ms en el enlace del controlador) y `reinicio`
(stop + start con la misma imagen).

## Resultados demo (mediana [IC95 bootstrap], n=10 por escenario)

| Métrica | caida_proceso | latencia_alta | reinicio |
| --- | --- | --- | --- |
| `reglas_persisten` (bool) | **1.0 [1.0, 1.0]** | **1.0 [1.0, 1.0]** | **1.0 [1.0, 1.0]** |
| `t_recuperacion_deteccion` (s) | 7.2405 [-1.0, 7.31] | -1.0 [-1.0, 7.224] | -1.0 [-1.0, -1.0] |
| `t_sin_deteccion` (s) | 8.0 [8.0, 8.0] | 4.0 [4.0, 4.0] | 8.0 [8.0, 8.0] |
| `perdida_benigna` (%) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |

Lectura honesta:

- **H1 (cuarentenas sobreviven al fallo): cumplida en demo** — `reglas_persisten`
  1.0 en los 3 escenarios (10/10), consecuencia de `fail_mode=secure`
  (`infra/lab.sh:47-48`).
- **`t_recuperacion_deteccion`: el valor -1.0 es centinela**, no una medición:
  `bench/tests/T14.py:59-66` fija `t_rec = -1.0` y solo lo sobrescribe si
  aparece una regla nueva dentro de la ventana de 30 s. En `reinicio` la
  mediana es -1.0 con IC [-1.0, -1.0] (ninguna repetición recuperó dentro de
  30 s); en `latencia_alta` también (-1.0, con alguna recuperación hasta
  7.224 s); en `caida_proceso` la mediana medida es 7.2405 s pero el IC incluye
  -1.0 (parte de las repeticiones no recuperó). **H2 (recuperación ≤ 30 s tras
  reinicio) NO se cumple en la demo**: se informa como resultado negativo.
- **H3 (pérdida benigna ≤ 1 %): cumplida en demo** — 0.0 % en los 3 escenarios.
- `t_sin_deteccion` se informa con su IC como consecuencia esperada del fallo,
  no como defecto (`bench/plans/T14.yml`, criterio 4). En `latencia_alta` se
  define como mitad de la ventana de fallo (`bench/tests/T14.py:72`).

## Mecanismo verificado en fuente

- `fail_mode=secure` en `br0`: la tabla de flujos sobrevive a la caída del
  controlador (`infra/lab.sh:47-48`, comentario explícito de que el modo por
  defecto la purga).
- La cuarentena previa se instala como regla con cookie de cuarentena y se
  compara en `dump-flows` justo antes y justo después del fallo
  (`bench/tests/T14.py`, `_hay_cuarentena` / `_reglas_para`).

## Pendiente en el host dedicado

- `make bench T=T14` sin `--demo` (ventanas completas de `bench/plans/T14.yml`;
  ~35 min por repetición × 10).
- Verificación de H2 con ventanas reales y análisis Friedman/Holm declarado en
  el plan.
- Evidencia publicable en `evidence/S7/` (9 archivos del esquema); `wp/S7.yml`
  marca `reports/controlplane.md` y las 10 repeticiones como pendientes.
