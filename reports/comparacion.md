# Comparación de escenarios S1–S6 (C8)

**Estado: demo, no publicable.** Compuertas G0–G5 **asumidas, no ejecutadas**
(`wp/C8.yml` depende de G3 asumida, C4, C7, A13, B8). Fuente de cifras:
`evidence-demo/T13/summary.csv` (modo demo, ventanas reescaladas según
`bench/demo_profile.json`; 10 repeticiones; el arnés baraja el orden de los 6
escenarios y la fase benigna corre primero, `bench/plans/T13.yml`). Las 10
repeticiones por escenario con ventanas reales requieren el host dedicado.

## Definición de escenarios (fuente: `bench/tests/T13.py:17-22`)

| Escenario | Ataque | Variante |
| --- | --- | --- |
| S1 | escaneo | default |
| S2 | mqtt_flood | default |
| S3 | slowloris | default |
| S4 | escaneo | lenta |
| S5 | mqtt_flood | reducida |
| S6 | slowloris | reducida |

## Resultados demo (mediana [IC95 bootstrap], n=10)

| Métrica | Mediana | IC95 | Criterio del plan | ¿Cumple en demo? |
| --- | --- | --- | --- | --- |
| `fp_por_hora` (1/h) | **0.0** | [0.0, 0.0] | mediana ≤ 1 (propuesto) | sí |
| `solapamiento_division` (conteo) | **0.0** | [0.0, 0.0] | 0 en 10/10 (condición dura) | sí |
| `recall_escenario` S1 | **1.0** | [1.0, 1.0] | mediana ≥ 0,90 (propuesto) | sí |
| `recall_escenario` S2 | **0.5** | [0.0, 1.0] | ≥ 0,90 | **no** |
| `recall_escenario` S3 | **0.0** | [0.0, 0.5] | ≥ 0,90 | **no** |
| `recall_escenario` S4 | **1.0** | [1.0, 1.0] | ≥ 0,90 | sí |
| `recall_escenario` S5 | **0.0** | [0.0, 0.0] | ≥ 0,90 | **no** (ver abajo) |
| `recall_escenario` S6 | **0.0** | [0.0, 0.0] | ≥ 0,90 | **no** (ver abajo) |

## Lectura honesta

- **S5/S6 con recall 0.0 es un resultado esperado, no un defecto**: son las
  variantes *reducidas* del catálogo, que en el perfil demo quedan por debajo
  del umbral de detección (desviación declarada nº 7 en
  `reports/informe_ejecucion_v0.md` §3). Se informa el cero en vez de ocultarlo;
  el criterio ≥ 0,90 no se cumple en la demo y así queda registrado.
- **S2 (0.5 [0.0, 1.0]) y S3 (0.0 [0.0, 0.5])** tampoco alcanzan el criterio
  propuesto en la demo: IC amplios con n=10 y ventanas reescaladas. Son
  candidatos naturales a re-medición en el host con ventanas completas.
- **S1/S4 (escaneo default y lenta) con 1.0 [1.0, 1.0]**: el escaneo del
  catálogo es el escenario mejor cubierto por las reglas demo.
- La fase benigna da `fp_por_hora` 0.0 [0.0, 0.0] (criterio ≤ 1/h cumplido en
  demo) y `solapamiento_division` 0.0 [0.0, 0.0] (condición dura cumplida:
  ninguna corrida aparece en dos particiones).

## Pendiente en el host dedicado

- `make bench T=T13` sin `--demo` (fase benigna 1 h + 6 escenarios × 5 min por
  repetición; ~1,5 h por repetición, ventanas nocturnas según
  `bench/plans/T13.yml`).
- Cuadernos S1..S6 (`notebooks/`) con las cifras del host; hoy
  `notebooks/S1_S6.ipynb` reproduce la división por captura del fixture
  sintético (recall S1 1.0, S2 0.5, S3 0.0, S4 1.0, S5 0.0, S6 0.0 —
  `runs/notebooks/S1_S6.json`, estado demo).
- Evidencia publicable en `evidence/C8/`; `wp/C8.yml` marca
  `reports/comparacion.md` y los cuadernos S1..S6 como pendientes.
