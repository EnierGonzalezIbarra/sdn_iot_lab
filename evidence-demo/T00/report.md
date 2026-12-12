# Informe T00: Estabilidad y duración de make verify por tarea

- **Modo**: DEMO (ventanas reescaladas, no publicable)
- **Tareas**: todas; obligatoria para W0.x, A1, C9a/C9b y cualquier tarea sin componente medible
- **Run**: T00-27844
- **Repeticiones**: 10 (fallos conservados en el CSV)

## Métricas (mediana [IC95] de las repeticiones válidas)

- `duracion` @ X1: **0.21** [0.182, 0.2655] s (n=10)
- `resultado` @ X1: **1.0** [1.0, 1.0] bool (n=10)
- `duracion` @ X2: **0.2435** [0.2045, 0.285] s (n=10)
- `resultado` @ X2: **1.0** [1.0, 1.0] bool (n=10)

## Criterios de aceptación del plan

- [INFO] 10/10 con código 0; un solo fallo marca el verify como inestable y bloquea el paso a verificado → no evaluado automáticamente
- [INFO] CV de duración < 10 %; si no, VER documenta la fuente de variación en report.md → CV=22.1%

## Desviaciones declaradas del modo demo

- Ventanas reescaladas según `bench/demo_profile.json`; **no publicable**, solo validación del arnés y del pipeline. Reejecutar sin `--demo` para evidencia completa.
