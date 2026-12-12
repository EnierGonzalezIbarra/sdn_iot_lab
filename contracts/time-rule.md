# Regla de tiempo del laboratorio (contrato W0.2)

Un dominio de tiempo por propósito. Mezclarlos es un error de contrato: cada
campo declara aquí su dominio y nadie lo cambia sin pasar por `contracts/CHANGES/`.

| Dominio | Formato | Dónde se usa |
| --- | --- | --- |
| `*_epoch`, `ts`, `ts_inicio`, `ts_fin`, `timestamp_epoch` | segundos desde el epoch Unix (`time.time()`, float) | `ground_truth.jsonl`, `decisiones.jsonl`, `eve.json`, correlación A7/A8, ventanas de ataque |
| `timestamp`, `inicio_utc`, `fin_utc` | UTC ISO-8601 con sufijo `Z` (`2026-12-12T14:02:11Z`) | `eve.json`, `results.csv`, `env.json`, `commands.log` |
| `ts_mono`, `*_mono` | segundos de `time.monotonic()`, solo dentro de un mismo proceso | latencias de packet-in, de API y de inferencia; duraciones medidas |
| `duracion_s`, `latencia_*` | segundos (o ms, según la unidad del CSV) derivados de una diferencia monotonic | `flow`, métricas del arnés |

## Reglas

1. Todo timestamp que cruza procesos va en epoch o en UTC ISO-8601, nunca en
   hora local. `timestamp_epoch` se añade al EVE para correlacionar sin parsear
   cadenas; `sensor/correlate.py` lo acepta y, si falta, usa `timestamp`.
2. Las duraciones y latencias se miden con `time.monotonic()`: `time.time()`
   puede saltar por NTP y falsear un p95. Se registran como diferencia, nunca
   como marca absoluta.
3. Una ventana de ataque es `[ts_inicio, ts_fin]` en epoch. Un evento pertenece
   a la ventana si `ts_inicio <= ts <= ts_fin`. Para decidir caducidad de una
   regla, usar el `hard_timeout` pedido y el reloj del controlador; no restar
   marcas de máquinas distintas sin comprobar `make clock` antes.
4. La semilla de aleatorización es `20261120` y se guarda con cada repetición;
   el orden de condiciones no depende del reloj.
5. Antes de cualquier medición, `make clock` comprueba la sincronización del
   host. Si falla, la corrida se marca `estado=fallo` y se repite; no se
   corrigen las marcas a mano.
6. Los CSV usan `inicio_utc`/`fin_utc` legibles y las comparaciones entre
   máquinas usan epoch. Ningún informe mezcla `ts_mono` con epoch.
