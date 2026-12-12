# Inferencia y latencia (B5)

**Estado: demo, no publicable.** Compuertas G0–G5 **asumidas, no ejecutadas**
(`wp/B5.yml`: "la latencia p95 se mide en host"). Fuente de cifras:
`evidence-demo/T10/summary.csv` (modo demo, ventanas reescaladas según
`bench/demo_profile.json`; n=100 por métrica). El modelo entrenado es el softmax
numpy de `ml/train.py` sobre el fixture sintético congelado (`DATASHEET.md`);
el cuaderno `notebooks/01_train.ipynb` lo reentrena con semilla maestra 20261120.

## Latencia de inferencia (mediana [IC95 bootstrap], n=100)

| Tamaño de lote | `lat_p95` (ms) | IC95 |
| --- | --- | --- |
| 1 | **0.045** | [0.0405, 0.047] |
| 100 | **0.066** | [0.0625, 0.0685] |
| 1000 | **0.191** | [0.187, 0.198] |

Lectura honesta:

- La latencia crece con el lote pero se mantiene sub-milisegunda en los tres
  tamaños; a lote 1000 la mediana es 0.191 ms [0.187, 0.198].
- Estas cifras son del **arnés demo sobre datos sintéticos**: validan el
  pipeline (`ml/inference.py` carga `.npz` y predice con softmax numpy), no la
  latencia en producción con tráfico real.

## Calidad del modelo en la misma corrida (contexto)

De `evidence-demo/T10/summary.csv` (n=100):

- `macro_f1`: **1.0 [1.0, 1.0]**.
- `fpr`: **0.0 [0.0, 0.0]**.
- `recall_clase` por clase: **1.0 [1.0, 1.0]** para `normal`, `escaneo`,
  `slowloris` y `mqtt_flood`.
- `n_flujos` del dataset: 171.0 [171.0, 171.0].

Estos valores perfectos corresponden al fixture sintético congelado y a la
división por captura; **no** son una expectativa sobre datos reales (ver
limitaciones en `DATASHEET.md` §4, incluido el desequilibrio de `mqtt_flood`,
7 flujos).

## Reproducción en desarrollo

`notebooks/01_train.ipynb` (ejecutado con `notebooks/run_notebooks.py --all`,
salida en `runs/notebooks/01_train.json`) imprime su propia medición de
`lat_p95_ms` con bootstrap interno: {1: 0.022, 100: 0.0375, 1000: 0.1105} ms.
Difiere de la tabla de arriba porque mide con otro arnés (cuaderno vs harness
T10); la fuente de registro de este informe es `evidence-demo/T10/summary.csv`.
El cuaderno marca `estado: demo, no publicable` y compuertas asumidas.

## Pendiente en el host dedicado

- `make bench T=T10` sin `--demo` con el dataset real congelado en G0.
- Latencia en la ruta del sensor (`sensor/` consume EVE; el módulo del sensor
  está marcado pendiente en `wp/B5.yml`).
- Evidencia publicable en `evidence/B5/`; `reports/latency.md` con cifras de
  host queda pendiente hasta esa corrida.
