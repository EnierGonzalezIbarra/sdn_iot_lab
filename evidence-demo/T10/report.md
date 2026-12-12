# Informe T10: Entrenamiento con 10 semillas y latencia de inferencia por tamaño de lote

- **Modo**: DEMO (ventanas reescaladas, no publicable)
- **Tareas**: ['B4', 'B5', 'B9']
- **Run**: T10-37766
- **Repeticiones**: 10 (fallos conservados en el CSV)

## Métricas (mediana [IC95] de las repeticiones válidas)

- `recall_clase` @ clase=escaneo: **1.0** [1.0, 1.0] adimensional (n=100)
- `recall_clase` @ clase=mqtt_flood: **1.0** [1.0, 1.0] adimensional (n=100)
- `recall_clase` @ clase=normal: **1.0** [1.0, 1.0] adimensional (n=100)
- `recall_clase` @ clase=slowloris: **1.0** [1.0, 1.0] adimensional (n=100)
- `n_flujos` @ dataset: **171.0** [171.0, 171.0] conteo (n=10)
- `fpr` @ entrenamiento: **0.0** [0.0, 0.0] adimensional (n=100)
- `macro_f1` @ entrenamiento: **1.0** [1.0, 1.0] adimensional (n=100)
- `lat_p95` @ lote=1: **0.045** [0.0405, 0.047] ms (n=100)
- `lat_p95` @ lote=100: **0.066** [0.0625, 0.0685] ms (n=100)
- `lat_p95` @ lote=1000: **0.191** [0.187, 0.198] ms (n=100)

## Criterios de aceptación del plan

- [INFO] macro_f1: mediana ≥ 0,90 (propuesto, ajustable en G1 vía CHANGES) → no evaluado automáticamente
- [INFO] recall_clase: mediana ≥ 0,90 para cada clase de ataque → no evaluado automáticamente
- [INFO] fpr: mediana ≤ 0,10 y siempre reportado junto al recall (criterio de B9) → no evaluado automáticamente
- [INFO] lat_p95: mediana bajo los umbrales de H4 → no evaluado automáticamente
- [INFO] la varianza entre semillas se informa: IC95 del macro-F1 es parte obligatoria del cuaderno E1 → no evaluado automáticamente

## Desviaciones declaradas del modo demo

- Ventanas reescaladas según `bench/demo_profile.json`; **no publicable**, solo validación del arnés y del pipeline. Reejecutar sin `--demo` para evidencia completa.
