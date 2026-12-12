# Validación de características reproducibles (B3)

**Estado: demo, no publicable.** Compuertas G0–G5 **asumidas, no ejecutadas**
(`wp/B3.yml`: "las cifras de T09 sobre datos sintéticos no son publicables").
Fuente de cifras: `evidence-demo/T09/summary.csv` (10 repeticiones; n=100 por
métrica). Datos: fixture sintético congelado `data/lab_v0/` (ver `DATASHEET.md`
y `data/README.md`); los datos reales de G0 están pendientes.

## Qué compara T09

El extractor v0 (`data/features.py`, con cuantización de IAT declarada vía
`--iat-quant-ms`) contra la referencia tshark (`data/reference_tshark.py`, sin
cuantizar), sobre el mismo PCAP. Definiciones de campo:
`docs/feature-mapping.md`. Estadístico: distancia Kolmogórov–Smirnov (D) y su
p-valor por campo; criterio del plan (`bench/plans/T09.yml`): **IC95 de D_ks
< 0,1** para los campos equivalentes más discriminantes; los que no lo cumplan
se clasifican aquí como aproximados o descartados, con su D informado.

## Alineación

- `n_flujos` @ alineación: **171.0 [171.0, 171.0]** (n=10) — ambos extractores
  encuentran los mismos 171 flujos del fixture.

## Resultados por campo (mediana [IC95], n=100)

| Campo | `D_ks` | `p_ks` | ¿IC95 de D < 0,1? | Clasificación |
| --- | --- | --- | --- | --- |
| `duracion_s` | 0.0096 [0.00765, 0.011] | 0.738857 [0.578897, 0.914929] | sí | **reproducido** (sin diferencia significativa) |
| `bytes` | 0.0088 [0.0074, 0.0101] | 0.822757 [0.685175, 0.941785] | sí | **reproducido** (sin diferencia significativa) |
| `paquetes` | 0.00585 [0.0038, 0.00725] | 0.98526 [0.952373, 0.999829] | sí | **reproducido** (sin diferencia significativa) |
| `iat_medio_ms` | 0.0469 [0.0459, 0.04705] | 0.0 [0.0, 0.0] | sí (D) | **aproximado**: D pequeña pero p=0,0 — la cuantización declarada (`--iat-quant-ms`, `data/features.py:39-40, 68`) introduce desviación sistemática frente a la referencia |
| `syn_rate` | **0.389 [0.3881, 0.3909]** | 0.0 [0.0, 0.0] | **no** | **descartado/aproximado**: no cumple el criterio; se informa D=0.389. Causa raíz pendiente de investigación (extractor scapy `flags & 0x02` vs campo tshark `tcp.flags.syn`) |

Notas de lectura honesta:

- Con n=100 por métrica, el test K-S detecta diferencias pequeñas: `p_ks` y `D`
  se informan juntos. Los tres primeros campos cumplen criterio y no muestran
  diferencia significativa; `iat_medio_ms` cumple el criterio de D pero su
  p-valor es 0,0, coherente con la aproximación declarada de cuantización.
- `syn_rate` es el único campo que no alcanza el criterio: su D (0.389) está
  lejos de 0,1. No se usa como campo de decisión hasta investigar la causa en
  el host (los CSV `data/lab_v0/features_ext.csv` y `features_ref.csv` están
  congelados y permiten reproducir la comparación).

## Pendiente

- Reejecutar T09 con los datasets reales congelados en G0 (CICIoT2023/IoT-23;
  hoy pendientes — ver `data/README.md`).
- Investigación de la divergencia de `syn_rate` y decisión final
  (aproximar con umbral o descartar el campo), registrada aquí con su D.
- Evidencia publicable en `evidence/B3/`; `wp/B3.yml` marca
  `reports/feature_validation.md` y "K-S con D<0,1 sobre datos reales" como
  pendientes.
