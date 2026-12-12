# Informe T08: Coste del sondeo de estadísticas y error de los contadores

- **Modo**: DEMO (ventanas reescaladas, no publicable)
- **Tareas**: ['A10']
- **Run**: T08-36365
- **Repeticiones**: 10 (fallos conservados en el CSV)

## Métricas (mediana [IC95] de las repeticiones válidas)

- `cpu_controlador` @ intervalo=10s: **0.015** [0.01, 0.04] % (n=10)
- `cpu_controlador` @ intervalo=1s: **0.075** [0.05, 0.09] % (n=10)
- `cpu_controlador` @ intervalo=5s: **0.02** [0.01, 0.09] % (n=10)

## Criterios de aceptación del plan

- [PASS] cpu_controlador a 1 s: mediana ≤ 10 % (propuesto)
- [INFO] error_contadores: mediana ≤ 1 % en los 3 intervalos (propuesto) → no evaluado automáticamente
- [INFO] el informe de coste de A10 cita estos CSV (mediana e IC por intervalo) → no evaluado automáticamente

## Desviaciones declaradas del modo demo

- Ventanas reescaladas según `bench/demo_profile.json`; **no publicable**, solo validación del arnés y del pipeline. Reejecutar sin `--demo` para evidencia completa.
