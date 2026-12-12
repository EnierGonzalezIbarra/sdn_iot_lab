# Cuadernos (`notebooks/`)

Cuadernos Jupyter reales (nbformat 4, **sin salidas guardadas**) que producen las
cifras del artículo. Ninguno contiene números escritos a mano: leen los CSV de
`evidence-demo/` o el fixture sintetico congelado, y calculan medianas e IC95 con
semilla fija `20261120`.

| Cuaderno |Qué hace | Entrada |
| --- | --- | --- |
| `01_train.ipynb` | Ejecuta `ml/train.py` (10 semillas) sobre el fixture y registra macro-F1, recall, FPR y latencia | `data/lab_v0/dataset.csv` |
| `E1_E2.ipynb` | E1: FP/hora con IC95 bootstrap; E2: division train/val/test y solapamiento | `evidence-demo/T13/summary.csv`, `results.csv` |
| `E3_dia_cero.ipynb` | Dia cero: clase `slowloris` fuera del entrenamiento; **FPR junto al recall** | `data/lab_v0/dataset.csv` |
| `E6_E7.ipynb` | 5 niveles de carga y 4 timeouts del perfil **completo**; los niveles sin medicion quedan `pendiente de corrida real` | `bench/demo_profile.json`, `evidence-demo/T11/summary.csv` |
| `S1_S6.ipynb` | Seis escenarios, configuracion de 10 repeticiones y tasas con bootstrap | `bench/plans/T13.yml`, `evidence-demo/T13/*.csv` |

## Ejecucion

```bash
python3 notebooks/run_notebooks.py notebooks/E1_E2.ipynb   # uno
python3 notebooks/run_notebooks.py --all                  # todos
```

El runner es solo stdlib: extrae las celdas `code` del JSON, las ejecuta en orden
con `cwd` en la raiz del repositorio y la semilla fija, y escribe en
`runs/notebooks/`:

- `<nombre>.json`: diccionario `SALIDA` con metricas, semilla y rutas de origen.
- `<nombre>.csv`: filas `FILAS` (una por semilla, clase o condicion).
- `<nombre>.status.json`: `ok` o `fallo` con el error. Si un cuaderno falla, los
  demas siguen y el proceso termina con codigo 1.

Convencion para los cuadernos: definir `SALIDA` y `FILAS` como diccionario/lista
serializables. `ROOT`, `OUT` y `SEMILLA` los inyecta el runner; en Jupyter se
infieren solos.

## Ejecucion publicable

Las cifras de arriba son **demo, no publicables**: ventanas reescaladas, fixture
sintetico y perfiles de dispositivo limitados. La ejecucion publicable exige el
host dedicado, el perfil completo (sin `--demo`), datos congelados tras G0 y
cuadernos ejecutados por script con la misma semilla. No se han ejecutado aqui
comandos de laboratorio, Docker, OVS ni namespaces, y no se ha descargado ningun
dataset. Las compuertas G0-G5 se tratan como **asumidas, no ejecutadas**;
G4/G5 no estan aprobadas.
