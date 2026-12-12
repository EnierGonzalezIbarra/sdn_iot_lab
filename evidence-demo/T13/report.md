# Informe T13: Falsos positivos por hora, recall por escenario (S1-S6) y validación del dataset propio

- **Modo**: DEMO (ventanas reescaladas, no publicable)
- **Tareas**: ['B11', 'C5', 'C6', 'C8']
- **Run**: T13-42036
- **Repeticiones**: 10 (fallos conservados en el CSV)

## Métricas (mediana [IC95] de las repeticiones válidas)

- `fp_por_hora` @ benigna: **0.0** [0.0, 0.0] 1/h (n=10)
- `solapamiento_division` @ dataset: **0.0** [0.0, 0.0] conteo (n=10)
- `recall_escenario` @ escenario=S1: **1.0** [1.0, 1.0] adimensional (n=10)
- `recall_escenario` @ escenario=S2: **0.5** [0.0, 1.0] adimensional (n=10)
- `recall_escenario` @ escenario=S3: **0.0** [0.0, 0.5] adimensional (n=10)
- `recall_escenario` @ escenario=S4: **1.0** [1.0, 1.0] adimensional (n=10)
- `recall_escenario` @ escenario=S5: **0.0** [0.0, 0.0] adimensional (n=10)
- `recall_escenario` @ escenario=S6: **0.0** [0.0, 0.0] adimensional (n=10)

## Criterios de aceptación del plan

- [INFO] fp_por_hora: mediana ≤ 1 (propuesto, ajustable en G1 vía CHANGES) → no evaluado automáticamente
- [INFO] recall_escenario: mediana ≥ 0,90 en cada escenario (propuesto) → no evaluado automáticamente
- [INFO] solapamiento_division: 0 en 10/10 (condición dura) → no evaluado automáticamente
- [INFO] el balance del dataset se informa en DATASHEET.md desde estos CSV, nunca a mano → no evaluado automáticamente

## Desviaciones declaradas del modo demo

- Ventanas reescaladas según `bench/demo_profile.json`; **no publicable**, solo validación del arnés y del pipeline. Reejecutar sin `--demo` para evidencia completa.
