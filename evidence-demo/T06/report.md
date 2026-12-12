# Informe T06: Correlación: rendimiento sostenido y exactitud sobre casos con respuesta conocida

- **Modo**: DEMO (ventanas reescaladas, no publicable)
- **Tareas**: ['A7', 'A8']
- **Run**: T06-35352
- **Repeticiones**: 10 (fallos conservados en el CSV)

## Métricas (mediana [IC95] de las repeticiones válidas)

- `exactitud` @ suite: **99.5** [99.5, 99.5] % (n=10)
- `falsos_positivos_corr` @ suite: **0.0** [0.0, 0.0] conteo (n=10)
- `eventos_procesados_s` @ tasa=100: **1201625.8** [535113.0, 1229717.9] 1/s (n=10)
- `perdida` @ tasa=100: **0.0** [0.0, 0.0] % (n=10)
- `eventos_procesados_s` @ tasa=1000: **1205530.75** [861290.65, 1231912.7] 1/s (n=10)
- `perdida` @ tasa=1000: **0.0** [0.0, 0.0] % (n=10)
- `eventos_procesados_s` @ tasa=500: **1169603.9** [711411.3, 1237293.8] 1/s (n=10)
- `perdida` @ tasa=500: **0.0** [0.0, 0.0] % (n=10)

## Criterios de aceptación del plan

- [INFO] exactitud: 100 % en 10/10 repeticiones (condición dura) → min=99.5 %
- [INFO] perdida a 1 000 ev/s: 0 en ≥ 9/10 repeticiones; la repetición con pérdida se conserva y se investiga en report.md → no evaluado automáticamente

## Desviaciones declaradas del modo demo

- Ventanas reescaladas según `bench/demo_profile.json`; **no publicable**, solo validación del arnés y del pipeline. Reejecutar sin `--demo` para evidencia completa.
