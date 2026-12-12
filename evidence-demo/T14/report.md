# Informe T14: Fallos del plano de control: efecto sobre la detección y las cuarentenas instaladas

- **Modo**: DEMO (ventanas reescaladas, no publicable)
- **Tareas**: ['A12', 'S7']
- **Run**: T14-44052
- **Repeticiones**: 10 (fallos conservados en el CSV)

## Métricas (mediana [IC95] de las repeticiones válidas)

- `perdida_benigna` @ fallo=caida_proceso: **0.0** [0.0, 0.0] % (n=10)
- `reglas_persisten` @ fallo=caida_proceso: **1.0** [1.0, 1.0] bool (n=10)
- `t_recuperacion_deteccion` @ fallo=caida_proceso: **7.2405** [-1.0, 7.31] s (n=10)
- `t_sin_deteccion` @ fallo=caida_proceso: **8.0** [8.0, 8.0] s (n=10)
- `perdida_benigna` @ fallo=latencia_alta: **0.0** [0.0, 0.0] % (n=10)
- `reglas_persisten` @ fallo=latencia_alta: **1.0** [1.0, 1.0] bool (n=10)
- `t_recuperacion_deteccion` @ fallo=latencia_alta: **-1.0** [-1.0, 7.224] s (n=10)
- `t_sin_deteccion` @ fallo=latencia_alta: **4.0** [4.0, 4.0] s (n=10)
- `perdida_benigna` @ fallo=reinicio: **0.0** [0.0, 0.0] % (n=10)
- `reglas_persisten` @ fallo=reinicio: **1.0** [1.0, 1.0] bool (n=10)
- `t_recuperacion_deteccion` @ fallo=reinicio: **-1.0** [-1.0, -1.0] s (n=10)
- `t_sin_deteccion` @ fallo=reinicio: **8.0** [8.0, 8.0] s (n=10)

## Criterios de aceptación del plan

- [INFO] reglas_persisten: 10/10 en cada escenario (condición dura) → no evaluado automáticamente
- [INFO] t_recuperacion_deteccion: mediana ≤ 30 s tras reinicio (propuesto) → no evaluado automáticamente
- [INFO] perdida_benigna ≤ 1 % durante el fallo (mediana) → no evaluado automáticamente
- [INFO] t_sin_deteccion se informa con su IC: es la consecuencia esperada del fallo, no un defecto → no evaluado automáticamente

## Desviaciones declaradas del modo demo

- Ventanas reescaladas según `bench/demo_profile.json`; **no publicable**, solo validación del arnés y del pipeline. Reejecutar sin `--demo` para evidencia completa.
