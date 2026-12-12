# Etiquetado del dataset v0

**Estado: demo, no publicable.** Dos rutas de etiquetado coexisten en v0:

1. **Fixture sintético congelado** (`data/lab_v0/`): etiquetas del generador
   (ground truth de `data/gen_pcap.py`) + partición determinista por hash de la
   5-tupla. Es lo que usan T09/T10 y el cuaderno `notebooks/01_train.ipynb`.
2. **Dataset real sobre corridas** (pendiente de host): etiquetas por ventana de
   ataque con `eval/label.py` sobre `runs/lab/ground_truth.jsonl`.

## 1. Fixture sintético: etiquetas del generador

`data/dataset.py:8-15` — función `etiqueta(f)`, aplicada a cada flujo del CSV de
`data/features.py`:

| Condición (en el flujo) | Etiqueta |
| --- | --- |
| `src_ip == 10.20.0.66` y `dport == 1883` | `mqtt_flood` |
| `src_ip == 10.20.0.66` y `dport == 8080` | `slowloris` |
| `src_ip == 10.20.0.66` y `syn_rate >= 0.9` | `escaneo` |
| resto | `normal` |

`10.20.0.66` es la IP del atacante del laboratorio; el resto del tráfico es
benigno por construcción del generador. La etiqueta de la v0 **proviene de la
generación**, no de detección (`data/dataset.py:2-4`).

## 1b. Partición por hash determinista de la 5-tupla

`data/dataset.py:26-31`:

- clave = concatenación de `src_ip + dst_ip + proto + sport + dport`;
- `n = int(md5(clave).hexdigest()[:4], 16)`;
- `captura = c{(n % 10) + 1:02d}` → las 10 particiones `c01`…`c10`.

Motivo declarado en la fuente (`data/dataset.py:27-28`): el hash reparte **todas
las clases en las 10 capturas**; una división secuencial dejaría clases sin
test. El resultado es determinista: mismo PCAP → misma división.

En el fixture congelado `data/lab_v0/dataset.csv` (171 flujos): `normal` 59,
`escaneo` 60, `slowloris` 45, `mqtt_flood` 7. La partición train/val/test la
fija el consumidor: el cuaderno `notebooks/E1_E2.ipynb` usa train `c01-c06`,
val `c07-c08`, test `c09-c10`.

## 2. Dataset real: ventanas de ataque (pendiente de host)

`eval/label.py` (tarea C5) etiqueta flujos contra ventanas de ground truth:

- Las ventanas son filas de `runs/lab/ground_truth.jsonl` con
  `ts_inicio`, `ts_fin`, `ataque`, `variante`, `objetivo_ip`
  (`eval/label.py:1-11`; las escribe `attacks/run.py:36-47` en cada ejecución).
- Un flujo se etiqueta `ataque` si su marca de tiempo cae **inclusive en ambos
  extremos** de una ventana (`ini <= ts <= fin`, `eval/label.py:41`); si la
  ventana tiene `objetivo_ip` y el flujo `dst_ip`, ambos deben coincidir, para
  no etiquetar tráfico benigno que ocurra en la misma ventana hacia otro
  destino (`eval/label.py:42-45`).
- `etiquetar` es pura: no lee archivos ni modifica sus entradas
  (`eval/label.py:8-10`).

## División por corrida (run-based split)

En el dataset real la unidad de división es la **corrida** (repetición de la
prueba), no el paquete: una corrida entera cae en una sola partición. La
condición dura de T13 lo verifica: `solapamiento_division` = "corridas presentes
en más de una partición (debe ser 0)" (`bench/plans/T13.yml`, métricas;
`evidence-demo/T13/summary.csv` da mediana 0.0 [0.0, 0.0], demo).

En la v0 sintética la unidad equivalente es la `captura` (hash de 5-tupla, §1b);
la verificación de solapamiento es determinista por repetición.

## Trazabilidad

- Origen de las etiquetas v0: `data/gen_pcap.py` → `data/lab_v0.pcap`
  (SHA-256 en `data/lab_v0.pcap.sha256`) → `data/features.py` → `data/dataset.py`
  → `data/lab_v0/dataset.csv`.
- Definiciones de campo: `docs/feature-mapping.md`.
- Ventanas reales: `attacks/attacks.py` (catálogo) + `attacks/run.py` (guarda y
  ground truth) → `runs/lab/ground_truth.jsonl` → `eval/label.py`.
