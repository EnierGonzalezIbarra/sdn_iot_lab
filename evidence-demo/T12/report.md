# Informe T12: Generadores y malware: periodo frente a ficha, tasa de alertas por variante y fidelidad del replay

- **Modo**: DEMO (ventanas reescaladas, no publicable)
- **Tareas**: ['C1', 'C2', 'C3', 'C4']
- **Run**: T12-40845
- **Repeticiones**: 10 (fallos conservados en el CSV)

## Métricas (mediana [IC95] de las repeticiones válidas)

- `tasa_alertas` @ ataque=escaneo|variante=default: **47.0** [47.0, 47.0] 1/s (n=10)
- `tasa_alertas` @ ataque=escaneo|variante=reducida: **27.4** [27.3, 27.45] 1/s (n=10)
- `errores_benignos` @ benigna: **0.0** [0.0, 0.0] % (n=10)
- `errores_benignos` @ dispositivo=dev00: **0.0** [0.0, 0.0] % (n=10)
- `periodo_medido` @ dispositivo=dev00: **1.0** [1.0, 1.0] s (n=10)
- `errores_benignos` @ dispositivo=dev01: **0.0** [0.0, 0.0] % (n=10)
- `periodo_medido` @ dispositivo=dev01: **2.0** [2.0, 2.0] s (n=10)
- `errores_benignos` @ dispositivo=dev02: **0.0** [0.0, 0.0] % (n=10)
- `periodo_medido` @ dispositivo=dev02: **5.0** [5.0, 5.001] s (n=10)
- `errores_benignos` @ dispositivo=dev03: **0.0** [0.0, 0.0] % (n=10)
- `periodo_medido` @ dispositivo=dev03: **10.0** [10.0, 10.0] s (n=10)
- `errores_benignos` @ dispositivo=dev04: **0.0** [0.0, 0.0] % (n=10)
- `periodo_medido` @ dispositivo=dev04: **1.0** [1.0, 1.0] s (n=10)
- `errores_benignos` @ dispositivo=dev05: **0.0** [0.0, 0.0] % (n=10)
- `periodo_medido` @ dispositivo=dev05: **2.0** [2.0, 2.0] s (n=10)
- `errores_benignos` @ dispositivo=dev06: **0.0** [0.0, 0.0] % (n=10)
- `periodo_medido` @ dispositivo=dev06: **5.0** [5.0, 5.0005] s (n=10)
- `errores_benignos` @ dispositivo=dev07: **0.0** [0.0, 0.0] % (n=10)
- `periodo_medido` @ dispositivo=dev07: **10.0** [10.0, 10.0005] s (n=10)
- `errores_benignos` @ dispositivo=dev08: **0.0** [0.0, 0.0] % (n=10)
- `periodo_medido` @ dispositivo=dev08: **1.0** [1.0, 1.0] s (n=10)
- `errores_benignos` @ dispositivo=dev09: **0.0** [0.0, 0.0] % (n=10)
- `periodo_medido` @ dispositivo=dev09: **2.0** [2.0, 2.0] s (n=10)
- `errores_benignos` @ dispositivo=dev10: **0.0** [0.0, 0.0] % (n=10)
- `periodo_medido` @ dispositivo=dev10: **5.0** [5.0, 5.0] s (n=10)
- `errores_benignos` @ dispositivo=dev11: **0.0** [0.0, 0.0] % (n=10)
- `periodo_medido` @ dispositivo=dev11: **10.0005** [10.0, 10.001] s (n=10)
- `errores_benignos` @ dispositivo=dev12: **0.0** [0.0, 0.0] % (n=10)
- `periodo_medido` @ dispositivo=dev12: **1.0** [1.0, 1.0] s (n=10)
- `errores_benignos` @ dispositivo=dev13: **0.0** [0.0, 0.0] % (n=10)
- `periodo_medido` @ dispositivo=dev13: **2.0** [2.0, 2.0] s (n=10)
- `errores_benignos` @ dispositivo=dev14: **0.0** [0.0, 0.0] % (n=10)
- `periodo_medido` @ dispositivo=dev14: **5.0** [5.0, 5.0] s (n=10)
- `errores_benignos` @ dispositivo=dev15: **0.0** [0.0, 0.0] % (n=10)
- `periodo_medido` @ dispositivo=dev15: **10.0** [10.0, 10.0005] s (n=10)
- `errores_benignos` @ dispositivo=dev16: **0.0** [0.0, 0.0] % (n=10)
- `periodo_medido` @ dispositivo=dev16: **1.0** [1.0, 1.0] s (n=10)
- `errores_benignos` @ dispositivo=dev17: **0.0** [0.0, 0.0] % (n=10)
- `periodo_medido` @ dispositivo=dev17: **2.0** [2.0, 2.0] s (n=10)
- `errores_benignos` @ dispositivo=dev18: **0.0** [0.0, 0.0] % (n=10)
- `periodo_medido` @ dispositivo=dev18: **5.0** [5.0, 5.0] s (n=10)
- `errores_benignos` @ dispositivo=dev19: **0.0** [0.0, 0.0] % (n=10)
- `periodo_medido` @ dispositivo=dev19: **10.0** [10.0, 10.0] s (n=10)
- `diff_flujos` @ malware_replay: **100.0** [100.0, 100.0] % (n=10)
- `etiqueta_correcta` @ malware_replay: **0.0** [0.0, 0.0] bool (n=10)

## Criterios de aceptación del plan

- [INFO] |periodo_medido − ficha| / ficha ≤ 5 % (mediana por dispositivo, propuesto) → no evaluado automáticamente
- [INFO] errores_benignos < 1 % (mediana) → no evaluado automáticamente
- [INFO] E3 de C4: la variante genera menos alertas que su default en ≥ 9/10 repeticiones pareadas; si no, se descarta (criterio de C4) → no evaluado automáticamente
- [INFO] diff_flujos < 1 % (mediana por familia) y etiqueta_correcta 10/10 → no evaluado automáticamente

## Desviaciones declaradas del modo demo

- Ventanas reescaladas según `bench/demo_profile.json`; **no publicable**, solo validación del arnés y del pipeline. Reejecutar sin `--demo` para evidencia completa.
