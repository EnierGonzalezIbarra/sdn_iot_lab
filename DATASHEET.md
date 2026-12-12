# DATASHEET — Dataset sintético v0 (`data/lab_v0/`)

**Estado: demo, no publicable.** Compuertas G0–G5 **asumidas, no ejecutadas**.
Esta ficha describe el fixture sintético congelado que usa la v0 para
entrenamiento e inferencia (T09/T10 y `notebooks/01_train.ipynb`). **No hay
redistribución** de este dataset ni de los externos (CICIoT2023, IoT-23) sin la
confirmación de licencia de G0.

## 1. Motivación

- La v0 necesita un dataset **congelado, determinista y reproducible** para
  validar el pipeline de características y el modelo (extractor de flujos,
  referencia tshark, etiquetado, entrenamiento softmax con numpy) **antes** de
  que las compuertas de licencia (G0) autoricen datasets reales.
- Los datasets reales (CICIoT2023, IoT-23) dependen de registro/licencia y su
  descarga no está autorizada todavía (`data/README.md`). El fixture sintético
  permite desarrollar y probar el arnés completo sin esperar G0.
- Origen de las etiquetas: ground truth del **generador** (`data/gen_pcap.py`),
  no de detección (`data/dataset.py:2-4`).

## 2. Composición (citado de `data/lab_v0/dataset.csv`)

- **171 flujos** TCP/UDP extraídos de `data/lab_v0.pcap`
  (SHA-256 congelado en `data/lab_v0.pcap.sha256`:
  `9664be52b8f76b66239e311bc305fdce03ecd8cdb01fb58dd28566650fc2c742`).
- Clases (columna `etiqueta`):

| Clase | Flujos | Definición (`data/dataset.py:8-15`) |
| --- | --- | --- |
| `normal` | 59 | resto del tráfico (benigno por construcción del generador) |
| `escaneo` | 60 | `src_ip == 10.20.0.66` y `syn_rate >= 0.9` |
| `slowloris` | 45 | `src_ip == 10.20.0.66` y `dport == 8080` |
| `mqtt_flood` | 7 | `src_ip == 10.20.0.66` y `dport == 1883` |

- Partición: 10 capturas `c01`–`c10` por hash MD5 determinista de la 5-tupla
  (`data/dataset.py:26-31`); el consumidor fija train/val/test (p. ej.
  `notebooks/E1_E2.ipynb`: train `c01-c06`, val `c07-c08`, test `c09-c10`).
- Campos por flujo: `src_ip`, `dst_ip`, `proto`, `sport`, `dport`, `duracion_s`,
  `bytes`, `paquetes`, `iat_medio_ms`, `syn_rate` (+ `captura`, `etiqueta` en el
  dataset). Definiciones exactas: `docs/feature-mapping.md`.
- Artefactos congelados: `lab_v0.pcap`, `lab_v0/features_ext.csv`
  (extractor), `lab_v0/features_ref.csv` (referencia tshark),
  `lab_v0/dataset.csv` (etiquetado).

## 3. Procesos de recopilación / generación

- **Generado, no recopilado.** `data/gen_pcap.py` sintetiza tráfico benigno y
  los tres ataques del catálogo (`attacks/attacks.py`: escaneo, mqtt_flood,
  slowloris) contra el atacante del contrato `10.20.0.66`
  (`contracts/devices.yml:7`).
- **Sin captura de red real**: no hay tráfico de dispositivos reales, ni tráfico
  de usuarios, ni ruido de Internet.
- El extractor v0 cuantiza el IAT (`--iat-quant-ms`, aproximación declarada);
  la referencia tshark no (`docs/feature-mapping.md`). T09 mide la diferencia de
  distribución por campo (K-S).

## 4. Limitaciones

- **Sintético**: las distribuciones no representan tráfico IoT real; las cifras
  de T09/T10 sobre este fixture **no son publicables** como evidencia externa de
  validez.
- **Desequilibrio de clases**: `mqtt_flood` tiene solo 7 flujos (5,1 % del
  total); cualquier métrica por clase es frágil en esa clase.
- **Un solo atacante** (`10.20.0.66`) y un solo escenario de topología; sin
  variantes de ataques reales ni tráfico cifrado diverso.
- **Etiquetado por generación**: la etiqueta es ground truth del generador, no
  una detección; el dataset real etiquetará por ventanas con `eval/label.py`
  (`docs/labeling.md`).
- Las ventanas de medición demo están reescaladas (`bench/demo_profile.json`);
  las corridas publicables requieren el host dedicado.

## 5. Distribución y licencias

- **No hay redistribución** de este fixture ni de CICIoT2023/IoT-23 sin la
  confirmación de licencia de **G0** (asumida, no ejecutada).
- CICIoT2023: registro personal en unb.ca, **no descargado** (detenido por
  instrucción del usuario). IoT-23: CC BY 4.0; tarball oficial "small" de CTU
  con descarga iniciada el 2026-12-12 en `data/iot23/` (puede seguir en curso;
  el SHA-256 final lo registra el coordinador — ver `data/README.md`).
- Cualquier cambio del fixture pasa por `bench/plans/CHANGES/` y se documenta
  aquí con su nuevo hash.

## 6. Mantenimiento

- Frozen: `lab_v0.pcap` y sus CSV no se editan a mano.
- Reentrenamiento y cifras reproducibles: `notebooks/01_train.ipynb` (semilla
  maestra 20261120); verificación de cifras: `paper/check_numbers.py`.
- Evidencia publicable pendiente de corridas reales en host: `evidence/`
  (no `evidence-demo/`).
